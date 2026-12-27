"""One-off controlled Sail task. No implicit paid runs, no automatic integration."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess as sp
import sys
import time

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[2]/"tools/dsh"
sys.path[:0] = [str(HERE.parents[1]/"creatures01"), str(TOOLS)]
from forge.io_core import read, require, sha, write
from meter import rate
from meter_core import Meter, cost_nano

ALLOWED = {"wicker.py": 10000, "examples.json": 24000}
OUTPUT = Path("C:/Polyana/_work/Ustye/Workshop02/auto")
FRESH = Path("C:/DSHJobs")
HIDDEN = getattr(sp, "CREATE_NO_WINDOW", 0)
ATTEMPTS, LIMIT = 3, 840


def snapshot(worker):
    require(worker.resolve() == worker.absolute(), "linked worker")
    files = {}
    for p in worker.rglob("*"):
        st = p.lstat()
        require(not (getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
                and p.resolve() == p.absolute() and not p.is_symlink(), "linked path")
        rel = p.relative_to(worker).as_posix()
        if p.is_file():
            require(st.st_nlink == 1 and st.st_size <= ALLOWED.get(rel, 4_000_000), "extra link or oversize")
            files[rel] = sha(p)
        else:
            require(p.is_dir(), "unexpected path")
            files[rel] = "dir"
    return files


def prepare():
    args = ["pwsh", "-NoProfile", "-File", TOOLS/"prepare-worker.ps1", "-NewJob",
            "-TaskName", "Мастерская снаряжения 02 · плетение по контуру"]
    raw = sp.check_output(args, cwd=TOOLS.parents[2], timeout=60, creationflags=HIDDEN).decode("utf8")
    require("registration failed" not in raw, "meter registration failed")
    worker = Path(raw.strip().splitlines()[-1])
    require(worker.parent == FRESH and re.fullmatch("job-[a-f0-9]{32}", worker.name), "worker path")
    require((worker/"AGENTS.md").is_file() and (worker/"DEEPSEEK_MEMORY.md").is_file(), "profile")
    return worker


def launch(folder, worker, turn, session, prompt, remaining):
    cli = Path(os.environ["LOCALAPPDATA"])/"Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd"
    patch = folder/"sail.yml"
    require(all(c not in str(cli)+str(patch) for c in '%!&|^"\r\n'), "shell path")
    require(not session or re.fullmatch("session-[a-f0-9-]+", session), "session")
    require(patch.is_file() and sha(patch) == sha(TOOLS/"sail.yml"), "profile drift")
    cmd = f'call "{cli}" headless --patch "{patch}" --json --permission-mode workspace-write --approval-policy never'
    if session:
        cmd += " --session-id " + session
    env = {k:v for k,v in os.environ.items() if not re.search("KEY|TOKEN|PASSWORD|SECRET|SESSION|CODEX_THREAD", k, re.I)}
    log = folder/f"turn{turn}.jsonl"
    with log.open("xb") as out, log.with_suffix(".err").open("xb") as err:
        proc = sp.Popen(cmd+" -", shell=True, cwd=worker, stdin=sp.PIPE, stdout=out, stderr=err,
                        env=env, creationflags=HIDDEN)
        try:
            proc.communicate(prompt.encode("utf-8"), timeout=min(560, remaining))
        except sp.TimeoutExpired:
            sp.run(["taskkill","/PID",str(proc.pid),"/T","/F"], capture_output=True, creationflags=HIDDEN)
            raise RuntimeError("Harness timeout, inspect local session before any new work")
    require(proc.returncode == 0, f"Harness exit {proc.returncode}, inspect local log")
    events = [json.loads(line) for line in log.read_text("utf8").splitlines() if line.strip()]
    require(bool(events), "no events")
    m = Meter()
    for e in events:
        m.feed(e)
    u = m.finish()
    u["nano_usd"] = cost_nano(u, rate("Sail", time.time()*1000))
    write(folder/f"usage{turn}.json", u)
    require(events[-1].get("type") == "final" and u["status"] == "completed", "incomplete Harness turn")
    sid = events[-1]["sessionId"]
    require(re.fullmatch("session-[a-f0-9-]+", sid) and (not session or sid == session), "session mismatch")
    return sid, u


def evaluate(folder, worker, before, turn):
    after = snapshot(worker)
    require({k:v for k,v in after.items() if k not in ALLOWED} == before, "change outside allowed outputs")
    if not set(ALLOWED).issubset(after):
        return False, "Missing " + str(sorted(set(ALLOWED)-set(after)))
    review = folder/f"review{turn}"
    review.mkdir()
    for name in ALLOWED:
        shutil.copyfile(worker/name, review/name)
        require(sha(review/name) == after[name], "concurrent edit")
    for mode in ("quick", "full"):
        cmd = [sys.executable, "-I", "-B", "-X", "utf8", HERE/"judge.py", review]
        if mode == "quick":
            cmd.append("--quick")
        result = sp.run(cmd, capture_output=True, timeout=16, cwd=review, creationflags=HIDDEN)
        (review/(mode+".log")).write_bytes(result.stdout + result.stderr)
        if result.returncode:
            # Only synthetic diagnostics. Never forward a traceback or local path.
            msg = result.stdout.decode("utf8", "replace").strip().splitlines()
            require(msg and msg[0].startswith(("ValueError ", "SyntaxError ", "TypeError ")),
                    "unclassified judge error, stop before another paid turn")
            safe = msg[0][:260]
            return False, safe
    return True, json.loads(result.stdout)


def loop(folder, worker, invoke, limit=LIMIT):
    before = snapshot(worker)
    require(not set(before).intersection(ALLOWED), "not a new job")
    start = time.monotonic()
    prompt, session = (HERE/"task.txt").read_text("utf-8"), None
    usage = []
    last_error = None
    for i in range(1, ATTEMPTS+1):
        left = limit-(time.monotonic()-start)
        require(left > 35, "cycle time limit")
        session, u = invoke(folder, worker, i, session, prompt, left-33)
        usage.append(u)
        ok, result = evaluate(folder, worker, before, i)
        summary = dict(attempts=i, seconds=round(time.monotonic()-start,2), review=ok, tests=result,
                       usage=usage, total_nano_usd=sum(r["nano_usd"] for r in usage))
        write(folder/"summary.json", summary)
        if ok:
            return summary
        require(result != last_error or result.startswith("Missing "), "same failure twice, manual review")
        last_error = result
        require(not u["partial"] and summary["total_nano_usd"] <= 50_000_000, "stop corrections, usage incomplete or high")
        prompt = ("Same assignment and permissions. Correct only wicker.py and examples.json. "
                  "Local runner feedback follows. Stop after writing.\n"+result)
    raise RuntimeError("attempt limit")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("key", type=str)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    require(re.fullmatch("[a-z][a-z0-9-]{2,36}", args.key), "job key")
    job = OUTPUT/args.key
    if job.exists():
        print(read(job/"summary.json") if (job/"summary.json").exists() else "reserved or interrupted")
        require(not args.run, "job already reserved, inspect local status")
        return
    if not args.run:
        print("No call. Fresh key. Harness and credentials not tested.")
        return
    # Validate the local runner on the accepted package *before* any new paid job.
    probe=sp.run([sys.executable,"-I","-B","-X","utf8",HERE/"judge.py",HERE.parent],
                 cwd=HERE,capture_output=True,timeout=16,creationflags=HIDDEN)
    require(probe.returncode==0, "judge self-test failed before paid call")
    job.mkdir(parents=True)
    job = job.resolve()
    shutil.copyfile(TOOLS/"sail.yml", job/"sail.yml")
    worker = prepare()
    write(job/"local.json", {"worker":str(worker), "start":datetime.datetime.now().isoformat(),
                            "spec":sha(HERE/"task.txt")})
    print(json.dumps(loop(job, worker, launch)))


if __name__ == "__main__":
    main()
