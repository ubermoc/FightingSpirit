#include "FSCharacter.h"

#include "AbilitySystemComponent.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/LocalPlayer.h"
#include "Engine/SkeletalMesh.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/ConstructorHelpers.h"
#include "FSAbilities.h"
#include "FSAttributeSet.h"
#include "FSControllerDiag.h"
#include "FSTags.h"
#include "FSTuning.h"

namespace FSCharacterAssets
{
	static const TCHAR* Mesh = TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple");
	static const TCHAR* AnimClass = TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed");
	static const TCHAR* Attacks[] = {
		TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01.MM_Attack_01"),
		TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02.MM_Attack_02"),
		TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03.MM_Attack_03"),
	};
	static const FName AttackSlot(TEXT("DefaultSlot"));
}

// ---------------------------------------------------------------------------
// Ability anim bindings (S9 2b, owner 2026-12-13): Content/Data/AbilityAnims.json maps GAS
// ability tags to retargeted Brawler clips (built by Content/Data/import_retarget_brawler.py).
// Loaded once, cached; a missing file / entry / asset falls back to the legacy Manny anims so
// the game stays playable without the Brawler content.
// ---------------------------------------------------------------------------
namespace FSAnimConfig
{
	struct FBindings
	{
		TMap<FString, TArray<UAnimSequenceBase*>> Combos;   // ability tag string -> light string clips
		TMap<FString, UAnimSequenceBase*> Singles;          // ability tag string -> one-shot clip
		TMap<FString, UAnimSequenceBase*> Reactions;        // "hit_front"/"hit_back" -> victim react clip
		TMap<FString, UAnimSequenceBase*> Locomotion;       // "walk_forward"/"walk_back" -> walk cycle clips
	};

	FBindings Load();

	const FBindings& Get()
	{
		static const FBindings B = Load();
		return B;
	}

	UAnimSequenceBase* Resolve(const FString& Dir, const FString& Name)
	{
		if (Dir.IsEmpty() || Name.IsEmpty()) { return nullptr; }
		// "Dir/Name" alone resolves to the package default object; name the object explicitly.
		UAnimSequenceBase* Anim = LoadObject<UAnimSequenceBase>(nullptr, *FString::Printf(TEXT("%s/%s.%s"), *Dir, *Name, *Name));
		// The static cache below stores RAW pointers GC cannot see; without rooting, a GC during a
		// later scenario's map load purges the clips and the next PlayOneShot dereferences freed
		// memory (R43: gas_basics dash crashed after gas_anims in the shared -All process,
		// EXCEPTION_ACCESS_VIOLATION). Rooting matches the forever-lived cache.
		if (Anim) { Anim->AddToRoot(); }
		return Anim;
	}

