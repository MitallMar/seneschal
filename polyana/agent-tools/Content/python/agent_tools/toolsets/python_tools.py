"""Python execution and maintenance tools for AI agents."""

import contextlib
import io
import json
import os
import traceback

import unreal
import toolset_registry

_MAX_TEXT = 60000


def _clip(text: str) -> str:
    """Limit very long text so tool results stay readable."""
    if len(text) <= _MAX_TEXT:
        return text
    return text[:_MAX_TEXT] + f'\n[... truncated {len(text) - _MAX_TEXT} chars ...]'


def _jsonable(value):
    """Convert a script result into something json.dumps accepts."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, unreal.Object):
        return {'refPath': value.get_path_name()}
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(v) for v in value]
    try:
        json.dumps(value)
        return value
    except TypeError:
        return repr(value)


def _editor_world():
    """Return the editor world, or None if unavailable."""
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # pylint: disable=broad-except
        return None


@unreal.uclass()
class AgentPythonTools(unreal.ToolsetDefinition):
    """Runs arbitrary Python inside the Unreal Editor with the full `unreal` API (no sandbox),
    runs console commands and reloads AgentTools. Use it for anything the dedicated toolsets
    cannot do; prefer dedicated tools when they exist. Code runs on the game thread: anything
    that opens a modal dialog blocks the editor until a person closes it, so avoid such calls."""

    @toolset_registry.tool_call
    @staticmethod
    def run_python(code: str, transaction: bool) -> str:
        """Execute Python code in the editor and return what it printed and its result.

        The code runs at module level with `unreal`, `json` and `os` already imported.
        To return data, assign a JSON-serializable value to a variable named `result`
        (UObjects are returned as {"refPath": ...}). print() output is returned as `stdout`.
        Errors are raised with the Python traceback and the stdout printed so far.

        Args:
            code: Python source to execute.
            transaction: If true, wrap the run in one editor transaction so it can be undone
                with Ctrl+Z. Use false for read-only code or when saving packages.

        Returns:
            JSON string with keys `stdout` and `result`.
        """
        scope = {'__name__': '__agent_run_python__', 'unreal': unreal, 'json': json, 'os': os}
        buffer = io.StringIO()
        context = (unreal.ScopedEditorTransaction('AgentTools: run_python')
                   if transaction else contextlib.nullcontext())
        try:
            with context, contextlib.redirect_stdout(buffer):
                exec(compile(code, '<agent_code>', 'exec'), scope)  # pylint: disable=exec-used
        except Exception:  # pylint: disable=broad-except
            raise RuntimeError(_clip(
                traceback.format_exc() + '\n--- stdout ---\n' + buffer.getvalue()))
        return json.dumps(
            {'stdout': _clip(buffer.getvalue()), 'result': _jsonable(scope.get('result'))},
            ensure_ascii=False)

    @toolset_registry.tool_call
    @staticmethod
    def run_console_command(command: str) -> str:
        """Run an editor console command, as if typed into the Cmd field of the Output Log.

        Examples: 'ModelContextProtocol.RefreshTools', 'stat fps', 'r.Nanite.Foliage 1'.

        Args:
            command: Console command text.

        Returns:
            The command that was executed.
        """
        unreal.SystemLibrary.execute_console_command(_editor_world(), command)
        return command

    @toolset_registry.tool_call
    @staticmethod
    def reload_agent_tools() -> str:
        """Reload the AgentTools Python modules and refresh the MCP tool list without
        restarting the editor. Use after AgentTools files were changed on disk.

        The reload happens on the next editor tick, after this call returns. The MCP client
        may need to reconnect before new or changed tool schemas become visible.

        Returns:
            Status text.
        """
        handle = []

        def _reload(_delta_seconds):
            unreal.unregister_slate_post_tick_callback(handle[0])
            try:
                import importlib  # pylint: disable=import-outside-toplevel
                import agent_tools  # pylint: disable=import-outside-toplevel
                from agent_tools import toolsets  # pylint: disable=import-outside-toplevel
                toolsets.unregister()
                toolset_registry.reload_module(agent_tools)
                importlib.import_module('agent_tools.toolsets').register()
                unreal.SystemLibrary.execute_console_command(
                    _editor_world(), 'ModelContextProtocol.RefreshTools')
                unreal.log('AgentTools: reloaded')
            except Exception:  # pylint: disable=broad-except
                unreal.log_error('AgentTools: reload failed\n' + traceback.format_exc())

        handle.append(unreal.register_slate_post_tick_callback(_reload))
        return 'AgentTools reload scheduled for the next editor tick'
