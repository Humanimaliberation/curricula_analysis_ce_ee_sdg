
"""
Dieses Script ergänzt die Ausgangsmodullisten um die LLM-Bewertungen (aus 02_process.py
bzw. 02_batch.py). Es nutzt für die Anreicherung die LLM-bewerteten Chunks aus den
angegebenen Datenordnern und speichert die Ergebnisse als JSON + CSV.

Namensschema (der Ordner zeigt, ob Daten bewertet sind; die Dateinamen tragen kein Suffix):
  Modulliste (-i)       cid_256_doc_d01.json                  (z.B. modules/selection/)
  bewerteter Chunk (-d) cid_256_doc_d01_c01of11.json          (z.B. 02_llm/<prompt-tag>/, je Prompt und Modell ein Ordner)
  Ergebnis (-o)         cid_256_doc_d01.json + cid_256_doc_d01.csv (z.B. 03_modules_rated/)

Als -i taugen auch die Ergebnisse eines früheren Laufs (z.B. erst CE, später SDG ergänzen),
aber nicht in denselben Ordner: -o darf keinen der -i-Ordner treffen, weil die
Ergebnisse dieselben Namen wie die Eingaben tragen.

Welche Prompts (Datei, SHA-256, Text, Modell) die Bewertungen erzeugt haben, sammelt das
Script aus den _prompts.json der -d-Ordner (und eines früheren Laufs als -i) in
<Output>/_prompts.json; 04_dashboard.py zeigt sie im Dashboard an.

--ohne-personen entfernt die Namen von Modulverantwortlichen und Lehrenden (Felder
modulverantwortung, lehrende) schon aus den Ergebnissen (JSON + CSV). Namen in Freitexten
(z.B. sonstige_informationen) bleiben davon unberührt.

Gebrauch:
  python scripts/03_postprocess.py -i <Modullisten-Ordner> -d <LLM-Daten-Ordner> -o <Output-Ordner>
  python scripts/03_postprocess.py -i <Modullisten-Ordner> -d <LLM-Daten-Ordner1> <LLM-Daten-Ordner2> -o <Output-Ordner>

Modulindex und Deduplizierung (siehe _modulindex.py):
  Jedes Modul erhält `inhalt_id` (Inhaltskennung), `verwendungen` (alle Modulhandbücher mit
  demselben Inhalt) und ggf. `variante`; der Index steht unter <Output>/_modulindex/.
  Ohne --dedup werden die Ergebnisse wie bisher je Modulhandbuch zugeordnet (über die
  Position, abgesichert durch `modul_id`). Mit --dedup (Chunks u_c<n>of<N>.json aus
  01_preprocess.py --dedup; wird auch selbsttätig erkannt) gilt das Ergebnis einer
  Bewertungseinheit für alle ihre Verwendungen; Dateien eines geteilten Modulhandbuchs
  (Dokument-Alias) erhalten die Module der Quelldatei, vermerkt in `modulindex.dokument_quelle`.
  Module ohne Inhalte und Qualifikationsziele werden dann nicht bewertet und tragen
  `bewertbarkeit` "ohne_beschreibung".

Für eine vollständige Liste der verfügbaren Optionen siehe die Hilfe:
  python scripts/03_postprocess.py -h
"""

import os
import json
import csv
import re
import copy
import argparse

from _common import (PERSONEN_FELDER, PROMPT_LOG_NAME, REPO_ROOT, collect_input_paths, load_prompt_log,
                     long_path)
import _modulindex as mi

# 29.09.26: (Matthias) v0.2 - Neuentwurf: Chunks werden über modules/*.json
# wiedergefunden, mit den beim Preprocessing entfernten Metadaten
# angereichert und als JSON + CSV nach output_data/ geschrieben.
# 02.10.26: (Matthias) v0.3 - dict für numerische arrays für CSV-Lesbarkeit; (Copilot) Array-Werte gemäß Dictionaries "aufdröseln" in Extraspalten (""|"0"|"1")
# 02.10.26: (Matthias, Copilot) v0.3 - Data-Fix, Wert für `studiengang` je modulhandbuch vereinheitlicht
# 20.10.26: (Matthias) v0.4 - Optional 03_ergebnisse_abc als Input und 03_ergebnisse_xyz als Output (z.B. Modulliste mit CE+E&E-Industriedaten mit SDG-Daten verbinden)
# 10.11.26: (Copilot) v0.5 - -d/--data akzeptiert mehrere LLM-Daten-Ordner in einem Aufruf statt verketteter Einzelaufrufe
# 18.11.26: (Claude) v0.6 - Kurzes Namensschema: Modulhandbuchname = Dateiname ohne .json (kein "-modulliste"),
#           Chunks "<Modell>_<Name>_c<n>of<N>.json", Ergebnisse ohne "_rated"-Suffix,
#           --keep-merged-chunks je Stufe in _merged_chunks/<Stufe>/ ohne "_unchunked"; -o darf kein -i-Ordner sein
# 19.11.26: (Claude) v0.8 - --ohne-personen; Prompts der Stufen (Datei, SHA-256, Text, Modell) nach <Output>/_prompts.json
# 19.11.26: (Claude) v0.7 - Bewertete Chunks ohne Modell-Präfix ("<Name>_c<n>of<N>.json", je Prompt und Modell
#           ein -d-Ordner): Zuordnung zum Modulhandbuch über exakte Gleichheit des Basisnamens
# 19.11.26: (Claude) v0.9 - Modulindex: inhalt_id, verwendungen, variante je Modul, <Output>/_modulindex/;
#           Modus --dedup (Ergebnis je Bewertungseinheit auf alle Verwendungen verteilen, Dokument-Aliase);
#           Prüfung modul_id gegen inhalt_id; "modul_id" wird nicht in die Ergebnisse übernommen

