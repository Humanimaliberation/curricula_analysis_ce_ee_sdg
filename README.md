# Workflow

##########

[10.11.26] Repo umstrukturiert: Skripte liegen jetzt in `scripts/`, Moduldaten in `modules/`,
Prompts in `prompts/`, jeder Lauf schreibt nach `output_<run-tag>/`, ältere Läufe liegen unter
`archive/legacy_runs/`. `run.py` im Repo-Root orchestriert einen kompletten Durchlauf; jedes
Skript in `scripts/` bleibt daneben einzeln aufrufbar (`python scripts/NN_*.py --help`).

```
run.py                     # ein Aufruf für den kompletten Durchlauf
README.md
requirements.txt           # pip install -r requirements.txt
scripts/
  _common.py                # gemeinsame Hilfsfunktionen (REPO_ROOT, -i/--input-Handling, ...)
  00_xml2json.py
  00_auswahl_modulhandbuecher.py
  01_preprocess.py
  02_process.py
  03_postprocess.py
  04_dashboard.py
  anknuepfung_v0_9.py
modules/
  xml/                      # Modulhandbuch-XML (HISinOne/Exa), je Studiengang eine Datei
  xml2json/                 # ... daraus extrahiert (00_xml2json.py)
  pdf/                      # Modulhandbuch-PDFs
  pdf2json/                 # ... daraus extrahiert (extern erzeugt, im Repo committed)
  selection/                # kuratierte Auswahl je Studiengang (00_auswahl_modulhandbuecher.py)
prompts/
  prompt_ce_v0_9.md
  prompt_sdg_v0_9.md
  begleitdokument_bewertungsschemata_v0_9.md
output_<run-tag>/           # ein kompletter Lauf (Default: Zeitstempel, siehe `run.py --run-tag`)
  run_info.json             # Manifest: Tag, Prompts, Modell, Argumente je Schritt
  01_chunks/
  02_llm_output/<prompt-tag>/
  03_modules_enhanced/
  04_dashboard/
archive/legacy_runs/        # Läufe von vor der Umstellung auf run.py, nicht mehr gepflegt
```

Einheitliche Konvention über alle Skripte in `scripts/` hinweg:

- `-i`/`--input`: primäre Eingabe. Akzeptiert eine oder mehrere Dateien und/oder Ordner gemischt (z.B. um nur eine Teilmenge der Modullisten zu verarbeiten statt immer eines ganzen Ordners).
- `-o`/`--output`: Zielverzeichnis. Bei den Schritt-Skripten (01-04) immer Pflichtangabe (kein stiller Default), weil die Ausgabe immer zu einem bestimmten Lauf gehört; nur die beiden Skripte, die den langlebigen Bestand in `modules/` pflegen (00_xml2json, 00_auswahl), haben sinnvolle Standardpfade.
- Debug-/Zwischendateien (rohe LLM-Antwort, wieder zusammengefügte Chunks vor der Anreicherung) werden nur auf Wunsch gespeichert (`--save-raw`, `--keep-merged-chunks`) und ihr Pfad wird automatisch aus `--output` abgeleitet (z.B. `<output>/_raw/`), statt eine eigene, mitzupflegende Ordnerangabe zu verlangen.

