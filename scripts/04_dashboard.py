"""
Erstellt aus den bewerteten Modulhandbüchern (`*.json` aus 03_postprocess.py, via -i/--input) ein
eigenständiges HTML-Dashboard und speichert es nach -o/--output.

Das Dashboard ist eine einzelne HTML-Datei ohne externe Abhängigkeiten
(kein Server, kein Plotly/Streamlit, kein CDN). Die Moduldaten werden dazu
in die Vorlage `dashboard_template.html` eingebettet. Diagramme, Suche,
Filter und alle Kennzahlen (Mittelwert, Median, Anteile, ECTS-Gewichtung)
rechnet das Dashboard im Browser, weil sie von den gewählten Filtern abhängen.

Datenformat: Bewertungen nach den Systemprompts ab v0.7
(`prompt_ce_v0_7.md`/`_v0_8.md`/`_v0_9.md`, `prompt_sdg_v0_7.md`/
`_v0_8.md`/`_v0_9.md`). v0.7 und v0.8 haben dasselbe Ausgabeformat des
Unterobjekts `anknuepfung` (Modell gibt `ziel_bezug` aus); ab v0.9 ändert
sich dieses Format (`andock_inhalte`, `andock_qualifikationsziele`,
`fachuebergreifend` statt `ziel_bezug`; siehe `anknuepfung_v0_9.py`) und wird
anhand der vorhandenen Felder automatisch erkannt. Dateien im älteren Format
(v0.2 mit `anknuepfpotenzial`, `liste`, `eeindustrie`) werden erkannt und
übersprungen.

Themenbereiche CE/E&E und SDG:

Welche Themenbereiche vorliegen (`ce`/`ee_industrie`, `sdg` oder beides),
wird anhand der Daten selbst erkannt (Funktion `_erkenne_bereiche`) und über
`meta.bereiche` ans Dashboard durchgereicht. Die Vorlage zeigt dann nur die
dazu passenden Ansichten.

Prompts und Personen:

Das Dashboard enthält im Fuß standardmäßig die Prompts, mit denen die Bewertungen
erzeugt wurden: Dateiname, SHA-256, Modell und der Text als formatiertes Markdown. Quelle
ist `_prompts.json` in den Eingabeordnern (von 03_postprocess.py aus den 02-Ordnern
gesammelt, mit dem Text, der tatsächlich gesendet wurde); `--prompt-dateien` ergänzt
Prompt-Dateien direkt (z.B. für ältere Läufe ohne `_prompts.json`), `--ohne-prompts`
lässt sie weg. Namen von Modulverantwortlichen und Lehrenden sind standardmäßig nicht
enthalten; `--mit-personen` nimmt sie auf (03_postprocess.py --ohne-personen entfernt sie
schon aus den Ergebnissen).

Hochschulprofil und Codelisten:

Alles Hochschulspezifische steht im Hochschulprofil (hochschulprofil.toml im Repo-Root, ein anderes über
--hochschulprofil bzw. die Umgebungsvariable HOCHSCHULPROFIL): Titel, Name der Hochschule, Fachbereiche mit
Kürzeln und Aliasen sowie die Kennungen der Studiengänge (an der FH SWF CID und EXA-ID). Die Bezeichnungen der
Codes, Bezugsstufen und Eingriffstiefen stehen in prompts/codelisten.toml. Beides liest _konfiguration.py;
dieses Skript prüft damit die Codes und gibt Profil und Codelisten an das Dashboard weiter (meta.kennungen,
meta.codelisten, meta.regeln). Die Vorlage enthält keine eigenen Codelisten. Die Bezeichnungen werden mit den
Prompts des Laufs abgeglichen; Abweichungen meldet die Konsole.

Metadaten des Studiengangs:

Fachbereich, Standort(e) und Kennungen stammen aus dem Feld `studiengang_meta` auf
Dateiebene (an der FH SWF aus studiengaenge.db, siehe `_studiengang_metadaten`), Kennungen
ersatzweise aus dem Dateinamen ([dateinamen] im Profil). Das Dashboard zeigt sie im
Modulblatt und bietet die vorkommenden Fachbereiche im Schlagwortfilter an; eine feste Liste
der Fachbereiche gibt es nicht. Abweichende Schreibweisen lassen sich über die Aliase im Profil
vereinheitlichen; die Konsole listet dazu alle Fachbereiche.

Zu jedem Fachbereich gehört ein einheitliches Kürzel (Profil, z. B. "E&I", "TBW"; Feld
`fb_kurz`). Die Studiengangswahl des Dashboards nennt es mit den Kennungen, die das Profil dafür
vorsieht, neben jedem Studiengang ("E&I · CID 1031"), Suche dort auch nach Kürzel, Kennung und
Standort. Gleichnamige Studiengänge (z. B. dreimal "Elektrotechnik B.Eng.") erhalten im
Anzeigenamen `name` überall im Dashboard den Zusatz "(Kürzel, CID n)" mit der Kennung für Links;
`name_basis` ist der Name ohne Zusatz. Fachbereiche ohne Kürzel meldet die Konsole.

Eindeutige Module und Verwendungen:

Jedes Modul trägt die Inhaltskennung `inhalt_id` (aus 03_postprocess.py, sonst hier aus
Titel, Inhalten und Qualifikationszielen berechnet, siehe _modulindex.py). Module mit
derselben Kennung sind ein Modul mit mehreren Verwendungen (Studiengänge). Die Ansicht eines
einzelnen Studiengangs zeigt alle seine Verwendungen; für mehrere oder alle Studiengänge wählt
das Dashboard die Zählweise "je Modul" (Standard, jedes Modul einmal) oder "je Verwendung".
Bewertungen und Texte stehen je Inhalt nur einmal im HTML (DATEN.inhalte). Weichen die
Bewertungen derselben Kennung voneinander ab (Lauf ohne --dedup), bleiben sie je Verwendung
erhalten und sind im Modulblatt gekennzeichnet; die Konsole nennt ihre Zahl.

Varianten:

Varianten sind ähnliche, nicht gleiche Fassungen eines Moduls (gleiche HIS-Modulnummer oder
gleicher Titel mit ähnlichem Text; Gruppe `variante` aus dem Modulindex von 03_postprocess.py,
im Dashboard `var`). Sie sind getrennt bewertet. Der Umschalter "Varianten: getrennt |
zusammen" im Dashboard zählt sie unter "je Modul" als ein Modul: Text und Bewertung stammen
von der häufigsten Fassung der betrachteten Studiengänge (Zahl der Verwendungen; bei
Gleichstand alphanumerisch nach Modulname, dann nach dem ersten Studiengang der Fassung, dann
nach Kennung), Reichweite und Modulblatt umfassen alle Fassungen, abweichende Fassungen sind
dort mit * gekennzeichnet. Die Verwendungen behalten ihre eigene Bewertung. Den Startzustand
legt --varianten-zusammen fest (Standard: getrennt); die Konsole nennt die Zahl der Gruppen.

Visualisierungen im Dashboard:

A) Module (ein, mehrere oder alle Studiengänge; Mehrfachauswahl in der Studiengangswahl):
Punkte-Raster, ein Punkt je Modul (bei mehrwertigen Y-Achsen je Modul und Code)
X-Achse: `ce.bezug` bzw. `sdg.bezug`
Y-Achse (auswählbar):
    CE: `ee_industrie.bezug` | `ce.r_strategien` | `ce.handlungsfelder`
    SDG: `sdg.ziele` | `sdg.kompetenzfelder`

B) Anknüpfung (ein, mehrere oder alle Studiengänge):
- Übergangsmatrix: X = Ist-Bezug, Y = `anknuepfung.ziel_bezug`,
  Punktfarbe = `anknuepfung.eingriffstiefe`; umschaltbar auf
  Y = Eingriffstiefe (Punktfarbe = Ziel-Bezug)
- Felder heute → mit Vorschlägen: je Handlungs-/Kompetenzfeld, R-Strategie
  bzw. SDG die Zahl der Module heute und nach Umsetzung der Vorschläge
- Arbeitsliste der Vorschläge, gruppiert nach Eingriffstiefe

C) Vergleich von Studiengängen:
Streudiagramm (ein Punkt je Studiengang) + Tabelle
X-Achse: Mittelwert | Median | Anteil ab Stufe 1/2/3 des Ist-Bezugs
Y-Achse: dieselbe Kennzahl für E&E-Bezug bzw. Ziel-Bezug, oder Anteil der
Module mit mindestens einer R-Strategie/einem Feld/einem SDG.
Gewichtung umschaltbar: je Modul gleich oder nach ECTS.

D) Modulblatt (A und B): Ein Klick auf ein Modul öffnet es am rechten Rand. Ab 1.200 px
Fensterbreite lässt sich ein zweites Modul daneben anheften (Knopf "Anheften" oder
Umschalt+Klick), um zwei Module zu vergleichen.

---

Arbeitsschritte:

1. Alle bewerteten Modulhandbücher ("*.json") aus -i/--input einlesen
   (ein Modulhandbuch = ein Studiengang).
2. Einstufungen auf Formfehler und auf die Konsistenzregeln der
   Bewertungsschemata prüfen und Auffälligkeiten sammeln.
3. Jedes Modul auf die Felder reduzieren, die das Dashboard braucht.
4. Daten in die Vorlage einbetten und als "<Output>/dashboard.html"
   speichern.
5. Kontrolltabelle und Auffälligkeiten in der Konsole ausgeben.

---

Aufruf:

- `python scripts/04_dashboard.py -i output/run_<tag>/03_modules_rated -o output/run_<tag>/04_dashboard`:
  Dashboard aus einem Lauf bauen (siehe run.py für den kompletten Durchlauf).
- `python scripts/04_dashboard.py -i <Ordner1> <Ordner2> -o <Output> --ohne-texte`:
  Mehrere Ergebnis-Ordner zusammen einlesen, schlanke Fassung ohne Modultexte (Namen fehlen ohnehin,
  sofern nicht `--mit-personen`).
- `python scripts/04_dashboard.py --help`: Alle Optionen anzeigen.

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
#
# 20.10.26: (Claude) v0.5 - SDG-Felder werden jetzt tatsächlich eingelesen,
# unabhängig von CE/E&E; Themenbereiche werden pro Lauf erkannt.
#
# 09.11.26: (Claude) v0.6 - Umstellung auf das Bewertungsschema ab v0.7:
# - Neue Feldnamen: ce.r_strategien (R0-R10), ce.handlungsfelder (1-11),
#   ee_industrie.fachgebiete (1-13), sdg.ziele (1-17), sdg.kompetenzfelder
#   (1-8); Code 0 bei den Feldlisten entfällt.
# - Anknüpfung statt Anknüpfpotenzial: Unterobjekt `anknuepfung` mit
#   vorschlag, eingriffstiefe, Feldern/Strategien bzw. SDGs, ziel_bezug,
#   unsicher. ziel_bezug wird gegen die Tabelle im Prompt geprüft und bei
#   Abweichung durch den Tabellenwert ersetzt.
# - Themenoffene Module haben jetzt eine Bezugsstufe (bewertet anhand
#   verbindlicher Vorgaben); die frühere Regel, die diese Stufe verwirft,
#   entfällt.
# - Konsistenzregeln aus dem Begleitdokument (Abschnitt 6.7) werden geprüft.
# - Kontrolltabelle mit Anteil ab Stufe 3 heute und nach den Vorschlägen.
# - Dateien im Format vor v0.7 werden erkannt und übersprungen.
#
# 10.11.26: (Claude) v0.7 - Unterstützung für das Anknüpfungsschema ab v0.9:
# Das Modell gibt `ziel_bezug` nicht mehr aus; stattdessen wird er aus bezug,
# eingriffstiefe und dem neuen Feld fachuebergreifend errechnet und die neuen
# Zitatfelder andock_inhalte/andock_qualifikationsziele gegen die Modultexte
# geprüft (siehe anknuepfung_v0_9.py, eingebunden in _anknuepfung_v09).
# Ob ein Modul im Schema bis v0.8 oder ab v0.9 vorliegt, wird je ce/sdg-Objekt
# anhand der vorhandenen Felder erkannt; beide Formate lassen sich mischen.
#
# 17.11.26: (Claude) v0.9 - Metadaten des Studiengangs aus `studiengang_meta`:
# Fachbereich, Standort(e), CID (`course_id`) und EXA-ID (EXA_ID_FELDER) je
# Studiengang exportiert (neue Funktion _studiengang_metadaten). Der Fachbereich
# kam bisher aus dem Modulfeld `fachbereich`; das ist meist leer und nennt
# vereinzelt den Studiengang. Es dient nur noch als Rückfallebene, wenn
# `studiengang_meta` fehlt, und nur, wenn mindestens die Hälfte der Module
# denselben Wert nennt. Neu: FACHBEREICH_ALIASE, Übersicht der Fachbereiche in
# der Konsole, Hinweis bei abweichender CID. Die Seite im Modulhandbuch wird
# nicht mehr exportiert.
#
# 18.11.26: (Claude) v0.10 - Kurzes Namensschema: 03_postprocess.py schreibt ohne
# "_rated"-Suffix nach 03_modules_rated/, daher werden alle "*.json" aus -i/--input
# gelesen (ältere "*_rated.json" ebenfalls). Die Kennung "cid_<n>" kommt weiterhin aus dem Dateinamen.
#
# 19.11.26: (Claude) v0.11 - Namen von Modulverantwortlichen und Lehrenden standardmäßig weggelassen
# (--mit-personen nimmt sie auf, --ohne-personen bleibt als Standard gültig). Prompts im Fuß des
# Dashboards (Datei, SHA-256, Modell, Markdown-Text) aus _prompts.json der Eingabeordner bzw.
# --prompt-dateien; --ohne-prompts lässt sie weg.
#
# 19.11.26: (Claude) v0.12 - Eindeutige Module: Schlüssel `mid` (inhalt_id) und `var` (Variante) je Modul,
# Bewertungen und Texte je Inhalt einmal in DATEN.inhalte, Kennzeichen `abw` bei abweichenden Bewertungen
# derselben Kennung; Meldungen je Inhalt nur einmal. Andock-Zitate werden exportiert (ce_ai/ce_aq/ce_fu,
# sdg_ai/sdg_aq/sdg_fu mit Treffer-Kennzeichen; offener Punkt 0). SDG-Angabe aus dem Modulhandbuch
# (`nachhaltigkeit`, nur Anzeige) als mhb_sdg, darin genannte SDGs als mhb_sdg_g. Name des Studiengangs aus
# studiengang_meta.name (Rückfall: Feld `studiengang`). Bewertbarkeit "ohne_beschreibung" aus
# 03_postprocess.py --dedup wird ohne Meldung übernommen.
#
# 25.11.26: (Claude) v0.13 - Studiengangswahl mit Mehrfachauswahl (Vorlage). Je Studiengang neu
# `fb_kurz` (einheitliches Fachbereichskürzel aus FACHBEREICH_KUERZEL) und `name_basis` (Name ohne
# Zusatz). Gleichnamige Studiengänge heißen jetzt "<Name> (<Kürzel>, CID <n>)" statt
# "<Name> (cid_<n>)" (_eindeutige_namen); die Konsole nennt die Kürzel und meldet Fachbereiche ohne.
#
# 25.11.26: (Claude) v0.14 - Varianten zusammenfassen: Umschalter "Varianten: getrennt | zusammen" in der
# Vorlage (je Variantengruppe ein Modul mit Text und Bewertung der häufigsten Fassung), Startzustand mit
# --varianten-zusammen (meta.varianten). verdichte() zählt die Variantengruppen für die Konsole.
#
# 25.11.26: (Claude) v0.15 - Nur Vorlage: zweites Modulblatt zum Vergleich zweier Module (Knopf "Anheften",
# Umschalt+Klick; links daneben oder am linken Rand), Export unverändert.
#
# 11.12.26: (Claude) v0.16 - Hochschulprofil und Codelisten (_konfiguration.py): TITEL, FACHBEREICH_ALIASE,
# FACHBEREICH_KUERZEL, EXA_ID_FELDER und CODES entfallen. Studiengänge tragen `kennungen` (Werte in der
# Reihenfolge der Kennungen im Profil) statt `cid` und `exa_id`; die Kennung für Links kommt aus der Kennung
# mit link = true (FH SWF: cid_<CID>, wie bisher). Neu in meta: hochschule, kennungen, codelisten (Listen,
# Bezugsstufen, Eingriffstiefen, Bewertbarkeiten) und regeln (verbindlich, ziel_moeglich, tiefe_erlaubt aus
# anknuepfung_v0_9). Abgleich der Codelisten mit den Prompts des Laufs. Neu: --hochschulprofil; --titel ohne
# Angabe aus dem Profil.


import os
import re
import sys
import json
import glob
import html
import math
import ntpath
import argparse
import statistics

import anknuepfung_v0_9            # Ziel-Bezug und Konsistenzprüfungen der Anknüpfung ab Schema v0.9
import _modulindex                 # Inhaltskennung (inhalt_id) für Module ohne Kennung aus 03_postprocess.py
import _konfiguration as konf      # Hochschulprofil und Codelisten
from _common import (REPO_ROOT, collect_input_paths, derive_prompt_id, load_prompt_log, prompt_sha256,
                     read_prompt_file)

from datetime import date
from collections import Counter

# ============================================================
# EINSTELLUNGEN
# ============================================================

DATEI_VORLAGE = REPO_ROOT / "dashboard_template.html"  # HTML-Vorlage, liegt im Repo-Root
DATEI_OUTPUT = "dashboard.html"            # Dateiname des Dashboards in DIR_OUTPUT

PROMPT_VERSION = "ce v0.8 / sdg v0.8"      # Version(en) des Bewertungsprompts, erscheint in der Fußzeile

PLATZHALTER_DATEN = "__DASHBOARD_DATEN__"  # Stelle in der Vorlage für die Moduldaten (JSON)
PLATZHALTER_TITEL = "__TITEL__"            # Stelle in der Vorlage für den Seitentitel

# Hochschulspezifisches (Titel, Name, Fachbereiche mit Kürzeln und Aliasen, Kennungen der Studiengänge) steht
# im Hochschulprofil (hochschulprofil.toml), Codes, Bezugsstufen und Eingriffstiefen in prompts/codelisten.toml;
# siehe _konfiguration.py. _konfigurieren() lädt beides und setzt daraus PROFIL, CODELISTEN, CODES, VERBINDLICH
# und BEWERTBARKEITEN.
PROFIL = None
CODELISTEN = None
CODES = {}                                 # Feld -> (kleinster Code, größter Code, Code "Sonstiges" oder None)
VERBINDLICH = 3                            # Schwelle "verbindlicher Bezug" ([bezug] verbindlich_ab)
BEWERTBARKEITEN = []                       # Werte von `bewertbarkeit` in der Modellausgabe

# Schlüssel der Codelisten im Dashboard je Kürzel aus codelisten.toml: (Ist-Zustand, Anknüpfung)
LISTEN_SCHLUESSEL = {"r": ("ce_r", "ce_ar"), "hf": ("ce_hf", "ce_ahf"), "fg": ("ee_fg", None),
                     "g": ("sdg_g", "sdg_ag"), "kf": ("sdg_kf", "sdg_akf")}
# Auswertung (Prompt), zu der ein Bewertungsobjekt der Modellausgabe gehört
BEREICH_JE_OBJEKT = {"ce": "ce", "ee_industrie": "ce", "sdg": "sdg"}

# Schlüssel eines Dashboard-Eintrags, die zur Verwendung (Modul in einem Studiengang) gehören; alle
# übrigen gehören zum Inhalt und stehen bei gleicher inhalt_id nur einmal in DATEN.inhalte.
VERWENDUNG_SCHLUESSEL = ("sg", "name", "credits", "semester", "pflicht", "vertiefungen", "verantwortung",
                         "lehrende", "mid")
# Inhaltsschlüssel ohne Bewertung (Texte und Angaben aus dem Modulhandbuch): zählen nicht für `abw`
TEXT_SCHLUESSEL = ("ziele", "inhalte", "mhb_sdg", "mhb_sdg_g", "var")
# SDG-Nennungen im Freitext `nachhaltigkeit` (HISinOne), z.B. "SDG 9", "SDG9, SDG12", "SDGs 3, 6 und 12"
SDG_NENNUNG = re.compile(r"\bSDGs?\s*(\d{1,2}(?:\s*(?:,|/|&|und|sowie|bzw\.?|oder)\s*(?:SDG\s*)?\d{1,2}\b)*)", re.I)

STUFEN_BEREICH = [0, 5]                    # bezug/ziel_bezug: Ganzzahl 0 bis 5

# Erreichbarer Ziel-Bezug je Ist-Bezug und Eingriffstiefe (Tabelle `ziel_bezug` im Prompt).
# Zwei Werte bedeuten: 5 nur bei fachübergreifender Anlage, sonst 4.
ZIEL_TABELLE = {
    0: {1: (1,), 2: (2,), 3: (3,)},
    1: {1: (1,), 2: (2,), 3: (3,)},
    2: {1: (2,), 2: (2,), 3: (3,)},
    3: {1: (3,), 2: (3,), 3: (3,), 4: (4, 5)},
    4: {1: (4,), 2: (4,), 3: (4, 5)},
    5: {1: (5,), 2: (5,), 3: (5,)},
}



def _konfigurieren():
    """
    Lädt Hochschulprofil und Codelisten (einmal) und setzt PROFIL, CODELISTEN, CODES, VERBINDLICH und
    BEWERTBARKEITEN. Fehler in den Dateien lösen konf.KonfigurationsFehler aus.
    """
    global PROFIL, CODELISTEN, CODES, VERBINDLICH, BEWERTBARKEITEN
    if PROFIL is not None:
        return
    cl = konf.codelisten()
    fehlend = sorted(set(LISTEN_SCHLUESSEL) - set(cl["listen"]))
    if fehlend:
        raise konf.KonfigurationsFehler(f"{cl['datei']}: Codelisten fehlen: {', '.join(fehlend)}")
    for lid, l in cl["listen"].items():
        if lid not in LISTEN_SCHLUESSEL:
            print(f"WARNUNG: Codeliste '{lid}' ({l['name']}) aus {cl['datei']} ist dem Dashboard unbekannt und bleibt unbeachtet.")
        elif l["objekt"] not in BEREICH_JE_OBJEKT:
            raise konf.KonfigurationsFehler(f"{cl['datei']}: [listen.{lid}] feld {l['feld']}: unbekanntes Objekt {l['objekt']}")
    PROFIL = konf.hochschulprofil()
    CODELISTEN = cl
    CODES = {l["feld"]: (l["min"], l["max"], l["sonstiges"]) for lid, l in cl["listen"].items() if lid in LISTEN_SCHLUESSEL}
    VERBINDLICH = cl["bezug"]["verbindlich_ab"]
    BEWERTBARKEITEN = [k for k in cl["bewertbarkeit"] if k != "ohne_beschreibung"]


def _link_index():
    """Position der Kennung für Links (link = true) in PROFIL["kennungen"], sonst None."""
    return next((i for i, k in enumerate(PROFIL["kennungen"]) if k["link"]), None)


# ============================================================
# HILFSFUNKTIONEN: WERTE PRÜFEN UND VEREINHEITLICHEN
# ============================================================

def _text(wert):
    """ Leere Strings und None werden einheitlich zu None, alles andere zu bereinigtem Text. """

    if wert is None:
        return None

    text = str(wert).strip()

    return text or None


def _texte(werte):
    """ Liste von Texten bereinigen; leere Einträge entfallen. """

    if not isinstance(werte, list):
        return []

    return [t for t in (_text(w) for w in werte) if t]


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
    Eine Stufe ist eine ganze Zahl von 0 bis 5. Ungültige Werte werden
    gemeldet und wie fehlende Werte behandelt, damit sie nicht als falsche
    Nullbefunde in die Kennzahlen eingehen.
    """

    if wert is None:
        return None

    if isinstance(wert, str) and wert.strip().isdigit():
        wert = int(wert.strip())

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