# ============================================================
# EINSTELLUNGEN
# ============================================================

DIR_MODULES_DEFAULT = REPO_ROOT / "modules" / "selection"  # Modullisten (werden mit LLM-Daten angereichert)

DIR_MERGED_CHUNKS = "_merged_chunks"  # Unterordner von -o für --keep-merged-chunks

# Erfasst Basisname (= Modulhandbuchname), Chunk-Nummer und Gesamtzahl aus den
# Dateinamen der bewerteten Chunks, z.B. "cid_256_doc_d01_c01of11.json"
# (Chunk-Nummer mit führenden Nullen, siehe chunk_suffix() in 01_preprocess.py)
MUSTER_LLM_CHUNK = re.compile(r"^(.+)_c(\d+)of(\d+)\.json$")

DEDUP_BASISNAME = "u"  # Chunks aus 01_preprocess.py --dedup: u_c<n>of<N>.json

# Felder der Modellausgabe, die nicht ins Ergebnis übernommen werden (technische Kennung)
NICHT_UEBERNEHMEN = {"modul_id"}

# ============================================================
# KOMMANDOZEILENARGUMENTE
# ============================================================

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "-i", "--input",
        dest="input_paths",
        nargs="+",
        default=[DIR_MODULES_DEFAULT],
        help="Original-Modulliste-JSON-Datei(en) und/oder Ordner damit.",
    )
    parser.add_argument(
        "-d", "--data",
        nargs="+",
        required=True,
        help="Ein oder mehrere Ordner mit LLM-bewerteten Chunks (je Prompt und Modell ein Ordner, z.B. "
             "02_llm/<prompt-tag>/), werden der Reihe nach auf dieselben Module angewendet "
             "(z.B. erst CE-, dann SDG-Lauf).",
    )
    parser.add_argument(
        "-o", "--output",
        required=True,
        help="Zielverzeichnis für die fertigen, angereicherten Ergebnisse (JSON + CSV, gleiche "
             "Namen wie die Modullisten, z.B. 03_modules_rated/). Darf keiner der -i-Ordner sein.",
    )
    parser.add_argument(
        "--keep-merged-chunks",
        action="store_true",
        help="Zusätzlich die wieder zusammengefügten (aber noch nicht angereicherten) Chunks "
             f"je Stufe unter <output>/{DIR_MERGED_CHUNKS}/<Stufe>/ speichern.",
    )
    parser.add_argument(
        "--dedup",
        action="store_true",
        help="Ergebnisse je Bewertungseinheit (Chunks u_c<n>of<N>.json aus 01_preprocess.py --dedup) auf "
             "alle Verwendungen verteilen; wird auch selbsttätig erkannt, wenn solche Chunks vorliegen.",
    )
    parser.add_argument(
        "--ohne-personen",
        action="store_true",
        help="Namen von Modulverantwortlichen und Lehrenden (Felder " + ", ".join(PERSONEN_FELDER) +
             ") aus den Ergebnissen (JSON + CSV) entfernen.",
    )
    return parser.parse_args()

# ============================================================
# DICTIONARIES / DATENSTRUKTUREN
# ============================================================

# Dictionaries for name mapping numeric values to descriptive text
# Used for verbose CSV export to provide human-readable column headers

# 9R-Strategien der Kreislaufwirtschaft nach Potting et al. (2017)
# (muss exakt mit der Codierung in systemprompt_ce_v0_2.md übereinstimmen;
dict_ce_liste = { 
    0: "Refuse",
    1: "Rethink",
    2: "Reduce",
    3: "Reuse",
    4: "Repair",
    5: "Refurbish",
    6: "Remanufacture",
    7: "Repurpose",
    8: "Recycle",
    9: "Recover"
}

# Kreislaufwirtschafts-Kompetenzfelder
dict_ce_kompetenzfelder = {
    0: "Keines",
    1: "Nachhaltiges Produkt- und Systemdesign",
    2: "Materialwissenschaft und Werkstoffkreisläufe",
    3: "Produktions- und Verfahrenstechnik",
    4: "Recycling- und Kreislauftechnik",
    5: "Ökobilanzierung und Umweltwirkungsanalyse",
    6: "Management und Ökonomie",
    7: "Recht, Politik und Gesellschaft",
    8: "Metakompetenzen für die CE-Transformation",
    9: "Sozial- und Verhaltenskompetenzen für die CE",
    10: "Sonstiges"
}

# Elektrotechnik-Kompetenzfelder
dict_ee_ekompetenzfelder = {
    0: "Keines",
    1: "Grundlagen der Elektrotechnik und Elektronik",
    2: "Werkstoffe und Halbleitertechnologien",
    3: "Elektronische Schaltungstechnik, Leiterplattenentwicklung und CAD/EDA",
    4: "Leistungselektronik, elektrische Maschinen und Antriebe",
    5: "Elektrische Energietechnik (Netze, Kraftwerke, Energiespeicher, erneuerbare Energien)",
    6: "Systemtheorie, Regelungs- und Automatisierungstechnik",
    7: "Signal-, Filter-, Nachrichten- und Kommunikationstechnik",
    8: "Sensorik, Aktorik und Messtechnik",
    9: "Photonik",
    10: "Elektromagnetische Verträglichkeit (EMV) und Hochfrequenztechnik",
    11: "Fertigungs- und Aufbautechnik der Elektronik",
    12: "Embedded Systems, Softwareentwicklung und eingebettete Sicherheit",
    13: "Sonstiges"
}

# Abgeflachte Feldnamen (wie in erstelle_csv), für die zusätzlich zur
# direkten Transkription (z.B. "ce.liste" == "2; 9") je bekanntem Code
# eine eigene Boolean-Spalte erzeugt wird (z.B. "ce.liste.02_Reduce").
FELDER_MIT_CODES = {
    "ce.liste": dict_ce_liste,
    "ce.kompetenzfelder": dict_ce_kompetenzfelder,
    "eeindustrie.ekompetenzfelder": dict_ee_ekompetenzfelder,
}

