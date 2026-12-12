#include "AnnaLab.h"
#include "Animation/MorphTarget.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "SkeletalRenderPublic.h"
#include "RenderingThread.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, AnnaLab)

// Read the render object's current LOD on the render thread, synchronized
// before returning. Triangle counts describe LOD sections, not GPU occlusion.
TArray<int32> UAnnaLabLibrary::SampleFace(USkeletalMeshComponent* Face)
{
    if (!Face || !Face->GetSkeletalMeshAsset() || !Face->GetMeshObject()) return {};
    auto* Object = Face->GetMeshObject();
    int32 LOD = -1;
    ENQUEUE_RENDER_COMMAND(AnnaReadLOD)([Object, &LOD](FRHICommandListImmediate&) { LOD = Object->GetLOD(); });
    FlushRenderingCommands();
    auto* Data = Face->GetSkeletalMeshRenderData();
    if (!Data || !Data->LODRenderData.IsValidIndex(LOD)) return {};
    const auto& Render = Data->LODRenderData[LOD];
    int32 Triangles = 0;
    for (const auto& Section : Render.RenderSections)
        if (!Section.bDisabled) Triangles += Section.NumTriangles;
    int32 Weight = 0;
    auto* Target = Face->GetSkeletalMeshAsset()->FindMorphTarget(TEXT("AnnaElf"));
    if (!Target) return {};
    if (const int32* Index = Face->ActiveMorphTargets.Find(Target))
        Weight = FMath::RoundToInt(Face->MorphTargetWeights[*Index] * 10000.f);
    return {LOD, Face->GetPredictedLODLevel(), Triangles, int32(Render.GetNumVertices()), Weight, int32(Target->HasDataForLOD(LOD))};
}
