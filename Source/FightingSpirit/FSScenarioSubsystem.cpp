#include "FSScenarioSubsystem.h"

#include "AbilitySystemComponent.h"
#include "AssetCompilingManager.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/GameViewportClient.h"
#include "Components/CapsuleComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "InputAction.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "UnrealClient.h"
#include "FSCharacter.h"
#include "FSPropTarget.h"
#include "FSTags.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogFSScenario, Log, All);

namespace
{
	constexpr float CompileWaitCapSeconds = 600.f;  // wall clock
	constexpr int32 WarmupFrameCount = 10;
	constexpr double ShotFallbackAfter = 5.0;       // wall seconds before trying FScreenshotRequest
	constexpr double ShotGiveUpAfter = 15.0;

	FString JsonToString(const TSharedPtr<FJsonObject>& Obj, bool bPretty)
	{
		FString Out;
		if (bPretty)
		{
			TSharedRef<TJsonWriter<>> W = TJsonWriterFactory<>::Create(&Out);
			FJsonSerializer::Serialize(Obj.ToSharedRef(), W);
		}
		else
		{
			TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> W = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
			FJsonSerializer::Serialize(Obj.ToSharedRef(), W);
		}
		return Out;
	}

	bool ReadNumberArray(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, TArray<double>& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!Obj->TryGetArrayField(Field, Arr)) { return false; }
		Out.Reset();
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			double D;
			if (!V->TryGetNumber(D)) { return false; }
			Out.Add(D);
		}
		return true;
	}
}

// ---------------------------------------------------------------------------
// Parsing (contract 3b)
// ---------------------------------------------------------------------------

FString FFSScenarioStep::TypeName(EType T)
{
	switch (T)
	{
	case EType::Wait: return TEXT("wait");
	case EType::Teleport: return TEXT("teleport");
	case EType::Look: return TEXT("look");
	case EType::Input: return TEXT("input");
	case EType::Press: return TEXT("press");
	case EType::Hold: return TEXT("hold");
	case EType::Ability: return TEXT("ability");
	case EType::Camera: return TEXT("camera");
	case EType::Shot: return TEXT("shot");
	case EType::Check: return TEXT("check");
	case EType::WaitUntil: return TEXT("wait_until");
	case EType::Measure: return TEXT("measure");
	}
	return TEXT("?");
}

FString FFSScenario::ScenarioFilePath(const FString& Name)
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("Scenarios"), Name + TEXT(".json"));
}

bool FFSScenario::Compare(double A, const FString& Op, double B, bool* bValidOp)
{
	if (bValidOp) { *bValidOp = true; }
	if (Op == TEXT(">")) { return A > B; }
	if (Op == TEXT("<")) { return A < B; }
	if (Op == TEXT(">=")) { return A >= B; }
	if (Op == TEXT("<=")) { return A <= B; }
	if (Op == TEXT("==")) { return FMath::Abs(A - B) <= 1e-3; }
	if (Op == TEXT("!=")) { return FMath::Abs(A - B) > 1e-3; }
	if (bValidOp) { *bValidOp = false; }
	return false;
}

bool FFSScenario::ProjectToScreen(const FVector& World, const FVector& CamPos, const FRotator& CamRot, double HFovDeg,
	double Aspect, double& OutU, double& OutV, double& OutDepth)
{
	const FRotationMatrix M(CamRot);
	const FVector D = World - CamPos;
	OutDepth = FVector::DotProduct(D, M.GetUnitAxis(EAxis::X));
	if (OutDepth <= KINDA_SMALL_NUMBER || Aspect <= 0.0 || HFovDeg <= 0.0 || HFovDeg >= 180.0) { return false; }
	const double TanHalf = FMath::Tan(FMath::DegreesToRadians(HFovDeg) * 0.5);
	const double X = FVector::DotProduct(D, M.GetUnitAxis(EAxis::Y)) / (OutDepth * TanHalf);           // -1..1 across
	const double Y = FVector::DotProduct(D, M.GetUnitAxis(EAxis::Z)) / (OutDepth * TanHalf / Aspect);  // -1..1 up
	OutU = 0.5 + 0.5 * X;
	OutV = 0.5 - 0.5 * Y;
	return true;
}

