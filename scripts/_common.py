"""
Shared helpers for the module_fhswf pipeline scripts (scripts/NN_*.py).

Not a pipeline step itself - imported by the numbered scripts for a consistent
-i/--input handling, path defaults that work regardless of the caller's current
working directory, the shared run_info.json manifest writer used by run.py, and
the request/response handling shared by 02_process.py and 02_batch.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path

# scripts/_common.py -> scripts/ -> repo root
REPO_ROOT = Path(__file__).resolve().parent.parent

MODULES_DIR = REPO_ROOT / "modules"
PROMPTS_DIR = REPO_ROOT / "prompts"

# Module fields holding person names (module coordinators, lecturers). Never sent to the
# LLM (01_preprocess.py BLACKLIST); 03_postprocess.py --ohne-personen removes them from its
# results, 04_dashboard.py omits them unless --mit-personen is given.
PERSONEN_FELDER = ("modulverantwortung", "lehrende")


def collect_input_paths(inputs, pattern="*.json"):
    """
    Expands the paths given to -i/--input (or -d/--data) into a flat,
    de-duplicated list of files, preserving the given order.

    Each entry in `inputs` may be a file or a directory:
    - A file is always included as-is, regardless of `pattern`.
    - A directory contributes its own matches for `pattern`, sorted by name,
      except names starting with "_": those are pipeline metadata next to the
      data (e.g. _prompts.json), like the subfolders _raw/, _batches/, _merged_chunks/.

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
                if not match.name.startswith("_"):
                    _add(match)
        else:
            raise FileNotFoundError(f"Input path not found: {p}")

    return resolved


# 'prompt_<tag>.<ext>'; the tag must be safe as a folder name on every OS
# (letters, digits, '.', '_', '-'; starting and ending with a letter or digit).
_PROMPT_TAG_RE = re.compile(r"^prompt_([A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)$", re.IGNORECASE)


def derive_prompt_id(prompt_path, fallback=None):
    """
    Derives a short label from a prompt filename, e.g.
    'prompt_ce_v0_9.md' -> 'ce_v0_9'. Used by run.py as the default
    --prompt-tag (forwarded as 02_process.py's --tag) and as the
    02_llm/<tag>/ subfolder name, when --prompt-tag isn't given explicitly.

    If the filename doesn't cleanly follow the 'prompt_<tag>.md' convention
    (e.g. a typo like 'pormt_ce_v0_10.md', or spaces in the tag), returns
    `fallback` instead (default None); run.py then uses the prompt's position
    in --prompt ('1', '2', ...), giving folders 02_llm/1/, 02_llm/2/, ...
    """
    match = _PROMPT_TAG_RE.match(Path(prompt_path).stem)
    return match.group(1) if match else fallback


