#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "ForestAnnaPose.generated.h"

UCLASS(Transient)
class UForestAnnaPose : public UAnimInstance
{
    GENERATED_BODY()
public:
    TWeakObjectPtr<USkeletalMeshComponent> Driver;
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override;
};
