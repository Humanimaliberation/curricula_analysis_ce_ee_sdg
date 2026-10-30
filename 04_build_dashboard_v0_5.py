"""
Erstellt aus den bewerteten Modulhandbüchern in `03_ergebnisse/` ein
eigenständiges HTML-Dashboard und speichert es in `04_grafiken/`.

Das Dashboard ist eine einzelne HTML-Datei ohne externe Abhängigkeiten
(kein Server, kein Plotly/Streamlit, kein CDN). Die Moduldaten werden dazu
in die Vorlage `dashboard_template.html` eingebettet. Diagramme, Suche,
Filter und alle Kennzahlen (Mittelwert, Median, Anteile) rechnet das
Dashboard im Browser, weil sie von den gewählten Filtern abhängen.

Themenbereiche CE/E&E und SDG:

Dieses Skript liest wahlweise CE/E&E-Daten (`ce`, `eeindustrie`), SDG-Daten
(`sdg`) oder beides, je nachdem, was im gewählten `--dir-input` tatsächlich
vorkommt (z.B. `03_ergebnisse_ce/`, `03_ergebnisse_sdg/`,
`03_ergebnisse_ce_sdg/`). Es gibt dafür keinen eigenen Schalter: Welche
Themenbereiche vorliegen, wird anhand der Daten selbst erkannt (Funktion
`_erkenne_bereiche`) und über `meta.bereiche` ans Dashboard durchgereicht.
Die Vorlage zeigt dann nur die dazu passenden Ansichten (z.B. keinen
SDG-Reiter, wenn keine SDG-Daten vorliegen).

Visualisierungen im Dashboard:

A) Module (einzelner Studiengang oder alle Studiengänge):
Visualisierung: Punkte-Raster auf XY-Ebene (ein Punkt je Modul, bei den
mehrwertigen Y-Achsen wie R-Strategien ein Punkt je Modul UND Code)
X-Achse:
    `ce.bezug` bzw. `sdg.bezug` (je nach gewähltem Themenbereich)
Y-Achse (auswählbar):
    CE: `eeindustrie.bezug` | `ce.liste` (R-Strategien) | `ce.kompetenzfelder`
    SDG: `sdg.liste` (UN-SDGs) | `sdg.kompetenzfelder`

B) Anknüpfpotenzial (einzelner Studiengang oder alle Studiengänge):
Visualisierung: Punkte-Raster auf XY-Ebene + Arbeitsliste der Vorschläge
X-Achse:
    `ce.bezug` bzw. `sdg.bezug` (themenoffene Module in eigener Spalte)
Y-Achse:
    `ce.anknuepfpotenzial` bzw. `sdg.anknuepfpotenzial`
Das Anknüpfpotenzial steht auf einer eigenen Achse und wird NICHT mit dem
Bezug verrechnet (kein `max(bezug, anknuepfpotenzial)`).

C) Für den Vergleich von Studiengängen:
Visualisierung: Streudiagramm (ein Punkt je Studiengang) + Tabelle
X-Achse:
    Mittelwert | Median | Anteil ab Stufe 1/2/3 von `ce.bezug`/`sdg.bezug`
Y-Achse (auswählbar):
    CE: dieselben Kennzahlen von `eeindustrie.bezug`, oder Anteil der Module
    mit mindestens einer R-Strategie/einem CE-Kompetenzfeld
    SDG: Anteil der Module mit mindestens einem SDG/SDG-Kompetenzfeld
jeweils von bewertbaren Modulen.

---

Arbeitsschritte:

1. Alle "*_rated.json" aus `03_ergebnisse/` einlesen
   (ein Modulhandbuch = ein Studiengang).
2. Einstufungen auf Formfehler prüfen und Auffälligkeiten sammeln.
3. Jedes Modul auf die Felder reduzieren, die das Dashboard braucht.
4. Daten in die Vorlage einbetten und als `04_grafiken/dashboard.html`
   speichern.
5. Kontrolltabelle und Auffälligkeiten in der Konsole ausgeben.

---

Aufruf im Projektordner (dort, wo auch `03_ergebnisse/` liegt):

- `python 04_build_dashboard_v0_5.py`: Dashboard mit den EINSTELLUNGEN
  unten bauen.
- `python 04_build_dashboard_v0_5.py --dir-input 03_ergebnisse_sdg --dir-output 04_grafiken_sdg`:
  Eigenes Dashboard nur aus den SDG-Daten bauen (eigener Ausgabeordner, damit
  es das CE-Dashboard nicht überschreibt).
- `python 04_build_dashboard_v0_5.py --ohne-texte --ohne-personen`:
  Schlanke Fassung ohne Modultexte und ohne Namen (z.B. zur Veröffentlichung).
- `python 04_build_dashboard_v0_5.py --help`: Alle Optionen anzeigen.

Benötigt nur die Python-Standardbibliothek.
"""

