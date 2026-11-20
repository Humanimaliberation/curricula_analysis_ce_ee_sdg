# Modulhandbuch Auswertung

Wertet Modulhandbücher in JSON Format mittels LLM (OpenAI-API kompatibel) aus und erstellt daraus angereicherte Module sowie Dashboards.

Bewertet wird mithilfe zweier Prompts (optional erweiterbar):
  1. **CE** (Circular Economy) + **E&E-Industrie**
  2. **SDG** (Sustainable Development Goals der UN)

Für jeden der drei Bereiche werden Ist-Zustände der Module erfasst und bewertet.
Für CE und SDG werden zudem Anknüpfungspunkte zu den jeweiligen Themenbereichen erfasst.


# Workflow

##########

## Projekt Struktur

```
run.py                     # ein Aufruf für den kompletten Durchlauf
README.md
requirements.txt           # pip install -r requirements.txt
scripts/
  _common.py                # gemeinsame Hilfsfunktionen (REPO_ROOT, -i/--input-Handling, ...)
  _modulindex.py            # Inhaltskennung inhalt_id, Verwendungen, Dokument-Aliase, Varianten (auch als Skript: Kennzahlen)
  _reliabilitaet.py         # Reliabilität aus Mehrfachbewertungen bzw. Vergleich zweier Läufe (ohne API-Kosten)
  00_auswahl_modulhandbuecher.py
  01_preprocess.py
  02_process.py
  02_batch.py               # Alternative zu 02_process.py über die Batch API (asynchron, ca. 50 % günstiger)
  03_postprocess.py
  04_dashboard.py
  anknuepfung_v0_9.py
modules/
  json/                     # Modulhandbuch-JSONs (aus HISinOne und aus PDFs extrahiert)
  selection/                # kuratierte Auswahl je Studiengang (00_auswahl_modulhandbuecher.py) (übernommen von extern)
  studiengaenge.db          # Metadaten zu den Modulhandbüchern (übernommen von extern)
prompts/
  prompt_ce_v0_10_2.md      # aktuell: v0.10.1 + modul_id (v0.9.1: v0.9 + modul_id, für Vergleiche mit Läufen v0.9)
  prompt_sdg_v0_10_2.md
  begleitdokument_bewertungsschemata_v0_10.md   # Abschnitt 10: Whitelist, Deduplizierung, modul_id
output/run_<run-tag>/       # ein kompletter Lauf (Default: Zeitstempel, siehe `run.py --run-tag`)
  run_info.json             # Manifest: Tag, Prompts, Modell, Argumente je Schritt
  01_chunks/                # mit _modulindex/ (module.json, verwendungen.csv, index_info.json)
  02_llm/<prompt-tag>/      # je Prompt ein Ordner (Prompt-Tag aus prompt_<tag>.md, sonst 1, 2, ...)
  03_modules_rated/
  04_dashboard/
archive/legacy_runs/        # Läufe von vor der Umstellung auf run.py, nicht mehr gepflegt
```

## Anwendung der Skripte

Einheitliche Konvention über alle Skripte in `scripts/` hinweg:

- `-i`/`--input`: primäre Eingabe. Akzeptiert eine oder mehrere Dateien und/oder Ordner gemischt (z.B. um nur eine Teilmenge der Modullisten zu verarbeiten statt immer eines ganzen Ordners).
- `-o`/`--output`: Zielverzeichnis. Bei den Schritt-Skripten (01-04) immer Pflichtangabe (kein stiller Default), weil die Ausgabe immer zu einem bestimmten Lauf gehört; nur die beiden Skripte, die den langlebigen Bestand in `modules/` pflegen (00_xml2json, 00_auswahl), haben sinnvolle Standardpfade.
- Debug-/Zwischendateien (rohe LLM-Antwort, wieder zusammengefügte Chunks vor der Anreicherung) werden nur auf Wunsch gespeichert (`--save-raw`, `--keep-merged-chunks`) und ihr Pfad wird automatisch aus `--output` abgeleitet (z.B. `<output>/_raw/`), statt eine eigene, mitzupflegende Ordnerangabe zu verlangen.

| Skript                                   | Input                                                                         | Output                                         | Beschreibung                                                                                                                                                                    |
|------------------------------------------|-------------------------------------------------------------------------------|------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `scripts/00_auswahl_modulhandbuecher.py` | `modules/json/` + `modules/studiengaenge.db`                                     | `modules/selection/`                           | Je Studiengang ein aktuelles Modulhandbuch auswählen, Metadaten aus der Datenbank ergänzen und unter kurzem Namen speichern (`cid_<cid>_his_<his-id>.json` bzw. `cid_<cid>_doc_<his-id \| d<n>>.json`) |
| `scripts/01_preprocess.py`               | `modules/selection/` (Default)                                                | `output/run_<run-tag>/01_chunks/`                  | Module in Chunks à 10 aufteilen; ans LLM gehen nur `modul_id`, `modulbezeichnung`, `inhalte`, `qualifikationsziele` (Whitelist); `--dedup`: jedes inhaltsgleiche Modul nur einmal |
| `scripts/02_process.py`                  | `output/run_<run-tag>/01_chunks/`                                                 | `output/run_<run-tag>/02_llm/<prompt-tag>/` | Je Chunk ein API-Call ans LLM mit einem Prompt; ein Aufruf pro Prompt (z.B. CE, SDG)                                                                                            |
| `scripts/02_batch.py`                    | `output/run_<run-tag>/01_chunks/`                                                 | `output/run_<run-tag>/02_llm/<prompt-tag>/` | Wie 02_process.py, aber über die Batch API: `submit` → (bis 24 h, Rechner darf aus sein) → `status` / `collect`; identische Prompts und Ergebnisdateien                        |
| `scripts/03_postprocess.py`              | `modules/selection/` (Default) + beliebig viele `02_llm/<prompt-tag>/` | `output/run_<run-tag>/03_modules_rated/` | Chunks zusammenführen, entfernte Metadaten wieder anreichern, je Modulhandbuch als JSON + CSV exportieren; mehrere Prompt-Läufe in einem Aufruf statt verketteter Einzelaufrufe |
| `scripts/04_dashboard.py`                | `output/run_<run-tag>/03_modules_rated/`                                | `output/run_<run-tag>/04_dashboard/`               | Statistische Auswertungen, interaktives HTML-Dashboard                                                                                                                          |

