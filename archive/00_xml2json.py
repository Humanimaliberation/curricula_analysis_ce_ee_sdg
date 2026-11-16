#!/usr/bin/env python3
"""Extrahiert Modulhandbuch-XML (XSL-FO aus HISinOne) in das modulliste.json-Format.

Aufruf:
    python3 scripts/00_xml2json.py [-i EINGABEDATEI_ODER_ORDNER [...]] [-o AUSGABEDATEI_ODER_ORDNER]

Ohne Argumente werden alle XML-Dateien aus modules/xml/ verarbeitet und nach
modules/xml2json/<xml-name>-modulliste.json geschrieben. -o auf eine Datei
(Endung .json) ist nur bei einer einzelnen Eingabedatei erlaubt. -i akzeptiert
auch mehrere Dateien/Ordner gemischt (siehe --help).

Die Studiengangs-Metadaten vom Deckblatt (studiengang, abschluss, po_version, stand,
fachbereich) stehen auf oberster Ebene der JSON-Datei; "fachbereich" zusätzlich je Modul.

Aufbau der XML: Jedes Modul besteht aus mehreren fo:table, deren Zeilen
(fo:table-row) abwechselnd Label-Zellen (background-color #cccccc) und
Wert-Zellen enthalten. Ein Modul beginnt mit dem Label "Modultitel".
"""
import argparse
import json
import re
import sys
from pathlib import Path

from lxml import etree

from _common import REPO_ROOT, collect_input_paths

FO = "http://www.w3.org/1999/XSL/Format"
NS = {"fo": FO}
LABEL_BG = "#cccccc"

TITLE_RE = re.compile(
    r"^(Prof\.|Professor(?:in)?|Dr\.|Dipl\.[\w.\-]*|M\.\s?(?:Sc|A|Eng)\.|B\.\s?(?:Sc|A|Eng)\.|"
    r"MBA|PD|Ing\.|LL\.M\.|Apl\.|Master|Bachelor|of|Science|Arts|Engineering|\((?:M|B)\.[\w.]+\))$",
    re.I,
)


def load_xml(path):
    """XML laden; ungültige Zeichenreferenzen (z. B. Surrogate &#56256;) entfernen."""
    s = Path(path).read_text(encoding="utf-8")

    def fix(m):
        g = m.group(1)
        n = int(g[1:], 16) if g[0] in "xX" else int(g)
        ok = n in (9, 10, 13) or 0x20 <= n <= 0xD7FF or 0xE000 <= n <= 0xFFFD or 0x10000 <= n <= 0x10FFFF
        return m.group(0) if ok else ""

    s = re.sub(r"&#([xX][0-9a-fA-F]+|\d+);", fix, s)
    return etree.fromstring(s.encode("utf-8"), etree.XMLParser(huge_tree=True))


def clean(s):
    return re.sub(r"[ \t\u00a0]+", " ", s).strip()


def block_lines(el):
    """Text eines Elements als Liste von Absätzen (Listeneinträge mit Aufzählungszeichen)."""
    lines = []

    def walk(e):
        tag = etree.QName(e).localname if isinstance(e.tag, str) else None
        if tag == "list-item":
            label = clean("".join(e.find("fo:list-item-label", NS).itertext()))
            body = clean(" ".join("".join(e.find("fo:list-item-body", NS).itertext()).split()))
            lines.append((label + " " + body).strip())
            return
        has_block_child = any(
            isinstance(c.tag, str) and etree.QName(c).localname in ("block", "list-block", "list-item")
            for c in e
        )
        if tag == "block" and not has_block_child:
            # Zeilenumbrüche (CR/LF aus <wrapper/>-Trennern) trennen Einträge
            for part in re.split(r"[\r\n]+", "".join(e.itertext())):
                part = clean(part)
                if part:
                    lines.append(part)
            return
        if tag == "block" and e.text and clean(e.text):
            lines.append(clean(e.text))
        for c in e:
            if isinstance(c.tag, str):
                walk(c)
            if c.tail and clean(c.tail):
                lines.append(clean(c.tail))

    walk(el)
    return lines


def is_label(cell):
    return cell.get("background-color") == LABEL_BG


