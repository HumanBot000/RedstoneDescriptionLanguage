import hashlib
import subprocess
import sys
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = ("routing/moves.py", "routing/grid.py", "routing/router.py")
# Not compiled, but mypyc builds type checks for what they define into the binary.
DEPENDENCIES = ("cells/cell.py", "models/netlist.py", "models/component.py")
STAMP = ROOT / ".routing.sha1"


def source_hash() -> str:
    # the interpreter is included: a build only works for the Python it was made with
    digest = hashlib.sha1(sys.implementation.cache_tag.encode())
    for name in SOURCES + DEPENDENCIES:
        digest.update((ROOT / name).read_bytes())
    return digest.hexdigest()


def compiled_files() -> list[Path]:
    found = []
    for suffix in EXTENSION_SUFFIXES:
        found += [ROOT / Path(name).with_suffix(suffix) for name in SOURCES]
        found += ROOT.glob(f"*__mypyc{suffix}")  # shared library of the group
    return [path for path in found if path.exists()]


def remove_build() -> None:
    STAMP.unlink(missing_ok=True)
    for path in compiled_files():
        path.unlink(missing_ok=True)


def is_current() -> bool:
    if not STAMP.exists() or STAMP.read_text() != source_hash():
        return False
    built = {path.name.split(".")[0] for path in compiled_files()}
    has_shared_library = any(name.endswith("__mypyc") for name in built)
    return has_shared_library and {Path(name).stem for name in SOURCES} <= built


def prepare(build: bool = True, force: bool = False) -> None:
    """Drop an outdated build and, if `build` is set, make a new one.

    Must run before anything imports the routing modules.
    """
    if not force and is_current():
        return
    remove_build()
    if not build:
        return
    print("Building routing modules with mypyc...", file=sys.stderr, flush=True)
    done = subprocess.run([sys.executable, "-m", "mypyc", *SOURCES],
                          cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        remove_build()
        print(done.stdout + done.stderr, file=sys.stderr)
        print("Build failed, using plain Python.", file=sys.stderr)
        return
    STAMP.write_text(source_hash())