**Dateinamen** (der Ordner zeigt den Verarbeitungsstand, die Namen tragen keine Suffixe wie `_rated`):

| Schritt | Beispiel |
|---|---|
| 0 Auswahl | `modules/selection/cid_256_doc_d01.json`, `modules/selection/cid_835_his_8016.json` |
| 1 Chunks | `01_chunks/cid_256_doc_d01_c01of11.json` (nicht gefundene Module: `01_chunks/nf/cid_256_doc_d01_nf.json`); mit `--dedup`: `01_chunks/u_c001of211.json` |
| 2 LLM | `02_llm/ce_v0_9/cid_256_doc_d01_c01of11.json`, roh: `02_llm/ce_v0_9/_raw/<gleicher Name>`; mit `--dedup`: `02_llm/<tag>/u_c001of211.json` |
| 3 bewertet | `03_modules_rated/cid_256_doc_d01.json` + `.csv`, optional `_merged_chunks/ce_v0_9/cid_256_doc_d01.json`; Modulindex `03_modules_rated/_modulindex/` |
| 4 Dashboard | `04_dashboard/dashboard.html` |

Prompt-Tag und Modell stehen nicht im Dateinamen: je Prompt ein eigener Ordner unter `02_llm/`, für ein anderes Modell
ein neuer `--run-tag`. Welche Prompts und Modelle in einen Ordner geschrieben haben, protokolliert
`02_llm/<prompt-tag>/_prompts.json` (mit Dateiname, SHA-256 und dem gesendeten Text); ein zweiter Prompt, ein zweites
Modell oder ein geänderter Prompttext im selben Ordner führt zu einer Warnung. Schritt 3 sammelt diese Einträge in
`03_modules_rated/_prompts.json`, Schritt 4 zeigt die Prompts im Fuß des Dashboards (formatiertes Markdown).
Dateien mit `_` am Anfang (`_prompts.json`, `_raw/`, `_batches/`, `_merged_chunks/`) sind Metadaten und werden beim
Einlesen von Ordnern übergangen.

**Namen von Personen** (Modulverantwortliche, Lehrende): gehen nie ans LLM (Whitelist in Schritt 1), fehlen im
Dashboard standardmäßig (`04_dashboard.py --mit-personen` bzw. `run.py --dashboard-with-names` nimmt sie auf) und
lassen sich schon in Schritt 3 entfernen (`03_postprocess.py --ohne-personen` bzw. `run.py --remove-names`).

**Kompletter Durchlauf (**`run.py`**)**:

```bash
#pip install -r requirements.txt
python run.py --prompt prompts/prompt_ce_v0_9.md prompts/prompt_sdg_v0_9.md \
              --model gpt-5.5 --max-workers 10 --stop-after 24
```

Legt `output/run_<Zeitstempel>/` an (oder `output/run_<run-tag>/` mit `--run-tag <run-tag>`, z.B. für
`output/run_01/` vs. `output/run_02/` zum Vergleichen) und führt Schritte 1-4 nacheinander aus.
Schritt 0 (`00_auswahl_modulhandbuecher.py`) ist optional (`--steps 0,1,2,3,4`), weil
`modules/selection/` meist schon aktuell ist. `--dry-run` zeigt die geplanten Aufrufe, ohne sie
auszuführen; `--steps 4` mit demselben `--run-tag` baut z.B. nur das Dashboard für einen
bestehenden Lauf neu. `python run.py --help` für alle Optionen.

**Eindeutige Module und Deduplizierung (**`--dedup`**, experimentell)**:

Die Prompts stützen die Bewertung ausschließlich auf Modulbezeichnung, Inhalte und Qualifikationsziele.
Module mit gleichem Text (nach Normalisierung von Leerraum, Trennung, Groß-/Kleinschreibung und Satzzeichen)
haben deshalb dieselbe Bewertung und tragen dieselbe Kennung `inhalt_id` (`m_` + 12 Hex-Zeichen SHA-256, siehe
`scripts/_modulindex.py`). Eine Verwendung ist ein Modul in einem Modulhandbuch; Studiengang, Semester,
Pflicht/Wahlpflicht, Modulgruppe und Personen gehören zur Verwendung, nicht zur Bewertung.

- `python run.py --dedup ...` (neuer `--run-tag`): Schritt 1 schreibt jede zu bewertende Einheit einmal
  (`01_chunks/u_c<n>of<N>.json`), geteilte Modulhandbücher (gleiche `mhb_id`, z.B. `doc_d05` für CID 896, 1420,
  1427) werden nur einmal ausgewertet (alphanumerisch erste Datei, „Dokument-Alias“), Module ohne Inhalte und
  Qualifikationsziele nicht gesendet. Schritt 3 verteilt die Ergebnisse auf alle Verwendungen; die Ausgabe je
  Modulhandbuch bleibt im bisherigen Format.
- Auswahl 19.11.2026: 4.397 Verwendungen → 2.230 Einheiten, davon 2.107 zu bewerten (−49 % der Einheiten,
  −53 % der Zeichen); 211 statt 470 Chunks je Prompt.
- Jedes Modul in `03_modules_rated/` trägt `inhalt_id`, `verwendungen` (alle Modulhandbücher mit demselben
  Inhalt) und ggf. `variante` (ähnliche, nicht gleiche Fassungen: gleiche HIS-Modulnummer oder gleicher Titel
  mit ähnlichem Text; nur Anzeige, nie Übertragung einer Bewertung). Die kanonische Zuordnung steht in
  `_modulindex/verwendungen.csv` (eine Zeile je Modul und Modulhandbuch).