# Maximale Länge des aus dem Klartext-Label abgeleiteten Spaltennamen-Suffixes
MAX_LAENGE_SPALTEN_LABEL = 25


# ============================================================
# HILFSFUNKTIONEN: EIN-/AUSGABE
# ============================================================

def lese_json_datei(json_datei):
    """
    Liest eine JSON-Datei. Gibt bei Fehlern None zurück,
    damit das Script mit anderen Dateien weitermachen kann.
    """

    try:

        with open(long_path(json_datei), "r", encoding="utf-8") as f:
            return json.load(f)

    except json.JSONDecodeError as e:

        print(f"FEHLER: Ungültiges JSON in {json_datei}: {e}")
        return None

    except OSError as e:

        print(f"FEHLER beim Öffnen von {json_datei}: {e}")
        return None


def wert_zu_text(wert):
    """
    Wandelt beliebige JSON-Werte (auch verschachtelte Listen/Dicts)
    in CSV-tauglichen Text um. None wird zu einem leeren Text.
    """

    if wert is None:
        return ""

    if isinstance(wert, list):
        return "; ".join(wert_zu_text(element) for element in wert)

    if isinstance(wert, dict):
        return "; ".join(f"{k}: {wert_zu_text(v)}" for k, v in wert.items())

    return str(wert)


def _slug_fuer_spaltenname(text, max_laenge=MAX_LAENGE_SPALTEN_LABEL):
    """
    Macht aus einem Klartext-Label (z.B. "Recycling- und Kreislauftechnik")
    ein kurzes, Excel-/CSV-taugliches Spaltennamen-Suffix ohne Sonderzeichen
    (z.B. "Recycling_und_Kreislauftec").
    """

    umlaute = str.maketrans({
        "ä": "ae", "ö": "oe", "ü": "ue",
        "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss",
    })

    text = text.translate(umlaute)
    text = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")

    return text[:max_laenge]


def _spaltenname_fuer_code(feldname, code, label):
    return f"{feldname}.{code:02d}_{_slug_fuer_spaltenname(label)}"


def erzeuge_code_spalten(feldname, code_dict, wert):
    """
    Dröselt ein numerisches Code-Array-Feld (z.B. "ce.liste" mit Wert
    [2, 9]) in je eine eigene "1"/"0"-Spalte pro bekanntem Code auf, damit
    auch ohne Python-Kenntnisse in Excel/LibreCalc gefiltert, gezählt oder
    pivotiert werden kann. Die Original-Spalte mit der direkten
    Transkription (z.B. "2; 9") bleibt davon unberührt bestehen.

    - Wert None (z.B. bei "themenoffen"): alle Spalten bleiben leer ("")
      statt fälschlich "0" ("kein Bezug") zu suggerieren.
    - Codes außerhalb des bekannten Wertebereichs (z.B. durch LLM-Fehler)
      werden nicht verworfen, sondern gesammelt in einer zusätzlichen
      "<feldname>._unbekannt"-Spalte zur manuellen Kontrolle ausgegeben.
    """

    if wert is None:
        spalten = {
            _spaltenname_fuer_code(feldname, code, label): ""
            for code, label in code_dict.items()
        }
        spalten[f"{feldname}._unbekannt"] = ""
        return spalten

    rohwerte = wert if isinstance(wert, list) else [wert]

    aktive_codes = set()
    unbekannte = []

    for element in rohwerte:

        # bool ist in Python eine int-Unterklasse, hier aber kein gültiger Code
        if isinstance(element, int) and not isinstance(element, bool):
            code = element
        elif isinstance(element, str) and element.strip().lstrip("-").isdigit():
            code = int(element.strip())
        else:
            unbekannte.append(repr(element))
            continue

        if code in code_dict:
            aktive_codes.add(code)
        else:
            unbekannte.append(str(code))

    spalten = {
        _spaltenname_fuer_code(feldname, code, label): ("1" if code in aktive_codes else "0")
        for code, label in code_dict.items()
    }
    spalten[f"{feldname}._unbekannt"] = "; ".join(unbekannte)

    return spalten


# ============================================================
# PASSENDE CHUNKS IN DEN LLM-DATEN-ORDNERN (-d, z.B. 02_llm/<prompt-tag>/) FINDEN
# ============================================================

def indiziere_llm_chunks(dir_llm_data):
    """
    Liest alle Chunk-Dateien aus dir_llm_data ein und liefert je Datei
    (basisname, chunk_nummer, gesamtzahl, dateiname). Der Basisname ist der
    Modulhandbuchname (z.B. "cid_256_doc_d01"); Prompt und Modell stehen nicht
    im Dateinamen, Läufe verschiedener Prompts oder Modelle liegen in getrennten
    Ordnern (je Prompt und Modell ein -d-Ordner, protokolliert in _prompts.json).
    """

    chunks = []

    if not os.path.isdir(dir_llm_data):
        return chunks

    for dateiname in sorted(os.listdir(dir_llm_data)):

        treffer = MUSTER_LLM_CHUNK.match(dateiname)

        if not treffer:
            continue

        basisname = treffer.group(1)
        chunk_nummer = int(treffer.group(2))
        gesamtzahl = int(treffer.group(3))

        chunks.append((basisname, chunk_nummer, gesamtzahl, dateiname))

    return chunks