bool FFSScenario::Parse(const FString& Json, FFSScenario& Out, FString& OutError)
{
	Out = FFSScenario();
	TSharedPtr<FJsonObject> Root;
	TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Json);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		OutError = FString::Printf(TEXT("invalid JSON: %s"), *Reader->GetErrorMessage());
		return false;
	}
	Root->TryGetStringField(TEXT("name"), Out.Name);
	Root->TryGetStringField(TEXT("area"), Out.Area);
	double Timeout;
	if (Root->TryGetNumberField(TEXT("timeout"), Timeout)) { Out.Timeout = (float)Timeout; }

	const TArray<TSharedPtr<FJsonValue>>* Steps = nullptr;
	if (!Root->TryGetArrayField(TEXT("steps"), Steps)) { OutError = TEXT("missing steps array"); return false; }

	for (int32 i = 0; i < Steps->Num(); ++i)
	{
		const TSharedPtr<FJsonObject>* SP = nullptr;
		const FString Ctx = FString::Printf(TEXT("steps[%d]"), i);
		if (!(*Steps)[i]->TryGetObject(SP)) { OutError = Ctx + TEXT(" must be an object"); return false; }
		const TSharedPtr<FJsonObject>& S = *SP;
		FFSScenarioStep Step;
		Step.Source = JsonToString(S, false);
		double D = 0.0;
		TArray<double> Nums;
		auto Fail = [&](const FString& Msg) { OutError = Ctx + TEXT(" ") + Msg; return false; };
		auto ReadFor = [&]() { if (S->TryGetNumberField(TEXT("for"), D)) { Step.Duration = (float)D; } };

		if (S->HasField(TEXT("wait_until")))
		{
			Step.Type = FFSScenarioStep::EType::WaitUntil;
			if (!S->TryGetStringField(TEXT("wait_until"), Step.Key)) { return Fail(TEXT("wait_until must be a key string")); }
			S->TryGetStringField(TEXT("op"), Step.Op);
			if (!S->TryGetNumberField(TEXT("value"), Step.Value)) { return Fail(TEXT("wait_until needs a numeric value")); }
			if (S->TryGetNumberField(TEXT("timeout"), D)) { Step.Timeout = (float)D; }
			if (!S->TryGetStringField(TEXT("label"), Step.Label)) { Step.Label = Step.Key; }
		}
		else if (S->HasField(TEXT("wait")))
		{
			Step.Type = FFSScenarioStep::EType::Wait;
			if (!S->TryGetNumberField(TEXT("wait"), D)) { return Fail(TEXT("wait must be a number")); }
			Step.Duration = (float)D;
		}
		else if (S->HasField(TEXT("teleport")))
		{
			Step.Type = FFSScenarioStep::EType::Teleport;
			if (!ReadNumberArray(S, TEXT("teleport"), Nums) || Nums.Num() != 3) { return Fail(TEXT("teleport must be [x,y,z]")); }
			Step.Vec = FVector(Nums[0], Nums[1], Nums[2]);
			if (S->TryGetNumberField(TEXT("yaw"), D)) { Step.Yaw = (float)D; Step.bHasYaw = true; }
		}
		else if (S->HasField(TEXT("look")))
		{
			Step.Type = FFSScenarioStep::EType::Look;
			if (!ReadNumberArray(S, TEXT("look"), Nums) || Nums.Num() < 1 || Nums.Num() > 2) { return Fail(TEXT("look must be [yaw, pitch]")); }
			Step.Yaw = (float)Nums[0];
			Step.Pitch = Nums.Num() > 1 ? (float)Nums[1] : 0.f;
		}
		else if (S->HasField(TEXT("input")))
		{
			Step.Type = FFSScenarioStep::EType::Input;
			if (!S->TryGetStringField(TEXT("input"), Step.Name)) { return Fail(TEXT("input must be an action name")); }
			bool B;
			if (ReadNumberArray(S, TEXT("value"), Nums))
			{
				if (Nums.Num() < 1 || Nums.Num() > 3) { return Fail(TEXT("input value must have 1-3 numbers")); }
				Step.VecDims = Nums.Num();
				for (int32 k = 0; k < Nums.Num(); ++k) { Step.Vec[k] = Nums[k]; }
			}
			else if (S->TryGetNumberField(TEXT("value"), D)) { Step.Vec.X = D; Step.VecDims = 1; }
			else if (S->TryGetBoolField(TEXT("value"), B)) { Step.Vec.X = B ? 1.0 : 0.0; Step.VecDims = 1; }
			else { Step.Vec.X = 1.0; Step.VecDims = 1; }
			ReadFor();
		}
		else if (S->HasField(TEXT("press")))
		{
			Step.Type = FFSScenarioStep::EType::Press;
			if (!S->TryGetStringField(TEXT("press"), Step.Name)) { return Fail(TEXT("press must be an action name")); }
		}
		else if (S->HasField(TEXT("hold")))
		{
			Step.Type = FFSScenarioStep::EType::Hold;
			if (!S->TryGetStringField(TEXT("hold"), Step.Name)) { return Fail(TEXT("hold must be an action name")); }
			ReadFor();
			if (Step.Duration <= 0.f) { return Fail(TEXT("hold needs \"for\" > 0")); }
		}
		else if (S->HasField(TEXT("ability")))
		{
			Step.Type = FFSScenarioStep::EType::Ability;
			if (!S->TryGetStringField(TEXT("ability"), Step.Name)) { return Fail(TEXT("ability must be a gameplay tag string")); }
		}
		else if (S->HasField(TEXT("camera")))
		{
			Step.Type = FFSScenarioStep::EType::Camera;
			const TSharedPtr<FJsonObject>* CamObj = nullptr;
			if (S->TryGetObjectField(TEXT("camera"), CamObj))
			{
				Step.bCameraInline = true;
				if (!ReadNumberArray(*CamObj, TEXT("pos"), Nums) || Nums.Num() != 3) { return Fail(TEXT("camera.pos must be [x,y,z]")); }
				Step.Camera.Pos = FVector(Nums[0], Nums[1], Nums[2]);
				if (ReadNumberArray(*CamObj, TEXT("rot"), Nums))
				{
					if (Nums.Num() != 3) { return Fail(TEXT("camera.rot must be [pitch,yaw,roll]")); }
					Step.Camera.Rot = FRotator(Nums[0], Nums[1], Nums[2]);
				}
				if ((*CamObj)->TryGetNumberField(TEXT("fov"), D)) { Step.Camera.Fov = (float)D; }
			}
			else if (!S->TryGetStringField(TEXT("camera"), Step.Name)) { return Fail(TEXT("camera must be a name or {pos,rot,fov}")); }
		}
		else if (S->HasField(TEXT("shot")))
		{
			Step.Type = FFSScenarioStep::EType::Shot;
			if (!S->TryGetStringField(TEXT("shot"), Step.Name) || Step.Name.IsEmpty()) { return Fail(TEXT("shot must be a name")); }
		}
		else if (S->HasField(TEXT("check")))
		{
			Step.Type = FFSScenarioStep::EType::Check;
			if (!S->TryGetStringField(TEXT("check"), Step.Key)) { return Fail(TEXT("check must be a key string")); }
			S->TryGetStringField(TEXT("op"), Step.Op);
			if (!S->TryGetNumberField(TEXT("value"), Step.Value)) { return Fail(TEXT("check needs a numeric value")); }
			if (!S->TryGetStringField(TEXT("label"), Step.Label)) { Step.Label = Step.Key; }
		}
		else if (S->HasField(TEXT("measure")))
		{
			Step.Type = FFSScenarioStep::EType::Measure;
			const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
			FString Single;
			if (S->TryGetArrayField(TEXT("measure"), Arr))
			{
				for (const TSharedPtr<FJsonValue>& V : *Arr)
				{
					FString K;
					if (!V->TryGetString(K)) { return Fail(TEXT("measure entries must be strings")); }
					Step.Keys.Add(K);
				}
			}
			else if (S->TryGetStringField(TEXT("measure"), Single)) { Step.Keys.Add(Single); }
			else { return Fail(TEXT("measure must be a list of keys")); }
		}
		else
		{
			return Fail(FString::Printf(TEXT("unknown step type: %s"), *Step.Source));
		}

		if (Step.Type == FFSScenarioStep::EType::Check || Step.Type == FFSScenarioStep::EType::WaitUntil)
		{
			bool bValid = false;
			Compare(0, Step.Op, 0, &bValid);
			if (!bValid) { return Fail(FString::Printf(TEXT("unknown op '%s'"), *Step.Op)); }
		}
		Out.Steps.Add(MoveTemp(Step));
	}
	return true;
}