# Changelog
#
# 07.10.26: (Claude) v0.3 - An die Ordnerstruktur der Pipeline angepasst:
# Eingabe aus 03_ergebnisse/, Ausgabe nach 04_grafiken/ (siehe EINSTELLUNGEN),
# Aufruf ohne Pflichtargumente. Benennung und Layout an 04_analyze_v0_2.py
# angeglichen (os/glob statt pathlib, keine Typ-Annotationen). Nicht lesbare
# Dateien werden jetzt übersprungen, statt den Lauf abzubrechen. Neu: Hinweis,
# wenn das Modulfeld "studiengang" vom Namen des Modulhandbuchs abweicht.
#
# 20.10.26: (Claude) v0.4 - SDG-Datenintegration ins Dashboard
# Übergeordnete Reiter (bleibt): Module, Anknüpfpotenzial, Vergleich von Studiengängen
# Neu: Untergeordnete Auswahl, was verglichen werden soll
#   1. CE-Bezug gegen E&E-Industrie-Bezug | R-Strategien | CE-Kompetenzfelder
#   2. SDG-Bezug gegen SDGs (UN-SDGs) | SDG-Kompetenzfelder
# temporäre Note: Umsetzungskonzept zu evaluieren (z.B. Achsen frei auswählen oder Vorauswahl z.B. via Drop-Down Menü oder ganz anders)
#
# 20.10.26: (Claude) v0.5 - SDG-Felder werden jetzt tatsächlich eingelesen, und
# zwar unabhängig von CE/E&E (jedes Modul kann `ce`/`eeindustrie`, `sdg`, beides
# oder keins von beidem haben; welche Themenbereiche insgesamt vorliegen, wird
# pro Lauf anhand der Daten erkannt, siehe `_erkenne_bereiche`). Validierung von
# `sdg.liste` berücksichtigt, dass SDGs 1 bis 17 kodiert sind (kein Code "0").
# Kontrolltabelle zeigt SDG-Spalten nur, wenn SDG-Daten vorliegen.


import os
import re
import sys
import json
import glob
import html
import math
import argparse
import statistics

from datetime import date
from collections import Counter

# ============================================================
# EINSTELLUNGEN
# ============================================================

DIR_INPUT = "03_ergebnisse"                # Fertige, angereicherte Ergebnisse ("*_rated.json")
DIR_OUTPUT = "04_grafiken"                 # Verzeichnis für das generierte Dashboard

DATEI_VORLAGE = "dashboard_template.html"  # HTML-Vorlage, liegt im Projektordner neben diesem Skript
DATEI_OUTPUT = "dashboard.html"            # Dateiname des Dashboards in DIR_OUTPUT

TITEL = "KreisEL Modulbewertung"           # Überschrift und Seitentitel des Dashboards
PROMPT_VERSION = "ce v0.2 / sdg v0.2"      # Version(en) des Bewertungsprompts, erscheint in der Fußzeile

PLATZHALTER_DATEN = "__DASHBOARD_DATEN__"  # Stelle in der Vorlage für die Moduldaten (JSON)
PLATZHALTER_TITEL = "__TITEL__"            # Stelle in der Vorlage für den Seitentitel

# Erlaubte Werte und Codebereiche laut systemprompt_ce_v0_2.md / systemprompt_sdg_v0_2.md
BEWERTBARKEITEN = ["vollstaendig", "eingeschraenkt", "themenoffen"]
STUFEN_BEREICH = [0, 5]                    # bezug/anknuepfpotenzial liegen laut Schema in 0-5 (CE, E&E und SDG)
MAX_CODE_R_STRATEGIE = 9                   # ce.liste: R0 bis R9
MAX_CODE_CE_KOMPETENZFELD = 10             # ce.kompetenzfelder: 0 bis 10
MAX_CODE_EE_KOMPETENZFELD = 13             # eeindustrie.ekompetenzfelder: 0 bis 13
MIN_CODE_SDG = 1                           # sdg.liste: 1 bis 17, bewusst OHNE Code "0" (anders als die übrigen Codelisten)
MAX_CODE_SDG = 17
MAX_CODE_SDG_KOMPETENZFELD = 7             # sdg.kompetenzfelder: 0 bis 7