def gruppiere_chunks_fuer_handbuch(modulhandbuch_name, alle_llm_chunks):
    """
    Filtert alle_llm_chunks auf die Chunks, deren Basisname exakt dem
    Modulhandbuchnamen entspricht (exakte Gleichheit statt "enthält" oder
    "endet auf" verhindert Fehlzuordnungen wie "demo" zu "mydemo"), und
    gruppiert sie nach Basisname. Je -d-Ordner gibt es damit höchstens eine Gruppe.

    Rückgabe:
    { basisname: {"gesamtzahl": N, "chunks": {chunk_nr: dateiname, ...}} }
    """

    gruppen = {}

    for basisname, chunk_nummer, gesamtzahl, dateiname in alle_llm_chunks:

        if basisname != modulhandbuch_name:
            continue

        gruppe = gruppen.setdefault(
            basisname,
            {"gesamtzahl": gesamtzahl, "chunks": {}}
        )

        if gruppe["gesamtzahl"] != gesamtzahl:
            print(
                f"  WARNUNG: Widersprüchliche Gesamtzahl an Chunks für "
                f"'{basisname}' ({gruppe['gesamtzahl']} vs. {gesamtzahl})."
            )

        if chunk_nummer in gruppe["chunks"]:
            print(
                f"  WARNUNG: Chunk {chunk_nummer} von '{basisname}' liegt "
                f"mehrfach vor. Verwende: {dateiname}"
            )

        gruppe["chunks"][chunk_nummer] = dateiname

    return gruppen


def waehle_vollstaendigen_lauf(gruppen):
    """
    Wählt aus den gefundenen Basisname-Gruppen den Lauf aus, bei dem
    wirklich ALLE Chunks (1 bis Gesamtzahl) vorhanden sind - nur dann
    darf "entchunkt" werden.

    Gibt (basisname, sortierte_dateinamen) zurück, oder None, falls
    kein vollständiger Lauf existiert. Seit dem Namensschema ohne Modell-Präfix
    gibt es je -d-Ordner höchstens einen Lauf; existierten dennoch mehrere
    vollständige, würde der mit den meisten Chunks gewählt und gewarnt.
    """

    vollstaendige = []

    for basisname, gruppe in gruppen.items():

        gesamtzahl = gruppe["gesamtzahl"]
        erwartete_nummern = set(range(1, gesamtzahl + 1))
        vorhandene_nummern = set(gruppe["chunks"].keys())

        if vorhandene_nummern == erwartete_nummern:

            vollstaendige.append((basisname, gruppe))

        else:

            fehlend = sorted(erwartete_nummern - vorhandene_nummern)
            print(
                f"  Unvollständig: '{basisname}' "
                f"({len(vorhandene_nummern)} von {gesamtzahl} Chunks, "
                f"fehlend: {fehlend})"
            )

    if not vollstaendige:
        return None

    if len(vollstaendige) > 1:

        namen = ", ".join(basisname for basisname, _ in vollstaendige)
        print(
            f"  WARNUNG: Mehrere vollständige Läufe gefunden ({namen}). "
            "Es wird der mit den meisten Chunks verwendet."
        )

    vollstaendige.sort(key=lambda item: len(item[1]["chunks"]), reverse=True)
    basisname, gruppe = vollstaendige[0]

    sortierte_dateinamen = [
        gruppe["chunks"][nummer] for nummer in sorted(gruppe["chunks"])
    ]

    return basisname, sortierte_dateinamen


# ============================================================
# CHUNKS WIEDER ZUSAMMENFÜGEN ("UNCHUNKEN")
# ============================================================

def lese_und_fuege_chunks_zusammen(dir_llm_data, dateinamen):
    """
    Liest die (sortierten) Chunk-Dateien aus dir_llm_data und hängt ihre
    Modullisten aneinander. Fehlerhafte Chunks werden übersprungen, was
    zu einer inkonsistenten Modulanzahl führen kann - das wird vom
    Aufrufer über den Längenvergleich mit dem Original abgefangen.
    """

    alle_module = []

    for dateiname in dateinamen:

        fp = os.path.join(dir_llm_data, dateiname)
        daten = lese_json_datei(fp)

        if daten is None:
            continue

        if not isinstance(daten, list):
            print(f"  WARNUNG: {dateiname} enthält keine Liste, wird ignoriert.")
            continue

        alle_module.extend(daten)

    return alle_module


# ============================================================
# METADATEN WIEDER HINZUFÜGEN
# ============================================================

def vereinheitliche_studiengang(modulliste_daten, original_module):
    """
    Überschreibt den Wert für "studiengang" in jedem einzelnen Modul mit
    dem Wert auf Modulhandbuch-Ebene (modulliste_daten["studiengang"]).

    Je Modul steht teils eine uneinheitliche/abweichende Formulierung
    (z.B. mit/ohne Abschlusskürzel), während der Wert auf
    Modulhandbuch-Ebene für alle Module desselben Handbuchs konsistent
    ist. Das vereinheitlicht die Werte, damit Module später sauber nach
    Studiengängen gefiltert/sortiert werden können. original_module wird
    dabei in-place verändert (oder neu angelegt, falls ein Modul noch
    kein Dictionary ist).
    """

    studiengang_handbuch = modulliste_daten.get("studiengang")

    if not studiengang_handbuch:
        print("  WARNUNG: Kein 'studiengang' auf Modulhandbuch-Ebene gefunden, Vereinheitlichung übersprungen.")
        return

    for index, modul in enumerate(original_module):

        if not isinstance(modul, dict):
            print(f"  WARNUNG: Modul an Index {index} ist kein Dictionary, 'studiengang' kann nicht gesetzt werden.")
            continue

        modul["studiengang"] = studiengang_handbuch


