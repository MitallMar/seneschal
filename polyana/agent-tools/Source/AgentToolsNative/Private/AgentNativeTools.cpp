// AgentTools: native (C++) toolset for AI agents.

#include "AgentNativeTools.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Editor.h"
#include "Framework/Application/SlateApplication.h"
#include "Framework/Commands/InputBindingManager.h"
#include "Framework/Commands/UICommandInfo.h"
#include "Framework/Commands/UICommandList.h"
#include "HAL/PlatformTime.h"
#include "Input/Events.h"
#include "InputCoreTypes.h"
#include "Layout/Children.h"
#include "Misc/PackageName.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Subsystems/AssetEditorSubsystem.h"
#include "Toolkits/AssetEditorToolkit.h"
#include "UObject/SoftObjectPath.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/SWidget.h"
#include "Widgets/SWindow.h"
#include "Widgets/Text/STextBlock.h"

DEFINE_LOG_CATEGORY_STATIC(LogAgentToolsNative, Log, All);

namespace AgentNative
{
    static const FName ButtonTypeName(TEXT("SButton"));
    static const FName PrimaryButtonTypeName(TEXT("SPrimaryButton"));
    static const FName TextBlockTypeName(TEXT("STextBlock"));
    static const TCHAR* const PrimaryToken = TEXT("<primary>");
    static const int32 MaxWidgetDepth = 256;

    /** A button found in a window. */
    struct FButtonInfo
    {
        TSharedPtr<SWidget> Widget;
        FString Type;
        FString Label;
        bool bEnabled = false;
    };

    /** How to answer one kind of modal dialog. */
    struct FDialogRule
    {
        TArray<FString> WindowMatch;
        TArray<FString> Buttons;
        bool bClose = false;
    };

