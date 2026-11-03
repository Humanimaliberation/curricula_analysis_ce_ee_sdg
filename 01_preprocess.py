"""
Zerlegt die Modullisten von Modulhandbüchern in Chunks und filtert die Einträge.

Die Modulliste-JSON-Datei hat die Struktur: 
{
    "studiengang": ..., 
    "modules": [...],
    "modules_not_found": [...]
}.

Die Einträge der Liste "modules" werden nach einer Blacklist gefiltert, die Felder 
"studiengang" und "verwendung_andere_studiengaenge" werden zu einem Array
zusammengeführt. 

Die Einträge in "modules_not_found" werden verworfen.
"""

import json
import re
import os

# ---------------------------------------------------------------------------
# Konfiguration
# ---------------------------------------------------------------------------

CHUNKSIZE = 10  # Anzahl der Module pro Chunk (für die spätere Verarbeitung mit LLM)

dir_in = "00_modulliste_pdf2json"
dir_out = "01_chunks_input"
dir_not_found = "01_chunks_ohne_zuordnung"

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


def process_modulliste_file(fp_in: str, dir_out: str, blacklist: set = BLACKLIST) -> None:
    """
    Liest eine einzelne Modulliste-JSON-Datei ein und schreibt für Chunks von Modulen
    in "modules" eine gefilterte JSON-Datei nach:
        <dir_out>/<basename_ohne_endung>/chunk_<n>_of_<N>.json
    """

    with open(fp_in, "r", encoding="utf-8") as f:
        data = json.load(f)

    studiengang = data.get("studiengang", "")
    modules = data.get("modules", [])
    modules_not_found = data.get("modules_not_found", [])

    basename = os.path.splitext(os.path.basename(fp_in))[0]
    os.makedirs(dir_out, exist_ok=True)
    os.makedirs(dir_not_found, exist_ok=True)

    print(f"[{basename}] Studiengang: {studiengang}")

    chunks = (len(modules) + CHUNKSIZE - 1) // CHUNKSIZE  # Berechnung der Gesamtzahl der Chunks
    for chunk, i in enumerate(range(0, len(modules), CHUNKSIZE), start=1):
        chunk_modules = modules[i:i + CHUNKSIZE]
        file_out = f"{basename}_chunk_{chunk}_of_{chunks}.json"
        fp_out = os.path.abspath(os.path.join(dir_out, file_out))

        filtered_modules = [merge_studiengaenge(filter_module(m, blacklist)) for m in chunk_modules]

        with open(fp_out, "w", encoding="utf-8") as f_out:
            json.dump(filtered_modules, f_out, ensure_ascii=False, indent=2)
        
        print(f"  -> Chunk {chunk} von {chunks} geschrieben nach: {dir_out}")

    if modules_not_found:
        # optional: separat protokollieren, welche Module nicht gefunden wurden
        fp_not_found = os.path.abspath(os.path.join(dir_not_found, file_out))
        with open(fp_not_found, "w", encoding="utf-8") as f_out:
            json.dump(modules_not_found, f_out, ensure_ascii=False, indent=2)
        print(f"  -> {len(modules_not_found)} nicht gefundene Module protokolliert in "
              f"{fp_not_found}")


def process_all(dir_in: str, dir_out: str, blacklist: set = BLACKLIST) -> None:
    """Verarbeitet alle Modulliste-JSON-Dateien in `dir_in`."""
    for file_in in sorted(os.listdir(dir_in)):
        if not file_in.lower().endswith(".json"):
            continue
        fp_in = os.path.abspath(os.path.join(dir_in, file_in))
        process_modulliste_file(fp_in, dir_out, blacklist)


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

if __name__ == "__main__":
###    # Einzeldatei-Beispiel:
###    file_in = "FH_SWF_Wirtschaftspsychologie_B_Sc_FPO19_11_2025.json" # BEISPIEL, später in loop über alle Dateien im Verzeichnis
###    fp_in = os.path.abspath(os.path.join(dir_in, file_in))
###
###    dir_out = f"{dir_in}/filtered_{file_in.replace('.json', '')}"  # z.B. "modules/filtered_FH_SWF_Agrarwirtschaft_B_Sc_M_Sc_FPO23_03_2026/"
###    process_modulliste_file(fp_in, dir_out)

    # Alle Modullisten im Verzeichnis "modules" verarbeiten:
    process_all(dir_in, dir_out)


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