def _codes(wert, schluessel, modul, fp, meldungen, praefix=""):
    """
    Codelisten (R-Strategien, Felder, SDGs): nur gültige, eindeutige
    Ganzzahlen im Bereich laut CODES behalten, aufsteigend sortiert.
    "Sonstiges" darf nicht mit anderen Codes kombiniert werden.
    """

    if not wert:
        return []

    feld = praefix + schluessel
    min_code, max_code, sonstiges = CODES[schluessel]
    codes = []

    for code in (wert if isinstance(wert, list) else [wert]):

        if isinstance(code, bool) or not isinstance(code, int) or not min_code <= code <= max_code:
            _melde(meldungen, fp, f"{modul}: {feld} enthält den unbekannten Code {code!r}")
            continue

        if code not in codes:
            codes.append(code)

    if sonstiges is not None and sonstiges in codes and len(codes) > 1:
        _melde(meldungen, fp, f"{modul}: {feld} kombiniert 'Sonstiges' ({sonstiges}) mit anderen Codes")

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


# ============================================================
# BEWERTUNGSOBJEKTE PRÜFEN (ce, ee_industrie, sdg)
# ============================================================

def _bestand(obj, name, bereich, codefelder, fp, meldungen):
    """
    Liest den Ist-Zustand eines Bewertungsobjekts (ce, ee_industrie oder sdg)
    und prüft die Konsistenzregeln (Begleitdokument, Abschnitt 6.7):
    - bezug ist genau dann 0, wenn relevante_inhalte leer ist,
    - Felder (Handlungsfelder/Fachgebiete/Kompetenzfelder) sind genau dann
      leer, wenn bezug <= 1 ist,
    - ist die erste Codeliste (R-Strategien bzw. SDGs) leer, ist bezug <= 1,
    - unsicher ist bei bezug 0 stets false.

    codefelder: Liste der Schlüssel in CODES ohne Präfix, z.B.
    ["r_strategien", "handlungsfelder"]; der letzte Eintrag ist das Feld,
    für das die Regel "leer <=> bezug <= 1" gilt.
    """

    bezug = _stufe(obj.get("bezug"), bereich + ".bezug", name, fp, meldungen)
    codes = {k: _codes(obj.get(k), bereich + "." + k, name, fp, meldungen) for k in codefelder}
    inhalte = _texte(obj.get("relevante_inhalte"))
    unsicher = bool(obj.get("unsicher"))

    if bezug is not None:

        if (bezug == 0) != (not inhalte):
            _melde(meldungen, fp, f"{name}: {bereich}.bezug {bezug}, aber relevante_inhalte "
                                  f"{'leer' if not inhalte else 'nicht leer'} (Regel: bezug 0 genau dann, wenn leer)")

        feld = codefelder[-1]
        if bool(codes[feld]) != (bezug >= 2):
            _melde(meldungen, fp, f"{name}: {bereich}.{feld} {'leer' if not codes[feld] else 'belegt'} bei bezug {bezug} "
                                  f"(Regel: leer genau dann, wenn bezug <= 1)")

        if len(codefelder) > 1 and not codes[codefelder[0]] and bezug > 1:
            _melde(meldungen, fp, f"{name}: {bereich}.{codefelder[0]} leer, aber bezug {bezug} (Regel: dann höchstens 1)")

        if unsicher and bezug == 0:
            _melde(meldungen, fp, f"{name}: {bereich}.unsicher bei bezug 0 (Regel: stets false)")

    return bezug, (None if bezug is None else unsicher), codes, inhalte, _text(obj.get("begruendung"))


