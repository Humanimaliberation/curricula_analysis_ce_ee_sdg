
"""
Dieses Script verarbeitet die Module-Chunks, die in out/ mit LLM-Bewertung generiert wurden.
Es ordnet sie den entsprechenden Modulhandbüchern zu, reichert sie mit Metadaten aus modules/ an
und speichert die Ergebnisse in output_data/ als JSON und CSV.
"""

import os
import json
import csv
import re
import argparse

# 29.09.26: (Matthias) v0.2 - Neuentwurf: Chunks werden über modules/*.json
# wiedergefunden, mit den beim Preprocessing entfernten Metadaten
# angereichert und als JSON + CSV nach output_data/ geschrieben.
# 02.10.26: (Matthias) v0.3 - dict für numerische arrays für CSV-Lesbarkeit; (Copilot) Array-Werte gemäß Dictionaries "aufdröseln" in Extraspalten (""|"0"|"1")
# 02.10.26: (Matthias, Copilot) v0.3 - Data-Fix, Wert für `studiengang` je modulhandbuch vereinheitlicht
# 20.10.26: (Matthias) v0.4 - Optional 03_ergebnisse_abc als Input und 03_ergebnisse_xyz als Output (z.B. Modulliste mit CE+E&E-Industriedaten mit SDG-Daten verbinden)

# ============================================================
# EINSTELLUNGEN
# ============================================================

DIR_MODULES = "00_modulliste_pdf2json"  # Modullisten (werden mit LLM-Daten angereichert)
DIR_LLM_DATA = "02_llm_output"        # Prozessierte (LLM-bewertete) Chunks
DIR_TMP = "03_merged_tmp"             # Wieder zusammengefügte, noch unangereicherte Chunks
DIR_OUTPUT = "03_ergebnisse"          # Fertige, angereicherte Ergebnisse (JSON + CSV)

MUSTER_MODULLISTE = re.compile(r"^(.+)-modulliste\.json$") # Erfasst Modulhandbuch-Namen aus den Dateinamen (z.B. 00_modulliste_pdf2json/)
MUSTER_MODULLISTE_RATED = re.compile(r"^(.+)_rated\.json$") # Erfasst Modulhandbuch-Namen aus bereits angereicherten Ergebnissen (z.B. 03_ergebnisse_ce/), die als Input für einen weiteren Anreicherungs-Durchlauf (z.B. SDG) dienen
MUSTER_OUT_CHUNK = re.compile(r"^(.+)_chunk_(\d+)_of_(\d+)\.json$") # Erfasst Basisname, Chunk-Nummer und Gesamtzahl aus den Dateinamen der Chunks

# ============================================================
# KOMMANDOZEILENARGUMENTE
# ============================================================

parser = argparse.ArgumentParser(description="Postprocess LLM-evaluated module chunks.")
parser.add_argument("--dir_modules", default=DIR_MODULES, help="Directory containing the original module lists (JSON).")
parser.add_argument("--dir_llm_data", default=DIR_LLM_DATA, help="Directory containing the LLM-evaluated chunks.")
parser.add_argument("--dir_tmp", default=DIR_TMP, help="Directory for temporarily merged chunks.")
parser.add_argument("--dir_output", default=DIR_OUTPUT, help="Directory for the final enriched results (JSON + CSV).")
args = parser.parse_args()

DIR_MODULES = args.dir_modules
DIR_LLM_DATA = args.dir_llm_data
DIR_TMP = args.dir_tmp
DIR_OUTPUT = args.dir_output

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

        with open(json_datei, "r", encoding="utf-8") as f:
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
# MODULHANDBÜCHER AUS modules/ ERMITTELN
# ============================================================

def finde_modulhandbuecher(dir_modules):
    """
    Liest modules/ ein und liefert für jede Datei nach dem Schema
    "<Modulhandbuchname>-modulliste.json" das Paar
    (modulhandbuch_name, dateipfad).
    """

    handbuecher = []

    if not os.path.isdir(dir_modules):
        return handbuecher

    for dateiname in sorted(os.listdir(dir_modules)):

        treffer = MUSTER_MODULLISTE.match(dateiname) or MUSTER_MODULLISTE_RATED.match(dateiname)

        if not treffer:
            continue

        modulhandbuch_name = treffer.group(1)
        fp = os.path.join(dir_modules, dateiname)

        handbuecher.append((modulhandbuch_name, fp))

    return handbuecher