	FBindings Load()
	{
		FBindings Out;
		FString Text;
		const FString Path = FPaths::ProjectDir() / TEXT("Content/Data/AbilityAnims.json");
		if (!FFileHelper::LoadFileToString(Text, *Path)) { return Out; }
		TSharedPtr<FJsonObject> Root;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid()) { return Out; }
		FString Dir;
		Root->TryGetStringField(TEXT("retargeted_dir"), Dir);
		const TSharedPtr<FJsonObject>* Abilities = nullptr;
		if (!Root->TryGetObjectField(TEXT("abilities"), Abilities) || !(*Abilities).IsValid()) { return Out; }
		for (const TPair<FString, TSharedPtr<FJsonValue>>& Pair : (*Abilities)->Values)
		{
			const TSharedPtr<FJsonObject>* Entry = nullptr;
			if (!Pair.Value.IsValid() || !Pair.Value->TryGetObject(Entry) || !(*Entry).IsValid()) { continue; }
			TArray<FString> ComboNames;
			if ((*Entry)->TryGetStringArrayField(TEXT("combo"), ComboNames))
			{
				TArray<UAnimSequenceBase*> Clips;
				for (const FString& N : ComboNames)
				{
					if (UAnimSequenceBase* Anim = Resolve(Dir, N)) { Clips.Add(Anim); }
				}
				if (Clips.Num() > 0) { Out.Combos.Add(Pair.Key, Clips); }
			}
			FString Single;
			if ((*Entry)->TryGetStringField(TEXT("anim"), Single))
			{
				if (UAnimSequenceBase* Anim = Resolve(Dir, Single)) { Out.Singles.Add(Pair.Key, Anim); }
			}
		}
		// Victim hit reactions (S9 2c): "reactions": { "hit_front": ..., "hit_back": ... }.
		const TSharedPtr<FJsonObject>* Reactions = nullptr;
		if (Root->TryGetObjectField(TEXT("reactions"), Reactions) && (*Reactions).IsValid())
		{
			for (const TCHAR* Key : { TEXT("hit_front"), TEXT("hit_back") })
			{
				FString Name;
				if ((*Reactions)->TryGetStringField(Key, Name))
				{
					if (UAnimSequenceBase* Anim = Resolve(Dir, Name)) { Out.Reactions.Add(Key, Anim); }
				}
			}
		}
		// Locomotion walk cycles (S9 2c): "locomotion": { "walk_forward": ..., "walk_back": ... },
		// played by AFSCharacter::DriveLocomotionAnim while the fighter moves on the ground.
		const TSharedPtr<FJsonObject>* Locomotion = nullptr;
		if (Root->TryGetObjectField(TEXT("locomotion"), Locomotion) && (*Locomotion).IsValid())
		{
			for (const TCHAR* Key : { TEXT("walk_forward"), TEXT("walk_back") })
			{
				FString Name;
				if ((*Locomotion)->TryGetStringField(Key, Name))
				{
					if (UAnimSequenceBase* Anim = Resolve(Dir, Name)) { Out.Locomotion.Add(Key, Anim); }
				}
			}
		}
		return Out;
	}
}

AFSCharacter::AFSCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	// Manny is ~180 cm tall: capsule half-height 90, radius 34.
	GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0.f, 720.f, 0.f);
	Move->MaxWalkSpeed = FSTuning::WalkSpeed;
	Move->JumpZVelocity = FSTuning::JumpZVelocity;
	Move->AirControl = 0.35f;
	// Unpossessed fighters (training dummies, test worlds) still need gravity/walking physics;
	// without this their movement mode stays MOVE_None and Launch()/falling do nothing.
	Move->bRunPhysicsWithNoController = true;

	static ConstructorHelpers::FObjectFinder<USkeletalMesh> MeshFinder(FSCharacterAssets::Mesh);
	static ConstructorHelpers::FClassFinder<UAnimInstance> AnimFinder(FSCharacterAssets::AnimClass);
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> Attack1(FSCharacterAssets::Attacks[0]);
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> Attack2(FSCharacterAssets::Attacks[1]);
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> Attack3(FSCharacterAssets::Attacks[2]);

	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (MeshFinder.Succeeded()) { SkelMesh->SetSkeletalMeshAsset(MeshFinder.Object); }
	if (AnimFinder.Succeeded()) { SkelMesh->SetAnimInstanceClass(AnimFinder.Class); }
	SkelMesh->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -90.f), FRotator(0.f, -90.f, 0.f));
	SkelMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	for (UAnimSequenceBase* Anim : { Attack1.Object, Attack2.Object, Attack3.Object })
	{
		if (Anim) { AttackAnims.Add(Anim); }
	}

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 400.f;
	CameraBoom->SocketOffset = FVector(0.f, 0.f, 60.f);
	CameraBoom->bUsePawnControlRotation = true;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;

	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	Attributes = CreateDefaultSubobject<UFSAttributeSet>(TEXT("Attributes"));
}

UAbilitySystemComponent* AFSCharacter::GetAbilitySystemComponent() const
{
	return AbilitySystem;
}

void AFSCharacter::BeginPlay()
{
	Super::BeginPlay();
	BuildInput();
	InitAbilitySystem();   // dummies are never possessed, so init here too
	if (IsPlayerControlled()) { FSInput::ShowControllerDiagnostics(); }
}

void AFSCharacter::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	InitAbilitySystem();
}