# Schwellen für "leicht erschließbar" in der Kontrolltabelle. Für das Dashboard
# selbst stehen dieselben Schwellen in dashboard_template.html
# (BEZUG_GERING, POT_HOCH); bei Änderungen bitte an beiden Stellen anpassen.
BEZUG_GERING = 1                           # bezug 0 bis 1 gilt als "kaum Bezug"
POTENZIAL_HOCH = 4                         # anknuepfpotenzial 4 bis 5 gilt als "hoch"


# ============================================================
# HILFSFUNKTIONEN: WERTE PRÜFEN UND VEREINHEITLICHEN
# ============================================================

def _text(wert):
    """ Leere Strings und None werden einheitlich zu None, alles andere zu bereinigtem Text. """

    if wert is None:
        return None

    text = str(wert).strip()

    return text or None


def _zahl(wert):
    """
    Zahlen kommen als int/float oder als Text ("5", "7,5"). Alles andere
    (auch NaN, z.B. aus pandas-Exporten) gilt als fehlend.
    """

    if wert is None or isinstance(wert, bool):
        return None

    if isinstance(wert, str):
        try:
            wert = float(wert.strip().replace(",", "."))
        except ValueError:
            return None

    if not isinstance(wert, (int, float)) or not math.isfinite(wert) or wert < 0:
        return None

    return int(wert) if float(wert).is_integer() else round(float(wert), 2)


def _melde(meldungen, fp, text):
    """ Merkt eine Auffälligkeit vor; alle Meldungen werden am Ende gesammelt ausgegeben. """

    meldungen.append((os.path.basename(fp), text))


def _stufe(wert, feld, modul, fp, meldungen):
    """
    Eine Stufe ist eine ganze Zahl von 0 bis 5 oder None (nicht bewertbar).
    Ungültige Werte werden gemeldet und wie fehlende Werte behandelt, damit
    sie nicht als falsche Nullbefunde in die Kennzahlen eingehen.
    """

    if wert is None:
        return None

    # Stufen aus CSV-Exporten kommen als Text ("3")
    if isinstance(wert, str) and wert.strip().isdigit():
        wert = int(wert.strip())

    # NaN (z.B. aus pandas-Exporten) bedeutet "kein Wert"
    if isinstance(wert, float) and math.isnan(wert):
        return None

    gueltig = (
        isinstance(wert, (int, float))
        and not isinstance(wert, bool)
        and math.isfinite(wert)
        and int(wert) == wert
        and STUFEN_BEREICH[0] <= wert <= STUFEN_BEREICH[1]
    )

    if not gueltig:
        _melde(meldungen, fp, f"{modul}: {feld} = {wert!r} ist keine Stufe 0 bis 5 und wird als fehlend behandelt")
        return None

    return int(wert)


def _codes(wert, max_code, feld, modul, fp, meldungen, min_code=0):
    """
    Codelisten (R-Strategien, Kompetenzfelder, SDGs): nur gültige, eindeutige
    Ganzzahlen von min_code bis max_code behalten, aufsteigend sortiert.
    min_code ist normalerweise 0, für `sdg.liste` aber 1 (kein Code "0").
    """

    if not wert:
        return []

    codes = []

    for code in wert:

        if isinstance(code, bool) or not isinstance(code, int) or not min_code <= code <= max_code:
            _melde(meldungen, fp, f"{modul}: {feld} enthält den unbekannten Code {code!r}")
            continue

        if code not in codes:
            codes.append(code)

    return sorted(codes)


def _person(wert):
    """
    Personenangaben kommen als {"title": ..., "full_name": ...}, als Liste
    davon oder als Text. Rückgabe: ein Text wie "Prof. Dr. M. Gültas".
    """

    if not wert:
        return None

    if isinstance(wert, dict):
        return _text(" ".join(t for t in (_text(wert.get("title")), _text(wert.get("full_name"))) if t))

    if isinstance(wert, list):
        return _text(", ".join(p for p in (_person(w) for w in wert) if p))

    return _text(wert)