def _anknuepfung(obj, bezug, themenoffen, bewertbarkeit, eingabe, name, bereich, codefelder, fp, meldungen):
    """
    Liest das Unterobjekt `anknuepfung` und prüft es gegen die Regeln des jeweiligen Prompts.

    Erkennt anhand der vorhandenen Felder automatisch, ob die Daten dem Schema
    bis v0.8 (Modell gibt `ziel_bezug` und `anknuepfung.unsicher` aus) oder ab
    v0.9 (Modell gibt stattdessen `andock_inhalte`, `andock_qualifikationsziele`
    und `fachuebergreifend` aus; `ziel_bezug` wird nicht mehr vom Modell geliefert,
    sondern aus bezug, eingriffstiefe und fachuebergreifend errechnet) entsprechen,
    und prüft mit den dazu passenden Regeln (siehe `_anknuepfung_v08`/`_anknuepfung_v09`).

    eingabe: das bewertete Modul (für die Zitatprüfung ab v0.9).
    Rückgabe: dict mit tiefe, ziel, ziel_unsicher, vorschlag und den Codelisten.
    """

    a = obj.get("anknuepfung") if isinstance(obj.get("anknuepfung"), dict) else {}

    if any(k in a for k in ("andock_inhalte", "andock_qualifikationsziele", "fachuebergreifend")):
        return _anknuepfung_v09(obj, a, bezug, bewertbarkeit, eingabe, name, bereich, codefelder, fp, meldungen)

    return _anknuepfung_v08(obj, a, bezug, themenoffen, name, bereich, codefelder, fp, meldungen)