void AFSCharacter::InitAbilitySystem()
{
	if (!AbilitySystem) { return; }
	AbilitySystem->InitAbilityActorInfo(this, this);
	if (!AbilitySystem->GetSet<UFSAttributeSet>() && Attributes)
	{
		AbilitySystem->AddSpawnedAttribute(Attributes);
	}
	if (bAbilitiesGranted || !HasAuthority()) { return; }
	bAbilitiesGranted = true;
	AbilitySystem->GiveAbility(FGameplayAbilitySpec(UFSAbility_Dash::StaticClass(), 1));
	AbilitySystem->GiveAbility(FGameplayAbilitySpec(UFSAbility_KiCharge::StaticClass(), 1));
	AbilitySystem->GiveAbility(FGameplayAbilitySpec(UFSAbility_LightAttack::StaticClass(), 1));
	AbilitySystem->GiveAbility(FGameplayAbilitySpec(UFSAbility_Guard::StaticClass(), 1));
	AbilitySystem->ApplyGameplayEffectToSelf(GetDefault<UFSGE_StaminaRegen>(), 1.f, AbilitySystem->MakeEffectContext());
}

// ---------------------------------------------------------------------------
// Input (built at runtime, no .uasset)
// ---------------------------------------------------------------------------

void AFSCharacter::BuildInput()
{
	if (MappingContext) { return; }

	auto MakeAction = [this](const TCHAR* Name, EInputActionValueType Type)
	{
		UInputAction* Action = NewObject<UInputAction>(this, FName(FString(TEXT("IA_")) + Name));
		Action->ValueType = Type;
		Actions.Add(FName(Name), Action);
		return Action;
	};
	UInputAction* MoveAction = MakeAction(TEXT("Move"), EInputActionValueType::Axis2D);
	UInputAction* LookAction = MakeAction(TEXT("Look"), EInputActionValueType::Axis2D);
	UInputAction* JumpAction = MakeAction(TEXT("Jump"), EInputActionValueType::Boolean);
	UInputAction* AttackAction = MakeAction(TEXT("Attack"), EInputActionValueType::Boolean);
	UInputAction* DashAction = MakeAction(TEXT("Dash"), EInputActionValueType::Boolean);
	UInputAction* KiAction = MakeAction(TEXT("KiCharge"), EInputActionValueType::Boolean);
	UInputAction* GuardAction = MakeAction(TEXT("Guard"), EInputActionValueType::Boolean);

	MappingContext = NewObject<UInputMappingContext>(this, TEXT("IMC_Fighter"));
	UInputMappingContext* IMC = MappingContext;

	auto Negate = [this](bool bX, bool bY)
	{
		UInputModifierNegate* N = NewObject<UInputModifierNegate>(this);
		N->bX = bX; N->bY = bY; N->bZ = false;
		return N;
	};
	auto SwizzleYX = [this]()
	{
		UInputModifierSwizzleAxis* S = NewObject<UInputModifierSwizzleAxis>(this);
		S->Order = EInputAxisSwizzle::YXZ;
		return S;
	};
	auto DeadZone = [this]() { return NewObject<UInputModifierDeadZone>(this); };

	// Move: X = right, Y = forward.
	IMC->MapKey(MoveAction, EKeys::W).Modifiers.Add(SwizzleYX());
	{
		FEnhancedActionKeyMapping& S = IMC->MapKey(MoveAction, EKeys::S);
		S.Modifiers.Add(SwizzleYX());
		S.Modifiers.Add(Negate(true, true));
	}
	IMC->MapKey(MoveAction, EKeys::D);
	IMC->MapKey(MoveAction, EKeys::A).Modifiers.Add(Negate(true, false));
	IMC->MapKey(MoveAction, EKeys::Gamepad_Left2D).Modifiers.Add(DeadZone());

	// Look: X = yaw, Y = pitch (mouse up = look up).
	IMC->MapKey(LookAction, EKeys::Mouse2D).Modifiers.Add(Negate(false, true));
	{
		FEnhancedActionKeyMapping& G = IMC->MapKey(LookAction, EKeys::Gamepad_Right2D);
		G.Modifiers.Add(DeadZone());
		// Stick is a rate, mouse is a delta: scale to ~150 deg/s (x2.5 legacy yaw scale) and make it frame-rate independent.
		UInputModifierScalar* Rate = NewObject<UInputModifierScalar>(this);
		Rate->Scalar = FVector(60.0, 60.0, 1.0);
		G.Modifiers.Add(Rate);
		G.Modifiers.Add(NewObject<UInputModifierScaleByDeltaTime>(this));
		G.Modifiers.Add(Negate(false, true));
	}

	IMC->MapKey(JumpAction, EKeys::SpaceBar);
	IMC->MapKey(JumpAction, EKeys::Gamepad_FaceButton_Bottom);
	IMC->MapKey(AttackAction, EKeys::LeftMouseButton);
	IMC->MapKey(AttackAction, EKeys::Gamepad_FaceButton_Left);
	IMC->MapKey(AttackAction, EKeys::Gamepad_RightTrigger);
	IMC->MapKey(DashAction, EKeys::LeftShift);
	IMC->MapKey(DashAction, EKeys::Gamepad_FaceButton_Right);
	IMC->MapKey(KiAction, EKeys::F);
	IMC->MapKey(KiAction, EKeys::Gamepad_LeftTrigger);
	IMC->MapKey(GuardAction, EKeys::RightMouseButton);
	IMC->MapKey(GuardAction, EKeys::Gamepad_FaceButton_Top);
}

