#include "FSAttributeSet.h"

#include "GameplayEffectExtension.h"
#include "FSTuning.h"

UFSAttributeSet::UFSAttributeSet()
{
	InitHealth(FSTuning::MaxHealth);
	InitMaxHealth(FSTuning::MaxHealth);
	InitKi(FSTuning::StartKi);
	InitMaxKi(FSTuning::MaxKi);
	InitStamina(FSTuning::MaxStamina);
	InitMaxStamina(FSTuning::MaxStamina);
}

void UFSAttributeSet::PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue)
{
	Super::PreAttributeChange(Attribute, NewValue);
	if (Attribute == GetHealthAttribute()) { NewValue = ClampToRange(NewValue, GetMaxHealth()); }
	else if (Attribute == GetKiAttribute()) { NewValue = ClampToRange(NewValue, GetMaxKi()); }
	else if (Attribute == GetStaminaAttribute()) { NewValue = ClampToRange(NewValue, GetMaxStamina()); }
}

void UFSAttributeSet::PostGameplayEffectExecute(const FGameplayEffectModCallbackData& Data)
{
	Super::PostGameplayEffectExecute(Data);
	// Instant effects change the BASE value, which PreAttributeChange does not clamp.
	if (Data.EvaluatedData.Attribute == GetHealthAttribute()) { SetHealth(ClampToRange(GetHealth(), GetMaxHealth())); }
	else if (Data.EvaluatedData.Attribute == GetKiAttribute()) { SetKi(ClampToRange(GetKi(), GetMaxKi())); }
	else if (Data.EvaluatedData.Attribute == GetStaminaAttribute()) { SetStamina(ClampToRange(GetStamina(), GetMaxStamina())); }
}
