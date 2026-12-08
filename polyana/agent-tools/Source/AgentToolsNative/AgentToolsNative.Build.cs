// AgentTools: native (C++) toolset for AI agents.

using UnrealBuildTool;

public class AgentToolsNative : ModuleRules
{
    public AgentToolsNative(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(
            new string[] {
                "Core",
                "CoreUObject",
                "ToolsetRegistry",
            }
        );

        PrivateDependencyModuleNames.AddRange(
            new string[] {
                "EditorFramework",
                "EditorSubsystem",
                "Engine",
                "InputCore",
                "Json",
                "Slate",
                "SlateCore",
                "UnrealEd",
                "DataflowCore",
                "DataflowEngine",
                "InteractiveToolsFramework",
                "ToolMenus",
                "LevelEditor",
                "Niagara",
                "NiagaraCore",
            }
        );
    }
}
