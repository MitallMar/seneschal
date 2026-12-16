#include "CoreMinimal.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "NiagaraSystemInstanceController.h"
#include "NiagaraEmitterInstance.h"
#include "NiagaraDataSetAccessor.h"

namespace ForestFire {
struct FTrack { double Theta, Drift; };
static double Ease(double A) {
 A=FMath::Clamp(A,0.,1.);
 return A*A*(3.-2.*A);
}
struct FFire {
 inline static const FVector Center{-4,484,0};
 // Only the fluid simulation at the pot. Niagara does not serialize this scale.
 TWeakObjectPtr<UNiagaraComponent> Flame;
 double NextFlameSearch=0;
 void BindFlame(UWorld* W) {
  if(Flame.IsValid() || W->GetTimeSeconds()<NextFlameSearch) return;
  NextFlameSearch=W->GetTimeSeconds()+1;
  for(TActorIterator<AActor> It(W); It; ++It) {
   if(FVector::DistSquared(It->GetActorLocation(),Center)>300.*300.) continue;
   auto* C=It->FindComponentByClass<UNiagaraComponent>();
   if(!C || !C->GetAsset() ||
      C->GetAsset()->GetPathName()!=TEXT("/Game/Polyana/FX/NS_Campfire_Fluid.NS_Campfire_Fluid")) continue;
   Flame=C;
   C->SetCustomTimeDilation(0.55f);
   UE_LOG(LogTemp,Display,TEXT("ForestFire: flame %.2f %s"),C->GetCustomTimeDilation(),*C->GetPathName());
   return;
  }
 }
 TWeakObjectPtr<UNiagaraComponent> Source;
 TWeakObjectPtr<UStaticMeshComponent> Pot;
 TArray<TWeakObjectPtr<UStaticMeshComponent>> Pool;
 TMap<int32,FTrack> Paths;
 double NextSearch=0;
 bool bReplaced=false;
 TMap<int32,int32> Slots;
 void Reset() {
  if(bReplaced && Source.IsValid()) Source->SetHiddenInGame(false,false);
  for(auto& C:Pool) if(C.IsValid()) C->DestroyComponent();
  Pool.Reset(); Paths.Reset(); Source.Reset(); Pot.Reset();
  bReplaced=false; Slots.Reset();
 }
 bool Find(UWorld* W) {
  for(TActorIterator<AActor> It(W); It; ++It) {
   if(FVector::DistSquared(It->GetActorLocation(),Center)>300.*300.) continue;
   if(auto* C=It->FindComponentByClass<UNiagaraComponent>(); C && C->GetAsset() &&
      C->GetAsset()->GetPathName()==TEXT("/Game/Polyana/FX/NS_Campfire_Sparks.NS_Campfire_Sparks")) Source=C;
   if(auto* A=Cast<AStaticMeshActor>(*It)) {
    auto* C=A->GetStaticMeshComponent();
    if(C && C->GetStaticMesh() && C->GetStaticMesh()->GetName()==TEXT("ufljdc2fa_LOD0_TIER1_000")) Pot=C;
   }
  }
  if(!Source.IsValid() || !Pot.IsValid() || !Source->GetRenderingEnabled() || Source->bHiddenInGame) return false;
  auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"));
  auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"));
  if(!Mesh || !Mat) return false;
  AActor* Owner=Source->GetOwner();
  auto* MID=UMaterialInstanceDynamic::Create(Mat,Owner);
  MID->SetVectorParameterValue(TEXT("Color"),FLinearColor(2.9f,.75f,.085f,1));
  for(int32 I=0;I<40;++I) {
   auto* C=NewObject<UStaticMeshComponent>(Owner,MakeUniqueObjectName(Owner,UStaticMeshComponent::StaticClass(),TEXT("ForestGlow")),RF_Transient);
   C->SetMobility(EComponentMobility::Movable);
   C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
   C->SetGenerateOverlapEvents(false);
   C->SetCanEverAffectNavigation(false);
   C->SetCastShadow(false);
   C->SetVisibility(false);
   C->SetStaticMesh(Mesh); C->SetMaterial(0,MID);
   C->RegisterComponent();
   Pool.Add(C);
  }
  UE_LOG(LogTemp,Display,TEXT("ForestFire: ready %s / %s"),*Source->GetPathName(),*Pot->GetPathName());
  return true;
 }
 FVector Bend(int32 K,FVector P,const FTransform& T) {
  FVector Q=T.InverseTransformPosition(P);
  const double Z=Q.Z,R=Q.Size2D();
  if(Z < -15 || Z>=61) return P;
  if(!Paths.Contains(K)) {
   FVector Axis=T.InverseTransformVectorNoScale(FVector(.23,.974,0));
   double Side=Q.X*Axis.X+Q.Y*Axis.Y>0 ? 0. : UE_DOUBLE_PI;
   Paths.Add(K,FTrack{FMath::Atan2(Axis.Y,Axis.X)+Side+.38*FMath::Sin(13.*K),FMath::Sin(K*57.23)});
  }
  const auto& Track=Paths.FindChecked(K);
  // Stay outside the bowl through the rim. Ease back in XY above it.
  const double A=Track.Theta+Track.Drift*FMath::Clamp((Z+12)*.008,0.,.38);
  const FVector Dir(FMath::Cos(A),FMath::Sin(A),0);
  const FVector XY(Q.X,Q.Y,0);
  const double Edge=12.+7.*Ease((Z+2)/12)+1.4*Ease((Z-10)/6);
  const double Rad=FMath::Max(Edge+1.6+Track.Drift,R);
  FVector D=Dir*Rad;
  if(R>22.) {
   const double Delta=FMath::FindDeltaAngleRadians(A,FMath::Atan2(Q.Y,Q.X));
   const double Turn=A+Ease((R-22.)/12.)*Delta;
   D=FVector(FMath::Cos(Turn),FMath::Sin(Turn),0)*Rad;
  }
  D=FMath::Lerp(XY,D,Ease((Z+15)/14.)*(1.-Ease((Z-23)/38.)));
  D.Z=Z;
  return T.TransformPosition(D);
 }