UInputAction* AFSCharacter::GetInputActionByName(FName Name) const
{
	const TObjectPtr<UInputAction>* Found = Actions.Find(Name);
	return Found ? Found->Get() : nullptr;
}

void AFSCharacter::AddMappingContextToController()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !MappingContext) { return; }
	if (UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
	{
		if (!Sub->HasMappingContext(MappingContext))
		{
			Sub->AddMappingContext(MappingContext, 0);
		}
	}
}

void AFSCharacter::PawnClientRestart()
{
	Super::PawnClientRestart();
	BuildInput();
	AddMappingContextToController();
}

void AFSCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	BuildInput();
	AddMappingContextToController();

	UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!EIC)
	{
		UE_LOG(LogTemp, Error, TEXT("FSCharacter: input component is not UEnhancedInputComponent; check Config/DefaultInput.ini"));
		return;
	}
	EIC->BindAction(GetInputActionByName("Move"), ETriggerEvent::Triggered, this, &AFSCharacter::OnMove);
	EIC->BindAction(GetInputActionByName("Look"), ETriggerEvent::Triggered, this, &AFSCharacter::OnLook);
	EIC->BindAction(GetInputActionByName("Jump"), ETriggerEvent::Started, this, &AFSCharacter::OnJumpStarted);
	EIC->BindAction(GetInputActionByName("Jump"), ETriggerEvent::Completed, this, &AFSCharacter::OnJumpCompleted);
	EIC->BindAction(GetInputActionByName("Attack"), ETriggerEvent::Started, this, &AFSCharacter::OnAttack);
	EIC->BindAction(GetInputActionByName("Dash"), ETriggerEvent::Started, this, &AFSCharacter::OnDash);
	EIC->BindAction(GetInputActionByName("KiCharge"), ETriggerEvent::Started, this, &AFSCharacter::OnKiChargeStarted);
	EIC->BindAction(GetInputActionByName("KiCharge"), ETriggerEvent::Completed, this, &AFSCharacter::OnKiChargeCompleted);
	EIC->BindAction(GetInputActionByName("KiCharge"), ETriggerEvent::Canceled, this, &AFSCharacter::OnKiChargeCompleted);
	EIC->BindAction(GetInputActionByName("Guard"), ETriggerEvent::Started, this, &AFSCharacter::OnGuard);
}

void AFSCharacter::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	const FRotator Yaw(0.f, Controller ? Controller->GetControlRotation().Yaw : GetActorRotation().Yaw, 0.f);
	const FRotationMatrix M(Yaw);
	AddMovementInput(M.GetUnitAxis(EAxis::X), Axis.Y);
	AddMovementInput(M.GetUnitAxis(EAxis::Y), Axis.X);
}

