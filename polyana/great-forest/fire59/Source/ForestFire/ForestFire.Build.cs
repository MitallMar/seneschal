using UnrealBuildTool;
public class ForestFire : ModuleRules {
 public ForestFire(ReadOnlyTargetRules Target) : base(Target) {
  PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
  PrivateDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","Niagara","NiagaraCore","RenderCore","RHI"});
 }
}