| Skript                                   | Input                                                                         | Output                                         | Beschreibung                                                                                                                                                                    |
|------------------------------------------|-------------------------------------------------------------------------------|------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| – (PDF-Extraktion, extern)               | –                                                                             | `modules/pdf2json/`                            | Quell-JSONs je Modulhandbuch, unverändert                                                                                                                                       |
| `scripts/00_xml2json.py`                 | `modules/xml/`                                                                | `modules/xml2json/`                            | XML-Modulhandbücher (XSL-FO) in das `modulliste.json`-Format extrahieren                                                                                                        |
| `scripts/00_auswahl_modulhandbuecher.py` | `modules/xml2json/` + `modules/pdf2json/`                                     | `modules/selection/`                           | Je Studiengang ein aktuelles Modulhandbuch auswählen (Exa vor PDF, Dubletten zusammenführen)                                                                                    |
| `scripts/01_preprocess.py`               | `modules/selection/` (Default)                                                | `output_<run-tag>/01_chunks/`                  | Module in Chunks à 10 aufteilen, unnötige Metadaten vorab entfernen                                                                                                             |
| `scripts/02_process.py`                  | `output_<run-tag>/01_chunks/`                                                 | `output_<run-tag>/02_llm_output/<prompt-tag>/` | Je Chunk ein API-Call ans LLM mit einem Prompt; ein Aufruf pro Prompt (z.B. CE, SDG)                                                                                            |
| `scripts/03_postprocess.py`              | `modules/selection/` (Default) + beliebig viele `02_llm_output/<prompt-tag>/` | `output_<run-tag>/03_modules_enhanced/`        | Chunks zusammenführen, entfernte Metadaten wieder anreichern, je Modulhandbuch als JSON + CSV exportieren; mehrere Prompt-Läufe in einem Aufruf statt verketteter Einzelaufrufe |
| `scripts/04_dashboard.py`                | `output_<run-tag>/03_modules_enhanced/`                                       | `output_<run-tag>/04_dashboard/`               | Statistische Auswertungen, interaktives HTML-Dashboard                                                                                                                          |

**Kompletter Durchlauf (**`run.py`**)**:

```bash
#pip install -r requirements.txt
python run.py --prompt prompts/prompt_ce_v0_9.md prompts/prompt_sdg_v0_9.md \
              --model gpt-5.5 --max-workers 10 --stop-after 24
```

Legt `output_<Zeitstempel>/` an (oder `output_<run-tag>/` mit `--run-tag <run-tag>`, z.B. für
`output_run_01/` vs. `output_run_02/` zum Vergleichen) und führt Schritte 1-4 nacheinander aus.
Schritt 0 (`00_auswahl_modulhandbuecher.py`) ist optional (`--steps 0,1,2,3,4`), weil
`modules/selection/` meist schon aktuell ist. `--dry-run` zeigt die geplanten Aufrufe, ohne sie
auszuführen; `--steps 4` mit demselben `--run-tag` baut z.B. nur das Dashboard für einen
bestehenden Lauf neu. `python run.py --help` für alle Optionen.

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

**Überlegungen**:

- Eventuell die zusätzlichen Metadaten wie Studiengang, etc., welche sich während eines Modulhandbuchs nicht ändern, trotzdem schon in den .csv Dateien des jeweiligen Modulhandbuches mit angeben. --> Einheitliche Spalten, egal ob CSV für alle Modulhandbücher oder für einzelne Modulhandbücher
- Logdateien bei Fehlermeldungen, falls z.B. beim CSV Export was schief geht?
- Datei- und Script-Benennungen: [29.09.26] auf nummerierte Stufen-Präfixe umgestellt (`00_`-`03_`), siehe Ordnerliste oben. Reihenfolge der Steps ergibt sich jetzt direkt aus der Nummerierung.

**Verbesserungspotenzial Dashboard**:

- Drop-Down Menü mit integriertem Suchfeld und "fuzzy search"
- Bei Studiengangsvergleich: Filterung nach:
  + Studiengänge ("alle Studiengänge", oder einzeln an-/abwählbar, integriertes Suchfeld mit "fuzzy search", alle Studiengänge einzelner Fachbereiche an-/abwählen)
  + ce.bezug alle Werte, 0, 1, 2, 3, 4, 5
  + eeindustrie.bezug alle Werte, 0, 1, 2, 3, 4, 5
- 

**Hürden, fehlerhafte Inputdaten, etc.**:

- Uneindeutige Benennungen:
  + Feld `studiengang` in `cid_1026_doc_Module-Descriptions_BBA-PO25_Apr25-modulliste.json`
    * Allgemein für die Modulliste und bei einem Modul deckungsgleich
    * Alle anderen Modulen unter sich deckungsgleich, aber nicht mit der allgemeinen Bezeichnung...
  + Feld `andere_studiengaenge` --> Benennung oft kryptisch mit Abkürzungen und ungleich den Werten in den Feldern `studiengang` ...