    static FString ToJsonString(const TSharedRef<FJsonObject>& Object)
    {
        FString Output;
        const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
            TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Output);
        FJsonSerializer::Serialize(Object, Writer);
        return Output;
    }

    static FString ErrorJson(const FString& Message)
    {
        const TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
        Object->SetBoolField(TEXT("ok"), false);
        Object->SetStringField(TEXT("error"), Message);
        return ToJsonString(Object);
    }

    /** Collects the texts of STextBlock widgets under a widget, depth first. */
    static void CollectTexts(const TSharedRef<SWidget>& Widget, TArray<FString>& OutTexts, const int32 Depth, const int32 MaxTexts)
    {
        if (Depth > MaxWidgetDepth || OutTexts.Num() >= MaxTexts)
        {
            return;
        }
        if (Widget->GetType() == TextBlockTypeName)
        {
            const FString Text = StaticCastSharedRef<STextBlock>(Widget)->GetText().ToString().TrimStartAndEnd();
            if (!Text.IsEmpty())
            {
                OutTexts.Add(Text);
            }
            return;
        }
        if (FChildren* Children = Widget->GetAllChildren())
        {
            for (int32 Index = 0; Index < Children->Num() && OutTexts.Num() < MaxTexts; ++Index)
            {
                CollectTexts(Children->GetChildAt(Index), OutTexts, Depth + 1, MaxTexts);
            }
        }
    }

    /** Collects visible SButton and SPrimaryButton widgets under a widget. */
    static void CollectButtons(const TSharedRef<SWidget>& Widget, TArray<FButtonInfo>& OutButtons, const int32 Depth)
    {
        if (Depth > MaxWidgetDepth || !Widget->GetVisibility().IsVisible())
        {
            return;
        }
        const FName Type = Widget->GetType();
        if (Type == ButtonTypeName || Type == PrimaryButtonTypeName)
        {
            FButtonInfo Info;
            Info.Widget = Widget;
            Info.Type = Type.ToString();
            Info.bEnabled = Widget->IsEnabled();
            TArray<FString> Texts;
            CollectTexts(Widget, Texts, 0, 1);
            if (Texts.Num() > 0)
            {
                Info.Label = Texts[0];
            }
            OutButtons.Add(MoveTemp(Info));
            return;
        }
        if (FChildren* Children = Widget->GetAllChildren())
        {
            for (int32 Index = 0; Index < Children->Num(); ++Index)
            {
                CollectButtons(Children->GetChildAt(Index), OutButtons, Depth + 1);
            }
        }
    }

    /** True if the widget or any widget under it has a type name containing one of the needles. */
    static bool ContainsWidgetType(const TSharedRef<SWidget>& Widget, const TArray<FString>& Needles, const int32 Depth)
    {
        if (Depth > MaxWidgetDepth || !Widget->GetVisibility().IsVisible())
        {
            return false;
        }
        const FString Type = Widget->GetTypeAsString();
        for (const FString& Needle : Needles)
        {
            if (Type.Contains(Needle, ESearchCase::IgnoreCase))
            {
                return true;
            }
        }
        if (FChildren* Children = Widget->GetAllChildren())
        {
            for (int32 Index = 0; Index < Children->Num(); ++Index)
            {
                if (ContainsWidgetType(Children->GetChildAt(Index), Needles, Depth + 1))
                {
                    return true;
                }
            }
        }
        return false;
    }

    /** Title, widget type and texts of a window, used to match dialog rules. */
    static FString WindowHaystack(const TSharedRef<SWindow>& Window, const int32 MaxTexts)
    {
        FString Haystack = Window->GetTitle().ToString() + TEXT("\n") + Window->GetTypeAsString();
        if (MaxTexts > 0)
        {
            TArray<FString> Texts;
            CollectTexts(Window, Texts, 0, MaxTexts);
            Haystack += TEXT("\n") + FString::Join(Texts, TEXT("\n"));
        }
        return Haystack;
    }

    static bool MatchesAny(const FString& Haystack, const TArray<FString>& Needles)
    {
        for (const FString& Needle : Needles)
        {
            if (!Needle.IsEmpty() && Haystack.Contains(Needle, ESearchCase::IgnoreCase))
            {
                return true;
            }
        }
        return false;
    }

    /** Finds the first button that matches the wanted labels, in order of preference. */
    static const FButtonInfo* FindButton(const TArray<FButtonInfo>& Buttons, const TArray<FString>& Wanted)
    {
        for (const FString& Want : Wanted)
        {
            const bool bPrimary = Want.Equals(PrimaryToken, ESearchCase::IgnoreCase);
            for (const FButtonInfo& Button : Buttons)
            {
                const bool bMatch = bPrimary
                    ? Button.Type.Equals(TEXT("SPrimaryButton"))
                    : (!Button.Label.IsEmpty() && Button.Label.Equals(Want, ESearchCase::IgnoreCase));
                if (bMatch)
                {
                    return &Button;
                }
            }
        }
        return nullptr;
    }

    /** Presses a button from inside the engine: no mouse, focus or hover involved. */
    static void PressButton(const FButtonInfo& Button, const bool bUseKeyEvents)
    {
        const TSharedPtr<SWidget> Widget = Button.Widget;
        if (!Widget.IsValid())
        {
            return;
        }
#if !UE_BUILD_SHIPPING
        if (!bUseKeyEvents)
        {
            StaticCastSharedPtr<SButton>(Widget)->SimulateClick();
            return;
        }
#endif
        // Enter key down and up delivered straight to the button, which SButton turns into a click.
        const FKeyEvent KeyEvent(EKeys::Enter, FModifierKeysState(), static_cast<uint32>(0), false, static_cast<uint32>(0), static_cast<uint32>(0));
        const FGeometry Geometry = Widget->GetTickSpaceGeometry();
        Widget->OnKeyDown(Geometry, KeyEvent);
        Widget->OnKeyUp(Geometry, KeyEvent);
    }

    static TArray<TSharedPtr<FJsonValue>> ButtonsToJson(const TArray<FButtonInfo>& Buttons)
    {
        TArray<TSharedPtr<FJsonValue>> Values;
        for (const FButtonInfo& Button : Buttons)
        {
            if (Button.Label.IsEmpty())
            {
                continue;
            }
            const TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
            Object->SetStringField(TEXT("label"), Button.Label);
            Object->SetStringField(TEXT("type"), Button.Type);
            Object->SetBoolField(TEXT("enabled"), Button.bEnabled);
            Values.Add(MakeShared<FJsonValueObject>(Object));
        }
        return Values;
    }

    static void GatherWindows(const TArray<TSharedRef<SWindow>>& Windows, TArray<TSharedRef<SWindow>>& OutWindows)
    {
        for (const TSharedRef<SWindow>& Window : Windows)
        {
            OutWindows.Add(Window);
            GatherWindows(Window->GetChildWindows(), OutWindows);
        }
    }

    /**
     * Answers modal dialogs while a command runs. Driven by the Slate post-tick event, which keeps
     * firing inside a modal loop, so it works while the calling tool is blocked in that loop.
     */
    class FDialogResponder
    {
    public:

        void Start(const TArray<FDialogRule>& InRules, const float InUnknownTimeout)
        {
            Stop();
            Rules = InRules;
            UnknownTimeout = InUnknownTimeout;
            States.Reset();
            Log.Reset();
            NumPressed = 0;
            NumClosed = 0;
            StartTime = FPlatformTime::Seconds();
            LastScan = 0.0;
            if (FSlateApplication::IsInitialized())
            {
                Preexisting = FSlateApplication::Get().GetActiveModalWindow();
                Handle = FSlateApplication::Get().OnPostTick().AddRaw(this, &FDialogResponder::Tick);
            }
        }

        void Stop()
        {
            if (Handle.IsValid() && FSlateApplication::IsInitialized())
            {
                FSlateApplication::Get().OnPostTick().Remove(Handle);
            }
            Handle.Reset();
        }

        bool IsActive() const
        {
            return Handle.IsValid();
        }

        const TArray<TSharedPtr<FJsonValue>>& GetLog() const
        {
            return Log;
        }

        int32 NumPressed = 0;
        int32 NumClosed = 0;

    private:

        struct FWindowState
        {
            TWeakPtr<SWindow> Window;
            double FirstSeen = 0.0;
            double LastAttempt = 0.0;
            int32 Attempts = 0;
            bool bDone = false;
            bool bLogged = false;
        };

        int32 FindOrAddState(const TSharedRef<SWindow>& Window, const double Now)
        {
            for (int32 Index = 0; Index < States.Num(); ++Index)
            {
                if (States[Index].Window.Pin().Get() == &Window.Get())
                {
                    return Index;
                }
            }
            FWindowState State;
            State.Window = Window;
            State.FirstSeen = Now;
            return States.Add(State);
        }

        TSharedRef<FJsonObject> AddLog(const TCHAR* Event, const TSharedRef<SWindow>& Window, const FString& Detail)
        {
            const TSharedRef<FJsonObject> Entry = MakeShared<FJsonObject>();
            Entry->SetNumberField(TEXT("t"), FMath::RoundToDouble((FPlatformTime::Seconds() - StartTime) * 100.0) / 100.0);
            Entry->SetStringField(TEXT("event"), FString(Event));
            Entry->SetStringField(TEXT("window"), Window->GetTitle().ToString());
            Entry->SetStringField(TEXT("windowType"), Window->GetTypeAsString());
            if (!Detail.IsEmpty())
            {
                Entry->SetStringField(TEXT("detail"), Detail);
            }
            Log.Add(MakeShared<FJsonValueObject>(Entry));
            UE_LOG(LogAgentToolsNative, Display, TEXT("Dialog responder: %s | %s (%s) %s"), Event, *Window->GetTitle().ToString(), *Window->GetTypeAsString(), *Detail);
            return Entry;
        }

        void Tick(float DeltaTime)
        {
            const double Now = FPlatformTime::Seconds();
            if (Now - LastScan < 0.1 || !FSlateApplication::IsInitialized())
            {
                return;
            }
            LastScan = Now;

            const TSharedPtr<SWindow> Modal = FSlateApplication::Get().GetActiveModalWindow();
            if (!Modal.IsValid() || Modal == Preexisting.Pin())
            {
                return;
            }
            const TSharedRef<SWindow> Window = Modal.ToSharedRef();

            const int32 StateIndex = FindOrAddState(Window, Now);
            // Let a new dialog finish building before touching it, and pace repeated attempts.
            if (States[StateIndex].bDone || Now - States[StateIndex].FirstSeen < 0.3 || Now - States[StateIndex].LastAttempt < 1.0)
            {
                return;
            }

            TArray<FButtonInfo> Buttons;
            CollectButtons(Window, Buttons, 0);
            const FString Haystack = WindowHaystack(Window, 60);
            const FDialogRule* Rule = Rules.FindByPredicate([&Haystack](const FDialogRule& Candidate)
            {
                return MatchesAny(Haystack, Candidate.WindowMatch);
            });

            if (Rule == nullptr)
            {
                // Progress (slow task) windows are modal too. They are left alone and never closed.
                // Only windows without a rule are tested, so a dialog with a rule is always answered.
                TArray<FString> ProgressTypes;
                ProgressTypes.Add(TEXT("SlowTask"));
                ProgressTypes.Add(TEXT("BuildProgress"));
                ProgressTypes.Add(TEXT("ProgressBar"));
                const bool bProgress = ContainsWidgetType(Window, ProgressTypes, 0);
                if (!States[StateIndex].bLogged)
                {
                    States[StateIndex].bLogged = true;
                    const TSharedRef<FJsonObject> Entry = AddLog(bProgress ? TEXT("progress window ignored") : TEXT("unknown dialog"), Window, FString());
                    Entry->SetArrayField(TEXT("buttons"), ButtonsToJson(Buttons));
                }
                if (!bProgress && UnknownTimeout > 0.0f && Now - States[StateIndex].FirstSeen > UnknownTimeout)
                {
                    States[StateIndex].bDone = true;
                    ++NumClosed;
                    AddLog(TEXT("unknown dialog closed after timeout"), Window, FString());
                    Window->RequestDestroyWindow();
                }
                return;
            }

            if (!States[StateIndex].bLogged)
            {
                States[StateIndex].bLogged = true;
                const TSharedRef<FJsonObject> Entry = AddLog(TEXT("dialog matched a rule"), Window, FString());
                Entry->SetArrayField(TEXT("buttons"), ButtonsToJson(Buttons));
            }

            States[StateIndex].LastAttempt = Now;
            if (Rule->bClose || States[StateIndex].Attempts >= 3)
            {
                States[StateIndex].bDone = true;
                ++NumClosed;
                AddLog(Rule->bClose ? TEXT("dialog closed by rule") : TEXT("dialog closed after failed presses"), Window, FString());
                Window->RequestDestroyWindow();
                return;
            }

            const int32 Attempt = ++States[StateIndex].Attempts;
            const FButtonInfo* Button = FindButton(Buttons, Rule->Buttons);
            if (Button == nullptr)
            {
                AddLog(TEXT("button not found"), Window, FString::Join(Rule->Buttons, TEXT(" | ")));
                return;
            }
            if (!Button->bEnabled)
            {
                AddLog(TEXT("button disabled"), Window, Button->Label);
                return;
            }
            const bool bUseKeyEvents = Attempt > 1;
            ++NumPressed;
            AddLog(bUseKeyEvents ? TEXT("button pressed (key events)") : TEXT("button pressed"), Window, Button->Label);
            // Nothing may touch responder state after this call: the press can close this dialog and
            // open the next one, which re-enters Tick from the nested modal loop.
            PressButton(*Button, bUseKeyEvents);
        }

        TArray<FDialogRule> Rules;
        TArray<FWindowState> States;
        TArray<TSharedPtr<FJsonValue>> Log;
        TWeakPtr<SWindow> Preexisting;
        FDelegateHandle Handle;
        double StartTime = 0.0;
        double LastScan = 0.0;
        float UnknownTimeout = 20.0f;
    };

    static FDialogResponder GDialogResponder;

    /** Keeps the dialog responder running for the lifetime of a scope. */
    struct FScopedDialogResponder
    {
        FScopedDialogResponder(const TArray<FDialogRule>& Rules, const float UnknownTimeout)
        {
            GDialogResponder.Start(Rules, UnknownTimeout);
        }

        ~FScopedDialogResponder()
        {
            GDialogResponder.Stop();
        }
    };

    static void ReadStringList(const FJsonObject& Object, const TCHAR* Field, TArray<FString>& OutStrings)
    {
        const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
        FString Single;
        if (Object.TryGetArrayField(Field, Values) && Values != nullptr)
        {
            for (const TSharedPtr<FJsonValue>& Value : *Values)
            {
                FString Text;
                if (Value.IsValid() && Value->TryGetString(Text) && !Text.IsEmpty())
                {
                    OutStrings.Add(Text);
                }
            }
        }
        else if (Object.TryGetStringField(Field, Single) && !Single.IsEmpty())
        {
            OutStrings.Add(Single);
        }
    }

    static bool ParseRules(const FString& RulesJson, TArray<FDialogRule>& OutRules, FString& OutError)
    {
        if (RulesJson.TrimStartAndEnd().IsEmpty())
        {
            return true;
        }
        TArray<TSharedPtr<FJsonValue>> Values;
        const TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(RulesJson);
        if (!FJsonSerializer::Deserialize(Reader, Values))
        {
            OutError = TEXT("DialogRulesJson is not a valid JSON list");
            return false;
        }
        for (const TSharedPtr<FJsonValue>& Value : Values)
        {
            const TSharedPtr<FJsonObject>* Object = nullptr;
            if (!Value.IsValid() || !Value->TryGetObject(Object) || Object == nullptr || !Object->IsValid())
            {
                OutError = TEXT("Each dialog rule must be a JSON object");
                return false;
            }
            FDialogRule Rule;
            ReadStringList(**Object, TEXT("window"), Rule.WindowMatch);
            ReadStringList(**Object, TEXT("buttons"), Rule.Buttons);
            FString Action;
            if ((*Object)->TryGetStringField(TEXT("action"), Action))
            {
                Rule.bClose = Action.Equals(TEXT("close"), ESearchCase::IgnoreCase);
            }
            if (Rule.WindowMatch.Num() == 0 || (!Rule.bClose && Rule.Buttons.Num() == 0))
            {
                OutError = TEXT("Each dialog rule needs \"window\" and either \"buttons\" or \"action\": \"close\"");
                return false;
            }
            OutRules.Add(MoveTemp(Rule));
        }
        return true;
    }

    /** Loads an asset, makes sure its asset editor is open and returns the editor toolkit. */
    static FAssetEditorToolkit* OpenToolkit(const FString& AssetPath, UObject*& OutAsset, bool& bOutOpenedNow, FString& OutError)
    {
        OutAsset = nullptr;
        bOutOpenedNow = false;
        if (GEditor == nullptr)
        {
            OutError = TEXT("The editor is not available");
            return nullptr;
        }
        FString ObjectPath = AssetPath.TrimStartAndEnd();
        if (ObjectPath.IsEmpty())
        {
            OutError = TEXT("AssetPath is empty");
            return nullptr;
        }
        if (!ObjectPath.Contains(TEXT(".")))
        {
            ObjectPath += TEXT(".") + FPackageName::GetShortName(ObjectPath);
        }
        OutAsset = FSoftObjectPath(ObjectPath).TryLoad();
        if (OutAsset == nullptr)
        {
            OutError = FString::Printf(TEXT("Asset not found: %s"), *AssetPath);
            return nullptr;
        }
        UAssetEditorSubsystem* Subsystem = GEditor->GetEditorSubsystem<UAssetEditorSubsystem>();
        if (Subsystem == nullptr)
        {
            OutError = TEXT("The asset editor subsystem is not available");
            return nullptr;
        }
        IAssetEditorInstance* Instance = Subsystem->FindEditorForAsset(OutAsset, false);
        if (Instance == nullptr)
        {
            bOutOpenedNow = true;
            Subsystem->OpenEditorForAsset(OutAsset);
            Instance = Subsystem->FindEditorForAsset(OutAsset, false);
        }
        if (Instance == nullptr)
        {
            OutError = TEXT("The asset editor did not open. Call again in a moment.");
            return nullptr;
        }
        // Asset editors are FAssetEditorToolkit instances behind the IAssetEditorInstance interface.
        return static_cast<FAssetEditorToolkit*>(Instance);
    }

    /** Finds commands by name in all known command contexts, split by whether the command list can run them. */
    static void FindCommands(const TSharedRef<FUICommandList>& CommandList, const FString& CommandName, const FString& ContextName,
        TArray<TSharedPtr<FUICommandInfo>>& OutMapped, TArray<TSharedPtr<FUICommandInfo>>& OutUnmapped)
    {
        TArray<TSharedPtr<FBindingContext>> Contexts;
        FInputBindingManager::Get().GetKnownInputContexts(Contexts);
        for (const TSharedPtr<FBindingContext>& Context : Contexts)
        {
            if (!Context.IsValid())
            {
                continue;
            }
            const FName Name = Context->GetContextName();
            if (!ContextName.IsEmpty() && !Name.ToString().Equals(ContextName, ESearchCase::IgnoreCase))
            {
                continue;
            }
            TArray<TSharedPtr<FUICommandInfo>> Infos;
            FInputBindingManager::Get().GetCommandInfosFromContext(Name, Infos);
            for (const TSharedPtr<FUICommandInfo>& Info : Infos)
            {
                if (!Info.IsValid() || !Info->GetCommandName().ToString().Equals(CommandName, ESearchCase::IgnoreCase))
                {
                    continue;
                }
                if (CommandList->GetActionForCommand(Info) != nullptr)
                {
                    OutMapped.Add(Info);
                }
                else
                {
                    OutUnmapped.Add(Info);
                }
            }
        }
    }

    static TSharedRef<FJsonObject> CommandToJson(const FUICommandInfo& Info)
    {
        const TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
        Object->SetStringField(TEXT("context"), Info.GetBindingContext().ToString());
        Object->SetStringField(TEXT("name"), Info.GetCommandName().ToString());
        Object->SetStringField(TEXT("label"), Info.GetLabel().ToString());
        return Object;
    }

    /** Presses the button with the given label in the window titled like the asset, else in any window. */
    static bool PressLabelledButton(const FString& PreferredWindowTitle, const FString& Label)
    {
        TArray<TSharedRef<SWindow>> Windows;
        GatherWindows(FSlateApplication::Get().GetTopLevelWindows(), Windows);
        TArray<FString> Wanted;
        Wanted.Add(Label);
        for (int32 Pass = 0; Pass < 2; ++Pass)
        {
            for (const TSharedRef<SWindow>& Window : Windows)
            {
                const bool bPreferred = Window->GetTitle().ToString().Equals(PreferredWindowTitle);
                if ((Pass == 0) != bPreferred)
                {
                    continue;
                }
                TArray<FButtonInfo> Buttons;
                CollectButtons(Window, Buttons, 0);
                const FButtonInfo* Button = FindButton(Buttons, Wanted);
                if (Button != nullptr && Button->bEnabled)
                {
                    PressButton(*Button, false);
                    return true;
                }
            }
        }
        return false;
    }

    static FString RunAssetEditorCommand(const FString& AssetPath, const FString& CommandName, const FString& ContextName,
        const TArray<FDialogRule>& Rules, const float UnknownTimeout, const TCHAR* RequiredClassName, const bool bRequireOpenEditor)
    {
        if (GDialogResponder.IsActive())
        {
            return ErrorJson(TEXT("Another AgentNativeTools call is still running"));
        }
        FString Error;
        UObject* Asset = nullptr;
        bool bOpenedNow = false;
        FAssetEditorToolkit* Toolkit = OpenToolkit(AssetPath, Asset, bOpenedNow, Error);
        if (Toolkit == nullptr)
        {
            return ErrorJson(Error);
        }
        if (RequiredClassName != nullptr)
        {
            bool bClassOk = false;
            for (const UClass* Class = Asset->GetClass(); Class != nullptr; Class = Class->GetSuperClass())
            {
                if (Class->GetName().Equals(RequiredClassName))
                {
                    bClassOk = true;
                    break;
                }
            }
            if (!bClassOk)
            {
                return ErrorJson(FString::Printf(TEXT("%s is a %s, expected a %s asset"), *Asset->GetPathName(), *Asset->GetClass()->GetName(), RequiredClassName));
            }
        }

        const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
        Result->SetStringField(TEXT("asset"), Asset->GetPathName());
        Result->SetBoolField(TEXT("editorOpenedNow"), bOpenedNow);
        if (bOpenedNow && bRequireOpenEditor)
        {
            Result->SetBoolField(TEXT("ok"), false);
            Result->SetStringField(TEXT("status"), TEXT("editor_opened"));
            Result->SetStringField(TEXT("message"), TEXT("The asset editor was not open. It is open now and is still generating its preview; call again in a few seconds."));
            return ToJsonString(Result);
        }

        const TSharedRef<FUICommandList> CommandList = Toolkit->GetToolkitCommands();
        TArray<TSharedPtr<FUICommandInfo>> Mapped;
        TArray<TSharedPtr<FUICommandInfo>> Unmapped;
        FindCommands(CommandList, CommandName, ContextName, Mapped, Unmapped);
        if (Mapped.Num() == 0 && Unmapped.Num() == 0)
        {
            return ErrorJson(FString::Printf(TEXT("Command '%s' was not found. Use ListAssetEditorCommands to see the available commands."), *CommandName));
        }

        bool bExecuted = false;
        const double StartSeconds = FPlatformTime::Seconds();
        {
            const FScopedDialogResponder ResponderScope(Rules, UnknownTimeout);
            if (Mapped.Num() > 0)
            {
                Result->SetObjectField(TEXT("command"), CommandToJson(*Mapped[0]));
                Result->SetStringField(TEXT("via"), TEXT("command list"));
                Result->SetNumberField(TEXT("matchingCommands"), Mapped.Num());
                bExecuted = CommandList->TryExecuteAction(Mapped[0].ToSharedRef());
            }
            else
            {
                // The command is bound to a command list this tool cannot reach: press its toolbar button instead.
                Result->SetObjectField(TEXT("command"), CommandToJson(*Unmapped[0]));
                Result->SetStringField(TEXT("via"), TEXT("toolbar button"));
                bExecuted = PressLabelledButton(Asset->GetName(), Unmapped[0]->GetLabel().ToString());
            }
        }

        const bool bDialogsOk = GDialogResponder.NumClosed == 0;
        Result->SetBoolField(TEXT("ok"), bExecuted && bDialogsOk);
        Result->SetStringField(TEXT("status"), !bExecuted ? TEXT("not_executed") : (bDialogsOk ? TEXT("done") : TEXT("dialog_closed")));
        Result->SetBoolField(TEXT("executed"), bExecuted);
        Result->SetNumberField(TEXT("buttonsPressed"), GDialogResponder.NumPressed);
        Result->SetNumberField(TEXT("dialogsClosed"), GDialogResponder.NumClosed);
        Result->SetArrayField(TEXT("dialogs"), GDialogResponder.GetLog());
        Result->SetNumberField(TEXT("seconds"), FMath::RoundToDouble((FPlatformTime::Seconds() - StartSeconds) * 10.0) / 10.0);
        return ToJsonString(Result);
    }
}

