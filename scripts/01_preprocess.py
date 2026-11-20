"""
Zerlegt die Modullisten von Modulhandbüchern in Chunks für die Bewertung durch das LLM.

Die Modulliste-JSON-Datei hat die Struktur:
{
    "studiengang": ...,
    ...,
    "modules": [
        {"modulbezeichnung": "...", ...},
        ...
        ],
    "modules_not_found": [...]
}.

Ans LLM gehen je Modul nur die Felder der Whitelist (siehe _modulindex.nutzlast):
`modul_id`, `modulbezeichnung`, `inhalte`, `qualifikationsziele`. Die Bewertungsprompts
stützen sich ausschließlich auf diese Felder; alle übrigen (Studiengang, Semester,
Modulgruppe, Personen, die vorbefüllte SDG-Angabe `nachhaltigkeit` aus HISinOne usw.)
werden nicht gesendet. `modul_id` ist die Inhaltskennung (`inhalt_id`, siehe
_modulindex.py), mit der 02/03 die Ergebnisse den Modulen zuordnen.

Zwei Modi:

- Standard: je Modulhandbuch eigene Chunks, <dir_out>/<basename>_c<n>of<N>.json. <n> wird
  mit führenden Nullen auf die Stellenzahl von <N> aufgefüllt (z.B. c3of9, c03of12), damit
  alle Chunk-Dateien eines Modulhandbuchs gleich lange Namen haben und sich korrekt sortieren.
- --dedup (experimentell): jedes inhaltsgleiche Modul nur einmal, über alle
  Modulhandbücher hinweg, <dir_out>/u_c<n>of<N>.json. Geteilte Modulhandbücher (gleiche
  mhb_id) werden nur einmal ausgewertet (Dokument-Alias), Module ohne Inhalte und
  Qualifikationsziele nicht gesendet. 03_postprocess.py verteilt die Ergebnisse anschließend
  über den Modulindex auf alle Verwendungen.

In beiden Modi steht der Modulindex unter <dir_out>/_modulindex/ (module.json,
verwendungen.csv, index_info.json). Ein Chunk-Ordner enthält immer nur einen Modus; liegen
dort schon Chunks des anderen Modus, bricht das Skript ab (neuen --run-tag verwenden).

Die Einträge in "modules_not_found" werden nicht weiterverarbeitet, sondern nur
nach <dir_out>/nf/<basename>_nf.json protokolliert.
"""

# 19.11.26: (Claude) v0.2 - Whitelist statt Blacklist (Felder `nachhaltigkeit`, `studiengaenge`,
#           Semesterangaben, Modulgruppe, his_unit_id, modul_url gingen bisher unbeabsichtigt mit);
#           `modul_id` je Modul; Modus --dedup; Modulindex unter _modulindex/

import argparse
import glob
import json
import os
import sys

from _common import REPO_ROOT, long_path
import _modulindex as mi

# ---------------------------------------------------------------------------
# Konfiguration (Default-Werte, über Kommandozeile mit argparse überschreibbar)
# ---------------------------------------------------------------------------

CHUNKSIZE = 10  # Anzahl der Module pro Chunk (für die spätere Verarbeitung mit LLM)

DIR_IN_DEFAULT = REPO_ROOT / "modules" / "selection"

DEDUP_BASISNAME = "u"  # Chunks im Modus --dedup: u_c<n>of<N>.json


def chunk_suffix(n: int, total: int) -> str:
    """
    Liefert das Dateinamen-Suffix für Chunk `n` von `total` im Format c<n>of<N>.

    `n` wird mit führenden Nullen auf die Stellenzahl von `total` aufgefüllt:
        chunk_suffix(3, 9)    -> "c3of9"
        chunk_suffix(3, 12)   -> "c03of12"
        chunk_suffix(3, 312)  -> "c003of312"
    """
    width = len(str(total))
    return f"c{n:0{width}d}of{total}"


def _schreibe_json(fp, daten):
    with open(long_path(fp), "w", encoding="utf-8") as f_out:
        json.dump(daten, f_out, ensure_ascii=False, indent=2)


def _protokolliere_nicht_gefundene(basename, modules_not_found, dir_out):
    if not modules_not_found:
        return
    dir_not_found = os.path.join(dir_out, "nf")
    os.makedirs(long_path(dir_not_found), exist_ok=True)
    fp_not_found = os.path.abspath(os.path.join(dir_not_found, f"{basename}_nf.json"))
    _schreibe_json(fp_not_found, modules_not_found)
    print(f"  -> {len(modules_not_found)} nicht gefundene Module protokolliert in {fp_not_found}")


