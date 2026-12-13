#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "FSAttributeSet.generated.h"

#define FS_ATTRIBUTE_ACCESSORS(ClassName, PropertyName) \
	GAMEPLAYATTRIBUTE_PROPERTY_GETTER(ClassName, PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_GETTER(PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_SETTER(PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_INITTER(PropertyName)

/**
 * Fighter attributes (GAS). Sparking-style resources:
 *  Health  - knocked out at 0.
 *  Ki      - spent by ki techniques, refilled by holding Ki Charge.
 *  Stamina - spent by dashes / guard, regenerates on its own.
 * Max* attributes clamp their current value. Tuning numbers live in FSTuning.h.
 */
UCLASS()
class FIGHTINGSPIRIT_API UFSAttributeSet : public UAttributeSet
{
	GENERATED_BODY()

public:
	UFSAttributeSet();

	UPROPERTY(BlueprintReadOnly, Category = "Attributes") FGameplayAttributeData Health;
	FS_ATTRIBUTE_ACCESSORS(UFSAttributeSet, Health)
	UPROPERTY(BlueprintReadOnly, Category = "Attributes") FGameplayAttributeData MaxHealth;
	FS_ATTRIBUTE_ACCESSORS(UFSAttributeSet, MaxHealth)
	UPROPERTY(BlueprintReadOnly, Category = "Attributes") FGameplayAttributeData Ki;
	FS_ATTRIBUTE_ACCESSORS(UFSAttributeSet, Ki)
	UPROPERTY(BlueprintReadOnly, Category = "Attributes") FGameplayAttributeData MaxKi;
	FS_ATTRIBUTE_ACCESSORS(UFSAttributeSet, MaxKi)
	UPROPERTY(BlueprintReadOnly, Category = "Attributes") FGameplayAttributeData Stamina;
	FS_ATTRIBUTE_ACCESSORS(UFSAttributeSet, Stamina)
	UPROPERTY(BlueprintReadOnly, Category = "Attributes") FGameplayAttributeData MaxStamina;
	FS_ATTRIBUTE_ACCESSORS(UFSAttributeSet, MaxStamina)

	virtual void PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue) override;
	virtual void PostGameplayEffectExecute(const struct FGameplayEffectModCallbackData& Data) override;

	/** Pure clamp used by both callbacks; unit-tested. */
	static float ClampToRange(float Value, float Max) { return FMath::Clamp(Value, 0.f, FMath::Max(0.f, Max)); }
};
