"""
Eindeutige Module (Bewertungseinheiten) und ihre Verwendungen in den Modulhandbüchern.

Hilfsmodul für 01_preprocess.py, 03_postprocess.py, 04_dashboard.py und _reliabilitaet.py;
als Skript aufgerufen bildet es den Index für eine Modulauswahl und gibt Kennzahlen aus.

Grundgedanke (Konzept: claude/konzept_modul_deduplizierung.md im Projekt):

- Die Bewertungsprompts stützen sich ausschließlich auf Modulbezeichnung, Inhalte und
  Qualifikationsziele. Module mit gleichem Text erhalten deshalb dieselbe Bewertung und
  werden nur einmal bewertet. Die Bewertungseinheit ist das inhaltsgleiche Modul,
  gekennzeichnet durch `inhalt_id` = "m_" + 12 Hex-Zeichen SHA-256 über die normalisierten
  Felder (siehe normalisiere()). Die Kennung ändert sich genau dann, wenn sich der
  bewertungsrelevante Text ändert.
- Eine Verwendung ist ein Modul an einer Position eines Modulhandbuchs (`mhb_datei`, der
  Dateistamm, an der FH SWF `cid_<cid>_<mhb_id>`). Studiengang, Semester, Pflicht/Wahlpflicht,
  Modulgruppe, Modulnummer und Personen gehören zur Verwendung, nicht zur Bewertung.
- Ein Dokument (`mhb_id`, z.B. `doc_d05` oder `his_8016`) kann mehreren Studiengängen
  zugeordnet sein (geteiltes Modulhandbuch). Mit aliase=True wird es nur einmal
  ausgewertet: Alle Dateien mit derselben `mhb_id` verwenden die Module der alphanumerisch
  ersten Datei (Dokument-Alias). So fällt das Rauschen getrennter PDF-Extraktionen
  desselben Dokuments weg.
- Varianten fassen ähnliche, nicht gleiche Einheiten zusammen (gleiche studiengangsübergreifende
  Modulnummer, oder gleicher Titel und Textähnlichkeit ab VARIANTEN_SCHWELLE). Sie dienen nur der
  Anzeige; eine Bewertung wird nie über eine Variante übertragen.

Hochschulspezifisch und deshalb im Hochschulprofil (hochschulprofil.toml, siehe _konfiguration.py):
wie sich Studiengang und Dokument aus dem Dateinamen ergeben ([dateinamen] studiengang, dokument),
welche Dokumente strukturiert vorliegen (strukturiert; Spalte `quelle` "his", sonst "pdf") und welche
Modulnummern studiengangsübergreifend gelten ([module] modulnummer_global). Ohne diese Angaben ist jede
Datei ein eigenes Dokument, und Varianten ergeben sich nur über Titel und Text.

Kanonisch ist die Tabelle der Verwendungen (eine Zeile je Modul und Modulhandbuch). Beide
Sichtweisen (Modul -> Modulhandbücher, Modulhandbuch -> Module) sind Gruppierungen davon.

Aufruf:
  python scripts/_modulindex.py [-i modules/selection] [-o <Ordner>] [--ohne-aliase]

Benötigt nur die Python-Standardbibliothek.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import os
import re
import unicodedata
from collections import Counter, defaultdict

import _konfiguration as konf
from _common import REPO_ROOT, collect_input_paths, long_path

# 19.11.26: (Claude) v0.1 - Erste Fassung (Inhaltskennung, Verwendungen, Dokument-Aliase, Varianten)
# 11.12.26: (Claude) v0.2 - Dateinamen, strukturierte Quellen und studiengangsübergreifende Modulnummern aus
#           dem Hochschulprofil statt fest für die FH SWF (DATEINAME, MODULNUMMER_GLOBAL entfallen)

# ============================================================
# EINSTELLUNGEN
# ============================================================

NORM_VERSION = 1                     # bei Änderung der Normalisierung erhöhen: alle inhalt_id ändern sich
INHALT_FELDER = ("modulbezeichnung", "inhalte", "qualifikationsziele")  # bewertungsrelevant laut Prompts
NUTZLAST_FELDER = INHALT_FELDER      # Whitelist der Felder, die ans LLM gehen (plus modul_id)
VARIANTEN_SCHWELLE = 0.8             # Ähnlichkeit (Wortebene) für Varianten bei gleichem Titel
# Studiengangsübergreifende Modulnummern und Aufbau der Dateinamen: Hochschulprofil (siehe oben)
INDEX_ORDNER = "_modulindex"         # Unterordner (Metadaten, beginnt mit "_")

VERWENDUNG_SPALTEN = ["inhalt_id", "mhb_datei", "cid", "mhb_id", "position", "modulbezeichnung",
                      "modulnummer", "his_unit_id", "ist_pflichtmodul", "empfohlenes_semester",
                      "studiensemester", "modulgruppe", "credits", "quelle", "dokument_quelle", "variante"]


# ============================================================
# INHALTSKENNUNG
# ============================================================

def als_text(wert) -> str:
    """Feldwert als Text: None -> "", Listen zeilenweise, alles andere über str()."""
    if wert is None:
        return ""
    if isinstance(wert, (list, tuple)):
        return "\n".join(als_text(w) for w in wert)
    return str(wert)


def normalisiere(wert) -> str:
    """
    Normalisiert einen Text für den Vergleich: Unicode NFKC, weiche Trennzeichen und
    Nullbreitenzeichen entfernen, Silbentrennung am Zeilenende auflösen, Kleinschreibung,
    Satz- und Sonderzeichen sowie Leerraum vereinheitlichen. Wörter und Zahlen bleiben
    unverändert; zwei Texte gelten nur dann als gleich, wenn sie sich ausschließlich in
    Formatierung, Groß- und Kleinschreibung oder Zeichensetzung unterscheiden.
    """
    t = unicodedata.normalize("NFKC", als_text(wert))
    t = t.replace("­", "").replace("​", "").replace("﻿", "")
    t = re.sub(r"(\w)-[ \t]*\r?\n[ \t]*(\w)", r"\1\2", t)
    t = t.casefold()
    t = re.sub(r"[\W_]+", " ", t)
    return " ".join(t.split())


def inhalt_id(modul: dict) -> str:
    """Kennung der Bewertungseinheit: "m_" + 12 Hex-Zeichen SHA-256 über INHALT_FELDER (normalisiert)."""
    teile = [normalisiere(modul.get(f)) for f in INHALT_FELDER]
    return "m_" + hashlib.sha256("\x1f".join(teile).encode("utf-8")).hexdigest()[:12]


def ohne_beschreibung(modul: dict) -> bool:
    """Weder Inhalte noch Qualifikationsziele: nicht bewertbar, wird nicht ans LLM gesendet."""
    return not normalisiere(modul.get("inhalte")) and not normalisiere(modul.get("qualifikationsziele"))


def nutzlast(modul: dict, kennung: str) -> dict:
    """Eingabe eines Moduls für das LLM (Whitelist): modul_id und die bewertungsrelevanten Felder."""
    return {"modul_id": kennung, **{f: modul.get(f) for f in NUTZLAST_FELDER}}


def zerlege_dateiname(stamm: str):
    """
    Dateistamm -> (Kennung des Studiengangs oder None, Kennung des Dokuments) nach [dateinamen] im
    Hochschulprofil; ohne Dokumentkennung ist der Stamm selbst das Dokument.
    FH SWF: 'cid_1420_doc_d05' -> ('1420', 'doc_d05'); 'ba_info' -> (None, 'ba_info').
    """
    studiengang, dokument = konf.zerlege_dateiname(stamm)
    return studiengang, (dokument if dokument is not None else stamm)


def _hat_dokumentkennung(stamm: str) -> bool:
    return konf.zerlege_dateiname(stamm)[1] is not None


def _token_aehnlichkeit(a: str, b: str) -> float:
    """Ähnlichkeit zweier normalisierter Texte auf Wortebene (difflib, deterministisch, 0..1)."""
    wa, wb = a.split(), b.split()
    if not wa and not wb:
        return 1.0
    return difflib.SequenceMatcher(None, wa, wb, autojunk=False).ratio()


# ============================================================
# AUSWAHL EINLESEN
# ============================================================

def lade_modullisten(input_paths) -> tuple[list[dict], list[str]]:
    """
    Liest Modullisten (*.json mit Schlüssel "modules") aus Dateien und/oder Ordnern.
    Rückgabe: (dateien, meldungen); dateien nach Dateistamm sortiert, je Eintrag
    {"fp", "stamm", "daten"}. Nicht lesbare oder fremde Dateien werden gemeldet und übersprungen.
    """
    dateien, meldungen, gesehen = [], [], set()
    for fp in collect_input_paths(input_paths, pattern="*.json"):
        stamm = os.path.splitext(os.path.basename(fp))[0]
        try:
            daten = json.loads(long_path(fp).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            meldungen.append(f"{fp}: nicht lesbar ({exc}), übersprungen")
            continue
        if not isinstance(daten, dict) or not isinstance(daten.get("modules"), list):
            meldungen.append(f"{fp}: keine Modulliste (Schlüssel 'modules' fehlt), übersprungen")
            continue
        if stamm in gesehen:
            meldungen.append(f"{fp}: Dateiname '{stamm}' mehrfach in der Eingabe, übersprungen")
            continue
        gesehen.add(stamm)
        dateien.append({"fp": str(fp), "stamm": stamm, "daten": daten})
    dateien.sort(key=lambda d: d["stamm"])
    return dateien, meldungen


def dokument_aliase(dateien: list[dict]) -> tuple[dict, list[str]]:
    """
    Dateien mit derselben mhb_id (gleiches Dokument, mehreren Studiengängen zugeordnet):
    {stamm: stamm_der_quelle} für alle außer der alphanumerisch ersten Datei je Dokument.
    Prüft dabei gegen studiengang_meta.geteiltes_modulhandbuch_mit.
    """
    je_dokument = defaultdict(list)
    for d in dateien:
        if _hat_dokumentkennung(d["stamm"]):
            je_dokument[zerlege_dateiname(d["stamm"])[1]].append(d)

    aliase, meldungen = {}, []
    for mhb_id, gruppe in sorted(je_dokument.items()):
        if len(gruppe) < 2:
            continue
        gruppe = sorted(gruppe, key=lambda d: d["stamm"])
        quelle = gruppe[0]
        n_quelle = len(quelle["daten"]["modules"])
        for d in gruppe[1:]:
            aliase[d["stamm"]] = quelle["stamm"]
            n = len(d["daten"]["modules"])
            if n != n_quelle:
                meldungen.append(f"{d['stamm']}: {n} Module, Quelle {quelle['stamm']} hat {n_quelle}; "
                                 "verwendet werden die Module der Quelle")
        cids = {zerlege_dateiname(d["stamm"])[0] for d in gruppe}
        if None in cids:      # ohne Studiengangskennung im Dateinamen keine Prüfung gegen studiengang_meta
            continue
        for d in gruppe:
            meta = d["daten"].get("studiengang_meta") or {}
            geteilt = set(str(c) for c in (meta.get("geteiltes_modulhandbuch_mit") or []))
            erwartet = cids - {zerlege_dateiname(d["stamm"])[0]}
            if meta and geteilt != erwartet:
                meldungen.append(f"{d['stamm']}: geteiltes_modulhandbuch_mit {sorted(geteilt)} passt nicht "
                                 f"zu den Dateien mit {mhb_id} (CID {sorted(erwartet)})")
    return aliase, meldungen


def module_der_datei(datei: dict, dateien_nach_stamm: dict, aliase: dict) -> list:
    """Module einer Datei; bei einem Dokument-Alias die Module der Quelldatei."""
    quelle = aliase.get(datei["stamm"])
    if quelle:
        return dateien_nach_stamm[quelle]["daten"]["modules"]
    return datei["daten"]["modules"]


# ============================================================
# INDEX BILDEN
# ============================================================

class _UnionFind:
    def __init__(self):
        self.eltern = {}

    def finde(self, x):
        self.eltern.setdefault(x, x)
        while self.eltern[x] != x:
            self.eltern[x] = self.eltern[self.eltern[x]]
            x = self.eltern[x]
        return x

    def vereinige(self, a, b):
        ra, rb = self.finde(a), self.finde(b)
        if ra != rb:
            self.eltern[max(ra, rb)] = min(ra, rb)


def _varianten(module: dict, verwendungen: list) -> dict:
    """
    Variantengruppen über Einheiten mit gleicher studiengangsübergreifender Modulnummer oder gleichem
    normalisiertem Titel und Textähnlichkeit ab VARIANTEN_SCHWELLE.
    Rückgabe: {inhalt_id: variante} nur für Einheiten in Gruppen mit mindestens zwei Einheiten.
    """
    uf = _UnionFind()
    je_nummer = defaultdict(set)
    nummer_global = konf.hochschulprofil()["modulnummer_global"]
    for v in verwendungen:
        nummer = str(v.get("modulnummer") or "").strip()
        if nummer_global is not None and v["quelle"] == "his" and nummer_global.search(nummer):
            je_nummer[nummer].add(v["inhalt_id"])
    for ids in je_nummer.values():
        ids = sorted(ids)
        for x in ids[1:]:
            uf.vereinige(ids[0], x)

    je_titel = defaultdict(list)
    for kennung, m in module.items():
        if not m["ohne_beschreibung"]:
            je_titel[normalisiere(m["modulbezeichnung"])].append(kennung)
    for ids in je_titel.values():
        if len(ids) < 2:
            continue
        texte = {k: normalisiere(als_text(module[k]["inhalte"]) + "\n" + als_text(module[k]["qualifikationsziele"]))
                 for k in ids}
        ids = sorted(ids)
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if uf.finde(a) != uf.finde(b) and _token_aehnlichkeit(texte[a], texte[b]) >= VARIANTEN_SCHWELLE:
                    uf.vereinige(a, b)

    gruppen = defaultdict(list)
    for kennung in module:
        gruppen[uf.finde(kennung)].append(kennung)
    zuordnung = {}
    for wurzel, mitglieder in gruppen.items():
        if len(mitglieder) > 1:
            for k in mitglieder:
                zuordnung[k] = "v_" + min(mitglieder)[2:]
    return zuordnung


def baue_index(dateien: list[dict], aliase: dict | None = None) -> dict:
    """
    Bildet den Modulindex für die eingelesenen Modullisten (siehe lade_modullisten()).

    aliase: Ergebnis von dokument_aliase() oder None (jede Datei mit ihren eigenen Modulen).
    Rückgabe (dict):
      module        {inhalt_id: {modulbezeichnung, inhalte, qualifikationsziele, quelle,
                                 repraesentant, ohne_beschreibung, mhb_dateien, cids,
                                 modulnummern, n_verwendungen, variante}}
      verwendungen  [Zeilen mit VERWENDUNG_SPALTEN], in Datei- und Positionsreihenfolge
      je_datei      {mhb_datei: [inhalt_id je Position]}
      dateien       {mhb_datei: {cid, mhb_id, dokument_quelle, anzahl_module}}
      reihenfolge   [inhalt_id] in Reihenfolge des ersten Vorkommens
    """
    aliase = aliase or {}
    nach_stamm = {d["stamm"]: d for d in dateien}
    module, verwendungen, je_datei, info, reihenfolge = {}, [], {}, {}, []

    for d in dateien:
        stamm = d["stamm"]
        cid, mhb_id = zerlege_dateiname(stamm)
        quelle_datei = aliase.get(stamm)
        liste = module_der_datei(d, nach_stamm, aliase)
        herkunft = "his" if konf.ist_strukturiert(mhb_id) else "pdf"   # "his": strukturierte Quelle
        info[stamm] = {"cid": cid, "mhb_id": mhb_id, "dokument_quelle": quelle_datei, "anzahl_module": len(liste)}
        ids = []
        for pos, m in enumerate(liste, start=1):
            if not isinstance(m, dict):
                ids.append(None)
                continue
            kennung = inhalt_id(m)
            ids.append(kennung)
            eintrag = module.get(kennung)
            if eintrag is None:
                eintrag = module[kennung] = {
                    "modulbezeichnung": m.get("modulbezeichnung"), "inhalte": m.get("inhalte"),
                    "qualifikationsziele": m.get("qualifikationsziele"), "quelle": herkunft,
                    "repraesentant": f"{quelle_datei or stamm}#{pos}", "ohne_beschreibung": ohne_beschreibung(m),
                    "mhb_dateien": [], "cids": [], "modulnummern": [], "n_verwendungen": 0, "variante": None,
                }
                reihenfolge.append(kennung)
            elif eintrag["quelle"] == "pdf" and herkunft == "his":
                # HIS-Text als Repräsentant bevorzugen (keine OCR/Extraktion)
                eintrag.update({"modulbezeichnung": m.get("modulbezeichnung"), "inhalte": m.get("inhalte"),
                                "qualifikationsziele": m.get("qualifikationsziele"), "quelle": "his",
                                "repraesentant": f"{quelle_datei or stamm}#{pos}"})
            eintrag["n_verwendungen"] += 1
            if stamm not in eintrag["mhb_dateien"]:
                eintrag["mhb_dateien"].append(stamm)
            if cid and cid not in eintrag["cids"]:
                eintrag["cids"].append(cid)
            nummer = m.get("modulnummer")
            if nummer and str(nummer) not in eintrag["modulnummern"]:
                eintrag["modulnummern"].append(str(nummer))
            verwendungen.append({
                "inhalt_id": kennung, "mhb_datei": stamm, "cid": cid, "mhb_id": mhb_id, "position": pos,
                "modulbezeichnung": m.get("modulbezeichnung"), "modulnummer": nummer,
                "his_unit_id": m.get("his_unit_id"), "ist_pflichtmodul": m.get("ist_pflichtmodul"),
                "empfohlenes_semester": m.get("empfohlenes_semester"), "studiensemester": m.get("studiensemester"),
                "modulgruppe": m.get("modulgruppe"), "credits": m.get("credits"), "quelle": herkunft,
                "dokument_quelle": quelle_datei, "variante": None,
            })
        je_datei[stamm] = ids

    varianten = _varianten(module, verwendungen)
    for kennung, variante in varianten.items():
        module[kennung]["variante"] = variante
    for v in verwendungen:
        v["variante"] = varianten.get(v["inhalt_id"])

    return {"module": module, "verwendungen": verwendungen, "je_datei": je_datei, "dateien": info,
            "reihenfolge": reihenfolge, "aliase": dict(aliase)}


def kennzahlen(index: dict, n_dateien_eingabe: int | None = None) -> dict:
    """Kennzahlen des Index (für Konsole und index_info.json)."""
    module = index["module"]
    n_verw = len(index["verwendungen"])
    n_ohne = sum(1 for m in module.values() if m["ohne_beschreibung"])
    mehrfach = Counter(m["n_verwendungen"] for m in module.values())
    n_dateien = Counter(len(m["mhb_dateien"]) for m in module.values())
    gruppen = Counter(m["variante"] for m in module.values() if m["variante"])
    zeichen_alle = sum(len(als_text(v_m.get("inhalte")) + als_text(v_m.get("qualifikationsziele")))
                       for v_m in _alle_module_der_verwendungen(index))
    zeichen_einheiten = sum(len(als_text(m["inhalte"]) + als_text(m["qualifikationsziele"])) for m in module.values())
    return {
        "norm_version": NORM_VERSION,
        "modulhandbuecher": len(index["dateien"]) if n_dateien_eingabe is None else n_dateien_eingabe,
        "dokument_aliase": len(index["aliase"]),
        "verwendungen": n_verw,
        "einheiten": len(module),
        "einheiten_ohne_beschreibung": n_ohne,
        "einheiten_zu_bewerten": len(module) - n_ohne,
        "einsparung_einheiten": round(1 - len(module) / n_verw, 4) if n_verw else 0.0,
        "einsparung_zeichen": round(1 - zeichen_einheiten / zeichen_alle, 4) if zeichen_alle else 0.0,
        "einheiten_nach_zahl_der_modulhandbuecher": dict(sorted(n_dateien.items())),
        "einheiten_nach_zahl_der_verwendungen": dict(sorted(mehrfach.items())),
        "variantengruppen": len(gruppen),
        "einheiten_in_variantengruppen": sum(gruppen.values()),
    }


def _alle_module_der_verwendungen(index: dict):
    module = index["module"]
    for v in index["verwendungen"]:
        yield module[v["inhalt_id"]]


def schreibe_index(index: dict, ordner, zusatz: dict | None = None) -> str:
    """Schreibt module.json, verwendungen.csv (Semikolon, UTF-8 mit BOM) und index_info.json nach ordner."""
    os.makedirs(long_path(ordner), exist_ok=True)
    with open(long_path(os.path.join(ordner, "module.json")), "w", encoding="utf-8") as f:
        json.dump(index["module"], f, ensure_ascii=False, indent=2)
    with open(long_path(os.path.join(ordner, "verwendungen.csv")), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=VERWENDUNG_SPALTEN, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for zeile in index["verwendungen"]:
            w.writerow({k: ("" if zeile.get(k) is None else zeile.get(k)) for k in VERWENDUNG_SPALTEN})
    info = {"kennzahlen": kennzahlen(index), "dateien": index["dateien"], "aliase": index["aliase"]}
    if zusatz:
        info.update(zusatz)
    with open(long_path(os.path.join(ordner, "index_info.json")), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    return str(ordner)


def kennzahlen_text(k: dict) -> str:
    """Kennzahlen als lesbarer Text für die Konsole."""
    zeilen = [
        f"Modulhandbücher:              {k['modulhandbuecher']} (davon Dokument-Aliase: {k['dokument_aliase']})",
        f"Verwendungen (Modulvorkommen): {k['verwendungen']}",
        f"Bewertungseinheiten:          {k['einheiten']} (ohne Beschreibung: {k['einheiten_ohne_beschreibung']}, "
        f"zu bewerten: {k['einheiten_zu_bewerten']})",
        f"Einsparung:                   {k['einsparung_einheiten']:.1%} der Einheiten, "
        f"{k['einsparung_zeichen']:.1%} der Zeichen (Inhalte + Qualifikationsziele)",
        f"Varianten:                    {k['variantengruppen']} Gruppen mit {k['einheiten_in_variantengruppen']} Einheiten",
        "Einheiten nach Zahl der Modulhandbücher: " +
        ", ".join(f"{n}: {a}" for n, a in k["einheiten_nach_zahl_der_modulhandbuecher"].items()),
    ]
    return "\n".join(zeilen)


# ============================================================
# AUFRUF ALS SKRIPT
# ============================================================

def _parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-i", "--input", dest="input_paths", nargs="+",
                        default=[REPO_ROOT / "modules" / "selection"],
                        help="Modullisten (Dateien und/oder Ordner), Standard: modules/selection/")
    parser.add_argument("-o", "--output", help="Ordner für module.json, verwendungen.csv, index_info.json "
                                               "(ohne Angabe nur Kennzahlen)")
    parser.add_argument("--ohne-aliase", action="store_true",
                        help="Geteilte Modulhandbücher nicht zusammenfassen (jede Datei mit eigenen Modulen)")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    dateien, meldungen = lade_modullisten(args.input_paths)
    aliase, alias_meldungen = ({}, []) if args.ohne_aliase else dokument_aliase(dateien)
    index = baue_index(dateien, aliase)
    print(kennzahlen_text(kennzahlen(index)))
    for stamm, quelle in sorted(index["aliase"].items()):
        print(f"Dokument-Alias: {stamm} -> Module aus {quelle}")
    for text in meldungen + alias_meldungen:
        print(f"WARNUNG: {text}")
    if args.output:
        schreibe_index(index, args.output)
        print(f"Index geschrieben nach: {args.output}")