def _modul_eintrag(m, sg_index, fp, meldungen, bereiche, ohne_texte=False, ohne_personen=False, leere_module_behalten=False):
    """
    Reduziert ein Modul aus "*_rated.json" auf die Felder, die das
    Dashboard braucht, und prüft dabei die Regeln aus den Bewertungsprompts
    (systemprompt_ce_v0_2.md, systemprompt_sdg_v0_2.md). sg_index verweist
    auf den Studiengang in der Liste, die lade_module() zurückgibt.

    `bereiche` (dict mit "ce"/"sdg") legt fest, welche Themenbereiche im
    gesamten Lauf überhaupt vorkommen (siehe `_erkenne_bereiche`); nur dafür
    werden Felder ausgegeben und auf Vollständigkeit geprüft. Ein Modul ohne
    CE-Feld fällt also nur dann auf, wenn andere Module im selben Lauf
    CE-Felder haben.
    """

    name = _text(m.get("modulbezeichnung")) or "(ohne Bezeichnung)"
    ce = m.get("ce") if isinstance(m.get("ce"), dict) else {}
    ee = m.get("eeindustrie") if isinstance(m.get("eeindustrie"), dict) else {}
    sdg = m.get("sdg") if isinstance(m.get("sdg"), dict) else {}

    if bereiche["ce"] and (not ce or not ee):
        _melde(meldungen, fp, f"{name}: Feld 'ce' oder 'eeindustrie' fehlt")

    if bereiche["sdg"] and not sdg:
        _melde(meldungen, fp, f"{name}: Feld 'sdg' fehlt")

    bewertbarkeit = m.get("bewertbarkeit")

    if bewertbarkeit not in BEWERTBARKEITEN:
        _melde(meldungen, fp, f"{name}: unbekannte Bewertbarkeit {bewertbarkeit!r}, als 'eingeschraenkt' behandelt")
        bewertbarkeit = "eingeschraenkt"

    ce_bezug = _stufe(ce.get("bezug"), "ce.bezug", name, fp, meldungen) if bereiche["ce"] else None
    ee_bezug = _stufe(ee.get("bezug"), "eeindustrie.bezug", name, fp, meldungen) if bereiche["ce"] else None
    ce_potenzial = _stufe(ce.get("anknuepfpotenzial"), "ce.anknuepfpotenzial", name, fp, meldungen) if bereiche["ce"] else None
    sdg_bezug = _stufe(sdg.get("bezug"), "sdg.bezug", name, fp, meldungen) if bereiche["sdg"] else None
    sdg_potenzial = _stufe(sdg.get("anknuepfpotenzial"), "sdg.anknuepfpotenzial", name, fp, meldungen) if bereiche["sdg"] else None
    ziele = _text(m.get("qualifikationsziele"))
    inhalte = _text(m.get("inhalte"))

    # Regeln aus den Bewertungsprompts gegenprüfen, je Themenbereich getrennt
    if bewertbarkeit == "themenoffen":
        if bereiche["ce"] and (ce_bezug is not None or ee_bezug is not None):
            _melde(meldungen, fp, f"{name}: themenoffen, hat aber eine CE- oder E&E-Bezugsstufe; die Stufe wird ignoriert")
            ce_bezug = ee_bezug = None
        if bereiche["sdg"] and sdg_bezug is not None:
            _melde(meldungen, fp, f"{name}: themenoffen, hat aber eine SDG-Bezugsstufe; die Stufe wird ignoriert")
            sdg_bezug = None
    else:
        if bereiche["ce"] and (ce_bezug is None or ee_bezug is None):
            _melde(meldungen, fp, f"{name}: nicht themenoffen, aber ohne CE- oder E&E-Bezugsstufe")
        if bereiche["sdg"] and sdg_bezug is None:
            _melde(meldungen, fp, f"{name}: nicht themenoffen, aber ohne SDG-Bezugsstufe")

    if ce_potenzial is not None and ce_potenzial >= 3 and not _text(ce.get("anknuepfvorschlag")):
        _melde(meldungen, fp, f"{name}: CE-Anknüpfpotenzial {ce_potenzial}, aber kein Anknüpfvorschlag")

    if sdg_potenzial is not None and sdg_potenzial >= 3 and not _text(sdg.get("anknuepfvorschlag")):
        _melde(meldungen, fp, f"{name}: SDG-Anknüpfpotenzial {sdg_potenzial}, aber kein Anknüpfvorschlag")

    # Module ganz ohne Beschreibung sind nicht bewertbar. Eine 0 wäre hier
    # ein falscher Nullbefund (vgl. Feld `bewertbarkeit` im Systemprompt).
    ohne_beschreibung = not ziele and not inhalte and bewertbarkeit != "themenoffen"

    if ohne_beschreibung and not leere_module_behalten:
        _melde(meldungen, fp, f"{name}: weder Qualifikationsziele noch Inhalte vorhanden, gilt als nicht bewertbar "
                              f"(bewertet war CE {ce_bezug}, E&E {ee_bezug}, SDG {sdg_bezug})")
        bewertbarkeit = "ohne_beschreibung"
        ce_bezug = ee_bezug = ce_potenzial = sdg_bezug = sdg_potenzial = None

    pflicht = m.get("ist_pflichtmodul")

    eintrag = {
        "sg": sg_index,
        "name": name,
        "seite": m.get("seite") if isinstance(m.get("seite"), int) else None,
        "credits": _zahl(m.get("credits")),
        "semester": _text(m.get("studiensemester")),
        "pflicht": pflicht if isinstance(pflicht, bool) else None,
        "vertiefungen": [v for v in (_text(v) for v in (m.get("vertiefungen") or [])) if v],
        "bewertbarkeit": bewertbarkeit,
    }

    if bereiche["ce"]:
        eintrag.update({
            "ce": ce_bezug,
            "ee": ee_bezug,
            "pot": ce_potenzial,
            "ce_unsicher": None if ce_bezug is None else bool(ce.get("unsicher")),
            "ee_unsicher": None if ee_bezug is None else bool(ee.get("unsicher")),
            "r": _codes(ce.get("liste"), MAX_CODE_R_STRATEGIE, "ce.liste", name, fp, meldungen),
            "ce_kf": _codes(ce.get("kompetenzfelder"), MAX_CODE_CE_KOMPETENZFELD, "ce.kompetenzfelder", name, fp, meldungen),
            "ee_kf": _codes(ee.get("ekompetenzfelder"), MAX_CODE_EE_KOMPETENZFELD, "eeindustrie.ekompetenzfelder", name, fp, meldungen),
            "ce_inhalte": [t for t in (_text(t) for t in (ce.get("relevante_inhalte") or [])) if t],
            "ee_inhalte": [t for t in (_text(t) for t in (ee.get("relevante_inhalte") or [])) if t],
            "ce_begruendung": _text(ce.get("begruendung")),
            "ee_begruendung": _text(ee.get("begruendung")),
            "vorschlag": _text(ce.get("anknuepfvorschlag")),
        })

    if bereiche["sdg"]:
        eintrag.update({
            "sdg": sdg_bezug,
            "sdg_pot": sdg_potenzial,
            "sdg_unsicher": None if sdg_bezug is None else bool(sdg.get("unsicher")),
            "sdg_liste": _codes(sdg.get("liste"), MAX_CODE_SDG, "sdg.liste", name, fp, meldungen, min_code=MIN_CODE_SDG),
            "sdg_kf": _codes(sdg.get("kompetenzfelder"), MAX_CODE_SDG_KOMPETENZFELD, "sdg.kompetenzfelder", name, fp, meldungen),
            "sdg_inhalte": [t for t in (_text(t) for t in (sdg.get("relevante_inhalte") or [])) if t],
            "sdg_begruendung": _text(sdg.get("begruendung")),
            "sdg_vorschlag": _text(sdg.get("anknuepfvorschlag")),
        })

    if not ohne_personen:
        eintrag["verantwortung"] = _person(m.get("modulverantwortung"))
        eintrag["lehrende"] = [p for p in (_person(l) for l in (m.get("lehrende") or [])) if p]

    if not ohne_texte:
        eintrag["ziele"] = ziele
        eintrag["inhalte"] = inhalte

    return eintrag


