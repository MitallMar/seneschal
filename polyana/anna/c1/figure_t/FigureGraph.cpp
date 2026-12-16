// Editor-only authoring tool. All nodes saved to the asset are stock engine nodes.
#include "AnnaLab.h"
#include "Animation/AnimBlueprint.h"
#include "Engine/SkeletalMesh.h"
#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphSchema.h"
#include "AnimGraphNode_ModifyBone.h"
#include "AnimGraphNode_ModifyCurve.h"
#include "AnimGraphNode_LocalToComponentSpace.h"
#include "AnimGraphNode_ComponentToLocalSpace.h"
#include "Kismet2/BlueprintEditorUtils.h"

namespace
{
template <typename T>
T* Insert(UEdGraph* Graph, int32 X, int32 Y)
{
    FGraphNodeCreator<T> Make(*Graph);
    T* Node = Make.CreateNode(false);
    Node->NodePosX = X;
    Node->NodePosY = Y;
    Make.Finalize();
    return Node;
}

bool Chain(UEdGraphPin*& Tail, UEdGraphNode* Next)
{
    UEdGraphPin* Input = nullptr;
    UEdGraphPin* Output = nullptr;
    for (UEdGraphPin* P : Next->Pins)
    {
        if (P->Direction == EGPD_Output && !P->bHidden) Output = P;
        if (P->Direction == EGPD_Input && P->PinType.PinCategory == TEXT("struct") &&
            P->PinType.PinSubCategoryObject.IsValid() &&
            P->PinType.PinSubCategoryObject->GetName().Contains(TEXT("PoseLink"))) Input = P;
    }
    if (!Input || !Output || !Next->GetSchema()->TryCreateConnection(Tail, Input))
    {
        UE_LOG(LogTemp, Error, TEXT("Chain failed at %s"), *Next->GetName());
        return false;
    }
    Tail = Output;
    return true;
}
}

bool UAnnaLabLibrary::BuildFigure(UAnimBlueprint* BP, USkeletalMesh* Mesh)
{
    if (!BP || !Mesh || BP->GetPathName() != TEXT("/Game/Anna/Figure/ABP_Anna_T.ABP_Anna_T")) return false;
    UEdGraph* G = nullptr;
    for (UEdGraph* Graph : BP->FunctionGraphs)
        if (Graph->GetFName() == TEXT("AnimGraph")) G = Graph;
    if (!G) return false;
    UEdGraphNode* Root = nullptr;
    for (UEdGraphNode* N : G->Nodes)
        if (N->GetClass()->GetName() == TEXT("AnimGraphNode_Root")) Root = N;
    if (!Root) return false;
    UEdGraphPin* Result = Root->FindPin(TEXT("Result"));
    if (!Result || Result->LinkedTo.Num() != 1) return false;
    UEdGraphPin* Tail = Result->LinkedTo[0];
    const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
    const auto& Local = Ref.GetRefBonePose();
    const int32 Head = Ref.FindBoneIndex(TEXT("head"));
    if (Head < 0) return false;
    FTransform H = FTransform::Identity;
    for (int32 I=Head; I != INDEX_NONE; I=Ref.GetParentIndex(I)) H *= Local[I];
    BP->Modify();
    G->Modify();
    Root->Modify();
    Result->BreakLinkTo(Tail);
    int32 X = Root->NodePosX;
    const int32 Y = Root->NodePosY;
    if (!Chain(Tail, Insert<UAnimGraphNode_LocalToComponentSpace>(G, X, Y))) return false;
    auto Bone = [&](FName Name, const FVector& Offset, bool IsHead = false)
    {
        FGraphNodeCreator<UAnimGraphNode_ModifyBone> Make(*G);
        auto* N = Make.CreateNode(false);
        N->NodePosX = X += 410;
        N->NodePosY = Y;
        auto& Op = N->Node;
        Op.BoneToModify.BoneName = Name;
        Op.TranslationMode = BMM_Additive;
        Op.TranslationSpace = IsHead ? BCS_BoneSpace : BCS_ParentBoneSpace;
        Op.Translation = Offset;
        if (IsHead)
        {
            Op.ScaleMode = BMM_Additive;
            Op.ScaleSpace = BCS_ParentBoneSpace;
            Op.Scale = FVector(0.91);
        }
        Make.Finalize();
        auto Set = [&](FName Pin, FVector V)
        {
            auto* P = N->FindPin(Pin);
            if (!P) return false;
            const FString Str = FString::Printf(TEXT("%.10f,%.10f,%.10f"), V.X,V.Y,V.Z);
            N->GetSchema()->TrySetDefaultValue(*P, Str);
            UE_LOG(LogTemp, Display, TEXT("FIGURE %s %s"), *Name.ToString(), *P->DefaultValue);
            return true;
        };
        return Set(TEXT("Translation"), Offset) && (!IsHead || Set(TEXT("Scale"), Op.Scale)) && Chain(Tail,N);
    };
    if (!Bone(TEXT("pelvis"), FVector(0,0,8))) return false;
    const double Lower = 1.0 + 0.25 * 41.777565 / 39.1606;
    for (const FString& S : {FString(TEXT("_l")), FString(TEXT("_r"))})
    {
        const auto Part = [&](const TCHAR* Stem, double Weight)
        {
            const FName Key(*(FString(Stem)+S));
            const int32 I = Ref.FindBoneIndex(Key);
            return I >= 0 && Bone(Key, Local[I].GetTranslation() * (Weight*8.0/80.93816));
        };
        if (!Part(TEXT("calf"),0.75) || !Part(TEXT("foot"),Lower) ||
            !Part(TEXT("thigh_twist_01"),-0.53) || !Part(TEXT("thigh_twist_02"),0.55) ||
            !Part(TEXT("calf_twist_01"),Lower) || !Part(TEXT("calf_twist_02"),Lower)) return false;
    }
    if (!Bone(TEXT("head"), H.InverseTransformPosition(FVector(0,0,147.83377))*0.09, true)) return false;
    if (!Chain(Tail,Insert<UAnimGraphNode_ComponentToLocalSpace>(G,X+=410,Y))) return false;
    auto* Curves = Insert<UAnimGraphNode_ModifyCurve>(G,X+=410,Y);
    auto* Prop = FindFProperty<FStructProperty>(Curves->GetClass(), TEXT("Node"));
    if (!Prop) return false;
    auto* Op = Prop->ContainerPtrToValuePtr<FAnimNode_ModifyCurve>(Curves);
    Op->ApplyMode = EModifyCurveApplyMode::Blend;
    Op->Alpha = 1.f;
    for (FName K : {FName("AnnaBustE"), FName("Slimt8"), FName("Curvea4T")})
        Op->CurveMap.Add(K,1.f);
    Root->NodePosX = X+480;
    if (!Chain(Tail,Curves) || !G->GetSchema()->TryCreateConnection(Tail,Result)) return false;
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return true;
}
