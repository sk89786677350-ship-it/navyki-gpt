"""Build a local code-only graph from explicitly selected files."""
import argparse
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ALLOW = {".py", ".js", ".jsx", ".ts", ".tsx", ".cs", ".go", ".rs", ".java", ".php", ".rb", ".cpp", ".c", ".h", ".swift", ".kt", ".css", ".html", ".ps1"}
DENY = re.compile(r"(^[.]|secret|credential|token|password|passwd|private[_-]?key|config|settings|node_modules|^venv$|^vendor$|^dist$|^build$|^graphify-out$)", re.I)

def plain(path):
    for p in (path, *path.parents):
        s = p.lstat()
        if p.is_symlink() or getattr(s, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Linked or redirected path: {p}")

def build():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path, help="New local JSON file")
    ap.add_argument("files", nargs="+", type=Path, help="Explicit paths relative to project")
    a = ap.parse_args()
    root = Path(os.path.abspath(a.project))
    out = Path(os.path.abspath(a.output))
    if root.parent == root or str(root).startswith("\\\\") or str(out).startswith("\\\\"):
        raise ValueError("Use a local project folder, not a drive root or network share")
    plain(root)
    plain(out.parent)
    if not root.is_dir() or out.suffix.lower() != ".json" or out.exists():
        raise ValueError("Project must exist and output must be a new .json file")
    if not 1 <= len(a.files) <= 60 or len(set(a.files)) != len(a.files):
        raise ValueError("Select 1 to 60 distinct source files")
    selected = []
    for item in a.files:
        if not item.parts or item.anchor or any(x == ".." or DENY.search(x) for x in item.parts) or item.suffix.lower() not in ALLOW:
            raise ValueError(f"Unsupported or protected input: {item}")
        src = root / item
        plain(src)
        if not src.is_file() or src.stat().st_size > 2 * 1024**2:
            raise ValueError(f"Not a regular source file under 2 MiB: {item}")
        selected.append((item, src))
    for key in tuple(os.environ):
        if key.startswith("GRAPHIFY_") or any(w in key.upper() for w in ("TOKEN", "KEY", "SECRET", "PASSWORD", "CREDENTIAL", "API_BASE", "OLLAMA")):
            os.environ.pop(key, None)
    os.environ.update(GRAPHIFY_BACKEND="none", GRAPHIFY_QUERY_LOG_DISABLE="1")
    def guard(event, args):
        if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.startfile", "os.posix_spawn"}:
            raise PermissionError("Network or child process blocked: " + event)
    sys.addaudithook(guard)
    ep = next(e for e in distribution("graphifyy").entry_points if e.group == "console_scripts" and e.name == "graphify")
    previous = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="graphify-code-") as folder:
        stage = Path(folder)
        for item, src in selected:
            dst = stage / item
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
        try:
            os.chdir(stage)
            sys.argv = ["graphify", "extract", str(stage), "--code-only", "--max-workers", "1"]
            try:
                rc = ep.load()()
            except SystemExit as exc:
                rc = exc.code
            if rc not in (None, 0):
                raise RuntimeError(f"Graphify exited with {rc}")
            graph = json.loads((stage / "graphify-out" / "graph.json").read_text(encoding="utf-8"))
        finally:
            os.chdir(previous)
        raw = json.dumps(graph, ensure_ascii=False).replace(str(stage).replace("\\", "\\\\") + "\\\\", "").replace(stage.as_posix() + "/", "")
        with out.open("x", encoding="utf-8") as f:
            f.write(raw + "\n")
    print(out)
    return 0

if __name__ == "__main__":
    try:
        sys.exit(build())
    except (OSError, ValueError, RuntimeError) as e:
        sys.exit(str(e))