def _anknuepfung_v08(obj, a, bezug, themenoffen, name, bereich, codefelder, fp, meldungen):
    """
    Schema bis v0.8: Konsistenzprüfungen gegen die Regeln im Prompt:
    - Eingriffstiefe 1 bis 4 oder null; null genau dann, wenn kein Vorschlag,
    - Tiefe 1 => leere Felder, ab Tiefe 2 mindestens ein Feld,
    - Tiefe 4 nur bei bezug 3 und nicht bei themenoffenen Modulen,
    - SDG: jeder Vorschlag adressiert mindestens ein SDG,
    - ziel_bezug passt zur Tabelle (Grenzfall: nächstniedrigere Stufe, nie unter bezug).
    Weicht ziel_bezug ab, gilt der niedrigste Tabellenwert. Fehlt ziel_bezug,
    wird er ohne Meldung aus der Tabelle bestimmt.

    Rückgabe: dict mit tiefe, ziel, ziel_unsicher, vorschlag und den Codelisten.
    """

    pfad = bereich + ".anknuepfung"
    vorschlag = _text(a.get("vorschlag"))
    codes = {k: _codes(a.get(k), bereich + "." + k, name, fp, meldungen, praefix="anknuepfung.") for k in codefelder}
    ziel_unsicher = bool(a.get("unsicher"))

    tiefe = a.get("eingriffstiefe")
    if tiefe is not None and (isinstance(tiefe, bool) or not isinstance(tiefe, int) or not 1 <= tiefe <= 4):
        _melde(meldungen, fp, f"{name}: {pfad}.eingriffstiefe = {tiefe!r} ist ungültig und wird als 'kein Vorschlag' behandelt")
        tiefe = None

    if bezug is None:
        return {"tiefe": tiefe, "ziel": None, "ziel_unsicher": None, "vorschlag": vorschlag, "codes": codes}

    if (tiefe is None) != (vorschlag is None):
        _melde(meldungen, fp, f"{name}: {pfad}: " + ("Vorschlag ohne Eingriffstiefe" if tiefe is None else f"Eingriffstiefe {tiefe} ohne Vorschlag"))

    feld = codefelder[-1]
    if tiefe is None and any(codes.values()):
        _melde(meldungen, fp, f"{name}: {pfad}: kein Vorschlag, aber Codes angegeben")
    if tiefe == 1 and codes[feld]:
        _melde(meldungen, fp, f"{name}: {pfad}.{feld} bei Eingriffstiefe 1 belegt (Regel: leer)")
    if tiefe is not None and tiefe >= 2 and not codes[feld]:
        _melde(meldungen, fp, f"{name}: {pfad}.{feld} leer bei Eingriffstiefe {tiefe} (Regel: mindestens ein Feld)")
    if bereich == "sdg" and tiefe is not None and not codes["ziele"]:
        _melde(meldungen, fp, f"{name}: {pfad}.ziele leer, obwohl ein Vorschlag vorliegt (Regel: mindestens ein SDG)")
    if tiefe == 4 and (bezug != 3 or themenoffen):
        _melde(meldungen, fp, f"{name}: {pfad}: Eingriffstiefe 4 bei bezug {bezug}"
                              f"{' und themenoffenem Modul' if themenoffen else ''} (nur bei bezug 3, nicht themenoffen)")

    # Ziel-Bezug gegen die Tabelle prüfen
    if tiefe is None:
        erlaubt = (bezug,)
    else:
        erlaubt = ZIEL_TABELLE.get(bezug, {}).get(tiefe) or (bezug,)

    zulaessig = set(erlaubt)
    if ziel_unsicher:
        zulaessig.add(max(bezug, max(erlaubt) - 1))      # Grenzfall: nächstniedrigere Stufe, nie unter bezug

    roh = a.get("ziel_bezug")
    if roh is None:
        ziel = min(erlaubt)
    else:
        ziel = _stufe(roh, pfad + ".ziel_bezug", name, fp, meldungen)
        if ziel is None or ziel not in zulaessig:
            if ziel is not None:
                _melde(meldungen, fp, f"{name}: {pfad}.ziel_bezug {ziel} passt nicht zu bezug {bezug} und Eingriffstiefe "
                                      f"{tiefe} (Tabelle: {'/'.join(map(str, erlaubt))}); verwendet wird {min(erlaubt)}")
            ziel = min(erlaubt)

    if ziel_unsicher and tiefe is None:
        _melde(meldungen, fp, f"{name}: {pfad}.unsicher ohne Vorschlag (Regel: dann false)")

    return {"tiefe": tiefe, "ziel": ziel, "ziel_unsicher": ziel_unsicher if tiefe is not None else False,
            "vorschlag": vorschlag, "codes": codes}


def _anknuepfung_v09(obj, a, bezug, bewertbarkeit, eingabe, name, bereich, codefelder, fp, meldungen):
    """
    Schema ab v0.9: ziel_bezug wird nicht mehr vom Modell ausgegeben, sondern
    deterministisch aus bezug, eingriffstiefe und fachuebergreifend errechnet
    (siehe `anknuepfung_v0_9.ziel_bezug`); ein Grenzfall wie bis v0.8 (Feld
    `anknuepfung.unsicher`) gibt es deshalb nicht mehr. Konsistenzprüfungen
    (Andockpunkte gegen die Eingabe, Codelisten, Eingriffstiefe) übernimmt
    `anknuepfung_v0_9.pruefe_anknuepfung`.

    Rückgabe: dict mit tiefe, ziel, ziel_unsicher (stets False), vorschlag und den Codelisten.
    """

    pfad = bereich + ".anknuepfung"
    vorschlag = _text(a.get("vorschlag"))
    codes = {k: _codes(a.get(k), bereich + "." + k, name, fp, meldungen, praefix="anknuepfung.") for k in codefelder}

    tiefe = a.get("eingriffstiefe")
    if tiefe is not None and (isinstance(tiefe, bool) or not isinstance(tiefe, int) or not 1 <= tiefe <= 4):
        _melde(meldungen, fp, f"{name}: {pfad}.eingriffstiefe = {tiefe!r} ist ungültig und wird als 'kein Vorschlag' behandelt")
        tiefe = None

    for befund in anknuepfung_v0_9.pruefe_anknuepfung(obj, eingabe, bewertbarkeit, bereich):
        _melde(meldungen, fp, f"{name}: {pfad}: {befund}")

    ziel = anknuepfung_v0_9.ziel_bezug(bezug, tiefe, bool(a.get("fachuebergreifend")))

    return {"tiefe": tiefe, "ziel": ziel, "ziel_unsicher": False, "vorschlag": vorschlag, "codes": codes}


def _zitate(liste, quelle):
    """
    Andock-Zitate für das Modulblatt: [{"t": Text, "ok": gefunden}], "ok" nach
    anknuepfung_v0_9.zitat_aehnlichkeit (Schwelle ZITAT_SCHWELLE) gegen die Quelle.
    """
    return [{"t": t, "ok": anknuepfung_v0_9.zitat_aehnlichkeit(t, quelle) >= anknuepfung_v0_9.ZITAT_SCHWELLE}
            for t in _texte(liste)]


def _andock(obj, eingabe, themenoffen):
    """Andockpunkte (Inhalte, Qualifikationsziele) und fachuebergreifend eines ce- oder sdg-Objekts ab v0.9."""
    a = obj.get("anknuepfung") if isinstance(obj.get("anknuepfung"), dict) else {}
    quelle_inhalte = eingabe.get("inhalte")
    if themenoffen:  # verbindliche Vorgaben können auch in den Qualifikationszielen stehen
        quelle_inhalte = [_modulindex.als_text(eingabe.get("inhalte")), _modulindex.als_text(eingabe.get("qualifikationsziele"))]
    return (_zitate(a.get("andock_inhalte"), quelle_inhalte),
            _zitate(a.get("andock_qualifikationsziele"), eingabe.get("qualifikationsziele")),
            bool(a.get("fachuebergreifend")))


def sdg_nennungen(text):
    """SDG-Nummern (1-17), die ein Freitext ausdrücklich nennt, aufsteigend und eindeutig."""
    codes = set()
    for treffer in SDG_NENNUNG.finditer(_modulindex.als_text(text)):
        codes.update(int(z) for z in re.findall(r"\d{1,2}", treffer.group(1)) if 1 <= int(z) <= 17)
    return sorted(codes)


# ============================================================
# MODUL REDUZIEREN
# ============================================================

