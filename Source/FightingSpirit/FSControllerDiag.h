#pragma once

#include "CoreMinimal.h"

/** Gamepad bindings table + cheap on-screen diagnostics. Disable at runtime with `fs.ControllerDiag 0`. */
namespace FSInput
{
	struct FGamepadBinding { const TCHAR* KeyName; const TCHAR* Action; };

	/** Every gamepad key the fighter maps (keep in sync with AFSCharacter::BuildInput). */
	const TArray<FGamepadBinding>& GetGamepadBindings();

	/** Action for a gamepad key name (e.g. "Gamepad_FaceButton_Bottom" -> "Jump"), or empty. */
	FString DescribeGamepadKey(const FString& KeyName);

	/** One-line controls hint. */
	FString GetControlsHint();

	/** Show the hint on screen and (once) register the "Gamepad detected: <key>" listener. Idempotent. */
	void ShowControllerDiagnostics();
}
