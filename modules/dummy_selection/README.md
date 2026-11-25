# Dummy-Modulhandbücher (fiktiv)

Beispielhafte Ausgangsdaten zum Vorführen der KreisEL-Pipeline. Studiengänge, Module, Personen und die
„Hochschule Musterstadt“ sind frei erfunden. Die Texte sind eigens formuliert und keinem realen
Modulhandbuch entnommen (geprüft: keine gemeinsame Folge von sieben Wörtern mit den Modulhandbüchern in
`modules/json`, `modules/selection` und `modules/demo_selection`). Die Modulhandbücher sind bewusst gekürzt und decken nicht alle ECTS der Regelstudienzeit ab.

Format und Dateinamen entsprechen `modules/selection/`. Jede Datei trägt `studiengang_meta.dummy = true`.

## Studiengänge

| Datei | Studiengang | Quelle | Module | Charakter |
|---|---|---|---|---|
| `cid_90101_his_99101.json` | Elektrotechnik B.Eng. | HIS | 24 | konventionell; Kreislaufwirtschaft allenfalls über Energieeffizienz |
| `cid_90102_his_99102.json` | Nachhaltige Elektrotechnik B.Eng. | HIS | 26 | viele Kreislaufmodule (Ökobilanz, Ecodesign, Recycling, Reparatur, Produktpass, Projekt) |
| `cid_90103_his_99103.json` | Mechatronik B.Eng. | HIS | 21 | eng verwandt, teilt Grundlagen- und Antriebsmodule |
| `cid_90104_his_99104.json` | Betriebswirtschaftslehre M.Sc. (konsekutiv) | HIS | 10 | gemischt: Kreislauflogistik, zirkuläre Geschäftsmodelle, CSR |
| `cid_90105_doc_d90.json` | Soziale Arbeit M.A. (weiterbildend) | PDF | 10 | Nachhaltigkeitsziele stark, Kreislaufwirtschaft kaum |

ECTS stehen in `credits`, unter anderem für die Gewichtung im Dashboard (von 2,5 bis 30 ECTS).

## Geteilte Module (Deduplizierung)

91 Modulvorkommen ergeben 62 Bewertungseinheiten (`_modulindex.py`):

- **In allen drei Bachelorstudiengängen (10 Module):** Mathematik 1 und 2, Grundlagen der Elektrotechnik 1 und 2, Physik, Grundlagen der Programmierung, Wissenschaftliches Arbeiten und Präsentieren, Elektronische Bauelemente, Messtechnik, Regelungstechnik.
  - Dieselbe Modulnummer, teils in anderen Semestern.
- **In beiden Elektrotechnik-Studiengängen (6 Module):** Digitaltechnik, Analoge Schaltungstechnik, Leistungselektronik, Leiterplattenentwurf (Wahlpflicht), Praxisphase, Kolloquium.
- **In Elektrotechnik und Mechatronik (2 Module):** Elektrische Antriebe, Automatisierungstechnik.
- **In beiden Masterstudiengängen (1 Modul):** Empirische Forschungsmethoden.
  - Fachbereichsübergreifend und quellenübergreifend: im BWL-Master aus HIS, im Master Soziale Arbeit aus dem PDF.

## Testfälle

| Fall | Wo | Gedachte Wirkung (die Einstufung trifft das LLM) |
|---|---|---|
| Nur die Formatierung weicht ab | Physik in Mechatronik („-“ statt „•“, Zeilenumbrüche, „Halb-⏎leiter“) | Dieselbe `inhalt_id` wie in den Elektrotechnik-Studiengängen. |
| Varianten mit gleichem Titel und leicht erweitertem Text | Werkstoffe der Elektrotechnik, Elektronikfertigung und AVT, Bachelorarbeit (Elektrotechnik vs. Nachhaltige Elektrotechnik) | Getrennte Bewertung; im Dashboard unter „Ähnliche Fassungen“. Zeigt, wie ein zusätzlicher Inhaltspunkt bzw. eine verbindliche Vorgabe die Einstufung verändert. |
| Themenoffen ohne Vorgaben | Praxisphase, Bachelorarbeit (Elektrotechnik, Mechatronik), Masterarbeiten | nicht bewertbar bzw. kein CE-Bezug |
| Themenoffen mit verbindlichen Vorgaben | Projekt Circular Electronics, Bachelorarbeit (Nachhaltige Elektrotechnik) | Bewertung anhand der Vorgaben |
| Knappe Beschreibung | Energieversorgungsnetze | Bewertbarkeit „eingeschränkt“ |
| Ohne Beschreibung | Kolloquium (Mechatronik) | Wird nicht ans LLM gesendet. |
| Modul nicht gefunden | Praxisforschungsprojekt (Soziale Arbeit, `modules_not_found`) | Im Dashboard als „nicht erfasst“ |
| Selbstauskunft und Inhalt passen nicht zusammen | Marketing Management, Energieversorgungsnetze (SDG laut `nachhaltigkeit` ohne Entsprechung im Text) | Die LLM-Einstufung bleibt unbeeinflusst. |
| Unerwartete Kreislaufbezüge | Sozialraumorientierung (Repair-Cafés, Leihbörsen), Sozialmanagement (Beschaffung, Ausstattung), Supply Chain Management (Rücknahme von Elektroaltgeräten) | Bezug bzw. Anknüpfungspunkt außerhalb der Technik |

## Whitelist: was ans LLM geht

Ans LLM gehen nur `modul_id` (= `inhalt_id`), `modulbezeichnung`, `inhalte` und `qualifikationsziele`. Alle
übrigen Felder bleiben in Schritt 1 zurück und werden in Schritt 3 wieder angereichert. Einige davon sind
absichtlich enthalten, weil sie die Bewertung verzerren würden oder personenbezogen sind:

| Feld | Warum nicht ans LLM |
|---|---|
| `nachhaltigkeit` | Selbstauskunft zu SDGs, teils ohne Entsprechung im Text; würde die Einstufung beeinflussen. |
| `interne_bemerkung` | Z. B. „wird bei der Reakkreditierung als Nachhaltigkeitsmodul gemeldet“; würde die Einstufung beeinflussen. |
| `verwendung_andere_studiengaenge`, `studiengang`, `modulgruppe`, Semester | Kontext des Studiengangs; die Bewertung soll kontextfrei sein. |
| `modulverantwortung`, `lehrende`, `kontakt_email` | Personenbezogene Daten. Die Namen sind fiktiv, die Domain ist reserviert (`.example`). |
| `sprache`, `max_teilnehmende`, `letzte_aenderung`, `kopfzeile`, `seite`, `literatur`, … | Organisatorisch, für die Bewertung irrelevant. |

## Aufruf

Den Ordner nach `modules/dummy_selection/` legen, dann:

```bash
python run.py --run-tag demo --modules modules/dummy_selection --dedup \
              --prompt prompts/prompt_ce_v0_10_2.md prompts/prompt_sdg_v0_10_2.md --model <modell> \
              --dashboard-title "KreisEL – Demo mit fiktiven Modulhandbüchern"
```

Ohne `--dedup` werden alle 91 Modulvorkommen bewertet (11 Chunks statt 7). So lässt sich die
Reliabilität an den Mehrfachbewertungen zeigen (`scripts/_reliabilitaet.py`).
