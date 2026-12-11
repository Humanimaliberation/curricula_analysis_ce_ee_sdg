"""Ziel-Bezug und Konsistenzprüfungen der Anknüpfung (Schema v0.9).

Gilt für `ce.anknuepfung` und `sdg.anknuepfung`. Zum Einbau in das Build-Skript
des Dashboards; ersetzt dort die Prüfung des früheren Ausgabefelds `ziel_bezug`
gegen die Tabelle. Das Modell gibt `ziel_bezug` seit v0.9 nicht mehr aus.
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

ZITAT_SCHWELLE = 0.9  # Mindestähnlichkeit eines Andock-Zitats mit der Eingabe

# Eingriffstiefen, die nur bei bestimmten Bezugsstufen zulässig sind (Tiefe 4 "Schwerpunkt" nur bei bezug 3);
# alle übrigen Tiefen sind bei jeder Stufe zulässig. Das Dashboard leitet daraus seine Raster ab.
TIEFE_NUR_BEI_BEZUG = {4: (3,)}

# Feldnamen je Schema: (Codes der Strategien bzw. SDGs, Kompetenz- bzw. Handlungsfelder)
FELDER = {"ce": ("r_strategien", "handlungsfelder"), "sdg": ("ziele", "kompetenzfelder")}


def ziel_bezug(bezug: int | None, tiefe: int | None, fachuebergreifend: bool = False) -> int | None:
    """Bezug nach Umsetzung des Vorschlags.

    Identisch mit der Tabelle bis v0.8: max(bezug, tiefe); Stufe 5 nur bei
    fachübergreifendem Vorschlag von bezug 3 mit Tiefe 4 oder von bezug 4 mit Tiefe 3.
    Nicht bewertbare Module (bezug None) bleiben None, ohne Vorschlag gilt bezug.
    """
    if bezug is None:
        return None
    if tiefe is None:
        return bezug
    if fachuebergreifend and (bezug, tiefe) in {(3, 4), (4, 3)}:
        return 5
    return max(bezug, tiefe)


def tiefe_zulaessig(bezug: int, tiefe: int) -> bool:
    """Ob eine Eingriffstiefe bei dieser Bezugsstufe zulässig ist (siehe TIEFE_NUR_BEI_BEZUG)."""
    return bezug in TIEFE_NUR_BEI_BEZUG.get(tiefe, (bezug,))


def ziel_moeglich() -> dict:
    """Erreichbare Ziel-Bezüge je Ist-Bezug 0 bis 5 (ohne Vorschlag: Ziel = Ist), aus ziel_bezug() und
    tiefe_zulaessig(); z. B. {0: [0, 1, 2, 3], ..., 3: [3, 4, 5], ...}."""
    moeglich = {}
    for bezug in range(6):
        werte = {bezug}
        for tiefe in (1, 2, 3, 4):
            if tiefe_zulaessig(bezug, tiefe):
                werte.update(ziel_bezug(bezug, tiefe, fu) for fu in (False, True))
        moeglich[bezug] = sorted(werte)
    return moeglich


def _als_text(wert) -> str:
    if wert is None:
        return ""
    if isinstance(wert, (list, tuple)):
        return " ".join(_als_text(w) for w in wert)
    return str(wert)


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"[‐-―−]", "-", text)   # Bindestriche vereinheitlichen
    text = re.sub(r"[\"'„“”‚‘’«»]", "", text)            # Anführungszeichen entfernen
    text = re.sub(r"[•▪●◦·]", " ", text)                 # Aufzählungszeichen
    return re.sub(r"\s+", " ", text).strip(" .,;:")


def zitat_aehnlichkeit(zitat: str, quelle) -> float:
    """1.0, wenn das Zitat wörtlich (nach Normalisierung) vorkommt; sonst die beste
    Ähnlichkeit mit einem gleich langen Wortfenster der Quelle (0.0–1.0)."""
    z_woerter = _norm(zitat).split()
    q_woerter = _norm(_als_text(quelle)).split()
    if not z_woerter or not q_woerter:
        return 0.0
    z = " ".join(z_woerter)
    if z in " ".join(q_woerter):
        return 1.0
    n = len(z_woerter)
    return max(
        SequenceMatcher(None, z, " ".join(q_woerter[i:i + n])).ratio()
        for i in range(max(1, len(q_woerter) - n + 1))
    )


def pruefe_anknuepfung(objekt: dict, eingabe: dict, bewertbarkeit: str, schema: str) -> list[str]:
    """Konsistenzprüfungen für ein Objekt `ce` oder `sdg` samt `anknuepfung`.

    objekt:        das Objekt `ce` bzw. `sdg` aus der Modellausgabe
    eingabe:       Moduldaten mit "inhalte" und "qualifikationsziele" (Text oder Liste)
    bewertbarkeit: Wert des Feldes `bewertbarkeit`
    schema:        "ce" oder "sdg"
    Rückgabe:      Liste von Auffälligkeiten (leer = konsistent)
    """
    codes_feld, felder_feld = FELDER[schema]
    a = objekt.get("anknuepfung") or {}
    bezug, tiefe = objekt.get("bezug"), a.get("eingriffstiefe")
    ai = a.get("andock_inhalte") or []
    aq = a.get("andock_qualifikationsziele") or []
    codes, felder = a.get(codes_feld) or [], a.get(felder_feld) or []
    themenoffen = bewertbarkeit == "themenoffen"
    befunde: list[str] = []

    # Nicht bewertbare Module
    if bezug is None:
        if not themenoffen:
            befunde.append("bezug null, obwohl nicht themenoffen")
        if objekt.get("relevante_inhalte"):
            befunde.append("bezug null, aber relevante_inhalte belegt")
        if tiefe is not None:
            befunde.append("Vorschlag trotz bezug null")

    # Vorschlag ja/nein
    ohne = tiefe is None
    if ohne != (a.get("vorschlag") is None) or ohne != (not ai):
        befunde.append("eingriffstiefe, vorschlag und andock_inhalte widersprüchlich")
    if ohne and (codes or felder or aq or a.get("fachuebergreifend")):
        befunde.append("kein Vorschlag, aber Anknüpfungsfelder belegt")
    if not ohne and not codes:
        befunde.append(f"Vorschlag ohne anknuepfung.{codes_feld}")

    # Andockpunkte je Tiefe
    if tiefe in (1, 2, 3) and len(ai) != 1:
        befunde.append(f"Tiefe {tiefe}: genau ein Andock-Inhalt erwartet, {len(ai)} vorhanden")
    if tiefe in (1, 2) and aq:
        befunde.append(f"Tiefe {tiefe}: andock_qualifikationsziele müssen leer sein")
    if tiefe == 3 and len(aq) != 1:
        befunde.append(f"Tiefe 3: genau ein Andock-Ziel erwartet, {len(aq)} vorhanden")
    if tiefe == 4:
        if len(ai) < 2 or len(aq) < 2:
            befunde.append("Tiefe 4: mehrere Andock-Inhalte und -Ziele erwartet")
        if not tiefe_zulaessig(bezug, 4) or themenoffen:
            befunde.append("Tiefe 4 nur bei bezug 3 und nicht themenoffen zulässig")

    # Kompetenz- bzw. Handlungsfelder und Stufe 5
    if tiefe == 1 and felder:
        befunde.append(f"Tiefe 1: anknuepfung.{felder_feld} muss leer sein")
    if tiefe in (2, 3, 4) and not felder:
        befunde.append(f"Tiefe {tiefe}: anknuepfung.{felder_feld} leer")
    if a.get("fachuebergreifend") and (bezug, tiefe) not in {(3, 4), (4, 3)}:
        befunde.append("fachuebergreifend außerhalb der Fälle (bezug 3, Tiefe 4) und (bezug 4, Tiefe 3)")

    # Zitate gegen die Eingabe
    quelle_inhalte = eingabe.get("inhalte")
    if themenoffen:  # verbindliche Vorgaben können auch in den Qualifikationszielen stehen
        quelle_inhalte = [_als_text(eingabe.get("inhalte")), _als_text(eingabe.get("qualifikationsziele"))]
    for z in ai:
        if zitat_aehnlichkeit(z, quelle_inhalte) < ZITAT_SCHWELLE:
            befunde.append(f"Andock-Inhalt nicht in der Eingabe gefunden: „{z}“")
    for z in aq:
        if zitat_aehnlichkeit(z, eingabe.get("qualifikationsziele")) < ZITAT_SCHWELLE:
            befunde.append(f"Andock-Ziel nicht in der Eingabe gefunden: „{z}“")
    return befunde