// ---------------------------------------------------------------------------
// Subsystem lifecycle
// ---------------------------------------------------------------------------

void UFSScenarioSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	FString List;
	if (!FParse::Value(FCommandLine::Get(), TEXT("FSScenario="), List, /*bShouldStopOnSeparator=*/false)) { return; }
	List.ParseIntoArray(ScenarioNames, TEXT(","), true);
	for (FString& N : ScenarioNames) { N.TrimStartAndEndInline(); }
	ScenarioNames.RemoveAll([](const FString& S) { return S.IsEmpty(); });
	if (ScenarioNames.Num() == 0) { return; }

	if (!FParse::Value(FCommandLine::Get(), TEXT("FSOut="), OutDir, false))
	{
		OutDir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("FSRuns"));
	}
	OutDir = FPaths::ConvertRelativePathToFull(OutDir.TrimQuotes());
	bActive = true;
	UE_LOG(LogFSScenario, Display, TEXT("FS scenarios: %s -> %s"), *FString::Join(ScenarioNames, TEXT(",")), *OutDir);
	StartScenario(0);
}

void UFSScenarioSubsystem::Deinitialize()
{
	bActive = false;
	Super::Deinitialize();
}

TStatId UFSScenarioSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UFSScenarioSubsystem, STATGROUP_Tickables);
}

UWorld* UFSScenarioSubsystem::GetTickableGameObjectWorld() const
{
	const UGameInstance* GI = GetGameInstance();
	return GI ? GI->GetWorld() : nullptr;
}

FString UFSScenarioSubsystem::GetAreaForCurrentScenario() const
{
	return (bActive && bLoaded) ? Scenario.Area : FString();
}

void UFSScenarioSubsystem::StartScenario(int32 Index)
{
	Current = Index;
	Scenario = FFSScenario();
	Scenario.Name = ScenarioNames[Index];
	Checks.Reset();
	Measures = MakeShared<FJsonObject>();
	Shots.Reset();
	Errors.Reset();
	LogLines.Reset();
	ActiveInjections.Reset();
	StepIndex = 0;
	bStepStarted = false;
	ScenarioStartWall = FPlatformTime::Seconds();
	PhaseStartWall = ScenarioStartWall;
	// Round 22: a camera step leaves bAutoManageActiveCameraTarget=false and the view target on the
	// spawned ScenarioCamera; only the per-scenario level reload masked that. Hand ownership back so
	// no later scenario can inherit a stale camera.
	ReleaseCameraOwnership(ActiveWorld.IsValid() ? ActiveWorld->GetFirstPlayerController() : nullptr, ScenarioCamera);

	const FString Name = ScenarioNames[Index];
	const FString Dir = FPaths::Combine(OutDir, Name);
	IFileManager::Get().MakeDirectory(*Dir, true);
	IFileManager::Get().Delete(*FPaths::Combine(Dir, TEXT("log.jsonl")), false, true, true);
	IFileManager::Get().Delete(*FPaths::Combine(Dir, TEXT("result.json")), false, true, true);

	FString Text, Error;
	bLoaded = false;
	if (!FFileHelper::LoadFileToString(Text, *FFSScenario::ScenarioFilePath(Name)))
	{
		AddError(FString::Printf(TEXT("scenario file not found: %s"), *FFSScenario::ScenarioFilePath(Name)));
	}
	else if (!FFSScenario::Parse(Text, Scenario, Error))
	{
		AddError(FString::Printf(TEXT("scenario parse error: %s"), *Error));
	}
	else
	{
		bLoaded = true;
		if (Scenario.Name.IsEmpty()) { Scenario.Name = Name; }
	}
	Scenario.Name = Name;   // output folder and result name follow the requested name
	Phase = EPhase::WaitingForWorld;
	Log(TEXT("scenario"), FString::Printf(TEXT("start %s (area '%s', %d steps)"), *Name, *Scenario.Area, Scenario.Steps.Num()));
}

