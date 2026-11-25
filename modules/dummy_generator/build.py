"""
Erzeugt fiktive Modulhandbücher (Dummy-Ausgangsdaten) im Eingabeformat der KreisEL-Pipeline
(modules/selection/: cid_<cid>_his_<id>.json bzw. cid_<cid>_doc_<id>.json).

Aufruf: python build.py <Zielordner>
"""

import hashlib
import json
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

import inhalte_technik as T
import inhalte_wiso as W

P = {**T.P, **W.P}
M = {**T.M, **W.M}
assert len(M) == len(T.M) + len(W.M), "Modulschlüssel doppelt vergeben"

HOCHSCHULE = "Hochschule Musterstadt (fiktiv)"
DOMAIN = "hs-musterstadt.example"   # reservierte Domain (RFC 2606), keine echte Adresse
STAND = "2026-11-25"
HINWEIS = ("Fiktive Beispieldaten zu Demonstrationszwecken. Studiengänge, Module und Personen sind frei erfunden; "
           "die Modulhandbücher sind bewusst gekürzt und decken nicht alle ECTS der Regelstudienzeit ab.")

WP = "Wahlpflichtmodule > Wahlpflichtkatalog"


def pg(sem):
    return f"Pflichtmodule > {sem}. Fachsemester"


# ----------------------------------------------------------------------------------------------
# Studiengänge: (Modulschlüssel, Semester, Pflicht, Modulgruppe)
# ----------------------------------------------------------------------------------------------

