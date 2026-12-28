"""Check fresh CLI input in the Seneschal design tree without printing the prompt."""
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
USTYE = Path("polyana/ustye")
LIMIT = 32 * 1024  # Local project-file budget on the tested CLI.
STARTS = (Path("."), Path("polyana"), Path("polyana/tools"), USTYE, USTYE / "manager01")


def check_text(items, expected):
    """Compare only the project section, never the home instructions or the user request."""
    blocks = []
    for item in items:
        if item.get("type") == "message" and item.get("role") == "user":
            for entry in item.get("content", []):
                text = entry.get("text", "").replace("\r\n", "\n")
                blocks.extend(re.findall(r"--- project-doc ---\n(.*?)\n</INSTRUCTIONS>", text, re.S))
    if len(blocks) != 1:
        raise ValueError("expected one project section in CLI output")
    # CLI may insert extra blank lines between files. Match every other character.
    pattern = r"\n+".join(re.escape(doc.strip()) for doc in expected)
    if not re.fullmatch(pattern, blocks[0].strip()):
        raise ValueError("project text differs from complete files in expected order")


def check_start(start):
    paths = [ROOT / "AGENTS.md"]
    if start.is_relative_to(USTYE):
        paths.append(ROOT / USTYE / "AGENTS.md")
    raw = [path.read_bytes() for path in paths]
    docs = [data.decode("utf-8").replace("\r\n", "\n") for data in raw]
    if not all(doc.strip() for doc in docs):
        raise ValueError("empty instruction")
    size = sum(map(len, raw))
    if size >= LIMIT:
        raise ValueError(f"{size} bytes, no reserve within {LIMIT}")
    proc = subprocess.run(["codex", "debug", "prompt-input"], cwd=ROOT / start,
                          capture_output=True, timeout=60, check=True)
    check_text(json.loads(proc.stdout), docs)
    print(f"{start.as_posix()}  files={len(paths)}  bytes={size}  reserve={LIMIT-size}  full", flush=True)


if __name__ == "__main__":
    for start in STARTS:
        try:
            check_start(start)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            sys.exit(f"{start.as_posix()}  FAIL  {error}")
