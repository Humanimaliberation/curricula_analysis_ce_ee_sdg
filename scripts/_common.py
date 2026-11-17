"""
Shared helpers for the module_fhswf pipeline scripts (scripts/NN_*.py).

Not a pipeline step itself - imported by the numbered scripts for a consistent
-i/--input handling, path defaults that work regardless of the caller's current
working directory, the shared run_info.json manifest writer used by run.py, and
the request/response handling shared by 02_process.py and 02_batch.py.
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


# ---------------------------------------------------------------------------
# LLM step: shared by 02_process.py (synchronous) and 02_batch.py (Batch API)
#
# Both scripts build the request and handle the response with exactly these
# functions, so a chunk gets the same prompt and the same validation either
# way, and both write the same 'out_<tag>_<model>_<filename>' files that
# 03_postprocess.py expects.
# ---------------------------------------------------------------------------

BATCH_DIR_NAME = "_batches"  # subfolder of a 02 output dir holding 02_batch.py manifests


def llm_output_paths(filename, output_dir, tag, model, save_raw):
    """Returns (output dir, parsed result path, raw response path or None) for one chunk file."""
    fp_dir_out = Path(output_dir).resolve()
    fp_out = fp_dir_out / f"out_{tag}_{model}_{filename}"
    fp_raw_out = None
    if save_raw:
        fp_raw_out = fp_dir_out / "_raw" / f"out_{tag}_{model}_{filename.replace('.json', '_raw.json')}"
    return fp_dir_out, fp_out, fp_raw_out


def llm_output_exists(filename, output_dir, tag, model, save_raw, overwrite) -> bool:
    """True if the chunk is skipped because its (raw) output already exists and --overwrite is not set."""
    if overwrite:
        return False
    _, fp_out, fp_raw_out = llm_output_paths(filename, output_dir, tag, model, save_raw)
    return long_path(fp_out).exists() or (fp_raw_out is not None and long_path(fp_raw_out).exists())


def build_llm_request(fp_in, systemprompt):
    """
    Reads one module-chunk JSON file and builds the chat messages for it.

    Returns (messages, expected_count). The user message embeds the chunk file
    as raw text, so the model sees exactly what 01_preprocess.py wrote.
    """
    filename = Path(fp_in).name
    module_text = long_path(fp_in).read_text(encoding="utf-8")  # read module JSON file as raw text
    input_modules = json.loads(module_text)
    if not isinstance(input_modules, list):
        raise ValueError(f"Input file must contain a JSON array of modules: {filename}")

    expected_count = len(input_modules)
    module_names = [m.get("modulbezeichnung", "<ohne modulbezeichnung>") for m in input_modules]

    message = (
        "Bitte analysiere die Module aus der folgenden Modulliste.\n"
        f"Die Antwort muss exakt {expected_count} Einträge enthalten (genau ein Eintrag pro Modul, gleiche Reihenfolge).\n"
        f"Modulnamen im Chunk: {module_names}\n\n"
        f"Modulliste:\n{module_text}"
    )
    messages = [
        {"role": "system", "content": systemprompt},
        {"role": "user", "content": message},
    ]
    return messages, expected_count


def save_llm_result(raw, expected_count, filename, fp_out, fp_raw_out=None) -> list:
    """
    Saves one model response: the raw text first (if fp_raw_out is given, kept
    even when parsing fails, for debugging), then the parsed and validated
    module list as 'out_...' file. Raises ValueError if the response is not
    a JSON array (or an object with key 'modules') with expected_count entries.
    Returns the parsed module list.
    """
    long_path(Path(fp_out).parent).mkdir(parents=True, exist_ok=True)
    if fp_raw_out is not None:
        long_path(Path(fp_raw_out).parent).mkdir(parents=True, exist_ok=True)
        # Save model text as-is for easier debugging (no extra JSON escaping).
        long_path(fp_raw_out).write_text(raw, encoding="utf-8")

    parsed = json.loads(raw)
    if isinstance(parsed, dict) and isinstance(parsed.get("modules"), list):
        parsed_modules = parsed["modules"]
    elif isinstance(parsed, list):
        parsed_modules = parsed
    else:
        raise ValueError(
            "Model output is not a JSON array. "
            "Expected either a root array or an object with key 'modules' containing an array."
        )

    if len(parsed_modules) != expected_count:
        raise ValueError(
            f"Incomplete output in {filename}: expected {expected_count} modules, got {len(parsed_modules)}. "
            "Inspect raw output for truncation or prompt non-compliance "
            "(rerun with --save-raw to keep the raw response for inspection)."
        )

    long_path(fp_out).write_text(json.dumps(parsed_modules, indent=4, ensure_ascii=False), encoding="utf-8")
    return parsed_modules


def pending_batch_files(output_dir, tag=None, model=None) -> set:
    """
    Chunk filenames that 02_batch.py has submitted to the Batch API for this
    output dir but not yet collected (read from <output_dir>/_batches/batch_*.json),
    optionally only for batches of the given tag and/or model.
    Used by 02_batch.py to avoid paying twice for the same chunk and by run.py
    to decide whether steps 3/4 can run yet.
    """
    pending = set()
    dir_batches = Path(output_dir) / BATCH_DIR_NAME
    if not long_path(dir_batches).is_dir():
        return pending
    for fp in sorted(long_path(dir_batches).glob("batch_*.json")):
        try:
            manifest = json.loads(fp.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if (tag is not None and manifest.get("tag") != tag) or (model is not None and manifest.get("model") != model):
            continue
        for part in manifest.get("parts", []):
            # A part counts as pending until 'collect' has processed it, or if it
            # was never accepted by the API (no batch_id: submit failed half-way).
            if part.get("batch_id") and not part.get("collected"):
                pending.update(manifest["requests"][cid]["file"] for cid in part.get("custom_ids", []))
    return pending
