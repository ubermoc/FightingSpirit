#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Tickable.h"
#include "FSAreaBuilder.h"
#include "FSScenarioSubsystem.generated.h"

class AFSCharacter;
class ACameraActor;
class APlayerController;
class FJsonObject;

/** One step of a scenario (docs/PLAN.md contract 3b). */
struct FIGHTINGSPIRIT_API FFSScenarioStep
{
	enum class EType : uint8 { Wait, Teleport, Look, Input, Press, Hold, Ability, Camera, Shot, Check, WaitUntil, Measure };

	EType Type = EType::Wait;
	float Duration = 0.f;              // wait / input.for / hold.for
	FVector Vec = FVector::ZeroVector; // teleport pos, input value (x, y, z)
	int32 VecDims = 0;                 // number of components in "value" for input
	float Yaw = 0.f;                   // teleport yaw
	bool bHasYaw = false;
	float Pitch = 0.f;                 // look
	FString Name;                      // input/press/hold action, ability tag, camera name, shot name
	bool bCameraInline = false;        // camera: {pos, rot, fov}
	FFSAreaCamera Camera;
	FString Key;                       // check / wait_until
	FString Op = TEXT(">");
	double Value = 0.0;
	FString Label;
	float Timeout = 5.f;               // wait_until
	TArray<FString> Keys;              // measure
	FString Source;                    // original JSON of the step (for logs)

	static FString TypeName(EType T);
};

struct FIGHTINGSPIRIT_API FFSScenario
{
	FString Name;
	FString Area;          // empty -> default area
	float Timeout = 60.f;  // seconds of game time
	TArray<FFSScenarioStep> Steps;

	static bool Parse(const FString& Json, FFSScenario& Out, FString& OutError);
	static FString ScenarioFilePath(const FString& Name);
	/** Compares A <op> B; ops: > < >= <= == != (== and != use a 1e-3 tolerance). */
	static bool Compare(double A, const FString& Op, double B, bool* bValidOp = nullptr);
	/**
	 * Pinhole projection of a world point for a camera at CamPos/CamRot with a HORIZONTAL fov (UE's
	 * default, and the same model as the area generators' refcam). Out U/V are normalised screen
	 * coordinates (0,0 = top-left, 1,1 = bottom-right); OutDepth = distance along the view axis.
	 * Returns false when the point is behind the camera (U/V then undefined).
	 */
	static bool ProjectToScreen(const FVector& World, const FVector& CamPos, const FRotator& CamRot, double HFovDeg,
		double Aspect, double& OutU, double& OutV, double& OutDepth);
};

/**
 * Runs scripted scenarios from the command line:
 *   -FSScenario=a,b -FSOut=<dir>
 * Each scenario loads /Engine/Maps/Entry fresh (the game mode builds the scenario's area), then
 * the steps run against the player through Enhanced Input injection. Writes
 * <dir>/<name>/result.json, log.jsonl and <shot>.png, prints "FS RESULT <name> PASS|FAIL" and
 * exits with the number of failed scenarios.
 */
UCLASS()
class FIGHTINGSPIRIT_API UFSScenarioSubsystem : public UGameInstanceSubsystem, public FTickableGameObject
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	// FTickableGameObject
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual ETickableTickType GetTickableTickType() const override { return ETickableTickType::Conditional; }
	virtual bool IsTickable() const override { return bActive && !IsTemplate(); }
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual UWorld* GetTickableGameObjectWorld() const override;

	bool IsRunningScenarios() const { return bActive; }
	/** Area the game mode should build for the current world ("" = default choice). */
	FString GetAreaForCurrentScenario() const;
	/** Called by AFSGameMode::StartPlay once the area exists. */
	void OnGameStarted(UWorld* World);

	/** Number lookup used by check / wait_until / measure. */
	bool ResolveNumber(const FString& Key, double& Out, FString& OutError) const;
	/**
	 * Gives back the camera ownership a camera step takes (round 22): re-enables auto camera
	 * management, puts the view target back on the pawn and destroys the scenario camera. Without
	 * this a scenario that does not reload the level would inherit the previous scenario's camera.
	 * Null PC is allowed (clears the camera only).
	 */
	static void ReleaseCameraOwnership(APlayerController* PC, TObjectPtr<ACameraActor>& Camera);

private:
	enum class EPhase : uint8 { Idle, WaitingForWorld, WaitingForPawn, Warmup, Running, Finishing, Exiting };

	void StartScenario(int32 Index);
	void BeginSteps();
	bool RunStep(FFSScenarioStep& Step, bool bFirstTick, float Dt);   // true = finished
	void FinishScenario(bool bTimedOut);
	void NextScenarioOrExit();
	void Log(const FString& Type, const FString& Msg, int32 StepIndex = -1);
	void AddError(const FString& Msg);
	void WriteResult();
	AFSCharacter* GetPlayer() const;
	AFSAreaBuilder* GetBuilder() const;
	/** Places the pawn at the area's player_start once, when it is first possessed (round 8). */
	void SnapPlayerToAreaStart();
	class UEnhancedInputLocalPlayerSubsystem* GetInputSubsystem() const;
	void StopAllInjections();
	bool AreCompilesPending() const;
	double GameTime() const;
	FString ShotPath(const FString& Shot) const;

	bool bActive = false;
	EPhase Phase = EPhase::Idle;
	TArray<FString> ScenarioNames;
	FString OutDir;
	int32 Current = -1;
	int32 FailedCount = 0;

	TWeakObjectPtr<UWorld> ActiveWorld;
	FFSScenario Scenario;
	bool bLoaded = false;
	int32 StepIndex = 0;
	bool bStepStarted = false;
	double StepStartTime = 0.0;
	double ScenarioStartTime = 0.0;
	double ScenarioStartWall = 0.0;
	double PhaseStartWall = 0.0;
	int32 WarmupFrames = 0;
	TArray<FString> ActiveInjections;    // action names being injected continuously

	// shot state
	int32 ShotAttempt = 0;
	double ShotIssuedWall = 0.0;

	// results
	TArray<TSharedPtr<FJsonObject>> Checks;
	TSharedPtr<FJsonObject> Measures;
	TArray<FString> Shots;
	TArray<FString> Errors;
	TArray<FString> LogLines;

	UPROPERTY() TObjectPtr<ACameraActor> ScenarioCamera;
};
