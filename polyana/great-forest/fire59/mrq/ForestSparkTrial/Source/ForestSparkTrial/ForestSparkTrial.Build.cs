using UnrealBuildTool;
public class ForestSparkTrial : ModuleRules {
 public ForestSparkTrial(ReadOnlyTargetRules Target) : base(Target) {
  PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
  PrivateDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","Niagara","NiagaraCore","RenderCore","RHI"});
 }
}
