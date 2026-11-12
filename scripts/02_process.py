"""
Send module JSON chunk files together with a system prompt to an LLM via the
OpenAI-compatible API to evaluate the SDG/CE relevance of each module's content.

-i/--input accepts one or more JSON files and/or directories (directories are
expanded to their *.json files). Parsed results are written to -o/--output;
the raw, unparsed model response is only saved if --save-raw is given, under
<output>/_raw/. Existing output files are skipped unless --overwrite is set.

Run `python scripts/02_process.py --help` for the full list of command line options.
"""

import argparse
import os
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI
from pathlib import Path

from _common import collect_input_paths, long_path

DEFAULT_MODEL = "gpt-5-mini"  # e.g. "gpt-5.5" / "gpt-5-mini" / "gpt-4o" / "anthropic/claude-opus-4-8"
DEFAULT_BASE_URL = "https://hub.ki.fh-swf.de/v1"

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
        description="Send module JSON files with a system prompt to the LLM API for SDG/CE relevance evaluation."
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
        help="Output directory for the parsed 'out_<tag>_<model>_<filename>' results.",
    )
    parser.add_argument(
        "--prompt",
        required=True,
        metavar="PROMPT_FILE",
        help="Path to the system prompt markdown file to send to the LLM.",
    )
    parser.add_argument(
        "--tag",
        required=True,
        metavar="TAG",
        help="Label embedded in output filenames to tell runs apart, e.g. 'ce_v0_9'.",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        metavar="MODEL",
        help="LLM model used for the API call.",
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
        help="Override the OPENAI_API_BASE_URL environment variable "
             f"(falls back to {DEFAULT_BASE_URL!r}).",
    )
    parser.add_argument(
        "--save-raw",
        action="store_true",
        help="Also save the raw, unparsed model response as '<name>_raw.json' under <output>/_raw/.",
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

def api_call(model, api_key, base_url, systemprompt, message):
    client = OpenAI(api_key=api_key, base_url=base_url)
    raw_response = client.chat.completions.with_raw_response.create(
        model=model,
        #temperature=0,
        timeout=180,
        messages=[
            {
                "role":"system",
                "content":systemprompt
            },
            {
                "role":"user",
                "content":message
            }
        ]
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


def _output_paths(filename, output_dir, tag, model, save_raw):
    fp_dir_out = Path(output_dir).resolve()
    fp_out = fp_dir_out / f"out_{tag}_{model}_{filename}"
    fp_raw_out = None
    if save_raw:
        fp_raw_out = fp_dir_out / "_raw" / f"out_{tag}_{model}_{filename.replace('.json', '_raw.json')}"
    return fp_dir_out, fp_out, fp_raw_out


def _would_skip_file(filename, output_dir, tag, model, save_raw, overwrite):
    if overwrite:
        return False
    _, fp_out, fp_raw_out = _output_paths(filename, output_dir, tag, model, save_raw)
    return long_path(fp_out).exists() or (fp_raw_out is not None and long_path(fp_raw_out).exists())


def process_input_file(fp_in: Path, output_dir, tag, model, api_key, base_url,
                        save_raw, overwrite, systemprompt):
    filename = fp_in.name
    fp_dir_out, fp_out, fp_raw_out = _output_paths(filename, output_dir, tag, model, save_raw)

    if long_path(fp_out).exists() and not overwrite:
        print(f"SKIP: {filename} \n-> output already exists: {fp_out}\n(use --overwrite to force)")
        return None

    if fp_raw_out is not None and long_path(fp_raw_out).exists() and not overwrite:
        print(f"SKIP: {filename} \n-> raw output already exists: {fp_raw_out}\n(use --overwrite to force)")
        return None

    module_text = long_path(fp_in).read_text(encoding="utf-8") # read module JSON file as raw text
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

    long_path(fp_dir_out).mkdir(parents=True, exist_ok=True)
    if fp_raw_out is not None:
        long_path(fp_raw_out).parent.mkdir(parents=True, exist_ok=True)

    raw, usage_line, call_cost = api_call(model, api_key, base_url, systemprompt, message)
    if fp_raw_out is not None:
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
    base_url = args.base_url or os.getenv("OPENAI_API_BASE_URL", DEFAULT_BASE_URL)
    systemprompt = Path(args.prompt).read_text(encoding="utf-8")

    try:
        input_files = collect_input_paths(args.input_paths, pattern="*.json")
    except FileNotFoundError as exc:
        raise SystemExit(str(exc))
    if not input_files:
        raise SystemExit(f"No JSON files found in: {args.input_paths}")

    selected = input_files
    if args.stop_after is not None and args.ignore_processed_files:
        selected = [
            fp for fp in input_files
            if not _would_skip_file(fp.name, args.output, args.tag, args.model, args.save_raw, args.overwrite)
        ]
    if args.stop_after is not None:
        selected = selected[:args.stop_after]

    if not selected:
        print("No files selected for processing.")
        return

    def _run_one(fp_in):
        return process_input_file(
            fp_in, args.output, args.tag, args.model, api_key, base_url,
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