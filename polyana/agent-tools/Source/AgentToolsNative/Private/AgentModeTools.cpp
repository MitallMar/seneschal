// AgentTools: editor mode tools for AI agents.
// Runs the interactive tools of editor modes (Mesh Terrain, Modeling, Landscape and others) the way their
// palette buttons do: activate the mode, execute the tool's start command, set tool properties by name,
// then accept or cancel. Works without mouse input, focus or the mode panel being visible.

#include "AgentNativeTools.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Editor.h"
#include "EditorModeManager.h"
#include "Framework/Commands/InputBindingManager.h"
#include "Framework/Commands/UICommandInfo.h"
#include "Framework/Commands/UICommandList.h"
#include "InteractiveTool.h"
#include "InteractiveToolManager.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Subsystems/AssetEditorSubsystem.h"
#include "Toolkits/BaseToolkit.h"
#include "Tools/Modes.h"
#include "Tools/UEdMode.h"
#include "UObject/UnrealType.h"

namespace AgentModeTools
{
    static FString ToJson(const TSharedRef<FJsonObject>& Object)
    {
        FString Output;
        const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
            TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Output);
        FJsonSerializer::Serialize(Object, Writer);
        return Output;
    }

    static FString ModeError(const FString& Message)
    {
        const TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
        Object->SetBoolField(TEXT("ok"), false);
        Object->SetStringField(TEXT("error"), Message);
        return ToJson(Object);
    }

    /** Activates the mode if needed and returns it. */
    static UEdMode* EnsureMode(const FString& ModeId, FString& OutError)
    {
        if (ModeId.IsEmpty())
        {
            OutError = TEXT("ModeId is empty. Use ListEditorModes.");
            return nullptr;
        }
        const FEditorModeID Id(*ModeId);
        FEditorModeTools& Tools = GLevelEditorModeTools();
        if (!Tools.IsModeActive(Id))
        {
            Tools.ActivateMode(Id);
        }
        UEdMode* Mode = Tools.GetActiveScriptableMode(Id);
        if (Mode == nullptr)
        {
            OutError = FString::Printf(TEXT("Editor mode '%s' could not be activated. Use ListEditorModes for ids."), *ModeId);
        }
        return Mode;
    }

    static TSharedPtr<FUICommandList> ModeCommandList(UEdMode* Mode)
    {
        const TSharedPtr<FModeToolkit> Toolkit = Mode->GetToolkit().Pin();
        if (!Toolkit.IsValid())
        {
            return nullptr;
        }
        return TSharedPtr<FUICommandList>(Toolkit->GetToolkitCommands());
    }

    /** The tool manager (mode or editor scope) that has an active tool, else the mode default. */
    static UInteractiveToolManager* ManagerWithActiveTool(UEdMode* Mode)
    {
        for (const EToolsContextScope Scope : { EToolsContextScope::EdMode, EToolsContextScope::Editor })
        {
            UInteractiveToolManager* Manager = Mode->GetToolManager(Scope);
            if (Manager != nullptr && Manager->HasActiveTool(EToolSide::Left))
            {
                return Manager;
            }
        }
        return Mode->GetToolManager();
    }

    /** All commands of all known binding contexts that the list has an action for. */
    static void BoundCommands(const TSharedRef<FUICommandList>& List, TArray<TSharedPtr<FUICommandInfo>>& Out)
    {
        TArray<TSharedPtr<FBindingContext>> Contexts;
        FInputBindingManager::Get().GetKnownInputContexts(Contexts);
        for (const TSharedPtr<FBindingContext>& Context : Contexts)
        {
            if (!Context.IsValid())
            {
                continue;
            }
            TArray<TSharedPtr<FUICommandInfo>> Infos;
            FInputBindingManager::Get().GetCommandInfosFromContext(Context->GetContextName(), Infos);
            for (const TSharedPtr<FUICommandInfo>& Info : Infos)
            {
                if (Info.IsValid() && List->GetActionForCommand(Info) != nullptr)
                {
                    Out.Add(Info);
                }
            }
        }
    }

    static TSharedRef<FJsonObject> DumpObject(UObject* Object)
    {
        const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
        Result->SetStringField(TEXT("class"), Object->GetClass()->GetName());
        const TSharedRef<FJsonObject> Props = MakeShared<FJsonObject>();
        for (TFieldIterator<FProperty> It(Object->GetClass()); It; ++It)
        {
            const FProperty* Property = *It;
            if (!Property->HasAnyPropertyFlags(CPF_Edit))
            {
                continue;
            }
            FString Value;
            Property->ExportText_InContainer(0, Value, Object, Object, Object, PPF_None);
            if (Value.Len() > 300)
            {
                Value = Value.Left(300) + TEXT("...");
            }
            Props->SetStringField(Property->GetName(), Value);
        }
        Result->SetObjectField(TEXT("properties"), Props);
        return Result;
    }

    static TSharedRef<FJsonObject> ToolState(UInteractiveToolManager* Manager)
    {
        const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
        UInteractiveTool* Tool = Manager != nullptr ? Manager->GetActiveTool(EToolSide::Left) : nullptr;
        Result->SetBoolField(TEXT("ok"), true);
        Result->SetBoolField(TEXT("toolActive"), Tool != nullptr);
        if (Tool == nullptr)
        {
            return Result;
        }
        Result->SetStringField(TEXT("tool"), Manager->GetActiveToolName(EToolSide::Left));
        Result->SetStringField(TEXT("toolClass"), Tool->GetClass()->GetName());
        Result->SetBoolField(TEXT("hasAccept"), Tool->HasAccept());
        Result->SetBoolField(TEXT("canAccept"), Manager->CanAcceptActiveTool(EToolSide::Left));
        TArray<TSharedPtr<FJsonValue>> Sets;
        for (UObject* Set : Tool->GetToolProperties(false))
        {
            if (Set != nullptr)
            {
                Sets.Add(MakeShared<FJsonValueObject>(DumpObject(Set)));
            }
        }
        Result->SetArrayField(TEXT("propertySets"), Sets);
        return Result;
    }

    static FString JsonValueToText(const TSharedPtr<FJsonValue>& Value)
    {
        switch (Value->Type)
        {
        case EJson::String:
            return Value->AsString();
        case EJson::Boolean:
            return Value->AsBool() ? TEXT("True") : TEXT("False");
        case EJson::Number:
        {
            const double Number = Value->AsNumber();
            if (FMath::IsNearlyEqual(Number, FMath::RoundToDouble(Number)) && FMath::Abs(Number) < 9.0e15)
            {
                return FString::Printf(TEXT("%lld"), static_cast<long long>(FMath::RoundToDouble(Number)));
            }
            return FString::SanitizeFloat(Number);
        }
        case EJson::Object:
            return ToJson(Value->AsObject().ToSharedRef());
        case EJson::Array:
        {
            TArray<FString> Parts;
            for (const TSharedPtr<FJsonValue>& Item : Value->AsArray())
            {
                Parts.Add(JsonValueToText(Item));
            }
            return TEXT("(") + FString::Join(Parts, TEXT(",")) + TEXT(")");
        }
        default:
            return FString();
        }
    }

    /** Sets properties of the tool and its property sets. Keys: "Prop" or "SetClassSubstring.Prop". */
    static bool ApplyProperties(UInteractiveTool* Tool, const FString& PropertiesJson, TArray<TSharedPtr<FJsonValue>>& OutLog, FString& OutError)
    {
        if (PropertiesJson.TrimStartAndEnd().IsEmpty())
        {
            return true;
        }
        TSharedPtr<FJsonObject> Root;
        const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(PropertiesJson);
        if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
        {
            OutError = TEXT("PropertiesJson is not a JSON object.");
            return false;
        }
        TArray<UObject*> Targets = Tool->GetToolProperties(false);
        Targets.Insert(Tool, 0);
        for (const TPair<FString, TSharedPtr<FJsonValue>>& Pair : Root->Values)
        {
            FString SetFilter;
            FString PropName = Pair.Key;
            Pair.Key.Split(TEXT("."), &SetFilter, &PropName, ESearchCase::CaseSensitive, ESearchDir::FromEnd);
            if (PropName.IsEmpty())
            {
                PropName = Pair.Key;
            }
            const FString Text = JsonValueToText(Pair.Value);
            bool bDone = false;
            for (UObject* Target : Targets)
            {
                if (Target == nullptr || (!SetFilter.IsEmpty() && !Target->GetClass()->GetName().Contains(SetFilter)))
                {
                    continue;
                }
                FProperty* Property = FindFProperty<FProperty>(Target->GetClass(), *PropName);
                if (Property == nullptr)
                {
                    continue;
                }
                Target->PreEditChange(Property);
                const TCHAR* Rest = Property->ImportText_InContainer(*Text, Target, Target, PPF_None);
                FPropertyChangedEvent Event(Property, EPropertyChangeType::ValueSet);
                Target->PostEditChangeProperty(Event);
                FString Now;
                Property->ExportText_InContainer(0, Now, Target, Target, Target, PPF_None);
                const TSharedRef<FJsonObject> Entry = MakeShared<FJsonObject>();
                Entry->SetStringField(TEXT("set"), Target->GetClass()->GetName());
                Entry->SetStringField(TEXT("property"), PropName);
                Entry->SetStringField(TEXT("value"), Now.Left(300));
                Entry->SetBoolField(TEXT("parsed"), Rest != nullptr);
                OutLog.Add(MakeShared<FJsonValueObject>(Entry));
                if (Rest == nullptr)
                {
                    OutError = FString::Printf(TEXT("Value '%s' was not accepted by %s.%s"), *Text, *Target->GetClass()->GetName(), *PropName);
                    return false;
                }
                bDone = true;
                break;
            }
            if (!bDone)
            {
                OutError = FString::Printf(TEXT("Property '%s' not found on the tool or its property sets."), *Pair.Key);
                return false;
            }
        }
        return true;
    }
}

