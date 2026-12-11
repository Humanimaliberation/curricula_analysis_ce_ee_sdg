"""
Evaluate module-chunk JSON files with an LLM via the OpenAI-compatible
**Batch API**: asynchronous, results within 24 h, typically at 50 % of the
synchronous price.

Same inputs and outputs as 02_process.py: one request per chunk file, built and
validated with the same functions (_common.py), written to the same result files
(the chunk's own file name) - 03_postprocess.py can't tell which of the two
scripts produced them. As there, use one output directory per prompt and model
(neither is part of the file names; <output>/_prompts.json records them, 'submit'
warns about a second prompt or model). Unlike 02_process.py, nothing has to
keep running while the provider works on the batch:

  submit   build the requests, upload them and start the batch(es), then exit.
           Writes a manifest (batch IDs, which chunk is which request) to
           <output>/_batches/.
  status   show the progress of all not yet collected batches in <output>.
  collect  download finished batches and write the result files. Unfinished
           batches are left alone (or awaited with --wait).
  cancel   cancel all not yet collected batches in <output>
           (then run 'collect' to fetch what was already done).

Typical use:
  python scripts/02_batch.py submit  -i <chunks> -o <out> --prompt prompts/prompt_ce_v0_9.md --tag ce_v0_9 --model gpt-6-luna
  python scripts/02_batch.py status  -o <out>     # any time later; needs only <out>/_batches/
  python scripts/02_batch.py collect -o <out>

Chunks still without a result after 'collect' (API error, invalid JSON, wrong
number of modules, batch expired) are resubmitted by running the same 'submit'
command again: existing results and chunks in pending batches are skipped, as
are chunks that already failed --max-attempts times. Alternatively fill the gaps
synchronously with 02_process.py using the same -i/-o/--tag/--model.

Routing through a LiteLLM proxy (such as the FH SWF hub) may need
--routing header|managed, depending on the proxy configuration; ask its admins.

Endpoint and default model come from the university profile (hochschulprofil.toml, [llm]; see
scripts/_konfiguration.py); --base-url / OPENAI_API_BASE_URL and --model take precedence.

Run `python scripts/02_batch.py <command> --help` for all options of a command.
"""

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from openai import OpenAI

import _konfiguration as konf
from _common import (
    BATCH_DIR_NAME, build_llm_request, chunk_keys, collect_input_paths, derive_prompt_id, llm_output_exists,
    llm_output_paths, long_path, pending_batch_files, register_prompt, save_llm_result,
)

# Endpoint and default model: university profile ([llm] in hochschulprofil.toml), see _konfiguration.py

ENDPOINT = "/v1/chat/completions"
MANIFEST_FORMAT = "02_batch/1"
TERMINAL_STATES = {"completed", "failed", "expired", "cancelled"}

# OpenAI limits per batch: 50,000 requests and 200 MB input file. The size
# default leaves headroom; a proxy in between may accept less (ask its admins).
DEFAULT_MAX_REQUESTS = 50_000
DEFAULT_MAX_MB = 190


# ---------------------------------------------------------------------------
# Kommandozeilenargumente
# ---------------------------------------------------------------------------

def _positive_int(value):
    try:
        ivalue = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected a positive integer, got: {value!r}") from exc
    if ivalue < 1:
        raise argparse.ArgumentTypeError(f"Expected a positive integer, got: {value!r}")
    return ivalue


def _non_negative_float(value):
    try:
        fvalue = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected a number, got: {value!r}") from exc
    if fvalue < 0:
        raise argparse.ArgumentTypeError(f"Expected a non-negative number, got: {value!r}")
    return fvalue