def parse_modules(root):
    """Liefert je Modul ein dict: Label -> Liste von Wertzeilen (je Zeile Liste von Zellen-Absätzen)."""
    modules, cur, label = [], None, None
    for row in root.xpath("//fo:table-row", namespaces=NS):
        cells = row.xpath("./fo:table-cell", namespaces=NS)
        if not cells:
            continue
        first = clean(" ".join(block_lines(cells[0])))
        if is_label(cells[0]):
            if first == "Modultitel":
                cur = {}
                modules.append(cur)
                continue
            if cur is None:
                continue
            label = first
            vals = [block_lines(c) for c in cells[1:] if not is_label(c)]
            cur.setdefault(label, [])
            if vals:
                cur[label].append(vals)
        elif cur is not None:
            vals = [block_lines(c) for c in cells]
            if "Modultitel" not in cur:
                # Datenzeile zu Modultitel | Modulnummer
                cur["Modultitel"] = [vals[:1]]
                cur["Modulnummer"] = [vals[1:2]]
                label = None
            elif label:
                cur[label].append(vals)
    return modules


def text_of(mod, label, sep="\n"):
    """Alle Werte eines Labels als ein String, None falls leer."""
    parts = []
    for row in mod.get(label, []):
        for cell in row:
            parts.extend(cell)
    s = sep.join(p for p in parts if p)
    return s or None


def num(s):
    if s is None:
        return None
    m = re.search(r"\d+(?:[.,]\d+)?", s)
    if not m:
        return None
    v = float(m.group(0).replace(",", "."))
    return int(v) if v == int(v) else v


def person(name):
    name = clean(name)
    toks = name.split()
    i = 0
    while i < len(toks) and TITLE_RE.match(toks[i]):
        i += 1
    return {"full_name": " ".join(toks[i:]) or None, "title": " ".join(toks[:i]) or None}


def persons(mod, label):
    lines = []
    for row in mod.get(label, []):
        for cell in row:
            lines.extend(cell)
    return [person(l) for l in lines if l]


def literature(mod):
    out = []
    for row in mod.get("Literatur", []):
        for cell in row:
            for l in cell:
                l = re.sub(r"^[•·\-–*]\s*", "", l).strip()
                if l:
                    out.append(l)
    return out


def cover_info(root):
    seq = root.xpath("//fo:page-sequence[1]", namespaces=NS)[0]
    txt = " ".join(" ".join(seq.itertext()).split())
    m = re.search(r"Modulhandbuch (.+?) Prüfungsordnungsversion (\d{4})", txt)
    studiengang = m.group(1).strip() if m else None
    fb = re.search(r"Fachbereich (.+)$", txt)
    stand = re.search(r"Stand:\s*(\d{1,2}\.\d{1,2}\.\d{4})", txt)
    ab = re.match(r"(Bachelor|Master)\b", studiengang or "")
    return {
        "studiengang": studiengang,
        "abschluss": ab.group(1) if ab else None,
        "po_version": m.group(2) if m else None,
        "fachbereich": fb.group(1).strip() if fb else None,
        "stand": stand.group(1) if stand else None,
    }


