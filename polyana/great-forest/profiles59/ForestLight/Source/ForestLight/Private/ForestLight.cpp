#include "CoreMinimal.h"
#include "Animation/TransformProviderData.h"
#include "Components/InstancedSkinnedMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "UObject/StrongObjectPtr.h"

namespace ForestLight
{
using FTree = UInstancedSkinnedMeshComponent;
static TAutoConsoleVariable<int32> Mode(TEXT("gf.Light.Mode"), 0,
    TEXT("0: Play ground, MoviePipelineGameMode flight. 1: ground. 2: flight. L switches this session."));
static const FName Tag(TEXT("Seneschal.ForestLight"));
static constexpr auto Priority = ECVF_SetByPluginHighPriority;
static constexpr double RadiusCm = 15000.0;
static constexpr auto Bias = TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional");
static constexpr auto Scale = TEXT("r.Lumen.TraceDistanceScale");

struct FBatch
{
    TArray<FTransform> Transforms;
    TArray<int32> Animations;
    void Push(const FSkinnedMeshInstanceData& D)
    {
        Transforms.Add(FTransform(D.Transform));
        Animations.Add(int32(D.AnimationIndex));
    }
    void Replace(FTree* C) const
    {
        C->ClearInstances();
        C->AddInstances(Transforms, Animations, false);
    }
};
struct FSpecies
{
    TWeakObjectPtr<FTree> First, Second;
    TStrongObjectPtr<UTransformProviderData> Wind;
    FBatch Original, Inner, Outer;
    TArray<FPrimitiveInstanceId> Added;
    int32 SecondCount = 0;
};

struct FProfile
{
    TArray<FSpecies> Trees;
    TArray<TWeakObjectPtr<FTree>> Distant;
    int32 Applied = 0, Requested = 0, KeyMode = 0;
    double NextTry = 0;
    bool bWarned = false, bHeld = false;

    bool Prepare(UWorld* W)
    {
        // Use the original ring layout as a guard, including builds without editor labels.
        TArray<FTree*> Rings[3];
        for (TActorIterator<AActor> It(W); It; ++It)
        {
            TInlineComponentArray<FTree*> Parts(*It);
            if (Parts.Num() != 7) continue;
            int32 Total = 0;
            for (auto* C : Parts) Total += C->GetInstanceCount();
            int32 I = Total == 15717 ? 0 : Total == 110424 ? 1 : Total == 153275 ? 2 : -1;
            if (I < 0) continue;
#if WITH_EDITOR
            if (It->GetActorLabel() != FString::Printf(TEXT("Far_Forest_%d"), I+1)) continue;
#endif
            if (Rings[I].Num()) return false;
            for (auto* C : Parts)
            {
                if (!C->IsRegistered() || !C->CastShadow || C->GetWorld()!=W) return false;
                Rings[I].Add(C);
            }
        }
        for (auto& Ring : Rings) if (Ring.Num()!=7) return false;
        TArray<FSpecies> Staged;
        TSet<FTree*> Matched;
        int32 InnerCount = 0;
        for (FTree* A : Rings[0])
        {
            auto** Found = Rings[1].FindByPredicate([A](FTree* B){
                return B->GetSkinnedAsset()==A->GetSkinnedAsset();
            });
            if (!Found || Matched.Contains(*Found)) return false;
            FTree* B = *Found;
            Matched.Add(B);
            if (!A->GetTransformProvider() || B->GetTransformProvider() || !A->GetSkinnedAsset() ||
                A->GetNumCustomDataFloats() || B->GetNumCustomDataFloats() ||
                A->GetInstanceData().Num()!=A->GetInstanceCount() ||
                !A->GetComponentTransform().Equals(B->GetComponentTransform()) ||
                A->GetMaterials()!=B->GetMaterials() || A->bVisibleInRayTracing!=B->bVisibleInRayTracing)
                return false;
            auto& T = Staged.AddDefaulted_GetRef();
            T.First = A;
            T.Second = B;
            T.SecondCount = B->GetInstanceCount();
            T.Wind.Reset(A->GetTransformProvider());
            for (const auto& D : A->GetInstanceData())
            {
                T.Original.Push(D);
                const FVector P = A->GetComponentTransform().TransformPosition(FVector(D.Transform.GetLocation()));
                if (P.SizeSquared2D() <= RadiusCm*RadiusCm) { T.Inner.Push(D); ++InnerCount; }
                else T.Outer.Push(D);
            }
        }
        if (InnerCount != 1226) return false;
        Trees = MoveTemp(Staged);
        for (int32 I=1; I<=2; ++I) for (auto* C : Rings[I]) Distant.Add(C);
        return true;
    }