def parse_args(argv=None) -> argparse.Namespace:
    has_key = "set" if os.getenv("OPENAI_API_KEY") else "NOT set"

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "-o", "--output", dest="output", required=True, metavar="DIR",
        help="Output directory for the results (same file names as the chunks), one directory per prompt and model; "
             f"batch manifests live in <DIR>/{BATCH_DIR_NAME}/.",
    )
    common.add_argument(
        "--openai-api-key", metavar="KEY",
        help=f"Override the OPENAI_API_KEY environment variable ({has_key}). Never printed or stored.",
    )
    common.add_argument(
        "--base-url", metavar="URL",
        help="Override the OPENAI_API_BASE_URL environment variable (falls back to [llm] base_url in the "
             "university profile, else the OpenAI default; status/collect/cancel default to the URL stored at submit).",
    )

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    # --- submit -------------------------------------------------------------
    p = sub.add_parser("submit", parents=[common], help="Build, upload and start batch(es), then exit.",
                       description="Build one request per chunk file, upload them and start the batch(es).")
    p.add_argument("-i", "--input", dest="input_paths", nargs="+", required=True, metavar="PATH",
                   help="Module-chunk JSON file(s) and/or directories of them.")
    p.add_argument("--prompt", required=True, metavar="PROMPT_FILE",
                   help="Path to the system prompt markdown file to send to the LLM.")
    p.add_argument("--tag", metavar="TAG",
                   help="Label of the prompt, e.g. 'ce_v0_9' (default: derived from 'prompt_<tag>.md', else the "
                        "prompt file name). Stored in the manifest and in <output>/_prompts.json "
                        "(to detect a second prompt writing into the same output directory).")
    p.add_argument("--model", metavar="MODEL",
                   help="LLM model, written into every request, the manifest and <output>/_prompts.json "
                        f"(not into the file names; default: [llm] modell in the university profile, else "
                        f"{konf.MODELL_STANDARD}).")
    p.add_argument("--save-raw", action="store_true",
                   help="On collect, also save each raw model response under <output>/_raw/ (same file name as the result; "
                        f"the complete batch output is always kept under <output>/{BATCH_DIR_NAME}/).")
    p.add_argument("--overwrite", action="store_true",
                   help="Also submit chunks whose result already exists; 'collect' then overwrites it.")
    p.add_argument("--stop-after", type=_positive_int, metavar="N",
                   help="Submit at most N selected input files (same semantics as in 02_process.py).")
    p.add_argument("--ignore-processed-files", action="store_true",
                   help="With --stop-after, count only files that would actually be submitted.")
    p.add_argument("--max-attempts", type=_positive_int, default=3, metavar="N",
                   help="Don't resubmit a chunk that already went through N collected batches without "
                        "a valid result (default: 3) - protects the budget from a chunk that always fails.")
    p.add_argument("--routing", choices=["none", "header", "managed"], default="none",
                   help="How a LiteLLM proxy learns the target model for the uploaded file: 'none' (plain "
                        "OpenAI or proxy default), 'header' (x-litellm-model: <model>), 'managed' "
                        "(LiteLLM managed files, target_model_names=<model>). Default: none.")
    p.add_argument("--max-requests-per-batch", type=_positive_int, default=DEFAULT_MAX_REQUESTS, metavar="N",
                   help=f"Split into several batches above N requests (default: {DEFAULT_MAX_REQUESTS}).")
    p.add_argument("--max-mb-per-batch", type=_non_negative_float, default=DEFAULT_MAX_MB, metavar="MB",
                   help=f"Split into several batches above this input file size (default: {DEFAULT_MAX_MB}).")
    p.add_argument("--dry-run", action="store_true",
                   help="Only write the request file(s) as 'dryrun_*' for inspection; nothing is uploaded.")

    # --- status -------------------------------------------------------------
    sub.add_parser("status", parents=[common], help="Show progress of not yet collected batches.",
                   description="Show the progress of all not yet collected batches in <output>.")

    # --- collect ------------------------------------------------------------
    p = sub.add_parser("collect", parents=[common], help="Download finished batches and write the results.",
                       description="Download finished batches and write the result files.")
    p.add_argument("--wait", action="store_true",
                   help="Keep polling until every batch is finished (needs the machine to stay on).")
    p.add_argument("--poll-interval", type=_positive_int, default=300, metavar="SECONDS",
                   help="Polling interval for --wait (default: 300).")
    p.add_argument("--overwrite", action="store_true",
                   help="Overwrite existing result files (default: as chosen at submit).")
    p.add_argument("--price-input", type=_non_negative_float, metavar="USD",
                   help="Batch price per 1M uncached input tokens, for a cost estimate (the API returns no cost).")
    p.add_argument("--price-cached-input", type=_non_negative_float, metavar="USD",
                   help="Batch price per 1M cached input tokens (default: --price-input).")
    p.add_argument("--price-output", type=_non_negative_float, metavar="USD",
                   help="Batch price per 1M output tokens, incl. reasoning tokens.")

    # --- cancel -------------------------------------------------------------
    sub.add_parser("cancel", parents=[common], help="Cancel not yet collected batches.",
                   description="Cancel all not yet collected batches in <output>; run 'collect' afterwards.")

    return parser.parse_args(argv)


