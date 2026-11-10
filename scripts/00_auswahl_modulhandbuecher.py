#!/usr/bin/env python3
"""
00_auswahl_modulhandbuecher.py

Wählt pro Studiengang genau ein aktuelles Modulhandbuch (JSON) aus und kopiert es
in einen neuen Ordner.

Logik
-----
1. Exa (XML2JSON) hat Vorrang. Pro Exa-Studiengangskürzel (z. B. BA|ETM) wird die
   höchste PO-Version gewählt, für die eine Datei in modules/xml2json/ existiert.
2. Alle cids der PDF-Übersicht, die nicht über EXA_ZU_CID durch Exa abgedeckt sind,
   erhalten die Datei aus der Spalte „Aktuelle JSON-Extraktion“ (PDF2JSON).
3. Bei Exa-Dateien wird das JSON-Feld „abschluss“ (z. B. „Bachelor“) beim Kopieren durch den
   akademischen Grad aus der Exa-Tabelle ersetzt (z. B. „B. Sc.“), aber nur wenn alle Plausibilitäts-
   prüfungen bestehen (siehe setze_abschluss); sonst bleibt die Datei unverändert und es gibt einen Hinweis.
4. Dubletten werden nur einmal kopiert: byte-identische Dateien und Dateien mit
   identischer Menge an Modultiteln. Der Manifest-Eintrag hält fest, welche
   Studiengänge die kopierte Datei mitversorgt.
5. Berichte (neben dem Zielordner, damit ein Glob auf *.json im Zielordner sauber bleibt):
     <ziel>_manifest.csv      – eine Zeile je Studiengang/Datei inkl. Quelle und Status
     <ziel>_ueberlappung.csv  – Dateipaare mit hoher Überlappung der Modultitel

Aufruf (aus dem Repo-Root, unabhaengig vom aktuellen Arbeitsverzeichnis):
    python scripts/00_auswahl_modulhandbuecher.py --dry-run
    python scripts/00_auswahl_modulhandbuecher.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
import openpyxl

from _common import REPO_ROOT

# ---------------------------------------------------------------------------
# Konfiguration
# ---------------------------------------------------------------------------

ZIEL_DEFAULT = REPO_ROOT / "modules" / "selection"
ORDNER_XML2JSON = REPO_ROOT / "modules" / "xml2json"
ORDNER_PDF2JSON = REPO_ROOT / "modules" / "pdf2json"

# Brücke Exa-Kürzel (Abschluss|Kürzel aus uniquename) -> cid der PDF-/Dashboard-Tabelle.
# Ist ein Kürzel hier eingetragen, ersetzt der Exa-Export das PDF2JSON-MHB dieser cid.
EXA_ZU_CID: dict[str, int] = {
    "BA|TAB": 20096,  # Angewandte BWL (Teilzeit), Meschede
    "BA|AIS": 18240,  # Angewandte Informatik, Soest
    "BA|AIA": 18240,  #   dual ausbildungsintegrierend
    "BA|AIP": 18240,  #   dual praxisintegrierend
    "BA|VBH": 898,    # BWL Verbund, Hagen
    "BA|BWH": 897,    # BWL, Hagen
    "BA|BWM": 1417,   # BWL, Meschede
    "BA|DPM": 1028,   # Design- und Projektmanagement, Soest
    "BA|DTS": 18240,  # Digitale Technologien, Soest (s. EXA_AUSSCHLUSS)
    "BA|DTA": 18240,
    "BA|DTP": 18240,
    "BA|ETM": 1029,   # Elektrotechnik, Meschede
    "BA|TET": 1029,   #   Teilzeit
    "BA|BUH": 1091,   # International Business, Hagen
    "BA|IMM": 1153,   # International Management, Meschede
    "BA|MBM": 1422,   # Maschinenbau, Meschede
    "BA|TMB": 1422,   #   Teilzeit
    "BA|MBS": 1423,   # Maschinenbau, Soest
    "BA|MBA": 1423,   #   dual ausbildungsintegrierend
    "BA|MBP": 1423,   #   dual praxisintegrierend
    "BA|NTM": 62720,  # Nachhaltiges Tourismusmanagement, Meschede
    "BA|VWM": 1409,   # WIng-Maschinenbau Verbund, Soest
    "BA|VWR": 1356,   # Wirtschaftsrecht LL.B. Verbund, Hagen
    "BA|WFM": 1415,   # Wirtschaftsinformatik, Meschede
    "BA|TWF": 1415,   #   Teilzeit (nur über EXA_ZUSATZDATEIEN)
    "BA|WFS": 1416,   # Wirtschaftsinformatik 7-sem., Hagen
    "BA|WIG": 1412,   # Wirtschaftsingenieurwesen, Meschede
    "BA|TWI": 1412,   #   Teilzeit
    "BA|WIS": 1414,   # Wirtschaftsingenieurwesen 7-sem., Hagen (Präsenz)
    "BA|WPS": 1357,   # Wirtschaftspsychologie, Meschede
    "MA|AEM": 44672,  # Advanced Engineering and Engineering Management, Soest
    "MA|DST": 1353,   # Data Science (Teilzeit), Meschede
    "MA|ET3": 1352,   # Elektrotechnik 3-sem., Meschede
    "MA|ET4": 1352,   # Elektrotechnik 4-sem.
    "MA|SMM": 1024,   # Strategisches Management, Meschede
    "MA|TSM": 1024,   #   Teilzeit
    "MA|WT4": 835,    # Technik- und Unternehmensmanagement 4-sem., Soest
    "MA|WT5": 835,    #   5-sem.
    "MA|WP4": 20672,  # Wirtschaftspsychologie Coaching & Change 4-sem., Meschede
    "MA|WVF": 20672,  #   Teilzeit 5-sem.
}

# Exa-Exporte, die bewusst NICHT übernommen werden (Kürzel -> Begründung).
EXA_AUSSCHLUSS: dict[str, str] = {
    "BA|DTS": "vermutlich Vorgänger von BA|AIS (cid 18240 führt beide MHB) – prüfen",
    "BA|DTA": "vermutlich Vorgänger von BA|AIA – prüfen",
    "BA|DTP": "vermutlich Vorgänger von BA|AIP – prüfen",
}

# XML2JSON-Dateien ohne Zeile in der Exa-Übersicht, die trotzdem übernommen werden.
EXA_ZUSATZDATEIEN: dict[str, dict] = {
    "Modulhandbuch SWF Bachelor Wirtschaftsinformatik (Teilzeit) Version 26-modulliste.json": {
        "kuerzel": "BA|TWF", "version": "26", "standort": "Meschede",
        "bezeichnung": "Bachelor Wirtschaftsinformatik (Teilzeit) (2026)",
        "hinweis": "nicht in Exa-Übersicht 2026-11-06 enthalten",
    },
}

# Ab dieser Jaccard-Überlappung der Modultitel wird ein Dateipaar berichtet.
UEBERLAPPUNG_SCHWELLE = 0.5

# Schlüssel, unter denen Modultitel in den JSON-Dateien stehen können (Kleinschreibung).
TITEL_SCHLUESSEL = ("modulname", "modultitel", "modul_titel", "modul_name", "titel",
                    "title", "name", "bezeichnung", "modulbezeichnung")


# ---------------------------------------------------------------------------
# Datenstrukturen
# ---------------------------------------------------------------------------

@dataclass
class Auswahl:
    datei: Path
    quelle: str                     # "exa" | "pdf"
    cid: int | None
    studiengang: str
    standort: str = ""
    exa_kuerzel: str = ""
    exa_version: str = ""
    pdf_auswahl: str = ""
    hinweis: str = ""
    sha256: str = ""
    titel: frozenset = field(default_factory=frozenset)
    n_module: int = 0
    status: str = ""
    duplikat_von: str = ""
    grade: frozenset = field(default_factory=frozenset)   # akademische Grade laut Exa-Tabelle
    abschluss_alt: str = ""
    abschluss_neu: str = ""
    abschluss_status: str = ""


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def neueste(pattern: str) -> Path | None:
    treffer = sorted(REPO_ROOT.glob(pattern))
    return treffer[-1] if treffer else None


def sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def norm_titel(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).casefold()
    s = re.sub(r"[^\w]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def finde_module(obj) -> list[dict]:
    """Längste Liste von Dicts im JSON (oder Dict-Werte, falls Module als Dict-of-Dicts vorliegen)."""
    beste: list[dict] = []

    def walk(o):
        nonlocal beste
        if isinstance(o, list):
            dicts = [x for x in o if isinstance(x, dict)]
            if len(dicts) > len(beste) and len(dicts) >= 0.8 * len(o):
                beste = dicts
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            werte = list(o.values())
            dicts = [x for x in werte if isinstance(x, dict)]
            if len(dicts) > len(beste) and len(dicts) >= 0.8 * len(werte) and len(dicts) >= 3:
                beste = dicts
            for x in werte:
                walk(x)

    walk(obj)
    return beste


def modultitel(pfad: Path, titel_feld: str | None) -> tuple[frozenset, int, str]:
    """Liefert (Menge normalisierter Titel, Anzahl Module, verwendetes Feld)."""
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        print(f"  ! JSON nicht lesbar: {pfad.name}: {e}")
        return frozenset(), 0, ""
    module = finde_module(daten)
    if not module:
        return frozenset(), 0, ""
    if titel_feld:
        feld = titel_feld
    else:
        zaehler: dict[str, int] = {}
        for m in module:
            for k, v in m.items():
                if k.lower() in TITEL_SCHLUESSEL and isinstance(v, str) and v.strip():
                    zaehler[k] = zaehler.get(k, 0) + 1
        if not zaehler:
            return frozenset(), len(module), ""
        feld = max(zaehler, key=lambda k: (zaehler[k], -TITEL_SCHLUESSEL.index(k.lower())))
    titel = {norm_titel(m[feld]) for m in module if isinstance(m.get(feld), str) and m[feld].strip()}
    return frozenset(titel), len(module), feld


GRAD_RE = re.compile(r"^(Bachelor|Master)\s+of\s+.+\(([^()]+)\)\s*$")
GRAD_KURZ_RE = re.compile(r"^([BM])\.\s*(Sc|Eng|A)\.$")
GRAD_TYP = {"Bachelor": "BA", "Master": "MA"}


def kurz_grad(grad: str) -> tuple[str, str] | None:
    """„Bachelor of Science (B.Sc.)“ -> („Bachelor“, „B. Sc.“); None, wenn das Format unbekannt ist."""
    m = GRAD_RE.match(grad.strip())
    if not m:
        return None
    kurz = re.sub(r"\s+", "", m.group(2))
    kurz = GRAD_KURZ_RE.sub(r"\1. \2.", kurz)   # B.Sc. -> B. Sc.; LL.B., MBA bleiben unverändert
    return m.group(1), kurz


def pruefe_abschluss(a: "Auswahl", daten: dict) -> tuple[str, str]:
    """Liefert (neuer Abschluss, "") oder ("", Begründung, warum nichts ersetzt wird)."""
    if not a.grade:
        return "", "kein akademischer Grad in der Exa-Tabelle"
    if len(a.grade) > 1:
        return "", f"widersprüchliche Grade in der Exa-Tabelle: {sorted(a.grade)}"
    kg = kurz_grad(next(iter(a.grade)))
    if not kg:
        return "", f"Grad nicht auswertbar: {next(iter(a.grade))!r}"
    art, kurz = kg
    if a.exa_kuerzel.split("|")[0] != GRAD_TYP[art]:
        return "", f"Grad „{art}“ passt nicht zum Kürzel {a.exa_kuerzel}"
    alt = daten.get("abschluss")
    if not isinstance(alt, str):
        return "", "JSON enthält kein Feld „abschluss“"
    if alt.strip() == kurz:
        return "", "bereits gesetzt"
    if alt.strip().casefold() != art.casefold():
        return "", f"JSON-Abschluss {alt!r} passt nicht zu {art!r}"
    po = daten.get("po_version")
    if po not in (None, "") and not str(po).endswith(a.exa_version):
        return "", f"po_version {po!r} passt nicht zu Exa-Version {a.exa_version}"
    return kurz, ""


def setze_abschluss(a: "Auswahl", warn: list[str]) -> str | None:
    """Prüft die Ersetzung des Abschlusses; gibt den neuen JSON-Text zurück oder None (unverändert)."""
    if a.quelle != "exa":
        return None
    text = a.datei.read_text(encoding="utf-8")
    try:
        daten = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(daten, dict):
        return None
    a.abschluss_alt = str(daten.get("abschluss") or "")
    neu, grund = pruefe_abschluss(a, daten)
    if not neu:
        a.abschluss_status = f"unverändert: {grund}"
        if grund != "bereits gesetzt":
            warn.append(f"{a.exa_kuerzel} V{a.exa_version}: Abschluss nicht ersetzt ({grund}) – {a.datei.name}")
        return None
    daten["abschluss"] = neu
    a.abschluss_neu = neu
    a.abschluss_status = "ersetzt"
    neuer_text = json.dumps(daten, indent=2, ensure_ascii=False)
    # Formatierung der Quelldatei muss erhalten bleiben, sonst nur der Abschluss-Wert ändern lassen
    if json.dumps(json.loads(text), indent=2, ensure_ascii=False) != text:
        a.abschluss_status = "unverändert: unerwartete JSON-Formatierung"
        a.abschluss_neu = ""
        warn.append(f"{a.exa_kuerzel}: Abschluss nicht ersetzt (unerwartete JSON-Formatierung) – {a.datei.name}")
        return None
    return neuer_text


def jaccard(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


# ---------------------------------------------------------------------------
# Einlesen der Übersichtstabellen
# ---------------------------------------------------------------------------

def lies_exa(pfad: Path) -> list[dict]:
    ws = openpyxl.load_workbook(pfad, read_only=True, data_only=True).worksheets[0]
    zeilen = ws.iter_rows(values_only=True)
    kopf = [str(c).strip() if c else "" for c in next(zeilen)]
    out = []
    for z in zeilen:
        r = dict(zip(kopf, z))
        un = (r.get("uniquename") or "").strip()
        if not un:
            continue
        teile = un.split("|")
        out.append({
            "kuerzel": f"{teile[0]}|{teile[1]}",
            "version": teile[5],
            "titel": (r.get("Titel der EXA-Struktur") or "").strip(),
            "bezeichnung": (r.get("Studiengangbezeichnung") or "").strip(),
            "standort": (r.get("Standort") or "").strip(),
            "freigegeben": str(r.get("Freigabekennzeichen") or "").startswith("Freigegeben"),
            "grad": str(r.get("Akademischer Grad") or "").strip(),
        })
    return out


def lies_pdf(pfad: Path) -> list[dict]:
    ws = openpyxl.load_workbook(pfad, read_only=True, data_only=True)["Studiengänge"]
    zeilen = ws.iter_rows(values_only=True)
    kopf = [str(c).strip() if c else "" for c in next(zeilen)]
    out = []
    for z in zeilen:
        r = dict(zip(kopf, z))
        if not isinstance(r.get("cid"), (int, float)):
            continue
        out.append({
            "cid": int(r["cid"]),
            "studiengang": (r.get("Studiengang") or "").strip(),
            "standort": (r.get("Standort") or "").strip(),
            "datei": (r.get("Aktuelle JSON-Extraktion") or "").strip(),
            "auswahl": (r.get("Auswahl") or "").strip(),
            "hinweis": (r.get("Hinweis") or "").strip(),
        })
    return out


# ---------------------------------------------------------------------------
# Auswahl
# ---------------------------------------------------------------------------

def waehle_exa(exa: list[dict], ordner: Path, warn: list[str]) -> list[Auswahl]:
    vorhanden = {p.name for p in ordner.glob("*.json")}
    benutzt: set[str] = set()

    nach_kuerzel: dict[str, list[dict]] = {}
    for r in exa:
        nach_kuerzel.setdefault(r["kuerzel"], []).append(r)

    def versionsschluessel(v: str):
        return int(v) if v.isdigit() else -1

    def dateiname(z: dict) -> str | None:
        kandidaten = [f"Modulhandbuch SWF {z['titel']}-modulliste.json",
                      f"Modulhandbuch SWF {z['titel']} ({z['kuerzel'].split('|')[1]})-modulliste.json"]
        return next((k for k in kandidaten if k in vorhanden), None)

    # Exa-Titel sind nicht eindeutig (z. B. „Bachelor Elektrotechnik Version 26“ = ETM Meschede
    # und ETS Soest). Beanspruchen mehrere Kürzel dieselbe Datei, gewinnt das freigegebene.
    anspruch: dict[str, set[str]] = {}
    for r in exa:
        d = dateiname(r)
        if d:
            anspruch.setdefault(d, set()).add(r["kuerzel"])
    freigegeben = {(r["kuerzel"], r["version"]) for r in exa if r["freigegeben"]}
    zugeordnet: dict[str, str] = {}   # Datei -> Kürzel
    for d, kuerzels in anspruch.items():
        if len(kuerzels) == 1:
            zugeordnet[d] = next(iter(kuerzels))
            continue
        frei = {k for k in kuerzels if any(r["kuerzel"] == k and r["freigegeben"] and dateiname(r) == d
                                            for r in exa)}
        if len(frei) == 1:
            zugeordnet[d] = next(iter(frei))
        else:
            warn.append(f"Datei mehrdeutig ({', '.join(sorted(kuerzels))}), nicht übernommen: {d}")

    auswahl = []
    for kuerzel, zeilen in sorted(nach_kuerzel.items()):
        versionen = sorted({z["version"] for z in zeilen}, key=versionsschluessel, reverse=True)
        gefunden = None
        for v in versionen:
            z = next(z for z in zeilen if z["version"] == v)
            datei = dateiname(z)
            if datei and zugeordnet.get(datei) == kuerzel:
                gefunden = (z, datei)
                break
        if not gefunden:
            continue
        z, datei = gefunden
        benutzt.add(datei)
        if z["version"] != versionen[0]:
            warn.append(f"{kuerzel}: Export V{z['version']} gewählt, in Exa existiert aber V{versionen[0]} ohne Export")
        if (kuerzel, z["version"]) not in freigegeben:
            warn.append(f"{kuerzel} V{z['version']}: Export vorhanden, laut Exa-Tabelle aber nicht freigegeben")
        if kuerzel in EXA_AUSSCHLUSS:
            print(f"  - ausgeschlossen: {kuerzel} V{z['version']} ({EXA_AUSSCHLUSS[kuerzel]})")
            continue
        cid = EXA_ZU_CID.get(kuerzel)
        if cid is None:
            warn.append(f"{kuerzel}: Exa-Export ohne cid-Zuordnung – EXA_ZU_CID ergänzen, "
                        f"sonst droht eine Dublette mit dem PDF2JSON-MHB ({datei})")
        grade = frozenset(r["grad"] for r in zeilen if r["version"] == z["version"] and r["grad"])
        auswahl.append(Auswahl(datei=ordner / datei, quelle="exa", cid=cid,
                               studiengang=z["bezeichnung"], standort=z["standort"],
                               exa_kuerzel=kuerzel, exa_version=z["version"], grade=grade))

    for datei, meta in EXA_ZUSATZDATEIEN.items():
        if datei in vorhanden:
            benutzt.add(datei)
            auswahl.append(Auswahl(datei=ordner / datei, quelle="exa",
                                   cid=EXA_ZU_CID.get(meta["kuerzel"]),
                                   studiengang=meta["bezeichnung"], standort=meta["standort"],
                                   exa_kuerzel=meta["kuerzel"], exa_version=meta["version"],
                                   hinweis=meta["hinweis"]))
        else:
            warn.append(f"EXA_ZUSATZDATEIEN: Datei fehlt: {datei}")

    for datei in sorted(vorhanden - benutzt):
        print(f"  - nicht verwendet (ältere Version oder ausgeschlossen): {datei}")
    return auswahl


def waehle_pdf(pdf: list[dict], ordner: Path, exa_cids: set[int], warn: list[str]) -> list[Auswahl]:
    auswahl = []
    for r in pdf:
        if r["cid"] in exa_cids:
            continue
        if not r["datei"]:
            warn.append(f"cid {r['cid']} ({r['studiengang']}): keine aktuelle JSON-Extraktion angegeben")
            continue
        pfad = ordner / r["datei"]
        if not pfad.exists():
            warn.append(f"cid {r['cid']}: Datei fehlt: {pfad}")
            continue
        if r["auswahl"] in ("prüfen", "nur Allgemeiner Teil") or "Allgemeiner_Teil" in r["datei"]:
            warn.append(f"cid {r['cid']} ({r['studiengang']}): PDF-Auswahl „{r['auswahl']}“ – {r['hinweis']}")
        auswahl.append(Auswahl(datei=pfad, quelle="pdf", cid=r["cid"], studiengang=r["studiengang"],
                               standort=r["standort"], pdf_auswahl=r["auswahl"], hinweis=r["hinweis"]))
    return auswahl


def markiere_dubletten(auswahl: list[Auswahl]) -> None:
    """Erste Datei je Inhalt bleibt, weitere werden als Dublette markiert (Exa vor PDF)."""
    gesehen_hash: dict[str, Auswahl] = {}
    gesehen_titel: dict[frozenset, Auswahl] = {}
    for a in sorted(auswahl, key=lambda a: (a.quelle != "exa", a.datei.name)):
        original = gesehen_hash.get(a.sha256)
        grund = "byte-identisch"
        if original is None and len(a.titel) >= 3:
            original = gesehen_titel.get(a.titel)
            grund = "identische Modultitel"
        if original is not None:
            a.status = f"Dublette ({grund})"
            a.duplikat_von = original.datei.name
        else:
            a.status = "kopiert"
            gesehen_hash[a.sha256] = a
            if len(a.titel) >= 3:
                gesehen_titel[a.titel] = a


# ---------------------------------------------------------------------------
# Hauptprogramm
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output", dest="ziel", type=Path, default=ZIEL_DEFAULT,
                    help="Zielordner fuer die ausgewaehlten Modulhandbuecher (Default: %(default)s)")
    ap.add_argument("--exa-tabelle", type=Path, default=None,
                    help="Default: neueste Studiengaenge_*_Exa_Zuordnung*.xlsx im Repo-Root")
    ap.add_argument("--pdf-tabelle", type=Path, default=None,
                    help="Default: neueste Studiengaenge_*_json_files_dashboard_databank.xlsx")
    ap.add_argument("--xml2json-dir", dest="xml2json", type=Path, default=ORDNER_XML2JSON,
                    help="Default: %(default)s")
    ap.add_argument("--pdf2json-dir", dest="pdf2json", type=Path, default=ORDNER_PDF2JSON,
                    help="Default: %(default)s")
    ap.add_argument("--titel-feld", default=None,
                    help="JSON-Schlüssel des Modultitels (Default: automatisch erkennen)")
    ap.add_argument("--dubletten-kopieren", action="store_true",
                    help="Inhaltlich identische Dateien trotzdem kopieren")
    ap.add_argument("--dry-run", action="store_true", help="Nur anzeigen, nichts kopieren")
    ap.add_argument("--ueberschreiben", action="store_true",
                    help="Bestehenden Zielordner löschen und neu anlegen")
    args = ap.parse_args()

    exa_tab = args.exa_tabelle or neueste("Studiengaenge_*_Exa_Zuordnung*.xlsx")
    pdf_tab = args.pdf_tabelle or neueste("Studiengaenge_*_json_files_dashboard_databank.xlsx")
    for name, p in (("Exa-Tabelle", exa_tab), ("PDF-Tabelle", pdf_tab)):
        if not p or not p.exists():
            sys.exit(f"{name} nicht gefunden – Pfad per --exa-tabelle/--pdf-tabelle angeben.")
    for p in (args.xml2json, args.pdf2json):
        if not p.is_dir():
            sys.exit(f"Ordner nicht gefunden: {p}")

    ziel = Path(args.ziel)
    if ziel.exists() and any(ziel.iterdir()) and not args.dry_run:
        if not args.ueberschreiben:
            sys.exit(f"Zielordner {ziel} existiert und ist nicht leer (--ueberschreiben zum Ersetzen).")
        shutil.rmtree(ziel)

    print(f"Exa-Tabelle: {exa_tab}\nPDF-Tabelle: {pdf_tab}\n")
    warn: list[str] = []

    print("Exa (XML2JSON):")
    exa_auswahl = waehle_exa(lies_exa(exa_tab), args.xml2json, warn)
    exa_cids = {a.cid for a in exa_auswahl if a.cid is not None}
    exa_cids |= {cid for k, cid in EXA_ZU_CID.items() if k in EXA_AUSSCHLUSS}  # auch dort kein PDF

    pdf = lies_pdf(pdf_tab)
    pdf_cids = {r["cid"] for r in pdf}
    for cid in sorted(exa_cids - pdf_cids):
        warn.append(f"cid {cid} ist über Exa abgedeckt, steht aber nicht im Blatt „Studiengänge“")
    pdf_auswahl = waehle_pdf(pdf, args.pdf2json, exa_cids, warn)

    auswahl = exa_auswahl + pdf_auswahl
    titel_felder = set()
    for a in auswahl:
        a.sha256 = sha256(a.datei)
        a.titel, a.n_module, feld = modultitel(a.datei, args.titel_feld)
        titel_felder.add(feld or "–")
    if args.dubletten_kopieren:
        for a in auswahl:
            a.status = "kopiert"
    else:
        markiere_dubletten(auswahl)

    # Kopieren
    kopiert = [a for a in auswahl if a.status == "kopiert"]
    neuer_text = {a.datei.name: setze_abschluss(a, warn) for a in kopiert}
    if not args.dry_run:
        ziel.mkdir(parents=True, exist_ok=True)
        for a in kopiert:
            if (ziel / a.datei.name).exists():
                sys.exit(f"Namenskollision im Ziel: {a.datei.name}")
            if neuer_text.get(a.datei.name) is None:
                shutil.copy2(a.datei, ziel / a.datei.name)
            else:
                (ziel / a.datei.name).write_text(neuer_text[a.datei.name], encoding="utf-8")
                shutil.copystat(a.datei, ziel / a.datei.name)

    # Manifest
    praefix = ziel.parent / ziel.name
    manifest = Path(f"{praefix}_manifest.csv")
    spalten = ["datei", "status", "duplikat_von", "quelle", "cid", "studiengang", "standort",
               "exa_kuerzel", "exa_version", "pdf_auswahl", "n_module", "n_titel_unique", "sha256", "hinweis",
               "abschluss_alt", "abschluss_neu", "abschluss_status"]
    zeilen = [{
        "datei": a.datei.name, "status": a.status, "duplikat_von": a.duplikat_von, "quelle": a.quelle,
        "cid": a.cid or "", "studiengang": a.studiengang, "standort": a.standort,
        "exa_kuerzel": a.exa_kuerzel, "exa_version": a.exa_version, "pdf_auswahl": a.pdf_auswahl,
        "n_module": a.n_module, "n_titel_unique": len(a.titel), "sha256": a.sha256[:16], "hinweis": a.hinweis,
        "abschluss_alt": a.abschluss_alt, "abschluss_neu": a.abschluss_neu,
        "abschluss_status": a.abschluss_status,
    } for a in sorted(auswahl, key=lambda a: (a.cid or 0, a.quelle, a.datei.name))]

    # Überlappung der Modultitel zwischen kopierten Dateien
    paare = []
    for i, a in enumerate(kopiert):
        for b in kopiert[i + 1:]:
            j = jaccard(a.titel, b.titel)
            if j >= UEBERLAPPUNG_SCHWELLE:
                paare.append({"jaccard": f"{j:.2f}", "gemeinsam": len(a.titel & b.titel),
                              "datei_a": a.datei.name, "cid_a": a.cid or "", "n_a": len(a.titel),
                              "datei_b": b.datei.name, "cid_b": b.cid or "", "n_b": len(b.titel)})
    paare.sort(key=lambda p: -float(p["jaccard"]))
    ueberlappung = Path(f"{praefix}_ueberlappung.csv")

    if not args.dry_run:
        with manifest.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=spalten, delimiter=";")
            w.writeheader()
            w.writerows(zeilen)
        with ueberlappung.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["jaccard", "gemeinsam", "datei_a", "cid_a", "n_a",
                                              "datei_b", "cid_b", "n_b"], delimiter=";")
            w.writeheader()
            w.writerows(paare)

    # Zusammenfassung
    alle_titel = [t for a in kopiert for t in a.titel]
    abgedeckt = {a.cid for a in auswahl if a.cid} | exa_cids
    print(f"\nAusgewählt: {len(auswahl)} Dateien "
          f"({sum(a.quelle == 'exa' for a in auswahl)} Exa, {sum(a.quelle == 'pdf' for a in auswahl)} PDF)")
    print(f"Kopiert:    {len(kopiert)}   Dubletten übersprungen: {len(auswahl) - len(kopiert)}")
    for a in auswahl:
        if a.status.startswith("Dublette"):
            print(f"  = {a.datei.name}\n      ≙ {a.duplikat_von} [{a.status}]")
    print(f"cids abgedeckt: {len(abgedeckt & pdf_cids)}/{len(pdf_cids)} der PDF-Tabelle"
          + (f", fehlend: {sorted(pdf_cids - abgedeckt)}" if pdf_cids - abgedeckt else ""))
    ersetzt = [a for a in kopiert if a.abschluss_neu]
    print(f"Abschluss ersetzt: {len(ersetzt)}/{sum(a.quelle == 'exa' for a in kopiert)} Exa-Dateien "
          f"({', '.join(sorted({f'{a.abschluss_alt} -> {a.abschluss_neu}' for a in ersetzt}))})")
    print(f"Modultitel-Feld: {', '.join(sorted(titel_felder))}")
    if alle_titel:
        print(f"Module in kopierten Dateien: {len(alle_titel)}, davon eindeutige Titel: {len(set(alle_titel))} "
              f"({1 - len(set(alle_titel)) / len(alle_titel):.0%} Mehrfachvorkommen)")
    print(f"Dateipaare mit Überlappung ≥ {UEBERLAPPUNG_SCHWELLE:.0%}: {len(paare)}")
    for p in paare[:15]:
        print(f"  {p['jaccard']}  {p['datei_a']}\n        {p['datei_b']}")
    if warn:
        print("\nHinweise / bitte prüfen:")
        for w_ in warn:
            print(f"  ! {w_}")
    if args.dry_run:
        print("\n(dry-run: nichts kopiert, keine Berichte geschrieben)")
    else:
        print(f"\nZiel: {ziel}/\nManifest: {manifest}\nÜberlappung: {ueberlappung}")


if __name__ == "__main__":
    main()