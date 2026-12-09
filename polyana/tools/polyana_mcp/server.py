# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1.10,<2", "httpx>=0.27", "psutil>=5.9"]
# ///
"""Пульт «polyana» - свой MCP-сервер для приложения Claude.

Что умеет:
  * управлять самим Unreal: состояние, запуск, закрытие, журнал, падения;
  * пересылать вызовы в Unreal MCP (list_toolsets / describe_toolset /
    call_tool) с переподключением: после перезапуска Unreal не нужно
    перезапускать Claude;
  * перезапустить приложение Claude (скрипт perezapusk_claude.ps1);
  * пересобрать C++-часть плагина AgentTools.

Запуск (в claude_desktop_config.json):
  "polyana": {"command": "C:\\Users\\Admin\\.local\\bin\\uv.exe",
              "args": ["run", "--script", "C:\\Polyana\\Tools\\polyana_mcp\\server.py"]}

В stdout писать нельзя (это канал MCP) - только в журнал polyana_mcp.log.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import socket
import subprocess
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

import httpx
import psutil
from mcp.server.fastmcp import FastMCP

# ------------------------------------------------------------------ пути
UE_EXE = r"C:\Users\Admin\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
UE_PROJECT = r"C:\Polyana\Unreal\Polyana\Polyana.uproject"
UE_DIR = Path(UE_PROJECT).parent
UE_LOG = UE_DIR / "Saved" / "Logs" / "Polyana.log"
UE_CRASHES = UE_DIR / "Saved" / "Crashes"
UE_URL = "http://127.0.0.1:8000/mcp"
UE_PORT = 8000
TOOLS_DIR = Path(r"C:\Polyana\Tools")
RESTART_CLAUDE_PS1 = TOOLS_DIR / "perezapusk_claude.ps1"
REBUILD_BAT = UE_DIR / "Plugins" / "AgentTools" / "Tools" / "RebuildAndRestart.bat"
PY_TOOLSET = "agent_tools.toolsets.python_tools.AgentPythonTools"

HERE = Path(__file__).resolve().parent
NO_WINDOW = 0x08000000          # CREATE_NO_WINDOW
NEW_CONSOLE = 0x00000010        # CREATE_NEW_CONSOLE

# ------------------------------------------------------------------ журнал
log = logging.getLogger("polyana")
log.setLevel(logging.INFO)
_h = RotatingFileHandler(HERE / "polyana_mcp.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")
_h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
log.addHandler(_h)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

mcp = FastMCP(
    "polyana",
    instructions=(
        "Пульт проекта Полянка (Unreal Engine 5.8). unreal_status / unreal_start / "
        "unreal_stop / unreal_log управляют самим редактором. list_toolsets, "
        "describe_toolset, call_tool пересылаются в Unreal MCP с автоматическим "
        "переподключением после перезапуска Unreal. Не запускать Unreal другими "
        "способами - будут лишние копии редактора."
    ),
)


# ================================================================== Unreal MCP
class UnrealUnavailable(Exception):
    """Unreal не отвечает: вызов точно не выполнялся, можно повторить."""


class UnrealClient:
    """Клиент Unreal MCP (streamable HTTP) с переподключением."""

    def __init__(self) -> None:
        self.sid: str | None = None
        self._next_id = 1
        self._lock = asyncio.Lock()

    def _id(self) -> int:
        self._next_id += 1
        return self._next_id

    @staticmethod
    def _parse(body: str, want_id):
        body = body.strip()
        if not body:
            return None
        if body.startswith("{") or body.startswith("["):
            return json.loads(body)
        # SSE: «data: {...}» - ищем сообщение с нашим id
        found = None
        for line in body.splitlines():
            if line.startswith("data:"):
                chunk = line[5:].strip()
                if not chunk:
                    continue
                try:
                    msg = json.loads(chunk)
                except ValueError:
                    continue
                if isinstance(msg, dict) and msg.get("id") == want_id:
                    found = msg
                elif found is None and isinstance(msg, dict) and ("result" in msg or "error" in msg):
                    found = msg
        return found

    async def _post(self, payload: dict, timeout: float, with_sid: bool = True):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if with_sid and self.sid:
            headers["Mcp-Session-Id"] = self.sid
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=3.0)) as c:
                r = await c.post(UE_URL, json=payload, headers=headers)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise UnrealUnavailable(f"нет связи с {UE_URL}: {e!r}") from e
        if r.status_code in (400, 404) and with_sid and self.sid:
            # сеанс устарел (Unreal перезапускали) - вызов не выполнялся
            raise UnrealUnavailable(f"сеанс устарел (HTTP {r.status_code})")
        if r.status_code >= 400:
            raise RuntimeError(f"Unreal MCP ответил HTTP {r.status_code}: {r.text[:500]}")
        return r, self._parse(r.text, payload.get("id"))

    async def connect(self, timeout: float = 10.0) -> None:
        self.sid = None
        rid = self._id()
        r, msg = await self._post(
            {"jsonrpc": "2.0", "id": rid, "method": "initialize",
             "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                        "clientInfo": {"name": "polyana-pult", "version": "1"}}},
            timeout, with_sid=False)
        if msg is None or "error" in (msg or {}):
            raise UnrealUnavailable(f"initialize не удался: {msg}")
        self.sid = r.headers.get("Mcp-Session-Id")
        await self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, timeout)
        log.info("подключился к Unreal MCP, сеанс %s", self.sid)

    async def ensure(self) -> None:
        async with self._lock:
            if self.sid is None:
                await self.connect()

    async def _call_once(self, name: str, args: dict, timeout: float):
        rid = self._id()
        _, msg = await self._post(
            {"jsonrpc": "2.0", "id": rid, "method": "tools/call",
             "params": {"name": name, "arguments": args}}, timeout)
        if msg is None:
            raise RuntimeError("пустой ответ Unreal MCP")
        if "error" in msg:
            err = msg["error"]
            text = json.dumps(err, ensure_ascii=False)
            if "session" in text.lower():
                raise UnrealUnavailable(f"сеанс устарел: {text}")
            raise RuntimeError(f"ошибка Unreal MCP: {text}")
        return msg.get("result", {})

    async def call(self, name: str, args: dict, timeout: float = 900.0):
        """Вызов инструмента верхнего уровня Unreal MCP. Одна повторная
        попытка - только если вызов точно не дошёл (нет связи/старый сеанс)."""
        for attempt in (1, 2):
            try:
                await self.ensure()
                res = await self._call_once(name, args, timeout)
            except UnrealUnavailable as e:
                log.info("вызов %s: %s (попытка %d)", name, e, attempt)
                self.sid = None
                if attempt == 2:
                    raise
                continue
            # «Session terminated» в тексте результата - тоже повод переподключиться
            text = _content_text(res)
            if attempt == 1 and res.get("isError") and "session terminated" in text.lower():
                log.info("вызов %s: Session terminated - переподключаюсь", name)
                self.sid = None
                continue
            return res
        raise UnrealUnavailable("не удалось")

    async def alive(self) -> bool:
        try:
            await self.connect(timeout=5.0)
            return True
        except Exception:
            self.sid = None
            return False


UE = UnrealClient()


def _content_text(res: dict) -> str:
    parts = []
    for c in res.get("content", []) or []:
        if c.get("type") == "text":
            parts.append(c.get("text", ""))
        else:
            parts.append(f"[{c.get('type')} опущено пультом]")
    if not parts and "structuredContent" in res:
        parts.append(json.dumps(res["structuredContent"], ensure_ascii=False))
    return "\n".join(parts)


async def _forward(name: str, args: dict) -> str:
    if not _port_open():
        raise RuntimeError(
            "Unreal MCP не отвечает (порт 8000 закрыт). " + _status_line()
            + " Открыть редактор - unreal_start.")
    res = await UE.call(name, args)
    text = _content_text(res)
    if res.get("isError"):
        raise RuntimeError(text or "Unreal вернул ошибку без текста")
    return text


async def _py(code: str, timeout: float = 120.0) -> str:
    res = await UE.call("call_tool", {"toolset_name": PY_TOOLSET, "tool_name": "run_python",
                                      "arguments": {"code": code, "transaction": False}}, timeout)
    text = _content_text(res)
    try:
        return json.loads(json.loads(text)["returnValue"]).get("stdout", "")
    except Exception:
        return text


# ================================================================== процессы
def _port_open(port: int = UE_PORT) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1.0):
            return True
    except OSError:
        return False


def _unreal_procs() -> list[psutil.Process]:
    out = []
    for p in psutil.process_iter(["pid", "name"]):
        try:
            if (p.info["name"] or "").lower() == "unrealeditor.exe":
                out.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return out


def _describe(p: psutil.Process) -> dict:
    d = {"pid": p.pid}
    try:
        cmd = " ".join(p.cmdline())
        d["проект"] = "Polyana" if "polyana.uproject" in cmd.lower() else (cmd[-120:] or "?")
        d["память_ГБ"] = round(p.memory_info().rss / 2**30, 1)
        d["работает_мин"] = round((time.time() - p.create_time()) / 60, 1)
        d["отвечает_ОС"] = p.status() != psutil.STATUS_STOPPED
    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
        d["ошибка"] = repr(e)
    return d


def _status_line() -> str:
    procs = _unreal_procs()
    if not procs:
        return "Unreal не запущен."
    return f"Unreal запущен ({len(procs)} шт.), порт 8000 {'открыт' if _port_open() else 'закрыт'}."


def _wmi_start(command_line: str, cwd: str | None = None) -> int:
    """Запуск процесса через WMI - он не зависит от Claude и переживает его закрытие."""
    cl = command_line.replace("'", "''")
    args = f"CommandLine='{cl}'"
    if cwd:
        args += f"; CurrentDirectory='{cwd}'"
    ps = (f"$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{{{args}}}; "
          "Write-Output \"$($r.ReturnValue) $($r.ProcessId)\"")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       timeout=60, creationflags=NO_WINDOW)
    parts = (r.stdout or "").split()
    if len(parts) < 2 or parts[0] != "0":
        raise RuntimeError(f"WMI не запустил процесс: {r.stdout!r} {r.stderr!r}")
    return int(parts[1])


def _crashes(n: int = 3) -> list[str]:
    if not UE_CRASHES.is_dir():
        return []
    dirs = sorted((d for d in UE_CRASHES.iterdir() if d.is_dir()), key=lambda d: d.stat().st_mtime, reverse=True)
    return [f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(d.stat().st_mtime))}  {d.name}" for d in dirs[:n]]


def _tail(path: Path, lines: int, flt: str | None) -> str:
    if not path.exists():
        return f"нет файла {path}"
    size = path.stat().st_size
    with open(path, "rb") as f:
        f.seek(max(0, size - 4_000_000))
        data = f.read().decode("utf-8", "replace").splitlines()
    if flt:
        low = flt.lower()
        data = [l for l in data if low in l.lower()]
    return "\n".join(data[-lines:])


# ================================================================== инструменты: Unreal как программа
@mcp.tool()
async def unreal_status() -> str:
    """Состояние Unreal: запущен ли редактор (сколько копий, память, сколько работает),
    открыт ли порт MCP 8000, отвечает ли Unreal MCP, последние падения."""
    procs = _unreal_procs()
    info = {
        "редакторы": [_describe(p) for p in procs],
        "порт_8000": "открыт" if _port_open() else "закрыт",
        "MCP_отвечает": (await UE.alive()) if _port_open() else False,
        "последние_падения": _crashes(),
    }
    if len(procs) > 1:
        info["внимание"] = "запущено несколько копий редактора - лишние съедают память"
    return json.dumps(info, ensure_ascii=False, indent=1)


@mcp.tool()
async def unreal_start(wait_seconds: int = 240) -> str:
    """Открыть Unreal с проектом Полянка (если ещё не открыт) и дождаться, пока
    поднимется Unreal MCP. Редактор запускается отдельно от Claude (через WMI) и
    переживает его закрытие. Если за wait_seconds не поднялся - вернёт состояние,
    дальше проверять unreal_status."""
    t0 = time.time()
    procs = _unreal_procs()
    if procs:
        if await UE.alive():
            return "Unreal уже открыт и отвечает. " + json.dumps([_describe(p) for p in procs], ensure_ascii=False)
        msg = "Unreal уже запущен, жду MCP"
    else:
        pid = _wmi_start(f'"{UE_EXE}" "{UE_PROJECT}"', cwd=str(Path(UE_EXE).parent))
        log.info("запустил Unreal, PID %s", pid)
        msg = f"запустил Unreal (PID {pid})"
    while time.time() - t0 < wait_seconds:
        await asyncio.sleep(3)
        if not _unreal_procs():
            return (f"{msg}, но процесс исчез через {int(time.time() - t0)} с - смотри unreal_log "
                    f"(падения: {_crashes(1)})")
        if _port_open() and await UE.alive():
            return f"{msg}; Unreal MCP готов через {int(time.time() - t0)} с."
    return f"{msg}; за {wait_seconds} с MCP не поднялся (идёт загрузка/компиляция шейдеров?). Проверь unreal_status позже."


@mcp.tool()
async def unreal_stop(save: bool = False, force: bool = False, wait_seconds: int = 180) -> str:
    """Закрыть Unreal.
    По умолчанию отказывается, если есть несохранённые уровни/ассеты, и возвращает их список.
    save=True - сначала сохранить всё несохранённое, потом закрыть.
    force=True - убить процесс без сохранения (только если редактор завис)."""
    procs = _unreal_procs()
    if not procs:
        return "Unreal не запущен."
    if force:
        for p in procs:
            try:
                p.kill()
            except psutil.NoSuchProcess:
                pass
        log.info("Unreal убит принудительно")
        UE.sid = None
        return "Unreal завершён принудительно (без сохранения)."

    if not (_port_open() and await UE.alive()):
        return ("Unreal запущен, но MCP не отвечает - закрыть по-хорошему не могу. "
                "Если редактор завис: unreal_stop(force=True).")
    code = (
        "import unreal\n"
        "U = unreal.EditorLoadingAndSavingUtils\n"
        "d = [p.get_name() for p in U.get_dirty_map_packages()] + [p.get_name() for p in U.get_dirty_content_packages()]\n"
        "print('DIRTY=' + '|'.join(d))\n"
    )
    out = await _py(code)
    dirty = [x for x in out.split("DIRTY=", 1)[-1].strip().split("|") if x]
    if dirty and not save:
        return "Не закрываю: есть несохранённое - " + ", ".join(dirty) + ". Повтори с save=True, чтобы сохранить и закрыть."
    if dirty and save:
        out = await _py("import unreal\nprint(unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True))\n", 600)
        log.info("сохранено перед закрытием: %s", dirty)
    try:
        await UE.call("call_tool", {"toolset_name": PY_TOOLSET, "tool_name": "run_python",
                                    "arguments": {"code": "import unreal\nunreal.SystemLibrary.quit_editor()\n",
                                                  "transaction": False}}, 20)
    except Exception as e:      # редактор закрывается и может не ответить - это нормально
        log.info("quit_editor: %r", e)
    UE.sid = None
    t0 = time.time()
    while time.time() - t0 < wait_seconds:
        await asyncio.sleep(2)
        if not _unreal_procs():
            return f"Unreal закрыт за {int(time.time() - t0)} с." + (f" Сохранено: {', '.join(dirty)}." if dirty else "")
    return (f"Unreal не закрылся за {wait_seconds} с - возможно, открыто окно с вопросом. "
            "Посмотреть экран или unreal_stop(force=True).")


@mcp.tool()
async def unreal_log(lines: int = 80, filter: str = "", crash: bool = False) -> str:
    """Конец журнала Unreal (Saved/Logs/Polyana.log) - работает и при закрытом редакторе.
    filter - оставить строки, содержащие этот текст (например 'Error' или 'LogAgentToolsNative').
    crash=True - журнал последнего падения из Saved/Crashes."""
    lines = max(1, min(lines, 1000))
    if crash:
        c = _crashes(1)
        if not c:
            return "Падений в Saved/Crashes нет."
        d = UE_CRASHES / c[0].split("  ", 1)[1]
        logs = sorted(d.glob("*.log"))
        head = f"Падение: {c[0]}\nФайлы: {[x.name for x in d.iterdir()]}\n\n"
        return head + (_tail(logs[0], lines, filter or None) if logs else "журнала в папке падения нет")
    return _tail(UE_LOG, lines, filter or None)


# ================================================================== инструменты: пересылка в Unreal MCP
@mcp.tool()
async def list_toolsets() -> str:
    """Unreal MCP: список наборов инструментов (пересылается в Unreal с переподключением)."""
    return await _forward("list_toolsets", {})


@mcp.tool()
async def describe_toolset(toolset_name: str) -> str:
    """Unreal MCP: имена, описания и схемы аргументов инструментов набора."""
    return await _forward("describe_toolset", {"toolset_name": toolset_name})


@mcp.tool()
async def call_tool(tool_name: str, toolset_name: str = "", arguments: dict | None = None) -> str:
    """Unreal MCP: вызвать инструмент. toolset_name - полное имя набора
    (например editor_toolset.toolsets.scene.SceneTools), tool_name - короткое имя.
    Пусто toolset_name - инструмент верхнего уровня. Если Unreal перезапускали,
    пульт сам откроет новый сеанс."""
    args: dict = {"tool_name": tool_name, "arguments": arguments or {}}
    if toolset_name:
        args["toolset_name"] = toolset_name
    return await _forward("call_tool", args)


# ================================================================== инструменты: прочее
@mcp.tool()
async def claude_restart(delay_seconds: int = 10) -> str:
    """Перезапустить приложение Claude (скрипт perezapusk_claude.ps1, отдельным процессом).
    Связь со всеми мостами пропадёт на ~1 мин; итог - в C:\\Polyana\\Tools\\perezapusk_claude.log."""
    pid = _wmi_start(
        f'powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{RESTART_CLAUDE_PS1}" '
        f'-Mode restart -Delay {max(3, int(delay_seconds))}')
    log.info("перезапуск Claude, PID скрипта %s", pid)
    return f"Скрипт перезапуска запущен (PID {pid}); Claude закроется через {max(3, int(delay_seconds))} с."


@mcp.tool()
async def agenttools_rebuild() -> str:
    """Пересобрать C++-часть плагина AgentTools и снова открыть проект
    (RebuildAndRestart.bat ждёт закрытия редактора). Перед вызовом закрыть Unreal
    через unreal_stop. Журнал сборки - Plugins/AgentTools/Tools/rebuild.log."""
    if not REBUILD_BAT.exists():
        return f"нет файла {REBUILD_BAT}"
    pid = _wmi_start(f'cmd.exe /c "{REBUILD_BAT}"', cwd=str(REBUILD_BAT.parent))
    note = "" if not _unreal_procs() else " Unreal ещё открыт - батник ждёт его закрытия."
    return f"Сборка запущена (PID {pid}).{note} Готовность - unreal_status, журнал - rebuild.log."


if __name__ == "__main__":
    log.info("=== пульт запущен, PID %s ===", os.getpid())
    mcp.run()