def _schreibe_chunks(basename, nutzlasten, dir_out, chunksize):
    chunks = (len(nutzlasten) + chunksize - 1) // chunksize  # Gesamtzahl der Chunks (= <N>)
    for chunk, i in enumerate(range(0, len(nutzlasten), chunksize), start=1):
        file_out = f"{basename}_{chunk_suffix(chunk, chunks)}.json"
        _schreibe_json(os.path.abspath(os.path.join(dir_out, file_out)), nutzlasten[i:i + chunksize])
    return chunks


def pruefe_modus(dir_out, dedup: bool):
    """
    Bricht ab, wenn dir_out schon Chunks des anderen Modus enthält: 02 würde sonst beide
    Sorten senden (doppelte Kosten) und 03 könnte sie nicht eindeutig zuordnen.
    """
    vorhanden = [os.path.basename(p) for p in glob.glob(os.path.join(str(dir_out), "*_c*of*.json"))]
    dedup_chunks = [n for n in vorhanden if n.startswith(DEDUP_BASISNAME + "_c")]
    andere = [n for n in vorhanden if not n.startswith(DEDUP_BASISNAME + "_c")]
    konflikt = andere if dedup else dedup_chunks
    if konflikt:
        modus = "je Modulhandbuch" if dedup else "--dedup"
        sys.exit(f"FEHLER: {dir_out} enthält bereits {len(konflikt)} Chunk(s) im Modus {modus} "
                 f"(z.B. {konflikt[0]}). Bitte einen neuen Ausgabeordner (run.py: neuer --run-tag) verwenden "
                 "oder die vorhandenen Chunks entfernen.")


def process_modulliste_file(datei: dict, dir_out: str, chunksize: int = CHUNKSIZE) -> None:
    """
    Modus je Modulhandbuch: schreibt für jeden Chunk von Modulen aus "modules" eine
    Datei <dir_out>/<basename>_c<n>of<N>.json mit den Nutzlasten (Whitelist + modul_id).
    """
    data = datei["daten"]
    basename = datei["stamm"]
    modules = data.get("modules", [])
    print(f"[{basename}] Studiengang: {data.get('studiengang', '')}")

    nutzlasten = [mi.nutzlast(m, mi.inhalt_id(m)) for m in modules if isinstance(m, dict)]
    if len(nutzlasten) != len(modules):
        print(f"  WARNUNG: {len(modules) - len(nutzlasten)} Einträge in 'modules' sind keine Objekte, übersprungen.")
    chunks = _schreibe_chunks(basename, nutzlasten, dir_out, chunksize)
    print(f"  -> {chunks} Chunk(s) geschrieben")
    _protokolliere_nicht_gefundene(basename, data.get("modules_not_found", []), dir_out)


def process_dedup(dateien, aliase, dir_out: str, chunksize: int = CHUNKSIZE):
    """
    Modus --dedup: bildet den Modulindex und schreibt jede zu bewertende Einheit genau
    einmal in die Chunks <dir_out>/u_c<n>of<N>.json (Reihenfolge des ersten Vorkommens).
    Gibt den Index zurück.
    """
    index = mi.baue_index(dateien, aliase)
    module = index["module"]
    zu_bewerten = [k for k in index["reihenfolge"] if not module[k]["ohne_beschreibung"]]
    nutzlasten = [mi.nutzlast(module[k], k) for k in zu_bewerten]
    chunks = _schreibe_chunks(DEDUP_BASISNAME, nutzlasten, dir_out, chunksize)
    print(f"[--dedup] {len(nutzlasten)} Einheiten in {chunks} Chunk(s) geschrieben "
          f"({DEDUP_BASISNAME}_c..of{chunks}.json)")
    for d in dateien:
        _protokolliere_nicht_gefundene(d["stamm"], d["daten"].get("modules_not_found", []), dir_out)
    return index