def pruefe_reihenfolge(original_module, bewertete_module):
    """
    Warnt, falls "modulbezeichnung" zwischen Original und Bewertung an
    gleicher Position abweicht - ein Hinweis auf eine verschobene
    Reihenfolge, die die Verknüpfung per Index verfälschen würde.
    """

    for index, (original, bewertet) in enumerate(zip(original_module, bewertete_module)):

        if not isinstance(original, dict) or not isinstance(bewertet, dict):
            continue

        name_original = (original.get("modulbezeichnung") or "").strip()
        name_bewertet = (bewertet.get("modulbezeichnung") or "").strip()

        if name_original and name_bewertet and name_original != name_bewertet:
            print(
                f"  WARNUNG: Reihenfolge evtl. verschoben bei Index {index}: "
                f"Original='{name_original}' vs. Bewertet='{name_bewertet}'"
            )


def fuege_metadaten_hinzu(original_module, bewertete_module):
    """
    Führt für jedes Modul die Original-Felder (aus der Modulliste, -i) mit den
    neuen, vom LLM erzeugten Feldern (aus den bewerteten Chunks, -d) zusammen.

    Reihenfolge: erst alle Original-Felder, danach die neuen Felder,
    die noch NICHT im Original vorhanden sind (z.B. "modulbezeichnung"
    wird nicht doppelt übernommen). Dadurch werden auch vom LLM
    "halluzinierte" Felder wie "credits: null" ignoriert, falls das
    Original bereits einen echten Wert für dieses Feld besitzt.

    Erwartet, dass beide Listen gleich lang sind und in identischer
    Reihenfolge stehen (siehe pruefe_reihenfolge()).
    """

    zusammengefuehrt = []

    for original, bewertet in zip(original_module, bewertete_module):

        neues_modul = dict(original) if isinstance(original, dict) else {}

        if bewertet is None:

            pass  # keine Bewertung in dieser Stufe (fehlt, im Aufrufer gemeldet)

        elif isinstance(bewertet, dict):

            for schluessel, wert in bewertet.items():

                if schluessel not in neues_modul and schluessel not in NICHT_UEBERNEHMEN:
                    neues_modul[schluessel] = wert

        else:

            print("  WARNUNG: Ein bewertetes Modul ist kein Dictionary.")

        zusammengefuehrt.append(neues_modul)

    return zusammengefuehrt


# ============================================================
# CSV ERSTELLEN
# ============================================================

def flache_modul_ab(modul, praefix=""):
    """
    Flacht ein (verschachteltes) Dictionary rekursiv ab: Unterfelder
    von Dict-Werten (z.B. "ce": {"bezug": ...}) erhalten die volle
    Feldbezeichnung mit Punktnotation als Spaltennamen (z.B. "ce.bezug").

    Listen (auch Listen von Dicts, z.B. "lehrende") werden NICHT
    aufgeteilt, da ihre Länge variiert - sie bleiben als ein Feld
    erhalten und werden später über wert_zu_text() zu Text zusammengefasst.
    """

    flach = {}

    for schluessel, wert in modul.items():

        voller_schluessel = f"{praefix}{schluessel}"

        if isinstance(wert, dict):
            flach.update(flache_modul_ab(wert, praefix=f"{voller_schluessel}."))
        else:
            flach[voller_schluessel] = wert

    return flach


def erweitere_um_code_spalten(flacher_modul):
    """
    Ergänzt ein bereits abgeflachtes Modul-Dict um je eine Boolean-Spalte
    pro bekanntem Code für die in FELDER_MIT_CODES gelisteten Felder
    (aktuell "ce.liste", "ce.kompetenzfelder", "eeindustrie.ekompetenzfelder").

    Die Zusatzspalten werden direkt hinter dem jeweiligen Originalfeld
    eingefügt, sodass die direkte Transkription (z.B. "ce.liste" == "2; 9")
    in der CSV erhalten bleibt und die neuen Spalten (z.B. "ce.liste.02_Reduce")
    unmittelbar danebenstehen.
    """

    erweitert = {}
    gefundene_felder = set()

    for schluessel, wert in flacher_modul.items():

        erweitert[schluessel] = wert

        code_dict = FELDER_MIT_CODES.get(schluessel)

        if code_dict is not None:
            gefundene_felder.add(schluessel)
            erweitert.update(erzeuge_code_spalten(schluessel, code_dict, wert))

    # Felder, die in diesem Modul komplett fehlen (sollte laut Schema nicht
    # vorkommen, macht die Spaltenmenge aber auch im Fehlerfall robust/stabil)
    for feldname, code_dict in FELDER_MIT_CODES.items():

        if feldname not in gefundene_felder:
            erweitert.update(erzeuge_code_spalten(feldname, code_dict, None))

    return erweitert


def erstelle_csv(csv_datei, module_liste):
    """
    Erstellt eine CSV-Datei aus der angereicherten Modulliste.

    Verschachtelte Felder (Dicts wie "ce" oder "modulverantwortung")
    werden vorher über flache_modul_ab() in eigene Spalten mit voller
    Feldbezeichnung (z.B. "ce.bezug", "ce.liste") aufgeteilt. Für die in
    FELDER_MIT_CODES gelisteten Code-Array-Felder fügt erweitere_um_code_spalten()
    zusätzlich je eine "1"/"0"-Spalte pro bekanntem Code hinzu (siehe dort),
    damit auch ohne Python-Kenntnisse in Excel/LibreCalc gefiltert oder
    pivotiert werden kann.

    Die Spalten ergeben sich dynamisch aus allen vorkommenden Feldern
    (Reihenfolge: erstes Auftreten), da nach dem Zusammenführen sowohl
    die Original- als auch die neuen LLM-Felder enthalten sind.

    csv.DictWriter quotet Felder automatisch, sobald sie das
    Trennzeichen, Anführungszeichen oder Zeilenumbrüche enthalten -
    Trennzeichen innerhalb von Textfeldern sind daher unproblematisch.
    """

    flache_module = [
        erweitere_um_code_spalten(flache_modul_ab(modul))
        for modul in module_liste if isinstance(modul, dict)
    ]

    fieldnames = []
    gesehen = set()

    for modul in flache_module:

        for schluessel in modul.keys():

            if schluessel not in gesehen:
                gesehen.add(schluessel)
                fieldnames.append(schluessel)

    with open(long_path(csv_datei), "w", encoding="utf-8-sig", newline="") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames,
            delimiter=";",
            quoting=csv.QUOTE_MINIMAL
        )

        writer.writeheader()

        for modul in flache_module:

            row = {schluessel: wert_zu_text(wert) for schluessel, wert in modul.items()}

            writer.writerow(row)


