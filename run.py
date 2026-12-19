"""Run once from Windows with Python 3.12. Inputs and log live beside lab/."""
import hashlib
import os
from pathlib import Path
import subprocess as sp
import sys
import tarfile
import time

LAB = Path(__file__).resolve().parent
BASE = LAB.parent
DISTRO = "RattleLab"
IMAGE = "ubuntu-24.04.5-wsl-amd64.wsl"
SHA = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
INPUTS = {
    IMAGE: "bb415d824822c4b878125729af451a5d18fb13d1cf5cbed9a7393ad64ac6039e",
    "rustup-init": "dd881cd289f588cae10e098b675fe77e2dc66cba7246a2ef2381f33a0f363c13",
    "bazelisk-linux-amd64": "37c6c243a5a0d2cb6a16a74012c108c47ae9eb5c0455251881e66e7f393a4ce1",
}
WSL = ["wsl.exe", "-d", DISTRO, "-u", "root", "--cd", "/", "--exec"]


def check_inputs():
    for name, digest in INPUTS.items():
        with (BASE / name).open("rb") as fp:
            if hashlib.file_digest(fp, "sha256").hexdigest() != digest:
                raise ValueError(name)
    git = ["git", "--git-dir", str(BASE / "source.git")]
    if sp.check_output(git + ["rev-parse", "HEAD"]).decode().strip() != SHA:
        raise ValueError("Unexpected revision")
    sp.run(git + ["fsck", "--full", "--no-dangling"], check=True)
    print("Verified installer inputs and source", SHA, flush=True)


def wsl_admin(*args):
    p = sp.run(["wsl.exe", *args], stdout=sp.PIPE, stderr=sp.STDOUT)
    print(p.stdout.decode("utf-16le", errors="replace").strip(), flush=True)
    p.check_returncode()


def main():
    check_inputs()
    if sys.argv[1:] == ["--check"]:
        return
    if sys.argv[1:]:
        raise SystemExit("Expected --check or no arguments")
    if os.name != "nt":
        raise RuntimeError("Windows host required")
    import msvcrt
    with (BASE / "run.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        if not (BASE / "imported.ok").exists():
            if (BASE / "Ubuntu").exists():
                raise RuntimeError("Check existing Ubuntu directory before import")
            wsl_admin("--import", DISTRO, str(BASE / "Ubuntu"), str(BASE / IMAGE), "--version", "2")
            (BASE / "imported.ok").write_text(DISTRO)
        if not (BASE / "isolation.ok").exists():
            sp.run(WSL + ["bash", "-ec", """
                test -f /etc/os-release
                grep -q '^ID=ubuntu$' /etc/os-release
                mkdir -p /opt/inputs
                if test -f /etc/wsl.conf; then cp -n /etc/wsl.conf /etc/wsl.conf.orig; fi
                printf '%s\n' '[automount]' 'enabled=false' '[interop]' 'enabled=false' 'appendWindowsPath=false' > /etc/wsl.conf
            """], check=True)
            wsl_admin("--terminate", DISTRO)
            time.sleep(8)
            (BASE / "isolation.ok").write_text(DISTRO)
        sp.run(WSL + ["bash", "-ec", "test ! -e /mnt/c/Windows && grep -qw avx2 /proc/cpuinfo"], check=True)
        with sp.Popen(WSL + ["tar", "-xf", "-", "-C", "/opt/inputs"], stdin=sp.PIPE) as proc:
            with proc.stdin, tarfile.open(fileobj=proc.stdin, mode="w|") as archive:
                for name in ("source.git", "bazelisk-linux-amd64", "rustup-init"):
                    archive.add(BASE / name, arcname=name)
                archive.add(LAB / "build.sh", arcname="build.sh")
            if proc.wait():
                raise RuntimeError("Failed to stage inputs")
        sp.run(WSL + ["bash", "/opt/inputs/build.sh"], check=True)
        print("RATTLE_LAB_SUCCESS", flush=True)


if __name__ == "__main__":
    main()
