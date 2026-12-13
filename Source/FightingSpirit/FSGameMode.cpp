#include "FSGameMode.h"

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "FSAreaBuilder.h"
#include "FSCharacter.h"
#include "FSScenarioSubsystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogFSGameMode, Log, All);

AFSGameMode::AFSGameMode()
{
	DefaultPawnClass = AFSCharacter::StaticClass();
	PlayerControllerClass = APlayerController::StaticClass();
}

TArray<FString> AFSGameMode::DefaultAreaCandidates()
{
	return { TEXT("training_yard") };   // then the flat test ground
}

void AFSGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);

	UWorld* World = GetWorld();
	UFSScenarioSubsystem* Scenarios = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFSScenarioSubsystem>() : nullptr;
	const FString Requested = Scenarios ? Scenarios->GetAreaForCurrentScenario() : FString();

	FFSAreaDef Def;
	bool bLoaded = false;
	FString Error;
	if (!Requested.IsEmpty())
	{
		bLoaded = FFSAreaDef::LoadFromFile(Requested, Def, Error);
		if (!bLoaded) { UE_LOG(LogFSGameMode, Warning, TEXT("Area '%s' could not be loaded (%s); using the flat test ground"), *Requested, *Error); }
	}
	else
	{
		for (const FString& Candidate : DefaultAreaCandidates())
		{
			if (FPaths::FileExists(FFSAreaDef::AreaFilePath(Candidate)))
			{
				bLoaded = FFSAreaDef::LoadFromFile(Candidate, Def, Error);
				if (!bLoaded) { UE_LOG(LogFSGameMode, Error, TEXT("Area '%s' failed to parse: %s"), *Candidate, *Error); }
				break;
			}
		}
	}
	if (!bLoaded) { Def = FFSAreaDef::MakeTestGround(); }
	if (Def.Name.IsEmpty()) { Def.Name = Requested; }

	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AreaBuilder = World->SpawnActor<AFSAreaBuilder>(AFSAreaBuilder::StaticClass(), FTransform::Identity, P);
	if (AreaBuilder) { AreaBuilder->Build(Def); }
}

void AFSGameMode::StartPlay()
{
	Super::StartPlay();
	if (UFSScenarioSubsystem* Scenarios = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFSScenarioSubsystem>() : nullptr)
	{
		Scenarios->OnGameStarted(GetWorld());
	}
}