# ============================================================
# DATEN EINLESEN
# ============================================================

def _kennung(fp, vergeben):
    """
    Kennung des Studiengangs für Links ins Dashboard (#sg=cid_256):
    "cid_256" aus dem Dateinamen, sonst der Dateiname ohne Endung. Bereits
    vergebene Kennungen bekommen eine laufende Nummer.
    """

    dateiname = os.path.basename(fp)
    treffer = re.search(r"cid_(\d+)", dateiname)
    basis = f"cid_{treffer.group(1)}" if treffer else os.path.splitext(dateiname)[0]

    kennung = basis
    nr = 2

    while kennung in vergeben:
        kennung = f"{basis}_{nr}"
        nr += 1

    vergeben.add(kennung)

    return kennung


def _erkenne_bereiche(roh):
    """
    Erkennt, welche Themenbereiche (CE/E&E, SDG) in den eingelesenen
    Modulhandbüchern tatsächlich vorkommen, damit das Dashboard nur dazu
    passende Ansichten zeigt (siehe PLATZHALTER_DATEN/meta.bereiche). Ein
    Mischbetrieb, bei dem nur ein Teil der Dateien SDG-Daten hat, ist
    möglich; maßgeblich ist, ob IRGENDEIN Modul das jeweilige Feld hat.
    """

    ce = sdg = False

    for _fp, _studiengang, module, _nicht_gefunden in roh:
        for m in module:
            ce = ce or isinstance(m.get("ce"), dict)
            sdg = sdg or isinstance(m.get("sdg"), dict)
        if ce and sdg:
            break

    return {"ce": ce, "sdg": sdg}


