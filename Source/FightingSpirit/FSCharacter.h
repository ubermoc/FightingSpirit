#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "FSCharacter.generated.h"

class UAbilitySystemComponent;
class UFSAttributeSet;
class USpringArmComponent;
class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class UAnimSequenceBase;
struct FInputActionValue;

/**
 * The fighter. Player and training dummies use the same class (a dummy is simply
 * not possessed). Test body: the UE5 Manny mannequin (~180 cm) with ABP_Unarmed.
 *
 * All gameplay actions go through GAS abilities (FSAbilities.h); input is built at
 * runtime (no .uasset input assets) and the test harness injects input through the
 * same Enhanced Input actions a player uses (GetInputActionByName).
 */
UCLASS()
class FIGHTINGSPIRIT_API AFSCharacter : public ACharacter, public IAbilitySystemInterface
{
	GENERATED_BODY()

public:
	AFSCharacter();

	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;
	UFSAttributeSet* GetAttributes() const { return Attributes; }

	/** Input action by name ("Move", "Look", "Jump", "Attack", "Dash", "KiCharge"); used by the test harness. */
	UInputAction* GetInputActionByName(FName Name) const;

	/**
	 * Numbers the test harness can check (debug_state). Keys: loc.x loc.y loc.z speed facing.yaw grounded
	 * height (feet to top of head, cm) attr.<Health|MaxHealth|Ki|MaxKi|Stamina|MaxStamina>
	 * tag.<Gameplay.Tag> combo hits_dealt hits_taken anim.<AnimName> (how many times this clip
	 * has been played; 0 when never). Returns false for unknown keys.
	 */
	bool GetDebugNumber(const FString& Key, double& Out) const;

	// --- called by abilities ---
	int32 AdvanceCombo(float Now);   // returns the 0-based hit index of this swing
	void PlayOneShot(UAnimSequenceBase* Anim, float PlayRate = 1.f);
	/** Light string hit `Index`; retargeted Brawler clip from Content/Data/AbilityAnims.json when present, else legacy Manny anims. */
	UAnimSequenceBase* GetAttackAnim(int32 Index) const;
	/** Clip the Dash ability plays (AbilityAnims.json "Ability.Dash"); nullptr when unconfigured. */
	UAnimSequenceBase* GetDashAnim() const;
	/** Victim react clip (AbilityAnims.json "reactions"): front when the hit came from in front, else back. */
	UAnimSequenceBase* GetHitReactionAnim(bool bFrontHit) const;
	/** Guard stance clip (AbilityAnims.json "Ability.Guard"); nullptr when unconfigured. */
	UAnimSequenceBase* GetGuardAnim() const;
	/** Walk cycle clip (AbilityAnims.json "locomotion") for forward/backward ground movement. */
	UAnimSequenceBase* GetWalkAnim(bool bBackward) const;
	/** Picks and starts the bound walk clip while moving on the ground (called from Tick; unit-testable). */
	void DriveLocomotionAnim();
	void NotifyHitDealt() { ++HitsDealt; }
	void NotifyHitTaken() { ++HitsTaken; }

	/** Binds the ASC to this actor (owner = avatar = this), grants Dash/KiCharge/LightAttack and starts stamina regen once. */
	void InitAbilitySystem();

protected:
	virtual void Tick(float DeltaTime) override;
	virtual void BeginPlay() override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void PawnClientRestart() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

private:
	void BuildInput();
	void AddMappingContextToController();
	void OnMove(const FInputActionValue& Value);
	void OnLook(const FInputActionValue& Value);
	void OnJumpStarted(const FInputActionValue& Value);
	void OnJumpCompleted(const FInputActionValue& Value);
	void OnAttack(const FInputActionValue& Value);
	void OnDash(const FInputActionValue& Value);
	void OnKiChargeStarted(const FInputActionValue& Value);
	void OnKiChargeCompleted(const FInputActionValue& Value);
	void OnGuard(const FInputActionValue& Value);

	UPROPERTY(VisibleAnywhere, Category = "Abilities") TObjectPtr<UAbilitySystemComponent> AbilitySystem;
	UPROPERTY() TObjectPtr<UFSAttributeSet> Attributes;
	UPROPERTY(VisibleAnywhere, Category = "Camera") TObjectPtr<USpringArmComponent> CameraBoom;
	UPROPERTY(VisibleAnywhere, Category = "Camera") TObjectPtr<UCameraComponent> FollowCamera;

	UPROPERTY() TObjectPtr<UInputMappingContext> MappingContext;
	UPROPERTY() TMap<FName, TObjectPtr<UInputAction>> Actions;
	UPROPERTY() TArray<TObjectPtr<UAnimSequenceBase>> AttackAnims;
	/** Play counts per clip (FName -> times), exposed to scenarios as anim.<Name>. */
	TMap<FName, int32> AnimPlayCounts;
	/** Walk clip currently layered by DriveLocomotionAnim (restarted only when the direction changes). */
	UAnimSequenceBase* LastWalkAnim = nullptr;

	bool bAbilitiesGranted = false;
	int32 ComboIndex = -1;
	float LastComboTime = -100.f;
	int32 HitsDealt = 0;
	int32 HitsTaken = 0;
};