def process_all(input_paths, dir_out: str, chunksize: int = CHUNKSIZE, dedup: bool = False) -> None:
    """Verarbeitet alle Modulliste-JSON-Dateien aus `input_paths` (Dateien und/oder Ordner)."""
    os.makedirs(long_path(dir_out), exist_ok=True)
    pruefe_modus(dir_out, dedup)

    dateien, meldungen = mi.lade_modullisten(input_paths)
    for text in meldungen:
        print(f"WARNUNG: {text}")

    aliase, alias_meldungen = mi.dokument_aliase(dateien) if dedup else ({}, [])
    if dedup:
        index = process_dedup(dateien, aliase, dir_out, chunksize)
    else:
        for datei in dateien:
            process_modulliste_file(datei, dir_out, chunksize)
        index = mi.baue_index(dateien)

    dir_index = os.path.join(dir_out, mi.INDEX_ORDNER)
    mi.schreibe_index(index, dir_index, {"modus": "dedup" if dedup else "je_modulhandbuch", "chunksize": chunksize})
    print()
    print(mi.kennzahlen_text(mi.kennzahlen(index)))
    for stamm, quelle in sorted(index["aliase"].items()):
        print(f"Dokument-Alias: {stamm} -> Module aus {quelle}")
    for text in alias_meldungen:
        print(f"WARNUNG: {text}")
    print(f"Modulindex: {dir_index}")


# ---------------------------------------------------------------------------
# Optional: DataFrame für Analysen (z.B. wenn man alle Module tabellarisch
# betrachten möchte). Kein Ersatz für die Filterung oben, aber praktisch für
# schnelle Auswertungen ("wie viele Credits hat jedes Modul" etc.).
# ---------------------------------------------------------------------------

def modules_to_dataframe(fp_in: str):
    import pandas as pd

    with open(fp_in, "r", encoding="utf-8") as f:
        data = json.load(f)

    # json_normalize "flacht" die Liste aus dicts sauber in Zeilen/Spalten,
    # auch wenn einzelne Felder verschachtelt sind (z.B. modulverantwortung.full_name)
    df = pd.json_normalize(data["modules"])
    return df


# ---------------------------------------------------------------------------
# Beispielaufruf
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-i", "--input",
        dest="input_paths",
        nargs="+",
        default=[DIR_IN_DEFAULT],
        help="Modulliste-JSON-Datei(en) und/oder Ordner damit. "
        f"Default: {os.path.relpath(DIR_IN_DEFAULT)}",
    )
    parser.add_argument(
        "-o", "--output",
        dest="dir_out",
        required=True,
        help="Zielverzeichnis für die erzeugten Chunk-JSON-Dateien",
    )
    parser.add_argument(
        "-c", "--chunksize",
        dest="chunksize",
        type=int,
        default=CHUNKSIZE,
        help="Anzahl der Module pro Chunk",
    )
    parser.add_argument(
        "--dedup",
        action="store_true",
        help="Experimentell: jedes inhaltsgleiche Modul nur einmal bewerten (Chunks u_c<n>of<N>.json); "
             "03_postprocess.py --dedup verteilt die Ergebnisse auf alle Verwendungen",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    # Alle Modullisten im Eingabeverzeichnis verarbeiten:
    process_all(args.input_paths, args.dir_out, chunksize=args.chunksize, dedup=args.dedup)


# NOTES

####JSON_FILE = "out/out_v9.0_Sonnet_5_High_FH_SWF_Wirtschaftspsychologie_B_Sc_FPO19_11_2025.json"
####fp = os.path.abspath(JSON_FILE)
####
####df = pd.read_json(fp)
####
####df_kreisel_geq3 = df[:]["kreisel_relevanz"] >= 3



# SYNTAX HIGHLIGHTING OF DOCSTRINGS

##import inspect
##import re
##from pygments import highlight
##from pygments.lexers import PythonConsoleLexer, PythonLexer
##from pygments.formatters import TerminalTrueColorFormatter
##import pandas as pd # for example usage in pyhelp
##
##def pyhelp1(obj, style="monokai"):
##    """Print obj's docstring with its >>> code examples syntax-highlighted."""
##    doc = inspect.getdoc(obj) or "(no docstring)"
##    fmt = TerminalTrueColorFormatter(style=style)
##    console_lexer = PythonConsoleLexer()
##    # Split into blocks: consecutive >>>/... lines vs everything else
##    lines = doc.splitlines()
##    block = []
##    in_code = False
##    out = []
##    def flush():
##        if not block:
##            return
##        text = "\n".join(block) + "\n"
##        if in_code:
##            out.append(highlight(text, console_lexer, fmt))
##        else:
##            out.append(text)
##        block.clear()
##    for line in lines:
##        is_code_line = line.lstrip().startswith((">>>", "..."))
##        if is_code_line != in_code:
##            flush()
##            in_code = is_code_line
##        block.append(line)
##    flush()
##    print("".join(out))
##
##pyhelp1(pd.read_json)