def lade_module(dir_input=DIR_INPUT, ohne_texte=False, ohne_personen=False, leere_module_behalten=False):
    """
    Liest alle "*_rated.json" aus dir_input ein. Ein Modulhandbuch (eine
    Datei) ist dabei ein Studiengang; sein Name kommt aus dem Feld
    "studiengang" auf Dateiebene. Fehlerhafte Dateien werden übersprungen,
    damit ein einzelnes kaputtes Modulhandbuch nicht das gesamte Dashboard
    verhindert.

    Rückgabe: (studiengaenge, module, meldungen, uebersprungen, bereiche)
    - studiengaenge: Liste von Dicts, alphabetisch nach Name
    - module: flache Liste aller Module; "sg" ist der Index in studiengaenge
    - meldungen: Liste von (dateiname, text) mit Auffälligkeiten
    - uebersprungen: Liste der nicht lesbaren Dateien
    - bereiche: dict {"ce": bool, "sdg": bool}, siehe _erkenne_bereiche()
    """

    roh = []
    meldungen = []
    uebersprungen = []

    for fp in sorted(glob.glob(os.path.join(dir_input, "*_rated.json"))):

        try:
            with open(fp, "r", encoding="utf-8") as f:
                daten = json.load(f)
        except (OSError, ValueError) as e:   # ValueError umfasst JSONDecodeError und UnicodeDecodeError
            print(f"WARNUNG: {fp} konnte nicht gelesen werden ({e}), übersprungen.")
            uebersprungen.append(fp)
            continue

        # Reine Modulliste ohne Rahmenobjekt zulassen
        if isinstance(daten, list):
            daten = {"modules": daten}

        module = daten.get("modules") if isinstance(daten, dict) else None

        if not isinstance(module, list):
            print(f"WARNUNG: {fp} enthält kein Feld 'modules' mit einer Liste, übersprungen.")
            uebersprungen.append(fp)
            continue

        module = [m for m in module if isinstance(m, dict)]

        # Name des Studiengangs: Feld auf Dateiebene, sonst der häufigste Wert
        # in den Modulen, sonst der Dateiname.
        namen_in_modulen = Counter(s for s in (_text(m.get("studiengang")) for m in module) if s)
        studiengang = _text(daten.get("studiengang"))

        if not studiengang and namen_in_modulen:
            studiengang = namen_in_modulen.most_common(1)[0][0]

        if not studiengang:
            studiengang = os.path.splitext(os.path.basename(fp))[0]
            _melde(meldungen, fp, "kein Feld 'studiengang', Dateiname wird als Name verwendet")

        # Uneinheitliche Benennung innerhalb eines Modulhandbuchs sichtbar machen
        # (vgl. README, "Hürden"): Alle Module zählen zum Modulhandbuch.
        abweichend = {s: n for s, n in namen_in_modulen.items() if s != studiengang}

        if abweichend:
            beispiel = max(abweichend, key=abweichend.get)
            _melde(meldungen, fp, f"Feld 'studiengang' weicht bei {sum(abweichend.values())} von {len(module)} Modulen "
                                  f"vom Namen des Modulhandbuchs ab (z.B. '{beispiel}'); alle Module zählen zu '{studiengang}'")

        roh.append((fp, studiengang, module, daten.get("modules_not_found") or []))

    bereiche = _erkenne_bereiche(roh)

    if not bereiche["ce"] and not bereiche["sdg"] and roh:
        _melde(meldungen, "(alle Dateien)", "Weder CE/E&E- noch SDG-Felder gefunden; Module werden ohne Bewertungsfelder dargestellt")

    # Alphabetisch nach Name; gleichnamige Studiengänge bekommen ihre Kennung in den Namen
    roh.sort(key=lambda r: (r[1].casefold(), os.path.basename(r[0])))
    haeufigkeit = Counter(r[1] for r in roh)

    vergeben = set()
    studiengaenge = []
    alle_module = []

    for sg_index, (fp, studiengang, module, nicht_gefunden) in enumerate(roh):

        kennung = _kennung(fp, vergeben)

        doppelt = [n for n, anzahl in Counter(_text(m.get("modulbezeichnung")) for m in module).items() if anzahl > 1]

        if doppelt:
            _melde(meldungen, fp, "Modulnamen mehrfach vorhanden: " + ", ".join(str(d) for d in doppelt))

        fachbereiche = Counter(fb for fb in (_text(m.get("fachbereich")) for m in module) if fb)

        # Module, die im Modulhandbuch nur namentlich gelistet sind (ohne Beschreibung)
        nicht_erfasst = [
            n for n in (_text(x.get("modulbezeichnung")) if isinstance(x, dict) else _text(x) for x in nicht_gefunden) if n
        ]

        studiengaenge.append({
            "id": kennung,
            "name": f"{studiengang} ({kennung})" if haeufigkeit[studiengang] > 1 else studiengang,
            "datei": os.path.basename(fp),
            "fachbereich": fachbereiche.most_common(1)[0][0] if fachbereiche else None,
            "nicht_erfasst": nicht_erfasst,
        })

        alle_module.extend(
            _modul_eintrag(m, sg_index, fp, meldungen, bereiche, ohne_texte, ohne_personen, leere_module_behalten)
            for m in module
        )

    return studiengaenge, alle_module, meldungen, uebersprungen, bereiche


