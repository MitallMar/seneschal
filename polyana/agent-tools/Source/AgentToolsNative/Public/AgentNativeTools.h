// AgentTools: native (C++) toolset for AI agents.

#pragma once

#include "CoreMinimal.h"
#include "ToolsetRegistry/ToolsetDefinition.h"

#include "AgentNativeTools.generated.h"

/**
 * Native editor tools for AI agents that Python toolsets cannot provide.
 *
 * Runs asset editor commands (the actions behind toolbar buttons and menu entries) directly,
 * without simulating mouse input, and answers the modal dialogs those commands open by pressing
 * dialog buttons from inside the engine. Nothing here depends on window focus, on the mouse
 * cursor or on which application is active, and a call returns only after its dialogs are closed.
 *
 * Use ExportProceduralVegetation to export a Procedural Vegetation Editor asset with no clicks.
 * Use ListAssetEditorCommands and ExecuteAssetEditorCommand for other asset editors, and
 * ListWindows and PressWindowButton to inspect editor windows or press a button in one.
 * Use ListEditorModes, ListEditorModeCommands, StartEditorModeTool, SetActiveToolProperties and
 * EndActiveTool to run the interactive tools of editor modes (Mesh Terrain, Modeling...) without clicks.
 */
UCLASS(BlueprintType, MinimalAPI)
class UAgentNativeTools : public UToolsetDefinition
{
    GENERATED_BODY()

public:

