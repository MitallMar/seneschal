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
  * пересобрать C++-часть плагина AgentTools;
  * управлять ComfyUI (установка Comfy Desktop): состояние, запуск без окна,
    остановка/освобождение видеопамяти, загрузка картинок, запуск графов
    (API-формат) с забором результатов, узлы, модели, журнал, скачивание
    моделей в фоне (инструменты comfy_*; добавлены 09.12.2026).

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
import threading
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
        "способами - будут лишние копии редактора. comfy_* - ComfyUI на этой машине "
        "(http://127.0.0.1:8188): comfy_status, comfy_start/comfy_stop, comfy_upload, "
        "comfy_run (граф в API-формате) и comfy_job для долгих задач, comfy_nodes, "
        "comfy_models, comfy_log, comfy_interrupt, comfy_download (только с согласия "
        "пользователя - это скачивание файлов)."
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


# ================================================================== ComfyUI
# Установка Comfy Desktop: сервер - обычный ComfyUI (python main.py) в своей папке,
# модели и папки input/output - общие (ComfyUI-Shared). Порт 8188 (8000 занят Unreal).
COMFY_INSTALL = Path(r"C:\Users\Admin\AppData\Local\Comfy-Desktop\ComfyUI-Installs\ComfyUI")
COMFY_DIR = COMFY_INSTALL / "ComfyUI"
COMFY_PY = COMFY_DIR / ".venv" / "Scripts" / "python.exe"
COMFY_SHARED = Path(r"C:\Users\Admin\AppData\Local\Comfy-Desktop\ComfyUI-Shared")
COMFY_MODELS = COMFY_SHARED / "models"
COMFY_DESKTOP_DATA = Path(os.path.expandvars(r"%APPDATA%")) / "Comfy Desktop"
COMFY_DESKTOP_EXE = Path(r"C:\Users\Admin\AppData\Local\Programs\Comfy Desktop\Comfy Desktop.exe")
COMFY_PORT = 8188
COMFY_URL = f"http://127.0.0.1:{COMFY_PORT}"
COMFY_HEADLESS_LOG = HERE / "comfyui_headless.log"
COMFY_DESKTOP_LOG = COMFY_INSTALL / "logs" / "comfyui.log"
COMFY_OUT_DEFAULT = Path(r"C:\Polyana\ComfyOut")
COMFY_CLIENT_ID = "polyana-pult"
_OI_CACHE: dict = {"t": 0.0, "data": None}
_DL: dict[str, dict] = {}


def _comfy_model_yaml() -> Path | None:
    """Файл путей к моделям, который Comfy Desktop генерирует для установки."""
    d = COMFY_DESKTOP_DATA / "instance-model-paths"
    if not d.is_dir():
        return None
    ys = sorted(d.glob("*.yaml"), key=lambda p: p.stat().st_mtime, reverse=True)
    return ys[0] if ys else None


async def _cget(path: str, timeout: float = 15.0) -> httpx.Response:
    async with httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=2.0)) as c:
        r = await c.get(COMFY_URL + path)
    r.raise_for_status()
    return r


async def _cpost(path: str, body: dict | None = None, timeout: float = 30.0) -> httpx.Response:
    async with httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=2.0)) as c:
        return await c.post(COMFY_URL + path, json=body if body is not None else {})


async def _comfy_up() -> dict | None:
    try:
        d = (await _cget("/system_stats", timeout=3.0)).json()
        return d if isinstance(d, dict) and "system" in d else None
    except Exception:
        return None


def _comfy_procs() -> list[psutil.Process]:
    """Процессы сервера ComfyUI этой установки (python ... main.py)."""
    out = []
    key = str(COMFY_DIR).lower()
    for p in psutil.process_iter(["pid", "name"]):
        try:
            if not (p.info["name"] or "").lower().startswith("python"):
                continue
            cmd = " ".join(p.cmdline()).lower()
            if "main.py" not in cmd:
                continue
            cwd = ""
            try:
                cwd = (p.cwd() or "").lower()
            except (psutil.AccessDenied, OSError):
                pass
            if key in cmd or key in cwd:
                out.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
            pass
    return out


def _desktop_running() -> bool:
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() == "comfy desktop.exe":
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return False