STUDIENGAENGE = [
    dict(
        cid="90101", mhb="his_99101", quelle="his",
        studiengang="Bachelor Elektrotechnik (BPO 2026)",
        meta=dict(name="Elektrotechnik B.Eng.", fachbereich="Elektrotechnik und Informationstechnik",
                  standort=["Musterstadt"], abschluss="Bachelor of Engineering (B.Eng.)", abschluss_kurz="B.Eng.",
                  abschlussart="Bachelor", studienform="Vollzeit", regelstudienzeit_semester=7, ects_gesamt=210,
                  po_modulhandbuch="BPO 2026"),
        module=[("mathe1", 1, True, pg(1)), ("get1", 1, True, pg(1)), ("physik", 1, True, pg(1)),
                ("programmieren", 1, True, pg(1)), ("werkstoffe_et", 1, True, pg(1)), ("wiss_arbeiten", 1, True, pg(1)),
                ("mathe2", 2, True, pg(2)), ("get2", 2, True, pg(2)), ("digitaltechnik", 2, True, pg(2)),
                ("bauelemente", 2, True, pg(2)),
                ("messtechnik", 3, True, pg(3)), ("analog", 3, True, pg(3)), ("mikrocontroller", 3, True, pg(3)),
                ("signale", 3, True, pg(3)),
                ("regelungstechnik", 4, True, pg(4)), ("leistungselektronik", 4, True, pg(4)),
                ("antriebe", 4, True, pg(4)),
                ("automatisierung", 5, True, pg(5)), ("fertigung_et", 5, True, pg(5)), ("netze", 5, True, pg(5)),
                ("leiterplatte", 5, False, WP),
                ("praxis_et", 7, True, "Praxisphase und Abschluss"), ("ba_et", 7, True, "Praxisphase und Abschluss"),
                ("kolloquium_et", 7, True, "Praxisphase und Abschluss")],
    ),
    dict(
        cid="90102", mhb="his_99102", quelle="his",
        studiengang="Bachelor Nachhaltige Elektrotechnik (BPO 2026)",
        meta=dict(name="Nachhaltige Elektrotechnik B.Eng.", fachbereich="Elektrotechnik und Informationstechnik",
                  standort=["Musterstadt"], abschluss="Bachelor of Engineering (B.Eng.)", abschluss_kurz="B.Eng.",
                  abschlussart="Bachelor", studienform="Vollzeit", regelstudienzeit_semester=7, ects_gesamt=210,
                  po_modulhandbuch="BPO 2026"),
        module=[("mathe1", 1, True, pg(1)), ("get1", 1, True, pg(1)), ("physik", 1, True, pg(1)),
                ("programmieren", 1, True, pg(1)), ("werkstoffe_net", 1, True, pg(1)), ("ne_ce", 1, True, pg(1)),
                ("mathe2", 2, True, pg(2)), ("get2", 2, True, pg(2)), ("digitaltechnik", 2, True, pg(2)),
                ("bauelemente", 2, True, pg(2)), ("wiss_arbeiten", 2, True, pg(2)),
                ("messtechnik", 3, True, pg(3)), ("analog", 3, True, pg(3)), ("lca", 3, True, pg(3)),
                ("regelungstechnik", 4, True, pg(4)), ("leistungselektronik", 4, True, pg(4)),
                ("ecodesign", 4, True, pg(4)), ("recht_dpp", 4, True, pg(4)),
                ("fertigung_net", 5, True, pg(5)), ("recycling", 5, True, pg(5)), ("reparatur", 5, True, pg(5)),
                ("leiterplatte", 5, False, WP),
                ("projekt_ce", 6, True, pg(6)),
                ("praxis_et", 7, True, "Praxisphase und Abschluss"), ("ba_net", 7, True, "Praxisphase und Abschluss"),
                ("kolloquium_et", 7, True, "Praxisphase und Abschluss")],
    ),
    dict(
        cid="90103", mhb="his_99103", quelle="his",
        studiengang="Bachelor Mechatronik (BPO 2026)",
        meta=dict(name="Mechatronik B.Eng.", fachbereich="Maschinenbau und Mechatronik",
                  standort=["Musterstadt"], abschluss="Bachelor of Engineering (B.Eng.)", abschluss_kurz="B.Eng.",
                  abschlussart="Bachelor", studienform="Vollzeit", regelstudienzeit_semester=7, ects_gesamt=210,
                  po_modulhandbuch="BPO 2026"),
        module=[("mathe1", 1, True, pg(1)), ("get1", 1, True, pg(1)), ("programmieren", 1, True, pg(1)),
                ("wiss_arbeiten", 1, True, pg(1)), ("tm1", 1, True, pg(1)), ("werkstofftechnik", 1, True, pg(1)),
                ("mathe2", 2, True, pg(2)), ("get2", 2, True, pg(2)), ("physik", 2, True, pg(2)),
                ("tm2", 2, True, pg(2)), ("konstruktion", 2, True, pg(2)),
                ("bauelemente", 3, True, pg(3)), ("messtechnik", 3, True, pg(3)), ("sensorik", 3, True, pg(3)),
                ("regelungstechnik", 4, True, pg(4)), ("antriebe", 4, True, pg(4)),
                ("automatisierung", 5, True, pg(5)), ("robotik", 5, True, pg(5)),
                ("praxis_mt", 7, True, "Praxisphase und Abschluss"), ("ba_mt", 7, True, "Praxisphase und Abschluss"),
                ("kolloquium_mt", 7, True, "Praxisphase und Abschluss")],
        # Testfall: Physik in Mechatronik nur anders formatiert (Aufzählungszeichen, Zeilenumbrüche, Trennung)
        formatvariante={"physik"},
    ),
    dict(
        cid="90104", mhb="his_99104", quelle="his",
        studiengang="Master Betriebswirtschaftslehre (MPO 2026)",
        meta=dict(name="Betriebswirtschaftslehre M.Sc.", fachbereich="Wirtschaftswissenschaften",
                  standort=["Beispielhausen"], abschluss="Master of Science (M.Sc.)", abschluss_kurz="M.Sc.",
                  abschlussart="Master", studienform="konsekutiv, Vollzeit", regelstudienzeit_semester=3,
                  ects_gesamt=90, po_modulhandbuch="MPO 2026"),
        module=[("strategie", 1, True, pg(1)), ("finanzierung", 1, True, pg(1)), ("marketing", 1, True, pg(1)),
                ("forschungsmethoden", 1, True, pg(1)), ("ethik_csr", 1, True, pg(1)),
                ("controlling", 2, True, pg(2)), ("scm", 2, True, pg(2)), ("digitale_transformation", 2, True, pg(2)),
                ("zirkulaere_gm", 2, False, WP),
                ("masterarbeit_bwl", 3, True, "Abschluss")],
    ),
    dict(
        cid="90105", mhb="doc_d90", quelle="pdf",
        studiengang="Master Soziale Arbeit (weiterbildend, berufsbegleitend)",
        meta=dict(name="Soziale Arbeit M.A. (weiterbildend, berufsbegleitend)",
                  fachbereich="Sozial- und Gesundheitswissenschaften", standort=["Beispielhausen"],
                  abschluss="Master of Arts (M.A.)", abschluss_kurz="M.A.", abschlussart="Master",
                  studienform="weiterbildend, berufsbegleitend", regelstudienzeit_semester=5, ects_gesamt=120,
                  po_modulhandbuch="MPO 2025"),
        module=[("theorien_ethik", 1, True, None), ("ungleichheit", 1, True, None),
                ("forschungsmethoden", 1, True, None),
                ("sozialpolitik", 2, True, None), ("beratung", 2, True, None), ("diversitaet", 2, True, None),
                ("sozialmanagement", 3, True, None), ("gesundheit", 3, True, None), ("sozialraum", 3, True, None),
                ("masterthesis_sa", 4, True, None)],
        # Testfall: im Studienverlaufsplan genannt, aber im PDF keine Modulbeschreibung gefunden
        nicht_gefunden=["Praxisforschungsprojekt"],
        kopfzeile="Modulhandbuch Master Soziale Arbeit (berufsbegleitend) – Stand: März 2026",
    ),
]


