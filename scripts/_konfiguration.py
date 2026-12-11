"""
Hochschulprofil und Codelisten für die Schritte 1 bis 4.

- hochschulprofil.toml (Repo-Root): alles Hochschulspezifische, d. h. Name, Titel des Dashboards,
  LLM-Endpunkt und Modell, Aufbau der Dateinamen, studiengangsübergreifende Modulnummern, Kennungen der
  Studiengänge und Fachbereiche mit Kürzeln. Ein anderes Profil wählt die Umgebungsvariable
  HOCHSCHULPROFIL (run.py --hochschulprofil setzt sie für alle Schritte). Fehlt die Datei, gelten
  neutrale Standards.
- prompts/codelisten.toml: Bezeichnungen der Codes, Bezugsstufen, Eingriffstiefen und Bewertbarkeiten;
  gehört zu den Prompts. Schritt 3 (CSV), Schritt 4 (Prüfung) und das Dashboard lesen nur von hier.

Beide Dateien sind TOML (ab Python 3.11 mit tomllib aus der Standardbibliothek, davor mit dem Paket
tomli, siehe requirements.txt). Sie werden beim Laden geprüft: Unbekannte Einträge, ungültige reguläre
Ausdrücke und doppelte Kürzel brechen mit einer Meldung ab, die Datei und Eintrag nennt.

Als Skript zeigt es das geladene Profil und gleicht die Codelisten mit den Prompts ab (Standard: die
Prompts zur Version in codelisten.toml, z. B. prompts/prompt_*_v0_10_2.md):
  python scripts/_konfiguration.py [--hochschulprofil <Datei>] [--prompts <Prompt-Dateien>]
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from functools import lru_cache
from pathlib import Path

try:
    import tomllib                     # Python >= 3.11
except ModuleNotFoundError:            # pragma: no cover - ältere Python-Versionen
    try:
        import tomli as tomllib
    except ModuleNotFoundError:
        tomllib = None

from _common import REPO_ROOT

# 11.12.26: (Claude) v0.1 - Erste Fassung (Hochschulprofil, Codelisten, Abgleich mit den Prompts)

UMGEBUNG_PROFIL = "HOCHSCHULPROFIL"                    # Umgebungsvariable für ein anderes Profil
DATEI_PROFIL = REPO_ROOT / "hochschulprofil.toml"
DATEI_CODELISTEN = REPO_ROOT / "prompts" / "codelisten.toml"

TITEL_STANDARD = "Modulbewertung"
MODELL_STANDARD = "gpt-6-luna"


class KonfigurationsFehler(Exception):
    """Fehler in hochschulprofil.toml oder codelisten.toml (Meldung nennt Datei und Eintrag)."""


# ============================================================
# HILFSFUNKTIONEN
# ============================================================

def _lies_toml(pfad: Path) -> dict:
    if tomllib is None:
        raise KonfigurationsFehler("Zum Lesen von TOML-Dateien braucht Python vor 3.11 das Paket tomli "
                                   "(pip install -r requirements.txt).")
    try:
        with open(pfad, "rb") as f:
            return tomllib.load(f)
    except OSError as e:
        raise KonfigurationsFehler(f"{pfad}: nicht lesbar ({e})") from e
    except tomllib.TOMLDecodeError as e:
        raise KonfigurationsFehler(f"{pfad}: kein gültiges TOML ({e})") from e


def _tabelle(wert, wo, pfad, erlaubt):
    """Prüft, dass wert eine Tabelle ist und nur erlaubte Einträge hat; gibt sie zurück ({} bei None)."""
    if wert is None:
        return {}
    if not isinstance(wert, dict):
        raise KonfigurationsFehler(f"{pfad}: {wo} muss eine Tabelle sein")
    unbekannt = sorted(set(wert) - set(erlaubt))
    if unbekannt:
        raise KonfigurationsFehler(f"{pfad}: unbekannte Einträge in {wo}: {', '.join(unbekannt)} "
                                   f"(erlaubt: {', '.join(erlaubt)})")
    return wert


def _text(wert, wo, pfad, pflicht=False):
    if wert is None or (isinstance(wert, str) and not wert.strip()):
        if pflicht:
            raise KonfigurationsFehler(f"{pfad}: {wo} fehlt")
        return None
    if not isinstance(wert, str):
        raise KonfigurationsFehler(f"{pfad}: {wo} muss ein Text sein")
    return wert.strip()


def _wahr(wert, wo, pfad):
    if wert is None:
        return False
    if not isinstance(wert, bool):
        raise KonfigurationsFehler(f"{pfad}: {wo} muss true oder false sein")
    return wert


def _texte(wert, wo, pfad):
    if wert is None:
        return []
    if not isinstance(wert, list) or not all(isinstance(w, str) and w.strip() for w in wert):
        raise KonfigurationsFehler(f"{pfad}: {wo} muss eine Liste von Texten sein")
    return [w.strip() for w in wert]


def _regex(wert, wo, pfad):
    wert = _text(wert, wo, pfad)
    if wert is None:
        return None
    try:
        return re.compile(wert)
    except re.error as e:
        raise KonfigurationsFehler(f"{pfad}: {wo} ist kein gültiger regulärer Ausdruck ({e})") from e


def _treffer(muster, text):
    """Erste Klammergruppe des ersten Treffers (re.search), ohne Gruppe der ganze Treffer; sonst None."""
    if muster is None or not text:
        return None
    t = muster.search(text)
    if not t:
        return None
    return t.group(1) if muster.groups else t.group(0)


def kuerzel_fuer_links(kuerzel: str) -> str:
    """Kürzel ohne Sonderzeichen und klein, wie in Links des Dashboards (E&I -> ei, I&N -> in)."""
    t = kuerzel.casefold().replace("&", "")
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


# ============================================================
# HOCHSCHULPROFIL
# ============================================================

def setze_hochschulprofil(pfad) -> None:
    """Wählt ein anderes Profil (für --hochschulprofil): setzt die Umgebungsvariable, damit auch
    Unterprozesse es verwenden, und leert den Zwischenspeicher."""
    os.environ[UMGEBUNG_PROFIL] = str(Path(pfad).resolve())
    hochschulprofil.cache_clear()


def profil_pfad() -> Path:
    return Path(os.environ.get(UMGEBUNG_PROFIL) or DATEI_PROFIL)


@lru_cache(maxsize=None)
def hochschulprofil() -> dict:
    """
    Lädt und prüft das Hochschulprofil (siehe hochschulprofil.toml). Rückgabe mit Standardwerten:
      datei, hochschule, titel, llm_base_url, llm_modell,
      studiengang_muster, dokument_muster, strukturiert_muster, modulnummer_global (re.Pattern oder None),
      kennungen [{name, felder, dateiname, link, auswahl}], fachbereiche [{name, kuerzel, aliase}]
    """
    pfad = profil_pfad()
    if pfad.is_file():
        roh = _lies_toml(pfad)
    elif os.environ.get(UMGEBUNG_PROFIL):
        raise KonfigurationsFehler(f"Hochschulprofil nicht gefunden: {pfad} "
                                   f"(Umgebungsvariable {UMGEBUNG_PROFIL} bzw. --hochschulprofil)")
    else:
        roh, pfad = {}, None

    _tabelle(roh, "der obersten Ebene", pfad,
             ("hochschule", "dashboard", "llm", "dateinamen", "module", "kennungen", "fachbereiche"))
    hs = _tabelle(roh.get("hochschule"), "[hochschule]", pfad, ("name",))
    db = _tabelle(roh.get("dashboard"), "[dashboard]", pfad, ("titel",))
    llm = _tabelle(roh.get("llm"), "[llm]", pfad, ("base_url", "modell"))
    dn = _tabelle(roh.get("dateinamen"), "[dateinamen]", pfad, ("studiengang", "dokument", "strukturiert"))
    mo = _tabelle(roh.get("module"), "[module]", pfad, ("modulnummer_global",))

    profil = {
        "datei": str(pfad) if pfad else None,
        "hochschule": _text(hs.get("name"), "[hochschule] name", pfad),
        "titel": _text(db.get("titel"), "[dashboard] titel", pfad) or TITEL_STANDARD,
        "llm_base_url": _text(llm.get("base_url"), "[llm] base_url", pfad),
        "llm_modell": _text(llm.get("modell"), "[llm] modell", pfad) or MODELL_STANDARD,
        "studiengang_muster": _regex(dn.get("studiengang"), "[dateinamen] studiengang", pfad),
        "dokument_muster": _regex(dn.get("dokument"), "[dateinamen] dokument", pfad),
        "strukturiert_muster": _regex(dn.get("strukturiert"), "[dateinamen] strukturiert", pfad),
        "modulnummer_global": _regex(mo.get("modulnummer_global"), "[module] modulnummer_global", pfad),
        "kennungen": [],
        "fachbereiche": [],
    }

    kennungen = roh.get("kennungen") or []
    if not isinstance(kennungen, list):
        raise KonfigurationsFehler(f"{pfad}: kennungen muss als [[kennungen]] angegeben werden")
    for nr, k in enumerate(kennungen, start=1):
        wo = f"[[kennungen]] Nr. {nr}"
        k = _tabelle(k, wo, pfad, ("name", "felder", "dateiname", "link", "auswahl"))
        eintrag = {"name": _text(k.get("name"), wo + " name", pfad, pflicht=True),
                   "felder": _texte(k.get("felder"), wo + " felder", pfad),
                   "dateiname": _wahr(k.get("dateiname"), wo + " dateiname", pfad),
                   "link": _wahr(k.get("link"), wo + " link", pfad),
                   "auswahl": _wahr(k.get("auswahl"), wo + " auswahl", pfad)}
        if eintrag["dateiname"] and profil["studiengang_muster"] is None:
            raise KonfigurationsFehler(f"{pfad}: {wo} ({eintrag['name']}): dateiname = true braucht "
                                       "[dateinamen] studiengang")
        profil["kennungen"].append(eintrag)
    namen = [k["name"] for k in profil["kennungen"]]
    if len(set(namen)) < len(namen):
        raise KonfigurationsFehler(f"{pfad}: Kennungen mit gleichem Namen: {namen}")
    if sum(k["link"] for k in profil["kennungen"]) > 1:
        raise KonfigurationsFehler(f"{pfad}: link = true darf höchstens eine Kennung haben")

    fachbereiche = roh.get("fachbereiche") or []
    if not isinstance(fachbereiche, list):
        raise KonfigurationsFehler(f"{pfad}: fachbereiche muss als [[fachbereiche]] angegeben werden")
    gesehen, kuerzel = {}, {}
    for nr, f in enumerate(fachbereiche, start=1):
        wo = f"[[fachbereiche]] Nr. {nr}"
        f = _tabelle(f, wo, pfad, ("name", "kuerzel", "aliase"))
        eintrag = {"name": _text(f.get("name"), wo + " name", pfad, pflicht=True),
                   "kuerzel": _text(f.get("kuerzel"), wo + " kuerzel", pfad),
                   "aliase": _texte(f.get("aliase"), wo + " aliase", pfad)}
        for n in [eintrag["name"]] + eintrag["aliase"]:
            if n in gesehen:
                raise KonfigurationsFehler(f"{pfad}: „{n}“ steht bei mehreren Fachbereichen ({gesehen[n]}, {wo})")
            gesehen[n] = wo
        if eintrag["kuerzel"]:
            schluessel = kuerzel_fuer_links(eintrag["kuerzel"])
            if not schluessel:
                raise KonfigurationsFehler(f"{pfad}: {wo} kuerzel „{eintrag['kuerzel']}“ braucht Buchstaben oder Ziffern")
            if schluessel in kuerzel:
                raise KonfigurationsFehler(f"{pfad}: Kürzel „{eintrag['kuerzel']}“ ({wo}) ergibt in Links dasselbe "
                                           f"wie bei {kuerzel[schluessel]} ({schluessel})")
            kuerzel[schluessel] = wo
        profil["fachbereiche"].append(eintrag)

    return profil


def zerlege_dateiname(stamm: str) -> tuple:
    """Dateistamm (ohne .json) -> (Kennung des Studiengangs oder None, Kennung des Dokuments oder None)
    nach [dateinamen] im Hochschulprofil."""
    p = hochschulprofil()
    return _treffer(p["studiengang_muster"], stamm), _treffer(p["dokument_muster"], stamm)


def ist_strukturiert(dokument: str | None) -> bool:
    """True, wenn das Dokument aus dem Campus-Management-System stammt ([dateinamen] strukturiert);
    ohne Muster gelten alle Dokumente als strukturiert."""
    muster = hochschulprofil()["strukturiert_muster"]
    return True if muster is None else bool(dokument and muster.search(dokument))


def fachbereich_name(name: str | None) -> str | None:
    """Einheitlicher Name eines Fachbereichs (Aliase aufgelöst)."""
    if not name:
        return name
    for f in hochschulprofil()["fachbereiche"]:
        if name == f["name"] or name in f["aliase"]:
            return f["name"]
    return name


def fachbereich_kuerzel(name: str | None) -> str | None:
    for f in hochschulprofil()["fachbereiche"]:
        if name == f["name"]:
            return f["kuerzel"]
    return None


def llm_base_url(angabe: str | None = None) -> str | None:
    """Endpunkt für Schritt 2: --base-url, dann OPENAI_API_BASE_URL, dann Profil; None = OpenAI-Standard."""
    return angabe or os.environ.get("OPENAI_API_BASE_URL") or hochschulprofil()["llm_base_url"]


def llm_modell(angabe: str | None = None) -> str:
    return angabe or hochschulprofil()["llm_modell"]


# ============================================================
# CODELISTEN
# ============================================================

@lru_cache(maxsize=None)
def codelisten(pfad=None) -> dict:
    """
    Lädt und prüft prompts/codelisten.toml. Rückgabe:
      datei, schema,
      bezug {verbindlich_ab, kurz [6], lang [6]},
      eingriffstiefe {kurz, lang, aenderung} je Liste mit 5 Einträgen (Index = Tiefe, Index 0 None),
      bewertbarkeit {Wert: Bezeichnung},
      listen {Kürzel: {id, feld, objekt, name, dativ, kurz, code, code_kurz, sonstiges, codes {int: Text}, min, max}}
    """
    pfad = Path(pfad) if pfad else DATEI_CODELISTEN
    roh = _lies_toml(pfad)
    _tabelle(roh, "der obersten Ebene", pfad, ("schema", "bezug", "eingriffstiefe", "bewertbarkeit", "listen"))

    bezug = _tabelle(roh.get("bezug"), "[bezug]", pfad, ("verbindlich_ab", "stufen"))
    stufen = bezug.get("stufen") or []
    if len(stufen) != 6:
        raise KonfigurationsFehler(f"{pfad}: [[bezug.stufen]] braucht genau 6 Einträge (Stufen 0 bis 5), "
                                   f"gefunden: {len(stufen)}")
    stufen = [_tabelle(s, f"[[bezug.stufen]] Nr. {i + 1}", pfad, ("kurz", "lang")) for i, s in enumerate(stufen)]
    verbindlich = bezug.get("verbindlich_ab")
    if isinstance(verbindlich, bool) or not isinstance(verbindlich, int) or not 1 <= verbindlich <= 5:
        raise KonfigurationsFehler(f"{pfad}: [bezug] verbindlich_ab muss eine Stufe von 1 bis 5 sein")

    tiefe = _tabelle(roh.get("eingriffstiefe"), "[eingriffstiefe]", pfad, ("stufen",))
    tiefen = tiefe.get("stufen") or []
    if len(tiefen) != 4:
        raise KonfigurationsFehler(f"{pfad}: [[eingriffstiefe.stufen]] braucht genau 4 Einträge (Tiefen 1 bis 4), "
                                   f"gefunden: {len(tiefen)}")
    tiefen = [_tabelle(s, f"[[eingriffstiefe.stufen]] Nr. {i + 1}", pfad, ("kurz", "lang", "aenderung"))
              for i, s in enumerate(tiefen)]

    bewertbarkeit = _tabelle(roh.get("bewertbarkeit"), "[bewertbarkeit]", pfad,
                             ("vollstaendig", "eingeschraenkt", "themenoffen", "ohne_beschreibung"))
    for k in ("vollstaendig", "eingeschraenkt", "themenoffen", "ohne_beschreibung"):
        _text(bewertbarkeit.get(k), f"[bewertbarkeit] {k}", pfad, pflicht=True)

    ergebnis = {
        "datei": str(pfad),
        "schema": _text(roh.get("schema"), "schema", pfad),
        "bezug": {"verbindlich_ab": verbindlich,
                  "kurz": [_text(s.get("kurz"), f"[[bezug.stufen]] Nr. {i + 1} kurz", pfad, pflicht=True)
                           for i, s in enumerate(stufen)],
                  "lang": [_text(s.get("lang"), f"[[bezug.stufen]] Nr. {i + 1} lang", pfad, pflicht=True)
                           for i, s in enumerate(stufen)]},
        "eingriffstiefe": {k: [None] + [_text(s.get(k), f"[[eingriffstiefe.stufen]] Nr. {i + 1} {k}", pfad, pflicht=True)
                                        for i, s in enumerate(tiefen)]
                           for k in ("kurz", "lang", "aenderung")},
        "bewertbarkeit": {k: v.strip() for k, v in bewertbarkeit.items()},
        "listen": {},
    }

    listen = roh.get("listen")
    if not isinstance(listen, dict) or not listen:
        raise KonfigurationsFehler(f"{pfad}: keine Codelisten ([listen.<kürzel>])")
    for lid, l in listen.items():
        wo = f"[listen.{lid}]"
        if not re.fullmatch(r"[a-z][a-z0-9]*", lid):
            raise KonfigurationsFehler(f"{pfad}: Kürzel {lid!r} der Liste: nur Kleinbuchstaben und Ziffern")
        l = _tabelle(l, wo, pfad, ("feld", "name", "dativ", "kurz", "code", "code_kurz", "sonstiges", "codes"))
        feld = _text(l.get("feld"), wo + " feld", pfad, pflicht=True)
        if not re.fullmatch(r"[a-z_]+\.[a-z_]+", feld):
            raise KonfigurationsFehler(f"{pfad}: {wo} feld muss die Form objekt.feld haben (z. B. ce.r_strategien)")
        formate = {}
        for k in ("code", "code_kurz"):
            formate[k] = _text(l.get(k), f"{wo} {k}", pfad) or "{}"
            if formate[k].count("{}") != 1:
                raise KonfigurationsFehler(f"{pfad}: {wo} {k} muss genau einmal {{}} enthalten (Platzhalter für die Zahl)")
        codes = l.get("codes")
        if not isinstance(codes, dict) or not codes:
            raise KonfigurationsFehler(f"{pfad}: {wo} braucht Codes ([listen.{lid}.codes])")
        try:
            codes = {int(c): _text(n, f"{wo} Code {c}", pfad, pflicht=True) for c, n in codes.items()}
        except ValueError as e:
            raise KonfigurationsFehler(f"{pfad}: {wo}: Codes müssen ganze Zahlen sein") from e
        if sorted(codes) != list(range(min(codes), max(codes) + 1)):
            raise KonfigurationsFehler(f"{pfad}: {wo}: Codes müssen lückenlos aufeinander folgen, gefunden {sorted(codes)}")
        sonstiges = l.get("sonstiges")
        if sonstiges is not None and (isinstance(sonstiges, bool) or sonstiges not in codes):
            raise KonfigurationsFehler(f"{pfad}: {wo} sonstiges muss einer der Codes sein")
        ergebnis["listen"][lid] = {
            "id": lid, "feld": feld, "objekt": feld.split(".")[0],
            "name": _text(l.get("name"), wo + " name", pfad, pflicht=True),
            "dativ": _text(l.get("dativ"), wo + " dativ", pfad) or _text(l.get("name"), wo + " name", pfad),
            "kurz": _text(l.get("kurz"), wo + " kurz", pfad, pflicht=True),
            "code": formate["code"], "code_kurz": formate["code_kurz"],
            "sonstiges": sonstiges, "codes": dict(sorted(codes.items())),
            "min": min(codes), "max": max(codes),
        }
    return ergebnis


def code_bezeichnung(liste: dict, code: int) -> str:
    """Code mit Bezeichnung, z. B. "R8 Recycle (Recyceln)" oder "6 Instandhaltung, Reparatur und Aufbereitung"."""
    name = liste["codes"].get(code)
    text = liste["code"].replace("{}", str(code))
    return f"{text} {name}" if name else text


# ============================================================
# ABGLEICH MIT DEN PROMPTS
# ============================================================

_UEBERSCHRIFT = re.compile(r"^(#{1,6})\s+(.*)$")
_CODEZEILE = re.compile(r"^\s*[-*]\s*`(\d+)`\s*:\s*(.*)$")


def _woerter(text: str) -> set:
    return set(re.findall(r"\w+", text.casefold()))


def _codezeilen(prompt_text: str, feld: str) -> dict:
    """
    Zeilen "- `N`: ..." in den Abschnitten eines Prompts, deren Überschrift das Feld nennt: zuerst
    Überschriften mit `objekt.feld` (z. B. `ce.handlungsfelder`), sonst mit `feld`. Ein Abschnitt reicht
    bis zur nächsten Überschrift gleicher oder höherer Ebene. Rückgabe: {Code: Zeilentext}.
    """
    zeilen = prompt_text.replace("\r\n", "\n").split("\n")
    ueberschriften = [(i, len(t.group(1)), t.group(2)) for i, z in enumerate(zeilen) if (t := _UEBERSCHRIFT.match(z))]
    kurz = feld.split(".")[-1]
    for gesucht in (f"`{feld}`", f"`{kurz}`"):
        treffer = [(i, ebene) for i, ebene, text in ueberschriften if gesucht in text]
        codes = {}
        for i, ebene in treffer:
            ende = next((j for j, e, _ in ueberschriften if j > i and e <= ebene), len(zeilen))
            for z in zeilen[i + 1:ende]:
                t = _CODEZEILE.match(z)
                if t:
                    codes.setdefault(int(t.group(1)), t.group(2))
        if codes:
            return codes
    return {}


def pruefe_codelisten(listen: dict, prompts) -> tuple:
    """
    Gleicht die Codelisten mit Prompt-Texten ab: prompts = [(Name, Text)]. Je Liste zählen die Prompts,
    die Codezeilen zu ihrem Feld enthalten (siehe _codezeilen). Gemeldet wird, wenn ein Code dort fehlt,
    der Prompt einen Code mehr hat oder nicht alle Wörter der Bezeichnung in der Zeile des Codes stehen.
    Rückgabe: (meldungen, geprüfte Listen, nicht prüfbare Listen)
    """
    meldungen, geprueft, ohne = [], [], []
    for l in listen.values():
        gefunden = [(name, z) for name, text in prompts if (z := _codezeilen(text, l["feld"]))]
        if not gefunden:
            ohne.append(l["name"])
            continue
        geprueft.append(l["name"])
        for name, zeilen in gefunden:
            for code in sorted(set(zeilen) - set(l["codes"])):
                meldungen.append(f"{l['name']}: {name} hat Code {code} ({zeilen[code][:60]}), die Codeliste nicht")
            for code, bezeichnung in l["codes"].items():
                if code not in zeilen:
                    meldungen.append(f"{l['name']}: Code {code} „{bezeichnung}“ fehlt in {name}")
                elif not _woerter(bezeichnung) <= _woerter(zeilen[code]):
                    fehlend = sorted(_woerter(bezeichnung) - _woerter(zeilen[code]))
                    meldungen.append(f"{l['name']}: Code {code} „{bezeichnung}“ passt nicht zu {name} "
                                     f"(dort ohne: {', '.join(fehlend)})")
    return meldungen, geprueft, ohne


# ============================================================
# AUFRUF ALS SKRIPT
# ============================================================

def _beschreibung(profil: dict) -> str:
    def muster(m):
        return m.pattern if m is not None else "–"
    zeilen = [
        f"Hochschulprofil: {profil['datei'] or 'keines (neutrale Standards)'}",
        f"  Hochschule:          {profil['hochschule'] or '–'}",
        f"  Titel:               {profil['titel']}",
        f"  LLM-Endpunkt:        {llm_base_url() or 'Standard der OpenAI-Bibliothek'}"
        + ("  (aus OPENAI_API_BASE_URL)" if os.environ.get("OPENAI_API_BASE_URL") else ""),
        f"  Modell:              {profil['llm_modell']}",
        f"  Dateinamen:          Studiengang {muster(profil['studiengang_muster'])}, "
        f"Dokument {muster(profil['dokument_muster'])}, strukturiert {muster(profil['strukturiert_muster'])}",
        f"  Modulnummern global: {muster(profil['modulnummer_global'])}",
        "  Kennungen:           " + (", ".join(
            k["name"] + (" (" + ", ".join(t for t, an in (("Link", k["link"]), ("Auswahl", k["auswahl"]),
                                                          ("Dateiname", k["dateiname"])) if an) + ")"
                         if k["link"] or k["auswahl"] or k["dateiname"] else "")
            for k in profil["kennungen"]) or "keine"),
        f"  Fachbereiche:        {len(profil['fachbereiche'])}",
    ]
    zeilen += [f"    {f['kuerzel'] or '–':<5} {f['name']}" + (f"  (auch: {'; '.join(f['aliase'])})" if f["aliase"] else "")
               for f in profil["fachbereiche"]]
    return "\n".join(zeilen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--hochschulprofil", metavar="DATEI", help=f"anderes Profil (Standard: {DATEI_PROFIL})")
    parser.add_argument("--codelisten", metavar="DATEI", help=f"andere Codelisten (Standard: {DATEI_CODELISTEN})")
    parser.add_argument("--prompts", nargs="+", metavar="DATEI",
                        help="Prompts für den Abgleich (Standard: prompts/prompt_*_v<schema>.md)")
    args = parser.parse_args()
    try:
        if args.hochschulprofil:
            setze_hochschulprofil(args.hochschulprofil)
        print(_beschreibung(hochschulprofil()))
        cl = codelisten(args.codelisten)
    except KonfigurationsFehler as e:
        sys.exit(f"FEHLER: {e}")
    print(f"\nCodelisten: {cl['datei']} (Schema {cl['schema'] or '?'})")
    for l in cl["listen"].values():
        print(f"  {l['id']:<3} {l['name']:<22} {l['feld']:<26} Codes {l['min']}–{l['max']}"
              + (f", Sonstiges {l['sonstiges']}" if l["sonstiges"] is not None else ""))
    prompt_dateien = args.prompts
    if not prompt_dateien and cl["schema"]:
        version = "v" + cl["schema"].lstrip("v").replace(".", "_")          # v0.10.2 -> v0_10_2
        prompt_dateien = sorted(str(p) for p in (REPO_ROOT / "prompts").glob(f"prompt_*_{version}.md"))
    if prompt_dateien:
        texte = [(os.path.basename(p), Path(p).read_bytes().decode("utf-8")) for p in prompt_dateien]
        meldungen, geprueft, ohne = pruefe_codelisten(cl["listen"], texte)
        print(f"\nAbgleich mit {', '.join(n for n, _ in texte)}: {len(geprueft)} Listen geprüft"
              + (f", ohne Codezeilen in den Prompts: {', '.join(ohne)}" if ohne else ""))
        for m in meldungen:
            print(f"WARNUNG: {m}")
        if not meldungen:
            print("Bezeichnungen und Codes stimmen mit den Prompts überein.")
        sys.exit(1 if meldungen else 0)
