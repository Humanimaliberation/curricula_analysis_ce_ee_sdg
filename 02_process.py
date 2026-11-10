"""
Send module JSON files together with a system prompt to an LLM via the OpenAI-compatible
API to evaluate the SDG/CE relevance of each module's content.

Processes either a single input file or all JSON files in a directory, depending on whether
--input points to a file or a directory, writing the parsed results to DIR_OUT and the raw
model responses to DIR_RAW. Existing output files are skipped unless --overwrite is set.

Run `python <script-name> --help` for the full list of command line options.
"""

import argparse
import os
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI
from pathlib import Path


# ---------------------------------------------------------------------------
# Konfiguration
# ---------------------------------------------------------------------------

DIR_OUT = "02_llm_output"
DIR_RAW = "02_llm_output_raw"

PROMPT_FILE = "systemprompt_ce_v0_7.md"  # Pfad zur Systemprompt-Datei, die an das LLM gesendet wird
OUT_ID = "ce_v0_7"  # frei wählbares Label für Output-Dateinamen; unabhängig von PROMPT_FILE von Hand aktuell halten

MODEL = "gpt-5-mini" # e.g. "gpt-5.5" # "gpt-5-mini" # "gpt-4o-mini" # "gpt-4o" # "gpt-4o-mini" # "gpt-4o" # "anthropic/claude-opus-4-8" # "anthropic/claude-sonett-4-6"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
BASE_URL = os.getenv("OPENAI_API_BASE_URL", "https://hub.ki.fh-swf.de/v1")

OVERWRITE = False # set to True to overwrite existing output files, or use --overwrite command line argument
MAX_WORKERS = 1
STOP_AFTER = None
IGNORE_PROCESSED_FILES = False

# ---------------------------------------------------------------------------
# Kommandozeilenargumente
# ---------------------------------------------------------------------------

def _env_truthy(value):
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _positive_int(value):
    try:
        ivalue = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected a positive integer, got: {value!r}") from exc
    if ivalue < 1:
        raise argparse.ArgumentTypeError(f"Expected a positive integer, got: {value!r}")
    return ivalue


_parser = argparse.ArgumentParser(
    description="Send module JSON files with a system prompt to the LLM API for SDG/CE relevance evaluation."
)

_parser.add_argument(
    "--input",
    type=str,
    required=True,
    metavar="PATH",
    help="Path to a single JSON file or a directory of JSON files. A file processes only that file; "
         "a directory processes all JSON files in it, skipping ones whose output already exists "
         "(subject to --stop-after).",
)
_parser.add_argument(
    "--dir-out",
    type=str,
    metavar="DIR_OUT",
    help=f"Override the output directory DIR_OUT for JSON files. Default: {DIR_OUT!r}.",
)
_parser.add_argument(
    "--dir-raw",
    type=str,
    metavar="DIR_RAW",
    help=f"Override the raw output directory DIR_RAW for '*_raw.json' files. Default: {DIR_RAW!r}.",
)
_parser.add_argument(
    "--prompt",
    type=str,
    metavar="PROMPT_FILE",
    help=f"Path to the system prompt markdown file to send to the LLM. Default: {PROMPT_FILE!r}.",
)
_parser.add_argument(
    "--out-id",
    type=str,
    metavar="OUT_ID",
    help=f"Free-form label embedded in output filenames to tell runs apart (e.g. for prompts/runs). Independent of --prompt. "
         "Output filenames follow the pattern 'out_<out-id>_<model>_<original filename>'. "
         f"Default: {OUT_ID!r}.",
)
_parser.add_argument(
    "--model",
    type=str,
    metavar="MODEL",
    help=f"Override the LLM model used for the API call. Default: {MODEL!r}.",
)
_parser.add_argument(
    "--openai-api-key",
    type=str,
    metavar="OPENAI_API_KEY",
    help="Override the OpenAI API key used for the API call. Default: read from environment variable OPENAI_API_KEY "
         f"({'set' if OPENAI_API_KEY else 'NOT set'}). Never printed here to avoid leaking secrets.",
)
_parser.add_argument(
    "--base-url",
    type=str,
    metavar="BASE_URL",
    help="Override the base URL for the API call. Default: read from environment variable "
         f"OPENAI_API_BASE_URL, falling back to {BASE_URL!r}.",
)
_parser.add_argument(
    "--overwrite",
    action="store_true",
    help="Overwrite an existing output file instead of skipping it. Can also be enabled via the OVERWRITE environment variable.",
)
_parser.add_argument(
    "--max-workers",
    "--max-parallel-calls",
    dest="max_workers",
    type=_positive_int,
    metavar="N",
    help=f"Maximum number of parallel API calls when --input points to a directory. Use 1 for sequential processing (default: {MAX_WORKERS}).",
)
_parser.add_argument(
    "--stop-after",
    type=_positive_int,
    metavar="N",
    help="Stop after at most N selected input files when --input points to a directory.",
)
_parser.add_argument(
    "--ignore-processed-files",
    action="store_true",
    help="With --stop-after, count only files that would trigger a new API call (skip files with existing output/raw files). Only relevant when --input points to a directory.",
)
_args = _parser.parse_args()

INPUT_PATH = _args.input

if _args.dir_out:
    DIR_OUT = _args.dir_out
if _args.dir_raw:
    DIR_RAW = _args.dir_raw
if _args.prompt:
    PROMPT_FILE = _args.prompt
if _args.out_id:
    OUT_ID = _args.out_id
if _args.model:
    MODEL = _args.model
if _args.openai_api_key:
    OPENAI_API_KEY = _args.openai_api_key
if _args.base_url:
    BASE_URL = _args.base_url
if _args.overwrite:
    OVERWRITE = True
