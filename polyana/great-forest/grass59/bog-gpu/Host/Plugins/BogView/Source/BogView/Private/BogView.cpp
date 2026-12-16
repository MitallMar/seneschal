#include "CoreMinimal.h"
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "Slate/SceneViewport.h"
#include "HAL/IConsoleManager.h"

class FBogView : public IModuleInterface
{
    IConsoleObject* Command = nullptr;
    static void Resize(const TArray<FString>& Args, UWorld* W)
    {
        if (!W || W->WorldType != EWorldType::PIE || !W->GetMapName().EndsWith(TEXT("L_TerrainTest"))) return;
        if (!FParse::Param(FCommandLine::Get(), TEXT("BogGPU1612")) || Args.Num()!=1) return;
        auto* Client = W->GetGameViewport();
        auto* View = Client ? Client->GetGameViewport() : nullptr;
        if (!View) return;
        if (Args[0] == TEXT("fixed")) View->SetFixedViewportSize(2046,1280);
        else if (Args[0] == TEXT("reset")) View->SetFixedViewportSize(0,0);
        UE_LOG(LogTemp, Display, TEXT("BogView %s %s"), *Args[0], *View->GetSizeXY().ToString());
    }
public:
    void StartupModule() override
    {
        Command = IConsoleManager::Get().RegisterConsoleCommand(
            TEXT("BogView.Set"), TEXT("Temporary PIE test: fixed or reset"),
            FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&FBogView::Resize), ECVF_Default);
    }
    void ShutdownModule() override
    {
        if (Command) IConsoleManager::Get().UnregisterConsoleObject(Command);
    }
};
IMPLEMENT_MODULE(FBogView,BogView)
