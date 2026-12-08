# AgentTools

Extra Unreal MCP toolsets for AI agents. General-purpose, not tied to a project.
Copy the `AgentTools` folder into `<Project>/Plugins/` and enable the plugin.

Requires: Unreal Engine 5.8, Unreal MCP (ModelContextProtocol), Toolset Registry, Python Editor Script Plugin.
Optional: Procedural Vegetation Editor, PCG (for the PVE tools).
The C++ module needs a C++ toolchain to rebuild (see Building the C++ module).

## Toolsets

### agent_tools.toolsets.python_tools.AgentPythonTools
- `run_python(code, transaction)` - run any editor Python; assign `result` to return data; print() is captured.
- `run_console_command(command)` - run a console command.
- `reload_agent_tools()` - reload AgentTools Python modules and refresh the MCP tool list without restarting.

### agent_tools.toolsets.pve_tools.AgentPVETools
- `list_pve_node_types()`
- `add_pve_node(asset_path, node_type, title, save)`
- `remove_pve_node(asset_path, node_name, save)`
- `connect_pve_nodes(asset_path, from_node, from_pin, to_node, to_pin, save)`
- `disconnect_pve_nodes(asset_path, from_node, from_pin, to_node, to_pin, save)`

Node settings: use PCGToolset.GetNodeInfo / UpdateNode with node paths
`<package>.<asset name>:ProceduralVegetationGraph.<node name>`.

### agent_tools.toolsets.pve_tools.AgentPVEExportTools
- `export_pve(asset_path, gust_attenuation, save)` - export a PVE asset with no clicks. Runs the native
  export, sets Gust Attenuation on the exported mesh's Dynamic Wind data (every export resets it;
  a negative value leaves it unchanged) and optionally saves the mesh and skeleton. If the PVE editor
  was closed, the first call opens it and returns status `editor_opened`; call again a few seconds later.

### AgentToolsNative.AgentNativeTools (C++)
Runs asset editor commands directly and answers the modal dialogs they open by pressing buttons from
inside the engine. No mouse simulation, so it works while the editor is in the background.
- `ExportProceduralVegetation(assetPath, bOverwriteExisting)`
- `ListAssetEditorCommands(assetPath, nameFilter)`
- `ExecuteAssetEditorCommand(assetPath, commandName, contextName, dialogRulesJson, unknownDialogTimeoutSeconds)`
- `ListWindows(bIncludeButtons)`
- `PressWindowButton(windowMatch, buttonText, dialogRulesJson, unknownDialogTimeoutSeconds)`

Dialog rules: `[{"window": ["text in the title, widget type or dialog text"], "buttons": ["Label", "<primary>"]}]`,
or `"action": "close"` instead of `buttons`. A dialog with a rule is pressed up to three times and then
closed. A modal dialog without a rule is closed after the timeout, so a call cannot hang; progress
windows are left alone. Everything the responder does is written to the Output Log under
`LogAgentToolsNative`.

### agent_tools.toolsets.ui_tools.AgentUITools
Python helpers on top of SlateInspectorToolset: list windows, focus a window, dialog watcher.
SlateInspectorToolset.Click does nothing inside dialogs whose window class derives from SWindow and is
unreliable while another application is active. Prefer the native tools.

## Building the C++ module

The module `AgentToolsNative` loads from `Binaries/Win64`. Rebuild it after changing `Source/` or after an
engine update. The editor must be closed during the build, because a loaded module cannot be replaced.
- `Tools/RebuildAndRestart.bat` - waits for Unreal Editor to exit, builds, reopens the project.
  Start it, then close the editor.
- `Tools/BuildAgentToolsNative.bat` - build only.

Both run `Build.bat UnrealEditor Win64 Development -Project=<uproject> -Plugin=<AgentTools.uplugin>`.
The engine and project paths are hard-coded in the scripts.

The scripts set `UE_SDKS_ROOT` to `Tools/AutoSDK`, a stub .NET Framework SDK folder. UnrealBuildTool
refuses to evaluate the rules of the engine's SwarmInterface module without a .NET Framework SDK, and
this PC has none. Installing ".NET Framework 4.8 SDK" with Visual Studio Installer makes the stub
unnecessary. Without the stub or the SDK the build stops with "Could not find NetFxSDK install dir",
and so does the editor's own "rebuild missing modules" prompt.

## Security

`run_python` gives any MCP client connected to the editor full, unsandboxed access to the
editor API and the file system. The Unreal MCP server listens on 127.0.0.1 only and has no
authentication. Keep it local.

## Layout

```
AgentTools.uplugin
Content/readme.md                        this file
Content/Python/init_unreal.py            registers the Python toolsets at editor startup
Content/Python/agent_tools/__init__.py   version
Content/Python/agent_tools/toolsets/     Python toolset modules
Source/AgentToolsNative/                 C++ toolset (registers itself when the module loads)
Binaries/Win64/                          built module
Tools/                                   build scripts and the stub SDK folder
```

Version 0.2


## Editor mode tools (AgentToolsNative, 08.12.2026)

Run the interactive tools of any editor mode (Mesh Terrain, Modeling, Landscape...) without clicks:

1. `ListEditorModes(NameFilter)` - mode ids, e.g. `EM_MeshTerrainMode`, `EM_ModelingToolsEditorMode`, `EM_Landscape`.
2. `ListEditorModeCommands(ModeId, NameFilter)` - palette commands with `canExecute`; tool start commands are named `Begin...Tool`.
3. Select what the tool works on (actor selection via Python `EditorActorSubsystem.set_selected_level_actors`).
4. `StartEditorModeTool(ModeId, CommandName, PropertiesJson)` - starts the tool synchronously and returns its property sets with values.
   The command name is also the tool identifier. Mode commands alone only queue the start for the next tick and drop it
   silently when the tool refuses the selection; this function starts the tool directly and reports a refusal.
5. `SetActiveToolProperties(ModeId, PropertiesJson)` - `{"Prop": value}` or `{"SetClassSubstring.Prop": value}`; structs in Unreal text form `(X=3,Y=3,Z=1)`.
6. `GetActiveToolState(ModeId)`, then `EndActiveTool(ModeId, "accept" | "cancel" | "complete", bExitMode)`.

Example (Mesh Terrain, static mesh -> mesh partition): select the static mesh actor,
`StartEditorModeTool("EM_MeshTerrainMode", "BeginConvertMegaMeshTool", "{\"SectionLayout\": \"(X=3,Y=3,Z=1)\"}")`, `EndActiveTool("EM_MeshTerrainMode", "accept")`.