def _modul_eintrag(m, sg_index, fp, meldungen, bereiche, ohne_texte=False, ohne_personen=False, leere_module_behalten=False):
    """
    Reduziert ein bewertetes Modul auf die Felder, die das Dashboard
    braucht, und prüft dabei die Regeln aus den Bewertungsprompts.
    sg_index verweist auf den Studiengang in der Liste von lade_module().

    `bereiche` (dict mit "ce"/"sdg") legt fest, welche Themenbereiche im Lauf
    vorkommen (siehe `_erkenne_bereiche`); nur dafür werden Felder ausgegeben
    und auf Vollständigkeit geprüft.

    Schlüssel im Dashboard (kurz, weil sie je Modul im HTML stehen):
    ce, ce_u, ce_r, ce_hf, ce_inh, ce_beg       CE-Ist-Zustand
    ce_t, ce_z, ce_zu, ce_v, ce_ar, ce_ahf      CE-Anknüpfung (Tiefe, Ziel, Ziel unsicher, Vorschlag, R, Felder)
    ee, ee_u, ee_fg, ee_inh, ee_beg             E&E-Industrie
    sdg, sdg_u, sdg_g, sdg_kf, sdg_inh, sdg_beg SDG-Ist-Zustand (sdg_g = SDGs 1-17)
    sdg_t, sdg_z, sdg_zu, sdg_v, sdg_ag, sdg_akf SDG-Anknüpfung
    """

    name = _text(m.get("modulbezeichnung")) or "(ohne Bezeichnung)"
    ce = m.get("ce") if isinstance(m.get("ce"), dict) else {}
    ee = m.get("ee_industrie") if isinstance(m.get("ee_industrie"), dict) else {}
    sdg = m.get("sdg") if isinstance(m.get("sdg"), dict) else {}

    bewertbarkeit = m.get("bewertbarkeit")
    # 03_postprocess.py --dedup sendet Module ohne Inhalte und Qualifikationsziele nicht ans LLM
    nicht_gesendet = bewertbarkeit == "ohne_beschreibung" and not _text(m.get("inhalte")) and not _text(m.get("qualifikationsziele"))

    if bereiche["ce"] and (not ce or not ee) and not nicht_gesendet:
        _melde(meldungen, fp, f"{name}: Feld 'ce' oder 'ee_industrie' fehlt")

    if bereiche["sdg"] and not sdg and not nicht_gesendet:
        _melde(meldungen, fp, f"{name}: Feld 'sdg' fehlt")

    if nicht_gesendet:
        bewertbarkeit = "eingeschraenkt"   # wird unten als "ohne_beschreibung" gesetzt
    elif bewertbarkeit not in BEWERTBARKEITEN:
        _melde(meldungen, fp, f"{name}: unbekannte Bewertbarkeit {bewertbarkeit!r}, als 'eingeschraenkt' behandelt")
        bewertbarkeit = "eingeschraenkt"

    themenoffen = bewertbarkeit == "themenoffen"
    ziele = _text(m.get("qualifikationsziele"))
    inhalte = _text(m.get("inhalte"))
    eingabe = {"inhalte": m.get("inhalte"), "qualifikationsziele": m.get("qualifikationsziele")}

    # Module ganz ohne Beschreibung sind nicht bewertbar. Eine 0 wäre hier ein
    # falscher Nullbefund. Themenoffene Module werden anhand ihrer verbindlichen
    # Vorgaben bewertet und bleiben deshalb bewertbar.
    ohne_beschreibung = not ziele and not inhalte and not themenoffen and not leere_module_behalten

    if ohne_beschreibung:
        if not nicht_gesendet:
            _melde(meldungen, fp, f"{name}: weder Qualifikationsziele noch Inhalte vorhanden, gilt als nicht bewertbar")
        bewertbarkeit = "ohne_beschreibung"

    pflicht = m.get("ist_pflichtmodul")

    eintrag = {
        "sg": sg_index,
        "name": name,
        "credits": _zahl(m.get("credits")),
        "semester": _text(m.get("studiensemester")),
        "pflicht": pflicht if isinstance(pflicht, bool) else None,
        "vertiefungen": _texte(m.get("vertiefungen")),
        "bewertbarkeit": bewertbarkeit,
        "mid": _text(m.get("inhalt_id")) or _modulindex.inhalt_id(m),
        "var": _text(m.get("variante")),
    }

    if bereiche["ce"]:
        if ohne_beschreibung:
            eintrag.update({"ce": None, "ce_u": None, "ce_r": [], "ce_hf": [], "ce_inh": [], "ce_beg": None,
                            "ce_t": None, "ce_z": None, "ce_zu": None, "ce_v": None, "ce_ar": [], "ce_ahf": [],
                            "ce_ai": [], "ce_aq": [], "ce_fu": False,
                            "ee": None, "ee_u": None, "ee_fg": [], "ee_inh": [], "ee_beg": None})
        else:
            bez, uns, codes, inh, beg = _bestand(ce, name, "ce", ["r_strategien", "handlungsfelder"], fp, meldungen)
            ank = _anknuepfung(ce, bez, themenoffen, bewertbarkeit, eingabe, name, "ce", ["r_strategien", "handlungsfelder"], fp, meldungen)
            ebez, euns, ecodes, einh, ebeg = _bestand(ee, name, "ee_industrie", ["fachgebiete"], fp, meldungen)
            ai, aq, fu = _andock(ce, eingabe, themenoffen)
            eintrag.update({
                "ce_ai": ai, "ce_aq": aq, "ce_fu": fu,
                "ce": bez, "ce_u": uns, "ce_r": codes["r_strategien"], "ce_hf": codes["handlungsfelder"],
                "ce_inh": inh, "ce_beg": beg,
                "ce_t": ank["tiefe"], "ce_z": ank["ziel"], "ce_zu": ank["ziel_unsicher"], "ce_v": ank["vorschlag"],
                "ce_ar": ank["codes"]["r_strategien"], "ce_ahf": ank["codes"]["handlungsfelder"],
                "ee": ebez, "ee_u": euns, "ee_fg": ecodes["fachgebiete"], "ee_inh": einh, "ee_beg": ebeg,
            })

    if bereiche["sdg"]:
        if ohne_beschreibung:
            eintrag.update({"sdg": None, "sdg_u": None, "sdg_g": [], "sdg_kf": [], "sdg_inh": [], "sdg_beg": None,
                            "sdg_t": None, "sdg_z": None, "sdg_zu": None, "sdg_v": None, "sdg_ag": [], "sdg_akf": [],
                            "sdg_ai": [], "sdg_aq": [], "sdg_fu": False})
        else:
            bez, uns, codes, inh, beg = _bestand(sdg, name, "sdg", ["ziele", "kompetenzfelder"], fp, meldungen)
            ank = _anknuepfung(sdg, bez, themenoffen, bewertbarkeit, eingabe, name, "sdg", ["ziele", "kompetenzfelder"], fp, meldungen)
            ai, aq, fu = _andock(sdg, eingabe, themenoffen)
            eintrag.update({
                "sdg_ai": ai, "sdg_aq": aq, "sdg_fu": fu,
                "sdg": bez, "sdg_u": uns, "sdg_g": codes["ziele"], "sdg_kf": codes["kompetenzfelder"],
                "sdg_inh": inh, "sdg_beg": beg,
                "sdg_t": ank["tiefe"], "sdg_z": ank["ziel"], "sdg_zu": ank["ziel_unsicher"], "sdg_v": ank["vorschlag"],
                "sdg_ag": ank["codes"]["ziele"], "sdg_akf": ank["codes"]["kompetenzfelder"],
            })

    if not ohne_personen:
        eintrag["verantwortung"] = _person(m.get("modulverantwortung"))
        eintrag["lehrende"] = [p for p in (_person(l) for l in (m.get("lehrende") or [])) if p]

    if not ohne_texte:
        eintrag["ziele"] = ziele
        eintrag["inhalte"] = inhalte
        # SDG-Angabe aus dem Modulhandbuch (HISinOne-Feld `nachhaltigkeit`): nur Anzeige, geht nicht ans LLM
        eintrag["mhb_sdg"] = _text(m.get("nachhaltigkeit"))
    eintrag["mhb_sdg_g"] = sdg_nennungen(m.get("nachhaltigkeit"))

    return eintrag


# ============================================================
# DATEN EINLESEN
# ============================================================

def _kennung(fp, kennungen, vergeben):
    """
    Kennung des Studiengangs für Links ins Dashboard (#sg=cid_256): Name und Wert der Kennung
    mit link = true im Hochschulprofil (FH SWF: "cid_256"), sonst der Dateiname ohne Endung.
    Bereits vergebene Kennungen bekommen eine laufende Nummer.
    """

    link = _link_index()
    wert = kennungen[link] if link is not None else None
    if wert:
        # Nur Zeichen, die in der Adresse unverändert bleiben (cid_1029, sg_nr_A-12)
        basis = (konf.kuerzel_fuer_links(PROFIL["kennungen"][link]["name"]).replace("-", "_") + "_"
                 + re.sub(r"[^0-9A-Za-z.-]+", "_", wert).strip("_"))
    else:
        basis = os.path.splitext(os.path.basename(fp))[0]

    kennung = basis
    nr = 2

    while kennung in vergeben:
        kennung = f"{basis}_{nr}"
        nr += 1

    vergeben.add(kennung)

    return kennung


def _studiengang_metadaten(meta, module, fp, meldungen):
    """
    Metadaten des Studiengangs für Modulblatt und Schlagwortfilter:
    Fachbereich, Standort(e) und die Kennungen aus dem Hochschulprofil (FH SWF: CID, EXA-ID).

    Quelle ist das Feld "studiengang_meta" der Datei. Fehlt dort der
    Fachbereich, gilt der Wert, den mindestens die Hälfte der Module im Feld
    "fachbereich" nennt; vereinzelte Angaben dort sind oft Extraktionsfehler
    (z. B. der Name des Studiengangs). Kennungen mit dateiname = true fallen auf
    den Dateinamen zurück ([dateinamen] studiengang); Standort und übrige Kennungen
    haben keine Rückfallebene.

    Rückgabe: dict mit fachbereich, fb_kurz (Kürzel aus dem Profil oder None),
    standort (Liste), kennungen (Werte in der Reihenfolge der Kennungen im Profil, fehlende None)
    """

    meta = meta if isinstance(meta, dict) else {}
    sg_datei = konf.zerlege_dateiname(os.path.splitext(os.path.basename(fp))[0])[0]

    # Erwartet das Profil Angaben aus studiengang_meta (Schritt 0), ist ihr Fehlen eine Meldung wert
    if not meta and any(k["felder"] for k in PROFIL["kennungen"]):
        _melde(meldungen, fp, "kein Feld 'studiengang_meta': Standort und Kennungen fehlen, Fachbereich aus den "
                              "Modulangaben" + (", Kennung aus dem Dateinamen" if sg_datei else ""))

    fachbereich = _text(meta.get("fachbereich"))

    if not fachbereich:
        haeufigster = Counter(fb for fb in (_text(m.get("fachbereich")) for m in module) if fb).most_common(1)
        if haeufigster and 2 * haeufigster[0][1] >= len(module):
            fachbereich = haeufigster[0][0]

    fachbereich = konf.fachbereich_name(fachbereich)

    if not fachbereich and PROFIL["fachbereiche"]:
        _melde(meldungen, fp, "kein Fachbereich bekannt; im Schlagwortfilter unter 'ohne Angabe'")

    kennungen = []
    for k in PROFIL["kennungen"]:
        feld, wert = next(((f, w) for f, w in ((f, _text(meta.get(f))) for f in k["felder"]) if w), (None, None))
        if k["dateiname"]:
            if wert and sg_datei and wert != sg_datei:
                _melde(meldungen, fp, f"studiengang_meta.{feld} {wert} weicht von der {k['name']} im Dateinamen ({sg_datei}) ab")
            wert = wert or sg_datei
        kennungen.append(wert)

    standort = meta.get("standort")

    return {
        "fachbereich": fachbereich,
        "fb_kurz": konf.fachbereich_kuerzel(fachbereich),
        "standort": _texte(standort if isinstance(standort, list) else [standort]),
        "kennungen": kennungen,
    }


