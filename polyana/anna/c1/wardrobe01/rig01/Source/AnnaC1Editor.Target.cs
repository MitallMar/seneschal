using UnrealBuildTool;

public class AnnaC1EditorTarget : TargetRules
{
    public AnnaC1EditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("AnnaLab");
    }
}