def convert_module(mod, cover):
    sws = num(text_of(mod, "Semesterwochenstunden (in SWS)"))
    kz = num(text_of(mod, "Kontaktzeit (in h)"))
    kontaktzeit = None
    if kz is not None:
        kontaktzeit = f"{sws} SWS / {kz} h" if sws is not None else f"{kz} h"
    ss = num(text_of(mod, "Selbststudium (in h)"))
    formal = text_of(mod, "Formale Teilnahmevoraussetzungen", " ")
    inhaltl = text_of(mod, "Inhaltliche Teilnahmevoraussetzungen", " ")
    besondere = "; ".join(
        f"{k}: {v}" for k, v in (("Formal", formal), ("Inhaltlich", inhaltl)) if v
    ) or None
    lv = text_of(mod, "Zugehörige Lehrveranstaltungen", " ")
    lehr = text_of(mod, "Lehr- und Lernformen", " ")
    modulart = text_of(mod, "Modulart")
    return {
        "modulbezeichnung": text_of(mod, "Modultitel", " "),
        "seite": None,  # Seitenzahl existiert in der FO-XML nur als Referenz im Inhaltsverzeichnis
        "modulverantwortung": (persons(mod, "Modulverantwortung") or [None])[0],
        "lehrende": persons(mod, "Lehrende*r"),
        "workload_stunden": num(text_of(mod, "Workload (in h)")),
        "credits": num(text_of(mod, "Credits (ECTS)")),
        "studiensemester": text_of(mod, "Vorgeschlagenes Fachsemester", " "),
        "dauer": text_of(mod, "Dauer des Moduls", " "),
        "haeufigkeit_angebot": text_of(mod, "Häufigkeit des Angebots", " "),
        "kontaktzeit": kontaktzeit,
        "selbststudium": f"{ss} h" if ss is not None else None,
        "lehrformen": None,  # in der XML nicht separat vorhanden
        "lehr_und_lernform": lehr,
        "qualifikationsziele": text_of(mod, "Lernergebnisse (Learning Outcomes) / Kompetenzen"),
        "inhalte": text_of(mod, "Inhalte"),
        "fachbereich": cover["fachbereich"],
        "verwendung_andere_studiengaenge": text_of(mod, "Verwendung des Moduls", " "),
        "besondere_teilnahmevoraussetzungen": besondere,
        "pruefungsvoraussetzungen": text_of(mod, "Prüfungsvorleistung", " "),
        "pruefungsformen": text_of(mod, "Prüfungsform", " "),
        "voraussetzungen_credits": text_of(mod, "Voraussetzungen für die Vergabe von Credits (ECTS)", " "),
        "stellenwert_note": text_of(mod, "Stellenwert der Note für die Endnote", " "),
        "lehr_und_lernformen": lehr,
        "ist_pflichtmodul": None if modulart is None else modulart.strip().lower() == "pflichtfach",
        "vertiefungen": None,
        "literatur": literature(mod),
        "sonstige_informationen": text_of(mod, "Sonstige Informationen"),
        "studiengang": cover["studiengang"],
        # Zusatzfelder, die nur in der XML vorhanden sind
        "modulnummer": text_of(mod, "Modulnummer", " "),
        "modulart": modulart,
        "zuordnung_studiengang": text_of(mod, "Zuordnung zum Studiengang", " "),
        "lehrveranstaltungen": lv,
        "sws": sws,
        "gruppengroesse": text_of(mod, "Gruppengröße", " "),
        "nachhaltigkeit_sdg": text_of(mod, "Nachhaltigkeitskompetenzen und SDG-Bezug"),
    }


def convert(path):
    root = load_xml(path)
    cover = cover_info(root)
    mods = [convert_module(m, cover) for m in parse_modules(root)]
    return {
        "studiengang": cover["studiengang"],
        "abschluss": cover["abschluss"],
        "po_version": cover["po_version"],
        "stand": cover["stand"],
        "fachbereich": cover["fachbereich"],
        "modules": mods,
        "modules_not_found": [],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-i", "--input", dest="input_paths", type=Path, nargs="+",
                     default=[REPO_ROOT / "modules" / "xml"],
                     help="XML-Datei(en) und/oder Ordner mit XML-Dateien (Default: %(default)s)")
    ap.add_argument("-o", "--output", dest="out_path", type=Path,
                     default=REPO_ROOT / "modules" / "xml2json",
                     help="Ziel-JSON-Datei (nur bei einer einzelnen Eingabedatei, Endung .json) "
                          "oder Zielordner (Default: %(default)s)")
    args = ap.parse_args()

    try:
        files = collect_input_paths(args.input_paths, pattern="*.xml")
    except FileNotFoundError as exc:
        ap.error(str(exc))

    # .json-Endung bei --output meint eine einzelne Zieldatei, sonst gilt --output als Ordner
    out_is_file = args.out_path.suffix.lower() == ".json"
    if out_is_file and len(files) != 1:
        ap.error("--output kann nur bei einer einzelnen Eingabedatei auf eine Datei zeigen")

    if out_is_file:
        args.out_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        args.out_path.mkdir(parents=True, exist_ok=True)

    for f in files:
        data = convert(f)
        target = args.out_path if out_is_file else args.out_path / f"{f.stem}-modulliste.json"
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{f.name}: {len(data['modules'])} Module -> {target}", file=sys.stderr)


if __name__ == "__main__":
    main()