FString UAgentNativeTools::ExportProceduralVegetation(const FString& AssetPath, bool bOverwriteExisting)
{
    using namespace AgentNative;

    TArray<FDialogRule> Rules;
    {
        // The export settings dialog, recognised by its widget type so the rule works in any language.
        FDialogRule& Rule = Rules.AddDefaulted_GetRef();
        Rule.WindowMatch.Add(TEXT("SPVExportSelectionDialog"));
        Rule.Buttons.Add(PrimaryToken);
        Rule.Buttons.Add(TEXT("Export"));
        Rule.Buttons.Add(TEXT("\u042d\u043a\u0441\u043f\u043e\u0440\u0442"));
    }
    {
        // The overwrite warning (English and Russian editor).
        FDialogRule& Rule = Rules.AddDefaulted_GetRef();
        Rule.WindowMatch.Add(TEXT("overwrit"));
        Rule.WindowMatch.Add(TEXT("\u043f\u0435\u0440\u0435\u0437\u0430\u043f\u0438\u0441"));
        if (bOverwriteExisting)
        {
            Rule.Buttons.Add(TEXT("Continue"));
            Rule.Buttons.Add(TEXT("\u041f\u0440\u043e\u0434\u043e\u043b\u0436\u0438\u0442\u044c"));
            Rule.Buttons.Add(PrimaryToken);
        }
        else
        {
            Rule.bClose = true;
        }
    }
    return RunAssetEditorCommand(AssetPath, TEXT("Export"), FString(), Rules, 30.0f, TEXT("ProceduralVegetation"), true);
}

