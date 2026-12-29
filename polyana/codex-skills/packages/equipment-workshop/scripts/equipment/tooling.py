"""Locate the trusted project resolver, or its copy in a portable workshop archive."""
import importlib.util
from functools import lru_cache

from .catalog import project
from .common import HERE, read, require


def directory(repo=None):
    bundled = HERE.parent / "versions"
    if (bundled / "tool_paths.py").is_file():
        return bundled
    if repo is None:
        # Prefer the source tree of the builder over another checkout in the working directory.
        for parent in HERE.parents:
            if parent.name == "polyana" and (parent / "ustye/manager01/versions").is_dir():
                return parent / "ustye/manager01/versions"
    return project(repo) / "polyana/ustye/manager01/versions"


@lru_cache(maxsize=1)
def load(folder):
    spec = importlib.util.spec_from_file_location("ustye_tool_paths", folder / "tool_paths.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def select(role="current", *, repo=None, override=None, passport=None):
    folder = directory(repo)
    if (folder == HERE.parent / "versions" and (HERE.parent / "run").is_dir()
            and passport is None and override is None):
        passport = HERE.parent / "run/tool.json"
    pin = read(passport) if passport is not None else None
    require(passport is None or isinstance(pin, dict), "invalid tool passport")
    return load(folder).resolve("Sculta", role=role, override=override, passport=pin)