# ----------------------------------------------------------------------------------------------
# Hilfsfunktionen
# ----------------------------------------------------------------------------------------------

def email(person):
    """Fiktive Kontaktadresse aus dem Namen (nur für echte Personen)."""
    if person.get("title") is None:
        return f"pruefungsamt@{DOMAIN}"
    vorname, nachname = person["full_name"].split()[0], person["full_name"].split()[-1]
    ascii_name = unicodedata.normalize("NFKD", nachname.lower()).encode("ascii", "ignore").decode()
    return f"{vorname[0].lower()}.{ascii_name}@{DOMAIN}"


def letzte_aenderung(schluessel):
    """Deterministisches Datum der letzten Änderung (zwischen Anfang 2025 und Herbst 2026)."""
    tage = int(hashlib.sha256(schluessel.encode()).hexdigest(), 16) % 640
    return (date(2025, 1, 15) + timedelta(days=tage)).isoformat()


def formatvariante(text):
    """Gleicher Wortlaut, andere Formatierung: '-' statt '•', Zeilenumbrüche nach Sätzen, Silbentrennung."""
    if text is None:
        return None
    t = text.replace("• ", "- ").replace(". ", ".\n")
    return t.replace("Halbleiter", "Halb-\nleiter", 1)


def verwendungen_text(schluessel):
    """Feld verwendung_andere_studiengaenge (wie in HISinOne: alle Verwendungen, auch die eigene)."""
    zeilen = []
    for sg in STUDIENGAENGE:
        for k, _sem, pflicht, _gruppe in sg["module"]:
            if k == schluessel:
                art = "Pflichtmodul" if pflicht else "Wahlpflichtmodul"
                zeilen.append(f"{sg['meta']['name']} ({art})")
    return "\n".join(zeilen)


# ----------------------------------------------------------------------------------------------
# Module zusammensetzen
# ----------------------------------------------------------------------------------------------