def _pinfo(p: psutil.Process) -> dict:
    d: dict = {"pid": p.pid}
    try:
        d["память_ГБ"] = round(p.memory_info().rss / 2**30, 1)
        d["работает_мин"] = round((time.time() - p.create_time()) / 60, 1)
        par = p.parent()
        d["родитель"] = par.name() if par else None
    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
        d["ошибка"] = repr(e)
    return d


def _kill_tree(p: psutil.Process) -> None:
    try:
        kids = p.children(recursive=True)
    except psutil.NoSuchProcess:
        kids = []
    for k in kids + [p]:
        try:
            k.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass


def _load_workflow(workflow: str) -> dict:
    w = workflow.strip()
    if not w.startswith("{"):
        w = Path(w).read_text(encoding="utf-8")
    g = json.loads(w)
    if isinstance(g, dict) and isinstance(g.get("prompt"), dict):
        g = g["prompt"]
    if isinstance(g, dict) and "nodes" in g and "links" in g:
        raise ValueError("это граф в UI-формате (nodes/links); нужен API-формат (в ComfyUI: Export (API))")
    if not isinstance(g, dict) or not g or not all(isinstance(v, dict) and "class_type" in v for v in g.values()):
        raise ValueError("не похоже на граф в API-формате: ожидается {id: {class_type, inputs}}")
    return g


async def _fetch_outputs(outputs: dict, out_dir: str) -> list[str]:
    od = Path(out_dir) if out_dir else COMFY_OUT_DEFAULT / time.strftime("%Y%m%d")
    od.mkdir(parents=True, exist_ok=True)
    saved = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(300, connect=3.0)) as c:
        for node_id, o in (outputs or {}).items():
            if not isinstance(o, dict):
                continue
            for items in o.values():
                if not isinstance(items, list):
                    continue
                for it in items:
                    if not (isinstance(it, dict) and it.get("filename")):
                        continue
                    r = await c.get(COMFY_URL + "/view", params={
                        "filename": it["filename"], "subfolder": it.get("subfolder", ""),
                        "type": it.get("type", "output")})
                    if r.status_code != 200:
                        saved.append(f"не скачал {it['filename']}: HTTP {r.status_code}")
                        continue
                    dest = od / it["filename"]
                    dest.write_bytes(r.content)
                    saved.append(str(dest))
    return saved


async def _job_report(prompt_id: str, wait_seconds: float, out_dir: str) -> dict:
    t0 = time.time()
    rep: dict = {"prompt_id": prompt_id}
    while True:
        h = (await _cget(f"/history/{prompt_id}")).json()
        if prompt_id in h:
            item = h[prompt_id]
            st = item.get("status", {}) or {}
            rep["статус"] = st.get("status_str") or ("готово" if st.get("completed") else "?")
            msgs = [m for m in st.get("messages", []) if isinstance(m, list) and len(m) > 1 and isinstance(m[1], dict)]
            ts = [m[1]["timestamp"] for m in msgs if m[1].get("timestamp")]
            if len(ts) >= 2:
                rep["секунд"] = round((max(ts) - min(ts)) / 1000, 1)
            errs = [m[1] for m in msgs if m[0] == "execution_error"]
            if errs:
                e = errs[0]
                rep["ошибка"] = {"узел": e.get("node_id"), "тип": e.get("node_type"),
                                 "сообщение": e.get("exception_message"),
                                 "трассировка": "".join(e.get("traceback", []) or [])[-1500:]}
            rep["файлы"] = await _fetch_outputs(item.get("outputs", {}), out_dir)
            return rep
        if time.time() - t0 >= wait_seconds:
            q = (await _cget("/queue")).json()
            running = [x[1] for x in q.get("queue_running", []) if len(x) > 1]
            pending = [x[1] for x in q.get("queue_pending", []) if len(x) > 1]
            rep["статус"] = ("идёт" if prompt_id in running else
                             f"в очереди ({pending.index(prompt_id) + 1}-я)" if prompt_id in pending else
                             "нет ни в очереди, ни в истории")
            rep["дальше"] = "comfy_job(prompt_id) - дождаться и забрать результат"
            return rep
        await asyncio.sleep(2)


