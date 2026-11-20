"""
Reliabilität der LLM-Bewertung aus Mehrfachbewertungen inhaltsgleicher Module.

In Läufen ohne --dedup wurde jedes Modul je Modulhandbuch bewertet; inhaltsgleiche Module
(gleiche inhalt_id, siehe _modulindex.py) aus mehreren Modulhandbüchern liegen damit mehrfach
bewertet vor, jeweils in einem anderen Chunk. Das Skript nutzt diese Wiederholungen als
Test-Retest-Messung, ohne API-Kosten:

  python scripts/_reliabilitaet.py -i output/run_<tag>/03_modules_rated [-o <Ordner>]

Mit --gegen werden stattdessen zwei Läufe verglichen (je Bewertungseinheit die erste Bewertung
aus jedem Lauf), z.B. ein Lauf v0.10.1 ohne Whitelist gegen einen Lauf v0.10.2 mit --dedup:

  python scripts/_reliabilitaet.py -i <Lauf A>/03_modules_rated --gegen <Lauf B>/03_modules_rated

Kennzahlen je Merkmal:
  - Stufen (bezug, Eingriffstiefe, Ziel-Bezug): Anteil der Einheiten mit überall gleicher
    Stufe, mittlere absolute Abweichung je Paar, Krippendorffs Alpha (ordinal und intervall).
    Eingriffstiefe "kein Vorschlag" zählt als 0.
  - Bewertbarkeit: Anteil gleich, Alpha nominal.
  - Codelisten (R-Strategien, Felder, SDGs): Anteil gleicher Listen, mittlerer Jaccard-Index je Paar.
Mit -o: reliabilitaet.json (Kennzahlen) und abweichungen.csv (Einheiten mit abweichender Stufe).

Benötigt nur die Python-Standardbibliothek.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import os
from collections import defaultdict

import _modulindex as mi
import anknuepfung_v0_9

# 19.11.26: (Claude) v0.1 - Erste Fassung

STUFEN = {  # Merkmal -> Funktion(modul) -> Wert oder None
    "ce.bezug": lambda m: _get(m, "ce", "bezug"),
    "ee_industrie.bezug": lambda m: _get(m, "ee_industrie", "bezug"),
    "sdg.bezug": lambda m: _get(m, "sdg", "bezug"),
    "ce.eingriffstiefe": lambda m: _tiefe(m, "ce"),
    "sdg.eingriffstiefe": lambda m: _tiefe(m, "sdg"),
    "ce.ziel_bezug": lambda m: _ziel(m, "ce"),
    "sdg.ziel_bezug": lambda m: _ziel(m, "sdg"),
}
LISTEN = {
    "ce.r_strategien": ("ce", "r_strategien"),
    "ce.handlungsfelder": ("ce", "handlungsfelder"),
    "ee_industrie.fachgebiete": ("ee_industrie", "fachgebiete"),
    "sdg.ziele": ("sdg", "ziele"),
    "sdg.kompetenzfelder": ("sdg", "kompetenzfelder"),
}


def _obj(m, bereich):
    o = m.get(bereich)
    return o if isinstance(o, dict) else None


def _get(m, bereich, feld):
    o = _obj(m, bereich)
    w = o.get(feld) if o else None
    return w if isinstance(w, int) and not isinstance(w, bool) else None


def _tiefe(m, bereich):
    o = _obj(m, bereich)
    if not o or _get(m, bereich, "bezug") is None:
        return None
    a = o.get("anknuepfung") if isinstance(o.get("anknuepfung"), dict) else {}
    t = a.get("eingriffstiefe")
    return t if isinstance(t, int) and not isinstance(t, bool) else 0


def _ziel(m, bereich):
    o = _obj(m, bereich)
    bezug = _get(m, bereich, "bezug")
    if not o or bezug is None:
        return None
    a = o.get("anknuepfung") if isinstance(o.get("anknuepfung"), dict) else {}
    if "ziel_bezug" in a and isinstance(a.get("ziel_bezug"), int):   # Schema bis v0.8
        return a["ziel_bezug"]
    t = _tiefe(m, bereich) or None
    return anknuepfung_v0_9.ziel_bezug(bezug, t, bool(a.get("fachuebergreifend")))


def _liste(m, bereich, feld):
    o = _obj(m, bereich)
    if not o or o.get("bezug") is None:
        return None
    w = o.get(feld)
    return frozenset(c for c in (w if isinstance(w, list) else []) if isinstance(c, int))


# ============================================================
# KRIPPENDORFFS ALPHA
# ============================================================

def krippendorff_alpha(einheiten, metrik="interval"):
    """
    Krippendorffs Alpha für Einheiten mit unterschiedlich vielen Bewertungen (je Einheit
    mindestens zwei Werte). metrik: "nominal", "ordinal" oder "interval".
    Rückgabe None, wenn keine erwartete Abweichung besteht (alle Werte gleich).
    """
    einheiten = [u for u in einheiten if len(u) >= 2]
    if not einheiten:
        return None
    o = defaultdict(float)
    for u in einheiten:
        m = len(u)
        for i, j in itertools.permutations(range(m), 2):
            o[(u[i], u[j])] += 1.0 / (m - 1)
    werte = sorted({v for u in einheiten for v in u})
    n_c = {c: sum(o[(c, k)] for k in werte) for c in werte}
    n = sum(n_c.values())
    if n <= 1:
        return None

    def delta(c, k):
        if metrik == "nominal":
            return 0.0 if c == k else 1.0
        if metrik == "ordinal":
            a, b = (c, k) if c <= k else (k, c)
            return (sum(n_c[g] for g in werte if a <= g <= b) - (n_c[a] + n_c[b]) / 2) ** 2
        return float(c - k) ** 2

    d_o = sum(o[(c, k)] * delta(c, k) for c in werte for k in werte) / n
    d_e = sum(n_c[c] * n_c[k] * delta(c, k) for c in werte for k in werte) / (n * (n - 1))
    return None if d_e == 0 else 1.0 - d_o / d_e


# ============================================================
# AUSWERTUNG
# ============================================================

def lade_bewertungen(input_paths):
    """Liest bewertete Modulhandbücher und gruppiert die Module nach inhalt_id (neu berechnet)."""
    dateien, meldungen = mi.lade_modullisten(input_paths)
    gruppen = defaultdict(list)
    for d in dateien:
        for m in d["daten"]["modules"]:
            if isinstance(m, dict) and any(_obj(m, b) for b in ("ce", "ee_industrie", "sdg")):
                gruppen[mi.inhalt_id(m)].append((d["stamm"], m))
    return gruppen, meldungen, len(dateien)


def auswerten(einheiten):
    """einheiten: Liste von Listen bewerteter Module (je Einheit >= 2). Rückgabe: Kennzahlen je Merkmal."""
    ergebnis = {}
    for name, f in STUFEN.items():
        werte = [[v for v in (f(m) for m in u) if v is not None] for u in einheiten]
        werte = [w for w in werte if len(w) >= 2]
        if not werte:
            continue
        paare = [abs(a - b) for w in werte for a, b in itertools.combinations(w, 2)]
        ergebnis[name] = {
            "einheiten": len(werte),
            "bewertungen": sum(len(w) for w in werte),
            "anteil_gleich": round(sum(len(set(w)) == 1 for w in werte) / len(werte), 4),
            "mittlere_abweichung": round(sum(paare) / len(paare), 4),
            "anteil_abweichung_ab_2": round(sum(p >= 2 for p in paare) / len(paare), 4),
            "alpha_ordinal": _runde(krippendorff_alpha(werte, "ordinal")),
            "alpha_interval": _runde(krippendorff_alpha(werte, "interval")),
        }
    bw = [[m.get("bewertbarkeit") for m in u if m.get("bewertbarkeit")] for u in einheiten]
    bw = [w for w in bw if len(w) >= 2]
    if bw:
        ergebnis["bewertbarkeit"] = {"einheiten": len(bw), "bewertungen": sum(len(w) for w in bw),
                                     "anteil_gleich": round(sum(len(set(w)) == 1 for w in bw) / len(bw), 4),
                                     "alpha_nominal": _runde(krippendorff_alpha(bw, "nominal"))}
    for name, (bereich, feld) in LISTEN.items():
        werte = [[v for v in (_liste(m, bereich, feld) for m in u) if v is not None] for u in einheiten]
        werte = [w for w in werte if len(w) >= 2]
        if not werte:
            continue
        jac = [(len(a & b) / len(a | b)) if (a | b) else 1.0 for w in werte for a, b in itertools.combinations(w, 2)]
        ergebnis[name] = {"einheiten": len(werte), "bewertungen": sum(len(w) for w in werte),
                          "anteil_gleich": round(sum(len(set(w)) == 1 for w in werte) / len(werte), 4),
                          "mittlerer_jaccard": round(sum(jac) / len(jac), 4)}
    return ergebnis


def _runde(x):
    return None if x is None else round(x, 4)


def tabelle(ergebnis):
    zeilen = [f"{'Merkmal':26} {'Einh.':>6} {'Bew.':>6} {'gleich':>7} {'MAD':>6} {'≥2':>6} {'α ord':>6} {'α int':>6} {'Jacc.':>6}"]
    for name, k in ergebnis.items():
        def f(key, proz=False):
            w = k.get(key)
            return "–" if w is None else (f"{w:.0%}" if proz else f"{w:.2f}")
        zeilen.append(f"{name:26} {k['einheiten']:>6} {k['bewertungen']:>6} {f('anteil_gleich', True):>7} "
                      f"{f('mittlere_abweichung'):>6} {f('anteil_abweichung_ab_2', True):>6} "
                      f"{f('alpha_ordinal') if 'alpha_ordinal' in k else f('alpha_nominal'):>6} {f('alpha_interval'):>6} "
                      f"{f('mittlerer_jaccard'):>6}")
    return "\n".join(zeilen)


def _parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-i", "--input", dest="input_paths", nargs="+", required=True,
                        help="Bewertete Modulhandbücher eines Laufs (03_modules_rated/), Dateien und/oder Ordner")
    parser.add_argument("--gegen", nargs="+", help="Zweiter Lauf: vergleicht je Einheit die erste Bewertung beider Läufe")
    parser.add_argument("-o", "--output", help="Ordner für reliabilitaet.json und abweichungen.csv")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    gruppen, meldungen, n_dateien = lade_bewertungen(args.input_paths)
    for text in meldungen:
        print(f"WARNUNG: {text}")

    if args.gegen:
        gruppen_b, meldungen_b, n_b = lade_bewertungen(args.gegen)
        for text in meldungen_b:
            print(f"WARNUNG: {text}")
        gemeinsam = sorted(set(gruppen) & set(gruppen_b))
        einheiten = [[gruppen[k][0][1], gruppen_b[k][0][1]] for k in gemeinsam]
        quellen = {k: [gruppen[k][0][0], gruppen_b[k][0][0]] for k in gemeinsam}
        print(f"Vergleich zweier Läufe: {len(gruppen)} bzw. {len(gruppen_b)} bewertete Einheiten, "
              f"gemeinsam {len(gemeinsam)}")
        modus = "laufvergleich"
    else:
        mehrfach = {k: v for k, v in gruppen.items() if len(v) >= 2}
        einheiten = [[m for _, m in v] for v in mehrfach.values()]
        quellen = {k: [s for s, _ in v] for k, v in mehrfach.items()}
        print(f"{n_dateien} Modulhandbücher, {len(gruppen)} bewertete Einheiten, davon {len(mehrfach)} mehrfach "
              f"bewertet ({sum(len(v) for v in mehrfach.values())} Bewertungen)")
        modus = "mehrfachbewertung"
        if mehrfach and all(len({json.dumps(m.get('ce'), sort_keys=True) for _, m in v}) == 1 for v in mehrfach.values()):
            print("Hinweis: Alle Mehrfachbewertungen sind identisch; vermutlich ein Lauf mit --dedup "
                  "(dort wird jede Einheit nur einmal bewertet). Für die Reliabilität einen Lauf ohne --dedup "
                  "verwenden oder zwei Läufe mit --gegen vergleichen.")

    ergebnis = auswerten(einheiten)
    print()
    print(tabelle(ergebnis))
    print()
    print("gleich: Anteil der Einheiten mit überall gleichem Wert; MAD: mittlere absolute Abweichung je Paar;")
    print("≥2: Anteil der Paare mit mindestens 2 Stufen Abstand; α: Krippendorffs Alpha (Bewertbarkeit: nominal);")
    print("Jacc.: mittlerer Jaccard-Index je Paar (Codelisten).")

    if args.output:
        os.makedirs(args.output, exist_ok=True)
        with open(os.path.join(args.output, "reliabilitaet.json"), "w", encoding="utf-8") as f:
            json.dump({"modus": modus, "einheiten": len(einheiten), "merkmale": ergebnis}, f, ensure_ascii=False, indent=2)
        kennungen = list(quellen)
        with open(os.path.join(args.output, "abweichungen.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["inhalt_id", "modulbezeichnung", "mhb_dateien"] + list(STUFEN))
            for k, u in zip(kennungen, einheiten):
                werte = {name: [fn(m) for m in u] for name, fn in STUFEN.items()}
                if any(len({v for v in ws if v is not None}) > 1 for ws in werte.values()):
                    w.writerow([k, u[0].get("modulbezeichnung"), ", ".join(quellen[k])] +
                               [" / ".join("–" if v is None else str(v) for v in werte[n]) for n in STUFEN])
        print(f"\nGeschrieben: {os.path.join(args.output, 'reliabilitaet.json')}, abweichungen.csv")
