"""Artifact provenance, minimal-change, and patch-application verification.

Reads only this delivery tree (final/) and its sibling checkpoint hashes when
present. Writes only final/patches, final/manifest.json and final/tests/results.
No live bridge state, profile, scheduler, or network is touched.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = ROOT / "clean-base"
PATCH = ROOT / "patches" / "bridge-vision-1.2.1.patch"
MANIFEST = ROOT / "manifest.json"
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)
OVERLAY_DIRS = ("plugin", "bin", "project")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rels(root: Path, dirs=OVERLAY_DIRS) -> set[str]:
    out = set()
    for directory in dirs:
        top = root / directory
        if not top.exists():
            continue
        out.update(p.relative_to(root).as_posix() for p in top.rglob("*") if p.is_file())
    return out


tests: list[dict[str, str]] = []


def record(name: str, status: str, details: str) -> None:
    tests.append({"name": name, "status": status, "details": details[:600]})


# 1. clean-base is the immutable checkpoint source (plus the two real files the
# old manifest omitted). Verify against checkpoint-hashes.json when available.
checkpoint_hashes = ROOT.parent / "checkpoint" / "checkpoint-hashes.json"
try:
    if checkpoint_hashes.exists():
        hashes = json.loads(checkpoint_hashes.read_text(encoding="utf-8"))
        checked = 0
        bad = []
        for key, expected in hashes.items():
            if not key.startswith("source/"):
                continue
            src = key[len("source/"):]
            if not (src.startswith("plugin/") or src.startswith("bin/") or src.startswith("project/")):
                continue
            candidate = BASE / src
            checked += 1
            if not candidate.exists() or digest(candidate) != expected.lower():
                bad.append(src)
        assert checked >= 10, checked
        assert not bad, f"clean-base differs from checkpoint: {bad}"
        record("clean_base_matches_checkpoint_hashes", "passed", f"{checked} checkpoint source hashes match clean-base byte-for-byte")
    else:
        record("clean_base_matches_checkpoint_hashes", "skipped", "sibling checkpoint hashes not present; clean-base self-consistency still checked by patch round-trip")
except Exception as error:  # noqa: BLE001
    record("clean_base_matches_checkpoint_hashes", "failed", str(error))

# 2. Expected minimal delta. Notification and callback machinery must stay byte-identical.
EXPECTED_CHANGED = {
    "plugin/lib/dsh-executor.js",
    "plugin/lib/bridge.js",
    "plugin/lib/fsutil.js",
    "plugin/package.json",
    "bin/dsh-bridge.ps1",
    "project/bridge.ps1",
}
EXPECTED_ADDED = {"plugin/lib/vision.js"}
base_rels, final_rels = rels(BASE), rels(ROOT)
changed = sorted(rel for rel in base_rels & final_rels if (BASE / rel).read_bytes() != (ROOT / rel).read_bytes())
added = sorted(final_rels - base_rels)
removed = sorted(base_rels - final_rels)
try:
    assert changed == sorted(EXPECTED_CHANGED), changed
    assert added == sorted(EXPECTED_ADDED), added
    assert removed == [], removed
    unchanged = sorted(base_rels - set(changed))
    for rel in unchanged:
        assert digest(BASE / rel) == digest(ROOT / rel), rel
    for callback in ("plugin/lib/notifications.js", "plugin/lib/queue-appx.mjs", "plugin/lib/result.js", "plugin/index.js", "plugin/lib/mock-executor.js", "plugin/lib/integrity.js"):
        assert digest(BASE / callback) == digest(ROOT / callback), callback
    record("final_overlay_changes_are_minimal_and_callbacks_unchanged", "passed", f"{len(changed)} changed, {len(added)} added, 0 removed; notifications.js, queue-appx.mjs, result.js, index.js, mock-executor.js, integrity.js byte-identical")
except Exception as error:  # noqa: BLE001
    record("final_overlay_changes_are_minimal_and_callbacks_unchanged", "failed", str(error))

# 3. package.json may only change its version; no dependency/script/permission changes.
try:
    old_pkg = json.loads((BASE / "plugin/package.json").read_text(encoding="utf-8"))
    new_pkg = json.loads((ROOT / "plugin/package.json").read_text(encoding="utf-8"))
    assert new_pkg.get("version") == "1.2.1"
    old_without = {k: v for k, v in old_pkg.items() if k != "version"}
    new_without = {k: v for k, v in new_pkg.items() if k != "version"}
    assert old_without == new_without, "package.json changed beyond version"
    record("package_manifest_only_bumps_version", "passed", "package.json version 1.2.0 -> 1.2.1; no dependencies, scripts, exports, engines or policy fields added")
except Exception as error:  # noqa: BLE001
    record("package_manifest_only_bumps_version", "failed", str(error))

# 4. Generate the unified patch from the clean base.
parts: list[str] = []
try:
    for rel in sorted(set(changed) | set(added)):
        old_path, new_path = BASE / rel, ROOT / rel
        old = old_path.read_bytes().decode("utf-8").splitlines(keepends=True) if old_path.exists() else []
        new = new_path.read_bytes().decode("utf-8").splitlines(keepends=True)
        from_name = "/dev/null" if not old_path.exists() else f"a/{rel}"
        to_name = f"b/{rel}"
        parts.append(f"diff --git a/{rel} b/{rel}\n")
        if not old_path.exists():
            parts.append("new file mode 100644\n")
        parts.extend(difflib.unified_diff(old, new, fromfile=from_name, tofile=to_name, n=3))
    PATCH.parent.mkdir(parents=True, exist_ok=True)
    with PATCH.open("w", encoding="utf-8", newline="") as handle:
        handle.write("".join(parts))
    record("unified_patch_generated", "passed", f"{len(parts)} diff records for {len(set(changed) | set(added))} files; paths are relative to the overlay root")
except Exception as error:  # noqa: BLE001
    record("unified_patch_generated", "failed", str(error))

# 5. Apply the generated patch to a fresh copy of clean-base and compare every overlay byte.
try:
    temp_root = HERE / ".patch-apply-check"
    if temp_root.exists():
        shutil.rmtree(temp_root)
    shutil.copytree(BASE, temp_root)
    git = shutil.which("git")
    if not git:
        raise RuntimeError("git executable unavailable")
    check = subprocess.run([git, "-c", "core.autocrlf=false", "apply", "--check", str(PATCH)], cwd=temp_root, capture_output=True, text=True)
    assert check.returncode == 0, check.stderr.strip()
    apply = subprocess.run([git, "-c", "core.autocrlf=false", "apply", str(PATCH)], cwd=temp_root, capture_output=True, text=True)
    assert apply.returncode == 0, apply.stderr.strip()
    assert rels(temp_root) == final_rels, "file sets differ after applying patch"
    for rel in sorted(final_rels):
        assert digest(temp_root / rel) == digest(ROOT / rel), rel
    record("patch_applies_to_clean_base_byte_for_byte", "passed", f"git apply --check and apply reproduced all {len(final_rels)} overlay files exactly")
except Exception as error:  # noqa: BLE001
    record("patch_applies_to_clean_base_byte_for_byte", "failed", str(error))
finally:
    shutil.rmtree(HERE / ".patch-apply-check", ignore_errors=True)

# 6. Manifest records base and final hashes for unambiguous review.
try:
    manifest = {
        "schema_version": 1,
        "bridge_version": "1.2.1",
        "base_sha256": {rel: digest(BASE / rel) for rel in sorted(base_rels)},
        "overlay_sha256": {rel: digest(ROOT / rel) for rel in sorted(final_rels)},
        "changed": changed,
        "added": added,
        "removed": removed,
        "patch": PATCH.relative_to(ROOT).as_posix(),
        "patch_sha256": digest(PATCH),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    record("manifest_records_base_overlay_and_patch_hashes", "passed", f"manifest.json: {len(manifest['base_sha256'])} base hashes, {len(manifest['overlay_sha256'])} overlay hashes, patch sha256 {manifest['patch_sha256'][:16]}...")
except Exception as error:  # noqa: BLE001
    record("manifest_records_base_overlay_and_patch_hashes", "failed", str(error))

passed = sum(item["status"] == "passed" for item in tests)
failed = sum(item["status"] == "failed" for item in tests)
report = {"total": len(tests), "passed": passed, "failed": failed, "tests": tests}
(RESULTS / "artifact-results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(1 if failed else 0)
