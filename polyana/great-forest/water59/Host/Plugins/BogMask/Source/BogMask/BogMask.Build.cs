using UnrealBuildTool;
public class BogMask : ModuleRules {
 public BogMask(ReadOnlyTargetRules Target) : base(Target) {
  PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
  PrivateDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","RHI","RenderCore"});
 }
}
