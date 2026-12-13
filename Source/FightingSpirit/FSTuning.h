#pragma once

/**
 * Every gameplay tuning number in one place (AI rule: no magic numbers elsewhere).
 * Change a value only with evidence: write old value, new value and the measured
 * before/after into docs/build-log.md.
 */
namespace FSTuning
{
	// --- Attributes (start values = max values) ---
	constexpr float MaxHealth = 1000.f;
	constexpr float MaxKi = 100.f;
	constexpr float MaxStamina = 100.f;
	constexpr float StartKi = 30.f;

	// --- Stamina regen (infinite periodic effect) ---
	constexpr float StaminaRegenPeriod = 0.1f;   // s
	constexpr float StaminaRegenPerTick = 1.5f;  // => 15 / s

	// --- Ki charge (hold) ---
	constexpr float KiChargePeriod = 0.1f;       // s
	constexpr float KiChargePerTick = 2.5f;      // => 25 / s

	// --- Dash (Sparking burst step) ---
	constexpr float DashStaminaCost = 20.f;
	constexpr float DashSpeed = 1800.f;          // cm/s launch speed along the input direction
	constexpr float DashDuration = 0.25f;        // s the State.Dashing tag is held

	// --- Light melee string ---
	constexpr int32 LightComboLength = 3;
	constexpr float LightDamage = 40.f;
	constexpr float LightRange = 150.f;          // cm in front of the capsule
	constexpr float LightRadius = 45.f;          // cm sweep radius
	constexpr float LightComboWindow = 0.9f;     // s after a hit to continue the string
	constexpr float LightAttackDuration = 0.45f; // s State.Attacking is held per hit
	constexpr float LightKnockback = 350.f;      // cm/s pushed onto the target

	// --- Movement ---
	constexpr float WalkSpeed = 600.f;
	constexpr float JumpZVelocity = 700.f;
	constexpr float GuardDuration = 0.6f;        // s the Guard stance ability stays active

	// --- S6: GAS training props (area objects with "gas_target", AFSPropTarget) ---
	constexpr float PropWobbleAmp = 6.f;         // cm lateral wobble amplitude on a hit
	constexpr float PropWobbleDuration = 0.35f;  // s of damped wobble per hit
	constexpr float PropRegenDelay = 2.f;        // s quiet after a hit before health regenerates
	constexpr float PropRegenPerSecond = 400.f;  // hp/s while regenerating (reset for scenarios)
}