FString UAgentNativeTools::ListEditorModes(const FString& NameFilter)
{
    using namespace AgentModeTools;
    if (GEditor == nullptr)
    {
        return ModeError(TEXT("No editor."));
    }
    UAssetEditorSubsystem* Subsystem = GEditor->GetEditorSubsystem<UAssetEditorSubsystem>();
    TArray<TSharedPtr<FJsonValue>> Modes;
    for (const FEditorModeInfo& Info : Subsystem->GetEditorModeInfoOrderedByPriority())
    {
        const FString Id = Info.ID.ToString();
        const FString Name = Info.Name.ToString();
        if (!NameFilter.IsEmpty() && !Id.Contains(NameFilter) && !Name.Contains(NameFilter))
        {
            continue;
        }
        const TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
        Object->SetStringField(TEXT("id"), Id);
        Object->SetStringField(TEXT("name"), Name);
        Object->SetBoolField(TEXT("active"), GLevelEditorModeTools().IsModeActive(Info.ID));
        Modes.Add(MakeShared<FJsonValueObject>(Object));
    }
    const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    Result->SetBoolField(TEXT("ok"), true);
    Result->SetArrayField(TEXT("modes"), Modes);
    return ToJson(Result);
}

FString UAgentNativeTools::ListEditorModeCommands(const FString& ModeId, const FString& NameFilter)
{
    using namespace AgentModeTools;
    FString Err;
    UEdMode* Mode = EnsureMode(ModeId, Err);
    if (Mode == nullptr)
    {
        return ModeError(Err);
    }
    const TSharedPtr<FUICommandList> List = ModeCommandList(Mode);
    if (!List.IsValid())
    {
        return ModeError(TEXT("The mode has no toolkit command list (mode panel not created yet). Call again."));
    }
    TArray<TSharedPtr<FUICommandInfo>> Infos;
    BoundCommands(List.ToSharedRef(), Infos);
    TArray<TSharedPtr<FJsonValue>> Commands;
    for (const TSharedPtr<FUICommandInfo>& Info : Infos)
    {
        const FString Name = Info->GetCommandName().ToString();
        const FString Label = Info->GetLabel().ToString();
        if (!NameFilter.IsEmpty() && !Name.Contains(NameFilter) && !Label.Contains(NameFilter))
        {
            continue;
        }
        const TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
        Object->SetStringField(TEXT("context"), Info->GetBindingContext().ToString());
        Object->SetStringField(TEXT("name"), Name);
        Object->SetStringField(TEXT("label"), Label);
        Object->SetBoolField(TEXT("canExecute"), List->CanExecuteAction(Info.ToSharedRef()));
        Commands.Add(MakeShared<FJsonValueObject>(Object));
    }
    const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    Result->SetBoolField(TEXT("ok"), true);
    Result->SetStringField(TEXT("mode"), ModeId);
    Result->SetArrayField(TEXT("commands"), Commands);
    return ToJson(Result);
}

