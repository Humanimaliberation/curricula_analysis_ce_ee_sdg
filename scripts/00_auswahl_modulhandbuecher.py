#!/usr/bin/env python3
"""
Selects the *current* module handbook per study programme from `studiengaenge.db`
and enriches the corresponding `*-modulliste.json` with programme-level metadata
(block `studiengang_meta`). Module data is not touched.

Selection rule (taken from the DB, no heuristics):
    modulhandbuch.is_default = 1  AND  studiengang.is_expired = 0

Metadata and sources
--------------------
fachbereich   derived from FH SWF URL path segments (fb_eet, fbiw, e___i, tbw_neu, ...),
              in a fixed priority order (handbook URL > PO URLs > ...), fallback:
              programmes sharing the same PO publication, then the module field
              `fachbereich` in the JSON. The source is stored in `fachbereich_quelle`.
standort      studiengang.locations
abschluss     studiengang.degree (+ short form, + Bachelor/Master)
po_*          PO of the handbook (modulhandbuch.fpo_label) AND PO currently in force
              (pruefungsordnung, is_latest_fpo = 1), incl. a mismatch flag
stand         PDF: label ("Stand: Oktober 2026") or date in the filename;
              HISinOne: retrieval date (studiengang.last_seen_at or --his-stand)

Output file names
-----------------
The written files get short, uniform, ASCII-only names (the long PDF2JSON names
push the paths of later pipeline steps past the Windows MAX_PATH limit):

    HISinOne   cid_835_his_8016-modulliste.json      -> cid_835_his_8016.json
    PDF        cid_256_doc_<Dokumentname>-modulliste.json
                 with his_id in the DB               -> cid_256_doc_<his_id>.json
                 without his_id                      -> cid_256_doc_d<n>.json

d<n> is a running number per *document* (modulhandbuch.url), assigned in course_id
order over all current handbooks: a PDF shared by several programmes gets the same
d<n> under each course_id, analogous to a his_id. <n> is zero-padded to the width of
the highest number (d1..d8, d01..d15, d001..d121), as with the chunk suffixes of
01_preprocess.py. The numbers are reproducible for a given DB, but can shift when the
DB gains or loses current PDF handbooks (the width changes at 10, 100, ... documents).
The original name is kept in studiengang_meta.json_datei_original and in the
manifest CSV (json_datei_original / json_datei_neu).

Only the files in --output are written; the input files in --json-dir stay untouched
unless --in-place is given. With --in-place the original names are kept, because the
script finds its inputs via the original names (derived from modulhandbuch.local_path).

Usage
-----
    python3 scripts/00_auswahl_modulhandbuecher.py \
        --db modules/studiengaenge.db \
        --json-dir modules/json \
        --output modules/selection

Standard library only (Python >= 3.9). The script is idempotent: an existing
`studiengang_meta` block is replaced.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlparse

# --------------------------------------------------------------------------- #
# Fachbereiche (as of 11/2026, cf. fh-swf.de › Über uns › Einrichtungen)
# The dashboard abbreviates these names (AW, BG, EET, E&I, ...) via FACHBEREICH_KUERZEL in
# scripts/04_dashboard.py; when adding or renaming a Fachbereich here, update that mapping too.
# --------------------------------------------------------------------------- #
FB_URL_PATTERNS: list[tuple[str, str]] = [
    (r"fb_?aw(_\d+)?", "Agrarwirtschaft"),
    (r"fb_?bgw?(_\d+)?", "Bildungs- und Gesellschaftswissenschaften"),
    (r"fb_?eet(_\d+)?|fbee", "Elektrische Energietechnik"),
    (r"fb_?ma(_\d+)?", "Maschinenbau-Automatisierungstechnik"),
    (r"fb_?ei(_\d+)?|fbeundi|e___i", "Elektrotechnik und Informationstechnik"),
    (r"fb_?tbw(_\d+)?|tbw_neu", "Technische Betriebswirtschaft"),
    (r"fb_?i_?n(_\d+)?|fbiundn", "Informatik und Naturwissenschaften"),
    (r"fb_?mb(_\d+)?|fb_m(_\d+)?", "Maschinenbau"),
    (r"fb_?iw(_\d+)?", "Ingenieur- und Wirtschaftswissenschaften"),
]
FB_URL_RX = [(re.compile(p, re.I), fb) for p, fb in FB_URL_PATTERNS]

# Free text (module field "fachbereich") -> FB; longer/more specific names first
FB_TEXT_PATTERNS: list[tuple[str, str]] = [
    (r"maschinenbau[\s-]*automatisierungstechnik", "Maschinenbau-Automatisierungstechnik"),
    (r"elektrische\s+energietechnik|electrical engineering, campus soest", "Elektrische Energietechnik"),
    (r"elektrotechnik\s+und\s+informationstechnik|\be\s*[+&]\s*i\b", "Elektrotechnik und Informationstechnik"),
    (r"technische\s+betriebswirtschaft|\btbw\b", "Technische Betriebswirtschaft"),
    (r"informatik\s+und\s+naturwissenschaften", "Informatik und Naturwissenschaften"),
    (r"ingenieur-\s*und\s+wirtschaftswissenschaften", "Ingenieur- und Wirtschaftswissenschaften"),
    (r"bildungs-\s*und\s+gesellschaftswissenschaften", "Bildungs- und Gesellschaftswissenschaften"),
    (r"agrarwirtschaft", "Agrarwirtschaft"),
    (r"maschinenbau", "Maschinenbau"),
]
FB_TEXT_RX = [(re.compile(p, re.I), fb) for p, fb in FB_TEXT_PATTERNS]

# Manual corrections, if ever needed: {course_id: "Fachbereich"}
FB_OVERRIDES: dict[str, str] = {}

URL_RX = re.compile(r"https?://[^\s\"'<>\]]+")

# --------------------------------------------------------------------------- #
# Stand (handbook version date)
# --------------------------------------------------------------------------- #
MONTHS = {
    "januar": 1, "january": 1, "jan": 1,
    "februar": 2, "february": 2, "feb": 2,
    "maerz": 3, "märz": 3, "march": 3, "mär": 3, "mar": 3, "mrz": 3,
    "april": 4, "apr": 4,
    "mai": 5, "may": 5,
    "juni": 6, "june": 6, "jun": 6,
    "juli": 7, "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sept": 9, "sep": 9,
    "oktober": 10, "october": 10, "okt": 10, "oct": 10,
    "november": 11, "nov": 11,
    "dezember": 12, "december": 12, "dez": 12, "dec": 12,
}
_MON = "|".join(sorted(MONTHS, key=len, reverse=True))
PRECISION_RANK = {"tag": 4, "monat": 3, "semester": 2, "jahr": 1}


def _yy(y: str) -> int:
    y = int(y)
    return y + 2000 if y < 100 else y


def _stand(precision: str, year: int, month: int | None = None, day: int | None = None,
           semester: str | None = None, raw: str = "", source: str = "") -> dict | None:
    if not 2000 <= year <= 2100 or (month is not None and not 1 <= month <= 12):
        return None
    if precision == "tag":
        try:
            iso = dt.date(year, month, day).isoformat()
        except ValueError:
            return None
        disp = iso
    elif precision == "monat":
        iso, disp = f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}"
    elif precision == "semester":
        if semester == "WS":
            iso, disp = f"{year:04d}-10-01", f"WS {year}/{(year + 1) % 100:02d}"
        else:
            iso, disp = f"{year:04d}-04-01", f"SS {year}"
    else:
        iso, disp = f"{year:04d}-01-01", f"{year:04d}"
    return {"stand": disp, "stand_iso": iso, "stand_genauigkeit": precision,
            "stand_roh": raw, "stand_quelle": source}


def parse_stand_text(text: str, source: str, explicit_only: bool = False) -> dict | None:
    """Date in label/filename, from most to least precise.

    explicit_only=True (labels): only explicit "Stand ..." statements, because
    labels otherwise contain PO years ("FPO 2017 und 2024: Modulhandbuch").
    """
    if not text:
        return None
    t = text
    # 1) "Stand: Oktober 2026" / "Stand SS 2023" / "Stand_15.01.2025"
    m = re.search(rf"Stand[:_\s]*({_MON})\.?[_\s]*(20\d\d)", t, re.I)
    if m:
        return _stand("monat", int(m[2]), MONTHS[m[1].lower()], raw=m[0], source=source)
    m = re.search(r"Stand[:_\s]*(WS|WiSe|SS|SoSe)[_\s]*(20\d\d|\d\d)", t, re.I)
    if m:
        sem = "WS" if m[1].lower() in ("ws", "wise") else "SS"
        return _stand("semester", _yy(m[2]), semester=sem, raw=m[0], source=source)
    if explicit_only:
        return None
    # 2) ISO date 2026-10-20 / compact 20260130
    m = re.search(r"(?<!\d)(20\d\d)-(\d\d)-(\d\d)(?!\d)", t)
    if m:
        return _stand("tag", int(m[1]), int(m[2]), int(m[3]), raw=m[0], source=source)
    # 3) 09.03.2026 / 31.10.25
    m = re.search(r"(?<![\d.])(\d\d)\.(\d\d)\.(20\d\d|\d\d)(?![\d.])", t)
    if m:
        return _stand("tag", _yy(m[3]), int(m[2]), int(m[1]), raw=m[0], source=source)
    # 4) 09.2024 / 03.26
    m = re.search(r"(?<![\d.])(\d\d)\.(20\d\d|\d\d)(?![\d.])", t)
    if m:
        return _stand("monat", _yy(m[2]), int(m[1]), raw=m[0], source=source)
    # 5) Mai25 / Juli_2024 / Sept25 / Nov24
    m = re.search(rf"(?<![A-Za-zäöü])({_MON})[_\-\s]?(20\d\d|\d\d)(?!\d)", t, re.I)
    if m:
        return _stand("monat", _yy(m[2]), MONTHS[m[1].lower()], raw=m[0], source=source)
    # 6) WS_2026-27 / WS_25-26 / SoSe_2026
    m = re.search(r"(?<![A-Za-z])(WS|WiSe|SS|SoSe)[_\-\s]?(20\d\d|\d\d)(?:[-/]\d{2,4})?", t, re.I)
    if m:
        sem = "WS" if m[1].lower() in ("ws", "wise") else "SS"
        return _stand("semester", _yy(m[2]), semester=sem, raw=m[0], source=source)
    # 7) 2026_05 (year_month)
    m = re.search(r"(?<!\d)(20\d\d)_(0[1-9]|1[0-2])(?!\d)", t)
    if m:
        return _stand("monat", int(m[1]), int(m[2]), raw=m[0], source=source)
    # 8) 052026 (MMYYYY)
    m = re.search(r"(?<!\d)(0[1-9]|1[0-2])(20\d\d)(?!\d)", t)
    if m:
        return _stand("monat", int(m[2]), int(m[1]), raw=m[0], source=source)
    # 9) bare year, but not a PO year (FPO2020, MPO_2019, BPO 2015 ...)
    for m in re.finditer(r"(?<!\d)(20\d\d)(?!\d)", t):
        if re.search(r"(?:[FBM]?PO)[_\-\s]?$", t[:m.start()], re.I):
            continue
        return _stand("jahr", int(m[1]), raw=m[0], source=source)
    return None


def pick_stand(label: str | None, filename: str | None) -> dict | None:
    """Label beats filename unless the filename is more precise AND consistent."""
    a = parse_stand_text(label or "", "label", explicit_only=True)
    b = parse_stand_text(filename or "", "dateiname")
    if a and b:
        if PRECISION_RANK[b["stand_genauigkeit"]] > PRECISION_RANK[a["stand_genauigkeit"]]:
            same_year = a["stand_iso"][:4] == b["stand_iso"][:4]
            same_month = a["stand_iso"][:7] == b["stand_iso"][:7]
            consistent = same_month if a["stand_genauigkeit"] == "monat" else same_year
            if consistent:
                return b
        return a
    return a or b


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def fb_from_urls(urls) -> set[str]:
    found = set()
    for u in urls:
        if not u:
            continue
        for url in URL_RX.findall(u) or [u]:
            for seg in unquote(urlparse(url).path).lower().split("/"):
                for rx, fb in FB_URL_RX:
                    if rx.fullmatch(seg):
                        found.add(fb)
    return found


def fb_from_module_field(modules: list[dict]) -> tuple[str | None, str]:
    cnt = Counter()
    for m in modules:
        txt = m.get("fachbereich") or ""
        for rx, fb in FB_TEXT_RX:
            if rx.search(txt):
                cnt[fb] += 1
                break
    if not cnt:
        return None, ""
    fb, n = cnt.most_common(1)[0]
    return fb, f"json:modules[].fachbereich ({n}/{sum(cnt.values())} zugeordnete Module)"


def degree_short(degree: str | None, name: str) -> str | None:
    m = re.search(r"\(([^)]+)\)\s*$", degree or "")
    if m:
        return m[1].strip()
    m = re.search(r"\b(B\.\s?Sc\.|B\.\s?Eng\.|B\.\s?A\.|LL\.\s?B\.|M\.\s?Sc\.|M\.\s?Eng\.|M\.\s?A\.|LL\.\s?M\.|MBA)", name)
    return m[1].replace(" ", "") if m else None


def degree_level(degree: str | None, short: str | None) -> str | None:
    s = f"{degree or ''} {short or ''}"
    if re.search(r"Bachelor|\bB\.|LL\.B", s):
        return "Bachelor"
    if re.search(r"Master|\bM\.|LL\.M|MBA", s):
        return "Master"
    return None


def json_name(row) -> str | None:
    """Original name of the handbook JSON in --json-dir."""
    if row["source"] == "his" and row["his_id"]:
        return f"cid_{row['course_id']}_his_{row['his_id']}-modulliste.json"
    if row["local_path"]:
        return Path(row["local_path"]).stem + "-modulliste.json"
    return None


def needs_dummy_id(row) -> bool:
    return not (row["his_id"] or "").strip()


def short_json_name(row, dummy_id: str | None) -> str:
    """Short output name: cid_<cid>_his_<his_id>.json or cid_<cid>_doc_<his_id|d<n>>.json."""
    cid, his_id = row["course_id"], (row["his_id"] or "").strip()
    if row["source"] == "his" and his_id:
        return f"cid_{cid}_his_{his_id}.json"
    return f"cid_{cid}_doc_{his_id or dummy_id}.json"


def year_of(label: str | None) -> int | None:
    m = re.search(r"(20\d\d|19\d\d)", label or "")
    return int(m[1]) if m else None


# --------------------------------------------------------------------------- #
# Main logic
# --------------------------------------------------------------------------- #
def build(args) -> int:
    db = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    json_dir = Path(args.json_dir)
    out_dir = json_dir if args.in_place else Path(args.output)
    if not args.in_place and out_dir.resolve() == json_dir.resolve():
        sys.exit("ERROR: --output points to --json-dir. Input files are only modified "
                 "with an explicit --in-place.")
    out_dir.mkdir(parents=True, exist_ok=True)

    sg = {r["course_id"]: r for r in db.execute("SELECT * FROM studiengang")}
    mhb_all = defaultdict(list)
    for r in db.execute("SELECT * FROM modulhandbuch ORDER BY position"):
        mhb_all[r["course_id"]].append(r)
    po_all = defaultdict(list)
    for r in db.execute("SELECT * FROM pruefungsordnung ORDER BY position"):
        po_all[r["course_id"]].append(r)

    current = [m for cid, rows in mhb_all.items() for m in rows
               if m["is_default"] and not (sg.get(cid) and sg[cid]["is_expired"])]
    current.sort(key=lambda r: int(r["course_id"]))

    # Shared documents: identical source URL across several programmes
    # (local_path differs per course_id, so the URL is the document identity)
    by_doc = defaultdict(list)
    for m in current:
        by_doc[m["url"]].append(m["course_id"])

    # Output file names. Dummy IDs per document (URL), over ALL current handbooks
    # (also those whose JSON is missing locally), so the numbering doesn't depend on
    # which JSON files happen to be present.
    # Zero-padded to the width of the highest number (d1..d8, d01..d15, d001..d121),
    # like the chunk suffixes in 01_preprocess.py, so all names have the same length.
    dummy_urls = list(dict.fromkeys(m["url"] for m in current if needs_dummy_id(m)))
    width = len(str(len(dummy_urls)))
    dummy_ids = {url: f"d{i:0{width}d}" for i, url in enumerate(dummy_urls, start=1)}
    out_names = {}
    for m in current:
        out_names[m["id"]] = json_name(m) if args.in_place else short_json_name(m, dummy_ids.get(m["url"]))
    dupes = [n for n, c in Counter(out_names.values()).items() if n and c > 1]
    if dupes:
        sys.exit(f"ERROR: ambiguous output file names: {dupes}")

    # Latest PO per programme
    def po_info(cid):
        rows = [p for p in po_all.get(cid, []) if p["is_latest_fpo"]]
        if not rows:
            return {}
        regs = [p for p in rows if p["doc_type"] == "regulation" and p["bekanntmachung_nr"]]
        reg = min(regs, key=lambda p: p["issued_on"] or "9999") if regs else None
        amds = [p for p in rows if p["doc_type"] == "amendment" and p["issued_on"]]
        amd = max(amds, key=lambda p: p["issued_on"]) if amds else None
        return {
            "label": rows[0]["fpo_label"],
            "jahr": rows[0]["fpo_year"],
            "nr": reg["bekanntmachung_nr"] if reg else None,
            "datum": reg["issued_on"] if reg else None,
            "aend_nr": amd["bekanntmachung_nr"] if amd else None,
            "aend_datum": amd["issued_on"] if amd else None,
            "url": (reg["pdf_url"] or reg["url"]) if reg else (rows[0]["pdf_url"] or rows[0]["url"]),
        }

    po_cache = {cid: po_info(cid) for cid in sg}
    po_siblings = defaultdict(set)  # Bekanntmachung-Nr -> course_ids
    for cid, p in po_cache.items():
        if p.get("nr"):
            po_siblings[p["nr"]].add(cid)

    # Pass 1: Fachbereich from URLs (needed for sibling fallback)
    def fb_url_pass(cid, m):
        s = sg[cid]
        others = [x["url"] for x in mhb_all[cid] if x is not m]
        po_latest = [u for p in po_all[cid] if p["is_latest_fpo"] for u in (p["url"], p["pdf_url"])]
        po_any = [u for p in po_all[cid] for u in (p["url"], p["pdf_url"])]
        sources = [
            ("url:modulhandbuch", [m["url"]]),
            ("url:studiengang.modulhandbuch_url", [s["modulhandbuch_url"]]),
            ("url:weitere_modulhandbuecher", others),
            ("url:studiengang.pruefungsordnung_url", [s["pruefungsordnung_url"]]),
            ("url:pruefungsordnung(aktuell)", po_latest),
            ("url:studiengang.url_pruefungsordnungen", [s["url_pruefungsordnungen"]]),
            ("url:pruefungsordnung(alle)", po_any),
        ]
        for name, urls in sources:
            fbs = fb_from_urls(urls)
            if len(fbs) == 1:
                return fbs.pop(), name
        return None, None

    fb_pass1 = {m["course_id"]: fb_url_pass(m["course_id"], m) for m in current}
    fb_known = {cid: fb for cid, (fb, _) in fb_pass1.items() if fb}

    manifest, warnings = [], []
    today = dt.date.today().isoformat()

    for m in current:
        cid = m["course_id"]
        s = sg[cid]
        fn = json_name(m)
        fn_out = out_names[m["id"]]
        src = json_dir / fn if fn else None
        if not src or not src.exists():
            warnings.append(f"[{cid}] JSON missing: {fn}")
            continue
        data = json.loads(src.read_text(encoding="utf-8"))
        modules = data.get("modules", [])

        # --- Fachbereich ---------------------------------------------------
        fb, fb_src = fb_pass1[cid]
        if not fb:
            p = po_cache.get(cid, {})
            sib = {fb_known[c] for c in po_siblings.get(p.get("nr"), set()) if c != cid and c in fb_known}
            if len(sib) == 1:
                fb = sib.pop()
                fb_src = f"PO-Geschwister (gleiche Bekanntmachung Nr. {p['nr']})"
        if not fb:
            fb, fb_src = fb_from_module_field(modules)
        if not fb:
            fbs = fb_from_urls([s["cta_links"], s["events"], s["keyvisual_image_url"]])
            if len(fbs) == 1:
                fb, fb_src = fbs.pop(), "url:studiengang.cta_links/events"
        if cid in FB_OVERRIDES:
            fb, fb_src = FB_OVERRIDES[cid], "manuell (FB_OVERRIDES)"
        if not fb:
            warnings.append(f"[{cid}] Fachbereich could not be determined")

        # --- Abschluss / Standort -----------------------------------------
        short = degree_short(s["degree"], s["name"])
        standort = [x.strip() for x in (s["locations"] or "").split(",") if x.strip()]

        # --- PO ------------------------------------------------------------
        po_mhb, po_mhb_src = m["fpo_label"], "modulhandbuch.fpo_label"
        if not po_mhb:
            for other in current:
                if other["url"] == m["url"] and other is not m and other["fpo_label"]:
                    po_mhb = other["fpo_label"]
                    po_mhb_src = f"geerbt von course_id {other['course_id']} (gleiches Dokument)"
                    break
        po_mhb_jahr = m["fpo_year"] or year_of(po_mhb)
        p = po_cache.get(cid, {})
        po_akt_jahr = p.get("jahr") or year_of(p.get("label"))
        abweichung = (po_mhb_jahr is not None and po_akt_jahr is not None
                      and po_mhb_jahr != po_akt_jahr)

        # --- Stand ---------------------------------------------------------
        if m["source"] == "his":
            d = args.his_stand or (s["last_seen_at"] or "")[:10] or None
            stand = {"stand": d, "stand_iso": d, "stand_genauigkeit": "abruf" if d else None,
                     "stand_roh": None,
                     "stand_quelle": ("--his-stand" if args.his_stand else
                                      "HISinOne (live): studiengang.last_seen_at")}
        else:
            stem = re.sub(r"^cid_\d+_doc_", "", Path(m["local_path"]).stem)
            stand = pick_stand(m["label"], stem) or {
                "stand": None, "stand_iso": None, "stand_genauigkeit": None,
                "stand_roh": None, "stand_quelle": "nicht ermittelbar"}
            if not stand["stand"]:
                warnings.append(f"[{cid}] Stand could not be determined ({stem})")

        # --- other current documents (not included in this file) -----------
        weitere = []
        for o in mhb_all[cid]:
            if o is m or not o["is_latest_fpo"]:
                continue
            ofn = json_name(o)
            weitere.append({
                "art": {"supplement": "Ergänzung", "general": "Allgemeiner Teil"}.get(o["kind"], "Variante"),
                "bezeichnung": o["label"],
                "variante": o["variant"],
                "json_datei": ofn,
                "json_vorhanden": bool(ofn and (json_dir / ofn).exists()),
            })

        meta = {
            "course_id": cid,
            "name": s["name"],
            "fachbereich": fb,
            "fachbereich_quelle": fb_src,
            "standort": standort,
            "abschluss": s["degree"],
            "abschluss_kurz": short,
            "abschlussart": degree_level(s["degree"], short),
            "po_modulhandbuch": po_mhb,
            "po_modulhandbuch_jahr": po_mhb_jahr,
            "po_modulhandbuch_quelle": po_mhb_src,
            "po_aktuell": p.get("label"),
            "po_aktuell_jahr": po_akt_jahr,
            "po_aktuell_bekanntmachung_nr": p.get("nr"),
            "po_aktuell_datum": p.get("datum"),
            "po_aktuell_letzte_aenderung_nr": p.get("aend_nr"),
            "po_aktuell_letzte_aenderung_datum": p.get("aend_datum"),
            "po_aktuell_url": p.get("url"),
            "po_abweichung": abweichung,
            **stand,
            "modulhandbuch_quelle": m["source"],
            "modulhandbuch_bezeichnung": m["label"],
            "modulhandbuch_variante": m["variant"],
            "modulhandbuch_url": m["url"],
            "his_id": m["his_id"],
            "json_datei": fn_out,
            "json_datei_original": fn,
            "verbundstudium": bool(s["is_verbundstudium"]),
            "international": bool(s["is_international"]),
            "geteiltes_modulhandbuch_mit": [c for c in by_doc[m["url"]] if c != cid],
            "weitere_aktuelle_dokumente": weitere,
            "meta_quelle": Path(args.db).name,
            "meta_erzeugt_am": today,
        }

        new = {"studiengang": data.get("studiengang"), "studiengang_meta": meta}
        new.update({k: v for k, v in data.items() if k not in new})
        (out_dir / fn_out).write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        manifest.append({
            "json_datei_original": fn, "json_datei_neu": fn_out,
            "course_id": cid, "name": s["name"],
            "fachbereich": fb, "standort": "; ".join(standort),
            "abschluss_kurz": short, "abschlussart": meta["abschlussart"],
            "po_modulhandbuch": po_mhb, "po_aktuell": p.get("label"),
            "po_aktuell_bekanntmachung": (f"Nr. {p['nr']} vom {p['datum']}" if p.get("nr") else None),
            "po_abweichung": abweichung,
            "stand": stand["stand"], "stand_genauigkeit": stand["stand_genauigkeit"],
            "quelle": m["source"], "anzahl_module": len(modules),
            "geteilt_mit": "; ".join(meta["geteiltes_modulhandbuch_mit"]),
            "ergaenzungen": "; ".join(w["json_datei"] or w["bezeichnung"] for w in weitere if w["art"] == "Ergänzung"),
            "fachbereich_quelle": fb_src,
        })

    manifest_path = Path(args.manifest) if args.manifest else out_dir / "aktuelle_modulhandbuecher.csv"
    with manifest_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(manifest)
    (manifest_path.with_suffix(".txt")).write_text(
        "\n".join(r["json_datei_neu"] for r in manifest) + "\n", encoding="utf-8")

    n_his = sum(r["quelle"] == "his" for r in manifest)
    print(f"{len(manifest)} current module handbooks enriched "
          f"({n_his} HISinOne, {len(manifest) - n_his} PDF) -> {out_dir}")
    print(f"Manifest: {manifest_path}")

    # JSON files left over from earlier runs (old long names, programmes that are no
    # longer current) would otherwise be picked up by 01_preprocess.py (-i <dir>).
    if not args.in_place:
        written = {r["json_datei_neu"] for r in manifest}
        stale = sorted(p for p in out_dir.glob("*.json") if p.name not in written)
        if stale and args.clean:
            for p in stale:
                p.unlink()
            print(f"--clean: removed {len(stale)} JSON file(s) from earlier runs in {out_dir}")
        elif stale:
            warnings.append(f"{len(stale)} JSON file(s) in {out_dir} not part of this selection "
                            f"(e.g. {stale[0].name}); 01_preprocess.py would process them too. "
                            "Rerun with --clean to remove them.")
    no_mhb = [cid for cid, r in sg.items() if not r["is_expired"] and not any(x["is_default"] for x in mhb_all[cid])]
    if no_mhb:
        print("Active programmes without a module handbook: " + ", ".join(f"{c} {sg[c]['name']}" for c in no_mhb))
    for wmsg in warnings:
        print("WARNING", wmsg, file=sys.stderr)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default="modules/studiengaenge.db", help="path to the SQLite database containing study programs and metadata")
    ap.add_argument("--json-dir", default="modules/json", help="directory containing JSON module files")
    ap.add_argument("-o", "--output", default="modules/selection", help="directory to write the selected module handbooks into")
    ap.add_argument("--in-place", action="store_true",
                    help="write into --json-dir instead of --output (modifies the input files, keeps their original names)")
    ap.add_argument("--clean", action="store_true",
                    help="delete *.json files in --output that are not part of this selection (e.g. old long names); ignored with --in-place")
    ap.add_argument("--his-stand", default=None, help="date of the HISinOne snapshot (format: YYYY-MM-DD)")
    ap.add_argument("--manifest", default=None, help="CSV overview (default: <output>/aktuelle_modulhandbuecher.csv)")
    a = ap.parse_args()
    if not a.in_place and not a.output:
        a.output = str(Path(a.json_dir).parent / "modulliste_aktuell")
    sys.exit(build(a))
