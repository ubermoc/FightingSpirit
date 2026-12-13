#include "FSPropTarget.h"

#include "AbilitySystemComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "FSAttributeSet.h"
#include "FSTuning.h"

AFSPropTarget::AFSPropTarget()
{
	// Wobble + health regen live in Tick; AActor defaults bCanEverTick to false, and
	// bStartWithTickEnabled alone does nothing without it.
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	HitBox = CreateDefaultSubobject<UCapsuleComponent>(TEXT("HitBox"));
	HitBox->SetupAttachment(RootComponent);
	// Invisible hit proxy: the LightAttack sweep is SweepMultiByObjectType(ECC_Pawn), which matches
	// the component's OBJECT TYPE (not channel responses), so the proxy must be ObjectType Pawn -
	// the same reason the dummy character capsules are found.
	HitBox->SetCollisionObjectType(ECC_Pawn);
	HitBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	HitBox->SetCollisionResponseToAllChannels(ECR_Ignore);
	HitBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	Attributes = CreateDefaultSubobject<UFSAttributeSet>(TEXT("Attributes"));
}

UAbilitySystemComponent* AFSPropTarget::GetAbilitySystemComponent() const
{
	return AbilitySystem;
}

void AFSPropTarget::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	if (GasHealth >= 0.f) { InitGas(); }
}

void AFSPropTarget::InitGas()
{
	if (bInitialized) { return; }
	bInitialized = true;
	AbilitySystem->InitAbilityActorInfo(this, this);
	InitialHealth = GasHealth;
	AbilitySystem->SetNumericAttributeBase(UFSAttributeSet::GetHealthAttribute(), InitialHealth);
}

void AFSPropTarget::Setup(float InHealth, const FVector& InSize)
{
	GasHealth = InHealth;
	GasSize = InSize;
	const float Radius = FMath::Clamp(FMath::Min(InSize.X, InSize.Y) * 0.5f, 10.f, 60.f);
	const float Half = FMath::Clamp(InSize.Z * 0.5f, 10.f, 200.f);
	HitBox->SetCapsuleSize(Radius, Half);
	if (!bInitialized && GetWorld()) { InitGas(); }
}

void AFSPropTarget::SetVisualComponent(UPrimitiveComponent* Comp)
{
	Visual = Comp;
	bVisualOffset = false;
	// R51 bug: the builder spawns area meshes Static, and USceneComponent refuses to move a registered
	// Static component in an initialized game world (CheckStaticMobilityAndWarn: "has to be 'Movable'
	// if you'd like to move") - the wobble never moved the bag/posts/dummy and spammed ~220 PIE
	// warnings per suite run. The wobbled visual must be Movable (SetMobility re-registers safely).
	if (Comp && Comp->Mobility != EComponentMobility::Movable) { Comp->SetMobility(EComponentMobility::Movable); }
}

void AFSPropTarget::OnHitTaken(const FVector& Push)
{
	++HitsTaken;
	LastHitTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	WobbleTime = FSTuning::PropWobbleDuration;
	WobbleDir = Push.GetSafeNormal();
	if (WobbleDir.IsNearlyZero()) { WobbleDir = FVector::ForwardVector; }
}

void AFSPropTarget::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bInitialized) { return; }

	TickHitReaction(DeltaTime);

	// Reset: health regenerates once the prop has been quiet for PropRegenDelay seconds.
	if (const UFSAttributeSet* A = AbilitySystem->GetSet<UFSAttributeSet>())
	{
		const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
		if (Now - LastHitTime >= FSTuning::PropRegenDelay && A->GetHealth() < InitialHealth)
		{
			AbilitySystem->SetNumericAttributeBase(UFSAttributeSet::GetHealthAttribute(),
				FMath::Min(InitialHealth, A->GetHealth() + FSTuning::PropRegenPerSecond * DeltaTime));
		}
	}
}

void AFSPropTarget::TickHitReaction(float DeltaTime)
{
	// Hit reaction: a few cm of damped wobble on the linked visual component.
	if (WobbleTime > 0.f)
	{
		WobbleTime = FMath::Max(0.f, WobbleTime - DeltaTime);
		if (UPrimitiveComponent* Comp = Visual.Get())
		{
			if (!bVisualOffset) { VisualBaseRelLoc = Comp->GetRelativeLocation(); bVisualOffset = true; }
			const float K = WobbleTime / FSTuning::PropWobbleDuration;
			Comp->SetRelativeLocation(VisualBaseRelLoc + WobbleDir * (FSTuning::PropWobbleAmp * K * FMath::Sin(WobbleTime * 30.f)));
			// Measured from where the component actually IS, so a refused move (Static) reads 0.
			WobblePeak = FMath::Max(WobblePeak, (float)FVector::Dist(Comp->GetRelativeLocation(), VisualBaseRelLoc));
		}
	}
	else if (bVisualOffset)
	{
		if (UPrimitiveComponent* Comp = Visual.Get()) { Comp->SetRelativeLocation(VisualBaseRelLoc); }
		bVisualOffset = false;
	}
}

bool AFSPropTarget::GetDebugNumber(const FString& Key, double& Out) const
{
	const FVector Loc = GetActorLocation();
	if (Key == TEXT("loc.x")) { Out = Loc.X; return true; }
	if (Key == TEXT("loc.y")) { Out = Loc.Y; return true; }
	if (Key == TEXT("loc.z")) { Out = Loc.Z; return true; }
	if (Key == TEXT("hits_taken")) { Out = HitsTaken; return true; }
	if (Key == TEXT("wobble_peak")) { Out = WobblePeak; return true; }
	if (Key == TEXT("visual_offset"))
	{
		const UPrimitiveComponent* Comp = Visual.Get();
		Out = (Comp && bVisualOffset) ? FVector::Dist(Comp->GetRelativeLocation(), VisualBaseRelLoc) : 0.0;
		return true;
	}
	if (Key.StartsWith(TEXT("attr.")))
	{
		const UFSAttributeSet* A = AbilitySystem ? AbilitySystem->GetSet<UFSAttributeSet>() : Attributes.Get();
		if (!A) { return false; }
		const FString Name = Key.RightChop(5);
		if (Name == TEXT("Health")) { Out = A->GetHealth(); return true; }
		if (Name == TEXT("MaxHealth")) { Out = A->GetMaxHealth(); return true; }
		return false;
	}
	return false;
}