# ============================================================
# KONTROLLTABELLE (KONSOLE)
# ============================================================

def _kennwert(werte, funktion):
    """ Mittelwert/Median als Text mit zwei Nachkommastellen, "–" ohne Werte. """

    return f"{funktion(werte):.2f}" if werte else "–"


def _uebersicht(studiengaenge, module, bereiche):
    """
    Kontrolltabelle für die Konsole, eine Zeile je Studiengang. Dieselben
    Werte zeigt das Dashboard, solange dort kein Filter gesetzt ist. Welche
    Spalten erscheinen, hängt von `bereiche` ab (CE/E&E- und/oder
    SDG-Spalten). Immer dabei: Module gesamt, bewertbar, themenoffen
    ("offen"), ohne Beschreibung ("leer"), im Modulhandbuch nur gelistet
    ("fehlt").
    """

    kopf = [("Studiengang", 46, "<"), ("Module", 6, ">"), ("bewertb.", 8, ">"),
            ("offen", 5, ">"), ("leer", 4, ">"), ("fehlt", 5, ">")]

    if bereiche["ce"]:
        kopf += [("Ø CE", 5, ">"), ("Ø E&E", 5, ">"), ("Md CE", 5, ">"), ("Md E&E", 6, ">"), ("leicht", 6, ">")]

    if bereiche["sdg"]:
        kopf += [("Ø SDG", 5, ">"), ("Md SDG", 6, ">")]

    def zeile(werte):
        return " ".join(f"{str(w):{ausrichtung}{breite}}" for w, (_, breite, ausrichtung) in zip(werte, kopf))

    zeilen = [zeile([name for name, _, _ in kopf])]
    leitfeld = "ce" if bereiche["ce"] else "sdg"   # bestimmt, was als "bewertbares Modul" zählt

    for sg_index, sg in enumerate(studiengaenge):

        teil = [m for m in module if m["sg"] == sg_index]
        bewertbar = [m for m in teil if m.get(leitfeld) is not None]

        werte = [
            sg["name"][:46], len(teil), len(bewertbar),
            sum(m["bewertbarkeit"] == "themenoffen" for m in teil),
            sum(m["bewertbarkeit"] == "ohne_beschreibung" for m in teil),
            len(sg["nicht_erfasst"]),
        ]

        if bereiche["ce"]:
            ce_werte = [m["ce"] for m in bewertbar if m["ce"] is not None]
            ee_werte = [m["ee"] for m in teil if m.get("ee") is not None]
            leicht = sum(
                1 for m in bewertbar
                if m.get("pot") is not None and m["ce"] <= BEZUG_GERING and m["pot"] >= POTENZIAL_HOCH
            )
            werte += [_kennwert(ce_werte, statistics.mean), _kennwert(ee_werte, statistics.mean),
                      _kennwert(ce_werte, statistics.median), _kennwert(ee_werte, statistics.median), leicht]

        if bereiche["sdg"]:
            sdg_werte = [m["sdg"] for m in teil if m.get("sdg") is not None]
            werte += [_kennwert(sdg_werte, statistics.mean), _kennwert(sdg_werte, statistics.median)]

        zeilen.append(zeile(werte))

    return "\n".join(zeilen)


# ============================================================
# HTML-EXPORT ("python 04_build_dashboard_v0_5.py")
# ============================================================

