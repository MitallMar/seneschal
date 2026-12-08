"""Structural editing of Procedural Vegetation Editor (PVE) graphs."""

import json

import unreal
import toolset_registry


def _package_path(asset_path: str) -> str:
    """'/Game/A/B.B' or '/Game/A/B' -> '/Game/A/B'."""
    return asset_path.split('.')[0]


def _load_graph(asset_path: str):
    """Load a PVE asset and return (asset, graph)."""
    asset = unreal.load_asset(_package_path(asset_path))
    if asset is None:
        raise ValueError(f'Asset not found: {asset_path}')
    prefix = asset.get_path_name() + ':'
    graphs = [g for g in unreal.ObjectIterator(unreal.PCGGraph)
              if g.get_path_name().startswith(prefix)]
    if not graphs:
        raise ValueError(f'No PCG/PVE graph inside {asset.get_path_name()}')
    return asset, graphs[0]


def _nodes(graph):
    """All nodes of a graph, including the input and output nodes."""
    try:
        nodes = list(graph.get_editor_property('nodes'))
        for extra in (graph.get_input_node(), graph.get_output_node()):
            if extra is not None and extra not in nodes:
                nodes.append(extra)
        return nodes
    except Exception:  # pylint: disable=broad-except
        prefix = graph.get_path_name() + '.'
        return [n for n in unreal.ObjectIterator(unreal.PCGNode)
                if n.get_path_name().startswith(prefix)]


def _node(graph, node_name: str):
    for node in _nodes(graph):
        if node.get_name() == node_name:
            return node
    raise ValueError(f'Node not found: {node_name}. Existing: '
                     + ', '.join(n.get_name() for n in _nodes(graph)))


def _finish(asset, graph, save: bool) -> None:
    """Notify editors about the change and optionally save the asset."""
    try:
        graph.force_notification_for_editor()
    except Exception:  # pylint: disable=broad-except
        pass
    asset.modify()
    if save:
        unreal.EditorAssetLibrary.save_asset(
            asset.get_outermost().get_name(), only_if_is_dirty=False)


@unreal.uclass()
class AgentPVETools(unreal.ToolsetDefinition):
    """Adds, removes and connects nodes in Procedural Vegetation Editor (PVE) graphs, which
    PCGToolset.AddNode cannot create. Node settings are read and changed with
    PCGToolset.GetNodeInfo / UpdateNode, and positions with PCGToolset.RepositionNode, using
    node paths '<package>.<asset name>:ProceduralVegetationGraph.<node name>'.
    Close the PVE editor window of the asset before structural edits."""

    @toolset_registry.tool_call
    @staticmethod
    def list_pve_node_types() -> list[str]:
        """List PVE settings classes that can be used as node types in add_pve_node.

        Returns:
            Class names such as 'PVExtractFromMeshSettings' or 'PVFoliageDistributorSettings'.
        """
        names = []
        for name in dir(unreal):
            if not (name.startswith('PV') and name.endswith('Settings')):
                continue
            cls = getattr(unreal, name, None)
            try:
                if isinstance(cls, type) and issubclass(cls, unreal.PCGSettings):
                    names.append(name)
            except TypeError:
                pass
        return sorted(names)

    @toolset_registry.tool_call
    @staticmethod
    def add_pve_node(asset_path: str, node_type: str, title: str, save: bool) -> str:
        """Add a node to a PVE graph.

        Args:
            asset_path: PVE asset, e.g. '/Game/Plants/PVE_Daisy'.
            node_type: Settings class from list_pve_node_types, e.g. 'PVFoliageDistributorSettings'.
            title: Optional display title for the node; empty keeps the default title.
            save: Save the asset after the change.

        Returns:
            Full path of the new node, usable with PCGToolset tools.
        """
        cls = getattr(unreal, node_type, None)
        if not (isinstance(cls, type) and issubclass(cls, unreal.PCGSettings)):
            raise ValueError(f'Unknown node type: {node_type}. See list_pve_node_types.')
        asset, graph = _load_graph(asset_path)
        created = graph.add_node_of_type(cls)
        node = created[0] if isinstance(created, (tuple, list)) else created
        if title:
            try:
                node.set_editor_property('node_title', title)
            except Exception:  # pylint: disable=broad-except
                unreal.log_warning(f'AgentTools: could not set title on {node.get_name()}')
        _finish(asset, graph, save)
        return node.get_path_name()

    @toolset_registry.tool_call
    @staticmethod
    def remove_pve_node(asset_path: str, node_name: str, save: bool) -> bool:
        """Remove a node and its edges from a PVE graph.

        Args:
            asset_path: PVE asset path.
            node_name: Node object name, e.g. 'ProceduralVegetationGrower_0'.
            save: Save the asset after the change.

        Returns:
            True when done.
        """
        asset, graph = _load_graph(asset_path)
        graph.remove_node(_node(graph, node_name))
        _finish(asset, graph, save)
        return True

    @toolset_registry.tool_call
    @staticmethod
    def connect_pve_nodes(asset_path: str, from_node: str, from_pin: str,
                          to_node: str, to_pin: str, save: bool) -> bool:
        """Connect an output pin of one node to an input pin of another.

        Args:
            asset_path: PVE asset path.
            from_node: Source node name.
            from_pin: Source pin label, usually 'Out'.
            to_node: Target node name.
            to_pin: Target pin label, e.g. 'In' or 'Foliage'.
            save: Save the asset after the change.

        Returns:
            True if the edge was created.
        """
        asset, graph = _load_graph(asset_path)
        result = graph.add_edge(_node(graph, from_node), from_pin, _node(graph, to_node), to_pin)
        _finish(asset, graph, save)
        return result is not None

    @toolset_registry.tool_call
    @staticmethod
    def disconnect_pve_nodes(asset_path: str, from_node: str, from_pin: str,
                             to_node: str, to_pin: str, save: bool) -> bool:
        """Remove the edge between two pins.

        Args:
            asset_path: PVE asset path.
            from_node: Source node name.
            from_pin: Source pin label.
            to_node: Target node name.
            to_pin: Target pin label.
            save: Save the asset after the change.

        Returns:
            True if an edge was removed.
        """
        asset, graph = _load_graph(asset_path)
        removed = graph.remove_edge(_node(graph, from_node), from_pin, _node(graph, to_node), to_pin)
        _finish(asset, graph, save)
        return bool(removed)