# ============================================================
# MODULINDEX UND DEDUPLIZIERTE ERGEBNISSE
# ============================================================

def lade_dedup_ergebnisse(dir_llm_data, alle_llm_chunks, index=None):
    """
    Liest die bewerteten Chunks u_c<n>of<N>.json eines -d-Ordners und liefert
    ({inhalt_id: Ergebnis}, Kennzahlen). Ergebnisse ohne modul_id werden gemeldet und
    übergangen (02 setzt die Kennung bei allen neuen Läufen). Mit index wird zusätzlich
    geprüft, ob die Modulbezeichnung des Ergebnisses zur Bewertungseinheit passt.
    """
    ergebnisse, ohne_id, doppelt, gesamtzahlen, dateien = {}, 0, 0, set(), 0
    titel_abweichend, unbekannt = [], 0
    for basisname, _nr, gesamtzahl, dateiname in alle_llm_chunks:
        if basisname != DEDUP_BASISNAME:
            continue
        dateien += 1
        gesamtzahlen.add(gesamtzahl)
        daten = lese_json_datei(os.path.join(dir_llm_data, dateiname))
        if not isinstance(daten, list):
            print(f"  WARNUNG: {dateiname} enthält keine Liste, wird ignoriert.")
            continue
        for eintrag in daten:
            kennung = eintrag.get("modul_id") if isinstance(eintrag, dict) else None
            if not kennung:
                ohne_id += 1
                continue
            if kennung in ergebnisse:
                doppelt += 1
            ergebnisse[kennung] = eintrag
            if index is not None:
                einheit = index["module"].get(kennung)
                if einheit is None:
                    unbekannt += 1
                elif mi.normalisiere(eintrag.get("modulbezeichnung")) != mi.normalisiere(einheit["modulbezeichnung"]):
                    titel_abweichend.append(f"{dateiname}: {kennung} '{eintrag.get('modulbezeichnung')}' "
                                            f"statt '{einheit['modulbezeichnung']}'")
    if titel_abweichend:
        print(f"  WARNUNG: [{dir_llm_data}] {len(titel_abweichend)} Ergebnis(se), deren Modulbezeichnung nicht zur "
              "modul_id passt (Zuordnung prüfen), z.B.:")
        for text in titel_abweichend[:5]:
            print(f"    {text}")
    if unbekannt:
        print(f"  WARNUNG: [{dir_llm_data}] {unbekannt} Ergebnis(se) mit modul_id, die in der Modulauswahl nicht "
              "vorkommt (Auswahl seit Schritt 1 geändert?)")
    return ergebnisse, {"chunks": dateien, "gesamtzahlen": sorted(gesamtzahlen), "ohne_id": ohne_id, "doppelt": doppelt}


def pruefe_modul_ids(bewertete_module, erwartete_ids):
    """Legacy-Modus: meldet Ergebnisse, deren modul_id nicht zur inhalt_id an derselben Position passt."""
    abweichend = 0
    for bewertet, kennung in zip(bewertete_module, erwartete_ids):
        mid = bewertet.get("modul_id") if isinstance(bewertet, dict) else None
        if mid and kennung and mid != kennung:
            abweichend += 1
    if abweichend:
        print(f"  WARNUNG: {abweichend} Ergebnis(se) mit abweichender modul_id (Modulliste seit Schritt 1 geändert?)")


def ergaenze_index_felder(module, ids, index):
    """Schreibt inhalt_id, verwendungen (alle Modulhandbücher mit demselben Inhalt) und variante je Modul."""
    eintraege = index["module"]
    for modul, kennung in zip(module, ids):
        if not isinstance(modul, dict) or kennung is None:
            continue
        e = eintraege[kennung]
        modul["inhalt_id"] = kennung
        modul["verwendungen"] = list(e["mhb_dateien"])
        modul["variante"] = e["variante"]


# ============================================================
# HAUPTPROGRAMM
# ============================================================

