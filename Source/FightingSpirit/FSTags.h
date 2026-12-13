#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"

/** Native gameplay tags (declared in Config/DefaultGameplayTags.ini as well). */
struct FFSTags
{
	static FGameplayTag Get(const TCHAR* Name) { return FGameplayTag::RequestGameplayTag(FName(Name)); }

	static FGameplayTag MeleeLight() { return Get(TEXT("Ability.Melee.Light")); }
	static FGameplayTag Dash() { return Get(TEXT("Ability.Dash")); }
	static FGameplayTag KiCharge() { return Get(TEXT("Ability.Ki.Charge")); }
	static FGameplayTag StateAttacking() { return Get(TEXT("State.Attacking")); }
	static FGameplayTag StateDashing() { return Get(TEXT("State.Dashing")); }
	static FGameplayTag StateCharging() { return Get(TEXT("State.Charging")); }
	static FGameplayTag DataCost() { return Get(TEXT("Data.Cost")); }
	static FGameplayTag DataDamage() { return Get(TEXT("Data.Damage")); }
};