void AFSCharacter::OnLook(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void AFSCharacter::OnJumpStarted(const FInputActionValue&) { Jump(); }
void AFSCharacter::OnJumpCompleted(const FInputActionValue&) { StopJumping(); }

void AFSCharacter::OnAttack(const FInputActionValue&)
{
	if (AbilitySystem) { AbilitySystem->TryActivateAbilityByClass(UFSAbility_LightAttack::StaticClass()); }
}

void AFSCharacter::OnDash(const FInputActionValue&)
{
	if (AbilitySystem) { AbilitySystem->TryActivateAbilityByClass(UFSAbility_Dash::StaticClass()); }
}

void AFSCharacter::OnKiChargeStarted(const FInputActionValue&)
{
	if (AbilitySystem) { AbilitySystem->TryActivateAbilityByClass(UFSAbility_KiCharge::StaticClass()); }
}

void AFSCharacter::OnKiChargeCompleted(const FInputActionValue&)
{
	if (AbilitySystem)
	{
		FGameplayTagContainer CancelTags(FFSTags::KiCharge());
		AbilitySystem->CancelAbilities(&CancelTags);
	}
}

void AFSCharacter::OnGuard(const FInputActionValue&)
{
	if (AbilitySystem) { AbilitySystem->TryActivateAbilityByClass(UFSAbility_Guard::StaticClass()); }
}

// ---------------------------------------------------------------------------
// Locomotion anim (S9 2c): while moving on the ground the retargeted Brawler walk
// cycle (AbilityAnims.json "locomotion") layers over ABP locomotion; restarted only
// when the direction flips (forward vs backward relative to the controller view).
// ---------------------------------------------------------------------------

void AFSCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	DriveLocomotionAnim();
}

void AFSCharacter::DriveLocomotionAnim()
{
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	if (!Move || !Move->IsMovingOnGround()) { LastWalkAnim = nullptr; return; }
	FVector Vel = GetVelocity();
	Vel.Z = 0.f;
	if (Vel.Size() < FSTuning::WalkSpeed * 0.4f) { LastWalkAnim = nullptr; return; }
	const FRotator ViewYaw(0.f, Controller ? Controller->GetControlRotation().Yaw : GetActorRotation().Yaw, 0.f);
	const bool bBackward = FVector::DotProduct(Vel.GetSafeNormal(), ViewYaw.RotateVector(FVector::ForwardVector)) < 0.f;
	UAnimSequenceBase* Clip = GetWalkAnim(bBackward);
	if (Clip && Clip != LastWalkAnim)
	{
		LastWalkAnim = Clip;
		PlayOneShot(Clip);
	}
}

// ---------------------------------------------------------------------------
// Combat helpers
// ---------------------------------------------------------------------------

int32 AFSCharacter::AdvanceCombo(float Now)
{
	const bool bContinue = ComboIndex >= 0 && (Now - LastComboTime) <= FSTuning::LightComboWindow
		&& ComboIndex < FSTuning::LightComboLength - 1;
	ComboIndex = bContinue ? ComboIndex + 1 : 0;
	LastComboTime = Now;
	return ComboIndex;
}

UAnimSequenceBase* AFSCharacter::GetAttackAnim(int32 Index) const
{
	// Retargeted Brawler clips win when AbilityAnims.json binds the light string; else legacy Manny anims.
	if (const TArray<UAnimSequenceBase*>* Combo = FSAnimConfig::Get().Combos.Find(TEXT("Ability.Melee.Light")))
	{
		if (Combo->Num() > 0) { return (*Combo)[FMath::Abs(Index) % Combo->Num()]; }
	}
	if (AttackAnims.Num() == 0) { return nullptr; }
	return AttackAnims[FMath::Abs(Index) % AttackAnims.Num()];
}

UAnimSequenceBase* AFSCharacter::GetDashAnim() const
{
	return FSAnimConfig::Get().Singles.FindRef(TEXT("Ability.Dash"));
}

UAnimSequenceBase* AFSCharacter::GetHitReactionAnim(bool bFrontHit) const
{
	return FSAnimConfig::Get().Reactions.FindRef(bFrontHit ? TEXT("hit_front") : TEXT("hit_back"));
}

