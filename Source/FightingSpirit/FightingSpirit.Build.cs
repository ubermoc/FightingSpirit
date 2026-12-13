using UnrealBuildTool;

public class FightingSpirit : ModuleRules
{
	public FightingSpirit(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput",
			"GameplayAbilities", "GameplayTags", "GameplayTasks",
			"Json", "JsonUtilities", "ProceduralMeshComponent"
		});
	}
}