FString UAgentNativeTools::ListAssetEditorCommands(const FString& AssetPath, const FString& NameFilter)
{
    using namespace AgentNative;

    FString Error;
    UObject* Asset = nullptr;
    bool bOpenedNow = false;
    FAssetEditorToolkit* Toolkit = OpenToolkit(AssetPath, Asset, bOpenedNow, Error);
    if (Toolkit == nullptr)
    {
        return ErrorJson(Error);
    }
    const TSharedRef<FUICommandList> CommandList = Toolkit->GetToolkitCommands();

    TArray<TSharedPtr<FJsonValue>> Commands;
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
            if (!Info.IsValid() || CommandList->GetActionForCommand(Info) == nullptr)
            {
                continue;
            }
            if (!NameFilter.IsEmpty()
                && !Info->GetCommandName().ToString().Contains(NameFilter, ESearchCase::IgnoreCase)
                && !Info->GetLabel().ToString().Contains(NameFilter, ESearchCase::IgnoreCase))
            {
                continue;
            }
            const TSharedRef<FJsonObject> Object = CommandToJson(*Info);
            Object->SetBoolField(TEXT("canExecute"), CommandList->CanExecuteAction(Info.ToSharedRef()));
            Commands.Add(MakeShared<FJsonValueObject>(Object));
        }
    }

    const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    Result->SetBoolField(TEXT("ok"), true);
    Result->SetStringField(TEXT("asset"), Asset->GetPathName());
    Result->SetBoolField(TEXT("editorOpenedNow"), bOpenedNow);
    Result->SetArrayField(TEXT("commands"), Commands);
    return ToJsonString(Result);
}