def modul_his(sg, schluessel, sem, pflicht, gruppe, unit_id):
    d = M[schluessel]
    inh, qz = d["inh"], d["qz"]
    if schluessel in sg.get("formatvariante", set()):
        inh, qz = formatvariante(inh), formatvariante(qz)
    mv = P[d["mv"]]
    return {
        "modulbezeichnung": d["titel"],
        "modulnummer": d["nr"],
        "his_unit_id": str(unit_id),
        "credits": d["ects"],
        "workload_stunden": int(d["ects"] * 30),
        "studiensemester": f"{sem}. Semester",
        "empfohlenes_semester": str(sem),
        "ist_pflichtmodul": pflicht,
        "modulgruppe": gruppe,
        "modulverantwortung": mv,
        "lehrende": [P[x] for x in d["le"]],
        "kontakt_email": email(mv),
        "sprache": d.get("sprache"),
        "lehrformen": d["lf"],
        "max_teilnehmende": d.get("max_tn"),
        "voraussetzungen": d["vor"],
        "qualifikationsziele": qz,
        "inhalte": inh,
        "nachhaltigkeit": d.get("sdg"),
        "pruefungsformen": d["pf"],
        "literatur": d["lit"],
        "verwendung_andere_studiengaenge": verwendungen_text(schluessel),
        "interne_bemerkung": d.get("notiz"),
        "letzte_aenderung": letzte_aenderung(sg["cid"] + schluessel),
        "studiengang": sg["studiengang"],
    }


def modul_pdf(sg, schluessel, sem, pflicht, seite):
    d = M[schluessel]
    return {
        "modulbezeichnung": d["titel"],
        "seite": seite,
        "kopfzeile": sg["kopfzeile"],
        "credits": d["ects"],
        "workload_stunden": int(d["ects"] * 30),
        "studiensemester": f"{sem}. Sem.",
        "ist_pflichtmodul": pflicht,
        "modulverantwortung": P[d["mv"]],
        "lehrende": [P[x] for x in d["le"]],
        "lehrformen": d["lf"],
        "voraussetzungen": d["vor"],
        "qualifikationsziele": d["qz"],
        "inhalte": d["inh"],
        "pruefungsformen": d["pf"],
        "literatur": d["lit"],
        "studiengang": sg["studiengang"],
    }


def baue(ziel: Path):
    ziel.mkdir(parents=True, exist_ok=True)
    unit_id = 990001
    dateien = []
    for sg in STUDIENGAENGE:
        module = []
        seite = 4
        for schluessel, sem, pflicht, gruppe in sg["module"]:
            if sg["quelle"] == "his":
                module.append(modul_his(sg, schluessel, sem, pflicht, gruppe, unit_id))
                unit_id += 1
            else:
                module.append(modul_pdf(sg, schluessel, sem, pflicht, seite))
                seite += 2
        name = f"cid_{sg['cid']}_{sg['mhb']}.json"
        meta = {
            "course_id": sg["cid"],
            **{k: sg["meta"][k] for k in ("name", "fachbereich", "standort", "abschluss", "abschluss_kurz",
                                           "abschlussart", "studienform", "regelstudienzeit_semester",
                                           "ects_gesamt", "po_modulhandbuch")},
            "hochschule": HOCHSCHULE,
            "modulhandbuch_quelle": sg["quelle"],
            "his_id": sg["mhb"].split("_", 1)[1] if sg["quelle"] == "his" else None,
            "json_datei": name,
            "stand": STAND,
            "geteiltes_modulhandbuch_mit": [],
            "dummy": True,
            "hinweis": HINWEIS,
        }
        daten = {
            "studiengang": sg["studiengang"],
            "studiengang_meta": meta,
            "modules": module,
            "modules_not_found": sg.get("nicht_gefunden", []),
            "processed_modules": [m["modulbezeichnung"] for m in module],
        }
        (ziel / name).write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        dateien.append((name, len(module), sum(m["credits"] for m in module)))
    return dateien


if __name__ == "__main__":
    ziel = Path(sys.argv[1] if len(sys.argv) > 1 else "dummy_selection")
    for name, n, ects in baue(ziel):
        print(f"{name}: {n} Module, {ects:g} ECTS")
