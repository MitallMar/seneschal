#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimNodeBase.h"
#include "AnimGraphNode_Base.h"
#include "AnnaProportions.generated.h"

USTRUCT(BlueprintInternalUseOnly)
struct FAnimNode_AnnaProportions : public FAnimNode_Base
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=Links)
    FPoseLink SourcePose;
    virtual void Initialize_AnyThread(const FAnimationInitializeContext& C) override { SourcePose.Initialize(C); }
    virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& C) override { SourcePose.CacheBones(C); }
    virtual void Update_AnyThread(const FAnimationUpdateContext& C) override { SourcePose.Update(C); }
    virtual void Evaluate_AnyThread(FPoseContext& Output) override;
};

UCLASS()
class UAnimGraphNode_AnnaProportions : public UAnimGraphNode_Base
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, Category=Settings)
    FAnimNode_AnnaProportions Node;
public:
    virtual FText GetNodeTitle(ENodeTitleType::Type) const override { return FText::FromString(TEXT("Anna Proportions")); }
    virtual FText GetMenuCategory() const override { return FText::FromString(TEXT("AnnaLab")); }
};