FString UAgentNativeTools::ExecuteAssetEditorCommand(const FString& AssetPath, const FString& CommandName, const FString& ContextName, const FString& DialogRulesJson, float UnknownDialogTimeoutSeconds)
{
    using namespace AgentNative;

    TArray<FDialogRule> Rules;
    FString Error;
    if (!ParseRules(DialogRulesJson, Rules, Error))
    {
        return ErrorJson(Error);
    }
    return RunAssetEditorCommand(AssetPath, CommandName, ContextName, Rules, UnknownDialogTimeoutSeconds, nullptr, false);
}

FString UAgentNativeTools::ListWindows(bool bIncludeButtons)
{
    using namespace AgentNative;

    if (!FSlateApplication::IsInitialized())
    {
        return ErrorJson(TEXT("Slate is not available"));
    }
    TArray<TSharedRef<SWindow>> Windows;
    GatherWindows(FSlateApplication::Get().GetTopLevelWindows(), Windows);
    const TSharedPtr<SWindow> Modal = FSlateApplication::Get().GetActiveModalWindow();

    TArray<TSharedPtr<FJsonValue>> Values;
    for (const TSharedRef<SWindow>& Window : Windows)
    {
        const TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
        Object->SetStringField(TEXT("title"), Window->GetTitle().ToString());
        Object->SetStringField(TEXT("type"), Window->GetTypeAsString());
        Object->SetBoolField(TEXT("visible"), Window->IsVisible());
        Object->SetBoolField(TEXT("modal"), Modal.IsValid() && Modal.Get() == &Window.Get());
        if (bIncludeButtons)
        {
            TArray<FButtonInfo> Buttons;
            CollectButtons(Window, Buttons, 0);
            Object->SetArrayField(TEXT("buttons"), ButtonsToJson(Buttons));
        }
        Values.Add(MakeShared<FJsonValueObject>(Object));
    }

    const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    Result->SetBoolField(TEXT("ok"), true);
    Result->SetArrayField(TEXT("windows"), Values);
    return ToJsonString(Result);
}

