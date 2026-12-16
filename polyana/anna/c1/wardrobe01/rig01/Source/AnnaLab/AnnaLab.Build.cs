using UnrealBuildTool;

public class AnnaLab : ModuleRules
{
    public AnnaLab(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
        PrivateDependencyModuleNames.AddRange(new[] {
            "UnrealEd", "AnimGraph", "AnimGraphRuntime", "BlueprintGraph", "RenderCore", "RHI"
        });
    }
}