 bool Update() {
  auto* C=Source.Get();
  if(!C || !Pot.IsValid() || !C->IsActive() || Pool.IsEmpty()) return false;
  auto Ctrl=C->GetSystemInstanceController();
  if(!Ctrl || !Ctrl->IsValid()) return false;
  // PostActorTick, game thread only. Finish any outstanding CPU simulation before reading.
  Ctrl->WaitForConcurrentTickAndFinalize();
  if(!Ctrl->IsValid()) return false;
  auto* System=Ctrl->GetSystemInstance_Unsafe();
  auto Emitters=System->GetEmitters();
  if(Emitters.Num()!=1 || Emitters[0]->IsComplete()) return false;
  auto& E=Emitters[0].Get();
  auto& Data=E.GetParticleData();
  auto* Buf=Data.GetCurrentData();
  if(!Buf || Buf->GetNumInstances()>uint32(Pool.Num())) return false;
  auto Pos=FNiagaraDataSetAccessor<FNiagaraPosition>::CreateReader(Data,TEXT("Position"));
  auto Id=FNiagaraDataSetAccessor<int32>::CreateReader(Data,TEXT("UniqueID"));
  auto Age=FNiagaraDataSetAccessor<float>::CreateReader(Data,TEXT("NormalizedAge"));
  auto Size=FNiagaraDataSetAccessor<FVector2f>::CreateReader(Data,TEXT("SpriteSize"));
  int32 N=Buf->GetNumInstances();
  if(N && !(Pos.IsValid() && Id.IsValid() && Age.IsValid() && Size.IsValid())) return false;
  const auto T=Pot->GetComponentTransform();
  const auto Convert=System->GetLWCConverter(E.IsLocalSpace());
  TSet<int32> Alive;
  for(int32 I=0;I<N;++I) Alive.Add(Id.Get(I));
  if(Alive.Num()!=N) return false;
  TSet<int32> Used;
  for(auto It=Slots.CreateIterator();It;++It) {
   if(!Alive.Contains(It.Key())) {
    if(!Pool[It.Value()].IsValid()) return false;
    Pool[It.Value()]->SetVisibility(false);
    It.RemoveCurrent();
   } else Used.Add(It.Value());
  }
  for(int32 I=0;I<N;++I) {
   int32 K=Id.Get(I);
   if(!Slots.Contains(K)) {
    int32 Slot=0;
    while(Used.Contains(Slot)) ++Slot;
    if(!Pool.IsValidIndex(Slot) || !Pool[Slot].IsValid()) return false;
    Slots.Add(K,Slot);
    Used.Add(Slot);
    Pool[Slot]->ComponentTags={FName(*FString::FromInt(K))};
   }
   FVector P=Convert.ConvertSimulationPositionToWorld(Pos.Get(I));
   if(E.IsLocalSpace()) P=C->GetComponentTransform().TransformPosition(P);
   const double S=Size.Get(I).X*.0062*FMath::Clamp((1.-Age.Get(I))*5,.02,1.);
   auto* Glow=Pool[Slots.FindChecked(K)].Get();
   if(!Glow) return false;
   Glow->SetWorldTransform(FTransform(FQuat::Identity,Bend(K,P,T),FVector(S,S,S*1.6)),false,nullptr,ETeleportType::TeleportPhysics);
   Glow->SetVisibility(true);
  }
  for(auto It=Paths.CreateIterator();It;++It) if(!Alive.Contains(It.Key())) It.RemoveCurrent();
  if(!bReplaced) {
   // The non-solo Niagara scene proxy can keep drawing after SetRenderingEnabled(false).
   // Hide only the source primitive. CPU simulation and separate glows stay active.
   C->SetHiddenInGame(true,false); bReplaced=true;
   UE_LOG(LogTemp,Display,TEXT("ForestFire: rendering %d redirected sparks"),N);
  }
  return true;
 }
 void Tick(UWorld* W) {
  BindFlame(W);
  if(Pool.IsEmpty()) {
   if(W->GetTimeSeconds()<NextSearch) return;
   NextSearch=W->GetTimeSeconds()+1;
   if(!Find(W)) { Reset(); return; }
  }
  if(!Update()) Reset();
 }
};
class FModule final : public IModuleInterface {
 TMap<UWorld*,FFire> Fires;
 void Tick(UWorld* W,ELevelTick Type,float Delta) {
  if(!W || !W->IsGameWorld() || W->GetNetMode()==NM_DedicatedServer || Type==LEVELTICK_PauseTick || Delta<=0) return;
  if(!W->GetMapName().EndsWith(TEXT("L_TerrainTest"))) return;
  Fires.FindOrAdd(W).Tick(W);
 }
 void Cleanup(UWorld* W,bool,bool) { Fires.Remove(W); }
public:
 void StartupModule() override {
  FWorldDelegates::OnWorldPostActorTick.AddRaw(this,&FModule::Tick);
  FWorldDelegates::OnWorldCleanup.AddRaw(this,&FModule::Cleanup);
 }
 void ShutdownModule() override {
  FWorldDelegates::OnWorldPostActorTick.RemoveAll(this);
  FWorldDelegates::OnWorldCleanup.RemoveAll(this);
  for(auto& Pair:Fires) Pair.Value.Reset();
  Fires.Reset();
 }
};
}
IMPLEMENT_MODULE(ForestFire::FModule, ForestFire)