FString UAgentNativeTools::PressWindowButton(const FString& WindowMatch, const FString& ButtonText, const FString& DialogRulesJson, float UnknownDialogTimeoutSeconds)
{
    using namespace AgentNative;

    if (!FSlateApplication::IsInitialized())
    {
        return ErrorJson(TEXT("Slate is not available"));
    }
    if (GDialogResponder.IsActive())
    {
        return ErrorJson(TEXT("Another AgentNativeTools call is still running"));
    }
    TArray<FDialogRule> Rules;
    FString Error;
    if (!ParseRules(DialogRulesJson, Rules, Error))
    {
        return ErrorJson(Error);
    }

    TArray<TSharedRef<SWindow>> Windows;
    GatherWindows(FSlateApplication::Get().GetTopLevelWindows(), Windows);
    TArray<FString> Wanted;
    Wanted.Add(ButtonText);
    TArray<FString> WindowNeedles;
    WindowNeedles.Add(WindowMatch);

    for (const TSharedRef<SWindow>& Window : Windows)
    {
        if (!Window->IsVisible() || (!WindowMatch.IsEmpty() && !MatchesAny(WindowHaystack(Window, 0), WindowNeedles)))
        {
            continue;
        }
        TArray<FButtonInfo> Buttons;
        CollectButtons(Window, Buttons, 0);
        const FButtonInfo* Button = FindButton(Buttons, Wanted);
        if (Button == nullptr)
        {
            continue;
        }

        const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
        Result->SetStringField(TEXT("window"), Window->GetTitle().ToString());
        Result->SetStringField(TEXT("windowType"), Window->GetTypeAsString());
        Result->SetStringField(TEXT("button"), Button->Label);
        if (!Button->bEnabled)
        {
            Result->SetBoolField(TEXT("ok"), false);
            Result->SetStringField(TEXT("error"), TEXT("The button is disabled"));
            return ToJsonString(Result);
        }
        {
            const FScopedDialogResponder ResponderScope(Rules, UnknownDialogTimeoutSeconds);
            PressButton(*Button, false);
        }
        Result->SetBoolField(TEXT("ok"), GDialogResponder.NumClosed == 0);
        Result->SetNumberField(TEXT("buttonsPressed"), GDialogResponder.NumPressed);
        Result->SetNumberField(TEXT("dialogsClosed"), GDialogResponder.NumClosed);
        Result->SetArrayField(TEXT("dialogs"), GDialogResponder.GetLog());
        return ToJsonString(Result);
    }
    return ErrorJson(FString::Printf(TEXT("No visible window matching '%s' has a button labelled '%s'. Use ListWindows to see windows and buttons."), *WindowMatch, *ButtonText));
}