FString UAgentNativeTools::StartEditorModeTool(const FString& ModeId, const FString& CommandName, const FString& PropertiesJson)
{
    using namespace AgentModeTools;
    FString Err;
    UEdMode* Mode = EnsureMode(ModeId, Err);
    if (Mode == nullptr)
    {
        return ModeError(Err);
    }
    UInteractiveToolManager* Manager = ManagerWithActiveTool(Mode);
    if (Manager == nullptr)
    {
        return ModeError(TEXT("The mode has no tool manager."));
    }
    if (Manager->HasActiveTool(EToolSide::Left))
    {
        return ModeError(FString::Printf(TEXT("Tool '%s' is already active. Call EndActiveTool first."), *Manager->GetActiveToolName(EToolSide::Left)));
    }
    const TSharedPtr<FUICommandList> List = ModeCommandList(Mode);
    if (!List.IsValid())
    {
        return ModeError(TEXT("The mode has no toolkit command list (mode panel not created yet). Call again."));
    }
    TArray<TSharedPtr<FUICommandInfo>> Infos;
    BoundCommands(List.ToSharedRef(), Infos);
    TSharedPtr<FUICommandInfo> Command;
    for (const TSharedPtr<FUICommandInfo>& Info : Infos)
    {
        if (Info->GetCommandName().ToString().Equals(CommandName, ESearchCase::IgnoreCase))
        {
            Command = Info;
            break;
        }
    }
    if (!Command.IsValid())
    {
        return ModeError(FString::Printf(TEXT("Command '%s' is not bound in mode '%s'. Use ListEditorModeCommands."), *CommandName, *ModeId));
    }
    if (!List->CanExecuteAction(Command.ToSharedRef()))
    {
        return ModeError(FString::Printf(TEXT("Command '%s' cannot execute now (check the selection the tool needs)."), *CommandName));
    }
    // Start the tool directly and synchronously. Mode tool commands only queue the start for the next
    // tick and drop it silently when the tool refuses the selection, so the command is the fallback.
    UInteractiveTool* Tool = nullptr;
    FString StartedVia;
    for (const EToolsContextScope Scope : { EToolsContextScope::EdMode, EToolsContextScope::Editor })
    {
        UInteractiveToolManager* ScopeManager = Mode->GetToolManager(Scope);
        if (ScopeManager == nullptr || !ScopeManager->SelectActiveToolType(EToolSide::Left, CommandName))
        {
            continue;
        }
        if (!ScopeManager->CanActivateTool(EToolSide::Left, CommandName))
        {
            return ModeError(FString::Printf(TEXT("Tool '%s' refused to start with the current selection or state. Select what the tool works on first, e.g. exactly one static mesh actor."), *CommandName));
        }
        ScopeManager->ActivateTool(EToolSide::Left);
        Manager = ScopeManager;
        Tool = ScopeManager->GetActiveTool(EToolSide::Left);
        StartedVia = Scope == EToolsContextScope::EdMode ? TEXT("mode tools context") : TEXT("editor tools context");
        break;
    }
    if (Tool == nullptr)
    {
        List->ExecuteAction(Command.ToSharedRef());
        Manager = ManagerWithActiveTool(Mode);
        Tool = Manager != nullptr ? Manager->GetActiveTool(EToolSide::Left) : nullptr;
        StartedVia = TEXT("command");
        if (Tool == nullptr)
        {
            return ModeError(FString::Printf(TEXT("Command '%s' was executed but no tool is active. Some modes start tools on the next tick: call GetActiveToolState. If it stays inactive, the tool refused the current selection."), *CommandName));
        }
    }
    TArray<TSharedPtr<FJsonValue>> Log;
    if (!ApplyProperties(Tool, PropertiesJson, Log, Err))
    {
        const TSharedRef<FJsonObject> State = ToolState(Manager);
        State->SetBoolField(TEXT("ok"), false);
        State->SetStringField(TEXT("error"), Err);
        State->SetArrayField(TEXT("set"), Log);
        return ToJson(State);
    }
    const TSharedRef<FJsonObject> State = ToolState(Manager);
    State->SetStringField(TEXT("startedVia"), StartedVia);
    State->SetArrayField(TEXT("set"), Log);
    return ToJson(State);
}