# ---------------------------------------------------------------------------
# Hilfsfunktionen: Manifeste
# ---------------------------------------------------------------------------

def _now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _batch_dir(output_dir) -> Path:
    return Path(output_dir).resolve() / BATCH_DIR_NAME


def _load_manifests(output_dir):
    """All batch manifests in <output>/_batches/ as (path, manifest), oldest first."""
    dir_batches = _batch_dir(output_dir)
    if not long_path(dir_batches).is_dir():
        return []
    manifests = []
    for fp in sorted(long_path(dir_batches).glob("batch_*.json")):
        try:
            manifest = json.loads(fp.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"WARNING: unreadable manifest skipped: {fp.name} ({exc})")
            continue
        if manifest.get("format") != MANIFEST_FORMAT:
            print(f"WARNING: unknown manifest format skipped: {fp.name}")
            continue
        manifests.append((dir_batches / fp.name, manifest))
    return manifests


def _save_manifest(fp_manifest, manifest):
    """Write atomically, so an interrupted run never leaves a half-written manifest behind."""
    tmp = Path(str(fp_manifest) + ".tmp")
    long_path(tmp).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(long_path(tmp), long_path(fp_manifest))


def _open_parts(manifests):
    """(path, manifest, part) for every part that was submitted but not yet collected."""
    return [(fp, m, part) for fp, m in manifests for part in m["parts"]
            if part.get("batch_id") and not part.get("collected")]


def _attempts_without_result(manifests, tag, model):
    """
    How often each chunk file got a response (same tag and model) that didn't yield a
    valid result. Requests the provider never processed (batch failed, expired or
    cancelled) don't count - they cost nothing.
    """
    attempts = {}
    for _, manifest in manifests:
        if manifest.get("tag") != tag or manifest.get("model") != model:
            continue
        for part in manifest["parts"]:
            if not part.get("collected"):
                continue
            for cid in part.get("failed", {}):
                filename = manifest["requests"][cid]["file"]
                attempts[filename] = attempts.get(filename, 0) + 1
    return attempts


def _client(args, manifest=None):
    api_key = args.openai_api_key or os.getenv("OPENAI_API_KEY")
    # --base-url, then the URL stored at submit, then OPENAI_API_BASE_URL, then the profile (None: OpenAI default)
    base_url = konf.llm_base_url(args.base_url or (manifest or {}).get("base_url"))
    # Generous timeout: uploading/downloading large batch files can take a while.
    return OpenAI(api_key=api_key, base_url=base_url, timeout=600)


def _refresh(client, part):
    """Fetch the current batch state from the API into the manifest part; returns the batch object."""
    batch = client.batches.retrieve(part["batch_id"])
    counts = getattr(batch, "request_counts", None)
    part["status"] = batch.status
    part["request_counts"] = (
        {"total": counts.total, "completed": counts.completed, "failed": counts.failed} if counts else None
    )
    part["output_file_id"] = getattr(batch, "output_file_id", None)
    part["error_file_id"] = getattr(batch, "error_file_id", None)
    part["checked_at"] = _now_iso()
    return batch


def _describe(manifest, part):
    counts = part.get("request_counts") or {}
    progress = (f"{counts.get('completed', 0)}/{counts.get('total') or len(part['custom_ids'])} done, "
                f"{counts.get('failed', 0)} failed") if counts else f"{len(part['custom_ids'])} requests"
    return (f"[{manifest['tag']} | {manifest['model']}] {part['name']}: {part.get('status')} - {progress} "
            f"(submitted {part.get('submitted_at', '?')}, batch {part['batch_id']})")


# ---------------------------------------------------------------------------
# submit
# ---------------------------------------------------------------------------

