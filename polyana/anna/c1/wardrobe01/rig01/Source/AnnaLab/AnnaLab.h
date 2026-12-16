#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AnnaLab.generated.h"

UCLASS()
class UAnnaLabLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="AnnaLab")
    static TArray<int32> SampleFace(USkeletalMeshComponent* Face);
    UFUNCTION(BlueprintCallable, Category="AnnaLab")
    static bool DumpPose(USkeletalMeshComponent* Face, FString Tag);
};