    bool Apply(UWorld* W, int32 Choice)
    {
        if (Trees.IsEmpty() && !Prepare(W)) return false;
        for (const auto& T : Trees)
            if (!T.First.IsValid() || !T.Second.IsValid() || !T.Wind.IsValid() ||
                T.Second->GetInstanceCount()!=T.SecondCount+T.Added.Num()) return false;
        for (const auto& C : Distant) if (!C.IsValid()) return false;
        const bool Ground = Choice==1;
        if (Ground || Applied==1)
        {
            for (auto& T : Trees)
            {
                FTree* A=T.First.Get();
                FTree* B=T.Second.Get();
                if (Ground)
                {
                    A->SetTransformProvider(nullptr);
                    T.Inner.Replace(A);
                    T.Added = B->AddInstances(T.Outer.Transforms, T.Outer.Animations, true);
                }
                else
                {
                    B->RemoveInstances(T.Added);
                    T.Added.Reset();
                    T.Original.Replace(A);
                    A->SetTransformProvider(T.Wind.Get());
                }
            }
            for (auto& C : Distant) C->SetCastShadow(!Ground);
        }
        // Only our own tagged overrides are removed. A user's console override wins.
        auto& M=IConsoleManager::Get();
        auto* V=M.FindConsoleVariable(Bias);
        auto* L=M.FindConsoleVariable(Scale);
        if (V) { V->Unset(Priority,Tag); V->Set(Ground ? -1.f : -1.5f,Priority,Tag); }
        if (L) { L->Unset(Priority,Tag); L->Set(1.f,Priority,Tag); }
        Applied=Choice;
        UE_LOG(LogTemp, Display, TEXT("ForestLight: %s %s bias=%.2f traceScale=%.2f"),
            *W->GetName(), Ground ? TEXT("ground") : TEXT("flight"), V?V->GetFloat():0, L?L->GetFloat():0);
        return true;
    }
    void Release()
    {
        if (!Applied) return;
        for (const TCHAR* Name : { Bias, Scale })
            if (auto* Var=IConsoleManager::Get().FindConsoleVariable(Name)) Var->Unset(Priority,Tag);
        UE_LOG(LogTemp,Display,TEXT("ForestLight: released"));
        Applied=0;
    }
};

class FModule final : public IModuleInterface
{
    UWorld* Owner=nullptr;
    TUniquePtr<FProfile> State;
    void Tick(UWorld* W, ELevelTick Type, float Delta)
    {
        if (!W || !W->IsGameWorld() || W->GetNetMode()==NM_DedicatedServer ||
            Type==LEVELTICK_PauseTick || Delta<=0 || (Owner && Owner!=W)) return;
        if (!Owner)
        {
            const FString Path=W->GetOutermost()->GetName();
            if (!Path.StartsWith(TEXT("/Game/Polyana/Maps/")) ||
                !(W->GetName()==TEXT("L_TerrainTest") || W->GetName().EndsWith(TEXT("_L_TerrainTest")))) return;
            Owner=W;
            State=MakeUnique<FProfile>();
        }
        auto& S=*State;
        const int32 Request=FMath::Clamp(Mode.GetValueOnGameThread(),0,2);
        if (S.Requested!=Request) { S.Requested=Request; S.KeyMode=0; }
        auto* GM=W->GetAuthGameMode();
        const bool Movie=GM && GM->GetClass()->GetName().Contains(TEXT("MoviePipeline"));
        int32 Choice=S.KeyMode ? S.KeyMode : Request ? Request : Movie ? 2 : 1;
        auto* PC=W->GetFirstPlayerController();
        const bool Down=!Movie && PC && (PC->IsInputKeyDown(EKeys::L) || PC->WasInputKeyJustPressed(EKeys::L));
        const bool Pressed=Down && !S.bHeld;
        S.bHeld=Down;
        if (Pressed) S.KeyMode=Choice=3-Choice;
        if (Choice==S.Applied || W->GetTimeSeconds()<S.NextTry) return;
        if (!S.Apply(W,Choice))
        {
            if (!S.bWarned && W->GetTimeSeconds()>3)
            {
                UE_LOG(LogTemp, Warning,TEXT("ForestLight: ring layout unavailable, leaving scene unchanged"));
                S.bWarned=true;
            }
            S.NextTry=W->GetTimeSeconds()+0.5;
            return;
        }
        if (Pressed && GEngine)
            GEngine->AddOnScreenDebugMessage(218915,2.5f,FColor::White,
                Choice==1 ? TEXT("Лес · Поляна · 150 м") : TEXT("Лес · Пролёт · полные тени"));
    }
    void Cleanup(UWorld* W,bool,bool)
    {
        if (Owner==W && State) { State->Release(); State.Reset(); Owner=nullptr; }
    }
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
        Cleanup(Owner,false,false);
    }
};
}
IMPLEMENT_MODULE(ForestLight::FModule, ForestLight)