def _select_files(args, manifests):
    try:
        input_files = collect_input_paths(args.input_paths, pattern="*.json")
    except FileNotFoundError as exc:
        raise SystemExit(str(exc))
    if not input_files:
        raise SystemExit(f"No JSON files found in: {args.input_paths}")

    # Pending regardless of tag and model: a result of another prompt/model here would have the same file name.
    pending = pending_batch_files(args.output)
    attempts = _attempts_without_result(manifests, args.tag, args.model)

    def reason_to_skip(fp):
        if fp.name in pending:
            return "pending"   # always skipped, even with --overwrite: never pay twice for the same chunk
        if llm_output_exists(fp.name, args.output, args.save_raw, args.overwrite):
            return "exists"
        _, fp_out, _ = llm_output_paths(fp.name, args.output, False)
        if attempts.get(fp.name, 0) >= args.max_attempts and not long_path(fp_out).exists():
            return "attempts"
        return None

    selected = input_files
    if args.stop_after is not None and args.ignore_processed_files:
        selected = [fp for fp in input_files if reason_to_skip(fp) is None]
    if args.stop_after is not None:
        selected = selected[:args.stop_after]

    to_submit, skipped = [], {"exists": [], "pending": [], "attempts": []}
    for fp in selected:
        reason = reason_to_skip(fp)
        if reason:
            skipped[reason].append(fp.name)
        else:
            to_submit.append(fp)

    print(f"{len(input_files)} chunk file(s) found, {len(selected)} selected, {len(to_submit)} to submit.")
    if skipped["exists"]:
        print(f"SKIP {len(skipped['exists'])} file(s): output already exists (use --overwrite to force).")
    if skipped["pending"]:
        print(f"SKIP {len(skipped['pending'])} file(s): already in a pending batch (run 'status'/'collect' first).")
    for name in skipped["attempts"]:
        print(f"SKIP {name}: no valid result after {attempts[name]} batch attempt(s) "
              f"(raise --max-attempts or try 02_process.py; reasons are in the manifests).")
    return to_submit


def _split_into_parts(lines, max_requests, max_bytes):
    """Groups (custom_id, encoded line) into parts within the request and size limits."""
    parts, current, size = [], [], 0
    for cid, data in lines:
        if len(data) > max_bytes:
            raise SystemExit(f"Single request {cid} is larger than --max-mb-per-batch ({len(data) / 1e6:.1f} MB).")
        if current and (len(current) >= max_requests or size + len(data) > max_bytes):
            parts.append(current)
            current, size = [], 0
        current.append((cid, data))
        size += len(data)
    if current:
        parts.append(current)
    return parts


