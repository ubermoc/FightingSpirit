#include "FSAbilities.h"

#include "AbilitySystemComponent.h"
#include "AbilitySystemInterface.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "TimerManager.h"
#include "FSAttributeSet.h"
#include "FSCharacter.h"
#include "FSPropTarget.h"
#include "FSTags.h"
#include "FSTuning.h"

namespace
{
	FGameplayModifierInfo MakeSetByCallerMod(const FGameplayAttribute& Attribute, const FGameplayTag& DataTag)
	{
		FSetByCallerFloat SetByCaller;
		SetByCaller.DataTag = DataTag;
		FGameplayModifierInfo Mod;
		Mod.Attribute = Attribute;
		Mod.ModifierOp = EGameplayModOp::AddBase;
		Mod.ModifierMagnitude = FGameplayEffectModifierMagnitude(SetByCaller);
		return Mod;
	}

	FGameplayModifierInfo MakeConstantMod(const FGameplayAttribute& Attribute, float Value)
	{
		FGameplayModifierInfo Mod;
		Mod.Attribute = Attribute;
		Mod.ModifierOp = EGameplayModOp::AddBase;
		Mod.ModifierMagnitude = FGameplayEffectModifierMagnitude(FScalableFloat(Value));
		return Mod;
	}
}

// ---------------------------------------------------------------------------
// Effects
// ---------------------------------------------------------------------------

UFSGE_Damage::UFSGE_Damage()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;
	Modifiers.Add(MakeSetByCallerMod(UFSAttributeSet::GetHealthAttribute(), FFSTags::DataDamage()));
}

UFSGE_StaminaCost::UFSGE_StaminaCost()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;
	Modifiers.Add(MakeSetByCallerMod(UFSAttributeSet::GetStaminaAttribute(), FFSTags::DataCost()));
}

UFSGE_StaminaRegen::UFSGE_StaminaRegen()
{
	DurationPolicy = EGameplayEffectDurationType::Infinite;
	Period = FScalableFloat(FSTuning::StaminaRegenPeriod);
	bExecutePeriodicEffectOnApplication = false;
	Modifiers.Add(MakeConstantMod(UFSAttributeSet::GetStaminaAttribute(), FSTuning::StaminaRegenPerTick));
}

UFSGE_KiCharge::UFSGE_KiCharge()
{
	DurationPolicy = EGameplayEffectDurationType::Infinite;
	Period = FScalableFloat(FSTuning::KiChargePeriod);
	bExecutePeriodicEffectOnApplication = false;
	Modifiers.Add(MakeConstantMod(UFSAttributeSet::GetKiAttribute(), FSTuning::KiChargePerTick));
}

// ---------------------------------------------------------------------------
// Base ability
// ---------------------------------------------------------------------------

UFSGameplayAbility::UFSGameplayAbility()
{
	InstancingPolicy = EGameplayAbilityInstancingPolicy::InstancedPerActor;
	NetExecutionPolicy = EGameplayAbilityNetExecutionPolicy::LocalPredicted;
}

AFSCharacter* UFSGameplayAbility::GetFSCharacter(const FGameplayAbilityActorInfo* ActorInfo) const
{
	return ActorInfo ? Cast<AFSCharacter>(ActorInfo->AvatarActor.Get()) : nullptr;
}

void UFSGameplayAbility::EndAfter(float Seconds)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, false);
		return;
	}
	World->GetTimerManager().SetTimer(EndTimer, FTimerDelegate::CreateWeakLambda(this, [this]()
	{
		if (IsActive())
		{
			EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, false);
		}
	}), FMath::Max(Seconds, 0.01f), false);
}

// ---------------------------------------------------------------------------
// Dash
// ---------------------------------------------------------------------------

UFSAbility_Dash::UFSAbility_Dash()
{
	SetAssetTags(FGameplayTagContainer(FFSTags::Dash()));
	ActivationOwnedTags.AddTag(FFSTags::StateDashing());
	ActivationBlockedTags.AddTag(FFSTags::StateCharging());
}

bool UFSAbility_Dash::CheckCost(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	FGameplayTagContainer* OptionalRelevantTags) const
{
	if (!Super::CheckCost(Handle, ActorInfo, OptionalRelevantTags)) { return false; }
	const UAbilitySystemComponent* ASC = ActorInfo ? ActorInfo->AbilitySystemComponent.Get() : nullptr;
	const UFSAttributeSet* Attr = ASC ? ASC->GetSet<UFSAttributeSet>() : nullptr;
	return Attr && Attr->GetStamina() >= FSTuning::DashStaminaCost;
}

