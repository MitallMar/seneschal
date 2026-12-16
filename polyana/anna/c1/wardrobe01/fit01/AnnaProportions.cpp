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
    // Optional clearance for the travel outfit only. Rotate the upper arm in
    // component space about the shoulder, preserving local elbow and hand transforms.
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
