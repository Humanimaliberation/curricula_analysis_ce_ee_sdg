"""
Send module JSON files together with a system prompt to an LLM via the OpenAI-compatible
API to evaluate the SDG/CE relevance of each module's content.

Processes either a single input file (--file) or all JSON files in the input directory
(--all-modules), writing the parsed results to DIR_OUT and the raw model responses to
DIR_RAW. Existing output files are skipped unless --overwrite is set.

Run `python <script-name> --help` for the full list of command line options.
"""

import argparse
import os
import json
from openai import OpenAI
from pathlib import Path


# ---------------------------------------------------------------------------
# Konfiguration
# ---------------------------------------------------------------------------

INPUT_MODE = "single"  # "single" or "all"
INPUT_FILE = "FH_SWF_Wirtschaftspsychologie_B_Sc_FPO19_11_2025_chunk_4_of_16.json" # ignored if INPUT_MODE == "all" or script is called with --all-modules
DIR_IN = "01_chunks_input"
DIR_OUT = "02_llm_output"
DIR_RAW = "02_llm_output_raw"

PROMPT_FILE = "systemprompt_ce_v0_7.md"  # Pfad zur Systemprompt-Datei, die an das LLM gesendet wird
OUT_ID = "ce_v0_7"  # frei wählbares Label für Output-Dateinamen; unabhängig von PROMPT_FILE von Hand aktuell halten

MODEL = "gpt-5-mini" # e.g. "gpt-5.5" # "gpt-5-mini" # "gpt-4o-mini" # "gpt-4o" # "gpt-4o-mini" # "gpt-4o" # "anthropic/claude-opus-4-8" # "anthropic/claude-sonett-4-6"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
BASE_URL = "https://hub.ki.fh-swf.de/v1" # uncomment if default endpoint is used

OVERWRITE = False # set to True to overwrite existing output files, or use --overwrite command line argument

# ---------------------------------------------------------------------------
# Kommandozeilenargumente
# ---------------------------------------------------------------------------

def _env_truthy(value):
    return str(value).strip().lower() in ("1", "true", "yes", "on")


_parser = argparse.ArgumentParser(
    description="Send module JSON files with a system prompt to the LLM API for SDG/CE relevance evaluation."
)
_mode_group = _parser.add_mutually_exclusive_group()

_mode_group.add_argument(
    "--all-modules",
    action="store_true",
    help=f"Iterate through all JSON files in {DIR_IN!r}, skipping files whose output already exists.",
)
_mode_group.add_argument(
    "--file",
    type=str,
    metavar="FILENAME",
    help=f"Process only FILENAME from {DIR_IN!r}. Default: {INPUT_FILE!r}.",
)
_parser.add_argument(
    "--dir-in",
    type=str,
    metavar="DIR_IN",
    help=f"Override the input directory DIR_IN containing JSON files. Default: {DIR_IN!r}.",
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
    help=f"Free-form label embedded in output filenames to tell runs apart (e.g. different prompts/models). Independent of --prompt. Default: {OUT_ID!r}.",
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
    help=f"Override the base URL for the API call. Default: {BASE_URL!r}.",
)
_parser.add_argument(
    "--overwrite",
    action="store_true",
    help="Overwrite an existing output file instead of skipping it. Can also be enabled via the OVERWRITE environment variable.",
)
_args = _parser.parse_args()

if _args.all_modules:
    INPUT_MODE = "all"
elif _args.file:
    INPUT_MODE = "single"
    INPUT_FILE = _args.file

if _args.dir_in:
    DIR_IN = _args.dir_in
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

OUTPUT_PREFIX = f"out_{OUT_ID}_{MODEL}_"

fp_systemprompt = os.path.abspath(PROMPT_FILE)
systemprompt = Path(fp_systemprompt).read_text(encoding="utf-8") # read system prompt as raw text

# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

client = OpenAI(
    api_key=OPENAI_API_KEY,
    base_url=BASE_URL if 'BASE_URL' in globals() else None
)

def api_call(systemprompt, message):
    response = client.chat.completions.create(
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
    #console.log(resonse.output_text) # js-syntax???
    #return response.choices[0].message.content
    raw = response.choices[0].message.content or ""
    if not raw.strip():
        raise ValueError("Empty model response.")
    return raw


def process_input_file(filename, DIR_IN=DIR_IN, DIR_OUT=DIR_OUT, DIR_RAW=DIR_RAW, systemprompt=systemprompt):
    fp_in = os.path.abspath(os.path.join(DIR_IN, filename))

    if not os.path.exists(fp_in):
        raise FileNotFoundError(f"Input file not found: {fp_in}\n(use --dir-in to specify a different input directory or --file to specify a different input file)")

    fp_dir_out = os.path.abspath(DIR_OUT)
    fp_dir_raw = os.path.abspath(DIR_RAW)
    fp_out = os.path.join(fp_dir_out, f"{OUTPUT_PREFIX}{filename}")
    fp_raw_out = os.path.join(fp_dir_raw, f"{OUTPUT_PREFIX}{filename.replace('.json', '_raw.json')}")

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

    raw = api_call(systemprompt, message)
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

    print(f"OK: {filename} -> {len(parsed_modules)} Module analysiert")
    print(f"Output saved to: {fp_out}")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    if INPUT_MODE == "single":
        process_input_file(INPUT_FILE)
    elif INPUT_MODE == "all":
        input_filenames = sorted(
            name
            for name in os.listdir(DIR_IN)
            if name.lower().endswith(".json")
        )
        if not input_filenames:
            raise ValueError(f"No JSON files found in input folder: {DIR_IN}")
        for filename in input_filenames:
            process_input_file(filename)
    else:
        raise ValueError("INPUT_MODE must be either 'single' or 'all'.")