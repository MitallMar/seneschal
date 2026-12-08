"""Editor UI helpers: find windows and buttons, auto-confirm modal dialogs.

Modal dialogs block MCP tool calls (all calls run on the game thread). A Slate post-tick
callback, however, keeps running inside the modal loop as long as no Python code is
executing at that moment. The dialog watcher uses that: it is armed by one tool call,
then the action that opens dialogs is triggered by a separate, non-Python tool call
(for example SlateInspectorToolset.Click), and the watcher clicks the configured
buttons while the dialogs are open.
"""

import json
import re
import time

import unreal
import toolset_registry

_SLATE = 'SlateInspectorToolset.SlateInspectorToolset'
_LINE = re.compile(r'^(\s*)(\S+)(?: "((?:[^"\\]|\\.)*)")?(.*?)\[ref=([^\]]+)\]')


def slate(tool: str, **kwargs):
    """Call a SlateInspectorToolset tool synchronously and return its returnValue."""
    res = unreal.ToolsetRegistry.execute_tool(_SLATE, tool, json.dumps(kwargs))
    if not res.is_complete:
        raise RuntimeError(f'SlateInspector {tool} did not complete')
    if res.error:
        raise RuntimeError(f'SlateInspector {tool}: {res.error}')
    return json.loads(res.value).get('returnValue')


def _norm(text: str) -> str:
    return (text or '').replace(' ', ' ').strip()


def windows(max_depth: int = 60, flat: list | None = None) -> list:
    """Snapshot the UI and group it by top-level element (window or modal dialog).

    Any element at indentation 0 starts a new group (modal dialogs can appear as
    'generic' instead of 'window'). A button without its own text is labelled with the
    first non-empty text of its descendants.

    Args:
        max_depth: Snapshot depth.
        flat: Optional list that receives (indent, kind, label, ref) rows in tree order.

    Returns:
        List of dicts: {title, ref, kind, texts: [str], buttons: [(label, ref)]}.
    """
    rows = []
    for line in slate('Snapshot', ref='', maxDepth=max_depth).splitlines():
        match = _LINE.match(line)
        if match:
            indent, kind, text, _flags, ref = match.groups()
            rows.append([len(indent), kind, _norm(text), ref])
    for i, row in enumerate(rows):
        if row[1] == 'button' and not row[2]:
            for child in rows[i + 1:]:
                if child[0] <= row[0]:
                    break
                if child[1] == 'text' and child[2]:
                    row[2] = child[2]
                    break
    result = []
    current = None
    for indent, kind, text, ref in rows:
        if flat is not None:
            flat.append((indent, kind, text, ref))
        if kind == 'window' or indent == 0:
            current = {'title': text, 'ref': ref, 'kind': kind, 'texts': [], 'buttons': []}
            result.append(current)
            continue
        if current is None:
            continue
        if text:
            current['texts'].append(text)
        if kind == 'button':
            current['buttons'].append((text, ref))
    return result


def find_window_index(title: str) -> int:
    """Index of the top-level window whose title equals `title`, or -1."""
    for item in json.loads(slate('Windows', action='list')):
        if _norm(item.get('title')) == _norm(title):
            return int(item['index'])
    return -1


class _Watcher:
    """Single global dialog watcher driven by a Slate post-tick callback."""

    def __init__(self):
        self.handle = None
        self.state = {}

    def arm(self, rules: list, exclude_titles: list, timeout: float, idle_stop: float) -> None:
        self.stop('re-armed')
        self.state = {
            'rules': rules, 'exclude': [_norm(t).lower() for t in exclude_titles],
            'timeout': timeout, 'idle_stop': idle_stop, 'start': time.time(),
            'last_scan': 0.0, 'last_click': None, 'scans': 0, 'clicks': [],
            'unknown': [], 'errors': [], 'status': 'armed', 'stop_reason': '',
        }
        self.handle = unreal.register_slate_post_tick_callback(self._tick)

    def stop(self, reason: str) -> None:
        if self.handle is not None:
            unreal.unregister_slate_post_tick_callback(self.handle)
            self.handle = None
            if self.state:
                self.state['status'] = 'stopped'
                self.state['stop_reason'] = reason

    def report(self) -> dict:
        s = dict(self.state)
        s.pop('rules', None)
        if s:
            s['elapsed'] = round(time.time() - s['start'], 1)
            s['active'] = self.handle is not None
        return s

    def _excluded(self, title: str) -> bool:
        low = title.lower()
        return 'unreal editor' in low or low in self.state['exclude']

    def _tick(self, _delta: float) -> None:
        s = self.state
        now = time.time()
        if now - s['start'] > s['timeout']:
            self.stop('timeout')
            return
        if s['last_click'] and s['idle_stop'] and now - s['last_click'] > s['idle_stop']:
            self.stop('idle after last click')
            return
        if now - s['last_scan'] < 0.3:
            return
        s['last_scan'] = now
        s['scans'] += 1
        try:
            flat = []
            groups = windows(flat=flat)
            for rule in s['rules']:
                if rule.get('scope') != 'anywhere':
                    continue
                marks = [i for i, row in enumerate(flat)
                         if row[2] and any(m.lower() in row[2].lower() for m in rule['match'])]
                if not marks:
                    continue
                first = marks[0]
                if not s.get('debug'):
                    s['debug'] = ['%d %s %r %s' % row for row in flat[max(0, first - 12):first + 70]]
                top = max(i for i in range(first + 1) if flat[i][0] == 0) if flat[0][0] == 0 else 0
                end = next((i for i in range(top + 1, len(flat)) if flat[i][0] == 0), len(flat))
                button = next((row[3] for row in flat[first + 1:end]
                               if row[1] == 'button' and row[2] in rule['buttons']), None)
                if button is None:
                    continue
                s['clicks'].append({'window': '(anywhere) ' + flat[first][2][:60],
                                    'button': rule['buttons'], 'at': round(now - s['start'], 1)})
                s['last_click'] = now
                slate('Click', ref=button)
                if rule.get('final'):
                    self.stop('final dialog confirmed')
                return
            for win in groups:
                if self._excluded(win['title']):
                    continue
                hay = ' | '.join([win['title']] + win['texts']).lower()
                rule = next((r for r in s['rules'] if r.get('scope') != 'anywhere'
                             and any(m.lower() in hay for m in r['match'])), None)
                if rule is None:
                    key = win['title'] + ' :: ' + ' | '.join(win['texts'][:12])
                    if key not in s['unknown'] and len(s['unknown']) < 10:
                        s['unknown'].append(key)
                    continue
                button = next((ref for text, ref in win['buttons'] if text in rule['buttons']), None)
                if button is None:
                    continue
                s['clicks'].append({'window': win['title'] or hay[:60], 'button': rule['buttons'],
                                    'at': round(now - s['start'], 1)})
                s['last_click'] = now
                slate('Click', ref=button)
                if rule.get('final'):
                    self.stop('final dialog confirmed')
                return
        except Exception as error:  # pylint: disable=broad-except
            if len(s['errors']) < 10:
                s['errors'].append(str(error)[:300])