def cmd_submit(args):
    args.tag = args.tag or derive_prompt_id(args.prompt, fallback=Path(args.prompt).stem)
    manifests = _load_manifests(args.output)
    files = _select_files(args, manifests)

    prompt_bytes = Path(args.prompt).read_bytes()
    systemprompt = prompt_bytes.decode("utf-8")
    # One output directory per prompt and model (file names carry neither).
    for warning in register_prompt(args.output, args.tag, args.prompt, systemprompt, args.model,
                                   write=bool(files) and not args.dry_run):
        print(f"WARNING: {warning}")

    if not files:
        print("Nothing to submit.")
        return 0
    base_url = konf.llm_base_url(args.base_url)

    requests, lines = {}, []
    for n, fp_in in enumerate(files, start=1):
        cid = f"r{n:05d}"
        messages, expected_count = build_llm_request(fp_in, systemprompt)
        line = {"custom_id": cid, "method": "POST", "url": ENDPOINT,
                "body": {"model": args.model, "messages": messages}}
        lines.append((cid, (json.dumps(line, ensure_ascii=False) + "\n").encode("utf-8")))
        requests[cid] = {"file": fp_in.name, "input": str(Path(fp_in).resolve()), "expected_count": expected_count,
                         "keys": chunk_keys(fp_in)}

    max_bytes = int(args.max_mb_per_batch * 1_000_000)
    parts = _split_into_parts(lines, args.max_requests_per_batch, max_bytes)

    dir_batches = _batch_dir(args.output)
    long_path(dir_batches).mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    prefix = f"{'dryrun' if args.dry_run else 'batch'}_{stamp}"
    n = 1
    while long_path(dir_batches / f"{prefix}.json").exists():  # two submits within the same second
        n += 1
        prefix = f"{'dryrun' if args.dry_run else 'batch'}_{stamp}_{n}"
    fp_manifest = dir_batches / f"{prefix}.json"

    manifest = {
        "format": MANIFEST_FORMAT,
        "created": _now_iso(),
        "tag": args.tag,
        "model": args.model,
        "base_url": base_url,
        "endpoint": ENDPOINT,
        "completion_window": "24h",
        "routing": args.routing,
        "prompt_file": str(Path(args.prompt).resolve()),
        "prompt_sha256": hashlib.sha256(prompt_bytes).hexdigest(),
        "save_raw": args.save_raw,
        "overwrite": args.overwrite,
        "requests": requests,
        "parts": [],
    }
    for k, part_lines in enumerate(parts, start=1):
        name = f"{prefix}_p{k:02d}"
        fp_requests = dir_batches / f"{name}_requests.jsonl"
        long_path(fp_requests).write_bytes(b"".join(data for _, data in part_lines))
        manifest["parts"].append({
            "name": name,
            "requests_file": fp_requests.name,
            "bytes": sum(len(data) for _, data in part_lines),
            "custom_ids": [cid for cid, _ in part_lines],
            "input_file_id": None,
            "batch_id": None,
            "status": "prepared",
            "collected": False,
        })
    _save_manifest(fp_manifest, manifest)

    total_mb = sum(p["bytes"] for p in manifest["parts"]) / 1e6
    print(f"{len(requests)} request(s) in {len(parts)} batch file(s), {total_mb:.1f} MB, model {args.model}.")
    if args.dry_run:
        print(f"DRY RUN - nothing uploaded. Inspect: {fp_manifest}")
        return 0

    client = _client(args)
    upload_extra = {}
    if args.routing == "header":
        upload_extra["extra_headers"] = {"x-litellm-model": args.model}
    elif args.routing == "managed":
        upload_extra["extra_body"] = {"target_model_names": args.model}

    for k, part in enumerate(manifest["parts"], start=1):
        try:
            with open(long_path(dir_batches / part["requests_file"]), "rb") as fh:
                uploaded = client.files.create(file=(part["requests_file"], fh), purpose="batch", **upload_extra)
            part["input_file_id"] = uploaded.id
            part["status"] = "uploaded"
            _save_manifest(fp_manifest, manifest)

            batch = client.batches.create(
                input_file_id=uploaded.id,
                endpoint=ENDPOINT,
                completion_window="24h",
                metadata={"source": "02_batch.py", "tag": args.tag[:500], "part": f"{k}/{len(parts)}"},
            )
        except Exception as exc:
            _save_manifest(fp_manifest, manifest)
            raise SystemExit(
                f"ERROR while submitting {part['name']}: {exc}\n"
                f"Parts submitted before this one are tracked in {fp_manifest}; the chunks of this "
                "and later parts are not pending and will be included again by the next 'submit'."
            )
        part["batch_id"] = batch.id
        part["status"] = batch.status
        part["submitted_at"] = _now_iso()
        _save_manifest(fp_manifest, manifest)
        print(f"Submitted {part['name']}: batch {batch.id} ({len(part['custom_ids'])} requests, status {batch.status})")

    print(f"\nManifest: {fp_manifest}")
    print("Results arrive within 24 h. This machine may be switched off in the meantime. Later:")
    print(f"  python scripts/02_batch.py status  -o {args.output}")
    print(f"  python scripts/02_batch.py collect -o {args.output}")
    return 0


# ---------------------------------------------------------------------------
# status / cancel
# ---------------------------------------------------------------------------

def cmd_status(args):
    manifests = _load_manifests(args.output)
    open_parts = _open_parts(manifests)
    not_submitted = [(m, p) for _, m in manifests for p in m["parts"] if not p.get("batch_id")]
    if not open_parts:
        print(f"No pending batches in {_batch_dir(args.output)}.")
    for fp_manifest, manifest, part in open_parts:
        _refresh(_client(args, manifest), part)
        _save_manifest(fp_manifest, manifest)
        print(_describe(manifest, part))
    for manifest, part in not_submitted:
        print(f"[{manifest['tag']} | {manifest['model']}] {part['name']}: never submitted "
              f"(status '{part.get('status')}'); its chunks will be included by the next 'submit'.")
    if any(p.get("status") in TERMINAL_STATES for _, _, p in open_parts):
        print(f"\nFinished batches can be collected: python scripts/02_batch.py collect -o {args.output}")
    return 0


