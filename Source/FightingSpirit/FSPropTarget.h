#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AbilitySystemInterface.h"
#include "FSPropTarget.generated.h"

class UAbilitySystemComponent;
class UFSAttributeSet;
class UCapsuleComponent;
class UPrimitiveComponent;

/**
 * S6 (owner 2026-12-13): training prop that registers hits through GAS. Area objects marked
 * "gas_target": <health> (Content/Data/Areas/*.json) get an invisible hit-proxy capsule spawned
 * by AFSAreaBuilder at the object's centre; the LightAttack sweep already finds it (Pawn channel,
 * IAbilitySystemInterface), so damage flows through the same UFSGE_Damage path as fighters.
 * On a hit the prop counts it (hits_taken) and wobbles the linked visual component; after
 * FSTuning::PropRegenDelay quiet seconds the health regenerates, so scenarios can assert
 * damage AND reset. Harness keys (actor.<Name>.<key>): hits_taken attr.Health attr.MaxHealth.
 */
UCLASS()
class FIGHTINGSPIRIT_API AFSPropTarget : public AActor, public IAbilitySystemInterface
{
	GENERATED_BODY()

public:
	AFSPropTarget();

	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	/** Builder: sets the gas_target health and sizes the hit capsule from the object's bounding size. */
	void Setup(float InHealth, const FVector& InSize);
	/** Builder: links the named visual component so hits wobble it (a few cm, damped). */
	void SetVisualComponent(UPrimitiveComponent* Comp);
	/** Light attack landed: counts the hit and starts the wobble along Push (normalised, Z = 0). */
	void OnHitTaken(const FVector& Push);

	/** Damped wobble step of the linked visual (Tick calls it; public so unit tests can drive it). */
	void TickHitReaction(float DeltaTime);

	/** Harness numbers: hits_taken wobble_peak visual_offset attr.Health attr.MaxHealth loc.x loc.y loc.z.
	 *  wobble_peak = largest cm the visual REALLY moved off its rest spot (0 if the move was refused). */
	bool GetDebugNumber(const FString& Key, double& Out) const;

protected:
	virtual void PostInitializeComponents() override;
	virtual void Tick(float DeltaTime) override;

private:
	void InitGas();

	UPROPERTY(VisibleAnywhere, Category = "Abilities") TObjectPtr<UAbilitySystemComponent> AbilitySystem;
	UPROPERTY() TObjectPtr<UFSAttributeSet> Attributes;
	UPROPERTY(VisibleAnywhere, Category = "Hit") TObjectPtr<UCapsuleComponent> HitBox;

	float GasHealth = -1.f;        // < 0 until Setup()
	FVector GasSize = FVector(60.f);
	bool bInitialized = false;
	float InitialHealth = 0.f;
	int32 HitsTaken = 0;
	float LastHitTime = -1000.f;
	float WobbleTime = 0.f;
	FVector WobbleDir = FVector::ZeroVector;
	float WobblePeak = 0.f;
	TWeakObjectPtr<UPrimitiveComponent> Visual;
	FVector VisualBaseRelLoc = FVector::ZeroVector;
	bool bVisualOffset = false;
};