FString UAgentNativeTools::GetActiveToolState(const FString& ModeId)
{
    using namespace AgentModeTools;
    FString Err;
    UEdMode* Mode = EnsureMode(ModeId, Err);
    if (Mode == nullptr)
    {
        return ModeError(Err);
    }
    return ToJson(ToolState(ManagerWithActiveTool(Mode)));
}

FString UAgentNativeTools::SetActiveToolProperties(const FString& ModeId, const FString& PropertiesJson)
{
    using namespace AgentModeTools;
    FString Err;
    UEdMode* Mode = EnsureMode(ModeId, Err);
    if (Mode == nullptr)
    {
        return ModeError(Err);
    }
    UInteractiveToolManager* Manager = ManagerWithActiveTool(Mode);
    UInteractiveTool* Tool = Manager != nullptr ? Manager->GetActiveTool(EToolSide::Left) : nullptr;
    if (Tool == nullptr)
    {
        return ModeError(TEXT("No active tool."));
    }
    TArray<TSharedPtr<FJsonValue>> Log;
    const bool bOk = ApplyProperties(Tool, PropertiesJson, Log, Err);
    const TSharedRef<FJsonObject> State = ToolState(Manager);
    State->SetBoolField(TEXT("ok"), bOk);
    if (!bOk)
    {
        State->SetStringField(TEXT("error"), Err);
    }
    State->SetArrayField(TEXT("set"), Log);
    return ToJson(State);
}

