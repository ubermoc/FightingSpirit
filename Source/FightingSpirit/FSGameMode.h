#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "FSGameMode.generated.h"

class AFSAreaBuilder;
class AController;

/**
 * Default game mode (Config/DefaultEngine.ini GlobalDefaultGameMode). The map is the empty
 * /Engine/Maps/Entry; InitGame builds the area from Content/Data/Areas/<area>.json before the
 * player spawns. Area choice: the running scenario's "area", else training_yard,
 * else a flat 100 x 100 m test ground.
 */
UCLASS()
class FIGHTINGSPIRIT_API AFSGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AFSGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void StartPlay() override;
	/** Always hand back the builder's PlayerStart; engine-side discovery proved run-to-run flaky. */
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

	AFSAreaBuilder* GetAreaBuilder() const { return AreaBuilder; }

	/** Default area names tried in order when no scenario names one. */
	static TArray<FString> DefaultAreaCandidates();

private:
	UPROPERTY() TObjectPtr<AFSAreaBuilder> AreaBuilder;
};