def _short_spec(v):
    if not (isinstance(v, list) and v):
        return v
    t = v[0]
    opts = v[1] if len(v) > 1 and isinstance(v[1], dict) else {}

    def cut(lst):
        return lst[:25] + ([f"…ещё {len(lst) - 25}"] if len(lst) > 25 else [])

    if isinstance(t, list):
        out = {"варианты": cut(t)}
    else:
        out = {"тип": t}
        if t == "COMBO" and isinstance(opts.get("options"), list):
            out["варианты"] = cut(opts["options"])
    for k in ("default", "min", "max", "step"):
        if k in opts:
            out[k] = opts[k]
    return out


async def _object_info() -> dict:
    if _OI_CACHE["data"] is None or time.time() - _OI_CACHE["t"] > 600:
        _OI_CACHE["data"] = (await _cget("/object_info", timeout=120)).json()
        _OI_CACHE["t"] = time.time()
    return _OI_CACHE["data"]


def _hf_token() -> str | None:
    tok = os.environ.get("HF_TOKEN")
    if tok:
        return tok.strip()
    f = Path.home() / ".cache" / "huggingface" / "token"
    try:
        return f.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def _dl_worker(key: str, url: str, dest: Path, headers: dict) -> None:
    st = _DL[key]
    part = dest.with_name(dest.name + ".part")
    try:
        with httpx.stream("GET", url, follow_redirects=True, headers=headers,
                          timeout=httpx.Timeout(120, connect=20)) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length") or 0)
            st["всего_МБ"] = round(total / 2**20, 1) if total else None
            done = 0
            with open(part, "wb") as f:
                for chunk in r.iter_bytes(1 << 20):
                    f.write(chunk)
                    done += len(chunk)
                    st["скачано_МБ"] = round(done / 2**20, 1)
        part.replace(dest)
        st["статус"] = "готово"
    except Exception as e:
        st["статус"] = f"ошибка: {e!r}"
        try:
            part.unlink()
        except OSError:
            pass
    log.info("скачивание %s: %s", dest, st["статус"])


# ================================================================== инструменты: ComfyUI
@mcp.tool()
async def comfy_status() -> str:
    """ComfyUI: отвечает ли сервер на 127.0.0.1:8188 (версия, аргументы, видеокарта и
    свободная видеопамять, очередь), процессы сервера этой установки, открыто ли окно
    Comfy Desktop."""
    info: dict = {"адрес": COMFY_URL}
    d = await _comfy_up()
    if d:
        s = d.get("system", {})
        info["отвечает"] = True
        info["версия"] = s.get("comfyui_version")
        info["аргументы"] = " ".join(s.get("argv", [])[1:])[:400]
        info["ОЗУ_свободно_ГБ"] = round((s.get("ram_free") or 0) / 2**30, 1)
        info["видеокарты"] = [{"имя": g.get("name"),
                               "всего_ГБ": round((g.get("vram_total") or 0) / 2**30, 1),
                               "свободно_ГБ": round((g.get("vram_free") or 0) / 2**30, 1)}
                              for g in d.get("devices", [])]
        try:
            q = (await _cget("/queue")).json()
            info["очередь"] = {"идёт": len(q.get("queue_running", [])), "ждёт": len(q.get("queue_pending", []))}
        except Exception as e:
            info["очередь"] = repr(e)
    else:
        info["отвечает"] = False
    info["процессы_сервера"] = [_pinfo(p) for p in _comfy_procs()]
    info["окно_Comfy_Desktop"] = _desktop_running()
    return json.dumps(info, ensure_ascii=False, indent=1)