def _eindeutige_namen(studiengaenge):
    """
    Anzeigenamen eindeutig machen: Gleichnamige Studiengänge (z. B. dreimal "Elektrotechnik B.Eng."
    an verschiedenen Standorten) erhalten den Zusatz "(Kürzel, <Kennung für Links>)", etwa
    "Elektrotechnik B.Eng. (E&I, CID 1031)"; ohne Kürzel nur "(CID 1031)", ohne Kennung für Links die
    Kennung des Studiengangs im Dashboard ("cid_1031" bzw. der Dateiname). Ist ein Name danach noch
    doppelt (z. B. zwei Dateien derselben CID), steht statt der CID diese Kennung ("cid_1031_2").
    Ändert `name` in place; `name_basis` bleibt der Name ohne Zusatz.
    """

    link = _link_index()

    def mit_zusatz(sg, kennung=False):
        wert = sg["kennungen"][link] if link is not None else None
        teile = [sg.get("fb_kurz"), sg["id"] if kennung or not wert else f"{PROFIL['kennungen'][link]['name']} {wert}"]
        return f"{sg['name_basis']} ({', '.join(t for t in teile if t)})"

    haeufigkeit = Counter(sg["name_basis"] for sg in studiengaenge)
    for sg in studiengaenge:
        sg["name"] = mit_zusatz(sg) if haeufigkeit[sg["name_basis"]] > 1 else sg["name_basis"]

    noch_doppelt = Counter(sg["name"] for sg in studiengaenge)
    for sg in studiengaenge:
        if noch_doppelt[sg["name"]] > 1:
            sg["name"] = mit_zusatz(sg, kennung=True)


def _altes_format(module):
    """
    Erkennt Bewertungen im Format vor v0.7 (z.B. `anknuepfpotenzial`, `liste`,
    `kompetenzfelder` in `ce`, Feld `eeindustrie`). Solche Dateien lassen sich
    nicht sinnvoll mit dem neuen Schema darstellen.
    """

    for m in module:
        ce, sdg = m.get("ce"), m.get("sdg")
        if "eeindustrie" in m:
            return True
        if isinstance(ce, dict) and ("anknuepfpotenzial" in ce or "liste" in ce or "kompetenzfelder" in ce):
            return True
        if isinstance(sdg, dict) and ("anknuepfpotenzial" in sdg or "liste" in sdg):
            return True
    return False


def _erkenne_bereiche(roh):
    """
    Erkennt, welche Themenbereiche (CE/E&E, SDG) in den eingelesenen
    Modulhandbüchern tatsächlich vorkommen; maßgeblich ist, ob IRGENDEIN
    Modul das jeweilige Feld hat.
    """

    ce = sdg = False

    for _fp, _studiengang, module, _nicht_gefunden, _meta in roh:
        for m in module:
            ce = ce or isinstance(m.get("ce"), dict) or isinstance(m.get("ee_industrie"), dict)
            sdg = sdg or isinstance(m.get("sdg"), dict)
        if ce and sdg:
            break

    return {"ce": ce, "sdg": sdg}


def lade_module(input_paths, ohne_texte=False, ohne_personen=False, leere_module_behalten=False):
    """
    Liest alle bewerteten Modulhandbücher ("*.json") aus input_paths (Dateien und/oder Ordner) ein.
    Ein Modulhandbuch (eine Datei) ist dabei ein Studiengang; sein Name kommt
    aus dem Feld "studiengang" auf Dateiebene. Fehlerhafte Dateien werden
    übersprungen.

    Rückgabe: (studiengaenge, module, meldungen, uebersprungen, bereiche)
    """

    _konfigurieren()
    roh = []
    meldungen = []
    uebersprungen = []

    for fp in collect_input_paths(input_paths, pattern="*.json"):

        try:
            with open(fp, "r", encoding="utf-8") as f:
                daten = json.load(f)
        except (OSError, ValueError) as e:   # ValueError umfasst JSONDecodeError und UnicodeDecodeError
            print(f"WARNUNG: {fp} konnte nicht gelesen werden ({e}), übersprungen.")
            uebersprungen.append(fp)
            continue

        if isinstance(daten, list):
            daten = {"modules": daten}

        module = daten.get("modules") if isinstance(daten, dict) else None

        if not isinstance(module, list):
            print(f"WARNUNG: {fp} enthält kein Feld 'modules' mit einer Liste, übersprungen.")
            uebersprungen.append(fp)
            continue

        module = [m for m in module if isinstance(m, dict)]

        if _altes_format(module):
            print(f"WARNUNG: {fp} ist im Bewertungsformat vor v0.7 (z.B. 'anknuepfpotenzial'), übersprungen.")
            uebersprungen.append(fp)
            continue

        namen_in_modulen = Counter(s for s in (_text(m.get("studiengang")) for m in module) if s)
        studiengang = _text(daten.get("studiengang"))

        if not studiengang and namen_in_modulen:
            studiengang = namen_in_modulen.most_common(1)[0][0]

        if not studiengang:
            studiengang = os.path.splitext(os.path.basename(fp))[0]
            _melde(meldungen, fp, "kein Feld 'studiengang', Dateiname wird als Name verwendet")

        abweichend = {s: n for s, n in namen_in_modulen.items() if s != studiengang}

        if abweichend:
            beispiel = max(abweichend, key=abweichend.get)
            _melde(meldungen, fp, f"Feld 'studiengang' weicht bei {sum(abweichend.values())} von {len(module)} Modulen "
                                  f"vom Namen des Modulhandbuchs ab (z.B. '{beispiel}'); alle Module zählen zu '{studiengang}'")

        # Angezeigter Name: studiengang_meta.name (eindeutig je CID, aus studiengaenge.db), sonst
        # die Bezeichnung im Modulhandbuch. Geteilte Modulhandbücher tragen dort denselben Text.
        meta = daten.get("studiengang_meta") if isinstance(daten.get("studiengang_meta"), dict) else {}
        anzeigename = _text(meta.get("name")) or studiengang
        if anzeigename != studiengang:
            meta = dict(meta, _bezeichnung_mhb=studiengang)
        index_info = daten.get("modulindex") if isinstance(daten.get("modulindex"), dict) else {}
        if index_info.get("dokument_quelle"):
            meta = dict(meta, _dokument_quelle=index_info["dokument_quelle"])

        roh.append((fp, anzeigename, module, daten.get("modules_not_found") or [], meta))

    bereiche = _erkenne_bereiche(roh)

    if not bereiche["ce"] and not bereiche["sdg"] and roh:
        _melde(meldungen, "(alle Dateien)", "Weder CE/E&E- noch SDG-Felder gefunden; Module werden ohne Bewertungsfelder dargestellt")

    roh.sort(key=lambda r: (r[1].casefold(), os.path.basename(r[0])))

    vergeben = set()
    studiengaenge = []
    alle_module = []
    geprueft = set()   # Inhalte samt Bewertung, deren Meldungen schon gesammelt sind (je Inhalt nur einmal)

    for sg_index, (fp, studiengang, module, nicht_gefunden, meta) in enumerate(roh):

        sg_meta = _studiengang_metadaten(meta, module, fp, meldungen)   # fachbereich, fb_kurz, standort, kennungen
        kennung = _kennung(fp, sg_meta["kennungen"], vergeben)

        doppelt = [n for n, anzahl in Counter(_text(m.get("modulbezeichnung")) for m in module).items() if anzahl > 1]

        if doppelt:
            _melde(meldungen, fp, "Modulnamen mehrfach vorhanden: " + ", ".join(str(d) for d in doppelt))

        nicht_erfasst = [
            n for n in (_text(x.get("modulbezeichnung")) if isinstance(x, dict) else _text(x) for x in nicht_gefunden) if n
        ]

        geteilt = (meta or {}).get("geteiltes_modulhandbuch_mit") or []
        studiengaenge.append({
            "id": kennung,
            "name": studiengang,          # bei gleichnamigen Studiengängen ergänzt, siehe _eindeutige_namen
            "name_basis": studiengang,
            "datei": os.path.basename(fp),
            **sg_meta,
            "bezeichnung_mhb": (meta or {}).get("_bezeichnung_mhb"),
            "geteilt_mit": [str(c) for c in geteilt] if isinstance(geteilt, list) else [],
            "dokument_quelle": (meta or {}).get("_dokument_quelle"),
            "nicht_erfasst": nicht_erfasst,
        })

        for m in module:
            signatur = json.dumps([m.get(k) for k in ("modulbezeichnung", "inhalte", "qualifikationsziele", "bewertbarkeit",
                                                      "ce", "ee_industrie", "sdg")],
                                  ensure_ascii=False, sort_keys=True, default=str)
            ziel = meldungen if signatur not in geprueft else []
            geprueft.add(signatur)
            alle_module.append(
                _modul_eintrag(m, sg_index, fp, ziel, bereiche, ohne_texte, ohne_personen, leere_module_behalten))

    _eindeutige_namen(studiengaenge)

    return studiengaenge, alle_module, meldungen, uebersprungen, bereiche


