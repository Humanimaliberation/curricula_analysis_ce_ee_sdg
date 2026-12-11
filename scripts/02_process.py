"""
Send module JSON chunk files together with a system prompt to an LLM via the
OpenAI-compatible API to evaluate the SDG/CE relevance of each module's content.

-i/--input accepts one or more JSON files and/or directories (directories are
expanded to their *.json files). Each result is written to -o/--output under the
chunk's own file name (e.g. cid_256_doc_d01_c01of11.json); the raw, unparsed model
response is only saved if --save-raw is given, under the same name in <output>/_raw/.
Existing output files are skipped unless --overwrite is set.

Use one output directory per prompt and model: neither is part of the file names.
Which prompts and models wrote into a directory is recorded in <output>/_prompts.json;
a second prompt, a second model or a changed prompt text there triggers a warning.

Endpoint and default model come from the university profile (hochschulprofil.toml, [llm]; see
scripts/_konfiguration.py); --base-url / OPENAI_API_BASE_URL and --model take precedence.

Run `python scripts/02_process.py --help` for the full list of command line options.
For the asynchronous, 50 %-discounted Batch API variant see scripts/02_batch.py;
both build requests and validate responses with the same functions (_common.py).
"""

import argparse
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI
from pathlib import Path

import _konfiguration as konf
from _common import (
    build_llm_request, chunk_keys, collect_input_paths, derive_prompt_id, llm_output_exists, llm_output_paths,
    long_path, pending_batch_files, read_prompt_file, register_prompt, save_llm_result,
)

# Endpoint and default model: university profile ([llm] in hochschulprofil.toml), see _konfiguration.py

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