UAnimSequenceBase* AFSCharacter::GetGuardAnim() const
{
	return FSAnimConfig::Get().Singles.FindRef(TEXT("Ability.Guard"));
}

UAnimSequenceBase* AFSCharacter::GetWalkAnim(bool bBackward) const
{
	return FSAnimConfig::Get().Locomotion.FindRef(bBackward ? TEXT("walk_back") : TEXT("walk_forward"));
}

void AFSCharacter::PlayOneShot(UAnimSequenceBase* Anim, float PlayRate)
{
	if (!Anim || !GetMesh()) { return; }
	++AnimPlayCounts.FindOrAdd(Anim->GetFName());
	// ABP_Unarmed contains a DefaultSlot node, so a dynamic slot montage layers the clip over locomotion.
	if (UAnimInstance* AnimInstance = GetMesh()->GetAnimInstance())
	{
		AnimInstance->PlaySlotAnimationAsDynamicMontage(Anim, FSCharacterAssets::AttackSlot, 0.1f, 0.15f, PlayRate);
	}
	else
	{
		GetMesh()->PlayAnimation(Anim, false);
	}
}

// ---------------------------------------------------------------------------
// Test harness numbers
// ---------------------------------------------------------------------------

bool AFSCharacter::GetDebugNumber(const FString& Key, double& Out) const
{
	const FVector Loc = GetActorLocation();
	if (Key == TEXT("loc.x")) { Out = Loc.X; return true; }
	if (Key == TEXT("loc.y")) { Out = Loc.Y; return true; }
	if (Key == TEXT("loc.z")) { Out = Loc.Z; return true; }
	if (Key == TEXT("speed")) { Out = GetVelocity().Size(); return true; }
	if (Key == TEXT("facing.yaw")) { Out = GetActorRotation().Yaw; return true; }
	if (Key == TEXT("grounded"))
	{
		Out = (GetCharacterMovement() && GetCharacterMovement()->IsMovingOnGround()) ? 1.0 : 0.0;
		return true;
	}
	if (Key == TEXT("height"))
	{
		// Top of the skeletal mesh bounds minus the feet (capsule bottom), in cm.
		const USkeletalMeshComponent* SkelMesh = GetMesh();
		if (!SkelMesh) { return false; }
		const double Top = SkelMesh->Bounds.Origin.Z + SkelMesh->Bounds.BoxExtent.Z;
		const double Feet = Loc.Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Out = Top - Feet;
		return true;
	}
	if (Key == TEXT("combo")) { Out = ComboIndex + 1; return true; }
	if (Key == TEXT("hits_dealt")) { Out = HitsDealt; return true; }
	if (Key == TEXT("hits_taken")) { Out = HitsTaken; return true; }
	if (Key.StartsWith(TEXT("anim."))) { Out = AnimPlayCounts.FindRef(FName(*Key.RightChop(5))); return true; }

	if (Key.StartsWith(TEXT("attr.")))
	{
		const UFSAttributeSet* A = AbilitySystem ? AbilitySystem->GetSet<UFSAttributeSet>() : Attributes.Get();
		if (!A) { return false; }
		const FString Name = Key.RightChop(5);
		if (Name == TEXT("Health")) { Out = A->GetHealth(); return true; }
		if (Name == TEXT("MaxHealth")) { Out = A->GetMaxHealth(); return true; }
		if (Name == TEXT("Ki")) { Out = A->GetKi(); return true; }
		if (Name == TEXT("MaxKi")) { Out = A->GetMaxKi(); return true; }
		if (Name == TEXT("Stamina")) { Out = A->GetStamina(); return true; }
		if (Name == TEXT("MaxStamina")) { Out = A->GetMaxStamina(); return true; }
		return false;
	}
	if (Key.StartsWith(TEXT("tag.")))
	{
		const FGameplayTag Tag = FFSTags::Get(*Key.RightChop(4));
		Out = (AbilitySystem && Tag.IsValid() && AbilitySystem->HasMatchingGameplayTag(Tag)) ? 1.0 : 0.0;
		return true;
	}
	return false;
}