void UFSScenarioSubsystem::OnGameStarted(UWorld* World)
{
	if (!bActive || !World || !World->IsGameWorld()) { return; }
	ActiveWorld = World;
	if (Phase == EPhase::WaitingForWorld)
	{
		Phase = EPhase::WaitingForPawn;
		PhaseStartWall = FPlatformTime::Seconds();
		if (AFSAreaBuilder* B = GetBuilder())
		{
			Log(TEXT("area"), FString::Printf(TEXT("built '%s' with %d objects"), *B->GetDef().Name, B->NumSpawnedObjects()));
		}
	}
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

double UFSScenarioSubsystem::GameTime() const
{
	const UWorld* W = ActiveWorld.Get();
	return W ? W->GetTimeSeconds() : 0.0;
}

AFSCharacter* UFSScenarioSubsystem::GetPlayer() const
{
	UWorld* W = ActiveWorld.Get();
	APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AFSCharacter>(PC->GetPawn()) : nullptr;
}

AFSAreaBuilder* UFSScenarioSubsystem::GetBuilder() const
{
	UWorld* W = ActiveWorld.Get();
	if (!W) { return nullptr; }
	for (TActorIterator<AFSAreaBuilder> It(W); It; ++It) { return *It; }
	return nullptr;
}

void UFSScenarioSubsystem::SnapPlayerToAreaStart()
{
	AFSCharacter* Player = GetPlayer();
	AFSAreaBuilder* B = GetBuilder();
	if (!Player || !B || !B->GetDef().bHasPlayerStart) { return; }
	// Hard guarantee of a deterministic spawn. The engine's own player-start discovery put the pawn at
	// the world origin in some runs (loop/progress.md round 8), which made every visual measurement
	// noise. Same placement recipe as the scenario's teleport step, applied once when the pawn is
	// first possessed, before warmup, so shots and measures always see the area's start pose.
	const FFSAreaDef& Def = B->GetDef();
	const float Half = Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Loc = Def.PlayerStartPos + FVector(0.f, 0.f, Half + 2.f);
	Player->SetActorLocation(Loc, false, nullptr, ETeleportType::TeleportPhysics);
	Player->GetCharacterMovement()->StopMovementImmediately();
	Player->SetActorRotation(FRotator(0.f, Def.PlayerStartYaw, 0.f));
	if (APlayerController* PC = Cast<APlayerController>(Player->GetController()))
	{
		PC->SetControlRotation(FRotator(PC->GetControlRotation().Pitch, Def.PlayerStartYaw, 0.f));
	}
	Log(TEXT("snap"), FString::Printf(TEXT("player placed at deterministic area start (%.1f, %.1f) yaw %.1f"),
		Def.PlayerStartPos.X, Def.PlayerStartPos.Y, Def.PlayerStartYaw));
}

UEnhancedInputLocalPlayerSubsystem* UFSScenarioSubsystem::GetInputSubsystem() const
{
	UWorld* W = ActiveWorld.Get();
	APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
	ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
	return LP ? LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
}

void UFSScenarioSubsystem::StopAllInjections()
{
	UEnhancedInputLocalPlayerSubsystem* Input = GetInputSubsystem();
	AFSCharacter* Player = GetPlayer();
	if (Input && Player)
	{
		for (const FString& Name : ActiveInjections)
		{
			if (UInputAction* A = Player->GetInputActionByName(FName(*Name))) { Input->StopContinuousInputInjectionForAction(A); }
		}
	}
	ActiveInjections.Reset();
}

bool UFSScenarioSubsystem::AreCompilesPending() const
{
#if WITH_EDITOR
	if (GShaderCompilingManager && GShaderCompilingManager->GetNumRemainingJobs() > 0) { return true; }
	if (FAssetCompilingManager::Get().GetNumRemainingAssets() > 0) { return true; }
#endif
	return false;
}

FString UFSScenarioSubsystem::ShotPath(const FString& Shot) const
{
	return FPaths::Combine(OutDir, Scenario.Name, Shot + TEXT(".png"));
}

void UFSScenarioSubsystem::Log(const FString& Type, const FString& Msg, int32 InStepIndex)
{
	TSharedPtr<FJsonObject> L = MakeShared<FJsonObject>();
	L->SetNumberField(TEXT("t"), (Phase == EPhase::Running || Phase == EPhase::Finishing) ? GameTime() - ScenarioStartTime : 0.0);
	L->SetNumberField(TEXT("wall"), FPlatformTime::Seconds() - ScenarioStartWall);
	L->SetStringField(TEXT("type"), Type);
	if (InStepIndex >= 0) { L->SetNumberField(TEXT("step"), InStepIndex); }
	L->SetStringField(TEXT("msg"), Msg);
	const FString Line = JsonToString(L, false) + TEXT("\n");
	if (!OutDir.IsEmpty() && !Scenario.Name.IsEmpty())
	{
		FFileHelper::SaveStringToFile(Line, *FPaths::Combine(OutDir, Scenario.Name, TEXT("log.jsonl")),
			FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
	}
	UE_LOG(LogFSScenario, Display, TEXT("[%s] %s: %s"), *Scenario.Name, *Type, *Msg);
}

void UFSScenarioSubsystem::AddError(const FString& Msg)
{
	Errors.Add(Msg);
	Log(TEXT("error"), Msg, Phase == EPhase::Running ? StepIndex : -1);
}

void UFSScenarioSubsystem::ReleaseCameraOwnership(APlayerController* PC, TObjectPtr<ACameraActor>& Camera)
{
	if (PC)
	{
		PC->bAutoManageActiveCameraTarget = true;
		if (APawn* P = PC->GetPawn()) { PC->SetViewTarget(P); }
	}
	if (Camera) { Camera->Destroy(); Camera = nullptr; }
}

bool UFSScenarioSubsystem::ResolveNumber(const FString& Key, double& Out, FString& OutError) const
{
	auto CharNumber = [&](const AFSCharacter* C, const FString& K, const FString& Who)
	{
		if (!C) { OutError = FString::Printf(TEXT("%s not found"), *Who); return false; }
		if (!C->GetDebugNumber(K, Out)) { OutError = FString::Printf(TEXT("unknown key '%s' on %s"), *K, *Who); return false; }
		return true;
	};
	auto FindActor = [&](const FString& Name) -> AActor*
	{
		if (AFSAreaBuilder* B = GetBuilder()) { if (AActor* A = B->FindNamedActor(Name)) { return A; } }
		if (UWorld* W = ActiveWorld.Get())
		{
			for (TActorIterator<AFSCharacter> It(W); It; ++It) { if (It->ActorHasTag(FName(*Name))) { return *It; } }
		}
		return nullptr;
	};

	if (Key.StartsWith(TEXT("player.")))
	{
		return CharNumber(GetPlayer(), Key.RightChop(7), TEXT("player"));
	}
	if (Key.StartsWith(TEXT("env.")))
	{
		// R66: env.<sun_pitch|sun_yaw|sun_intensity|sun_source_angle|sun_source_soft_angle|
		// sun_shadow_amount|sky_intensity|skylight_indirect_intensity|fog_density|exposure_ev>
		// (the active area's lighting values, so area rounds can pin their tuned light).
		const AFSAreaBuilder* B = GetBuilder();
		if (!B) { OutError = TEXT("env: no area builder"); return false; }
		if (!B->GetDef().Env.Number(Key.RightChop(4), Out))
		{
			OutError = FString::Printf(TEXT("unknown env key '%s'"), *Key.RightChop(4));
			return false;
		}
		return true;
	}
	if (Key.StartsWith(TEXT("actor.")))
	{
		const FString Rest = Key.RightChop(6);
		int32 Dot;
		if (!Rest.FindChar('.', Dot)) { OutError = TEXT("expected actor.<Name>.<key>"); return false; }
		const FString Name = Rest.Left(Dot);
		const FString Sub = Rest.RightChop(Dot + 1);
		AActor* Found = FindActor(Name);
		if (AFSCharacter* C = Cast<AFSCharacter>(Found)) { return CharNumber(C, Sub, TEXT("actor ") + Name); }
		if (const AFSPropTarget* P = Cast<AFSPropTarget>(Found))
		{
			// S6: gas_target training props expose the same harness keys (hits_taken attr.*).
			if (!P->GetDebugNumber(Sub, Out)) { OutError = FString::Printf(TEXT("unknown key '%s' on actor %s"), *Sub, *Name); return false; }
			return true;
		}
		OutError = FString::Printf(TEXT("actor '%s' not found"), *Name);
		return false;
	}
	if (Key.StartsWith(TEXT("object.")))
	{
		const FString Rest = Key.RightChop(7);
		int32 Dot;
		if (!Rest.FindLastChar('.', Dot)) { OutError = TEXT("expected object.<Name>.<key>"); return false; }
		const FString Name = Rest.Left(Dot);
		AFSAreaBuilder* B = GetBuilder();
		const FString ObjKey = Rest.RightChop(Dot + 1);
		if (B && ObjKey == TEXT("instances") && B->GetObjectNumber(Name, ObjKey, Out)) { return true; }   // scatter entry
		if (!B || !B->FindObject(Name)) { OutError = FString::Printf(TEXT("object '%s' not found (only named objects are measurable)"), *Name); return false; }
		if (!B->GetObjectNumber(Name, Rest.RightChop(Dot + 1), Out)) { OutError = FString::Printf(TEXT("unknown object key '%s'"), *Rest.RightChop(Dot + 1)); return false; }
		return true;
	}
	if (Key.StartsWith(TEXT("dist.player.")))
	{
		const FString Name = Key.RightChop(12);
		const AFSCharacter* P = GetPlayer();
		if (!P) { OutError = TEXT("player not found"); return false; }
		FVector Target;
		AFSAreaBuilder* B = GetBuilder();
		if (UPrimitiveComponent* Obj = B ? B->FindObject(Name) : nullptr) { Target = Obj->Bounds.Origin; }
		else if (AActor* A = FindActor(Name)) { Target = A->GetActorLocation(); }
		else { OutError = FString::Printf(TEXT("'%s' not found"), *Name); return false; }
		Out = FVector::Dist(P->GetActorLocation(), Target);
		return true;
	}
	if (Key.StartsWith(TEXT("screen.")))
	{
		// screen.<Name>.<u|v|depth|onscreen>: where a named object's bounds centre lands in the current view
		// (normalised 0..1, top-left origin). Used to check an area's composition against its reference.
		const FString Rest = Key.RightChop(7);
		int32 Dot;
		if (!Rest.FindLastChar('.', Dot)) { OutError = TEXT("expected screen.<Name>.<u|v|depth|onscreen>"); return false; }
		const FString Name = Rest.Left(Dot);
		const FString Sub = Rest.RightChop(Dot + 1);
		FVector Target;
		AFSAreaBuilder* B = GetBuilder();
		if (UPrimitiveComponent* Obj = B ? B->FindObject(Name) : nullptr) { Target = Obj->Bounds.Origin; }
		else if (AActor* A = FindActor(Name)) { Target = A->GetActorLocation(); }
		else { OutError = FString::Printf(TEXT("'%s' not found"), *Name); return false; }
		UWorld* W = ActiveWorld.Get();
		APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->PlayerCameraManager) { OutError = TEXT("screen: no player camera"); return false; }
		const FMinimalViewInfo& View = PC->PlayerCameraManager->GetCameraCacheView();
		double Aspect = 16.0 / 9.0;
		if (GEngine && GEngine->GameViewport)
		{
			FVector2D Size;
			GEngine->GameViewport->GetViewportSize(Size);
			if (Size.X > 0 && Size.Y > 0) { Aspect = Size.X / Size.Y; }
		}
		double U = 0, V = 0, Depth = 0;
		const bool bFront = FFSScenario::ProjectToScreen(Target, View.Location, View.Rotation, View.FOV, Aspect, U, V, Depth);
		if (Sub == TEXT("onscreen")) { Out = (bFront && U >= 0 && U <= 1 && V >= 0 && V <= 1) ? 1.0 : 0.0; return true; }
		if (Sub == TEXT("depth")) { Out = Depth; return true; }
		if (Sub != TEXT("u") && Sub != TEXT("v")) { OutError = FString::Printf(TEXT("unknown screen key '%s'"), *Sub); return false; }
		if (!bFront) { OutError = FString::Printf(TEXT("'%s' is behind the camera"), *Name); return false; }
		Out = Sub == TEXT("u") ? U : V;
		return true;
	}
	OutError = FString::Printf(TEXT("unknown key '%s'"), *Key);
	return false;
}

// ---------------------------------------------------------------------------
// Tick / step machine
// ---------------------------------------------------------------------------

void UFSScenarioSubsystem::Tick(float DeltaTime)
{
	if (!bActive) { return; }
	const double Wall = FPlatformTime::Seconds();
	UWorld* World = ActiveWorld.Get();

	switch (Phase)
	{
	case EPhase::WaitingForWorld:
		if (Wall - PhaseStartWall > 300.0)
		{
			AddError(TEXT("world never started (AFSGameMode not active?)"));
			FinishScenario(false);
		}
		return;

	case EPhase::WaitingForPawn:
	{
		if (!bLoaded) { FinishScenario(false); return; }
		AFSCharacter* P = GetPlayer();
		if (P && P->HasActorBegunPlay() && GetInputSubsystem())
		{
			SnapPlayerToAreaStart();
			Phase = EPhase::Warmup;
			PhaseStartWall = Wall;
			WarmupFrames = 0;
		}
		else if (Wall - PhaseStartWall > 120.0)
		{
			AddError(TEXT("player pawn (AFSCharacter) never spawned"));
			FinishScenario(false);
		}
		return;
	}

	case EPhase::Warmup:
		if (AreCompilesPending() && Wall - PhaseStartWall < CompileWaitCapSeconds)
		{
			WarmupFrames = 0;
			return;
		}
		if (++WarmupFrames >= WarmupFrameCount) { BeginSteps(); }
		return;

	case EPhase::Running:
	{
		if (!World) { AddError(TEXT("world lost")); FinishScenario(false); return; }
		if (GameTime() - ScenarioStartTime > Scenario.Timeout)
		{
			AddError(FString::Printf(TEXT("timeout after %.1f s at step %d"), Scenario.Timeout, StepIndex));
			FinishScenario(true);
			return;
		}
		int32 Guard = 0;
		while (StepIndex < Scenario.Steps.Num() && Guard++ < 1000)
		{
			FFSScenarioStep& Step = Scenario.Steps[StepIndex];
			const bool bFirst = !bStepStarted;
			if (bFirst)
			{
				bStepStarted = true;
				StepStartTime = GameTime();
				Log(FFSScenarioStep::TypeName(Step.Type), Step.Source, StepIndex);
			}
			if (!RunStep(Step, bFirst, DeltaTime)) { return; }
			++StepIndex;
			bStepStarted = false;
		}
		if (StepIndex >= Scenario.Steps.Num()) { FinishScenario(false); }
		return;
	}

	default:
		return;
	}
}

void UFSScenarioSubsystem::BeginSteps()
{
	Phase = EPhase::Running;
	ScenarioStartTime = GameTime();
	StepIndex = 0;
	bStepStarted = false;
	Log(TEXT("scenario"), TEXT("steps begin"));
}

bool UFSScenarioSubsystem::RunStep(FFSScenarioStep& Step, bool bFirst, float Dt)
{
	using EType = FFSScenarioStep::EType;
	UWorld* World = ActiveWorld.Get();
	AFSCharacter* Player = GetPlayer();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	const double Elapsed = GameTime() - StepStartTime;

	switch (Step.Type)
	{
	case EType::Wait:
		return Elapsed >= Step.Duration;

	case EType::Teleport:
	{
		if (!Player) { AddError(TEXT("teleport: no player")); return true; }
		const float Half = Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Player->SetActorLocation(Step.Vec + FVector(0.f, 0.f, Half + 2.f), false, nullptr, ETeleportType::TeleportPhysics);
		Player->GetCharacterMovement()->StopMovementImmediately();
		if (Step.bHasYaw)
		{
			Player->SetActorRotation(FRotator(0.f, Step.Yaw, 0.f));
			if (PC) { PC->SetControlRotation(FRotator(PC->GetControlRotation().Pitch, Step.Yaw, 0.f)); }
		}
		return true;
	}

	case EType::Look:
		if (!PC) { AddError(TEXT("look: no player controller")); return true; }
		PC->SetControlRotation(FRotator(Step.Pitch, Step.Yaw, 0.f));
		return true;

	case EType::Input:
	case EType::Hold:
	case EType::Press:
	{
		UEnhancedInputLocalPlayerSubsystem* Input = GetInputSubsystem();
		UInputAction* Action = Player ? Player->GetInputActionByName(FName(*Step.Name)) : nullptr;
		if (!Input || !Action)
		{
			if (bFirst) { AddError(FString::Printf(TEXT("%s: unknown input action '%s'"), *FFSScenarioStep::TypeName(Step.Type), *Step.Name)); }
			return true;
		}
		const FInputActionValue Value = (Step.Type == EType::Input)
			? FInputActionValue(Action->ValueType, Step.Vec)
			: FInputActionValue(Action->ValueType, FVector(1.f, 0.f, 0.f));
		if (Step.Type == EType::Press)
		{
			if (bFirst) { Input->InjectInputForAction(Action, Value, {}, {}); return false; }
			return true;   // released on the next frame
		}
		if (Step.Duration <= 0.f)
		{
			Input->InjectInputForAction(Action, Value, {}, {});
			return true;
		}
		if (bFirst)
		{
			Input->StartContinuousInputInjectionForAction(Action, Value, {}, {});
			ActiveInjections.AddUnique(Step.Name);
		}
		if (Elapsed >= Step.Duration)
		{
			Input->StopContinuousInputInjectionForAction(Action);
			ActiveInjections.Remove(Step.Name);
			return true;
		}
		return false;
	}

	case EType::Ability:
	{
		UAbilitySystemComponent* ASC = Player ? Player->GetAbilitySystemComponent() : nullptr;
		const FGameplayTag Tag = FFSTags::Get(*Step.Name);
		if (!ASC || !Tag.IsValid()) { AddError(FString::Printf(TEXT("ability: unknown tag '%s' or no ASC"), *Step.Name)); return true; }
		const bool bOk = ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(Tag));
		Log(TEXT("ability"), FString::Printf(TEXT("%s activated=%d"), *Step.Name, bOk ? 1 : 0), StepIndex);
		return true;
	}

	case EType::Camera:
	{
		if (!PC) { AddError(TEXT("camera: no player controller")); return true; }
		if (!Step.bCameraInline && Step.Name.Equals(TEXT("player"), ESearchCase::IgnoreCase))
		{
			PC->SetViewTarget(Player);
			return true;
		}
		FFSAreaCamera Cam = Step.Camera;
		if (!Step.bCameraInline)
		{
			AFSAreaBuilder* B = GetBuilder();
			if (!B || !B->FindCamera(Step.Name, Cam)) { AddError(FString::Printf(TEXT("camera '%s' not defined by the area"), *Step.Name)); return true; }
		}
		if (!ScenarioCamera)
		{
			FActorSpawnParameters P;
			P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ScenarioCamera = World->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), Cam.Pos, Cam.Rot, P);
		}
		if (ScenarioCamera)
		{
			ScenarioCamera->SetActorLocationAndRotation(Cam.Pos, Cam.Rot);
			ScenarioCamera->GetCameraComponent()->SetFieldOfView(Cam.Fov);
			ScenarioCamera->GetCameraComponent()->SetConstraintAspectRatio(false);
			PC->bAutoManageActiveCameraTarget = false;
			PC->SetViewTarget(ScenarioCamera);
		}
		return true;
	}

	case EType::Shot:
	{
		const FString Path = ShotPath(Step.Name);
		const double Wall = FPlatformTime::Seconds();
		if (bFirst)
		{
			ShotAttempt = 0;
			IFileManager::Get().Delete(*Path, false, true, true);
		}
		if (ShotAttempt == 0)
		{
			if (AreCompilesPending() && Elapsed < CompileWaitCapSeconds) { return false; }
			GEngine->DeferredCommands.Add(FString::Printf(TEXT("HighResShot 1280x720 filename=\"%s\""), *Path));
			ShotAttempt = 1;
			ShotIssuedWall = Wall;
			return false;
		}
		if (IFileManager::Get().FileSize(*Path) > 0)
		{
			Shots.Add(Path);
			Log(TEXT("shot"), FString::Printf(TEXT("%s (attempt %d)"), *Path, ShotAttempt), StepIndex);
			return true;
		}
		if (ShotAttempt == 1 && Wall - ShotIssuedWall > ShotFallbackAfter)
		{
			Log(TEXT("shot"), TEXT("HighResShot produced no file, falling back to FScreenshotRequest"), StepIndex);
			FScreenshotRequest::RequestScreenshot(Path, false, false);
			ShotAttempt = 2;
			ShotIssuedWall = Wall;
			return false;
		}
		if (ShotAttempt == 2 && Wall - ShotIssuedWall > ShotGiveUpAfter)
		{
			AddError(FString::Printf(TEXT("shot '%s' was not written"), *Step.Name));
			return true;
		}
		return false;
	}

	case EType::Check:
	case EType::WaitUntil:
	{
		double Actual = 0.0;
		FString Err;
		const bool bResolved = ResolveNumber(Step.Key, Actual, Err);
		const bool bPass = bResolved && FFSScenario::Compare(Actual, Step.Op, Step.Value);
		if (Step.Type == EType::WaitUntil && !bPass && Elapsed < Step.Timeout) { return false; }

		TSharedPtr<FJsonObject> C = MakeShared<FJsonObject>();
		C->SetStringField(TEXT("label"), Step.Label);
		C->SetStringField(TEXT("key"), Step.Key);
		C->SetStringField(TEXT("op"), Step.Op);
		C->SetNumberField(TEXT("value"), Step.Value);
		if (bResolved) { C->SetNumberField(TEXT("actual"), Actual); }
		else { C->SetField(TEXT("actual"), MakeShared<FJsonValueNull>()); C->SetStringField(TEXT("error"), Err); }
		C->SetBoolField(TEXT("pass"), bPass);
		C->SetNumberField(TEXT("t"), GameTime() - ScenarioStartTime);
		if (Step.Type == EType::WaitUntil) { C->SetStringField(TEXT("kind"), TEXT("wait_until")); }
		Checks.Add(C);
		Log(TEXT("check"), FString::Printf(TEXT("%s: %s %s %g -> actual %s => %s"), *Step.Label, *Step.Key, *Step.Op, Step.Value,
			bResolved ? *FString::SanitizeFloat(Actual) : *Err, bPass ? TEXT("PASS") : TEXT("FAIL")), StepIndex);
		return true;
	}

	case EType::Measure:
		for (const FString& K : Step.Keys)
		{
			double V = 0.0;
			FString Err;
			if (ResolveNumber(K, V, Err))
			{
				Measures->SetNumberField(K, V);
				Log(TEXT("measure"), FString::Printf(TEXT("%s = %g"), *K, V), StepIndex);
			}
			else
			{
				Measures->SetField(K, MakeShared<FJsonValueNull>());
				AddError(FString::Printf(TEXT("measure %s: %s"), *K, *Err));
			}
		}
		return true;
	}
	return true;
}