def main():

    args = parse_args()

    print()
    print("==============================================")
    print("Postprocessing gestartet")
    print("==============================================")

    try:
        module_files = collect_input_paths(args.input_paths, pattern="*.json")
    except FileNotFoundError as exc:
        print(f"FEHLER: {exc}")
        return

    for dir_llm_data in args.data:
        if not os.path.isdir(dir_llm_data):
            print(f"FEHLER: '--data' Eintrag ist kein Ordner: {dir_llm_data}")
            return

    # Ergebnisse tragen dieselben Namen wie die Modullisten: -o darf keinen -i-Ordner treffen.
    dir_output_abs = os.path.realpath(args.output)
    if any(os.path.dirname(os.path.realpath(fp)) == dir_output_abs for fp in module_files):
        print(f"FEHLER: -o/--output ({args.output}) enthält Eingabedateien aus -i/--input; "
              "die Ergebnisse würden sie überschreiben. Bitte einen anderen Zielordner wählen.")
        return

    os.makedirs(args.output, exist_ok=True)

    # --keep-merged-chunks: je -d-Ordner (Stufe) ein Unterordner, benannt nach dem Ordner
    # (z.B. "ce_v0_9"), damit sich die Stufen nicht überschreiben (gleicher Dateiname je Modulhandbuch).
    stufen_namen = [os.path.basename(os.path.normpath(d)) for d in args.data]
    if len(set(stufen_namen)) < len(stufen_namen):
        stufen_namen = [f"{nr}_{name}" for nr, name in enumerate(stufen_namen, start=1)]
    dir_merged_chunks = os.path.join(args.output, DIR_MERGED_CHUNKS) if args.keep_merged_chunks else None

    # Prompts, die die Bewertungen erzeugt haben: aus einem früheren Lauf (-i) und je Stufe (-d),
    # nach <Output>/_prompts.json (für 04_dashboard.py). Immer neu geschrieben, auch leer.
    prompts, prompt_warnungen = [], []
    for d in dict.fromkeys(os.path.dirname(os.path.realpath(fp)) for fp in module_files):
        eintraege, warnungen = load_prompt_log(d)
        prompts += eintraege
        prompt_warnungen += warnungen
    for d, stufe in zip(args.data, stufen_namen):
        eintraege, warnungen = load_prompt_log(d)
        prompt_warnungen += warnungen
        if not eintraege:
            prompt_warnungen.append(f"{d}: kein {PROMPT_LOG_NAME}, der Prompt dieser Stufe ist unbekannt")
        for e in eintraege:
            prompts.append(dict(e, stufe=stufe))
    eindeutig = {}
    for e in prompts:
        eindeutig.setdefault((e.get("stufe"), e.get("tag"), e.get("model"), e.get("prompt_sha256")), e)
    with open(long_path(os.path.join(args.output, PROMPT_LOG_NAME)), "w", encoding="utf-8") as f:
        json.dump({"prompts": list(eindeutig.values())}, f, ensure_ascii=False, indent=2)

    print()
    print(f"Module-Dateien: {len(module_files)}")
    print(f"LLM-Daten-Stufen ({len(args.data)}): {', '.join(str(d) for d in args.data)}")
    print(f"Output-Ordner:  {args.output}")
    print(f"Prompts:        {len(eindeutig)} (nach {PROMPT_LOG_NAME})")
    for warnung in prompt_warnungen:
        print(f"WARNUNG: {warnung}")
    if args.ohne_personen:
        print(f"Personen:       entfernt ({', '.join(PERSONEN_FELDER)})")

    dateien, lese_meldungen = mi.lade_modullisten(module_files)
    for text in lese_meldungen:
        print(f"WARNUNG: {text}")
    chunks_je_stufe = [indiziere_llm_chunks(d) for d in args.data]

    # Modus: --dedup oder selbsttätig, sobald deduplizierte Chunks vorliegen
    hat_dedup = [any(c[0] == DEDUP_BASISNAME for c in chunks) for chunks in chunks_je_stufe]
    dedup = args.dedup or any(hat_dedup)
    if dedup and not args.dedup:
        print("Hinweis:        deduplizierte Chunks gefunden, Modus --dedup")
    for d, hd, chunks in zip(args.data, hat_dedup, chunks_je_stufe):
        if dedup and not hd and chunks:
            print(f"WARNUNG: {d} enthält nur Chunks je Modulhandbuch; im Modus --dedup wird diese Stufe übersprungen")
        if hd and any(c[0] != DEDUP_BASISNAME for c in chunks):
            print(f"WARNUNG: {d} enthält Chunks beider Modi; verwendet werden die deduplizierten")

    aliase, alias_meldungen = mi.dokument_aliase(dateien) if dedup else ({}, [])
    index = mi.baue_index(dateien, aliase)
    nach_stamm = {d["stamm"]: d for d in dateien}

    print()
    print(f"Modus:          {'--dedup (je Bewertungseinheit)' if dedup else 'je Modulhandbuch'}")
    print(f"Gefundene Modulhandbücher: {len(dateien)}")
    for dir_llm_data, alle_llm_chunks in zip(args.data, chunks_je_stufe):
        print(f"Gefundene Chunk-Dateien in '{dir_llm_data}': {len(alle_llm_chunks)}")
    for stamm, quelle in sorted(index["aliase"].items()):
        print(f"Dokument-Alias: {stamm} -> Module aus {quelle}")
    for text in alias_meldungen:
        print(f"WARNUNG: {text}")

    if len(dateien) == 0 or not any(chunks_je_stufe):
        print()
        print("Nichts zu tun.")
        return

    dedup_je_stufe = [None] * len(args.data)
    if dedup:
        for nr, (dir_llm_data, alle_llm_chunks) in enumerate(zip(args.data, chunks_je_stufe)):
            if not hat_dedup[nr]:
                continue
            ergebnisse, info = lade_dedup_ergebnisse(dir_llm_data, alle_llm_chunks, index)
            dedup_je_stufe[nr] = ergebnisse
            zu_bewerten = sum(1 for m in index["module"].values() if not m["ohne_beschreibung"])
            print(f"  [{dir_llm_data}] {len(ergebnisse)} von {zu_bewerten} Einheiten bewertet "
                  f"({info['chunks']} Chunk-Dateien"
                  + (f", {info['ohne_id']} Ergebnisse ohne modul_id übergangen" if info["ohne_id"] else "")
                  + (f", {info['doppelt']} doppelt" if info["doppelt"] else "") + ")")
            if len(info["gesamtzahlen"]) > 1:
                print(f"  WARNUNG: Chunks aus verschiedenen Zerlegungen (Gesamtzahlen {info['gesamtzahlen']})")

    fehlend_gesamt = [0] * len(args.data)

    for datei in dateien:

        modulhandbuch_name = datei["stamm"]
        modulliste_daten = datei["daten"]

        print()
        print("----------------------------------------------")
        print(f"Modulhandbuch: {modulhandbuch_name}")
        print("----------------------------------------------")

        quelle = index["aliase"].get(modulhandbuch_name)
        if quelle:
            aktuelle_module = copy.deepcopy(nach_stamm[quelle]["daten"].get("modules", []))
            print(f"  Dokument-Alias: Module aus {quelle}")
        else:
            aktuelle_module = modulliste_daten.get("modules", [])
        ids = index["je_datei"][modulhandbuch_name]

        vereinheitliche_studiengang(modulliste_daten, aktuelle_module)

        mindestens_eine_stufe_erfolgreich = False

        for nr, (dir_llm_data, alle_llm_chunks, stufe) in enumerate(zip(args.data, chunks_je_stufe, stufen_namen)):

            if dedup:
                ergebnisse = dedup_je_stufe[nr]
                if ergebnisse is None:
                    continue
                bewertete_module, fehlend = [], 0
                for kennung in ids:
                    eintrag = ergebnisse.get(kennung)
                    if eintrag is None and kennung and index["module"][kennung]["ohne_beschreibung"]:
                        eintrag = {"bewertbarkeit": "ohne_beschreibung"}
                    if eintrag is None:
                        fehlend += 1
                    bewertete_module.append(eintrag)
                fehlend_gesamt[nr] += fehlend
                if fehlend == len(ids):
                    print(f"  [{dir_llm_data}] Keine Ergebnisse für dieses Modulhandbuch. Stufe übersprungen.")
                    continue
                print(f"  [{dir_llm_data}] {len(ids) - fehlend} von {len(ids)} Modulen mit Ergebnis"
                      + (f" (FEHLEND: {fehlend})" if fehlend else ""))

            else:
                gruppen = gruppiere_chunks_fuer_handbuch(modulhandbuch_name, alle_llm_chunks)

                if not gruppen:
                    print(f"  [{dir_llm_data}] Noch keine prozessierten Chunks gefunden. Stufe übersprungen.")
                    continue

                auswahl = waehle_vollstaendigen_lauf(gruppen)

                if auswahl is None:
                    print(f"  [{dir_llm_data}] Kein vollständiger Lauf vorhanden. Stufe übersprungen.")
                    continue

                basisname, chunk_dateinamen = auswahl
                print(f"  [{dir_llm_data}] Verwende Lauf: {basisname} ({len(chunk_dateinamen)} Chunks)")

                bewertete_module = lese_und_fuege_chunks_zusammen(dir_llm_data, chunk_dateinamen)

                if len(aktuelle_module) != len(bewertete_module):
                    print(
                        f"  [{dir_llm_data}] FEHLER: Modulanzahl stimmt nicht überein "
                        f"(bisher: {len(aktuelle_module)}, bewertet: {len(bewertete_module)}). "
                        "Stufe übersprungen."
                    )
                    continue

                pruefe_reihenfolge(aktuelle_module, bewertete_module)
                pruefe_modul_ids(bewertete_module, ids)

            aktuelle_module = fuege_metadaten_hinzu(aktuelle_module, bewertete_module)
            mindestens_eine_stufe_erfolgreich = True

            if dir_merged_chunks:
                dir_stufe = os.path.join(dir_merged_chunks, stufe)
                os.makedirs(long_path(dir_stufe), exist_ok=True)
                fp_tmp = os.path.join(dir_stufe, f"{modulhandbuch_name}.json")
                with open(long_path(fp_tmp), "w", encoding="utf-8") as f:
                    json.dump(bewertete_module, f, ensure_ascii=False, indent=2)
                print(f"  [{dir_llm_data}] Zusammengefügt (--keep-merged-chunks): {fp_tmp}")

        if not mindestens_eine_stufe_erfolgreich:
            print("  Keine Stufe erfolgreich zusammengeführt. Übersprungen.")
            continue

        ergaenze_index_felder(aktuelle_module, ids, index)

        # Struktur der Modulliste (-i) übernehmen (inkl. studiengang und
        # modules_not_found), nur "modules" durch die angereicherte Liste ersetzen.
        if args.ohne_personen:
            aktuelle_module = [{k: v for k, v in m.items() if k not in PERSONEN_FELDER} if isinstance(m, dict) else m
                               for m in aktuelle_module]

        ergebnis = dict(modulliste_daten)
        ergebnis["modules"] = aktuelle_module
        ergebnis["modulindex"] = {"dedup": dedup, "norm_version": mi.NORM_VERSION, "dokument_quelle": quelle}

        fp_json = os.path.join(args.output, f"{modulhandbuch_name}.json")

        with open(long_path(fp_json), "w", encoding="utf-8") as f:
            json.dump(ergebnis, f, ensure_ascii=False, indent=2)

        print(f"  JSON erstellt: {fp_json}")

        fp_csv = os.path.join(args.output, f"{modulhandbuch_name}.csv")

        erstelle_csv(fp_csv, aktuelle_module)

        print(f"  CSV erstellt:  {fp_csv}")

    dir_index = os.path.join(args.output, mi.INDEX_ORDNER)
    mi.schreibe_index(index, dir_index, {"modus": "dedup" if dedup else "je_modulhandbuch"})

    print()
    print("==============================================")
    print("Postprocessing abgeschlossen")
    print("==============================================")
    print()
    print(mi.kennzahlen_text(mi.kennzahlen(index)))
    if dedup:
        for d, n in zip(args.data, fehlend_gesamt):
            if n:
                print(f"WARNUNG: [{d}] {n} Verwendung(en) ohne Ergebnis (Chunks fehlen oder Auswahl seit Schritt 1 geändert)")
    print()
    print(f"Die Ergebnisse befinden sich in: {args.output}")
    print(f"Modulindex:                      {dir_index}")
    print()


# ============================================================
# PROGRAMM STARTEN
# ============================================================

if __name__ == "__main__":
    main()