@mcp.tool()
async def comfy_start(wait_seconds: int = 150, desktop: bool = False) -> str:
    """Запустить ComfyUI, если он ещё не отвечает на 8188.
    По умолчанию - сервер без окна: тот же Python, модели, папки input/output и порт,
    что у Comfy Desktop; интерфейс тогда открывается в браузере по http://127.0.0.1:8188.
    Запускается через WMI - переживает закрытие Claude. Журнал - polyana_mcp/comfyui_headless.log.
    desktop=True - открыть приложение Comfy Desktop (может показать панель выбора -
    тогда запуск нажимает пользователь)."""
    t0 = time.time()
    if await _comfy_up():
        return f"ComfyUI уже отвечает на {COMFY_URL}."
    if _comfy_procs():
        msg = "сервер ComfyUI уже запущен, жду ответа"
    elif desktop:
        pid = _wmi_start(f'"{COMFY_DESKTOP_EXE}"', cwd=str(COMFY_DESKTOP_EXE.parent))
        msg = f"открыл Comfy Desktop (PID {pid})"
    else:
        if not COMFY_PY.exists():
            return f"нет Python установки ComfyUI: {COMFY_PY}"
        args = ["--listen", "127.0.0.1", "--port", str(COMFY_PORT), "--enable-manager",
                "--disable-smart-memory", "--output-directory", str(COMFY_SHARED / "output"),
                "--input-directory", str(COMFY_SHARED / "input")]
        y = _comfy_model_yaml()
        if y:
            args += ["--extra-model-paths-config", str(y)]
        argstr = " ".join(f'"{a}"' if (" " in a or "\\" in a) else a for a in args)
        # cmd снимает первую и последнюю кавычку всей строки; UTF-8, чтобы печать в журнал не падала
        cmdline = (f'cmd.exe /c "set PYTHONUTF8=1&& set PYTHONIOENCODING=utf-8&& '
                   f'"{COMFY_PY}" main.py {argstr} > "{COMFY_HEADLESS_LOG}" 2>&1"')
        pid = _wmi_start(cmdline, cwd=str(COMFY_DIR))
        msg = f"запустил ComfyUI без окна (PID cmd {pid})"
    log.info(msg)
    while time.time() - t0 < wait_seconds:
        await asyncio.sleep(3)
        if await _comfy_up():
            return f"{msg}; ComfyUI отвечает через {int(time.time() - t0)} с: {COMFY_URL}"
        if not desktop and time.time() - t0 > 25 and not _comfy_procs():
            return (f"{msg}, но процесса сервера нет - конец журнала:\n"
                    + _tail(COMFY_HEADLESS_LOG, 40, None))
    return (f"{msg}; за {wait_seconds} с не ответил (после обновления первый запуск бывает "
            "долгим). Дальше - comfy_status / comfy_log.")


@mcp.tool()
async def comfy_stop(free_only: bool = False, wait_seconds: int = 30) -> str:
    """Освободить видеопамять или остановить ComfyUI.
    free_only=True - только выгрузить модели и очистить память (сервер работает дальше).
    По умолчанию - выгрузить и закрыть процессы сервера этой установки (и без окна, и
    запущенный из Comfy Desktop - окно Desktop тогда покажет, что сервер остановлен).
    Идущая задача прервётся."""
    out = []
    if await _comfy_up():
        try:
            r = await _cpost("/free", {"unload_models": True, "free_memory": True})
            out.append(f"модели выгружены (HTTP {r.status_code})")
        except Exception as e:
            out.append(f"/free не прошёл: {e!r}")
    else:
        out.append("сервер не отвечает")
    if free_only:
        return "; ".join(out)
    procs = _comfy_procs()
    if not procs:
        return "; ".join(out + ["процессов сервера нет"])
    for p in procs:
        _kill_tree(p)
    t0 = time.time()
    while time.time() - t0 < wait_seconds:
        await asyncio.sleep(1)
        if not _comfy_procs() and not _port_open(COMFY_PORT):
            return "; ".join(out + [f"сервер закрыт за {int(time.time() - t0)} с"])
    return "; ".join(out + ["процессы ещё видны - проверь comfy_status"])


@mcp.tool()
async def comfy_upload(paths: list[str], subfolder: str = "polyana") -> str:
    """Положить картинки с этого компьютера во входную папку ComfyUI (с заменой
    одноимённых). Возвращает имена для узла LoadImage вида 'polyana/имя.png'."""
    if not await _comfy_up():
        return f"ComfyUI не отвечает на {COMFY_URL} - comfy_start."
    res = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(300, connect=3.0)) as c:
        for p in paths:
            fp = Path(p)
            if not fp.is_file():
                res.append({"путь": p, "ошибка": "нет файла"})
                continue
            r = await c.post(COMFY_URL + "/upload/image",
                             files={"image": (fp.name, fp.read_bytes(), "application/octet-stream")},
                             data={"subfolder": subfolder, "type": "input", "overwrite": "true"})
            if r.status_code != 200:
                res.append({"путь": p, "ошибка": f"HTTP {r.status_code}: {r.text[:300]}"})
                continue
            j = r.json()
            name = (j.get("subfolder") + "/" if j.get("subfolder") else "") + j.get("name", fp.name)
            res.append({"путь": p, "LoadImage": name})
    return json.dumps(res, ensure_ascii=False, indent=1)


