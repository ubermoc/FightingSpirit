#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "NativeGameplayTags.h"

// Native gameplay tags (also listed in Config/DefaultGameplayTags.ini for the editor).
// Native declaration guarantees the tags are valid even while class default objects are
// constructed at module load (before ini tags are guaranteed to be registered).
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_Ability_Melee_Light);
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_Ability_Dash);
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_Ability_Ki_Charge);
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_Ability_Guard);
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_State_Attacking);
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_State_Dashing);
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_State_Charging);
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_Data_Cost);
FIGHTINGSPIRIT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_Data_Damage);

/** Native gameplay tags (declared in Config/DefaultGameplayTags.ini as well). */
struct FFSTags
{
	/** Any tag by name; returns an invalid tag (no ensure) if unknown. */
	static FGameplayTag Get(const TCHAR* Name) { return FGameplayTag::RequestGameplayTag(FName(Name), false); }

	static FGameplayTag MeleeLight() { return TAG_Ability_Melee_Light; }
	static FGameplayTag Dash() { return TAG_Ability_Dash; }
	static FGameplayTag KiCharge() { return TAG_Ability_Ki_Charge; }
	static FGameplayTag Guard() { return TAG_Ability_Guard; }
	static FGameplayTag StateAttacking() { return TAG_State_Attacking; }
	static FGameplayTag StateDashing() { return TAG_State_Dashing; }
	static FGameplayTag StateCharging() { return TAG_State_Charging; }
	static FGameplayTag DataCost() { return TAG_Data_Cost; }
	static FGameplayTag DataDamage() { return TAG_Data_Damage; }
};
