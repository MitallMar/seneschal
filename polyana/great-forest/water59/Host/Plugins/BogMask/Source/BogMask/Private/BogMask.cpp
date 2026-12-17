#include "CoreMinimal.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Materials/Material.h"
#include "UObject/StrongObjectPtr.h"

// Editor-only, one dedicated process. Keep the transient texture alive until exit.
class FBogMask : public IModuleInterface
{
    IConsoleObject* Command = nullptr;
    TStrongObjectPtr<UTexture2D> Preview;

    void Apply(const TArray<FString>& Args, UWorld* W)
    {
        if (!W || W->WorldType != EWorldType::Editor || Preview.IsValid() || !Args.IsEmpty()
            || W->GetPathName() != TEXT("/Game/Polyana/Maps/L_TerrainTest.L_TerrainTest")
            || !FParse::Param(FCommandLine::Get(), TEXT("BogWater1712"))
            || !FParse::Param(FCommandLine::Get(), TEXT("BogMaskTrial"))) return;
        auto* Mask = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Polyana/Terrain/Masks/T_GF_Duckweed.T_GF_Duckweed"));
        auto* Mat = LoadObject<UMaterial>(nullptr, TEXT("/Game/Polyana/Materials/M_GF_SwampWater.M_GF_SwampWater"));
        constexpr int N = 1024;
        constexpr int Size = 2 * N;
        if (!Mask || !Mat || Mask->Source.GetSizeX() != N || Mask->Source.GetSizeY() != N) return;
        TArray64<uint8> Input, Output;
        if (!Mask->Source.GetMipData(Input, 0)) return;
        int Step = Mask->Source.GetFormat() == TSF_G8 ? 1 : Mask->Source.GetFormat() == TSF_BGRA8 ? 4 : 0;
        UE_LOG(LogTemp, Display, TEXT("BogMask format %d stride %d"), int(Mask->Source.GetFormat()), Step);
        if (!Step || Input.Num() != Step*N*N) return;
        auto Read = [&](int X, int Y) {
            X = FMath::Clamp(X, 0, N-1);
            Y = FMath::Clamp(Y, 0, N-1);
            return Input[(X+N*Y)*Step + (Step==4 ? 2 : 0)] / 255.f;
        };
        auto Sample = [&](double X, double Y) {
            int I = FMath::FloorToInt(X), J = FMath::FloorToInt(Y);
            float U = float(X-I), V = float(Y-J);
            return FMath::Lerp(FMath::Lerp(Read(I,J), Read(I+1,J), U),
                FMath::Lerp(Read(I,J+1), Read(I+1,J+1), U), V);
        };
        Output.SetNumZeroed(int64(Size)*Size);
        int Before=0, After=0;
        for (int Y=0; Y<Size; ++Y)
        for (int X=0; X<Size; ++X)
        {
            double U = (X+.5)*.5-.5, V = (Y+.5)*.5-.5;
            float Base = Sample(U,V);
            if (Base < .01f) continue;
            // Keep the original open-water exclusions. Work in metres across 80 m.
            FVector2D P((X+.5)*80./Size-40.,(Y+.5)*80./Size-40.);
            auto Noise = [&](double L, double K) {
                return FMath::PerlinNoise2D(P/L+FVector2D(38.26+K,17.92-K));
            };
            float Dx = .79f*Noise(1.05,1)+.26f*Noise(.36,8)+.072f*Noise(.14,2);
            float Dy = .69f*Noise(1.21,4)+.24f*Noise(.38,9)+.081f*Noise(.16,12);
            float Drift = Sample(U+Dx*N/80.,V+Dy*N/80.);
            float Holes = Noise(.79,15)+.53f*Noise(.29,21)+.21f*Noise(.102,24);
            float Density = FMath::Min(1.12f*Base,.18f*Base+.82f*Drift);
            Density *= FMath::Lerp(.15f,1.04f,FMath::SmoothStep(-.58f,.12f,Holes));
            Output[Y*Size+X] = uint8(FMath::Clamp(FMath::RoundToInt(255*Density),0,255));
            Before += Base>.45f;
            After += Density>.45f;
        }
        if (After <= Before/4 || After>=Before) return;
        Preview.Reset(UTexture2D::CreateTransient(Size, Size, PF_G8, NAME_None, Output));
        if (!Preview.IsValid()) return;
        Preview->SRGB=false;
        Preview->NeverStream=true;
        Preview->UpdateResource();
        Mat->OverrideTexture(Mask, Preview.Get(), W->GetFeatureLevel());
        UE_LOG(LogTemp, Display, TEXT("BogMask preview active threshold .45 %d -> %d"), Before, After);
    }

public:
    void StartupModule() override
    {
        Command=IConsoleManager::Get().RegisterConsoleCommand(
            TEXT("BogMask.Preview"), TEXT("One transient preview until this editor exits"),
            FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(this,&FBogMask::Apply), ECVF_Default);
    }
    void ShutdownModule() override
    {
        if (Command) IConsoleManager::Get().UnregisterConsoleObject(Command);
        Preview.Reset();
    }
};
IMPLEMENT_MODULE(FBogMask,BogMask)