_NATIVE_TOOLSET = 'AgentToolsNative.AgentNativeTools'


def _call_native(tool: str, **kwargs) -> dict:
    """Call a tool of the native (C++) AgentTools toolset and return its decoded JSON result."""
    result = unreal.ToolsetRegistry.execute_tool(_NATIVE_TOOLSET, tool, json.dumps(kwargs))
    if not result.is_complete:
        raise RuntimeError(f'{tool} did not complete')
    if result.error:
        raise RuntimeError(f'{tool}: {result.error}')
    value = json.loads(result.value).get('returnValue')
    return json.loads(value) if isinstance(value, str) else value


def _find_key(data: dict, name: str):
    """Value of a key in a dict, ignoring case (property names come back camelCased)."""
    for key, value in data.items():
        if key.lower() == name.lower():
            return value
    return None


def _export_targets(graph) -> list:
    """Package paths of the meshes that the Export nodes of a PVE graph write."""
    targets = []
    for node in _nodes(graph):
        try:
            settings = node.get_settings()
        except Exception:  # pylint: disable=broad-except
            continue
        if settings is None or settings.get_class().get_name() != 'PVExportSettings':
            continue
        data = json.loads(unreal.ToolsetLibrary.get_object_properties(settings, ['ExportSettings']))
        params = _find_key(data, 'ExportSettings') or {}
        folder = _find_key(_find_key(params, 'ContentBrowserFolder') or {}, 'Path')
        mesh_name = _find_key(params, 'MeshName')
        if folder and mesh_name and str(mesh_name) != 'None':
            path = str(folder).rstrip('/') + '/' + str(mesh_name)
            if path not in targets:
                targets.append(path)
    return targets


def _set_gust_attenuation(mesh, value: float) -> bool:
    """Set Gust Attenuation on the Dynamic Wind data of an exported skeletal mesh."""
    try:
        user_data = list(mesh.get_editor_property('asset_user_data'))
    except Exception:  # pylint: disable=broad-except
        user_data = []
    wind = [item for item in user_data
            if item is not None and item.get_class().get_name() == 'DynamicWindSkeletalData']
    if not wind:
        found = unreal.find_object(None, mesh.get_path_name() + ':DynamicWindSkeletalData_0')
        wind = [found] if found is not None else []
    for item in wind:
        unreal.ToolsetLibrary.set_object_properties(item, json.dumps({'gustAttenuation': value}))
    return bool(wind)


@unreal.uclass()
class AgentPVEExportTools(unreal.ToolsetDefinition):
    """Exports Procedural Vegetation Editor (PVE) assets with no clicks. export_pve runs the
    editor's Export command through the native AgentToolsNative toolset, which confirms the
    export settings dialog and the overwrite warning from inside the engine, then restores the
    wind value that every export resets and optionally saves the result. It works while the
    editor is in the background. Export settings (folder, mesh name, wind preset) come from
    the Export node of the graph and are changed with PCGToolset.UpdateNode."""

    @toolset_registry.tool_call
    @staticmethod
    def export_pve(asset_path: str, gust_attenuation: float, save: bool) -> str:
        """Export a PVE asset to its mesh without any clicks.

        If the PVE editor of the asset was not open, the first call only opens it and returns
        status 'editor_opened'; call again a few seconds later, once the plant is generated.

        Args:
            asset_path: PVE asset path, e.g. '/Game/Plants/PVE_Daisy'.
            gust_attenuation: Gust Attenuation to set on the exported mesh's Dynamic Wind data,
                which every export resets because wind presets do not store it. Use a negative
                value to leave it unchanged.
            save: Save the exported mesh and skeleton afterwards.

        Returns:
            JSON with `ok`, `status` ('done', 'editor_opened', 'not_executed' or
            'dialog_closed'), the dialog log and the exported meshes.
        """
        asset, graph = _load_graph(asset_path)
        native = _call_native('ExportProceduralVegetation',
                              assetPath=asset.get_path_name(), bOverwriteExisting=True)
        for entry in native.get('dialogs', []):
            entry.pop('buttons', None)
        out = {'ok': bool(native.get('ok')), 'status': native.get('status', ''),
               'export': native, 'meshes': []}
        if not out['ok']:
            return json.dumps(out, ensure_ascii=False)
        for path in _export_targets(graph):
            mesh = unreal.load_asset(path)
            info = {'path': path, 'exists': mesh is not None}
            if mesh is not None:
                if gust_attenuation >= 0.0:
                    info['gust_attenuation_set'] = _set_gust_attenuation(mesh, float(gust_attenuation))
                if save:
                    saved = []
                    for package in (path, path + '_Skeleton', path + '_Physics'):
                        if unreal.EditorAssetLibrary.does_asset_exist(package):
                            unreal.EditorAssetLibrary.save_asset(package, only_if_is_dirty=False)
                            saved.append(package)
                    info['saved'] = saved
            out['meshes'].append(info)
        return json.dumps(out, ensure_ascii=False)