def cmd_cancel(args):
    open_parts = _open_parts(_load_manifests(args.output))
    if not open_parts:
        print("No pending batches to cancel.")
        return 0
    for fp_manifest, manifest, part in open_parts:
        if part.get("status") in TERMINAL_STATES:
            print(f"{part['name']}: already {part['status']}, nothing to cancel.")
            continue
        batch = _client(args, manifest).batches.cancel(part["batch_id"])
        part["status"] = batch.status
        _save_manifest(fp_manifest, manifest)
        print(f"{part['name']}: {batch.status}")
    print("Requests finished before cancelling are still returned (and billed): run 'collect' afterwards.")
    return 0


# ---------------------------------------------------------------------------
# collect
# ---------------------------------------------------------------------------

def _download(client, file_id, fp_target):
    content = client.files.content(file_id)
    long_path(fp_target).write_bytes(content.read())
    return long_path(fp_target).read_text(encoding="utf-8")


def _jsonl_records(text, source):
    for n, line in enumerate(text.splitlines(), start=1):
        if line.strip():
            try:
                yield json.loads(line)
            except ValueError:
                print(f"WARNING: unreadable line {n} in {source} skipped.")


def _error_text(record):
    response = record.get("response") or {}
    body = response.get("body") or {}
    error = record.get("error") or (body.get("error") if isinstance(body, dict) else None) or {}
    message = error.get("message") if isinstance(error, dict) else str(error)
    return f"API error (HTTP {response.get('status_code', '?')}): {message or 'no details'}"


