#!/usr/bin/env python3
"""
Orchestrates the module_fhswf pipeline end to end: preprocess -> one
02_process.py stage per --prompt -> postprocess (merging all prompt stages
in order) -> dashboard. Each step also remains runnable standalone via
scripts/NN_*.py --help.

Everything produced by one invocation is written under output/run_<run-tag>/
(default run-tag: a timestamp), alongside a run_info.json manifest recording
what was run - so the folder name itself doesn't need to carry every detail.
Re-using the same --run-tag on a later call lets you re-run just a later
step (e.g. --steps 4 to rebuild the dashboard) against that run's existing
intermediate output.

Steps:
  0 - curate modules/selection/ from modules/json/ with metadata from studiengaenge.db
      (scripts/00_auswahl_modulhandbuecher.py). Rarely re-run, opt-in only.
  1 - chunk module data into output/run_<run-tag>/01_chunks/
  2 - one LLM-process call per --prompt, into output/run_<run-tag>/02_llm/<prompt-tag>/
  3 - merge all prompt stages onto the module data, into output/run_<run-tag>/03_modules_rated/
  4 - build the HTML dashboard, into output/run_<run-tag>/04_dashboard/

--run-tag names only the top-level output/run_<run-tag>/ directory for this invocation.
--prompt-tag names the per-prompt subfolder 02_llm/<prompt-tag>/ (e.g. 'ce_v0_9'); the two
are independent so a run folder and a prompt label never collide or get confused. Without
--prompt-tag it is derived from the prompt file name 'prompt_<tag>.md'; a file name that
doesn't follow this pattern gets its position in --prompt instead (02_llm/1/, 02_llm/2/, ...).
Result files carry the chunk's own name (e.g. 02_llm/ce_v0_9/cid_256_doc_d01_c01of11.json),
neither prompt tag nor model: every prompt gets its own folder, and a different --model
needs a new --run-tag (02 warns if a second prompt or model writes into the same folder).

Step 0 always writes to modules/selection/ regardless of --modules (it isn't part of the
per-run output and has its own -o/--output if you need it elsewhere - call
scripts/00_auswahl_modulhandbuecher.py directly for that).

Steps 2 and 3 need at least one of --prompt / --prompt-tag (step 2 needs the
actual prompt file; step 3 only needs the tag to find the matching
02_llm/<prompt-tag>/ subfolder, e.g. when re-running steps 3-4 with the
same --run-tag as an earlier invocation that already ran step 2).

Batch mode (--batch): step 2 uses scripts/02_batch.py (OpenAI Batch API, typically
50 % cheaper, results within 24 h) instead of scripts/02_process.py. The run then
spans several invocations of the same command (same --run-tag, which is
required): each call first collects finished batches, then submits only chunks
that still have no result and aren't pending, and runs steps 3/4 only once
nothing is pending anymore. Nothing needs to keep running in between.

Examples:
  python run.py --prompt prompts/prompt_ce_v0_10_2.md prompts/prompt_sdg_v0_10_2.md --model gpt-6-luna --max-workers 25 --dedup
  python run.py --run-tag demo --prompt prompts/prompt_ce_v0_10_2.md --stop-after 5 --dry-run
  python run.py --run-tag demo --steps 4   # rebuild just the dashboard for an existing run
  python run.py --run-tag full --batch --prompt prompts/prompt_ce_v0_10_2.md prompts/prompt_sdg_v0_10_2.md
  python run.py --run-tag full --batch --steps 2,3,4 --prompt ...   # later: collect, then steps 3/4

Deduplication (--dedup, experimental feature, recommended): 
step 1 chunks every content-identical module only once across all module handbooks 
(01_chunks/u_c<n>of<N>.json; shared handbooks are evaluated once),
step 3 distributes each result to all its uses. Roughly halves the API calls for the full selection. 
Use a new --run-tag: a chunk folder holds only one mode. 
See scripts/_modulindex.py and the companion document (section 10).

Step 2 spends real API budget, so it asks for confirmation first (showing how many chunks
are about to be sent) unless -y/--yes is given - handy for unattended/scripted runs.

University profile (--hochschulprofil, default: hochschulprofil.toml in the repo root): everything
university-specific in steps 1-4 (LLM endpoint and model, file names, module numbers, identifiers and
faculties of the study programmes, dashboard title); see scripts/_konfiguration.py and the README.
run.py passes it on to every step via the environment variable HOCHSCHULPROFIL. Step 0 is specific to
the FH SWF data sources and doesn't read it.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import _konfiguration as konf  # noqa: E402
from _common import derive_prompt_id, pending_batch_files, write_run_info  # noqa: E402

SCRIPTS_DIR = REPO_ROOT / "scripts"
ALL_STEPS = (0, 1, 2, 3, 4)


def _positive_int(value):
    ivalue = int(value)
    if ivalue < 1:
        raise argparse.ArgumentTypeError(f"Expected a positive integer, got: {value!r}")
    return ivalue


def _parse_steps(value: str):
    try:
        steps = sorted({int(s) for s in value.split(",") if s.strip()})
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"--steps must be a comma-separated list of integers, got: {value!r}"
        ) from exc
    if any(s not in ALL_STEPS for s in steps):
        raise argparse.ArgumentTypeError(f"--steps may only contain values from {ALL_STEPS}")
    return steps


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--run-tag", metavar="TAG",
        help="Name for this run's output/run_<TAG>/ directory (default: a timestamp). Only labels "
             "the top-level run folder, never the per-prompt subfolders (see --prompt-tag).",
    )
    parser.add_argument(
        "--steps", type=_parse_steps, default=[1, 2, 3, 4], metavar="LIST",
        help="Comma-separated subset of 0,1,2,3,4 to run (default: 1,2,3,4). Step 0 curates "
             "modules/selection/ and is rarely needed on every run, so it's opt-in.",
    )
    parser.add_argument(
        "--modules", nargs="+", default=None, metavar="PATH",
        help="Steps 1 and 3: module-data file(s)/directories to read the module lists from "
             "(default: modules/selection/).",
    )
    parser.add_argument(
        "--prompt", nargs="+", default=[], metavar="PROMPT_FILE",
        help="Step 2: one or more system prompt files; each is sent to the LLM as its own "
             "call, producing its own 02_llm/<prompt-tag>/ subfolder.",
    )
    parser.add_argument(
        "--prompt-tag", nargs="+", default=[], metavar="TAG",
        help="Label(s) for --prompt, same order: used as the 02_llm/<prompt-tag>/ subfolder "
             "name. Missing entries are derived from the prompt filename (e.g. "
             "'prompt_ce_v0_9.md' -> 'ce_v0_9'); a filename not following 'prompt_<tag>.md' "
             "gets its position in --prompt (1, 2, ...). Can also be given alone, without "
             "--prompt, to point step 3 at an existing run's 02_llm/ subfolders without "
             "re-calling the LLM.",
    )
    parser.add_argument(
        "--model", metavar="MODEL",
        help="Step 2 only: LLM model used for the API calls, e.g. 'gpt-6-luna' or 'gpt-5-mini' "
             "(default: [llm] modell in the university profile).",
    )
    parser.add_argument(
        "--openai-api-key", metavar="KEY",
        help="Step 2 only: forwarded to scripts/02_process.py's --openai-api-key, overriding "
             "the OPENAI_API_KEY environment variable. Never printed here to avoid leaking secrets.",
    )
    parser.add_argument(
        "--base-url", metavar="URL",
        help="Step 2 only: forwarded to scripts/02_process.py's --base-url, overriding the "
             "OPENAI_API_BASE_URL environment variable (falls back to [llm] base_url in the university profile).",
    )
    parser.add_argument(
        "--dedup", action="store_true",
        help="Steps 1 and 3 (experimental): evaluate every content-identical module only once and "
             "distribute the result to all module handbooks using it (forwarded as --dedup).",
    )
    parser.add_argument(
        "--chunksize", type=_positive_int, metavar="N",
        help="Step 1 only: number of modules per chunk sent to the LLM in one call "
             "(default: scripts/01_preprocess.py's own default).",
    )
    parser.add_argument(
        "--max-workers", type=_positive_int, metavar="N",
        help="Step 2 only (the only step making API calls): number of chunks to send to the "
             "LLM in parallel. Use 1 (default) for sequential processing.",
    )
    parser.add_argument(
        "--stop-after", type=_positive_int, metavar="N",
        help="Step 2 only: stop each prompt stage after at most N chunks, e.g. for a cheap "
             "test call before committing to the full API budget.",
    )
    parser.add_argument(
        "--overwrite", action="store_true",
        help="Step 2 only: re-send chunks whose output already exists. (Step 3 always "
             "rewrites 03_modules_rated/; step 0 is not affected, see its --clean.)",
    )
    parser.add_argument(
        "--save-raw", action="store_true",
        help="Step 2 only: also keep each call's raw, unparsed model response, under "
             "02_llm/<prompt-tag>/_raw/ (useful for debugging a flaky prompt/model).",
    )
    parser.add_argument(
        "--keep-merged-chunks", action="store_true",
        help="Step 3 only: also save the re-assembled (but not yet metadata-enriched) chunks "
             "per prompt stage, under 03_modules_rated/_merged_chunks/<prompt-tag>/.",
    )
    parser.add_argument(
        "--remove-names", action="store_true",
        help="Step 3: remove the names of module coordinators and lecturers from 03_modules_rated/ "
             "(JSON and CSV; forwarded as --ohne-personen). The dashboard omits them anyway.",
    )
    parser.add_argument(
        "--hochschulprofil", metavar="PATH",
        help="University profile for steps 1-4 (default: hochschulprofil.toml in the repo root, or the "
             "environment variable HOCHSCHULPROFIL); passed on to every step. See scripts/_konfiguration.py.",
    )
    parser.add_argument(
        "--dashboard-title", metavar="TITLE",
        help="Step 4 only: page title for the dashboard (forwarded as --titel; default: [dashboard] titel "
             "in the university profile).",
    )
    parser.add_argument(
        "--dashboard-with-names", action="store_true",
        help="Step 4 only: show module coordinators and lecturers in the dashboard "
             "(forwarded as --mit-personen; default: omitted).",
    )
    parser.add_argument(
        "--dashboard-merge-variants", action="store_true",
        help="Step 4 only: start the dashboard with variants merged (similar versions of a module count as "
             "one module, shown with the most frequent version; switchable in the dashboard; forwarded as "
             "--varianten-zusammen; default: separate).",
    )
    parser.add_argument(
        "--dashboard-without-prompts", action="store_true",
        help="Step 4 only: don't embed the prompts (file name, SHA-256, text) in the dashboard "
             "footer (forwarded as --ohne-prompts; default: embedded).",
    )
    # step 0 only:
    parser.add_argument(
        "--json-dir-in", metavar="PATH",
        help="Step 0 only: input directory for module JSON files (default: modules/json/).",
    )
    parser.add_argument(
        "--selection-dir", metavar="PATH",
        help="Step 0 only: output directory for selected module handbooks (default: modules/selection/).",
    )
    parser.add_argument(
        "--db", metavar="PATH",
        help="Step 0 only: path to the database file (default: modules/studiengaenge.db).",
    )
    parser.add_argument(
        "--batch", action="store_true",
        help="Step 2 via the Batch API (scripts/02_batch.py) instead of synchronous calls: "
             "typically 50 %% cheaper, results within 24 h. Needs --run-tag; repeat the same "
             "command later to collect the results and continue with steps 3/4.",
    )
    parser.add_argument(
        "--batch-routing", choices=["none", "header", "managed"], metavar="MODE",
        help="Step 2 with --batch only: forwarded as 02_batch.py --routing (how a LiteLLM "
             "proxy routes uploaded batch files: none | header | managed).",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print the planned command for each step without running it.",
    )
    parser.add_argument(
        "-y", "--yes", action="store_true",
        help="Skip the confirmation prompt before step 2 (the only step that spends API "
             "budget) - e.g. for unattended/scripted runs. Like 'apt -y'.",
    )
    args = parser.parse_args()

    if args.run_tag and ("/" in args.run_tag or "\\" in args.run_tag):
        parser.error("--run-tag must be a plain name, not a path")

    n_prompts = len(args.prompt)
    if len(args.prompt_tag) > n_prompts and n_prompts > 0:
        parser.error("--prompt-tag has more entries than --prompt")

    prompt_tags = list(args.prompt_tag)
    prompt_labels = list(args.prompt_tag)  # shown in the dashboard footer (step 4)
    for position, prompt_path in enumerate(args.prompt[len(args.prompt_tag):], start=len(args.prompt_tag) + 1):
        tag = derive_prompt_id(prompt_path)
        if tag is None:
            tag = str(position)
            print(f"Note: '{Path(prompt_path).name}' doesn't follow 'prompt_<tag>.md'; using "
                  f"prompt tag '{tag}' (folder 02_llm/{tag}/). Pass --prompt-tag to name it.")
            prompt_labels.append(Path(prompt_path).stem)
        else:
            prompt_labels.append(tag)
        prompt_tags.append(tag)
    if len(set(prompt_tags)) != len(prompt_tags):
        parser.error(f"--prompt-tag values collide, pass --prompt-tag explicitly to disambiguate: {prompt_tags}")

    if 2 in args.steps and not args.prompt:
        parser.error("--prompt is required when step 2 is included")
    if args.batch and not args.run_tag:
        parser.error("--batch needs an explicit --run-tag: the same command is repeated later "
                     "to collect the results into the same output/run_<run-tag>/ folder")
    if args.batch and args.overwrite:
        parser.error("--overwrite can't be combined with --batch (repeating the command would "
                     "resubmit everything each time); use a new --run-tag instead, or call "
                     "scripts/02_batch.py submit --overwrite directly")
    if args.batch_routing and not args.batch:
        parser.error("--batch-routing only applies together with --batch")
    if (2 in args.steps or 3 in args.steps) and not prompt_tags:
        parser.error("need at least one of --prompt / --prompt-tag when step 2 or 3 is included")

    args.prompt_tags = prompt_tags
    args.prompt_labels = prompt_labels
    return args


def _display(value) -> str:
    """Best-effort relative-path rendering for the printed '$ ...' preview only.
    The actual argv passed to subprocess.run() is never touched - it stays
    absolute, since each step runs as a subprocess inheriting whatever CWD the
    caller happened to invoke run.py from, not necessarily the repo root."""
    if "://" in str(value):
        return str(value)  # e.g. --base-url: not a path, don't mangle it via Path()
    try:
        return str(Path(value).resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(value)


def _run(cmd, dry_run):
    parts = [_display(c) for c in cmd]
    for i, part in enumerate(parts[:-1]):
        if part == "--openai-api-key":
            parts[i + 1] = "***"  # never print the API key, even in --dry-run previews
    printable = " ".join(parts)
    print(f"$ {printable}")
    if dry_run:
        return
    result = subprocess.run(cmd)
    if result.returncode != 0:
        raise SystemExit(f"Command failed (exit {result.returncode}): {printable}")


def _confirm_step_2(dir_chunks: Path, n_prompts: int, stop_after, model, assume_yes: bool, dry_run: bool,
                    batch: bool = False):
    """Asks for confirmation before step 2 (the only step spending API budget), unless
    --dry-run (nothing will run anyway) or -y/--yes (explicitly pre-approved) was given."""
    if dry_run or assume_yes:
        return

    total_chunks = len(list(dir_chunks.glob("*.json"))) if dir_chunks.is_dir() else 0
    per_stage = total_chunks if stop_after is None else min(total_chunks, stop_after)

    print(f"Step 2 will send up to {per_stage} chunk(s) per prompt to the LLM API "
          f"({n_prompts} prompt(s) -> up to {per_stage * n_prompts} call(s) total, "
          f"model: {konf.llm_modell(model)}, endpoint: {konf.llm_base_url() or 'OpenAI default'}).")
    if batch:
        print("Batch mode: finished batches are collected first; only chunks without a result "
              "and not already pending are submitted (Batch API pricing, results within 24 h).")
    if stop_after is None:
        print("No --stop-after given, so this is NOT limited to a small test batch.")
    print("This spends real API budget.")

    if not sys.stdin.isatty():
        raise SystemExit("Refusing to prompt for confirmation in a non-interactive terminal. "
                          "Pass -y/--yes to proceed without prompting.")
    if input("Proceed? [y/N]: ").strip().lower() not in ("y", "yes"):
        raise SystemExit("Aborted.")


def _rerun_command(steps) -> str:
    """The current command line with --steps replaced, API key masked: printed as the next call in batch mode."""
    argv, skip_next = [], False
    for arg in sys.argv[1:]:
        if skip_next:
            skip_next = False
            continue
        if arg in ("--steps", "--openai-api-key"):
            skip_next = True
            if arg == "--openai-api-key":
                argv += [arg, "***"]
            continue
        if arg.startswith("--steps="):
            continue
        argv.append(arg)
    argv += ["--steps", ",".join(str(s) for s in steps)]
    return "python run.py " + " ".join(a if a == "***" else shlex.quote(a) for a in argv)


def main():
    args = parse_args()

    # University profile: check it before any step runs; the environment variable passes it on to the steps
    try:
        if args.hochschulprofil:
            konf.setze_hochschulprofil(args.hochschulprofil)
        profil = konf.hochschulprofil()
    except konf.KonfigurationsFehler as exc:
        raise SystemExit(f"ERROR: {exc}")

    run_tag = args.run_tag or time.strftime("%Y%m%d_%H%M")
    output_root = REPO_ROOT / "output" / f"run_{run_tag}"

    dir_chunks = output_root / "01_chunks"
    dir_llm = output_root / "02_llm"
    dir_rated = output_root / "03_modules_rated"
    dir_dashboard = output_root / "04_dashboard"

    print(f"Run-Tag: {run_tag}")
    print(f"Output:  {output_root}")
    print(f"Steps:   {','.join(str(s) for s in args.steps)}")
    print(f"Profile: {profil['datei'] or 'none (neutral defaults)'}"
          + (f" ({profil['hochschule']})" if profil["hochschule"] else ""))
    print()

    if 0 in args.steps:
        cmd = [sys.executable, str(SCRIPTS_DIR / "00_auswahl_modulhandbuecher.py")]
        if args.db:
            cmd += ["--db", args.db]
        if args.json_dir_in:
            cmd += ["--json-dir", args.json_dir_in]
        if args.selection_dir:
            cmd += ["--output", args.selection_dir]
        _run(cmd, args.dry_run)
        print()

    if 1 in args.steps:
        cmd = [sys.executable, str(SCRIPTS_DIR / "01_preprocess.py"), "-o", str(dir_chunks)]
        if args.modules:
            cmd += ["-i", *args.modules]
        if args.chunksize:
            cmd += ["-c", str(args.chunksize)]
        if args.dedup:
            cmd += ["--dedup"]
        _run(cmd, args.dry_run)
        print()

    if 2 in args.steps and args.batch:
        _confirm_step_2(dir_chunks, len(args.prompt), args.stop_after, args.model, args.yes, args.dry_run,
                        batch=True)
        if args.max_workers:
            print("Note: --max-workers has no effect with --batch (the provider schedules the requests).")
        for prompt_path, tag in zip(args.prompt, args.prompt_tags):
            common = ["-o", str(dir_llm / tag)]
            if args.openai_api_key:
                common += ["--openai-api-key", args.openai_api_key]
            if args.base_url:
                common += ["--base-url", args.base_url]
            # 1) collect whatever has finished since the last call (no-op without pending batches)
            _run([sys.executable, str(SCRIPTS_DIR / "02_batch.py"), "collect", *common], args.dry_run)
            # 2) submit chunks that still have no result and aren't pending (no-op if none)
            cmd = [
                sys.executable, str(SCRIPTS_DIR / "02_batch.py"), "submit", *common,
                "-i", str(dir_chunks),
                "--prompt", prompt_path,
                "--tag", tag,
            ]
            if args.model:
                cmd += ["--model", args.model]
            if args.stop_after:
                cmd += ["--stop-after", str(args.stop_after)]
            if args.save_raw:
                cmd += ["--save-raw"]
            if args.batch_routing:
                cmd += ["--routing", args.batch_routing]
            _run(cmd, args.dry_run)
            print()

    elif 2 in args.steps:
        _confirm_step_2(dir_chunks, len(args.prompt), args.stop_after, args.model, args.yes, args.dry_run)
        for prompt_path, tag in zip(args.prompt, args.prompt_tags):
            cmd = [
                sys.executable, str(SCRIPTS_DIR / "02_process.py"),
                "-i", str(dir_chunks),
                "-o", str(dir_llm / tag),
                "--prompt", prompt_path,
                "--tag", tag,
            ]
            if args.model:
                cmd += ["--model", args.model]
            if args.openai_api_key:
                cmd += ["--openai-api-key", args.openai_api_key]
            if args.base_url:
                cmd += ["--base-url", args.base_url]
            if args.max_workers:
                cmd += ["--max-workers", str(args.max_workers)]
            if args.stop_after:
                cmd += ["--stop-after", str(args.stop_after)]
            if args.overwrite:
                cmd += ["--overwrite"]
            if args.save_raw:
                cmd += ["--save-raw"]
            _run(cmd, args.dry_run)
            print()

    # Results still out at the Batch API: steps 3/4 would work on incomplete data.
    pending = {}
    if not args.dry_run and (3 in args.steps or 4 in args.steps):
        pending = {tag: len(pending_batch_files(dir_llm / tag)) for tag in args.prompt_tags}
        pending = {tag: n for tag, n in pending.items() if n}
    deferred = []
    if pending:
        summary = ", ".join(f"{tag}: {n} chunk(s)" for tag, n in pending.items())
        if args.batch:
            deferred = [s for s in args.steps if s in (3, 4)]
            print(f"Batches still in progress ({summary}). Steps {','.join(map(str, deferred))} "
                  "deferred until all results are in.")
            print("This machine may be switched off now. Check progress with:")
            for tag in pending:
                print(f"  python scripts/02_batch.py status -o {_display(dir_llm / tag)}")
            print("Continue later (collects the results, then runs the remaining steps):")
            print(f"  {_rerun_command([2] + deferred)}")
            if args.openai_api_key:
                print("  (replace *** with your API key, or set OPENAI_API_KEY instead)")
            print()
        else:
            print(f"WARNING: Batch API results still pending ({summary}); "
                  "steps 3/4 will see incomplete data. Use --batch to collect them first.")
            print()

    if 3 in args.steps and 3 not in deferred:
        cmd = [
            sys.executable, str(SCRIPTS_DIR / "03_postprocess.py"),
            "-d", *[str(dir_llm / tag) for tag in args.prompt_tags],
            "-o", str(dir_rated),
        ]
        if args.modules:
            cmd += ["-i", *args.modules]
        if args.keep_merged_chunks:
            cmd += ["--keep-merged-chunks"]
        if args.remove_names:
            cmd += ["--ohne-personen"]
        if args.dedup:
            cmd += ["--dedup"]
        _run(cmd, args.dry_run)
        print()

    if 4 in args.steps and 4 not in deferred:
        cmd = [
            sys.executable, str(SCRIPTS_DIR / "04_dashboard.py"),
            "-i", str(dir_rated),
            "-o", str(dir_dashboard),
        ]
        if args.prompt_labels:
            cmd += ["--prompt-version", *args.prompt_labels]
        if args.dashboard_title:
            cmd += ["--titel", args.dashboard_title]
        if args.dashboard_with_names:
            cmd += ["--mit-personen"]
        if args.dashboard_without_prompts:
            cmd += ["--ohne-prompts"]
        if args.dashboard_merge_variants:
            cmd += ["--varianten-zusammen"]
        _run(cmd, args.dry_run)
        print()

    if not args.dry_run:
        write_run_info(output_root, {
            "run_tag": run_tag,
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "steps": args.steps,
            "modules_input": [str(p) for p in args.modules] if args.modules else ["modules/selection"],
            "prompts": [
                {"path": str(p), "tag": t} for p, t in zip(args.prompt, args.prompt_tags)
            ],
            "model": args.model,
            "chunksize": args.chunksize,
            "llm_mode": "batch" if args.batch else "sync",
            "dedup": bool(args.dedup),
            "hochschulprofil": profil["datei"],
            "steps_deferred": deferred,
        })
        print(f"run_info.json geschrieben nach: {output_root / 'run_info.json'}")


if __name__ == "__main__":
    main()
