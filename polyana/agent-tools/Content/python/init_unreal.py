"""AgentTools startup: register the plugin's toolsets with the Toolset Registry."""

import traceback

import unreal

try:
    from agent_tools import toolsets as _agent_toolsets
    if _agent_toolsets.register():
        unreal.log('AgentTools: toolsets registered')
    else:
        unreal.log_warning('AgentTools: Toolset Registry is not available, toolsets not registered')
except Exception:  # pylint: disable=broad-except
    unreal.log_error('AgentTools: failed to register toolsets\n' + traceback.format_exc())