# ============================================================
# PASSENDE CHUNKS IN out/ FINDEN
# ============================================================

def indiziere_out_chunks(dir_llm_data):
    """
    Liest alle Chunk-Dateien aus dir_llm_data ein und liefert je Datei
    (basisname, chunk_nummer, gesamtzahl, dateiname).

    Der Basisname enthält bewusst noch den vollständigen Präfix
    "out_<Promptname>_<LLM-Name>_", damit unterschiedliche
    Prompt-/Modell-Läufe für dasselbe Modulhandbuch unterscheidbar
    bleiben (siehe gruppiere_chunks_fuer_handbuch()).
    """

    chunks = []

    if not os.path.isdir(dir_llm_data):
        return chunks

    for dateiname in sorted(os.listdir(dir_llm_data)):

        treffer = MUSTER_OUT_CHUNK.match(dateiname)

        if not treffer:
            continue

        basisname = treffer.group(1)
        chunk_nummer = int(treffer.group(2))
        gesamtzahl = int(treffer.group(3))

        chunks.append((basisname, chunk_nummer, gesamtzahl, dateiname))

    return chunks


def gruppiere_chunks_fuer_handbuch(modulhandbuch_name, alle_out_chunks):
    """
    Filtert alle_out_chunks danach, ob der Basisname mit
    "<Modulhandbuchname>-modulliste" ENDET (statt nur "enthält"), und
    gruppiert die Treffer nach Basisname (= ein Präfix pro
    Prompt-/Modell-Lauf). Das endswith() statt eines reinen
    Substring-Vergleichs verhindert Fehlzuordnungen, falls der
    Modulhandbuchname zufällig auch im Prompt- oder Modellnamen vorkäme.

    Rückgabe:
    { basisname: {"gesamtzahl": N, "chunks": {chunk_nr: dateiname, ...}} }
    """

    erwartetes_suffix = f"{modulhandbuch_name}-modulliste"
    gruppen = {}

    for basisname, chunk_nummer, gesamtzahl, dateiname in alle_out_chunks:

        if not basisname.endswith(erwartetes_suffix):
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
                f"mehrfach in '{DIR_LLM_DATA}' vor. Verwende: {dateiname}"
            )

        gruppe["chunks"][chunk_nummer] = dateiname

    return gruppen