def _add_usage(totals, usage):
    if not isinstance(usage, dict):
        return
    totals["prompt_tokens"] += usage.get("prompt_tokens") or 0
    totals["completion_tokens"] += usage.get("completion_tokens") or 0
    totals["cached_tokens"] += (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    totals["reasoning_tokens"] += (usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0


def _request_keys(request):
    """Expected module keys of a request: from the manifest, else from the chunk file (older manifests)."""
    if request.get("keys") is not None:
        return request["keys"]
    try:
        return chunk_keys(request["input"])
    except (OSError, ValueError, KeyError):
        return None


def _collect_part(client, args, fp_manifest, manifest, part, totals):
    """Writes the results of one finished batch part; marks it collected in the manifest."""
    dir_batches = Path(fp_manifest).parent
    overwrite = args.overwrite or manifest.get("overwrite", False)
    records = {}
    for key, suffix in (("output_file_id", "output"), ("error_file_id", "errors")):
        if part.get(key):
            fp_target = dir_batches / f"{part['name']}_{suffix}.jsonl"
            for record in _jsonl_records(_download(client, part[key], fp_target), fp_target.name):
                records[record.get("custom_id")] = record

    ok, failed, skipped, not_processed = [], {}, [], []
    for cid in part["custom_ids"]:
        request = manifest["requests"][cid]
        filename = request["file"]
        record = records.pop(cid, None)
        if record is None:
            not_processed.append(cid)
            continue

        response = record.get("response") or {}
        body = response.get("body") if isinstance(response.get("body"), dict) else {}
        _add_usage(totals, body.get("usage"))
        if response.get("status_code") != 200 or not body.get("choices"):
            failed[cid] = _error_text(record)
            continue

        choice = body["choices"][0]
        raw = (choice.get("message") or {}).get("content") or ""
        truncated = choice.get("finish_reason") == "length"
        _, fp_out, fp_raw_out = llm_output_paths(filename, args.output, manifest.get("save_raw", False))
        if long_path(fp_out).exists() and not overwrite:
            skipped.append(filename)
            continue
        if not raw.strip():
            failed[cid] = "Empty model response." + (" (finish_reason=length: output token limit hit)" if truncated else "")
            continue
        try:
            parsed = save_llm_result(raw, request["expected_count"], filename, fp_out, fp_raw_out,
                                     expected_keys=_request_keys(request))
        except ValueError as exc:  # includes json.JSONDecodeError
            failed[cid] = f"{exc}" + (" (finish_reason=length: output truncated)" if truncated else "")
            continue
        ok.append((filename, len(parsed)))

    for cid in records:
        print(f"WARNING: {part['name']}: result for unknown custom_id {cid!r} ignored.")

    part["collected"] = True
    part["collected_at"] = _now_iso()
    part["ok"] = len(ok)
    part["failed"] = failed            # custom_id -> reason; counted by --max-attempts
    part["not_processed"] = not_processed
    part["skipped_existing"] = skipped
    _save_manifest(fp_manifest, manifest)

    print(f"{part['name']} ({part['status']}): {len(ok)} OK, {len(failed)} failed, "
          f"{len(not_processed)} not processed, {len(skipped)} skipped (output existed)")
    for filename, n_modules in ok:
        print(f"  OK ({n_modules} Module analysiert): {filename}")
    for cid, reason in failed.items():
        print(f"  FAILED: {manifest['requests'][cid]['file']} -> {reason}")
    for cid in not_processed:
        print(f"  NOT PROCESSED (batch {part['status']}): {manifest['requests'][cid]['file']}")
    return len(ok), sum(n for _, n in ok), len(failed) + len(not_processed)


def _print_usage(totals, args):
    uncached = totals["prompt_tokens"] - totals["cached_tokens"]
    print(f"USAGE: prompt_tokens={totals['prompt_tokens']} (cached {totals['cached_tokens']}) "
          f"completion_tokens={totals['completion_tokens']} (reasoning {totals['reasoning_tokens']})")
    if args.price_input is not None and args.price_output is not None:
        price_cached = args.price_cached_input if args.price_cached_input is not None else args.price_input
        cost = (uncached * args.price_input + totals["cached_tokens"] * price_cached
                + totals["completion_tokens"] * args.price_output) / 1e6
        print(f"Estimated cost at the given prices: ${cost:.4f}")
    else:
        print("(Pass --price-input/--price-output in USD per 1M tokens for a cost estimate; "
              "the Batch API returns no per-request cost.)")


def cmd_collect(args):
    manifests = _load_manifests(args.output)
    if not _open_parts(manifests):
        print(f"No pending batches in {_batch_dir(args.output)}.")
        return 0

    totals = {"prompt_tokens": 0, "completion_tokens": 0, "cached_tokens": 0, "reasoning_tokens": 0}
    n_files = n_modules = n_failed = 0
    while True:
        waiting = []
        for fp_manifest, manifest, part in _open_parts(_load_manifests(args.output)):
            client = _client(args, manifest)
            batch = _refresh(client, part)
            _save_manifest(fp_manifest, manifest)
            if part["status"] not in TERMINAL_STATES:
                waiting.append(_describe(manifest, part))
                continue
            errors = getattr(getattr(batch, "errors", None), "data", None) or []
            for err in errors:
                print(f"{part['name']}: batch error {getattr(err, 'code', '')}: {getattr(err, 'message', err)}")
            f, m, x = _collect_part(client, args, fp_manifest, manifest, part, totals)
            n_files, n_modules, n_failed = n_files + f, n_modules + m, n_failed + x
        if not waiting or not args.wait:
            break
        print(f"\n{_now_iso()} - still waiting for {len(waiting)} batch(es):")
        for line in waiting:
            print(f"  {line}")
        time.sleep(args.poll_interval)

    print(f"\nSummary: {n_files} file(s), {n_modules} module(s) collected, {n_failed} file(s) without result.")
    if n_files or n_failed:
        _print_usage(totals, args)
    if waiting:
        print(f"Still in progress ({len(waiting)}):")
        for line in waiting:
            print(f"  {line}")
        print("Run 'collect' again later (or use --wait).")
    if n_failed:
        print("Chunks without result: resubmit them with the same 'submit' command, "
              "or fill the gaps synchronously with 02_process.py (same -i/-o/--tag/--model).")
    return 0


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main(argv=None):
    args = parse_args(argv)
    try:
        if args.command == "submit":
            args.model = konf.llm_modell(args.model)   # --model, profile, MODELL_STANDARD
        konf.hochschulprofil()                          # report profile errors before any API call
    except konf.KonfigurationsFehler as exc:
        raise SystemExit(f"ERROR: {exc}")
    commands = {"submit": cmd_submit, "status": cmd_status, "collect": cmd_collect, "cancel": cmd_cancel}
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
