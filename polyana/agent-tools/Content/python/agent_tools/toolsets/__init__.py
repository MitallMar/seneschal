"""Toolsets provided by AgentTools."""

from toolset_registry.registration import Registration

from agent_tools.toolsets import python_tools
from agent_tools.toolsets import pve_tools
from agent_tools.toolsets import ui_tools

_registration = Registration([
    python_tools.AgentPythonTools,
    pve_tools.AgentPVETools,
    pve_tools.AgentPVEExportTools,
    ui_tools.AgentUITools,
])


def register() -> bool:
    """Register AgentTools toolsets with the Toolset Registry."""
    return _registration.register()


def unregister() -> None:
    """Unregister AgentTools toolsets."""
    _registration.unregister()
