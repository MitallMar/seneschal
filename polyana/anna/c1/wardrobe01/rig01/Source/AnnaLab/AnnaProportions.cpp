#include "AnnaProportions.h"
#include "Animation/AnimInstanceProxy.h"
#include "HAL/IConsoleManager.h"

// Laboratory only. Bit 1 lengthens legs, bit 2 scales the head.
static TAutoConsoleVariable<int32> AnnaMode(TEXT("anna.Shape"),0,TEXT("0 base, 1 legs, 2 head, 3 both"));

void FAnimNode_AnnaProportions::Evaluate_AnyThread(FPoseContext& Output)
{
    SourcePose.Evaluate(Output);
    const int32 Mode = AnnaMode.GetValueOnAnyThread();
    if (!Mode) return;
    auto& Pose = Output.Pose;
    const auto& Bones = Pose.GetBoneContainer();
    auto Find = [&](FName Name) {
        return Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bones.GetPoseBoneIndexForBoneName(Name)));
    };
    const auto Pelvis=Find(TEXT("pelvis"));
    if ((Mode&1) && Pelvis.IsValid() && Find(TEXT("calf_l")).IsValid())
    {
        Pose[Pelvis].AddToTranslation(FVector(0,0,8));
        for (const FString& Side : {FString(TEXT("_l")),FString(TEXT("_r"))})
        {
            // Counter-offset the proximal twist for this mesh only (validated on WalkStable).
            for (const TCHAR* Stem : {TEXT("calf"),TEXT("foot"),TEXT("thigh_twist_01"),TEXT("thigh_twist_02"),TEXT("calf_twist_01"),TEXT("calf_twist_02")})
            {
                const auto I=Find(FName(*(FString(Stem)+Side)));
                if (!I.IsValid()) continue;
                // Vertical rest spans in cm. Keep the sum of vertical increments at 8.
                double Weight = 1.0 + 0.25 * 41.777565 / 39.1606;
                if (FCString::Strcmp(Stem,TEXT("calf")) == 0) Weight = 0.75;
                if (FCString::Strcmp(Stem,TEXT("thigh_twist_01")) == 0) Weight = -0.53;
                if (FCString::Strcmp(Stem,TEXT("thigh_twist_02")) == 0) Weight = 0.55;
                Pose[I].AddToTranslation(Bones.GetRefPoseTransform(I).GetTranslation()*(Weight*8.0/80.93816));
            }
        }
    }
    const auto Head=Find(TEXT("head"));
    if ((Mode&2) && Head.IsValid())
    {
        FTransform Ref=FTransform::Identity;
        for (auto I=Head; I.IsValid(); I=Bones.GetParentBoneIndex(I)) Ref*=Bones.GetRefPoseTransform(I);
        // Keep the pivot of Height01 in the moving head frame.
        const FVector Local=Ref.InverseTransformPosition(FVector(0,0,147.83377));
        auto& H=Pose[Head];
        H.AddToTranslation(H.TransformVector(Local)*0.09);
        H.SetScale3D(H.GetScale3D()*0.91);
    }
}