- `modul_id` (= `inhalt_id`) geht in beiden Modi ans LLM und kommt zurück (Prompts ab v0.10.2 bzw. v0.9.1);
  02 ordnet die Antwort darüber zu und fällt nur bei fehlender Kennung auf die Position zurück.
- Dashboard: „Alle Studiengänge“ zählt standardmäßig je Modul (umschaltbar auf je Verwendung); Spalte und
  Schlagwort „Reichweite“ (Zahl der Studiengänge); im Modulblatt „Verwendet in …“ und „Ähnliche Fassungen“.
  Gleiche Inhalte mit verschiedener Bewertung (Läufe ohne `--dedup`) sind gekennzeichnet.
- Voraussetzung: Kein Prompt zieht den Studiengang heran (Begleitdokument, Abschnitt 10.2).
- `python scripts/_modulindex.py` zeigt die Kennzahlen für eine Auswahl, `python scripts/_reliabilitaet.py -i
  output/run_<tag>/03_modules_rated` wertet die Mehrfachbewertungen eines Laufs ohne `--dedup` aus
  (Krippendorffs Alpha u.a.), `--gegen <Lauf B>` vergleicht zwei Läufe.

**Batch-Modus (OpenAI Batch API,** `scripts/02_batch.py`**)**:

Schritt 2 lässt sich statt synchron (`02_process.py`) über die Batch API ausführen: Anfragen werden
als Datei hochgeladen und beim Anbieter innerhalb von 24 h abgearbeitet, typischerweise zum halben Preis.
Währenddessen muss nichts laufen; der Stand liegt in `02_llm/<prompt-tag>/_batches/` (Manifest
mit Batch-IDs, Request-, Output- und Error-Dateien).

```bash
# über run.py: --run-tag ist Pflicht, derselbe Befehl wird später wiederholt
python run.py --run-tag full --batch --prompt prompts/prompt_ce_v0_9.md prompts/prompt_sdg_v0_9.md --model gpt-5.5
# später (holt fertige Batches ab, reicht nur fehlende Chunks neu ein, dann Schritte 3/4):
python run.py --run-tag full --batch --steps 2,3,4 --prompt prompts/prompt_ce_v0_9.md prompts/prompt_sdg_v0_9.md --model gpt-5.5

# oder einzeln:
python scripts/02_batch.py submit  -i output/run_full/01_chunks -o output/run_full/02_llm/ce_v0_9 --prompt prompts/prompt_ce_v0_9.md --tag ce_v0_9 --model gpt-5.5
python scripts/02_batch.py status  -o output/run_full/02_llm/ce_v0_9
python scripts/02_batch.py collect -o output/run_full/02_llm/ce_v0_9
```

Hinweise: Prompt-Entwicklung besser synchron (schnelles Feedback), Batch für Vollläufe mit fester
Prompt-Version. Chunks ohne Ergebnis lassen sich mit `submit` erneut einreichen oder synchron mit
`02_process.py` nachholen (gleiche `-o/--tag/--model`); Chunks in noch offenen Batches überspringen
beide Skripte. Über den LiteLLM-Hub ggf. `--routing header|managed` nötig (Admins fragen).

**XML → JSON (**`scripts/00_xml2json.py`**)**:

Die XML-Modulhandbücher (XSL-FO aus HISinOne) sind einheitlich aufgebaut: Feldnamen stehen in grau hinterlegten Tabellenzellen (`#cccccc`), Werte in den folgenden Zellen/Zeilen; ein Modul beginnt mit dem Label „Modultitel“, der Studiengang steht auf dem Deckblatt. Ungültige Zeichenreferenzen werden vor dem Parsen entfernt.
Aufruf: `python3 scripts/00_xml2json.py [-i Eingabedatei_oder_Ordner [...]] [-o Ausgabedatei_oder_Ordner]` (Standard: alle XML in `modules/xml/`, Ausgabe nach `modules/xml2json/`).

Abdeckung der JSON-Felder:

| Status                  | Felder                                                                                                                                                                                                                                                                                                                                                                              |
|-------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Direkt vorhanden        | `modulbezeichnung`, `modulverantwortung`, `lehrende`, `workload_stunden`, `credits`, `studiensemester`, `dauer`, `haeufigkeit_angebot`, `qualifikationsziele`, `inhalte`, `verwendung_andere_studiengaenge`, `pruefungsvoraussetzungen`, `pruefungsformen`, `voraussetzungen_credits`, `stellenwert_note`, `literatur`, `sonstige_informationen`, `studiengang`, `ist_pflichtmodul` |
| Abgeleitet              | `kontaktzeit` (SWS + h), `selbststudium`, `besondere_teilnahmevoraussetzungen` (formal + inhaltlich), `lehr_und_lernform(en)` (aus „Lehr- und Lernformen“), `fachbereich` (Deckblatt)                                                                                                                                                                                               |
| Nicht in der XML        | `seite` (nur beim PDF-Rendern erzeugt), `lehrformen` (XML hat nur „Zugehörige Lehrveranstaltungen“), `vertiefungen`                                                                                                                                                                                                                                                                 |
| Zusatzfelder nur in XML | `modulnummer`, `modulart`, `zuordnung_studiengang`, `sws`, `gruppengroesse`, `lehrveranstaltungen`, `nachhaltigkeit_sdg`                                                                                                                                                                                                                                                            |

Einschränkung: Titel in `modulverantwortung`/`lehrende` werden nur teilweise abgetrennt (z.B. „LL.M.“, „LfbA“ bleiben im `full_name`). Ob die Zusatzfelder in `01_preprocess` stören, ist ungetestet.

# Sonstiges

##########

## Überlegungen

**Hürden, fehlerhafte Inputdaten, etc.**:

- Uneindeutige Benennungen:
  + Feld `studiengang` in `cid_1026_doc_Module-Descriptions_BBA-PO25_Apr25-modulliste.json`
    * Allgemein für die Modulliste und bei einem Modul deckungsgleich
    * Alle anderen Modulen unter sich deckungsgleich, aber nicht mit der allgemeinen Bezeichnung...
  + Feld `andere_studiengaenge` --> Benennung oft kryptisch mit Abkürzungen und ungleich den Werten in den Feldern `studiengang` ...