// ---------------------------------------------------------------- Dataflow node function buttons
#include "Dataflow/DataflowEdNode.h"
#include "Dataflow/DataflowNode.h"
#include "Dataflow/DataflowFunctionProperty.h"
#include "Dataflow/DataflowObject.h"
#include "Dataflow/DataflowObjectInterface.h"

FString UAgentNativeTools::RunDataflowNodeFunction(const FString& NodePath, const FString& FunctionName)
{
    using namespace AgentNative;

    UDataflowEdNode* EdNode = LoadObject<UDataflowEdNode>(nullptr, *NodePath);
    if (EdNode == nullptr)
    {
        return ErrorJson(FString::Printf(TEXT("Dataflow node not found: %s"), *NodePath));
    }
    const TSharedPtr<FDataflowNode> Node = EdNode->GetDataflowNode();
    if (!Node.IsValid())
    {
        return ErrorJson(TEXT("The editor node is not bound to a Dataflow node"));
    }
    const UScriptStruct* Struct = Node->TypedScriptStruct();
    if (Struct == nullptr)
    {
        return ErrorJson(TEXT("The Dataflow node type is unknown"));
    }

    TArray<TSharedPtr<FJsonValue>> Functions;
    FDataflowFunctionProperty* Function = nullptr;
    for (TFieldIterator<FStructProperty> It(Struct); It; ++It)
    {
        if (It->Struct != FDataflowFunctionProperty::StaticStruct())
        {
            continue;
        }
        Functions.Add(MakeShared<FJsonValueString>(It->GetName()));
        if (It->GetName() == FunctionName)
        {
            Function = It->ContainerPtrToValuePtr<FDataflowFunctionProperty>(Node.Get());
        }
    }

    const TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    Result->SetStringField(TEXT("node"), EdNode->GetPathName());
    Result->SetStringField(TEXT("type"), Struct->GetName());
    Result->SetArrayField(TEXT("functions"), Functions);
    if (Function == nullptr)
    {
        Result->SetBoolField(TEXT("ok"), false);
        Result->SetStringField(TEXT("error"), FString::Printf(TEXT("The node has no function '%s'"), *FunctionName));
        return ToJsonString(Result);
    }

    UDataflow* Graph = EdNode->GetTypedOuter<UDataflow>();
    UObject* Owner = Graph ? Graph->GetOuter() : nullptr;
    if (Owner == nullptr || Owner->IsA<UPackage>())
    {
        Owner = Graph;
    }
    if (Owner)
    {
        Owner->Modify();
    }
    EdNode->Modify();

    UE::Dataflow::FEngineContext Context(Owner);
    Function->Execute(Context);

    if (Owner)
    {
        Owner->MarkPackageDirty();
    }
    UE_LOG(LogAgentToolsNative, Log, TEXT("RunDataflowNodeFunction: %s.%s"), *EdNode->GetPathName(), *FunctionName);
    Result->SetBoolField(TEXT("ok"), true);
    Result->SetStringField(TEXT("function"), FunctionName);
    Result->SetStringField(TEXT("owner"), Owner ? Owner->GetPathName() : FString());
    return ToJsonString(Result);
}