def lade_prompts(input_paths, prompt_dateien=()):
    """
    Prompts für den Fuß des Dashboards: aus "_prompts.json" der Eingabeordner (bei
    Dateien: deren Ordner; geschrieben von 03_postprocess.py) und aus --prompt-dateien.
    Einträge mit gleichem Text (gleicher SHA-256) werden zusammengefasst. Ins Dashboard
    gelangen nur Tag, Dateiname (kein lokaler Pfad), SHA-256, Modelle, Stufen und Text.

    Rückgabe: (prompts, meldungen)
    """

    ordner = []
    for p in input_paths:
        d = os.path.realpath(p if os.path.isdir(p) else os.path.dirname(os.path.abspath(p)))
        if d not in ordner:
            ordner.append(d)

    eintraege, meldungen = [], []
    for d in ordner:
        e, w = load_prompt_log(d)
        eintraege += e
        meldungen += w
    for fp in prompt_dateien:
        try:
            text = read_prompt_file(fp)
        except (OSError, ValueError) as e:
            meldungen.append(f"Prompt-Datei {fp} nicht lesbar ({e})")
            continue
        eintraege.append({"tag": derive_prompt_id(fp, fallback=os.path.splitext(os.path.basename(fp))[0]),
                          "prompt_file": fp, "prompt_sha256": prompt_sha256(text), "prompt_text": text})

    zusammen = {}
    for e in eintraege:
        sha = e.get("prompt_sha256") or ""
        # ntpath.basename trennt an "/" und "\", auch für unter Windows erfasste Pfade
        z = zusammen.setdefault(sha, {"tag": e.get("tag"), "datei": ntpath.basename(e.get("prompt_file") or "") or None,
                                      "sha256": sha, "modelle": [], "stufen": [], "erstmals": None, "text": None})
        for feld, wert in (("modelle", e.get("model")), ("stufen", e.get("stufe"))):
            if wert and wert not in z[feld]:
                z[feld].append(wert)
        if not z["text"] and e.get("prompt_text"):
            z["text"] = e["prompt_text"]
        if e.get("first_used") and (not z["erstmals"] or e["first_used"] < z["erstmals"]):
            z["erstmals"] = e["first_used"]

    return list(zusammen.values()), meldungen


# ============================================================
# KONTROLLTABELLE (KONSOLE)
# ============================================================

def _kennwert(werte, funktion):
    """ Mittelwert/Median als Text mit zwei Nachkommastellen, "–" ohne Werte. """

    return f"{funktion(werte):.2f}" if werte else "–"


def _anteil(werte):
    """ Anteil ab Stufe VERBINDLICH als Prozenttext. """

    return f"{round(100 * sum(w >= VERBINDLICH for w in werte) / len(werte))} %" if werte else "–"


def _uebersicht(studiengaenge, module, bereiche):
    """
    Kontrolltabelle für die Konsole, eine Zeile je Studiengang, ungewichtet
    und mit allen Modularten. Dieselben Werte zeigt das Dashboard, wenn dort
    "alle Module", "gleich gewichtet" und "Themenoffene einbeziehen" gewählt
    sind. Spalten "≥3 heute/Ziel": Anteil der bewertbaren Module mit Bezug ab
    Stufe 3 heute bzw. nach Umsetzung aller Vorschläge; "T4": Vorschläge mit
    Eingriffstiefe 4 (Schwerpunkt).
    """

    kopf = [("Studiengang", 46, "<"), ("Module", 6, ">"), ("bewertb.", 8, ">"),
            ("offen", 5, ">"), ("leer", 4, ">"), ("fehlt", 5, ">")]

    if bereiche["ce"]:
        kopf += [("Ø CE", 5, ">"), ("Ø E&E", 5, ">"), ("CE≥3", 5, ">"), ("Ziel≥3", 6, ">"), ("T4", 3, ">")]

    if bereiche["sdg"]:
        kopf += [("Ø SDG", 5, ">"), ("SDG≥3", 5, ">"), ("Ziel≥3", 6, ">"), ("T4", 3, ">")]

    def zeile(werte):
        return " ".join(f"{str(w):{ausrichtung}{breite}}" for w, (_, breite, ausrichtung) in zip(werte, kopf))

    zeilen = [zeile([name for name, _, _ in kopf])]
    leitfeld = "ce" if bereiche["ce"] else "sdg"

    for sg_index, sg in enumerate(studiengaenge):

        teil = [m for m in module if m["sg"] == sg_index]
        bewertbar = [m for m in teil if m.get(leitfeld) is not None]

        werte = [
            sg["name"][:46], len(teil), len(bewertbar),
            sum(m["bewertbarkeit"] == "themenoffen" for m in teil),
            sum(m["bewertbarkeit"] == "ohne_beschreibung" for m in teil),
            len(sg["nicht_erfasst"]),
        ]

        for b, partner in (("ce", "ee"), ("sdg", None)):
            if not bereiche[b]:
                continue
            ist = [m[b] for m in teil if m.get(b) is not None]
            ziel = [m[b + "_z"] for m in teil if m.get(b + "_z") is not None]
            werte.append(_kennwert(ist, statistics.mean))
            if partner:
                werte.append(_kennwert([m[partner] for m in teil if m.get(partner) is not None], statistics.mean))
            werte += [_anteil(ist), _anteil(ziel), sum(m.get(b + "_t") == 4 for m in teil)]

        zeilen.append(zeile(werte))

    return "\n".join(zeilen)


def _fachbereiche(studiengaenge):
    """
    Fachbereiche mit Kürzel und der Zahl ihrer Studiengänge, so wie sie im
    Schlagwortfilter und in der Studiengangswahl des Dashboards erscheinen.
    Abweichende Schreibweisen desselben Fachbereichs fallen hier auf und lassen
    sich über die Aliase im Hochschulprofil vereinheitlichen; Fachbereiche ohne
    Kürzel im Profil werden eigens gemeldet.
    """

    zaehlung = Counter(sg["fachbereich"] or "ohne Angabe" for sg in studiengaenge)
    ohne_kuerzel = sorted({sg["fachbereich"] for sg in studiengaenge if sg["fachbereich"] and not sg.get("fb_kurz")},
                          key=str.casefold)
    zeilen = [f"Fachbereiche im Schlagwortfilter ({len(zaehlung)}), mit Kürzel und Zahl der Studiengänge:"]
    zeilen += [f"  {n:>4}  {konf.fachbereich_kuerzel(fb) or '–':<4}  {fb}"
               for fb, n in sorted(zaehlung.items(), key=lambda e: e[0].casefold())]
    if ohne_kuerzel:
        zeilen.append(f"WARNUNG: {len(ohne_kuerzel)} Fachbereich(e) ohne Kürzel (in der Studiengangswahl ohne "
                      f"Kürzel; bitte im Hochschulprofil unter [[fachbereiche]] ergänzen): " + "; ".join(ohne_kuerzel))

    return "\n".join(zeilen)


# ============================================================
# EINDEUTIGE MODULE
# ============================================================

def verdichte(module):
    """
    Fasst die Einträge je Inhaltskennung (`mid`) zusammen: Bewertungen und Texte stehen je
    Inhalt einmal in `inhalte`, die Einträge der Verwendungen behalten nur VERWENDUNG_SCHLUESSEL.
    Weichen die Inhaltsteile derselben Kennung ab, bleiben sie je Verwendung erhalten; weichen
    dabei die Bewertungen ab (Lauf ohne --dedup), erhalten die Einträge "abw": true.

    Rückgabe: (verwendungen, inhalte, kennzahlen)
    """
    gruppen = {}
    for e in module:
        gruppen.setdefault(e["mid"], []).append(e)

    inhalte, kompakt, abweichend = {}, {}, set()
    for mid, liste in gruppen.items():
        teile = [{k: v for k, v in e.items() if k not in VERWENDUNG_SCHLUESSEL} for e in liste]
        if all(t == teile[0] for t in teile[1:]):
            inhalte[mid] = teile[0]
            kompakt[mid] = True
            continue
        kompakt[mid] = False
        # Bewertung ohne Texte; bei Andock-Zitaten zählt der Text, nicht das Treffer-Kennzeichen
        # (es hängt von der Formatierung des jeweiligen Modultexts ab)
        bewertungen = [{k: ([z.get("t") for z in v] if k.endswith(("_ai", "_aq")) else v)
                        for k, v in t.items() if k not in TEXT_SCHLUESSEL} for t in teile]
        if any(b != bewertungen[0] for b in bewertungen[1:]):
            abweichend.add(mid)

    verwendungen = []
    for e in module:
        if kompakt[e["mid"]]:
            verwendungen.append({k: e[k] for k in VERWENDUNG_SCHLUESSEL if k in e})
        else:
            verwendungen.append(dict(e, abw=True) if e["mid"] in abweichend else dict(e))

    mehrfach = {mid: liste for mid, liste in gruppen.items() if len({e["sg"] for e in liste}) > 1}
    # Variantengruppen mit mindestens zwei Fassungen in den eingelesenen Dateien (wie im Dashboard)
    fassungen = {}
    for mid, liste in gruppen.items():
        var = liste[0].get("var")
        if var:
            fassungen.setdefault(var, set()).add(mid)
    varianten = [ids for ids in fassungen.values() if len(ids) > 1]
    kennzahlen = {
        "verwendungen": len(module),
        "module": len(gruppen),
        "mehrfach": len(mehrfach),
        "verwendungen_mehrfach": sum(len(l) for l in mehrfach.values()),
        "abweichend": len(abweichend),
        "variantengruppen": len(varianten),
        "module_in_varianten": sum(len(ids) for ids in varianten),
        "module_varianten_zusammen": len(gruppen) - sum(len(ids) for ids in varianten) + len(varianten),
    }
    return verwendungen, inhalte, kennzahlen


# ============================================================
# HTML-EXPORT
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


def _codelisten_fuer_dashboard():
    """
    Codelisten, Bezugsstufen, Eingriffstiefen und Bewertbarkeiten für meta.codelisten. Je Liste: Kürzel,
    Bezeichnungen, Schreibweisen, Codebereich, `namen` (Index = Code, davor null), die Schlüssel der Codes im
    Dashboard (`ist`, `ank`) und die Auswertung (`bereich`: ce oder sdg).
    """
    cl = CODELISTEN
    listen = []
    for lid, (ist, ank) in LISTEN_SCHLUESSEL.items():
        l = cl["listen"][lid]
        listen.append({"id": lid, "name": l["name"], "dativ": l["dativ"], "kurz": l["kurz"], "code": l["code"],
                       "code_kurz": l["code_kurz"], "min": l["min"], "max": l["max"], "sonstiges": l["sonstiges"],
                       "namen": [l["codes"].get(c) for c in range(l["max"] + 1)], "ist": ist, "ank": ank,
                       "bereich": BEREICH_JE_OBJEKT[l["objekt"]]})
    t = cl["eingriffstiefe"]
    return {"schema": cl["schema"], "bezug": {"kurz": cl["bezug"]["kurz"], "lang": cl["bezug"]["lang"]},
            "tiefe": {"kurz": t["kurz"], "lang": t["lang"], "aenderung": t["aenderung"]},
            "bewertbarkeit": cl["bewertbarkeit"], "listen": listen}