- Identische Module "Geschäftsmodelle in der 'Green Economy' (Business modelling for the 'Green Economy') (6 CP)" und "Green Economy" in der selben modulliste.json wie auch in der PDF Vorlage. --> Zwei JSON Objekte, wegen fehlerhaftem Eintrag in PDF (`Modulhandbuch_IM_Teilzeit_2026_05.pdf`)
- Identische Module in verschiedenen Studiengängen kaum zu identifizieren, da die Felder `studiengang` und `verwendung_andere_studiengaenge` keinem einheitlichen Benennungsschema folgen und kaum korrekterweise miteinander abgeglichen werden können.
  + Gelöst seit 19.11.2026 über die Inhaltskennung `inhalt_id` (siehe „Eindeutige Module und Deduplizierung“). `his_unit_id` ist je Vorkommen eindeutig und taugt nicht; die HIS-Modulnummer ist meist studiengangsübergreifend, aber mit Platzhaltern (50, 60, 100) und Doppelvergaben.
  + Theoretisch für statistische Auswertungen, wenn z.B. nach Fachbereichen oder über alle Module hinweg ausgewertet werden soll, braucht es Infos wie:
    * Dict mit Studiengängen, Fachbereichen, Standorten (ggf. standortübergreifend!), und ein eindeutiges Mapping welche Module in welchen Studiengängen vorkommen. Letzteres ist nicht wirklich machbar, ohne eindeutige Kennung der Module. (Prüfungsnummer???) (Feld `fachbereich` vorhanden, aber oft `null` als Wert, zum Teil inkorrekte Angaben in Input Daten? Beispiel `"fachbereich": "Logistik und Supply Chain Management"` in `cid_20672_doc_Modulhandbuch_WiPsy_Master_berufsbegleitend_2026_05-modulliste.json`)

## Logs

###### 

Hinweis: Die Logs unten sind ein historisches, chronologisches Protokoll - die darin
verwendeten Skriptpfade/Ordnernamen (`00_xml2json.py`, `00_modulliste_all_20261109/`,
`systemprompt_ce_v0_8.md`, ...) entsprechen dem Stand VOR der Umstrukturierung vom
10.11.26 (siehe oben) und werden hier nicht nachträglich umgeschrieben.

## 19.11.2026: Whitelist, Modulindex, --dedup (noch kein API-Lauf)

- Fehler behoben: Die Blacklist in `01_preprocess.py` nannte `nachhaltigkeit_sdg`, das Feld heißt in
  `modules/selection/` aber `nachhaltigkeit`. Die vorbefüllte SDG-Selbstauskunft (848 Module) ging dadurch ans LLM,
  ebenso `studiengaenge`, Semesterangaben, `modulgruppe`, `his_unit_id`, `modul_url`. Jetzt Whitelist.
  Läufe bis 17.11. sind deshalb nur eingeschränkt mit neuen Läufen vergleichbar (v. a. SDG).
- Vorschlag für den nächsten Lauf: `python scripts/_reliabilitaet.py -i output/run_<17.11>/03_modules_rated -o ...`
  (Reliabilität ohne Kosten), dann `python run.py --run-tag dedup_v0_10_2 --dedup --batch --prompt
  prompts/prompt_ce_v0_10_2.md prompts/prompt_sdg_v0_10_2.md --model gpt-6-luna` und Vergleich mit `--gegen`.

## Full Run 17.11.2026, prompts v0.9, gpt-6-luna, modules/selection/

Nochmal mit v0.9, weil bei v0.10 kein einziges mal Eingriffstiefe 4 vorgeschlagen wurde. 
Kein Vorschlag mit Ist-Bezug 3 und Ziel-Bezug 4. (nur 3->3, 4->4 und 5->5, jeweils mit oder ohne Vorschlag.)

Kaum CE-Bewertungen mit 4 oder höher. Auch nicht z.B. Energieeffizienz/Stoffkreisläufe (nur CE 3). 

Vermutung bei v0.10: CE-Bewertung fokussiert zu sehr auf R-Strategien.
Auch wenn es um Stoffkreisläufe geht gibt das noch nicht automatisch einen hohen CE-Bezug. Hm... 

ToDo: Vorerst nicht umgesetzt.

## Demo Run 17.11.2026, prompts v0.10, gpt-6-luna, modules/demo_selection/, Batch-API

Von ce 5/34 und sdg 27/34 bei 9,78 $
Zu ce 34/34 und sdg 34/34 bei 9,72 $

ca: 36 Module für 6 ct, ca. 0,16667 ct/Modul pro Prompt, bzw. ca. 0,08333 ct/Modul für beide Prompts. (Sogar leicht teurer als synchron???)

## Full Run 17.11.2026, prompts v0.10, gpt-6-luna, modules/selection/

Budget aufgestockt. 
Anfang: 13,16 $. (Hintergrund Batch: ???)
Danach: 9,78 $. (Hintergrund Batch: ce 5/34 und sdg 27/34 done)

Call mit: 
```bash
python run.py --modules modules/selection/ --prompt prompts/prompt_ce_v0_10.md prompts/prompt_sdg_v0_10.md --run-tag demo_full --max-workers 50 --model gpt-6-luna -y --save-raw
```

Achtung: Im Hintergrund läuft noch Batch-API Call mit `modules/demo_selection/` als Input... 

## Run 17.11.2026, prompts v0.9, gpt-6-luna, eigene Selektion von MHBs

In `modules/demo_selection/`:
```
cid_898_his_10937-modulliste.json
cid_1032_doc_Modulhandbuch_VB_ET_2020_Januar_2025-modulliste.json
cid_1419_doc_Modulhandbuch_Technische_Informatik_2024_Juli_2024-modulliste.json
cid_20096_his_17252-modulliste.json
```

