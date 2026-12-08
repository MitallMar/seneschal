// AgentTools: entries of the level editor's menus (ToolMenus) without clicks.
// ListMenuEntries / ExecuteMenuEntry — for commands that exist only as a menu item (e.g. Build > Build Mesh Partitions).

#include "AgentNativeTools.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Framework/Commands/UICommandInfo.h"
#include "Framework/Commands/UICommandList.h"
#include "LevelEditor.h"
#include "Modules/ModuleManager.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "ToolMenus.h"

namespace AgentMenuTools
{
    // FToolMenuEntry::Command and ::Action are private in 5.8 and there is no public getter. Standard trick:
    // explicit template instantiation may name private members; a friend function hands out the member pointer.
    template <typename Tag, typename Tag::Type Member>
    struct TPrivateMember
    {
        friend typename Tag::Type GetMember(Tag) { return Member; }
    };
    struct FEntryCommandTag { using Type = TSharedPtr<const FUICommandInfo> FToolMenuEntry::*; friend Type GetMember(FEntryCommandTag); };
    struct FEntryActionTag { using Type = FToolUIActionChoice FToolMenuEntry::*; friend Type GetMember(FEntryActionTag); };
    template struct TPrivateMember<FEntryCommandTag, &FToolMenuEntry::Command>;
    template struct TPrivateMember<FEntryActionTag, &FToolMenuEntry::Action>;

    static const TSharedPtr<const FUICommandInfo>& EntryCommand(const FToolMenuEntry& Entry) { return Entry.*GetMember(FEntryCommandTag()); }
    static const FToolUIActionChoice& EntryAction(const FToolMenuEntry& Entry) { return Entry.*GetMember(FEntryActionTag()); }

    static FString ToJson(const TSharedRef<FJsonObject>& Object)
    {
        FString Output;
        const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
            TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Output);
        FJsonSerializer::Serialize(Object, Writer);
        return Output;
    }

    static FString MenuError(const FString& Message)
    {
        const TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
        Object->SetBoolField(TEXT("ok"), false);
        Object->SetStringField(TEXT("error"), Message);
        return ToJson(Object);
    }

    /** Builds the menu as the level editor would show it (dynamic sections included). */
    static UToolMenu* Generate(const FString& MenuName)
    {
        FLevelEditorModule& LevelEditor = FModuleManager::LoadModuleChecked<FLevelEditorModule>(TEXT("LevelEditor"));
        FToolMenuContext Context(LevelEditor.GetGlobalLevelEditorActions());
        return UToolMenus::Get()->GenerateMenu(FName(*MenuName), Context);
    }

    static FString EntryLabel(const FToolMenuEntry& Entry)
    {
        if (Entry.Label.IsSet())
        {
            return Entry.Label.Get().ToString();
        }
        if (EntryCommand(Entry).IsValid())
        {
            return EntryCommand(Entry)->GetLabel().ToString();
        }
        return FString();
    }

    static bool Matches(const FToolMenuEntry& Entry, const FString& Wanted)
    {
        return Entry.Name.ToString().Equals(Wanted, ESearchCase::IgnoreCase)
            || EntryLabel(Entry).Equals(Wanted, ESearchCase::IgnoreCase)
            || (EntryCommand(Entry).IsValid() && EntryCommand(Entry)->GetCommandName().ToString().Equals(Wanted, ESearchCase::IgnoreCase));
    }
}

FString UAgentNativeTools::ListMenuEntries(const FString& MenuName, const FString& NameFilter)
{
    using namespace AgentMenuTools;
    UToolMenu* Menu = Generate(MenuName);
    if (!Menu)
    {
        return MenuError(FString::Printf(TEXT("Menu not found: %s"), *MenuName));
    }
    TArray<TSharedPtr<FJsonValue>> Entries;
    for (const FToolMenuSection& Section : Menu->Sections)
    {
        for (const FToolMenuEntry& Entry : Section.Blocks)
        {
            const FString Label = EntryLabel(Entry);
            const FString Name = Entry.Name.ToString();
            if (!NameFilter.IsEmpty() && !Name.Contains(NameFilter) && !Label.Contains(NameFilter))
            {
                continue;
            }
            const TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
            Item->SetStringField(TEXT("section"), Section.Name.ToString());
            Item->SetStringField(TEXT("name"), Name);
            Item->SetStringField(TEXT("label"), Label);
            Item->SetNumberField(TEXT("type"), static_cast<int32>(Entry.Type));
            if (EntryCommand(Entry).IsValid())
            {
                Item->SetStringField(TEXT("command"), EntryCommand(Entry)->GetCommandName().ToString());
            }
            Item->SetBoolField(TEXT("isSubMenu"), Entry.IsSubMenu());
            Entries.Add(MakeShared<FJsonValueObject>(Item));
        }
    }
    const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    Result->SetBoolField(TEXT("ok"), true);
    Result->SetStringField(TEXT("menu"), MenuName);
    Result->SetArrayField(TEXT("entries"), Entries);
    return ToJson(Result);
}

FString UAgentNativeTools::ExecuteMenuEntry(const FString& MenuName, const FString& Entry)
{
    using namespace AgentMenuTools;
    UToolMenu* Menu = Generate(MenuName);
    if (!Menu)
    {
        return MenuError(FString::Printf(TEXT("Menu not found: %s"), *MenuName));
    }
    for (const FToolMenuSection& Section : Menu->Sections)
    {
        for (const FToolMenuEntry& Block : Section.Blocks)
        {
            if (!Matches(Block, Entry))
            {
                continue;
            }
            const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
            Result->SetStringField(TEXT("name"), Block.Name.ToString());
            Result->SetStringField(TEXT("label"), EntryLabel(Block));
            FString Via;
            bool bExecuted = false;
            TSharedPtr<const FUICommandList> CommandList;
            if (const FUIAction* CommandAction = Block.GetActionForCommand(Menu->Context, CommandList))
            {
                if (!CommandAction->CanExecute())
                {
                    return MenuError(FString::Printf(TEXT("Entry '%s' cannot execute now (disabled)"), *Entry));
                }
                bExecuted = CommandAction->Execute();
                Via = TEXT("command");
            }
            else if (const FUIAction* UIAction = EntryAction(Block).GetUIAction())
            {
                if (UIAction->CanExecuteAction.IsBound() && !UIAction->CanExecute())
                {
                    return MenuError(FString::Printf(TEXT("Entry '%s' cannot execute now (disabled)"), *Entry));
                }
                bExecuted = UIAction->Execute();
                Via = TEXT("ui_action");
            }
            else if (const FToolUIAction* ToolAction = EntryAction(Block).GetToolUIAction())
            {
                bExecuted = ToolAction->ExecuteAction.ExecuteIfBound(Menu->Context);
                Via = TEXT("tool_action");
            }
            else
            {
                return MenuError(FString::Printf(TEXT("Entry '%s' has no executable action (submenu or widget?)"), *Entry));
            }
            Result->SetBoolField(TEXT("ok"), bExecuted);
            Result->SetStringField(TEXT("via"), Via);
            return ToJson(Result);
        }
    }
    return MenuError(FString::Printf(TEXT("Entry '%s' not found in menu %s (use ListMenuEntries)"), *Entry, *MenuName));
}