- Identische Module "Geschäftsmodelle in der 'Green Economy' (Business modelling for the 'Green Economy') (6 CP)" und "Green Economy" in der selben modulliste.json wie auch in der PDF Vorlage. --> Zwei JSON Objekte, wegen fehlerhaftem Eintrag in PDF (`Modulhandbuch_IM_Teilzeit_2026_05.pdf`)
- Identische Module in verschiedenen Studiengängen kaum zu identifizieren, da die Felder `studiengang` und `verwendung_andere_studiengaenge` keinem einheitlichen Benennungsschema folgen und kaum korrekterweise miteinander abgeglichen werden können.
  + Theoretisch für statistische Auswertungen, wenn z.B. nach Fachbereichen oder über alle Module hinweg ausgewertet werden soll, braucht es Infos wie:
    * Dict mit Studiengängen, Fachbereichen, Standorten (ggf. standortübergreifend!), und ein eindeutiges Mapping welche Module in welchen Studiengängen vorkommen. Letzteres ist nicht wirklich machbar, ohne eindeutige Kennung der Module. (Prüfungsnummer???) (Feld `fachbereich` vorhanden, aber oft `null` als Wert, zum Teil inkorrekte Angaben in Input Daten? Beispiel `"fachbereich": "Logistik und Supply Chain Management"` in `cid_20672_doc_Modulhandbuch_WiPsy_Master_berufsbegleitend_2026_05-modulliste.json`)

# Cheatsheet

###########

In Ordner `02_llm_output/` Module mit mindest `ce.bezug` Wert finden (quick and dirty, bash, overview) via grep
`grep -E 'modulbezeichnung|"bezug":' ./* | grep -v null | grep -E -B1 '"bezug": 3' | grep -A1 modulbezeichnung`

# Logs

###### 

Hinweis: Die Logs unten sind ein historisches, chronologisches Protokoll - die darin
verwendeten Skriptpfade/Ordnernamen (`00_xml2json.py`, `00_modulliste_all_20261109/`,
`systemprompt_ce_v0_8.md`, ...) entsprechen dem Stand VOR der Umstrukturierung vom
10.11.26 (siehe oben) und werden hier nicht nachträglich umgeschrieben.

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
- Neu: `run.py` orchestriert Schritte 0-4 in einem Aufruf, schreibt nach `output_<run-tag>/` inkl. `run_info.json`-Manifest; ältere, nicht mehr gepflegte Läufe liegen unter `archive/legacy_runs/`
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

# Notes

#######

- DG-HochN SDG-Ziele Lehre (Hochschulverband für Nachhaltigkeit in der Lehre)
  + Lernziele für SDG
- Prorektorat für Studium und Lehre -> Kompetenzcluster
- PDF -> json: Repo zum Laufen kriegen für aktuelle JSON files, da nicht alle MHB als JSON vorhanden und nicht alle aktuell sind

# Studiengänge an der FH SWF, Modulsuche

########################################

Übersicht zu Studiengängen an der FH und Sammlung von Modulen, die thematisch zu KreisEL passen.

**Keywords**:

- nachhaltig, Nachhaltigkeit, ökologisch, zirkulär, Kreislauf, Umwelt
- sustainable, Sustainability, ecological, circular, environment, environmental

\--> Keyword-Suche für Stichproben gut, aber nicht für Vollständigkeit, da relevante Module nicht immer explizit die Keywords enthalten.

## FH-SWF Ansprechpartner*innen

---------------------------------------------

Ansprechpartner*innen:

- Studienkoordination? (SG 2.1?)
  + Koordinator*innen für einzelne Studiengänge -> vermutlich über 50 (je 1 je Studiengang)