def _einbetten(vorlage, daten, titel):
    """
    Setzt Seitentitel und Moduldaten in die HTML-Vorlage ein. Gibt None
    zurück, wenn die Vorlage die Platzhalter nicht genau einmal enthält
    (z.B. weil versehentlich ein fertiges Dashboard als Vorlage dient).
    """

    for platzhalter in (PLATZHALTER_DATEN, PLATZHALTER_TITEL):
        if vorlage.count(platzhalter) != 1:
            print(f"WARNUNG: Die Vorlage muss den Platzhalter {platzhalter} genau einmal enthalten. Kein Export.")
            return None

    # "<" wird maskiert, damit kein Modultext das <script>-Element der
    # Vorlage vorzeitig beenden kann (Modultexte stammen aus PDFs).
    daten_json = json.dumps(daten, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")

    return vorlage.replace(PLATZHALTER_TITEL, html.escape(titel)).replace(PLATZHALTER_DATEN, daten_json)


def exportiere_html(studiengaenge, module, bereiche, dir_output=DIR_OUTPUT, datei_vorlage=DATEI_VORLAGE,
                    titel=TITEL, prompt_version=PROMPT_VERSION):
    """
    Exportiert das Dashboard als eine einzelne, eigenständige HTML-Datei
    nach dir_output, die direkt im Browser lauffähig ist - ohne Server und
    ohne Internetverbindung.
    """

    try:
        with open(datei_vorlage, "r", encoding="utf-8") as f:
            vorlage = f.read()
    except OSError as e:
        print(f"WARNUNG: Vorlage '{datei_vorlage}' konnte nicht gelesen werden ({e}). Kein Export.")
        print("         Bitte das Skript im Projektordner ausführen, in dem auch die Vorlage liegt.")
        return None

    daten = {
        "meta": {"titel": titel, "erstellt": date.today().isoformat(), "prompt_version": prompt_version, "bereiche": bereiche},
        "studiengaenge": studiengaenge,
        "module": module,
    }

    dashboard_html = _einbetten(vorlage, daten, titel)

    if dashboard_html is None:
        return None

    os.makedirs(dir_output, exist_ok=True)

    fp = os.path.join(dir_output, DATEI_OUTPUT)

    with open(fp, "w", encoding="utf-8") as f:
        f.write(dashboard_html)

    bereiche_text = "+".join(k.upper() for k in ("ce", "sdg") if bereiche.get(k)) or "ohne Bewertungsfelder"
    print(f"Dashboard exportiert: {fp} ({os.path.getsize(fp) / 1024:.0f} KB, "
          f"Themenbereiche: {bereiche_text}, Studiengänge: {len(studiengaenge)}, Module: {len(module)})")

    return fp


# ============================================================
# PROGRAMM STARTEN
# ============================================================

def _parse_args():
    """ Kommandozeilenoptionen. Ohne Angaben gelten die EINSTELLUNGEN oben. """

    parser = argparse.ArgumentParser(
        description="Baut aus den bewerteten Modulhandbüchern (*_rated.json) ein eigenständiges HTML-Dashboard."
    )

    parser.add_argument("--dir-input", default=DIR_INPUT,
                        help=f"Ordner mit den *_rated.json (Standard: {DIR_INPUT})")
    parser.add_argument("--dir-output", default=DIR_OUTPUT,
                        help=f"Ordner für {DATEI_OUTPUT} (Standard: {DIR_OUTPUT})")
    parser.add_argument("--titel", default=TITEL,
                        help=f"Titel des Dashboards (Standard: {TITEL})")
    parser.add_argument("--prompt-version", default=PROMPT_VERSION,
                        help=f"Version des Bewertungsprompts für die Fußzeile (Standard: {PROMPT_VERSION})")
    parser.add_argument("--ohne-texte", action="store_true",
                        help="Qualifikationsziele und Inhalte weglassen (kleinere Datei)")
    parser.add_argument("--ohne-personen", action="store_true",
                        help="Modulverantwortliche und Lehrende weglassen")
    parser.add_argument("--leere-module-behalten", action="store_true",
                        help="Module ohne Beschreibung mit ihren Einstufungen (meist 0) in den Kennzahlen belassen")

    return parser.parse_args()


if __name__ == "__main__":

    args = _parse_args()

    studiengaenge, module, meldungen, uebersprungen, bereiche = lade_module(
        dir_input=args.dir_input,
        ohne_texte=args.ohne_texte,
        ohne_personen=args.ohne_personen,
        leere_module_behalten=args.leere_module_behalten,
    )

    if not module:
        print(f"WARNUNG: Keine Module in '{args.dir_input}' gefunden. Kein Export.")
        print("         Bitte zuerst 03_postprocess_vX_X.py ausführen und dieses Skript im Projektordner starten.")
        sys.exit(1)

    print(_uebersicht(studiengaenge, module, bereiche))

    if meldungen:
        print(f"\nAuffälligkeiten ({len(meldungen)}):")
        for dateiname, text in meldungen:
            print(f"  [{dateiname}] {text}")

    if uebersprungen:
        print(f"\nWARNUNG: {len(uebersprungen)} Datei(en) übersprungen und nicht im Dashboard:")
        for fp in uebersprungen:
            print(f"  {fp}")

    print()

    fp = exportiere_html(
        studiengaenge,
        module,
        bereiche,
        dir_output=args.dir_output,
        titel=args.titel,
        prompt_version=args.prompt_version,
    )

    if fp is None:
        sys.exit(1)
