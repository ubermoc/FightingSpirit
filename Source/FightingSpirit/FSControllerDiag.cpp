#include "FSControllerDiag.h"

#include "Engine/Engine.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"

static TAutoConsoleVariable<int32> CVarControllerDiag(TEXT("fs.ControllerDiag"), 1,
	TEXT("1 = show controls hint + 'Gamepad detected' messages, 0 = off"), ECVF_Default);

namespace FSInput
{
	const TArray<FGamepadBinding>& GetGamepadBindings()
	{
		static const TArray<FGamepadBinding> Table = {
			{ TEXT("Gamepad_Left2D"),               TEXT("Move") },
			{ TEXT("Gamepad_Right2D"),              TEXT("Look") },
			{ TEXT("Gamepad_FaceButton_Bottom"),    TEXT("Jump") },
			{ TEXT("Gamepad_FaceButton_Left"),      TEXT("Attack") },
			{ TEXT("Gamepad_RightTrigger"),         TEXT("Attack") },
			{ TEXT("Gamepad_FaceButton_Right"),     TEXT("Dash") },
			{ TEXT("Gamepad_LeftTrigger"),          TEXT("Ki charge") },
			{ TEXT("Gamepad_FaceButton_Top"),       TEXT("Guard") },
		};
		return Table;
	}

	FString DescribeGamepadKey(const FString& KeyName)
	{
		FString N = KeyName;
		if (N == TEXT("Gamepad_LeftX") || N == TEXT("Gamepad_LeftY") || N == TEXT("Gamepad_LeftStick_Up") || N == TEXT("Gamepad_LeftStick_Down")
			|| N == TEXT("Gamepad_LeftStick_Left") || N == TEXT("Gamepad_LeftStick_Right")) { N = TEXT("Gamepad_Left2D"); }
		else if (N == TEXT("Gamepad_RightX") || N == TEXT("Gamepad_RightY")) { N = TEXT("Gamepad_Right2D"); }
		else if (N == TEXT("Gamepad_LeftTriggerAxis")) { N = TEXT("Gamepad_LeftTrigger"); }
		else if (N == TEXT("Gamepad_RightTriggerAxis")) { N = TEXT("Gamepad_RightTrigger"); }
		for (const FGamepadBinding& B : GetGamepadBindings())
		{
			if (N == B.KeyName) { return B.Action; }
		}
		return FString();
	}

	FString GetControlsHint()
	{
		return TEXT("Controller: LS move | RS look | A jump | X attack (or RT) | B dash | Y guard | LT ki charge");
	}

	namespace
	{
		class FGamepadProbe : public IInputProcessor
		{
		public:
			virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
			virtual const TCHAR* GetDebugName() const override { return TEXT("FSGamepadProbe"); }

			virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E) override
			{
				if (E.GetKey().IsGamepadKey()) { Report(E.GetKey()); }
				return false;
			}
			virtual bool HandleAnalogInputEvent(FSlateApplication&, const FAnalogInputEvent& E) override
			{
				if (E.GetKey().IsGamepadKey() && FMath::Abs(E.GetAnalogValue()) > 0.3f) { Report(E.GetKey()); }
				return false;
			}

		private:
			TSet<FName> Seen;
			void Report(const FKey& Key)
			{
				if (CVarControllerDiag.GetValueOnGameThread() == 0) { return; }
				bool bAlready = false;
				Seen.Add(Key.GetFName(), &bAlready);
				if (bAlready) { return; }
				const FString Action = DescribeGamepadKey(Key.ToString());
				const FString Msg = FString::Printf(TEXT("Gamepad detected: %s%s"), *Key.ToString(), Action.IsEmpty() ? TEXT("") : *FString::Printf(TEXT(" -> %s"), *Action));
				UE_LOG(LogTemp, Display, TEXT("%s"), *Msg);
				if (GEngine) { GEngine->AddOnScreenDebugMessage(-1, 6.f, FColor::Green, Msg); }
			}
		};
	}

	void ShowControllerDiagnostics()
	{
		if (CVarControllerDiag.GetValueOnGameThread() == 0) { return; }
		static bool bRegistered = false;
		if (!bRegistered && FSlateApplication::IsInitialized())
		{
			FSlateApplication::Get().RegisterInputPreProcessor(MakeShared<FGamepadProbe>());
			bRegistered = true;
		}
		const FString Hint = GetControlsHint();
		UE_LOG(LogTemp, Display, TEXT("%s"), *Hint);
		if (GEngine) { GEngine->AddOnScreenDebugMessage(1001, 15.f, FColor::Yellow, Hint); }
	}
}