void UFSAbility_Dash::ApplyCost(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo) const
{
	Super::ApplyCost(Handle, ActorInfo, ActivationInfo);
	UAbilitySystemComponent* ASC = ActorInfo ? ActorInfo->AbilitySystemComponent.Get() : nullptr;
	if (!ASC) { return; }
	FGameplayEffectSpecHandle Spec = ASC->MakeOutgoingSpec(UFSGE_StaminaCost::StaticClass(), 1.f, ASC->MakeEffectContext());
	if (Spec.IsValid())
	{
		Spec.Data->SetSetByCallerMagnitude(FFSTags::DataCost(), -FSTuning::DashStaminaCost);
		ASC->ApplyGameplayEffectSpecToSelf(*Spec.Data.Get());
	}
}

void UFSAbility_Dash::ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData)
{
	if (!CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
		return;
	}
	if (AFSCharacter* Char = GetFSCharacter(ActorInfo))
	{
		FVector Dir = Char->GetLastMovementInputVector();
		Dir.Z = 0.f;
		if (Dir.SizeSquared() < KINDA_SMALL_NUMBER)
		{
			Dir = Char->GetActorForwardVector();
			Dir.Z = 0.f;
		}
		Dir = Dir.GetSafeNormal();
		Char->LaunchCharacter(Dir * FSTuning::DashSpeed, true, false);
		// Retargeted quickstep (Content/Data/AbilityAnims.json); nullptr keeps the silent dash.
		Char->PlayOneShot(Char->GetDashAnim());
	}
	EndAfter(FSTuning::DashDuration);
}

// ---------------------------------------------------------------------------
// Ki charge (held)
// ---------------------------------------------------------------------------

UFSAbility_KiCharge::UFSAbility_KiCharge()
{
	SetAssetTags(FGameplayTagContainer(FFSTags::KiCharge()));
	ActivationOwnedTags.AddTag(FFSTags::StateCharging());
	ActivationBlockedTags.AddTag(FFSTags::StateAttacking());
	ActivationBlockedTags.AddTag(FFSTags::StateDashing());
}

void UFSAbility_KiCharge::ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData)
{
	if (!CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
		return;
	}
	if (AFSCharacter* Char = GetFSCharacter(ActorInfo))
	{
		if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
		{
			SavedWalkSpeed = Move->MaxWalkSpeed;
			Move->MaxWalkSpeed = 0.f;   // rooted while charging
		}
	}
	if (UAbilitySystemComponent* ASC = ActorInfo->AbilitySystemComponent.Get())
	{
		ChargeEffect = ASC->ApplyGameplayEffectToSelf(GetDefault<UFSGE_KiCharge>(), 1.f, ASC->MakeEffectContext());
	}
	// Stays active until the input is released (CancelAbility from the character).
}

void UFSAbility_KiCharge::EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled)
{
	if (ActorInfo)
	{
		if (UAbilitySystemComponent* ASC = ActorInfo->AbilitySystemComponent.Get())
		{
			if (ChargeEffect.IsValid()) { ASC->RemoveActiveGameplayEffect(ChargeEffect); }
		}
		if (AFSCharacter* Char = GetFSCharacter(ActorInfo))
		{
			if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
			{
				if (SavedWalkSpeed > 0.f) { Move->MaxWalkSpeed = SavedWalkSpeed; }
			}
		}
	}
	ChargeEffect = FActiveGameplayEffectHandle();
	SavedWalkSpeed = 0.f;
	Super::EndAbility(Handle, ActorInfo, ActivationInfo, bReplicateEndAbility, bWasCancelled);
}

// ---------------------------------------------------------------------------
// Light attack
// ---------------------------------------------------------------------------

UFSAbility_LightAttack::UFSAbility_LightAttack()
{
	SetAssetTags(FGameplayTagContainer(FFSTags::MeleeLight()));
	ActivationOwnedTags.AddTag(FFSTags::StateAttacking());
	// Attacking out of a ki charge interrupts the charge (instead of being blocked by it): a release
	// of KiCharge and an Attack press arriving in the same input frame must still swing.
	CancelAbilitiesWithTag.AddTag(FFSTags::KiCharge());
	// A press during the swing starts the next hit of the string (restarts this instance);
	// without this, presses inside LightAttackDuration are rejected and the combo never advances.
	bRetriggerInstancedAbility = true;
}