FString UAgentNativeTools::EndActiveTool(const FString& ModeId, const FString& Action, bool bExitMode)
{
    using namespace AgentModeTools;
    FString Err;
    UEdMode* Mode = EnsureMode(ModeId, Err);
    if (Mode == nullptr)
    {
        return ModeError(Err);
    }
    UInteractiveToolManager* Manager = ManagerWithActiveTool(Mode);
    const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    if (Manager != nullptr && Manager->HasActiveTool(EToolSide::Left))
    {
        const FString ToolName = Manager->GetActiveToolName(EToolSide::Left);
        EToolShutdownType Type = EToolShutdownType::Cancel;
        if (Action.Equals(TEXT("accept"), ESearchCase::IgnoreCase))
        {
            if (!Manager->CanAcceptActiveTool(EToolSide::Left))
            {
                return ModeError(FString::Printf(TEXT("Tool '%s' cannot accept yet (preview still computing or invalid settings). Try again shortly."), *ToolName));
            }
            Type = EToolShutdownType::Accept;
        }
        else if (Action.Equals(TEXT("complete"), ESearchCase::IgnoreCase))
        {
            Type = EToolShutdownType::Completed;
        }
        Manager->DeactivateTool(EToolSide::Left, Type);
        Result->SetStringField(TEXT("endedTool"), ToolName);
        Result->SetStringField(TEXT("action"), Action);
    }
    else
    {
        Result->SetStringField(TEXT("endedTool"), TEXT(""));
    }
    if (bExitMode)
    {
        GLevelEditorModeTools().ActivateDefaultMode();
    }
    Result->SetBoolField(TEXT("ok"), true);
    Result->SetBoolField(TEXT("exitedMode"), bExitMode);
    return ToJson(Result);
}