WATCHER = _Watcher()


@unreal.uclass()
class AgentUITools(unreal.ToolsetDefinition):
    """Editor UI helpers on top of SlateInspectorToolset: list windows with their buttons, bring
    a window to the front and watch modal dialogs from Python. Known limits in UE 5.8:
    SlateInspectorToolset.Click does nothing inside dialogs whose window class derives from
    SWindow (the log says 'Could not find window containing widget'), and its clicks on other
    windows can return true without effect, which was seen while another application was
    active. To run an editor action that opens modal dialogs, or to press a dialog button, use
    AgentToolsNative.AgentNativeTools (ExecuteAssetEditorCommand, PressWindowButton) instead of
    the dialog watcher here."""

    @toolset_registry.tool_call
    @staticmethod
    def list_ui_windows(with_texts: bool) -> str:
        """List editor windows with their buttons (and optionally all texts).

        Args:
            with_texts: Include all visible texts of each window (can be long).

        Returns:
            JSON list of {title, ref, buttons: [[text, ref]], texts?}.
        """
        out = []
        for win in windows():
            item = {'title': win['title'], 'ref': win['ref'],
                    'buttons': [list(b) for b in win['buttons'] if b[0]]}
            if with_texts:
                item['texts'] = win['texts']
            out.append(item)
        return json.dumps(out, ensure_ascii=False)

    @toolset_registry.tool_call
    @staticmethod
    def focus_window(title: str) -> bool:
        """Bring a top-level editor window to the front by its exact title.

        Buttons in a window that is not in front may ignore clicks.

        Args:
            title: Window title, e.g. an asset name for an asset editor window.

        Returns:
            True if the window was found and selected.
        """
        index = find_window_index(title)
        if index < 0:
            return False
        slate('Windows', action='select', index=index)
        return True

    @toolset_registry.tool_call
    @staticmethod
    def arm_dialog_autoclick(rules_json: str, exclude_titles: list[str],
                             timeout_seconds: float, idle_stop_seconds: float) -> str:
        """Arm the global dialog watcher that clicks buttons in modal dialogs.

        Windows whose title contains 'Unreal Editor' or equals one of exclude_titles are
        never touched. A rule fires when any of its `match` strings occurs (case-insensitive)
        in the window title or in any text of that window; it clicks the first button whose
        text equals one of `buttons`. Unmatched dialogs are only recorded in the status.

        Args:
            rules_json: JSON list of rules, e.g.
                [{"match": ["overwrit"], "buttons": ["Continue"], "final": true}].
                `final: true` stops the watcher after that click. `scope: "anywhere"` searches
                the match text anywhere in the UI (also inside excluded windows, for dialogs
                that are not separate windows) and clicks the first matching button that comes
                after that text in the widget tree.
            exclude_titles: Titles of windows to ignore (e.g. the asset editor window).
            timeout_seconds: Stop the watcher after this many seconds.
            idle_stop_seconds: Stop this many seconds after the last click (0 = never).

        Returns:
            Status JSON.
        """
        rules = json.loads(rules_json)
        for rule in rules:
            if not rule.get('match') or not rule.get('buttons'):
                raise ValueError('Each rule needs non-empty "match" and "buttons" lists')
        WATCHER.arm(rules, list(exclude_titles), float(timeout_seconds), float(idle_stop_seconds))
        return json.dumps(WATCHER.report(), ensure_ascii=False)

    @toolset_registry.tool_call
    @staticmethod
    def get_dialog_autoclick_status() -> str:
        """Report the dialog watcher: clicks made, unknown dialogs seen, errors, active flag.

        Returns:
            Status JSON.
        """
        return json.dumps(WATCHER.report(), ensure_ascii=False)

    @toolset_registry.tool_call
    @staticmethod
    def stop_dialog_autoclick() -> str:
        """Stop the dialog watcher.

        Returns:
            Status JSON.
        """
        WATCHER.stop('stopped by tool')
        return json.dumps(WATCHER.report(), ensure_ascii=False)