void UFSAbility_LightAttack::ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData)
{
	if (!CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
		return;
	}
	AFSCharacter* Char = GetFSCharacter(ActorInfo);
	UWorld* World = Char ? Char->GetWorld() : nullptr;
	if (!Char || !World)
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
		return;
	}

	const int32 HitIndex = Char->AdvanceCombo(World->GetTimeSeconds());
	Char->PlayOneShot(Char->GetAttackAnim(HitIndex));

	// Forward sphere sweep from the chest.
	FVector Forward = Char->GetActorForwardVector();
	Forward.Z = 0.f;
	Forward = Forward.GetSafeNormal();
	const float CapsuleRadius = Char->GetCapsuleComponent() ? Char->GetCapsuleComponent()->GetScaledCapsuleRadius() : 34.f;
	const FVector Start = Char->GetActorLocation() + Forward * CapsuleRadius;
	const FVector End = Start + Forward * FSTuning::LightRange;
	TArray<FHitResult> Hits;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(FSLightAttack), false, Char);
	World->SweepMultiByObjectType(Hits, Start, End, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn),
		FCollisionShape::MakeSphere(FSTuning::LightRadius), Params);

	UAbilitySystemComponent* SourceASC = ActorInfo->AbilitySystemComponent.Get();
	TSet<AActor*> Done;
	for (const FHitResult& Hit : Hits)
	{
		AActor* Target = Hit.GetActor();
		if (!Target || Target == Char || Done.Contains(Target)) { continue; }
		Done.Add(Target);
		IAbilitySystemInterface* AsiTarget = Cast<IAbilitySystemInterface>(Target);
		UAbilitySystemComponent* TargetASC = AsiTarget ? AsiTarget->GetAbilitySystemComponent() : nullptr;
		if (!TargetASC || !SourceASC) { continue; }

		FGameplayEffectSpecHandle Spec = SourceASC->MakeOutgoingSpec(UFSGE_Damage::StaticClass(), 1.f, SourceASC->MakeEffectContext());
		if (Spec.IsValid())
		{
			Spec.Data->SetSetByCallerMagnitude(FFSTags::DataDamage(), -FSTuning::LightDamage);
			SourceASC->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), TargetASC);
		}
		Char->NotifyHitDealt();
		if (AFSCharacter* Victim = Cast<AFSCharacter>(Target))
		{
			Victim->NotifyHitTaken();
			FVector Push = Victim->GetActorLocation() - Char->GetActorLocation();
			Push.Z = 0.f;
			Push = Push.GetSafeNormal();
			if (Push.IsNearlyZero()) { Push = Forward; }
			Victim->LaunchCharacter(Push * FSTuning::LightKnockback, true, false);
			// S9 (2c): the victim reacts with the retargeted Hit_F/Hit_B clip - front when the
			// attacker stands where the victim faces (AbilityAnims.json "reactions"); unconfigured
			// stays silent like the rest of the anim wiring.
			const bool bFrontHit = FVector::DotProduct(Victim->GetActorForwardVector(), -Push) >= 0.f;
			Victim->PlayOneShot(Victim->GetHitReactionAnim(bFrontHit));
		}
		else if (AFSPropTarget* Prop = Cast<AFSPropTarget>(Target))
		{
			// S6: training prop registers the hit (counter + wobble); damage already went through
			// its ASC above, knockback/anim do not apply to a static prop.
			FVector Push = Prop->GetActorLocation() - Char->GetActorLocation();
			Push.Z = 0.f;
			if (Push.IsNearlyZero()) { Push = Forward; }
			Prop->OnHitTaken(Push);
		}
	}

	EndAfter(FSTuning::LightAttackDuration);
}

// ---------------------------------------------------------------------------
// Guard (S9 2c, owner 2026-12-13): free short stance that plays the retargeted
// Guard_Idle clip (AbilityAnims.json "Ability.Guard"); unconfigured stays silent.
// ---------------------------------------------------------------------------

UFSAbility_Guard::UFSAbility_Guard()
{
	SetAssetTags(FGameplayTagContainer(FFSTags::Guard()));
}

void UFSAbility_Guard::ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData)
{
	if (!CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
		return;
	}
	if (AFSCharacter* Char = GetFSCharacter(ActorInfo))
	{
		Char->PlayOneShot(Char->GetGuardAnim());
	}
	EndAfter(FSTuning::GuardDuration);
}