Bei den ersten 5 Chunks nicht auf die Kosten geachtet. 
Beim zweiten Anlauf mit den restlichen Chunks:
```
Summary: 29 file(s), 279 module(s) processed, total budget used: $0.0000 (incomplete: budget info missing for some calls)
Summary: 29 file(s), 279 module(s) processed, total budget used: $0.0000 (incomplete: budget info missing for some calls)
```
Credit balance von 3,63 USD runter auf 3,41 USD runter. 
22 ct für 279 Module und beide Prompts. --> 0,07885 ct pro Modul für beide Prompts. 
(statt ca. 6,00 ct pro Modul mit gpt-5.5 und beiden prompts v0_9)

## Run 10.11.2026, prompt v0.8, gpt-5.5 xml2json (exa) + pdfjson datasource selection

Selben Ausgangsdaten wie Run vom 09.11.2026

Run with:

```bash
# 0., 1. same data as run 20261109
# 2. Process modules via LLM (24 files für ABWL Teilzeit und AI dual)
python 02_process.py --input 01_chunks_20261109/ --dir-out 02_llm_output_20261110_ce/ --prompt systemprompt_ce_v0_8.md --out-id ce_v0_8 --max-workers 10 --stop-after 24 --model gpt-5.5 
python 02_process.py --input 01_chunks_20261109/ --dir-out 02_llm_output_20261110_sdg/ --prompt systemprompt_sdg_v0_8.md --out-id sdg_v0_8 --max-workers 10 --stop-after 24  --model gpt-5.5
# 3. Enrich original moduledata with metadata from llm assesement
python 03_postprocess.py --dir_modules 00_modulliste_all_20261109 --dir_llm_data 02_llm_output_20261110_ce/ --dir_tmp tmp_20261110_ce --dir_output 03_ergebnisse_20261110_ce
python 03_postprocess.py --dir_modules 03_ergebnisse_20261110_ce --dir_llm_data 02_llm_output_20261110_sdg/ --dir_tmp tmp_20261110_ce_sdg --dir_output 03_ergebnisse_20261110_ce_sdg
# 4. Build Dashboard
python 04_build_dashboard.py --dir-input 03_ergebnisse_20261110_ce_sdg --dir-output 04_grafiken_20261110
```

## Run 09.11.2026, prompt v0.7, gpt-5.5, xml2json (exa) + pdfjson datasource selection

Run with:

```bash
# 0. Select module handbooks from pdf2json and xml2json sources
python 00_auswahl_modulhandbuecher.py --ueberschreiben --exa-tabelle ./Studiengaenge_20261106_Exa_Zuordnung_Übersicht.xlsx --pdf-tabelle ./Studiengaenge_20261109_json_files_dashboard_databank.xlsx
# 1. Preprocess modules into chunks
python 01_preprocess.py -i 00_modulliste_all_20261109/ -o 01_chunks_20261109/
# 2. Process modules via LLM
python 02_process.py --input 01_chunks_20261109/ --dir-out 02_llm_output_20261109_ce/ --prompt systemprompt_ce_v0_7.md --out-id ce_v0_7 --max-workers 10 --stop-after 300 --model gpt-5.5 
python 02_process.py --input 01_chunks_20261109/ --dir-out 02_llm_output_20261109_sdg/ --prompt systemprompt_sdg_v0_7.md --out-id sdg_v0_7 --max-workers 10 --stop-after 300  --model gpt-5.5
# 3. Enrich original moduledata with metadata from llm assesement
python 03_postprocess.py --dir_modules 00_modulliste_all_20261109 --dir_llm_data 02_llm_output_20261109_ce/ --dir_tmp tmp_20261109_ce --dir_output 03_ergebnisse_20261109_ce
python 03_postprocess.py --dir_modules 03_ergebnisse_20261109_ce --dir_llm_data 02_llm_output_20261109_sdg/ --dir_tmp tmp_20261109_ce_sdg --dir_output 03_ergebnisse_20261109_ce_sdg
# 4. Build Dashboard
python 04_build_dashboard.py --dir-input 03_ergebnisse_20261109_ce_sdg --dir-output 04_grafiken_20261109
```

Out of Budget (Note: Argument `--stop-after FILES` nicht `--stop-after MODULES`, 300 war viel zu hoch angesetzt.)

```
CE:  Summary: 32 file(s), 306 module(s) processed, total budget used: $7.6851
SDG: Summary: 28 file(s), 271 module(s) processed, total budget used: $6.3347
```

## SDG Run (Partial) prompt_sdg_v0_2_gpt-5.5 [08.10.2026]

Run with:
`python 02_process_v0_5.py --dir-out 04_llm_output_sdg --all-modules --model gpt-5.5 --prompt-version sdg_v0_2`**Note**: Misnamed output folder "04_llm_output_sdg" instead of "02_llm_output_sdg"
**Note**: Raw files ... written to where??? Also to default 02_llm_output_raw?

Start: 12:19 Uhr 23.33 $ Budget

## Nextrun (Partial) prompt_ce_v0_2_gpt-5.5 [06.10.2026]

Start: 16:27 Uhr, 0.00 $ Budget Verbrauch, 9 .json files (zu Beginn schon), 649 Module
`python 03_postprocess_v0_3.py --all-modules --model gpt-5.5`
Ende: 2h 23m 50s später, 23.33 $ Budget Verbraucht, 32 .json files (danach), insgesamt 2068 Module
--> 1419 Module, 1.644 US-ct pro Modul, 6.08 s pro Modul

## Testrun Kostenmessung prompt_ce_v0_2_gpt-5.5 [23.09.2026]

Ausgangssituation:

- 32 `<studiengang>_modulliste.json` files
- 206 chunks à 10 Module (außer ggf. die jeweils letzten chunks)
- 1935 Modulbezeichnungen (vgl. `grep modulbezeichnung ./* | cat -n`)
- serielle Bearbeitung (je ein API call zu jeder Zeit)

Parameter:

