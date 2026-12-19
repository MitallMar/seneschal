#include "ForestAnnaPose.h"
#include "Algo/Count.h"
#include "Animation/AnimInstanceProxy.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace ForestAnna
{
struct FProxy final : FAnimInstanceProxy
{
    explicit FProxy(UAnimInstance* A) : FAnimInstanceProxy(A) {}
    TArray<int32> Map;
    TArray<FTransform> Local;
    TArray<FTransform> Reference;
    int32 PelvisIndex=INDEX_NONE;

    virtual void PreUpdate(UAnimInstance* A,float Dt) override
    {
        FAnimInstanceProxy::PreUpdate(A,Dt);
        auto* Source=CastChecked<UForestAnnaPose>(A)->Driver.Get();
        if (!Source || !Source->GetSkeletalMeshAsset()) { Local.Reset(); return; }
        if (Map.IsEmpty())
        {
            const auto& Src=Source->GetSkeletalMeshAsset()->GetRefSkeleton();
            const auto& Dst=A->GetSkelMeshComponent()->GetSkeletalMeshAsset()->GetRefSkeleton();
            Reference=Src.GetRefBonePose();
            PelvisIndex=Src.FindBoneIndex(TEXT("pelvis"));
            for (int32 I=0;I<Dst.GetNum();++I)
            {
                const int32 J=Src.FindBoneIndex(Dst.GetBoneName(I));
                const bool SameParent=J!=INDEX_NONE && ((I==0 && J==0) ||
                    (I>0 && J>0 && Src.GetBoneName(Src.GetParentIndex(J))==Dst.GetBoneName(Dst.GetParentIndex(I))));
                Map.Add(SameParent ? J : INDEX_NONE);
            }
            UE_LOG(LogTemp,Display,TEXT("ForestAnna: mapped %d of %d bones"),int32(Algo::CountIf(Map, [](int32 I){return I!=INDEX_NONE;})),Map.Num());
        }
        Local=Source->GetBoneSpaceTransforms();
    }
    virtual bool Evaluate(FPoseContext& Output) override
    {
        Output.ResetToRefPose();
        if (Local.IsEmpty()) return true;
        auto& Pose=Output.Pose;
        const auto& Bones=Pose.GetBoneContainer();
        // Keep W's rest lengths. Her standard post-process graph runs after this pose.
        for (auto I:Pose.ForEachBoneIndex())
        {
            const int32 K=Bones.MakeMeshPoseIndex(I).GetInt();
            if (!Map.IsValidIndex(K)) continue;
            const int32 J=Map[K];
            if (!Local.IsValidIndex(J)) continue;
            Pose[I].SetRotation(Local[J].GetRotation());
            if (J==0 || J==PelvisIndex)
                Pose[I].AddToTranslation(Local[J].GetLocation()-Reference[J].GetLocation());
        }
        auto Find = [&](FName Name) {
            return Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bones.GetPoseBoneIndexForBoneName(Name)));
        };
        const auto Pelvis=Find(TEXT("pelvis"));
        constexpr int Mode=12;
        // Reuse Fit01's shoulder and swing-leg clearance only, never its body scaling.
    if ((Mode & 12) && Pelvis.IsValid())
    {
        auto Component = [&](FCompactPoseBoneIndex I) {
            FTransform C = FTransform::Identity;
            for (; I.IsValid(); I=Bones.GetParentBoneIndex(I)) C *= Pose[I];
            return C;
        };
        auto Fade = [](double X) {
            double T = FMath::Clamp(X,0.0,1.0);
            return T*T*(3.0-2.0*T);
        };
        const FVector Center = Component(Pelvis).GetLocation();
        // Optional clearance between boot tops and trousers during the swing.
        // Leave the lower ankle alone. The bench character faces +Y.
        if (Mode & 8)
        {
            const auto L=Find(TEXT("foot_l")), R=Find(TEXT("foot_r"));
            if (L.IsValid() && R.IsValid())
            {
                const FVector Left=Component(L).GetLocation(), Right=Component(R).GetLocation();
                const bool bLeft=Left.Z>Right.Z;
                const auto Hip=Find(bLeft ? TEXT("thigh_l") : TEXT("thigh_r"));
                const auto Knee=Find(bLeft ? TEXT("calf_l") : TEXT("calf_r"));
                const FVector A=bLeft ? Left : Right;
                const FVector B=bLeft ? Right : Left;
                const double Gain=Fade((A.Z-B.Z-1.)/9.)*Fade((45.-FMath::Abs(A.Y-B.Y))/20.);
                if (Gain>0. && Hip.IsValid() && Knee.IsValid())
                {
                    auto Rotate = [&](FCompactPoseBoneIndex I, const FVector& Axis, double Deg) {
                        auto Parent=Bones.GetParentBoneIndex(I);
                        if (!Parent.IsValid()) return;
                        const FQuat P=Component(Parent).GetRotation();
                        FQuat Delta(Axis,FMath::DegreesToRadians(Deg));
                        Pose[I].SetRotation((P.Inverse()*Delta*P*Pose[I].GetRotation()).GetNormalized());
                    };
                    const double Fold=Fade((A.Z-38.)/10.)*Fade((Component(Knee).GetLocation().Y-A.Y-17.)/15.);
                    Rotate(Hip,FVector::YAxisVector,(bLeft ? -1. : 1.)*Gain*4.1);
                    Rotate(Knee,FVector::XAxisVector,6.6*Fold*Gain);
                }
            }
        }

        if (Mode & 4) for (const int Sign : {1,-1})
        {
            const auto Upper=Find(Sign>0 ? TEXT("upperarm_l") : TEXT("upperarm_r"));
            const auto Hand=Find(Sign>0 ? TEXT("hand_l") : TEXT("hand_r"));
            if (!Upper.IsValid() || !Hand.IsValid()) continue;
            const auto Parent = Bones.GetParentBoneIndex(Upper);
            if (!Parent.IsValid()) continue;
            const FVector Wrist = Component(Hand).GetLocation();
            const FVector D = Wrist-Center;
            const double Width = Sign>0 ? 34.0 : 32.5;
            const double Gain = Fade((34.-FMath::Abs(D.Y))/19.)*Fade((34.-D.Z)/18.)*Fade((D.Z+30.)/14.);
            const double Gap = Width-Sign*D.X;
            // Smooth positive part with a dead zone outside the waist.
            const double Shift = Gain * FMath::Min(12.5, Gap>=3.0 ? Gap : FMath::Square(FMath::Max(0.,Gap+3.0))/12.);
            if (Shift<0.001) continue;
            const FVector Axis = Wrist-Component(Upper).GetLocation();
            const FQuat Delta=FQuat::FindBetweenNormals(Axis.GetSafeNormal(),(Axis+FVector(Sign*Shift,0.,0.)).GetSafeNormal());
            const FQuat P=Component(Parent).GetRotation();
            Pose[Upper].SetRotation((P.Inverse()*Delta*P*Pose[Upper].GetRotation()).GetNormalized());
        }
    }
        return true;
    }
};
}
FAnimInstanceProxy* UForestAnnaPose::CreateAnimInstanceProxy(){return new ForestAnna::FProxy(this);}
void UForestAnnaPose::DestroyAnimInstanceProxy(FAnimInstanceProxy* P){delete static_cast<ForestAnna::FProxy*>(P);}
