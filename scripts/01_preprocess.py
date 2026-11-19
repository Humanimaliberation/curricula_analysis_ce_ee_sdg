"""
Zerlegt die Modullisten von Modulhandbüchern in Chunks und filtert die Einträge.

Die Modulliste-JSON-Datei hat die Struktur: 
{
    "studiengang": ..., 
    ...,
    "modules": [
        {"modulbezeichnung": "...", ...},
        {"modulbezeichnung": "...", ...},
        {...},
        ...,
        ],
    "modules_not_found": [...]
}.

Die Einträge der Liste "modules" werden nach einer Blacklist gefiltert, die Felder 
"studiengang" und "verwendung_andere_studiengaenge" werden zu einem Array
zusammengeführt.

Ausgabe: pro Chunk eine Datei <dir_out>/<basename>_c<n>of<N>.json. Dabei wird <n>
mit führenden Nullen auf die Stellenzahl von <N> aufgefüllt (z.B. c3of9, c03of12,
c003of312), damit alle Chunk-Dateien eines Modulhandbuchs gleich lange Namen haben
und sich in jedem Dateimanager korrekt alphanumerisch sortieren.

Die Einträge in "modules_not_found" werden nicht weiterverarbeitet, sondern nur
nach <dir_out>/nf/<basename>_nf.json protokolliert.
"""

import argparse
import json
import re
import os

from _common import REPO_ROOT, collect_input_paths, long_path

# ---------------------------------------------------------------------------
# Konfiguration (Default-Werte, über Kommandozeile mit argparse überschreibbar)
# ---------------------------------------------------------------------------

CHUNKSIZE = 10  # Anzahl der Module pro Chunk (für die spätere Verarbeitung mit LLM)

DIR_IN_DEFAULT = REPO_ROOT / "modules" / "selection"

# Keys, die NICHT in die einzelnen Modul-JSON-Dateien übernommen werden sollen.
BLACKLIST = {
    "seite",
    "modulverantwortung",
    "lehrende",
    "workload_stunden",
    "credits",
    "studiensemester",
    "dauer",
    "haeufigkeit_angebot",
    "kontaktzeit",
    "selbststudium",
    "lehrformen",
    "lehr_und_lernform",
    "besondere_teilnahmevoraussetzungen",
    "pruefungsvoraussetzungen",
    "pruefungsformen",
    "voraussetzungen_credits",
    "stellenwert_note",
    "lehr_und_lernformen",
    "ist_pflichtmodul",
    "vertiefungen",
    "literatur",
    "sonstige_informationen",
    # "verwendung_andere_studiengaenge",  # wird separat via merge_studiengaenge() verarbeitet
    # "studiengang",                      # wird separat via merge_studiengaenge() verarbeitet
    # Zusatzfelder, die nur bei der XML-Extraktion anfallen (00_xml2json.py):
    "modulnummer",
    "modulart",  # redundant zu "ist_pflichtmodul" (nur Werte "Pflichtfach"/"Wahlpflichtfach", geprueft ueber ganzen Korpus)
    "zuordnung_studiengang",  # redundant zu "studiengang" (im gesamten Korpus nie abweichend)
    "lehrveranstaltungen",  # Kursform-Liste (Vorlesung/Labor/...), kein Inhalt - wie "lehrformen" bereits ausgeschlossen
    "sws",  # i.d.R. redundant zu "kontaktzeit" (Ausnahme: fehlende Kontaktzeit-Angabe trotz vorhandenem sws, <0.2% der Module)
    "gruppengroesse",
    # Vorbefüllte Nachhaltigkeits-/SDG-Einschätzung: nicht ans LLM geben, da der
    # Systemprompt die Bewertung "ausschließlich" auf modulbezeichnung, inhalte
    # und qualifikationsziele stützen soll; außerdem je nach PO-Version komplett
    # fehlend oder nur mit Platzhaltern ("ggf. möglich", "keine") gefüllt, was zu
    # inkonsistenter Beeinflussung des Modells zwischen Modulen führen würde.
    "nachhaltigkeit_sdg",
}

def filter_module(module: dict, blacklist: set) -> dict:
    """Gibt eine Kopie von `module` zurück, ohne die Keys aus `blacklist`."""
    return {k: v for k, v in module.items() if k not in blacklist}