- SG 2.1 Akkreditierung u. Reakkreditierung (Studienkoordination) https://www.fh-swf.de/de/ueber_uns/beschaeftigte_1/verwaltungunddezernat/dezernat2/sg21/index.php
- Stabstelle Nachhaltigkeit https://www.fh-swf.de/de/ueber_uns/beschaeftigte_1/organisation_1/beauftragteundvertretung/stabstelle_nachhaltigkeit/index.php Christine Schneider -> Vorarbeit, Erfassung des ESG-Bezugs von Studiengängen
  + Erfassung Nachhaltigkeitsbezug 1-5 (1: **am Rande** 2: **implizit**, 3: **explizit**, 4: **explizit (Kernanteil)** 5: **explizit (fachübergreifend)**, Erfassungskriterien z.B. min. 2 explizit genannte Nachhaltigkeitsaspekte, ...
  + Kategorien (sehr viele) z.B. Nachhaltige Mobilität, Nachhaltige Energieversorgung, Nachhaltiger Tourismus, ...
  + Manuelle korrektur z.B. Grundlagen Physik raus, da kein direkter Bezug gegeben (sehr indirekt)

Neues System für Prüfungsordnungen und Modulhandbücher: Exa -> extra Eintrag für Nachhaltigkeitskompetenzen/SDG-Bezug: https://hochschulportal.fh-swf.de/qisserver/pages/cm/exa/curricula/genericRailsSearchUnitsSimple.xhtml?\_flowId=searchCourseOfStudyForModuleDescription-flow

**Überlegungen**:

- Was ist mit "Grundlagen-Kompetenzen" ohne Nachhaltigkeitsbezug, die sich "nachhaltig" einsetzen lassen?
  + Beispiel: KI-gestützte Stoffstromanalyse in Recyclinganlagen mit KI + Messtechnik/Sensorik + BWL (Wasteflow)
  + Kompetenzen "neutral", Nachhaltigkeit anwendungsabhängig
  + \--> SDG-Bezug in allgemeinen Modulen schaffen? Z.B. einleitend Beispiele nachhaltiger Anwendungen? Wie SDG Bezug von z.B. Mathematik herstellen? Sinnvoll?
- Nachhaltigkeitskompetenzen:
  + allgemein vs.(?) speziell mit Bezug zur CE in der E&E-Industrie; FH SWF & KreisEL
  + "fachübergreifend, explizit" nur in Relation zum Studiengang von Bedeutung, bei KreisEL Unterscheidung zwischen "fachübergreifend" und "fachspezifisch" nicht relevant, stattdessen nur E&E-Industrie-Bezug relevant
  + SDG- und CE-Bezug differenzieren oder nicht? (CE für KreisEL relevant, SDG für KreisEL nur bedingt relevant)
- Potentialerfassung?
  + Möglichkeit zur Inkorporation von Nachhaltigkeits-/CE-Themen falls nicht schon enthalten
  + Beispiel El. Maschinen/Antriebstechnik/Leistungselektronik --> Energieeinsparpotentiale
  + Wie potentielle Inhalte ermitteln?

Modulmapping:
\- Studiengang/-gänge
\- Standort
\- Lehrende

Visualisierung:
\- x/y-Achsen (CE/E&E-Industrie-Bezug) statt Force-directed Network Graph

**Fragen**:

- [ ] Datenbank mit allen Modulen vorhanden? Mit den Infos: Modulbezeichnung, Studiengang/-gänge, Standort, Lehrende [SG2.1?]

---------------------------------------------

# Archiv

---------------------------------------------

Alte Testläufe... Vor Chunking und vor dem Entfernen unnötiger Metainformationen vor den API Calls.

```python
# NOTIZEN (Chronologisch)

# Test: v0.1.py, prompt v9.1, model gpt-5.5 für ein(!) Modul:  Wirtschaftspsychologie B.Sc. FPO19_11_2025/schlusselkompetenzen_b_analysis.json 
# ACHTUNG!!! KOSTEN ca. 0,40 $ für 1 Modul! TEUER!!! --> Bei 1000 Modulen ca. 400 $!!! 
# EVENTUELL DOCH LIEBER LOKALES LLM NUTZEN.

# Run mit v0.2.py, prompt v9.1, model gpt-5.5 für ganzes modulhandbuch Wirtschaftspsychologie B.Sc. FPO19_11_2025.json (160 Module):
# 3.09 $ - 2.34 $ = 0.75 $ für Errormeldung: "Die Modulliste ist zu umfangreich, um sie in einer einzelnen Antwort vollständig, regelkonform und ohne Kürzung als valides JSON-Array auszugeben. Bitte teilen Sie die Module in kleinere Pakete auf, z. B. Seiten 11–60, 61–120, 121–180 und 181–269; ich analysiere dann jedes Paket vollständig im geforderten JSON-Format."

# Run mit v0.2.py, prompt v9.1, model gpt-5.5, aber mit chunking (10 Module pro Chunk) für erstes Chunk: 
# 3.22 $ - 3.09 $ = 0.13 $ für 10 Module, also ca. 2.08 $ für 160 Module, bzw. 13.00 $ für 1000 Module. Immer noch teuer, aber deutlich günstiger als 400 $ für 1000 Module ohne Chunking.
# Fehler! In "raw" ist nur die Bachelorarbeit (ein Modul) beschrieben. Alle anderen 9 Module aus dem mitgelieferten Chunk fehlen! 

# Run mit v0.2.py, prompt v9.1, model gpt-5.5, aber mit chunking (10 Module pro Chunk) für erstes Chunk UND JSON-Array als erwartetes Ausgabeformat, solidere Abspeicherung der Ausgabe-Rohdaten und Validierung der Ausgabe (Vergleich Modulanzahl Input und Output)
# 3.49 $ - 3.21 $ = 0.28 $ für 10 Module; 28.00 $ für 1000 Module. Teuer, aber besser als ohne Chunking. 
# Kein Fehler. Alle 10 Module in Chunk korrekt in der Ausgabe enthalten.

# Chunk à 10 Module, gpt-5-mini, prompt v9.1: 3.51 $ - 3.49 $ = 0.02 $ für 10 Module; 2.00 $ für 1000 Module.
# Note: Felder "seite: null", "credits: null" und "ist_pflichtmodul: null" in Ausgabe, obwohl nicht in gefilterten Input-Modulen enthalten. ??? 

# Run v0.3.py, prompt ce_v0_1, model gpt-5-mini, chunking (10 Module pro Chunk) für Chunk 1/16: ?.?? $ für 10 Module (danach 3.53 $, ca. 0.04 $?)
# Run v0.3.py, prompt ce_v0_1, model gpt-5-mini, chunking (10 Module pro Chunk) für Chunk 2/16: 0.03 $ für 10 Module (danach 3.56 $)
# Run v0.3.py, prompt ce_v0_1, model gpt-5-mini, chunking (10 Module pro Chunk) für Chunk 3/16: 0.02 $ für 10 Module (danach 3.58 $)
# Run v0.3.py, prompt ce_v0_1, model gpt-5-mini, chunking (10 Module pro Chunk) für Chunk 4/16: 0.02 $ für 10 Module (danach 3.60 $)
# Chunks 5/16 bis 16/16: 3.78 $ - 3.60 $ = 0.18 $ für 111 Module, also ca. 0.016 $ pro Modul.
```

## Überlegungen zu Bewertungskriterien

---------------------------------------------

**Deprecated!**

Nachhaltigkeitsbezug: direkt, indirekt, keine Relevanz (3|1|0)
E&E-Bezug: direkt, indirekt, keine Relevanz (2|1|0)

\--> Gesamtwertung: 0..5 (0=keine Relevanz, 5=direkte Relevanz)

Beispiele (nicht abschließend):

- **Nachhaltigkeitsbezug/-anschlussfähigkeit**:
  + **direkt**: Kreislaufwirtschaft (CE), Nachhaltigkeit, Recyclingtechnik, Eco Product Design, Life Cycle Assessment (LCA), Product Carbon Footprint (PCF), ESG, Umwelt- und Ressourcenmanagement, kritische Rohstoffe (CRM), Lieferkettensorgfaltspflichtengesetz (LkSG), Kreislaufwirtschaftsgesetz, Umweltrecht, Ressourceneffizienz, Energieeffizienz, Elektrochemie, elektrische Antriebe, Batterietechnik, WEE
  + **indirekt**: Werkstoffkunde, Produktionsplanung, Energiemanagement, Produktions-, Fertigungs- und Verfahrenstechnik, Produktentwicklung/Konstruktion, Qualitätsmanagement, Chemie
  + **keine Relevanz**: kein Bezug zu Nachhaltigkeit/Kreislaufwirtschaft
- **E&E-Industrie-Bezug/-Anschlussfähigkeit**:
  + **direkt**: Elektrotechnik, Elektronik, Batterietechnik, Halbleitertechnik, Mikroelektronik, Aktorik/Sensorik, Mess-, Regelungs-, Automatisierungstechnik, Digitalisierung, Datenanalyse, KI, Simulation, Produktionstechnik, Fertigungstechnik, Verfahrenstechnik, Produktionsplanung, Werkstoffkunde allgemein, Kunststofftechnik
  + **indirekt**: Mathematik, Physik, Chemie, Informatik, allgemeine BWL, Projektmanagement, wissenschaftliches Arbeiten, Produktentwicklung/Konstruktion, Qualitätsmanagement, Energiemanagement
  + **keine Relevanz**: kein Bezug zu E&E

Statt *direkt*/*indirekt*/*keine Relevanz* evtl. lieber *explizit*/*implizit*/*kein Bezug*?

## Schema für Dateinamen von Modulhandbüchern

---------------------------------------------

<Hochschul-Kürzel>*<Studiengang>*<Abschluss>.pdf

Regeln:

- Sonderzeichen wie Bindestriche, Punkte, Leerzeichen mit Unterstrich ersetzen.
- Maximal ein Unterstrich hintereinander.
- Jahreszahl (und Monat) bezogen auf "Stand", optional

Beispiel:
FH_SWF_Agrarwirtschaft_M_SC_202603.pdf

**Anmerkung:** Bei FH SWF Standort relevant, da Studiengänge mehrfach an verschiedenen Standorten mit Variationen im Curriculum angeboten werden!
**Anmerkung:** Datum der Prüfungsordnung bzw. Modulhandbuch relevant, wegen Anpassungen im Curriculum über die Jahre!

## Download via CLI

---------------------------------------------

Mit `wget`:

```bash
wget LINK -O "OUTPUT-FILENAME"
```

Bsp.:

```bash
wget https://www.fh-swf.de/media/neu_np/hv_2/downloads_der_studiengangsseiten/fb_aw_4/agrarwirtschaft_b_sc__und_m_sc_/Modulhandbuch_Master_MPO_2025_2026-03-02.pdf -O FH_SWF_Agrarwirtschaft_M_SC_202603.pdf
```

## Prompt für ChatGPT

---------------------------------------------

1. zur Formulierung eines System-Prompts zur Modulhandbuch-Analyse und
2. zum Erstellen eines Scripts zur automatisierten Nutzung von ChatGPT via API für alle Modulhandbücher PDFs https://chatgpt.com/share/6a437823-e454-83ed-8ae8-bea153688783

Prompt:

```
# Rolle

Hilfe bitte bei der automatisierten Textanalyse von Modulhandbüchern, bei denen Module gesucht werden sollen, die unmittelbar Themen der Kreislaufwirtschaft und Nachhaltigkeit in der Elektro- und Elektronikindustrie behandeln oder dafür relevante Themen behandeln. 

Da es sich um mehrere Dutzend Modulhandbücher handelt, soll jedes Modulhandbuch einzeln durch ein LLM ausgewertet werden. Du unterstützt 1.) durch Prompt-Formulierung und 2.) durch Script-Formulierung zur automatisierten Nutzung eines LLMs via API.

# Hintergrund

Für ein Drittmittelprojekt KreisEL zur Unterstützung der Transformation hin zu mehr Kreislaufwirtschaft in der Elektro- und Elektronikindustrie soll zunächst analysiert werden, welche Themenbereiche die für diese Transformation notwendig sind bereits in Studiengängen bzw. Modulen an der FH SWF gelehrt werden. 

Zur Vorbereitung habe ich die Modulhandbücher aller 68 aktuellen und zwei von auslaufenden, aber eventuell passenden Studiengängen mit thematischer Überschneidung heruntergeladen (abzüglich ein Modulhandbuch, das noch nicht vorlag) und einheitlich benannt nach dem Schema: 
FH_SWF_<Studiengangsname_ggf._extra_Infos>_<Abschlusskürzel>.pdf
z.B. 
FH_SWF_Elektrotechnik_Hagen_B_Sc.pdf (oder ähnlich)

Die Modulhandbuch PDFs befinden sich alle im gleichen Ordner. Ein paar Studiengänge aus dem Fachbereich Technische Betriebswirtschaftslehre sind davon ausgeklammert, da die Modulhandbücher nicht in PDF-Format vorliegen. (Etwa 5 verwandte Studiengänge.) Die Links führten zum Hochschulportal, wo diese interaktiv in HTML Format im Browser betrachtet werden können. Die Analyse dieser Studiengänge ist für später (nach den gesammelten PDFs) vorgesehen.

Zum Teil werden mehrere Varianten eines Studiengangs angeboten, zum Beispiel in Teilzeit und in Vollzeit. In diesen Fällen ist nur das (leicht umfangreichere) Modulhandbuch der Vollzeit-Variante heruntergeladen worden. Teilweise wird ein Studiengang auch im Verbundstudium (berufsbegleitend) oder im Präsenzstudium (Vollzeit/Teilzeit) oder gar dual (Duales Studium) angeboten. Die Modulhandbücher haben in der Regel große inhaltliche Überschneidung, aber etwas andere Schwerpunkte, Gewichtungen, Tiefe je Thema. Zum Teil werden Studiengänge auch an verschiedenen Standorten angeboten, die FH SWF ist ja auf mehrere Standorte (Hagen, Iserlohn, Lüdenscheid, Soest, Meschede) verteilt, zum Teil mit unterschiedlichen Abschlüssen. (B. Sc. oder B. Eng. für ein Elektrotechnik Studium)

Einige Modulhandbücher werden von mehreren Studiengängen verwendet. Einige haben vermutlich keine Module mit irgendeiner Themenüberschneidung (z.B. Frühpädagogik). 

# Aufgabe

1.) formuliere bitte eine konzise Prompt für ein LLM, welche zur Analyse eines Modulhandbuches genutzt werden kann. Als Ausgabe soll eine Liste der für das Projekt KreisEL relevanten Module gelistet werden mit den Informationen:
- Name des Moduls
- Relevanz: sehr direkt (bei direkter Themenbehandlung Kreislaufwirtschaft/Nachhaltigkeit in der Elektro-/Elektronikindustrie), direkt (z.B. Kreislaufwirtschaft allgemein, Kreislaufwirtschaftsgesetz, Nachhaltiges Produktdesign, Technikfolgenabschätzung, ...), indirekt (Werkstoffkunde, nachhaltige Kunststoffproduktion, CO2 Fußabdruck Berechnung, ...) 
- Relevante Modulinhalte:

Optimiere für die Prompt gerne die Vorgabe, der auszugebenden Informationen im Hinblick auf gute Nutzbarkeit im Projekt. (Übersicht bisheriger Lehrinhalte zu dem Projektthema.) Passe insbesondere gerne die Einstufung der Relevanz an. Sowohl Abstufung und als auch thematische Einordnungen je Stufe.

2.) Schreibe ein Script (z.B. Python, oder auch Bash) zur automatisierten Abfrage eines LLMs (ChatGPT über die OpanAI API, angepasst damit dieses über die K!mpuls-Projekt der FH SWF laufen kann via https://www.ki.fh-swf.de mit dem FH SWF Endpoint und für Mitarbeitende frei gegebenen API key) mit der in 1.) formulierten Systemprompt und der nächsten PDF. 

Optional: Falls förderlich, kannst du im Script auch Funktionen unterbringen, welche die vorstrukturieren z.B. wie Python Library Docling als json-File, oder mit ähnlichen Ansätzen, falls das die Analyse des Modulhandbuchs erleichtert. 
```

## Prompt 2 (für Claude)

---------------------------------------------

Bitte erstelle ein Webcrawler Script in Python, welches die im folgenden aufgelisteten Aufgaben erfüllt.

Zunächst ein paar Informationen zum Vorgehen.
Ausganspunkt für die Webcrawler ist die Website mit Studiengangsliste:

https://www.fh-swf.de/de/studienangebot/studiengaenge/index.php

Auf dieser gibt es es 68 Links zu anderen Unterseiten der FH-SWF Website, auf denen die 68 verschiedenen Studiengänge vorgestellt werden.
Identifizierbar sind die Links im Quelltext der Seite anhand der span Elemente der Klasse "fh-iconfont icon--arrow-right-long fc--secondary". 
Deren parent node sind Elemente der Form: <a class href="..." title="..."> aus denen der jeweilige Studiengangname (title) und der Link (href) entnommen werden kann.

Beispiel:

```html
<a href="/de/studienangebot/studiengaenge/hagen_3/betriebswirtschaftslehre__berufsbegleitendes_verbundstudium_/index.php" title="Betriebswirtschaftslehre B.Sc. (berufsbegleitendes Verbundstudium)" class=""> <span class="fh-iconfont icon--arrow-right-long fc--secondary"></span></a>
```

Ziel des Scriptes ist es iterativ den Websitequelltext jeden dieser Links einzeln temporär herunterladen und nach einem Link zur aktuellen (sprich neusten) Version des Modulhandbuchs heraussuchen.

Websiteaufbau (Verlinkungsschema):
Webseite mit Studiengangsliste -> Webseite mit Studiengangsvorstellung -> Webseite mit Infos zu Modulhandbüchern und Prüfungsordnung -> Links zu verschiedenen PDFs

Hier die einzelnen Aufgabenschritte in Kürze:
1\. Obige Website mit Studiengangsliste durchcrawlen und Links zu Vorstellungs-Webseiten ("href") der einzelnen Studiengänge inkl. Name der Studiengänge ("title") in Liste speichern.
2\. "title" Liste (mit Studiengangsnamen) formatieren: Sonderzeichen entfernen
3\. Leere CSV Datei mit zwei Spalten anlegen zum sammeln von: Studiengangsname (formatiert); Array aus in Frage kommenden Links für das zugehörige Modulhandbuch
4\. Durch Liste mit Link-Studiengangsnamen-Tupel iterieren und für jeden Studiengang:
4a. Quelltext von Website mit Studiengangsvorstellung nach einem Link zur Webseite mit Infos zu Modulhandbüchern und Prüfungsordnung durchsuchen. Der Link sollte in der url oder im title einen der folgenden Begriffe (case insensitive) enthalten: "Modul", "Modulhandbücher", "Modulhandbuecher" o.ä.
4b. (Bei gefundenem Link) Quelltext von Website mit Infos zu Modulhandbüchern und Prüfungsordnung nach href Links zu .pdf Dateien durch crawlen und alle Links zu PDF-Dateien in der angelegten CSV Datei mit Studiengangnamen als neue Einträge hinzufügen. Bei mehreren PDF-Links pro Studiengang, diese als seperate Einträge immer mit Studiengangsnamen angeben.

Die mittels Webcrawling gesammelte Daten in der CSV-Datei sollen im Anschluss mithilfe eines LLMs auf valide Links reduziert werden, welche zum jeweiligen aktuellen (neusten) und für den Studiengang korrekten Modulhandbuch führen.

## Prompt 1 (fehlerfrei von ChatGPT) https://chatgpt.com/share/6a390636-2990-83ed-a11b-fc19e48b87c1

---------------------------------------------

[Liste von Studiengangnamen vorformatieren, Kürzel für Abschluss raus schneiden und als extra Spalte ablegen, als Tabelle ausgeben]

Bitte formatiere die angehängte Liste von Studiengängen entsprechend der folgenden Vorgaben:

1. Entferne in jeder Zeile alle Textbestandteile von Beginn bis einschließlich des letzten "|" und gegebenenfalls darauf folgenden Leerzeichens.
2. Ersetze alle Sonderzeichen wie " ", ".", "&", "(", ")", "/", ":", "-", durch "\_".
3. Reduziere mehrfache direkt aufeinander folgende "*" zu einfachen "*".

Gebe im Anschluss die formatierte Liste als zweispaltige Tabelle aus, sodass diese direkt in die Zwischenablage kopiert werden können. Die beiden Spalten sollen enthalten:

1. Studiengangname (formatiert) mit entferntem Kürzel für den Abschluss (wie z.B. "M_Sc", "M_A" oder "B_Sc", etc.)
2. Kürzel für den Abschluss (wie z.B. "M_Sc", "M_A" oder "B_Sc", etc.)

Hier ist die Liste an Studiengängen:

<Liste https://www.fh-swf.de/de/studienangebot/studiengaenge/index.php (Listenansicht) hierhin kopiert>