def long_path(path) -> Path:
    r"""
    Returns a Windows "extended-length" path (`\\?\...` prefix) for use in
    filesystem calls (open/read_text/write_text/mkdir/exists), so the legacy
    260-character MAX_PATH limit doesn't apply - even if the OS-level opt-in
    (registry `LongPathsEnabled`) isn't set on the machine. Chunk/output
    paths in this pipeline are built from module list names and can get
    long enough (deep base folder + run/step/prompt folders + file name)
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
# way, and both write the same result files that 03_postprocess.py expects:
# the result of a chunk carries the chunk's own file name, e.g.
# 02_llm/<prompt-tag>/cid_256_doc_d01_c01of11.json.
#
# Neither the prompt tag nor the model is part of the file names: each prompt
# and model needs its own output directory (run.py: 02_llm/<prompt-tag>/ per
# run). Which prompts and models wrote into a directory is recorded in
# <output>/_prompts.json, so a second one in the same directory is reported
# (see register_prompt()).
# ---------------------------------------------------------------------------

BATCH_DIR_NAME = "_batches"    # subfolder of a 02 output dir holding 02_batch.py manifests
RAW_DIR_NAME = "_raw"          # subfolder of a 02 output dir holding the raw model responses (--save-raw)
PROMPT_LOG_NAME = "_prompts.json"  # file in a 02 output dir recording the prompts/models that wrote into it


def llm_output_paths(filename, output_dir, save_raw):
    """
    Returns (output dir, parsed result path, raw response path or None) for one chunk file:
    <output>/<filename> and <output>/_raw/<filename> (same name as the chunk file).
    """
    fp_dir_out = Path(output_dir).resolve()
    fp_out = fp_dir_out / filename
    fp_raw_out = fp_dir_out / RAW_DIR_NAME / filename if save_raw else None
    return fp_dir_out, fp_out, fp_raw_out


def llm_output_exists(filename, output_dir, save_raw, overwrite) -> bool:
    """True if the chunk is skipped because its (raw) output already exists and --overwrite is not set."""
    if overwrite:
        return False
    _, fp_out, fp_raw_out = llm_output_paths(filename, output_dir, save_raw)
    return long_path(fp_out).exists() or (fp_raw_out is not None and long_path(fp_raw_out).exists())


def read_prompt_file(prompt_file) -> str:
    """
    Reads a prompt file exactly as sent to the LLM (02_process.py and 02_batch.py alike):
    UTF-8, line endings unchanged, so prompt_sha256() of the text equals the SHA-256 of
    the file (e.g. `sha256sum` / PowerShell `Get-FileHash`).
    """
    return long_path(prompt_file).read_bytes().decode("utf-8")


def prompt_sha256(prompt_text) -> str:
    return hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()


def register_prompt(output_dir, tag, prompt_file, prompt_text, model, write=True) -> list:
    """
    Records in <output>/_prompts.json which prompt (tag, file, SHA-256, full text as
    sent) and which model write into output_dir, and returns warnings if other prompts,
    other models or an earlier version of this prompt already did. Result files
    carry neither the prompt tag nor the model, so such results can't be told apart:
    existing results are skipped as done and 03_postprocess.py would merge them as
    one stage. With write=False the directory is only checked, nothing is written.
    The stored text lets 03/04 show the prompt that was actually used, even if the
    prompt file is edited later.
    """
    fp_log = Path(output_dir) / PROMPT_LOG_NAME
    sha = prompt_sha256(prompt_text)
    try:
        log = json.loads(long_path(fp_log).read_text(encoding="utf-8"))
        entries = log.get("prompts", []) if isinstance(log, dict) else []
    except (OSError, ValueError):
        entries = []

    consequence = ("File names carry neither prompt tag nor model: existing results count as done, "
                   "and 03_postprocess.py can't tell them apart.")
    warnings = []
    other_tags = sorted({str(e.get("tag")) for e in entries if e.get("tag") != tag})
    if other_tags:
        warnings.append(
            f"{output_dir} already contains results of other prompt(s) {other_tags} (see {PROMPT_LOG_NAME}). "
            f"{consequence} Use a separate -o/--output per prompt."
        )
    other_models = sorted({str(e.get("model")) for e in entries if e.get("model") != model})
    if other_models:
        warnings.append(
            f"{output_dir} already contains results of other model(s) {other_models} (see {PROMPT_LOG_NAME}), "
            f"now: '{model}'. {consequence} Use a separate -o/--output (run.py: a new --run-tag) per model."
        )
    if any(e.get("tag") == tag and e.get("prompt_sha256") != sha for e in entries):
        warnings.append(
            f"Prompt '{tag}' ({prompt_file}) has changed since earlier results in {output_dir} were created. "
            "Existing results are kept and skipped; use --overwrite or a new output directory "
            "to evaluate all chunks with the current version."
        )

    if write:
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        entry = next((e for e in entries if e.get("tag") == tag and e.get("prompt_sha256") == sha
                      and e.get("model") == model), None)
        if entry is None:
            entry = {"tag": tag, "model": model, "prompt_file": str(Path(prompt_file).resolve()),
                     "prompt_sha256": sha, "first_used": now}
            entries.append(entry)
        entry["last_used"] = now
        entry["prompt_text"] = prompt_text
        long_path(fp_log.parent).mkdir(parents=True, exist_ok=True)
        long_path(fp_log).write_text(json.dumps({"prompts": entries}, ensure_ascii=False, indent=2), encoding="utf-8")
    return warnings


def load_prompt_log(directory) -> tuple:
    """
    Reads <directory>/_prompts.json (written by 02 via register_prompt(), collected by
    03_postprocess.py) and returns (entries, warnings). Entries without stored text
    (written before the text was recorded) get it from their prompt_file, but only if
    the file still has the recorded SHA-256; otherwise prompt_text stays None.
    """
    fp_log = Path(directory) / PROMPT_LOG_NAME
    if not long_path(fp_log).is_file():
        return [], []
    try:
        log = json.loads(long_path(fp_log).read_text(encoding="utf-8"))
        entries = [e for e in (log.get("prompts", []) if isinstance(log, dict) else []) if isinstance(e, dict)]
    except (OSError, ValueError) as exc:
        return [], [f"{fp_log} unreadable ({exc})"]

    warnings = []
    for e in entries:
        if e.get("prompt_text"):
            continue
        try:
            text = read_prompt_file(e.get("prompt_file") or "")
        except (OSError, ValueError):
            text = None
        if text is not None and prompt_sha256(text) == e.get("prompt_sha256"):
            e["prompt_text"] = text
        else:
            e["prompt_text"] = None
            warnings.append(f"{fp_log}: text of prompt '{e.get('tag')}' not recorded, and "
                            f"{e.get('prompt_file')} is missing or has changed since (SHA-256 differs)")
    return entries, warnings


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


def chunk_keys(fp_in) -> list:
    """
    Kennungen der Module eines Chunks in Eingabereihenfolge: Liste von
    {"modul_id": ..., "modulbezeichnung": ...}. Chunks ohne `modul_id` (vor dem
    19.11.2026 erzeugt) liefern modul_id None; dann wird nur nach Position zugeordnet.
    """
    input_modules = json.loads(long_path(fp_in).read_text(encoding="utf-8"))
    return [{"modul_id": m.get("modul_id"), "modulbezeichnung": m.get("modulbezeichnung")}
            for m in input_modules if isinstance(m, dict)]


def order_by_modul_id(parsed_modules, expected_keys) -> tuple:
    """
    Ordnet die Modellausgabe den Eingabemodulen über `modul_id` zu und bringt sie in die
    Reihenfolge der Eingabe. Ergebnisse ohne oder mit unbekannter Kennung füllen die übrigen
    Positionen der Reihe nach (Rückfall auf die Position, mit Titelprüfung). Jedes Ergebnis
    trägt danach die erwartete `modul_id` als erstes Feld.

    Rückgabe: (geordnete Liste, Hinweise als Liste von Texten). Ohne Kennungen in der
    Eingabe bleibt die Liste unverändert.
    """
    if not expected_keys or not any(k.get("modul_id") for k in expected_keys):
        return parsed_modules, []

    warteschlange = defaultdict(deque)
    for i, r in enumerate(parsed_modules):
        warteschlange[r.get("modul_id") if isinstance(r, dict) else None].append(i)

    zuordnung = [None] * len(expected_keys)
    for pos, k in enumerate(expected_keys):
        q = warteschlange.get(k.get("modul_id"))
        if k.get("modul_id") and q:
            zuordnung[pos] = q.popleft()
    vergeben = {i for i in zuordnung if i is not None}
    rest = deque(i for i in range(len(parsed_modules)) if i not in vergeben)

    hinweise, ohne_id, fremde_ids = [], 0, []
    for pos, k in enumerate(expected_keys):
        if zuordnung[pos] is not None or not rest:
            continue
        i = rest.popleft()
        zuordnung[pos] = i
        r = parsed_modules[i] if isinstance(parsed_modules[i], dict) else {}
        if r.get("modul_id"):
            fremde_ids.append(str(r.get("modul_id")))
        else:
            ohne_id += 1
        titel = str(r.get("modulbezeichnung") or "").strip()
        erwartet = str(k.get("modulbezeichnung") or "").strip()
        if titel and erwartet and titel != erwartet:
            hinweise.append(f"Position {pos + 1}: Zuordnung nach Position, Titel weicht ab "
                            f"('{titel}' statt '{erwartet}')")
    if ohne_id:
        hinweise.insert(0, f"{ohne_id} von {len(expected_keys)} Ergebnissen ohne modul_id "
                           "(Prompt ohne modul_id?); Zuordnung nach Position")
    if fremde_ids:
        hinweise.insert(0, f"unbekannte oder doppelte modul_id {fremde_ids}; Zuordnung nach Position")
    if [i for i in zuordnung if i is not None] != sorted(i for i in zuordnung if i is not None):
        hinweise.append("Reihenfolge der Antwort wich ab und wurde über modul_id korrigiert")

    geordnet = []
    for pos, i in enumerate(zuordnung):
        r = parsed_modules[i]
        if isinstance(r, dict):
            r = {"modul_id": expected_keys[pos]["modul_id"], **{k: v for k, v in r.items() if k != "modul_id"}}
        geordnet.append(r)
    return geordnet, hinweise


def save_llm_result(raw, expected_count, filename, fp_out, fp_raw_out=None, expected_keys=None) -> list:
    """
    Saves one model response: the raw text first (if fp_raw_out is given, kept
    even when parsing fails, for debugging), then the parsed and validated
    module list as result file (fp_out). Raises ValueError if the response is not
    a JSON array (or an object with key 'modules') with expected_count entries.
    With expected_keys (see chunk_keys()) the results are matched to the input via
    `modul_id` and stored in input order (see order_by_modul_id()); notes are printed.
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

    parsed_modules, notes = order_by_modul_id(parsed_modules, expected_keys)
    for note in notes:
        print(f"NOTE: {filename}: {note}")

    long_path(fp_out).write_text(json.dumps(parsed_modules, indent=4, ensure_ascii=False), encoding="utf-8")
    return parsed_modules


def pending_batch_files(output_dir, tag=None, model=None) -> set:
    """
    Chunk filenames that 02_batch.py has submitted to the Batch API for this
    output dir but not yet collected (read from <output_dir>/_batches/batch_*.json),
    optionally only for batches of the given tag and/or model.
    Used by 02_batch.py/02_process.py to avoid paying twice for the same chunk (without
    filters: result names carry neither tag nor model) and by run.py to decide whether
    steps 3/4 can run yet.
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
