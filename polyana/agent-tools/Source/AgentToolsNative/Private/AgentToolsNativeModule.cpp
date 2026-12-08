// AgentTools: native (C++) toolset for AI agents.

#include "AgentNativeTools.h"

#include "Misc/CoreDelegates.h"
#include "Modules/ModuleInterface.h"
#include "Modules/ModuleManager.h"
#include "ToolsetRegistry/UToolsetRegistry.h"

/** Registers the native toolset with the Toolset Registry when the module loads. */
class FAgentToolsNativeModule : public IModuleInterface
{
public:

    virtual void StartupModule() override
    {
        if (UToolsetRegistry::IsAvailable())
        {
            RegisterToolset();
        }
        else
        {
            PostEngineInitHandle = FCoreDelegates::GetOnPostEngineInit().AddRaw(this, &FAgentToolsNativeModule::RegisterToolset);
        }
    }

    virtual void ShutdownModule() override
    {
        if (PostEngineInitHandle.IsValid())
        {
            FCoreDelegates::GetOnPostEngineInit().Remove(PostEngineInitHandle);
            PostEngineInitHandle.Reset();
        }
    }

private:

    void RegisterToolset()
    {
        if (UToolsetRegistry::IsAvailable() && !UToolsetRegistry::IsToolsetClassRegistered(UAgentNativeTools::StaticClass()))
        {
            UToolsetRegistry::RegisterToolsetClass(UAgentNativeTools::StaticClass());
        }
    }

    FDelegateHandle PostEngineInitHandle;
};

IMPLEMENT_MODULE(FAgentToolsNativeModule, AgentToolsNative)