def waehle_vollstaendigen_lauf(gruppen):
    """
    Wählt aus den gefundenen Basisname-Gruppen den Lauf aus, bei dem
    wirklich ALLE Chunks (1 bis Gesamtzahl) vorhanden sind - nur dann
    darf "entchunkt" werden.

    Gibt (basisname, sortierte_dateinamen) zurück, oder None, falls
    kein vollständiger Lauf existiert. Existieren mehrere vollständige
    Läufe (z.B. mehrere Prompt-/Modell-Versuche), wird der mit den
    meisten Chunks gewählt und eine Warnung ausgegeben.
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
    Liest die (sortierten) Chunk-Dateien aus out/ und hängt ihre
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
    Führt für jedes Modul die Original-Felder (aus modules/) mit den
    neuen, vom LLM erzeugten Feldern (aus out/) zusammen.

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

        if isinstance(bewertet, dict):

            for schluessel, wert in bewertet.items():

                if schluessel not in neues_modul:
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

    with open(csv_datei, "w", encoding="utf-8-sig", newline="") as f:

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
# HAUPTPROGRAMM
# ============================================================

def main():

    print()
    print("==============================================")
    print("Postprocessing gestartet")
    print("==============================================")

    if not os.path.isdir(DIR_MODULES):
        print(f"FEHLER: Der Ordner '{DIR_MODULES}' wurde nicht gefunden.")
        return

    if not os.path.isdir(DIR_LLM_DATA):
        print(f"FEHLER: Der Ordner '{DIR_LLM_DATA}' wurde nicht gefunden.")
        return

    os.makedirs(DIR_TMP, exist_ok=True)
    os.makedirs(DIR_OUTPUT, exist_ok=True)

    print()
    print(f"Modules-Ordner: {DIR_MODULES}")
    print(f"Out-Ordner:     {DIR_LLM_DATA}")
    print(f"Tmp-Ordner:     {DIR_TMP}")
    print(f"Output-Ordner:  {DIR_OUTPUT}")

    handbuecher = finde_modulhandbuecher(DIR_MODULES)
    alle_out_chunks = indiziere_out_chunks(DIR_LLM_DATA)

    print()
    print(f"Gefundene Modulhandbücher in '{DIR_MODULES}': {len(handbuecher)}")
    print(f"Gefundene Chunk-Dateien in '{DIR_LLM_DATA}': {len(alle_out_chunks)}")

    if len(handbuecher) == 0 or len(alle_out_chunks) == 0:
        print()
        print("Nichts zu tun.")
        return

    for modulhandbuch_name, fp_modulliste in handbuecher:

        print()
        print("----------------------------------------------")
        print(f"Modulhandbuch: {modulhandbuch_name}")
        print("----------------------------------------------")

        gruppen = gruppiere_chunks_fuer_handbuch(modulhandbuch_name, alle_out_chunks)

        if not gruppen:
            print(f"  Noch keine prozessierten Chunks in '{DIR_LLM_DATA}' gefunden. Übersprungen.")
            continue

        auswahl = waehle_vollstaendigen_lauf(gruppen)

        if auswahl is None:
            print("  Kein vollständiger Lauf vorhanden. Übersprungen.")
            continue

        basisname, chunk_dateinamen = auswahl
        print(f"  Verwende Lauf: {basisname} ({len(chunk_dateinamen)} Chunks)")

        bewertete_module = lese_und_fuege_chunks_zusammen(DIR_LLM_DATA, chunk_dateinamen)

        fp_tmp = os.path.join(DIR_TMP, f"{basisname}_unchunked.json")

        with open(fp_tmp, "w", encoding="utf-8") as f:
            json.dump(bewertete_module, f, ensure_ascii=False, indent=2)

        print(f"  Zusammengefügt: {fp_tmp} ({len(bewertete_module)} Module)")

        modulliste_daten = lese_json_datei(fp_modulliste)

        if modulliste_daten is None:
            continue

        original_module = modulliste_daten.get("modules", [])

        vereinheitliche_studiengang(modulliste_daten, original_module)

        if len(original_module) != len(bewertete_module):
            print(
                f"  FEHLER: Modulanzahl stimmt nicht überein "
                f"(Original: {len(original_module)}, bewertet: {len(bewertete_module)}). "
                "Zusammenführung übersprungen."
            )
            continue

        pruefe_reihenfolge(original_module, bewertete_module)

        angereicherte_module = fuege_metadaten_hinzu(original_module, bewertete_module)

        # Struktur von modules/*.json übernehmen (inkl. studiengang und
        # modules_not_found), nur "modules" durch die angereicherte Liste ersetzen.
        ergebnis = dict(modulliste_daten)
        ergebnis["modules"] = angereicherte_module

        fp_json = os.path.join(DIR_OUTPUT, f"{modulhandbuch_name}_rated.json")

        with open(fp_json, "w", encoding="utf-8") as f:
            json.dump(ergebnis, f, ensure_ascii=False, indent=2)

        print(f"  JSON erstellt: {fp_json}")

        fp_csv = os.path.join(DIR_OUTPUT, f"{modulhandbuch_name}_rated.csv")

        erstelle_csv(fp_csv, angereicherte_module)

        print(f"  CSV erstellt:  {fp_csv}")

    print()
    print("==============================================")
    print("Postprocessing abgeschlossen")
    print("==============================================")
    print()
    print(f"Die Ergebnisse befinden sich in: {DIR_OUTPUT}")
    print()


# ============================================================
# PROGRAMM STARTEN
# ============================================================

if __name__ == "__main__":
    main()