- `python <scriptname> --all-modules --model gpt-5.5`

Notizen während des runs. Währenddessen wird immer schon am nächsten Chunk gearbeitet.

| geschaffte Chunks | Usage \[$\] ggf. (Kommentar) ggf. Uhrzeit \[hh:mm\]                                                          |
|-------------------|--------------------------------------------------------------------------------------------------------------|
| 1                 | 15.08 (ev. 0 Module...) [ca. 15:30]                                                                          |
| 2                 | 15.24                                                                                                        |
| 3                 | 15.57                                                                                                        |
| 4                 | 15.77                                                                                                        |
| 6                 | 15.92                                                                                                        |
| 7                 | 16.01 (chunk 7 von 7, 4 Module) [15:36]                                                                      |
| 8                 | 16.14 (chunk 1 von 10)                                                                                       |
| 9                 | 16.29                                                                                                        |
| 10                |                                                                                                              |
| 11                | 16.61                                                                                                        |
| 12                | 16.78                                                                                                        |
| 13                | 16.92 [15:42]                                                                                                |
| 14                | 17.07                                                                                                        |
| 15                | 17.23 (chunk 8 von 8, 8 Module)                                                                              |
| 16                | 17.39 (chunk 10 von 10, 9 Module)                                                                            |
| 17                | 17.61 [15:47] (chunk 1 von 10)                                                                               |
| 18                | 17.82 [15:48]                                                                                                |
| 19                | 18.04 [15:50]                                                                                                |
| 20                | 18.25 [15:52]                                                                                                |
| 21                | 18.44 [15:53]                                                                                                |
| 22                | 18.62 [15:55]                                                                                                |
| 23                | 18.80 [15:55]                                                                                                |
| 24                | 18.93 [15:56]                                                                                                |
| 25                | 19.14 [15:58] (chunk 9 von 10)                                                                               |
| 26                | 19.36 [15:59] (chunk 1 von 5)                                                                                |
| 27                | 19.57 [16:01]                                                                                                |
| 28                | 19.80 [16:03]                                                                                                |
| 29                | 19.99 [16:05]                                                                                                |
| 30                | 20.13 [16:05] (chunk 5 von 5, 5 Module)                                                                      |
| 31                | 20.30 [16:07] (chunk 1 von 7), 296 Module geschafft, ca. **7.5 s/Modul**; ca. **1.7905 ct/Modul** (USD-Cent) |
| 32                |                                                                                                              |
| 33                | 20.63 [16.09]                                                                                                |
| 34                | 20.80 [16:11]                                                                                                |
| 35                | 21.03 [16:12]                                                                                                |
| ..                |                                                                                                              |
| 40                | 21.87 [16:19]                                                                                                |
| 41                | 22.02 [16:20]                                                                                                |
| ..                |                                                                                                              |
| 48                | 23.08 [16:28]                                                                                                |
| 49                | 23.26 [16:30] 472 Module geschafft                                                                           |
| ..                |                                                                                                              |
| 68                | 26.48 [16:52] 649 Module geschafft, ca. **1.7689 US-ct/Modul**, **7.5809 s/Modul**                           |

**Zwischenergebnis**

- relativ konstant (Dauer und Kosten je Chunk alle ähnlich)
- grob Überschlagen: ca. 70 $ für 4000 Module (nur CE & EE Bewertung, ohne SDG)



# Changelog

###########

[19.11.26] Dashboard ohne Personennamen als Standard (`04_dashboard.py --mit-personen`, `run.py --dashboard-with-names`),
Option zum Entfernen schon in Schritt 3 (`03_postprocess.py --ohne-personen`, `run.py --remove-names`). Prompts im Fuß
des Dashboards (Datei, SHA-256, Modell, Stufe, Markdown-Text, als Datei speicherbar), Standard; abschaltbar mit
`04_dashboard.py --ohne-prompts` bzw. `run.py --dashboard-without-prompts`, ergänzbar mit `--prompt-dateien`. Dafür
speichert Schritt 2 den gesendeten Prompttext in `_prompts.json`, Schritt 3 sammelt ihn in `03_modules_rated/_prompts.json`.
`02_process.py` liest den Prompt wie `02_batch.py` unverändert (Zeilenenden), SHA-256 = Hash der Datei. `collect_input_paths()`
übergeht `_*`-Dateien in Ordnern. `--overwrite` war bereits einheitlich (nur 02 und `run.py`; `--ueberschreiben` gibt es nicht mehr).

[19.11.26] Ergebnisdateien von Schritt 2 ohne Modell-Präfix: `02_llm/<prompt-tag>/<chunk>.json` (gleicher Name wie der
Chunk, auch in `_raw/`). Das Modell steht in `_prompts.json` (Warnung bei einem zweiten Modell im selben Ordner) und in
`run_info.json`. `03_postprocess.py` ordnet Chunks über den exakten Namen zu. `--tag` in `02_process.py`/`02_batch.py`
optional (Standard: aus `prompt_<tag>.md`, sonst Dateiname). `_common.llm_output_paths()`/`llm_output_exists()` ohne
Parameter `model`, `register_prompt()` mit Parameter `model`. Altbestände umbenennen: `scripts/rename_02_outputs.fish`.

[18.11.26] Kurze Dateinamen in allen Folgeschritten (siehe Tabelle „Dateinamen“ unter Workflow):
`01_preprocess.py` schreibt `<name>_c<n>of<N>.json` und `nf/<name>_nf.json`; 02 schreibt `<modell>_<chunk>.json`
(ohne `out_<tag>_`, Roh-Antworten unter gleichem Namen in `_raw/`) nach `02_llm/<prompt-tag>/` (statt `02_llm_output/`);
`03_postprocess.py` schreibt `<name>.json`/`.csv` ohne `_rated` nach `03_modules_rated/` (statt `03_modules_enhanced/`),
`--keep-merged-chunks` nach `_merged_chunks/<prompt-tag>/` ohne `_unchunked`, und verweigert `-o` = `-i`-Ordner;
`04_dashboard.py` liest alle `*.json`. Prompt-Dateien ohne Schema `prompt_<tag>.md` werden nummeriert (`02_llm/1/`, ...).
Neu: `_prompts.json` je 02-Ordner mit Warnung bei mehreren Prompts. `_common.llm_output_paths()`/`llm_output_exists()`
ohne Parameter `tag`. Achtung: Läufe von vor der Umstellung sind mit 02/03 nicht mehr kompatibel (04 liest sie noch).