if _args.max_workers:
    MAX_WORKERS = _args.max_workers
if _args.stop_after:
    STOP_AFTER = _args.stop_after
if _args.ignore_processed_files:
    IGNORE_PROCESSED_FILES = True

OUTPUT_PREFIX = f"out_{OUT_ID}_{MODEL}_"

fp_systemprompt = os.path.abspath(PROMPT_FILE)
systemprompt = Path(fp_systemprompt).read_text(encoding="utf-8") # read system prompt as raw text

# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def _new_client():
    return OpenAI(
        api_key=OPENAI_API_KEY,
        base_url=BASE_URL,
    )


def api_call(systemprompt, message):
    client = _new_client()
    raw_response = client.chat.completions.with_raw_response.create(
        model=MODEL,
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
    #console.log(resonse.output_text) # js-syntax???
    #return response.choices[0].message.content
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


def _output_paths(filename, DIR_OUT=DIR_OUT, DIR_RAW=DIR_RAW):
    fp_dir_out = os.path.abspath(DIR_OUT)
    fp_dir_raw = os.path.abspath(DIR_RAW)
    fp_out = os.path.join(fp_dir_out, f"{OUTPUT_PREFIX}{filename}")
    fp_raw_out = os.path.join(fp_dir_raw, f"{OUTPUT_PREFIX}{filename.replace('.json', '_raw.json')}")
    return fp_dir_out, fp_dir_raw, fp_out, fp_raw_out


def _would_skip_file(filename, DIR_OUT=DIR_OUT, DIR_RAW=DIR_RAW):
    if OVERWRITE:
        return False
    _, _, fp_out, fp_raw_out = _output_paths(filename, DIR_OUT, DIR_RAW)
    return os.path.exists(fp_out) or os.path.exists(fp_raw_out)


def process_input_file(filename, input_dir, DIR_OUT=DIR_OUT, DIR_RAW=DIR_RAW, systemprompt=systemprompt):
    fp_in = os.path.abspath(os.path.join(input_dir, filename))

    if not os.path.exists(fp_in):
        raise FileNotFoundError(
            f"Input file not found: {fp_in}\n"
            "(use --input to specify an existing JSON file or directory)"
        )

    fp_dir_out, fp_dir_raw, fp_out, fp_raw_out = _output_paths(filename, DIR_OUT, DIR_RAW)

    if os.path.exists(fp_out) and not OVERWRITE:
        print(f"SKIP: {filename} \n-> output already exists: {fp_out}\n(use --overwrite or set OVERWRITE=1 to force)")
        return

    if os.path.exists(fp_raw_out) and not OVERWRITE:
        print(f"SKIP: {filename} \n-> raw output already exists: {fp_raw_out}\n(use --overwrite or set OVERWRITE=1 to force)")
        return

    module_text = Path(fp_in).read_text(encoding="utf-8") # read module JSON file as raw text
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

    os.makedirs(fp_dir_out, exist_ok=True)
    os.makedirs(fp_dir_raw, exist_ok=True)

    raw, usage_line, call_cost = api_call(systemprompt, message)
    # Save model text as-is for easier debugging (no extra JSON escaping).
    Path(fp_raw_out).write_text(raw, encoding="utf-8")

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
            "Inspect raw output for truncation or prompt non-compliance."
        )

    with open(fp_out, "w", encoding="utf-8") as f:
        json.dump(parsed_modules, f, indent=4, ensure_ascii=False)

    print(f"OK ({len(parsed_modules)} Module analysiert): {filename}")
    print(f"Output saved to: {os.path.relpath(fp_out)}")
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


if __name__ == "__main__":
    fp_input = os.path.abspath(INPUT_PATH)
    totals = {"files": 0, "modules": 0, "cost": 0.0, "cost_unknown": False}

    if os.path.isfile(fp_input):
        result = process_input_file(os.path.basename(fp_input), os.path.dirname(fp_input))
        _accumulate_stats(totals, result)
        _print_summary(totals)
    elif os.path.isdir(fp_input):
        input_dir = fp_input
        input_filenames = sorted(
            name
            for name in os.listdir(input_dir)
            if name.lower().endswith(".json")
        )
        if not input_filenames:
            raise ValueError(f"No JSON files found in input folder: {input_dir}")

        selected_filenames = input_filenames
        if STOP_AFTER is not None and IGNORE_PROCESSED_FILES:
            selected_filenames = [
                name
                for name in input_filenames
                if not _would_skip_file(name, DIR_OUT=DIR_OUT, DIR_RAW=DIR_RAW)
            ]

        if STOP_AFTER is not None:
            selected_filenames = selected_filenames[:STOP_AFTER]

        if not selected_filenames:
            print("No files selected for processing.")
        elif MAX_WORKERS == 1 or len(selected_filenames) == 1:
            for filename in selected_filenames:
                result = process_input_file(filename, input_dir)
                _accumulate_stats(totals, result)
            _print_summary(totals)
        else:
            errors = []
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                future_to_filename = {
                    executor.submit(process_input_file, filename, input_dir): filename
                    for filename in selected_filenames
                }
                for future in as_completed(future_to_filename):
                    filename = future_to_filename[future]
                    try:
                        _accumulate_stats(totals, future.result())
                    except Exception as exc:
                        errors.append((filename, exc))
                        print(f"ERROR: {filename} -> {exc}")

            _print_summary(totals)
            if errors:
                failed = ", ".join(name for name, _ in errors)
                raise RuntimeError(f"{len(errors)} file(s) failed: {failed}")
    else:
        raise FileNotFoundError(
            f"Input path not found: {fp_input}\n"
            "(use --input to point to an existing JSON file or a directory of JSON files)"
        )