def parse_args() -> argparse.Namespace:
    has_key = "set" if os.getenv("OPENAI_API_KEY") else "NOT set"

    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-i", "--input",
        dest="input_paths",
        nargs="+",
        required=True,
        metavar="PATH",
        help="Module-chunk JSON file(s) and/or directories of them.",
    )
    parser.add_argument(
        "-o", "--output",
        dest="output",
        required=True,
        metavar="DIR",
        help="Output directory for the parsed results (same file names as the chunks); "
             "one directory per prompt and model.",
    )
    parser.add_argument(
        "--prompt",
        required=True,
        metavar="PROMPT_FILE",
        help="Path to the system prompt markdown file to send to the LLM.",
    )
    parser.add_argument(
        "--tag",
        metavar="TAG",
        help="Label of the prompt, e.g. 'ce_v0_9' (default: derived from 'prompt_<tag>.md', "
             "else the prompt file name). Only recorded in <output>/_prompts.json, to detect "
             "a second prompt writing into the same output directory.",
    )
    parser.add_argument(
        "--model",
        metavar="MODEL",
        help="LLM model used for the API call (default: [llm] modell in the university profile, "
             f"else {konf.MODELL_STANDARD}). Recorded in <output>/_prompts.json, not in the file names.",
    )
    parser.add_argument(
        "--openai-api-key",
        metavar="KEY",
        help=f"Override the OPENAI_API_KEY environment variable ({has_key}). "
             "Never printed here to avoid leaking secrets.",
    )
    parser.add_argument(
        "--base-url",
        metavar="URL",
        help="Override the OPENAI_API_BASE_URL environment variable (falls back to [llm] base_url in "
             "the university profile, else the OpenAI default endpoint).",
    )
    parser.add_argument(
        "--save-raw",
        action="store_true",
        help="Also save the raw, unparsed model response under <output>/_raw/ (same file name).",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite an existing output file instead of skipping it.",
    )
    parser.add_argument(
        "--max-workers", "--max-parallel-calls",
        dest="max_workers",
        type=_positive_int,
        default=1,
        metavar="N",
        help="Maximum number of parallel API calls. Use 1 for sequential processing (default: 1).",
    )
    parser.add_argument(
        "--stop-after",
        type=_positive_int,
        metavar="N",
        help="Stop after at most N selected input files.",
    )
    parser.add_argument(
        "--ignore-processed-files",
        action="store_true",
        help="With --stop-after, count only files that would trigger a new API call "
             "(skip files whose output/raw output already exists).",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def api_call(model, api_key, base_url, messages):
    client = OpenAI(api_key=api_key, base_url=base_url)
    raw_response = client.chat.completions.with_raw_response.create(
        model=model,
        #temperature=0,
        timeout=180,
        messages=messages,  # built by _common.build_llm_request (same as 02_batch.py)
    )
    response = raw_response.parse()
    call_cost, key_spend = _extract_budget(raw_response.headers)
    usage_line = _format_cache_usage(response, call_cost, key_spend)
    raw = response.choices[0].message.content or ""
    if not raw.strip():
        raise ValueError("Empty model response.")
    return raw, usage_line, call_cost


def _format_cache_usage(response, call_cost, key_spend):
    usage = getattr(response, "usage", None)
    if usage is None:
        usage_part = "no usage info returned by API"
    else:
        cached = 0
        details = getattr(usage, "prompt_tokens_details", None)
        if details is not None:
            cached = getattr(details, "cached_tokens", 0) or 0
        prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
        completion_tokens = getattr(usage, "completion_tokens", 0) or 0
        usage_part = (
            f"prompt_tokens={prompt_tokens} "
            f"cached_tokens={cached} completion_tokens={completion_tokens}"
        )
    return f"USAGE was: {usage_part} | {_format_budget_usage(call_cost, key_spend)}"


def _extract_budget(headers):
    # Budget/cost info comes from LiteLLM proxy response headers, not the OpenAI response body.
    def _to_float(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    if not headers:
        return None, None
    return _to_float(headers.get("x-litellm-response-cost")), _to_float(headers.get("x-litellm-key-spend"))


def _format_budget_usage(call_cost, key_spend):
    if call_cost is None and key_spend is None:
        return "budget info: not provided by API"
    parts = []
    if call_cost is not None:
        parts.append(f"call_cost=${call_cost:.4f}")
    if key_spend is not None:
        parts.append(f"key_spend_total=${key_spend:.4f}")
    return "BUDGET was: " + " ".join(parts)


def process_input_file(fp_in: Path, output_dir, model, api_key, base_url,
                        save_raw, overwrite, systemprompt):
    filename = fp_in.name
    _, fp_out, fp_raw_out = llm_output_paths(filename, output_dir, save_raw)

    if long_path(fp_out).exists() and not overwrite:
        print(f"SKIP: {filename} \n-> output already exists: {fp_out}\n(use --overwrite to force)")
        return None

    if fp_raw_out is not None and long_path(fp_raw_out).exists() and not overwrite:
        print(f"SKIP: {filename} \n-> raw output already exists: {fp_raw_out}\n(use --overwrite to force)")
        return None

    messages, expected_count = build_llm_request(fp_in, systemprompt)

    raw, usage_line, call_cost = api_call(model, api_key, base_url, messages)
    parsed_modules = save_llm_result(raw, expected_count, filename, fp_out, fp_raw_out,
                                     expected_keys=chunk_keys(fp_in))

    print(f"OK ({len(parsed_modules)} Module analysiert): {filename}")
    print(f"Output saved to: {fp_out}")
    print(f"{usage_line} [{filename}]")

    return {"modules": len(parsed_modules), "cost": call_cost}


def _accumulate_stats(totals, result):
    if result is None:
        return
    totals["files"] += 1
    totals["modules"] += result["modules"]
    if result["cost"] is None:
        totals["cost_unknown"] = True
    else:
        totals["cost"] += result["cost"]


def _print_summary(totals):
    cost_note = " (incomplete: budget info missing for some calls)" if totals["cost_unknown"] else ""
    print(
        f"\nSummary: {totals['files']} file(s), {totals['modules']} module(s) processed, "
        f"total budget used: ${totals['cost']:.4f}{cost_note}"
    )


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    args = parse_args()

    api_key = args.openai_api_key or os.getenv("OPENAI_API_KEY")
    try:
        base_url = konf.llm_base_url(args.base_url)     # --base-url, OPENAI_API_BASE_URL, profile, OpenAI default
        args.model = konf.llm_modell(args.model)        # --model, profile, MODELL_STANDARD
    except konf.KonfigurationsFehler as exc:
        raise SystemExit(f"ERROR: {exc}")
    print(f"Endpoint: {base_url or 'OpenAI default'}, model: {args.model}")
    # Read exactly like 02_batch.py (line endings unchanged): same text sent, hash = file hash
    systemprompt = read_prompt_file(args.prompt)
    tag = args.tag or derive_prompt_id(args.prompt, fallback=Path(args.prompt).stem)

    try:
        input_files = collect_input_paths(args.input_paths, pattern="*.json")
    except FileNotFoundError as exc:
        raise SystemExit(str(exc))
    if not input_files:
        raise SystemExit(f"No JSON files found in: {args.input_paths}")

    # Chunks submitted via 02_batch.py and not yet collected are skipped, so they're never paid twice
    # (regardless of tag and model: a result of another prompt/model here would have the same file name).
    pending = pending_batch_files(args.output)

    selected = input_files
    if args.stop_after is not None and args.ignore_processed_files:
        selected = [
            fp for fp in input_files
            if not llm_output_exists(fp.name, args.output, args.save_raw, args.overwrite)
            and fp.name not in pending
        ]
    if args.stop_after is not None:
        selected = selected[:args.stop_after]

    for fp in selected:
        if fp.name in pending:
            print(f"SKIP: {fp.name} \n-> pending in a Batch API job (see: scripts/02_batch.py status -o {args.output})")
    selected = [fp for fp in selected if fp.name not in pending]

    # One output directory per prompt and model (file names carry neither).
    for warning in register_prompt(args.output, tag, args.prompt, systemprompt, args.model, write=bool(selected)):
        print(f"WARNING: {warning}")

    if not selected:
        print("No files selected for processing.")
        return

    def _run_one(fp_in):
        return process_input_file(
            fp_in, args.output, args.model, api_key, base_url,
            args.save_raw, args.overwrite, systemprompt,
        )

    totals = {"files": 0, "modules": 0, "cost": 0.0, "cost_unknown": False}

    if args.max_workers == 1 or len(selected) == 1:
        for fp_in in selected:
            _accumulate_stats(totals, _run_one(fp_in))
        _print_summary(totals)
    else:
        errors = []
        with ThreadPoolExecutor(max_workers=args.max_workers) as executor:
            future_to_file = {executor.submit(_run_one, fp_in): fp_in for fp_in in selected}
            for future in as_completed(future_to_file):
                fp_in = future_to_file[future]
                try:
                    _accumulate_stats(totals, future.result())
                except Exception as exc:
                    errors.append((fp_in.name, exc))
                    print(f"ERROR: {fp_in.name} -> {exc}")

        _print_summary(totals)
        if errors:
            failed = ", ".join(name for name, _ in errors)
            raise RuntimeError(f"{len(errors)} file(s) failed: {failed}")


if __name__ == "__main__":
    main()