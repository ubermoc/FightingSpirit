#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "GameplayEffect.h"
#include "FSAbilities.generated.h"

class AFSCharacter;

// ---------------------------------------------------------------------------
// Gameplay effects (configured in C++ so the AI can read and diff them)
// ---------------------------------------------------------------------------

/** Instant: Health += SetByCaller(Data.Damage). Pass a NEGATIVE magnitude to deal damage. */
UCLASS()
class FIGHTINGSPIRIT_API UFSGE_Damage : public UGameplayEffect
{
	GENERATED_BODY()
public:
	UFSGE_Damage();
};

/** Instant: Stamina += SetByCaller(Data.Cost). Pass a NEGATIVE magnitude to spend. */
UCLASS()
class FIGHTINGSPIRIT_API UFSGE_StaminaCost : public UGameplayEffect
{
	GENERATED_BODY()
public:
	UFSGE_StaminaCost();
};

/** Infinite periodic stamina regeneration (granted at spawn). */
UCLASS()
class FIGHTINGSPIRIT_API UFSGE_StaminaRegen : public UGameplayEffect
{
	GENERATED_BODY()
public:
	UFSGE_StaminaRegen();
};

/** Infinite periodic ki gain while the Ki Charge ability is held. */
UCLASS()
class FIGHTINGSPIRIT_API UFSGE_KiCharge : public UGameplayEffect
{
	GENERATED_BODY()
public:
	UFSGE_KiCharge();
};

// ---------------------------------------------------------------------------
// Abilities
// ---------------------------------------------------------------------------

UCLASS(Abstract)
class FIGHTINGSPIRIT_API UFSGameplayAbility : public UGameplayAbility
{
	GENERATED_BODY()
public:
	UFSGameplayAbility();
protected:
	AFSCharacter* GetFSCharacter(const FGameplayAbilityActorInfo* ActorInfo) const;
};

/** Burst dash along the movement input (Sparking "step"). Costs stamina. */
UCLASS()
class FIGHTINGSPIRIT_API UFSAbility_Dash : public UFSGameplayAbility
{
	GENERATED_BODY()
public:
	UFSAbility_Dash();
	virtual void ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData) override;
};

/** Hold to charge ki: roots the fighter and applies UFSGE_KiCharge until released. */
UCLASS()
class FIGHTINGSPIRIT_API UFSAbility_KiCharge : public UFSGameplayAbility
{
	GENERATED_BODY()
public:
	UFSAbility_KiCharge();
	virtual void ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData) override;
	virtual void EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled) override;
private:
	FActiveGameplayEffectHandle ChargeEffect;
	float SavedWalkSpeed = 0.f;
};

/** One hit of the light melee string: animation + forward sphere sweep + damage + knockback. */
UCLASS()
class FIGHTINGSPIRIT_API UFSAbility_LightAttack : public UFSGameplayAbility
{
	GENERATED_BODY()
public:
	UFSAbility_LightAttack();
	virtual void ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData) override;
};