def _regeln_fuer_dashboard():
    """Regeln der Bewertungsschemata für die Raster: Schwelle "verbindlich", erreichbare Ziel-Bezüge je
    Ist-Bezug und zulässige Ist-Bezüge je Eingriffstiefe (aus anknuepfung_v0_9)."""
    return {"verbindlich": VERBINDLICH,
            "ziel_moeglich": {str(b): z for b, z in anknuepfung_v0_9.ziel_moeglich().items()},
            "tiefe_erlaubt": {str(t): [b for b in range(6) if anknuepfung_v0_9.tiefe_zulaessig(b, t)] for t in (1, 2, 3, 4)}}


def exportiere_html(studiengaenge, module, bereiche, dir_output, datei_vorlage=DATEI_VORLAGE,
                    titel=None, prompt_version=PROMPT_VERSION, prompts=None, mit_personen=False, inhalte=None,
                    varianten_zusammen=False):
    """
    Exportiert das Dashboard als eine einzelne, eigenständige HTML-Datei
    nach dir_output, die direkt im Browser lauffähig ist.
    """

    try:
        with open(datei_vorlage, "r", encoding="utf-8") as f:
            vorlage = f.read()
    except OSError as e:
        print(f"WARNUNG: Vorlage '{datei_vorlage}' konnte nicht gelesen werden ({e}). Kein Export.")
        print("         Bitte das Skript im Projektordner ausführen, in dem auch die Vorlage liegt.")
        return None

    _konfigurieren()
    titel = titel or PROFIL["titel"]
    daten = {
        "meta": {"titel": titel, "erstellt": date.today().isoformat(), "prompt_version": prompt_version,
                 "bereiche": bereiche, "schema": "v0.7", "prompts": prompts or [], "mit_personen": mit_personen,
                 "varianten": "zusammen" if varianten_zusammen else "getrennt",
                 "hochschule": PROFIL["hochschule"],
                 "kennungen": [{"name": k["name"], "link": k["link"], "auswahl": k["auswahl"]} for k in PROFIL["kennungen"]],
                 "codelisten": _codelisten_fuer_dashboard(), "regeln": _regeln_fuer_dashboard()},
        "studiengaenge": studiengaenge,
        "module": module,
        "inhalte": inhalte or {},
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
          f"Themenbereiche: {bereiche_text}, Studiengänge: {len(studiengaenge)}, Verwendungen: {len(module)}, "
          f"eindeutige Module: {len({m['mid'] for m in module})})")

    return fp


# ============================================================
# PROGRAMM STARTEN
# ============================================================

def _parse_args():
    """ Kommandozeilenoptionen. Ohne Angaben gelten die EINSTELLUNGEN oben. """

    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument("-i", "--input", dest="input_paths", nargs="+", required=True,
                        help="Bewertete Modulhandbücher (JSON aus 03_postprocess.py, z.B. "
                             "output/run_<tag>/03_modules_rated/): Datei(en) und/oder Ordner damit")
    parser.add_argument("-o", "--output", dest="dir_output", required=True,
                        help=f"Ordner für {DATEI_OUTPUT}")
    parser.add_argument("--vorlage", default=DATEI_VORLAGE,
                        help=f"HTML-Vorlage (Standard: {DATEI_VORLAGE})")
    parser.add_argument("--titel",
                        help="Titel des Dashboards (Standard: [dashboard] titel im Hochschulprofil)")
    parser.add_argument("--hochschulprofil", metavar="DATEI",
                        help=f"Hochschulprofil (Standard: {konf.DATEI_PROFIL.name} im Repo-Root bzw. Umgebungsvariable "
                             f"{konf.UMGEBUNG_PROFIL}); siehe _konfiguration.py")
    parser.add_argument("--prompt-version", nargs="+", default=[PROMPT_VERSION],
                        help="Version(en) des Bewertungsprompts für die Fußzeile, ein oder "
                             "mehrere Werte (werden mit ' / ' verbunden angezeigt). "
                             f"Standard: {PROMPT_VERSION!r}")
    parser.add_argument("--ohne-texte", action="store_true",
                        help="Qualifikationsziele und Inhalte weglassen (kleinere Datei)")
    parser.add_argument("--mit-personen", dest="ohne_personen", action="store_false",
                        help="Modulverantwortliche und Lehrende aufnehmen (Standard: weglassen)")
    parser.add_argument("--ohne-personen", dest="ohne_personen", action="store_true",
                        help="Modulverantwortliche und Lehrende weglassen (Standard)")
    parser.add_argument("--ohne-prompts", action="store_true",
                        help="Prompts nicht in den Fuß des Dashboards aufnehmen (Standard: aufnehmen)")
    parser.add_argument("--prompt-dateien", nargs="+", default=[], metavar="DATEI",
                        help="Prompt-Dateien zusätzlich aufnehmen, z.B. für Läufe ohne _prompts.json "
                             "(Tag aus prompt_<tag>.md, sonst der Dateiname)")
    parser.add_argument("--varianten-zusammen", action="store_true",
                        help="Dashboard startet mit zusammengefassten Varianten (ähnliche Fassungen eines Moduls "
                             "zählen als ein Modul, Text und Bewertung der häufigsten Fassung); im Dashboard "
                             "umschaltbar. Standard: getrennt")
    parser.add_argument("--leere-module-behalten", action="store_true",
                        help="Module ohne Beschreibung mit ihren Einstufungen (meist 0) in den Kennzahlen belassen")
    parser.set_defaults(ohne_personen=True)

    return parser.parse_args()


if __name__ == "__main__":

    args = _parse_args()

    try:
        if args.hochschulprofil:
            konf.setze_hochschulprofil(args.hochschulprofil)
        _konfigurieren()
    except konf.KonfigurationsFehler as e:
        sys.exit(f"FEHLER: {e}")
    print(f"Hochschulprofil: {PROFIL['datei'] or 'keines (neutrale Standards)'}; Codelisten: {CODELISTEN['datei']}")

    studiengaenge, module, meldungen, uebersprungen, bereiche = lade_module(
        args.input_paths,
        ohne_texte=args.ohne_texte,
        ohne_personen=args.ohne_personen,
        leere_module_behalten=args.leere_module_behalten,
    )

    if not module:
        print(f"WARNUNG: Keine Module in {args.input_paths} gefunden. Kein Export.")
        print("         Bitte zuerst scripts/03_postprocess.py ausführen.")
        sys.exit(1)

    print(_uebersicht(studiengaenge, module, bereiche))
    print()
    print(_fachbereiche(studiengaenge))

    if meldungen:
        print(f"\nAuffälligkeiten ({len(meldungen)}):")
        for dateiname, text in meldungen:
            print(f"  [{dateiname}] {text}")

    if uebersprungen:
        print(f"\nWARNUNG: {len(uebersprungen)} Datei(en) übersprungen und nicht im Dashboard:")
        for fp in uebersprungen:
            print(f"  {fp}")

    prompts, prompt_meldungen = lade_prompts(args.input_paths, args.prompt_dateien)
    mit_text = [(p["datei"] or p["tag"] or "Prompt", p["text"]) for p in prompts if p["text"]]
    if mit_text:
        abweichungen, geprueft, _ohne = konf.pruefe_codelisten(CODELISTEN["listen"], mit_text)
        if abweichungen:
            print(f"\nWARNUNG: Codelisten ({CODELISTEN['datei']}) und Prompts des Laufs weichen ab; das Dashboard "
                  f"zeigt die Bezeichnungen der Codelisten:")
            for text in abweichungen:
                print(f"  {text}")
        elif geprueft:
            print(f"\nCodelisten passen zu den Prompts des Laufs ({len(geprueft)} Listen geprüft).")
    if args.ohne_prompts:
        prompts = []
    else:
        print(f"\nPrompts im Dashboard ({len(prompts)}):" if prompts else
              "\nWARNUNG: Keine Prompts gefunden (kein _prompts.json in den Eingabeordnern); siehe --prompt-dateien.")
        for p in prompts:
            print(f"  {p['datei']}  SHA-256 {p['sha256'][:12]}…  Modell {', '.join(p['modelle']) or '?'}"
                  f"  Stufe {', '.join(p['stufen']) or '?'}" + ("" if p["text"] else "  (ohne Text)"))
        for text in prompt_meldungen:
            print(f"WARNUNG: {text}")

    verwendungen, inhalte, kz = verdichte(module)
    print(f"\nEindeutige Module: {kz['module']} bei {kz['verwendungen']} Verwendungen; "
          f"{kz['mehrfach']} Module in mehreren Studiengängen ({kz['verwendungen_mehrfach']} Verwendungen)")
    if kz["variantengruppen"]:
        print(f"Varianten: {kz['variantengruppen']} Gruppen ähnlicher Fassungen mit {kz['module_in_varianten']} Modulen; "
              f"zusammengefasst {kz['module_varianten_zusammen']} statt {kz['module']} Module "
              f"(Umschalter im Dashboard, Start: {'zusammen' if args.varianten_zusammen else 'getrennt'})")
    if kz["abweichend"]:
        print(f"WARNUNG: {kz['abweichend']} Module mit gleichem Inhalt sind je Studiengang unterschiedlich bewertet "
              "(Lauf ohne --dedup?); im Dashboard gekennzeichnet, 'je Modul' zeigt die erste Verwendung. "
              "Auswertung: scripts/_reliabilitaet.py")

    print()

    fp = exportiere_html(
        studiengaenge,
        verwendungen,
        bereiche,
        dir_output=args.dir_output,
        datei_vorlage=args.vorlage,
        titel=args.titel,
        prompt_version=" / ".join(args.prompt_version),
        prompts=prompts,
        mit_personen=not args.ohne_personen,
        inhalte=inhalte,
        varianten_zusammen=args.varianten_zusammen,
    )

    if fp is None:
        sys.exit(1)