def merge_studiengaenge(module: dict) -> dict:
    """
    Führt die Felder "studiengang" (der Studiengang, zu dem die Modulliste
    gehört) und "verwendung_andere_studiengaenge" (kommagetrennter String,
    in dem oft "Studiengang <Name>" steht) zu einem einzigen Feld
    "studiengaenge" (Liste von Strings, ohne Duplikate) zusammen.

    Beide Ursprungsfelder werden aus dem zurückgegebenen dict entfernt.
    Ein leerer/fehlender Wert liefert einfach keinen Beitrag zur Liste.
    """
    module = dict(module)  # Kopie, um das Original nicht zu verändern

    studiengang = module.pop("studiengang", "") or ""
    andere = module.pop("verwendung_andere_studiengaenge", "") or ""

    studiengaenge = []

    if studiengang.strip():
        studiengaenge.append(studiengang.strip())

    if andere.strip():
        for teil in andere.split(","):
            teil = teil.strip()
            # "Studiengang "-Präfix entfernen, falls vorhanden (z.B. "Studiengang NE" -> "NE")
            teil = re.sub(r"^Studiengang\s+", "", teil)
            if teil:
                studiengaenge.append(teil)

    # Duplikate entfernen, Reihenfolge beibehalten
    seen = set()
    studiengaenge_dedup = []
    for sg in studiengaenge:
        if sg not in seen:
            seen.add(sg)
            studiengaenge_dedup.append(sg)

    module["studiengaenge"] = studiengaenge_dedup
    return module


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


def process_modulliste_file(fp_in: str, dir_out: str, blacklist: set = BLACKLIST,
                             chunksize: int = CHUNKSIZE) -> None:
    """
    Liest eine einzelne Modulliste-JSON-Datei ein und schreibt für jeden Chunk von
    Modulen aus "modules" eine gefilterte JSON-Datei nach:
        <dir_out>/<basename_ohne_endung>_c<n>of<N>.json
    (<n> mit führenden Nullen auf die Stellenzahl von <N>, siehe chunk_suffix()).
    """

    with open(long_path(fp_in), "r", encoding="utf-8") as f:
        data = json.load(f)

    studiengang = data.get("studiengang", "")
    modules = data.get("modules", [])
    modules_not_found = data.get("modules_not_found", [])

    basename = os.path.splitext(os.path.basename(fp_in))[0]
    dir_not_found = os.path.join(dir_out, "nf")
    os.makedirs(long_path(dir_out), exist_ok=True)

    print(f"[{basename}] Studiengang: {studiengang}")

    chunks = (len(modules) + chunksize - 1) // chunksize  # Gesamtzahl der Chunks (= <N>)
    for chunk, i in enumerate(range(0, len(modules), chunksize), start=1):
        chunk_modules = modules[i:i + chunksize]
        file_out = f"{basename}_{chunk_suffix(chunk, chunks)}.json"
        fp_out = os.path.abspath(os.path.join(dir_out, file_out))

        filtered_modules = [merge_studiengaenge(filter_module(m, blacklist)) for m in chunk_modules]

        with open(long_path(fp_out), "w", encoding="utf-8") as f_out:
            json.dump(filtered_modules, f_out, ensure_ascii=False, indent=2)
        
        print(f"  -> Chunk {chunk} von {chunks} geschrieben nach: {os.path.join(dir_out, file_out)}")

    if modules_not_found:
        # optional: separat protokollieren, welche Module nicht gefunden wurden
        os.makedirs(long_path(dir_not_found), exist_ok=True)
        fp_not_found = os.path.abspath(os.path.join(dir_not_found, f"{basename}_nf.json"))
        with open(long_path(fp_not_found), "w", encoding="utf-8") as f_out:
            json.dump(modules_not_found, f_out, ensure_ascii=False, indent=2)
        print(f"  -> {len(modules_not_found)} nicht gefundene Module protokolliert in "
              f"{fp_not_found}")


def process_all(input_paths, dir_out: str, blacklist: set = BLACKLIST,
                 chunksize: int = CHUNKSIZE) -> None:
    """Verarbeitet alle Modulliste-JSON-Dateien aus `input_paths` (Dateien und/oder Ordner)."""
    for fp_in in collect_input_paths(input_paths, pattern="*.json"):
        process_modulliste_file(os.path.abspath(fp_in), dir_out, blacklist, chunksize)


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
        help="Modulliste-JSON-Datei(en) und/oder Ordner damit."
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
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    # Alle Modullisten im Eingabeverzeichnis verarbeiten:
    process_all(args.input_paths, args.dir_out, chunksize=args.chunksize)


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
