#include "AnnaLab.h"
#include "Animation/MorphTarget.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "SkeletalRenderPublic.h"
#include "RenderingThread.h"
#include "Misc/FileHelper.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, AnnaLab)

TArray<int32> UAnnaLabLibrary::SampleFace(USkeletalMeshComponent* Face)
{
    if (!Face || !Face->GetSkeletalMeshAsset() || !Face->GetMeshObject()) return {};
    auto* Object = Face->GetMeshObject();
    int32 LOD = -1;
    ENQUEUE_RENDER_COMMAND(AnnaReadLOD)([Object, &LOD](FRHICommandListImmediate&) { LOD = Object->GetLOD(); });
    FlushRenderingCommands();
    TArray<int32> Result{LOD, Face->GetPredictedLODLevel()};
    for (FName Name : {FName("AnnaElf"), FName("AnnaChin01B")})
    {
        auto* Target = Face->GetSkeletalMeshAsset()->FindMorphTarget(Name);
        if (!Target) { Result.Add(-1); continue; }
        if (!Target->HasDataForLOD(LOD)) return {};
        const int32* Index = Face->ActiveMorphTargets.Find(Target);
        Result.Add(Index ? FMath::RoundToInt(Face->MorphTargetWeights[*Index]*10000.f) : 0);
    }
    return Result;
}

// CPU reconstruction with/without just one active delta, same matrices and pose.
bool UAnnaLabLibrary::DumpPose(USkeletalMeshComponent* Face, FString Tag)
{
    if (!Face || Tag.IsEmpty() || !FPaths::MakeValidFileName(Tag).Equals(Tag) || Tag.Contains(TEXT(".."))) return false;
    auto Info = SampleFace(Face);
    if (Info.Num()!=4 || Info[0]!=Info[1] || (Info[2]!=-1 && (Info[2]!=10000 || Info[3]!=10000))) return false;
    const int32 L = Info[0];
    const auto& R = Face->GetSkeletalMeshRenderData()->LODRenderData[L];
    auto* Weights = Face->GetSkinWeightBuffer(L);
    TArray<FMatrix44f> Mat;
    Face->GetCurrentRefToLocalMatrices(Mat,L);
    const int32 N = R.GetNumVertices();
    TArray<FVector3f> Points;
    Points.SetNumZeroed(4*N);
    for (int32 i=0;i<N;++i)
        Points[i]=Points[2*N+i]=R.StaticVertexBuffers.PositionVertexBuffer.VertexPosition(i);
    const auto* Chin = Face->GetSkeletalMeshAsset()->FindMorphTarget(TEXT("AnnaChin01B"));
    for (const auto& Pair : Face->ActiveMorphTargets)
    {
        const float W = Face->MorphTargetWeights[Pair.Value];
        if (FMath::Abs(W)<0.0001f) continue;
        for (const auto& D : Pair.Key->GetMorphTargetDeltas(L))
        {
            if (D.SourceIdx>=uint32(N)) return false;
            Points[(Pair.Key==Chin ? N : 2*N)+D.SourceIdx]+=W*D.PositionDelta;
        }
    }
    for (const auto& S : R.RenderSections)
    {
        for (uint32 i=S.BaseVertexIndex;i<S.BaseVertexIndex+S.NumVertices;++i)
        {
            FVector3f A(0),B(0);
            for (int32 j=0;j<S.MaxBoneInfluences;++j)
            {
                const float W=Weights->GetBoneWeight(i,j)/65535.f;
                if (!W) continue;
                const auto& M=Mat[S.BoneMap[Weights->GetBoneIndex(i,j)]];
                A+=W*FVector3f(M.TransformPosition(Points[2*N+i]));
                B+=W*FVector3f(M.TransformVector(Points[N+i]));
            }
            Points[2*N+i]=A;
            Points[3*N+i]=A+B;
        }
    }
    TArray<uint32> Tri;
    R.MultiSizeIndexContainer.GetIndexBuffer(Tri);
    TArray<uint8> Bytes;
    Bytes.Append(reinterpret_cast<const uint8*>(&N),4);
    Bytes.Append(reinterpret_cast<const uint8*>(Points.GetData()),Points.Num()*sizeof(FVector3f));
    Bytes.Append(reinterpret_cast<const uint8*>(Tri.GetData()),Tri.Num()*4);
    FString File=FPaths::ProjectSavedDir()/TEXT("ChinQA")/(Tag+TEXT(".bin"));
    return !FPaths::FileExists(File) && FFileHelper::SaveArrayToFile(Bytes,*File);
}
