"""Repeat the experiment from a clean directory, without modifying a source checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
REV = "c3b7430d145ebedb7248e0b92a86780d14c8c211"
TEST = "Coordination.test_old_proof_cannot_be_submitted_under_a_new_run"


def check(ok, *msg):
    if not ok:
        raise RuntimeError(msg)


def stage_verify(source, archive, dst):
    expected = json.loads((HERE/"results/verify-files.json").read_text(encoding="utf-8"))
    prefix = "blood-"+REV+"/pkg/verify/"
    if archive:
        with tarfile.open(archive, "r:gz") as tar:
            for entry in tar:
                if not entry.name.startswith(prefix):
                    continue
                rel = entry.name[len(prefix):]
                if rel in expected and entry.isfile():
                    path = dst/rel
                    check(path.resolve().is_relative_to(dst), "unexpected path")
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as out:
                        shutil.copyfileobj(tar.extractfile(entry), out)
    else:
        for rel in expected:
            path = dst/rel
            check(path.resolve().is_relative_to(dst), "unexpected path")
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source/rel, path)
    for rel, digest in expected.items():
        check(hashlib.sha256((dst/rel).read_bytes()).hexdigest() == digest, "verify dependency", rel)
    print("verified pkg/verify", len(expected), "files")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manager", type=Path, default=HERE.parent.parent/"ustye/manager01")
    dep = parser.add_mutually_exclusive_group()
    dep.add_argument("--verify", type=Path, default=HERE/"blood/verify")
    dep.add_argument("--archive", type=Path, help="official source tar.gz pinned to c3b7430d")
    parser.add_argument("--run", type=Path, required=True, help="new directory outside the sources")
    parser.add_argument("--bench", action="store_true", help="repeat Windows launch benchmark")
    opts = parser.parse_args()
    manager = opts.manager.resolve(strict=True)
    check(manager.name == "manager01" and (manager/"coordination/test_relay.py").is_file(), "wrong manager")
    base = opts.run.resolve()
    check(not base.exists() and not base.is_relative_to(manager), "choose a fresh run directory")
    root = base/"blood"
    root.mkdir(parents=True)
    (base/"python").mkdir()
    (base/"tmp").mkdir()
    for rel in ["blood/app/main.blood","blood/app/package.blood","blood/workspace.blood",
                "python/verify.py","python/compare.py","rerun.py"]:
        (base/rel).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(HERE/rel, base/rel)
    stage_verify(opts.verify,opts.archive,root/"verify")
    env = dict(os.environ, BLOOD_CACHE_DIR=str(base/"compiler-cache"), BLOOD_NO_VERDICT_CACHE="1",
               TEMP=str(base/"tmp"), TMP=str(base/"tmp"))
    py = [sys.executable, "-I", "-B", "-X", "utf8"]
    blood = shutil.which("blood")
    check(blood, "put Blood 0.0.28 on PATH")
    def run(argv, cwd=base, test=False):
        result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=300)
        out = result.stdout.decode("utf-8").replace("\r\n","\n")
        err = result.stderr.decode("utf-8").replace("\r\n","\n")
        check(result.returncode == 0 and (not err.strip() or test), result.returncode, out[-400:],err[-700:])
        if test:
            check("Ran 1 test" in err and err.strip().endswith("OK"),err)
        return out
    version = run([blood,"--version"]).strip()
    check(version.startswith("blood 0.0.28 "),version)
    print(version)
    run(py+[manager/"coordination/test_relay.py",TEST], test=True)
    print(TEST, "OK")
    for name in ("verify","compare"):
        data = run(py+[base/"python"/(name+".py")], cwd=manager.parent)
        check(data.endswith("PASS\n"),name)
        filename = "output.txt" if name == "verify" else "comparison.txt"
        (base/"python"/filename).write_text(data,encoding="utf-8",newline="\n")
    data = run([blood,"run","app.main"], cwd=root)
    check(data.endswith("PASS\n"),"no Blood PASS")
    (root/"output.txt").write_text(data,encoding="utf-8",newline="\n")
    tests = run([blood,"test","app"], cwd=root)
    check("executed=2 passed=2 failed=0 skipped=0 refused=0" in tests,tests)
    lint = run([blood,"lint","app"], cwd=root)
    check("0 lint findings" in lint,lint)
    (root/"tests.txt").write_text(tests+lint, encoding="utf-8",newline="\n")
    print(tests+lint,end="")
    check_out = run(py+[HERE/"audit.py",manager,base/"python/output.txt",root/"output.txt","--out",base/"audit"])
    print(check_out,end="")
    check((base/"audit/relay.edges").read_text() == (HERE/"results/relay.edges").read_text(), "baseline drift")
    if opts.bench:
        print(run(py+["rerun.py","--run",base/"bench"]),end="")
    print("PASS")


if __name__ == "__main__":
    main()