[18.11.26] `00_auswahl_modulhandbuecher.py`: kurze, einheitliche Dateinamen in `modules/selection/`
(gegen zu lange Pfade unter Windows in den Folgeschritten):
`cid_835_his_8016-modulliste.json` → `cid_835_his_8016.json`,
`cid_256_doc_<Dokumentname>-modulliste.json` → `cid_256_doc_<his-id>.json` bzw. `cid_256_doc_d<n>.json`
(laufende Nummer je Dokument, mit führenden Nullen auf die Stellenzahl der höchsten Nummer aufgefüllt,
z.B. `d01`–`d38`; ein von mehreren Studiengängen geteiltes PDF erhält überall dasselbe `d<n>`).
Originalname in `studiengang_meta.json_datei_original`; Manifest-CSV mit `json_datei_original` + `json_datei_neu`
statt `json_datei`. Eingaben in `modules/json/` bleiben unverändert (außer mit `--in-place`, dann
ohne Umbenennung). Neu: `--clean` entfernt alte JSONs aus dem Ausgabeordner. Fix: `-o/--output`
wurde nicht ausgewertet (`AttributeError: ... 'out_dir'`).
Achtung: Läufe in `output/` von vor der Umstellung tragen noch die langen Namen und passen damit nicht
mehr ohne Weiteres zur neuen `modules/selection/` → für neue Auswertungen ab Schritt 1 neu laufen lassen.

[17.11.26] Batch API: neues `scripts/02_batch.py` (submit/status/collect/cancel) und `run.py --batch`.
Anfrageaufbau und Antwortprüfung von `02_process.py` nach `_common.py` verschoben, damit beide Wege
identisch prompten; `02_process.py` überspringt Chunks, die noch in einem offenen Batch stecken.

[16.11.26] Datenquelle aktualisiert: 
- Alle Modulhandbücher als JSON in `modules/json/` 
- Modulhandbücher Metadaten in `modules/studiengaenge.db`. 
- Vorauswahl und Anreicherung der JSON mit Metadaten via `scripts/00_auswahl_modulhandbuecher.py`

[10.11.26] Repo umstrukturiert: Skripte liegen jetzt in `scripts/`, Moduldaten in `modules/`,
Prompts in `prompts/`, jeder Lauf schreibt nach `output/run_<run-tag>/`, ältere Läufe liegen unter
`archive/legacy_runs/`. `run.py` im Repo-Root orchestriert einen kompletten Durchlauf; jedes
Skript in `scripts/` bleibt daneben einzeln aufrufbar (`python scripts/NN_*.py --help`).



## Systemprompt

sdg_v0-2:

- Feld `sdg.kompetenzfelder` hinzugefügt (neue Kategorisierung SDG-relevanter Kompetenzen. Eher disziplinär-methodisch als Ergänzung zu den Informationen: SDGs, Studiengang (und später ggf. Fachbereich)

sdg_v0_1:

- Erste Version nur für SDG-Bezug, **ohne CE-Bezug**.
  + Basierend auf ce_v0_2 Schema, Bewertungsskala, Feldbeschreibungen, etc. angepasst für SDG-Bezug.
  + Teile aus alter v9_4 Version übernommen, die für SDG-Bezug relevant sind. (Ausgabeformat z.B.)

ce_v0_2:

- Feld `kreisel_relevanz` entfernt. Durchschnitt aus `ce.bezug` und `eeindustrie.bezug` später durch Script berechnen, statt durch LLM ausgeben lassen. Spart Tokens und ist weniger fehleranfällig.
- Feld `eeindustrie.kompetenzfelder` umbenannt in `eeindustrie.ekompetenzfelder`, weil nur Elektrotechnik-Kompetenzfelder erfasst werden. Für die E&E-**Industrie** relevante Kompetenzfelder (z.B. technisch, ökologisch, ökonomisch, rechtlich, sozial, meta) werden über `ce.kompetenzfelder` bereits abgedeckt.

ce_v0_1:

- Erste Version nur für CE-Bezug und E&E-Industriebezug, **ohne SDG-Bezug**.
  + Bessere Wartbarkeit, vermutlich etwas genauer, wenn auch vermutlich etwas teurer
- Bewertungsbeispiele entfernt (nur abstraktes Bewertungsschema, keine konkreten Beispiele mehr)
- Notes:
  + Nur ca. 0.002 $ pro Modul (bei 10er Batch, gpt-5-mini)
  + Krasse Kostenersparnis durch kleineres Modell (gpt-5-mini statt gpt-5.5) schon bei v9_1 ca. Faktor 14
  + Keine Kostenersparnis (bei 10er Batch an Modulen) bei "nur" 217 Zeilen in ce_v0_1 gegenüber 266 Zeilen in v9_1 (?)
  + ca. 1-2 Minuten pro 10er Batch an Modulen (bei gpt-5-mini)

v9_4:

- Gruppierung von Feldern für `sdg`, `ce` und `eeindustrie`.
  + Vereinheitlichung von Feldern (Bsp. `bezug` als Unterfeld à la: `sdg.bezug`, `ce.bezug`, `eeindustrie.bezug`)
- Streichung von:
  + `sdg.kategorien` (komische Einteilung, SDG reichen)
  + `eeindustrie.liste` (da keine externe Liste à la UN SDG oder R-Strategien für E&E-Industrie vorhanden.)
  + `kreisel_kompetenzfelder`, `kreisel_relevante_inhalte`(, weil von `ce.kompetenzfelder` und `ce.inhalte` abgedeckt)
- Vereinheitlichung der Bewertungsskalen für `bezug` und für `aknuepfpotenzial`
  + Eine Definition `bezug` statt drei seperate für `sdg`, `ce` und `eeindustrie`
  + Drei seperate Beispiellisten für `sdg.bezug`, `ce.bezug` und `eeindustrie.bezug`, welche Module wie eingeordnet werden könnten
  + Eine Definition für Anknüpfpotenzial statt zwei seperate (SDG und CE)

v9_3:

- Variablentypen: *Ganzzahl* für Bewertungen, *Array von Ganzzahl(en)* für Kategorie(n), *Strings* nur bei Freitext (z.B. Begründung, Vorschläge, Zusammenfassungen)
- Benennung: Anschlusspotential -> Anknüpfungspotential
- Bewertungsskala: Überall 0-5 (Bezüge und Potenziale)
- Felder getrennt für SDG und für KreisEL etwas gestreamlined (KreisEl noch aufgeteilt auf CE und E&E-Industrie)
  + `ce_rs` (welche R-Strategien) analog zu `sdgs` (welche SDG)
  + `sdg_begruendung`, `ce_begruendung` und `ee_begruendung` getrennt statt nur ein Feld `begruendung`
  + `sdg_anknuepfungsvorschlag` und `kreisel_anknuepfungsvorschlag` statt nur `anknuepfungsvorschlag`
- Neu: "Grundprinzip: Inhalte und Qualifikationsziele als gemeinsame Bewertungsgrundlage" in Anlehnung an das Prinzip des "Constructive Alignment"
- Feld `ce_kompetenzfelder` neue vorgegebene Werte (technisch, ökologisch, ökonomisch, sozial, rechtlich, meta)

v9_2:

- Konsistenz bei Bewertungsskala (0-5) und Formatierungsregeln (JSON) hergestellt
- Markdown-Formatierung wiederhergestellt
  + Fettschrift bei Feldnamen, Stufenlabels und zentralen Begriffen
  + Backticks bei JSON-Feldnamen, Werten und Codeausdrücken
  + Escape-Fehler wie \["Keines"\] und \[\] durch korrekte Backtick-Syntax ersetzt
  + Nummerierte Liste in der Aufgabenübersicht korrigiert (war uneinheitlich eingerückt)

v9_1:

- Vereinheitlichung Bewertungsskala auf 0-5 (SDG-, CE- und E&E-Industrie-Bezug)
  + Inkonsistenz: Formatierungsregeln (JSON) und Bewertungsskala (0-5) nicht konsistent, zum Teil noch alte Bewertungsskala enthalten (Schwerpunktregel)
- Markdown-Formatierung (z.B. **fett** oder *kursiv*) entfernt (??? Aus Versehen?)
- Escape-Zeichen in Markdown-Formatierung teilweise hinzugefügt (z.B. \[...\] statt [...]. Aus Versehen?)

## Scripte

[10.11.2026]: Repo umstrukturiert (s. Workflow oben für Details):

- Scripte nach `scripts/` verschoben, Prompts nach `prompts/` (Prompt-Dateien umbenannt von `systemprompt_*.md` zu `prompt_*.md`), Moduldaten nach `modules/{xml,xml2json,pdf,pdf2json,selection}/`
- Einheitliches `-i/--input` (mehrere Dateien/Ordner möglich) und `-o/--output` (bei 01-04 ohne stillen Default) über alle Scripte
- `02_process.py`: rohe LLM-Antwort nur noch auf Wunsch gespeichert (`--save-raw`, abgeleiteter Pfad `<output>/_raw/` statt eigener `--dir-raw`-Angabe); `--out-id` → `--tag` (Pflichtangabe)
- `03_postprocess.py`: `-d/--data` akzeptiert mehrere LLM-Daten-Ordner in einem Aufruf (ersetzt das Verketten zweier Aufrufe für z.B. CE + SDG); `--dir_tmp` → optional `--keep-merged-chunks`
- Neu: `run.py` orchestriert Schritte 0-4 in einem Aufruf, schreibt nach `output/run_<run-tag>/` inkl. `run_info.json`-Manifest; ältere, nicht mehr gepflegte Läufe liegen unter `archive/legacy_runs/`
- Neu: `requirements.txt` statt `try/except ImportError`-Workaround in `00_auswahl_modulhandbuecher.py`

[29.09.2026]: Update! Umbenennung der Scripte mit nummerierten Präfixes (s. Tabelle oben unter Workflow)!

modules_process_v0_4_argparse.py:

- Raw output of LLM now saved in seperate directory (`raw/`) instead of `out/`
- Docstring at start of script complemented with brief usage description and pointer to `--help` command line option

modules_process_v0_3_argparse.py:

- added commandline options (e.g. `--file`, `--all-modules`, `--overwrite`, `--help`) for more flexible usage of the script

v0_3: kP mehr

v0.2: Chunks von Modulen (CHUNKSIZE = 10)

- module_preprocess_v0.2.py
  + neue Version, die für Chunks von Modulen einer Modulliste eine eigene gefilterte JSON-Datei erstellt, zwecks Tokenkosten-optimierung bei der Nutzung von LLMs via API.
- module_process_v0.2.py
  + neue Version, die die JSON-Dateien von Chunks von Modulen einliest und via API an LLM sendet.
  + Neu: Kompatibeler API-Call für Anthropics LLMs (Claude) via KI-Impuls Projekt Proxy (Base URL) der FH SWF

v0.1: einzelne Module

- module_preprocess_v0.1.py
  + erste Version, die für jedes modul einer modulliste eine eigene gefilterte JSON-Datei erstellt
- module_process_v0.1.py
  + erste Version, die die JSON-Dateien einzelner Module einliest und via API an LLM sendet.
  + Neu: Speicherung der LLM-Ausgabe als rohe Textdatei für Debugging bei inkorrektem JSON-Output.
  + Note: Testlauf ca. 0,40 $ pro Modul mit systemprompt v9.1 und gpt-5.5