@mcp.tool()
async def comfy_run(workflow: str, wait_seconds: int = 100, out_dir: str = "") -> str:
    """Запустить граф ComfyUI и дождаться результата.
    workflow - граф в API-формате: JSON-текст или путь к .json на этом компьютере
    (UI-формат с nodes/links не принимается; в ComfyUI это Export (API)).
    Ждёт до wait_seconds (не больше 600); готовые картинки/видео копирует в out_dir
    (по умолчанию C:\\Polyana\\ComfyOut\\<дата>). Не дождался - вернёт prompt_id,
    дальше comfy_job. Ошибки проверки графа (неверные входы, нет модели) - сразу."""
    if not await _comfy_up():
        return f"ComfyUI не отвечает на {COMFY_URL} - comfy_start."
    try:
        g = _load_workflow(workflow)
    except Exception as e:
        return f"граф не прочитан: {e}"
    r = await _cpost("/prompt", {"prompt": g, "client_id": COMFY_CLIENT_ID}, timeout=60)
    if r.status_code != 200:
        try:
            j = r.json()
        except ValueError:
            j = r.text[:3000]
        return "ComfyUI не принял граф: " + json.dumps(j, ensure_ascii=False)[:6000]
    j = r.json()
    rep = await _job_report(j["prompt_id"], max(0, min(int(wait_seconds), 600)), out_dir)
    if j.get("node_errors"):
        rep["node_errors"] = j["node_errors"]
    return json.dumps(rep, ensure_ascii=False, indent=1)


@mcp.tool()
async def comfy_job(prompt_id: str, wait_seconds: int = 100, out_dir: str = "") -> str:
    """Дождаться задачи ComfyUI (prompt_id из comfy_run) и забрать результат в out_dir.
    Пока не готова - скажет, идёт она или ждёт в очереди."""
    if not await _comfy_up():
        return f"ComfyUI не отвечает на {COMFY_URL}."
    rep = await _job_report(prompt_id, max(0, min(int(wait_seconds), 600)), out_dir)
    return json.dumps(rep, ensure_ascii=False, indent=1)


@mcp.tool()
async def comfy_interrupt(clear_queue: bool = False) -> str:
    """Прервать текущую задачу ComfyUI; clear_queue=True - ещё и очистить очередь ожидающих."""
    if not await _comfy_up():
        return "ComfyUI не отвечает."
    r = await _cpost("/interrupt", {})
    out = f"прервано (HTTP {r.status_code})"
    if clear_queue:
        r2 = await _cpost("/queue", {"clear": True})
        out += f"; очередь очищена (HTTP {r2.status_code})"
    return out


@mcp.tool()
async def comfy_nodes(names: list[str] | None = None, search: str = "") -> str:
    """Узлы ComfyUI с работающего сервера (кэш 10 мин).
    names - точные имена классов: входы (тип, умолчания, варианты), выходы, категория.
    search - найти классы по части имени, отображаемого имени или категории (до 80)."""
    if not await _comfy_up():
        return f"ComfyUI не отвечает на {COMFY_URL} - comfy_start."
    oi = await _object_info()
    if names:
        out = {}
        for n in names:
            d = oi.get(n)
            if not d:
                out[n] = "нет такого узла"
                continue
            inp = d.get("input", {}) or {}
            out[n] = {"отображаемое": d.get("display_name"), "категория": d.get("category"),
                      "входы": {grp: {k: _short_spec(v) for k, v in (inp.get(grp) or {}).items()}
                                for grp in ("required", "optional")},
                      "выходы": [list(x) for x in zip(d.get("output", []) or [], d.get("output_name", []) or [])],
                      "описание": (d.get("description") or "")[:400]}
        return json.dumps(out, ensure_ascii=False, indent=1)[:60000]
    s = search.lower()
    hits = [f"{k} | {v.get('display_name')} | {v.get('category')}" for k, v in oi.items()
            if s in k.lower() or s in (v.get("display_name") or "").lower()
            or s in (v.get("category") or "").lower()]
    return f"найдено {len(hits)}:\n" + "\n".join(hits[:80])