void UFSScenarioSubsystem::FinishScenario(bool bTimedOut)
{
	StopAllInjections();
	Phase = EPhase::Finishing;
	WriteResult();
	NextScenarioOrExit();
}

void UFSScenarioSubsystem::WriteResult()
{
	bool bPass = Errors.Num() == 0 && bLoaded;
	for (const TSharedPtr<FJsonObject>& C : Checks) { bPass &= C->GetBoolField(TEXT("pass")); }

	TSharedPtr<FJsonObject> R = MakeShared<FJsonObject>();
	R->SetStringField(TEXT("name"), Scenario.Name);
	R->SetBoolField(TEXT("pass"), bPass);
	TArray<TSharedPtr<FJsonValue>> CheckVals;
	for (const TSharedPtr<FJsonObject>& C : Checks) { CheckVals.Add(MakeShared<FJsonValueObject>(C)); }
	R->SetArrayField(TEXT("checks"), CheckVals);
	R->SetObjectField(TEXT("measures"), Measures.IsValid() ? Measures : MakeShared<FJsonObject>());
	TArray<TSharedPtr<FJsonValue>> ShotVals;
	for (const FString& S : Shots) { ShotVals.Add(MakeShared<FJsonValueString>(S)); }
	R->SetArrayField(TEXT("shots"), ShotVals);
	TArray<TSharedPtr<FJsonValue>> ErrVals;
	for (const FString& E : Errors) { ErrVals.Add(MakeShared<FJsonValueString>(E)); }
	R->SetArrayField(TEXT("errors"), ErrVals);
	const double Duration = (ScenarioStartTime > 0.0 && ActiveWorld.IsValid()) ? GameTime() - ScenarioStartTime : 0.0;
	R->SetNumberField(TEXT("duration_s"), Duration);
	R->SetStringField(TEXT("area"), Scenario.Area);
	R->SetNumberField(TEXT("wall_s"), FPlatformTime::Seconds() - ScenarioStartWall);

	FFileHelper::SaveStringToFile(JsonToString(R, true), *FPaths::Combine(OutDir, Scenario.Name, TEXT("result.json")),
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	if (!bPass) { ++FailedCount; }
	Log(TEXT("result"), bPass ? TEXT("PASS") : TEXT("FAIL"));
	UE_LOG(LogFSScenario, Display, TEXT("FS RESULT %s %s"), *Scenario.Name, bPass ? TEXT("PASS") : TEXT("FAIL"));
	GLog->Flush();
	ScenarioStartTime = 0.0;
}

void UFSScenarioSubsystem::NextScenarioOrExit()
{
	if (Current + 1 < ScenarioNames.Num())
	{
		UWorld* World = ActiveWorld.Get();
		StartScenario(Current + 1);
		ActiveWorld = nullptr;
		if (World)
		{
			UGameplayStatics::OpenLevel(World, FName(TEXT("/Engine/Maps/Entry")));
		}
		return;
	}
	Phase = EPhase::Exiting;
	UE_LOG(LogFSScenario, Display, TEXT("FS DONE %d scenario(s), %d failed"), ScenarioNames.Num(), FailedCount);
	GLog->Flush();
	bActive = false;
	FPlatformMisc::RequestExitWithStatus(false, (uint8)FMath::Min(FailedCount, 255));
}