    /** Export a Procedural Vegetation Editor (PVE) asset without any clicks. Runs the editor's
     * Export command, confirms the export settings dialog and, if the target asset already exists,
     * the overwrite warning. Export settings (folder, mesh name, mesh type, wind preset) come from
     * the Export node of the graph. If the PVE editor was not open yet, this call only opens it and
     * returns status "editor_opened": call again a few seconds later, once the plant is generated.
     * @param AssetPath           PVE asset path, e.g. /Game/Plants/PVE_Daisy.
     * @param bOverwriteExisting  Confirm the overwrite warning (true) or cancel the export when the target exists (false).
     * @return JSON: ok, status, executed, the dialogs that were seen and the buttons that were pressed. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ExportProceduralVegetation(const FString& AssetPath, bool bOverwriteExisting = true);

    /** List the commands (toolbar and menu actions) that the asset editor of an asset can execute.
     * Opens the asset editor if it is not open.
     * @param AssetPath   Asset path, e.g. /Game/Folder/Asset.
     * @param NameFilter  Optional substring of the command name or label. Empty = all commands.
     * @return JSON: ok and commands as a list of context, name, label, canExecute. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ListAssetEditorCommands(const FString& AssetPath, const FString& NameFilter = TEXT(""));

    /** Execute a command of an asset editor, as if its toolbar button or menu entry was used, and
     * answer the modal dialogs it opens. Opens the asset editor if it is not open. Returns when the
     * command and all of its dialogs have finished.
     * @param AssetPath                    Asset path, e.g. /Game/Folder/Asset.
     * @param CommandName                  Command name from ListAssetEditorCommands, e.g. Export.
     * @param ContextName                  Optional command context, needed only when several contexts have a command with this name.
     * @param DialogRulesJson              Optional JSON list of rules for modal dialogs, e.g. [{"window": ["overwrit"], "buttons": ["Continue"]}]. A rule applies when any of its window strings occurs in the dialog title, widget type or texts. buttons are button labels in order of preference; <primary> means the highlighted primary button. "action": "close" closes the dialog instead of pressing a button.
     * @param UnknownDialogTimeoutSeconds  Close a modal dialog that no rule matches after this many seconds, so the call cannot hang. 0 = wait forever.
     * @return JSON: ok, executed, the command that ran, and a log of dialogs seen and buttons pressed. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ExecuteAssetEditorCommand(const FString& AssetPath, const FString& CommandName, const FString& ContextName = TEXT(""), const FString& DialogRulesJson = TEXT(""), float UnknownDialogTimeoutSeconds = 20.0f);

    /** List editor windows, including modal dialogs and windows that the Slate inspector does not
     * recognise as windows, with their labelled buttons.
     * @param bIncludeButtons  Include the labelled buttons of every window.
     * @return JSON: ok and windows as a list of title, type, visible, modal, buttons. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ListWindows(bool bIncludeButtons = true);

    /** Press a button in an editor window from inside the engine, without simulating mouse input,
     * and answer the modal dialogs that the press opens. Works in any window, whichever application
     * is active.
     * @param WindowMatch                  Substring of the window title or window widget type. Empty = any window.
     * @param ButtonText                   Exact button label, or <primary> for the highlighted primary button.
     * @param DialogRulesJson              Optional rules for modal dialogs opened by the press, same format as ExecuteAssetEditorCommand.
     * @param UnknownDialogTimeoutSeconds  Close a modal dialog that no rule matches after this many seconds. 0 = wait forever.
     * @return JSON: ok, the window and button that were pressed, and a log of dialogs. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString PressWindowButton(const FString& WindowMatch, const FString& ButtonText, const FString& DialogRulesJson = TEXT(""), float UnknownDialogTimeoutSeconds = 20.0f);
    /** Run a function button of a Dataflow graph node (for example Transfer, Import or Reimport Asset
     * on cloth asset nodes), the same as pressing the button in the node details panel.
     * Afterwards evaluate the graph and save the asset as usual.
     * @param NodePath      Editor node object path, e.g. /Game/Cloth/CA_Shirt.CA_Shirt:EmbeddedDataflow.PinTop
     * @param FunctionName  Function property name, e.g. Transfer. A wrong name returns the list of functions.
     * @return JSON: ok, the node, the function that ran and the functions the node has. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString RunDataflowNodeFunction(const FString& NodePath, const FString& FunctionName);
    /** List editor modes (Landscape, Modeling, Mesh Terrain, Foliage...) with their ids.
     * @param NameFilter  Optional substring of the mode id or display name.
     * @return JSON: ok and modes as a list of id, name, active. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ListEditorModes(const FString& NameFilter = TEXT(""));

    /** List the commands an editor mode can execute: the buttons of its tool palette (tool start
     * commands such as BeginConvertMeshTool) and its other actions. Activates the mode if needed.
     * @param ModeId      Mode id from ListEditorModes.
     * @param NameFilter  Optional substring of the command name or label.
     * @return JSON: ok and commands as a list of context, name, label, canExecute. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ListEditorModeCommands(const FString& ModeId, const FString& NameFilter = TEXT(""));

    /** Start an interactive tool of an editor mode, the same as pressing its palette button, and
     * optionally set tool properties. The tool works on the current editor selection, so select
     * the actors it needs first. The tool stays active: change properties with
     * SetActiveToolProperties and finish with EndActiveTool.
     * @param ModeId          Mode id from ListEditorModes.
     * @param CommandName     Tool start command from ListEditorModeCommands, e.g. BeginConvertMeshTool.
     * @param PropertiesJson  Optional JSON object of property values: {"Prop": value} or {"SetClassSubstring.Prop": value}. Values use Unreal text format for structs, e.g. "(X=1,Y=2,Z=3)".
     * @return JSON: ok, tool name and class, canAccept, all property sets with their current values, and the properties that were set. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString StartEditorModeTool(const FString& ModeId, const FString& CommandName, const FString& PropertiesJson = TEXT(""));

    /** Read the active tool of an editor mode: name, canAccept and all property sets with values.
     * @param ModeId  Mode id from ListEditorModes.
     * @return JSON: ok, toolActive and the tool state. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString GetActiveToolState(const FString& ModeId);

    /** Set properties of the active tool of an editor mode, as if edited in the tool panel.
     * @param ModeId          Mode id from ListEditorModes.
     * @param PropertiesJson  JSON object of property values, same format as StartEditorModeTool.
     * @return JSON: ok, the tool state after the change and the properties that were set. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString SetActiveToolProperties(const FString& ModeId, const FString& PropertiesJson);

    /** Finish the active tool of an editor mode: accept (the Accept/Create button), cancel or complete.
     * Accept fails while the tool cannot accept yet (for example while its preview is computing): call again.
     * @param ModeId     Mode id from ListEditorModes.
     * @param Action     accept, cancel or complete.
     * @param bExitMode  Return to the default (selection) mode afterwards.
     * @return JSON: ok, the tool that ended and the action. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString EndActiveTool(const FString& ModeId, const FString& Action = TEXT("accept"), bool bExitMode = false);

    /** List the entries of a level editor menu (ToolMenus), as the editor would show it.
     * Menu names: LevelEditor.MainMenu.Build, LevelEditor.MainMenu.File, LevelEditor.MainMenu.Edit, LevelEditor.MainMenu.Tools...
     * @param MenuName    ToolMenus menu name.
     * @param NameFilter  Optional substring of the entry name or label.
     * @return JSON: entries with section, name, label, command and whether it is a submenu. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ListMenuEntries(const FString& MenuName, const FString& NameFilter = TEXT(""));

    /** Run a level editor menu entry without clicks — for commands that exist only as a menu item
     * (e.g. Build > Build Mesh Partitions). Matches the entry by name, label (as shown, localized) or command name.
     * @param MenuName  ToolMenus menu name, e.g. LevelEditor.MainMenu.Build.
     * @param Entry     Entry name, label or command name from ListMenuEntries.
     * @return JSON: ok, the entry that ran and how (command, ui_action, tool_action). */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ExecuteMenuEntry(const FString& MenuName, const FString& Entry);
    /** List local values of Niagara module inputs (RapidIterationParameters of every script of the system), including
     * GPU fluid emitters whose stacks NiagaraToolset_System cannot open (emitter summary of Grid3D_Gas_Master_Emitter).
     * @param SystemPath  /Game/... path of the Niagara system.
     * @param NameFilter  Substring of the parameter name, e.g. "Dissipation" or "Grid3D_Gas_Master_Emitter".
     * @return JSON: parameters [{name, type, value, owner, usage}]. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ListNiagaraParameters(const FString& SystemPath, const FString& NameFilter = TEXT(""));

    /** Set a local value of a Niagara module input by its full name from ListNiagaraParameters (in all scripts that hold it),
     * then recompile the system. Value: number, "x,y,z", "true"/"false", or an enum index.
     * @return JSON: ok, type, scripts_changed. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString SetNiagaraParameter(const FString& SystemPath, const FString& ParameterName, const FString& Value, bool bCompile = true);

    /** Restart every component of the level that plays this Niagara system — the same way the Niagara editor does after
     * Apply/Compile (FNiagaraSystemUpdateContext). Use after changing a component's user parameters that need a restart
     * (static mesh source, grid size), collisions of nearby meshes, or the system itself. A plain ResetSystem /
     * ReinitializeSystem from Python left GPU fluid (Niagara Fluids) instances dead in the editor (08.12.2026).
     * @param bDestroyInstances  Destroy the instances and the shared system simulation and create them anew
     *                           (closest to a level load). false — reinitialize in place.
     * @return JSON: ok, components (how many were restarted). */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ResetNiagaraSystem(const FString& SystemPath, bool bDestroyInstances = true);

    /** List data interface objects stored inside a Niagara system package (module inputs of the editor graph and their
     * compiled copies), with their editable properties as text — e.g. the RigidMeshCollisionQuery of the
     * Grid3D_RigidMesh_FindColliders module of Niagara Fluids (ActorTags...), unreachable for NiagaraToolset_System.
     * @param ClassFilter  Substring of the data interface class name, e.g. "RigidMeshCollision". Empty — all.
     * @return JSON: interfaces [{path, class, properties {name: text}}]. */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString ListNiagaraDataInterfaces(const FString& SystemPath, const FString& ClassFilter = TEXT(""));

    /** Set a property (Unreal text format, e.g. ("collider") for a name array, True/False, 12.5) on every data interface
     * of the given class inside the system package, then recompile the system and restart its running instances.
     * @return JSON: ok, changed (objects), value (as stored). */
    UFUNCTION(meta = (AICallable), Category = "AgentTools")
    static AGENTTOOLSNATIVE_API FString SetNiagaraDataInterfaceProperty(const FString& SystemPath, const FString& ClassFilter, const FString& PropertyName, const FString& Value);
};



