"""
Shared helpers for the module_fhswf pipeline scripts (scripts/NN_*.py).

Not a pipeline step itself - imported by the numbered scripts for a consistent
-i/--input handling, path defaults that work regardless of the caller's current
working directory, and the shared run_info.json manifest writer used by run.py.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

# scripts/_common.py -> scripts/ -> repo root
REPO_ROOT = Path(__file__).resolve().parent.parent

MODULES_DIR = REPO_ROOT / "modules"
PROMPTS_DIR = REPO_ROOT / "prompts"


def collect_input_paths(inputs, pattern="*.json"):
    """
    Expands the paths given to -i/--input (or -d/--data) into a flat,
    de-duplicated list of files, preserving the given order.

    Each entry in `inputs` may be a file or a directory:
    - A file is always included as-is, regardless of `pattern`.
    - A directory contributes its own matches for `pattern`, sorted by name.

    Raises FileNotFoundError if a given path does not exist, so a typo in
    a filename fails loudly instead of silently processing fewer files.
    """
    resolved = []
    seen = set()

    def _add(fp: Path):
        key = fp.resolve()
        if key not in seen:
            seen.add(key)
            resolved.append(fp)

    for raw in inputs:
        p = Path(raw)
        if p.is_file():
            _add(p)
        elif p.is_dir():
            # Sort by filename string, not by Path comparison: PureWindowsPath
            # compares case-insensitively while PurePosixPath is case-sensitive,
            # so plain `sorted(p.glob(pattern))` silently reorders files (e.g.
            # "cid_..." vs "Modulhandbuch ...") depending on the OS. Sorting by
            # name as a str gives the same, platform-independent order everywhere.
            for match in sorted(p.glob(pattern), key=lambda fp: fp.name):
                _add(match)
        else:
            raise FileNotFoundError(f"Input path not found: {p}")

    return resolved


_PROMPT_PREFIX_RE = re.compile(r"^prompt_(.+)$", re.IGNORECASE)


def derive_prompt_id(prompt_path) -> str:
    """
    Derives a short label from a prompt filename, e.g.
    'prompt_ce_v0_9.md' -> 'ce_v0_9'. Used by run.py as the default
    --prompt-tag (forwarded as 02_process.py's --tag) and as the
    02_llm_output/<tag>/ subfolder name, when --prompt-tag isn't given
    explicitly.

    If the filename doesn't follow the 'prompt_<id>.md' convention (e.g. a
    typo like 'pormt_ce_v0_10.md'), falls back to the full filename
    including its extension, so the mismatch stays visible instead of
    silently producing a confusing or empty tag.
    """
    p = Path(prompt_path)
    match = _PROMPT_PREFIX_RE.match(p.stem)
    if match:
        return match.group(1)
    return p.name


def long_path(path) -> Path:
    r"""
    Returns a Windows "extended-length" path (`\\?\...` prefix) for use in
    filesystem calls (open/read_text/write_text/mkdir/exists), so the legacy
    260-character MAX_PATH limit doesn't apply - even if the OS-level opt-in
    (registry `LongPathsEnabled`) isn't set on the machine. Chunk/output
    filenames in this pipeline are built from module list names and can get
    long enough (base folder + "out_<tag>_<model>_" prefix + original name)
    to cross that limit, which Windows then reports as a generic
    FileNotFoundError - for the *output* path, even while writing/reading it,
    which is easy to mistake for a sync or permissions problem.

    No-op on non-Windows platforms. `path` must already be absolute (or
    resolvable); relative paths and the bare 260-char check don't interact
    with `\\?\` - Windows resolves relative paths to absolute ones internally
    before ever checking the length, so passing a relative path here wouldn't
    help and `.resolve()`/`os.path.abspath()` don't add the prefix on their own.

    Only use the result for I/O calls - for anything shown to the user
    (print/logging/run_info.json), keep using the original, unprefixed Path,
    since `\\?\` paths print as the raw, hard-to-read form.
    """
    if os.name != "nt":
        return Path(path)
    p = Path(path).resolve()
    s = str(p)
    if s.startswith("\\\\?\\"):
        return p
    if s.startswith("\\\\"):  # UNC-Pfad (Netzlaufwerk), z.B. \\server\share\...
        return Path("\\\\?\\UNC\\" + s.lstrip("\\"))
    return Path("\\\\?\\" + s)


def write_run_info(output_dir, info: dict) -> Path:
    """Writes/overwrites the run_info.json manifest at the root of a run's output directory."""
    fp = Path(output_dir) / "run_info.json"
    long_path(fp).parent.mkdir(parents=True, exist_ok=True)
    long_path(fp).write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return fp
