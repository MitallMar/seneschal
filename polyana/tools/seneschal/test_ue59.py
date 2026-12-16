"""Local regressions. Run python -I -B -X utf8 test_ue59.py without Unreal."""

import importlib.util
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

file = Path(__file__).with_name("ue59.py")
spec = importlib.util.spec_from_file_location("ue59", file)
ue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ue)


class Checks(unittest.TestCase):
    def test_identity(self):
        info = {"engineVersion": "5.9.0-1", "processId": 4, "projectFile": str(file)}
        ue.check_project(file, 4, info)
        for override in (
            {"engineVersion": "5.8.0"},
            {"processId": 2},
            {"projectFile": __file__},
        ):
            with self.assertRaises(RuntimeError):
                ue.check_project(file, 4, info | override)

    def test_wrong_listener(self):
        with patch.object(
            ue.subprocess,
            "check_output",
            return_value=b"TCP 127.0.0.1:8000 0.0.0.0:0 LISTENING 19",
        ):
            ue.owner(8000, 19)
            with self.assertRaises(RuntimeError):
                ue.owner(8000, 9)

    def test_existing_play_or_wrong_level(self):
        for state in (
            {"playing": True},
            {"world": "pie"},
            {"level": "other"},
            {"dirty": ["changed"]},
        ):
            editor = object.__new__(ue.Editor)
            editor.status = Mock(
                return_value={
                    "level": "map",
                    "playing": False,
                    "world": "",
                    "dirty": [],
                }
                | state
            )
            editor.pin = Mock()
            with self.assertRaises(RuntimeError):
                editor.cycle("map", backend="pin")
            editor.pin.assert_not_called()

    def test_session_change(self):
        editor = object.__new__(ue.Editor)
        editor.status = Mock(
            side_effect=[
                {"level": "map", "playing": False, "world": "", "dirty": []},
                {"level": "map", "world": "other"},
            ]
        )
        editor._wait = Mock(return_value={"world": "pie", "level": "map", "seconds": 3})
        editor._python = Mock()
        with self.assertRaisesRegex(RuntimeError, "Refusing stop"):
            editor.cycle("map")
        self.assertEqual(editor._python.call_count, 1)

    def test_trace_intervals(self):
        for invalid in (
            "{}",
            '{"a":{"START":2,"END":1}}',
            '{"b":{"BEGIN":0,"END":NaN}}',
        ):
            with (
                patch.object(Path, "read_text", return_value=invalid),
                self.assertRaises(RuntimeError),
            ):
                ue.windows_from_file(file)

    def test_intervals_alias(self):
        with patch.object(Path, "read_text", return_value='{"x":{"BEGIN":0,"END":1}}'):
            self.assertEqual(
                ue.windows_from_file(file), {"x": {"start_time": 0, "end_time": 1}}
            )

    def test_change_contract(self):
        # No editor or real permission. Synthetic response matching edit_blueprint.
        asset = "/Game/Test/Example"
        path = asset + ".Example"
        args = {
            "asset": asset,
            "graph": "EventGraph",
            "node": "Node",
            "pin": "B",
            "value": "300",
            "revision": "old",
            "source": file,
            "scope": "/Game/Test",
            "level": "map",
            "guard": file,
        }
        result = {
            "package": asset,
            "compile_status": "succeeded",
            "save_status": "saved",
            "applied_in_memory": True,
            "save_included_preexisting_changes": False,
        }
        for revision, bad in [
            ("stale", {}),
            ("old", {"save_status": "failed"}),
            ("old", {"compile_status": "failed"}),
            ("old", {"package": "/Game/Other"}),
            ("old", {}),
        ]:
            editor = object.__new__(ue.Editor)
            editor.project = file
            editor._python = Mock()
            editor.status = Mock(return_value={"dirty": []})
            editor.read = Mock(
                side_effect=[
                    {"asset_revision_path": path, "asset_revision": r}
                    for r in (revision, "new")
                ]
            )
            editor._blueprint = Mock(return_value={"outcome": result | bad})
            if bad or revision != "old":
                with self.assertRaises(RuntimeError):
                    editor.set_pin(**args)
            else:
                self.assertEqual(
                    editor.set_pin(**args)["after"]["asset_revision"], "new"
                )
                editor._blueprint.assert_called_once_with(
                    "edit_blueprint",
                    blueprint=asset,
                    graph="EventGraph",
                    expected_revision="old",
                    atomic=True,
                    operations=[
                        {
                            "action": "set_pin_default",
                            "node": "Node",
                            "pin": "B",
                            "value": "300",
                        }
                    ],
                )
            if revision != "old":
                editor._blueprint.assert_not_called()

    def test_mcp_error(self):
        msg = {
            "result": {"isError": True, "content": [{"type": "text", "text": "busy"}]}
        }
        with self.assertRaisesRegex(RuntimeError, "busy"):
            ue.unpack(msg)


if __name__ == "__main__":
    unittest.main()
