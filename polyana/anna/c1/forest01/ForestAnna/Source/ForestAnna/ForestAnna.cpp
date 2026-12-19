#include "ForestAnnaPose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/LODSyncComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Modules/ModuleManager.h"

namespace ForestAnna
{
static TAutoConsoleVariable<int32> Enable(TEXT("gf.Anna"),1,TEXT("1 Anna W, 0 original Quinn"));
struct FPlayer
{
    TWeakObjectPtr<AActor> Anna;
    TWeakObjectPtr<USkeletalMeshComponent> Source,Body,Outfit;
    EVisibilityBasedAnimTickOption OldTick{};
    bool OldVisible=true;
    bool Failed=false;
    void Release()
    {
        if(auto* S=Source.Get())
        {
            S->VisibilityBasedAnimTickOption=OldTick;
            S->SetVisibility(OldVisible,false);
        }
        if(auto* A=Anna.Get()) A->Destroy();
        Anna.Reset(); Source.Reset(); Outfit.Reset(); Body.Reset();
    }
    bool Attach(ACharacter* Player,USkeletalMeshComponent* S)
    {
        UClass* Class=LoadClass<AActor>(nullptr,TEXT("/Game/MetaHumans/MHC_Anna_C1_Full/BP_MHC_Anna_C1_Full.BP_MHC_Anna_C1_Full_C"));
        auto* Suit=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Wardrobe/OutfitW.OutfitW"));
        auto* Mask=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wardrobe/M_Sleeves.M_Sleeves"));
        if (!Class || !Suit || !Mask) return false;
        FActorSpawnParameters P;
        P.Owner=Player;
        P.ObjectFlags|=RF_Transient;
        P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        AActor* A=Player->GetWorld()->SpawnActor<AActor>(Class,S->GetComponentTransform(),P);
        if (!A) return false;
        Anna=A;
        A->Tags.AddUnique(TEXT("AnnaW"));
        A->SetActorEnableCollision(false);
        if (!A->AttachToComponent(S,FAttachmentTransformRules::SnapToTargetNotIncludingScale)) return false;
        TInlineComponentArray<USkeletalMeshComponent*> Meshes(A);
        USkeletalMeshComponent* B=nullptr;
        USkeletalMeshComponent* Face=nullptr;
        for(auto* M:Meshes)
        {
            if (M->GetFName()==TEXT("Body")) B=M;
            if (M->GetFName()==TEXT("Face")) Face=M;
        }
        if (!B || !Face || !B->GetSkeletalMeshAsset() || !Face->GetSkeletalMeshAsset() ||
            B->GetSkeletalMeshAsset()->GetSkeleton()!=Suit->GetSkeleton()) return false;
        Body=B;
        if(auto* Sync=A->FindComponentByClass<ULODSyncComponent>()) Sync->ForcedLOD=0;
        B->SetMaterial(0,Mask);
        B->AddTickPrerequisiteComponent(S);
        B->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        B->SetAnimInstanceClass(UForestAnnaPose::StaticClass());
        auto* Inst=Cast<UForestAnnaPose>(B->GetAnimInstance());
        if (!Inst) return false;
        Inst->Driver=S;
        auto* C=NewObject<USkeletalMeshComponent>(A,TEXT("TravelW"),RF_Transient);
        C->SetupAttachment(B);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetSkeletalMeshAsset(Suit);
        C->RegisterComponent();
        C->SetLeaderPoseComponent(B,true,false);
        Outfit=C;
        Source=S;
        OldVisible=S->IsVisible();
        OldTick=S->VisibilityBasedAnimTickOption;
        S->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        S->SetVisibility(false,false);
        UE_LOG(LogTemp,Display,TEXT("ForestAnna: attached W to %s, body %s, suit %s"),*Player->GetName(),*B->GetName(),*Suit->GetName());
        return true;
    }
    void Tick(ACharacter* Player)
    {
        USkeletalMeshComponent* S=Player ? Player->GetMesh() : nullptr;
        if (!S || Source.Get()!=S || !Anna.IsValid() || !Body.IsValid() || !Outfit.IsValid())
        {
            Release();
            if (!S || Failed || !S->GetSkeletalMeshAsset() || S->GetSkeletalMeshAsset()->GetFName()!=TEXT("SKM_Quinn_Simple")) return;
            if (!Attach(Player,S))
            {
                Failed=true;
                Release();
                UE_LOG(LogTemp,Warning,TEXT("ForestAnna: attachment failed, kept Quinn"));
                return;
            }
        }
        auto* B=Body.Get();
        for(const bool Left : {true,false})
        {
            const FVector D=B->GetSocketLocation(Left ? TEXT("calf_l") : TEXT("calf_r"))-
                B->GetSocketLocation(Left ? TEXT("thigh_l") : TEXT("thigh_r"));
            const double T=FMath::Clamp((FVector::DotProduct(D,B->GetRightVector())-16.)/18.,0.,1.);
            Outfit->SetMorphTarget(Left ? TEXT("Fitv10L") : TEXT("Fitv10R"),T*T*(3.-2.*T));
        }
    }
};
class FModule final : public IModuleInterface
{
    TMap<UWorld*,FPlayer> Worlds;
    void Tick(UWorld* W,ELevelTick Type,float Dt)
    {
        if (!W || !W->IsGameWorld() || W->GetNetMode()==NM_DedicatedServer || Type==LEVELTICK_PauseTick ||
            !W->GetOutermost()->GetName().StartsWith(TEXT("/Game/Polyana/Maps/")) ||
            !(W->GetName()==TEXT("L_TerrainTest") || W->GetName().EndsWith(TEXT("_L_TerrainTest")))) return;
        auto* GM=W->GetAuthGameMode();
        if (!GM || GM->GetClass()->GetFName()!=TEXT("BP_ThirdPersonGameMode_C") || !Enable.GetValueOnGameThread())
        {
            if (auto* Player=Worlds.Find(W)) {Player->Release(); Worlds.Remove(W);}
            return;
        }
        auto* PC=W->GetFirstPlayerController();
        Worlds.FindOrAdd(W).Tick(PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr);
    }
    void Cleanup(UWorld* W,bool,bool){Worlds.Remove(W);}
public:
    void StartupModule() override
    {
        FWorldDelegates::OnWorldPostActorTick.AddRaw(this,&FModule::Tick);
        FWorldDelegates::OnWorldCleanup.AddRaw(this,&FModule::Cleanup);
    }
    void ShutdownModule() override
    {
        FWorldDelegates::OnWorldPostActorTick.RemoveAll(this);
        FWorldDelegates::OnWorldCleanup.RemoveAll(this);
        Worlds.Empty();
    }
};
}
IMPLEMENT_MODULE(ForestAnna::FModule, ForestAnna)