@mcp.tool()
async def comfy_models(folder: str = "", search: str = "") -> str:
    """Модели ComfyUI. Без folder - список папок моделей. folder (diffusion_models, vae,
    loras, text_encoders, upscale_models ...) - файлы в ней, search - фильтр по имени.
    Если сервер не запущен - читает общую папку моделей на диске."""
    if await _comfy_up():
        if not folder:
            return json.dumps((await _cget("/models")).json(), ensure_ascii=False)
        files = (await _cget(f"/models/{folder}")).json()
    else:
        if not folder:
            return "сервер не запущен; папки на диске: " + ", ".join(
                sorted(p.name for p in COMFY_MODELS.iterdir() if p.is_dir()))
        base = COMFY_MODELS / folder
        files = [str(p.relative_to(base)).replace("\\", "/") for p in base.rglob("*") if p.is_file()] if base.is_dir() else []
    if search:
        files = [f for f in files if search.lower() in f.lower()]
    return f"{folder}: {len(files)}\n" + "\n".join(files[:300])


@mcp.tool()
async def comfy_log(lines: int = 80, filter: str = "") -> str:
    """Конец журнала ComfyUI: сервера без окна (polyana_mcp/comfyui_headless.log) или
    Comfy Desktop (ComfyUI-Installs/ComfyUI/logs/comfyui.log) - берётся более свежий.
    filter - оставить строки с этим текстом (например 'Error')."""
    cands = [p for p in (COMFY_HEADLESS_LOG, COMFY_DESKTOP_LOG) if p.exists()]
    if not cands:
        return "журналов ComfyUI нет"
    p = max(cands, key=lambda x: x.stat().st_mtime)
    return f"[{p}]\n" + _tail(p, max(1, min(lines, 1000)), filter or None)


@mcp.tool()
async def comfy_download(url: str = "", folder: str = "", filename: str = "") -> str:
    """Скачать модель в общую папку моделей (ComfyUI-Shared/models/<folder>) в фоне.
    ВЫЗЫВАТЬ ТОЛЬКО С СОГЛАСИЯ ПОЛЬЗОВАТЕЛЯ (назвать файл, источник и размер).
    folder - одна папка: diffusion_models, loras, vae, text_encoders, upscale_models ...;
    filename - имя файла (по умолчанию из ссылки). Уже существующий файл не перекачивает.
    Для Hugging Face берёт токен пользователя (HF_TOKEN или ~/.cache/huggingface/token).
    Без url - состояние всех скачиваний этого запуска пульта."""
    if not url:
        return json.dumps(_DL, ensure_ascii=False, indent=1) if _DL else "скачиваний не было"
    if not folder or any(x in folder for x in ("/", "\\", "..")):
        return "укажи folder - одну папку моделей (например loras)"
    name = filename or url.split("?")[0].rstrip("/").split("/")[-1]
    if not name or any(x in name for x in ("/", "\\", "..")):
        return "плохое имя файла"
    dest = COMFY_MODELS / folder / name
    if dest.exists():
        return f"уже есть: {dest} ({round(dest.stat().st_size / 2**20, 1)} МБ)"
    key = str(dest)
    if _DL.get(key, {}).get("статус") == "идёт":
        return "уже качается: " + key
    dest.parent.mkdir(parents=True, exist_ok=True)
    headers = {}
    tok = _hf_token()
    if tok and "huggingface.co" in url:
        headers["Authorization"] = f"Bearer {tok}"
    _DL[key] = {"url": url, "статус": "идёт", "начато": time.strftime("%H:%M:%S")}
    threading.Thread(target=_dl_worker, args=(key, url, dest, headers), daemon=True).start()
    log.info("скачивание начато: %s -> %s", url, dest)
    return f"скачивание началось в фоне: {dest}. Состояние - comfy_download() без аргументов."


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
