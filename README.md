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
hochschulprofil.toml       # alles Hochschulspezifische der Schritte 1-4 (siehe „Anpassung an eine andere Hochschule“)
scripts/
  _common.py                # gemeinsame Hilfsfunktionen (REPO_ROOT, -i/--input-Handling, ...)
  _konfiguration.py         # liest und prüft Hochschulprofil und Codelisten (als Skript: Übersicht und Abgleich mit den Prompts)
  _modulindex.py            # Inhaltskennung inhalt_id, Verwendungen, Dokument-Aliase, Varianten (auch als Skript: Kennzahlen)
  _reliabilitaet.py         # Reliabilität aus Mehrfachbewertungen bzw. Vergleich zweier Läufe (ohne API-Kosten)
  00_auswahl_modulhandbuecher.py
  01_preprocess.py
  02_process.py
  02_batch.py               # Alternative zu 02_process.py über die Batch API (asynchron, ev. bis ca. 50 % günstiger)
  03_postprocess.py
  04_dashboard.py
  anknuepfung_v0_9.py
modules/
  json/                     # alle Modulhandbücher als JSON Dateien (aus HISinOne und aus PDFs extrahiert, übernommen von extern)
  selection/                # kuratierte Auswahl von Modulhandbüchern (output von 00_auswahl_modulhandbuecher.py)
  studiengaenge.db          # Metadaten zu den Modulhandbüchern (übernommen von extern)
prompts/
  codelisten.toml           # Codes und Bezeichnungen der Bewertungsschemata (Stufen, Eingriffstiefen, R-Strategien, SDGs, ...)
  prompt_ce_v<nr>.md        # Prompt für Kreislaufwirtschaft (CE) und Elektrotechnik und Elektronikindustrie
  prompt_sdg_v<nr>.md       # Prompt für Nachhaltigkeitsziele der UN (SDG)
  begleitdokument_bewertungsschemata_v<nr>.md   # Erklärt die Bewertungsschemata, enthält Changelog für Promptversionen
output/run_<run-tag>/       # Verzeichnis für ein kompletter Lauf (Default: Zeitstempel, siehe `run.py --run-tag`)
  run_info.json             # Manifest: Tag, Prompts, Modell, Argumente je Schritt
  01_chunks/                # Modulhandbuch Chunks mit _modulindex/ (module.json, verwendungen.csv, index_info.json)
  02_llm/<prompt-tag>/      # durch LLM bewertete Modulhandbuch Chunks; je Prompt ein Ordner (Name aus prompt_<prompt-tag>.md, sonst 1, 2, ...)
  03_modules_rated/         # kuratierte Auswahl von Modulhandbüchern angereichert mit LLM-Bewertungen
  04_dashboard/             # interaktives HTML-Dashboard zur Visualisierung der bewerteten Modulhandbücher
```

## Anwendung der Skripte

Einheitliche Konvention über alle Skripte in `scripts/` hinweg:

- `-i`/`--input`: primäre Eingabe. Akzeptiert eine oder mehrere Dateien und/oder Ordner gemischt (z.B. um nur eine Teilmenge der Modullisten zu verarbeiten statt immer eines ganzen Ordners).
- `-o`/`--output`: Zielverzeichnis. Bei den Schritt-Skripten (01-04) immer Pflichtangabe (kein stiller Default), weil die Ausgabe immer zu einem bestimmten Lauf gehört; nur die beiden Skripte, die den langlebigen Bestand in `modules/` pflegen (00_xml2json, 00_auswahl), haben sinnvolle Standardpfade.
- Debug-/Zwischendateien (rohe LLM-Antwort, wieder zusammengefügte Chunks vor der Anreicherung) werden nur auf Wunsch gespeichert (`--save-raw`, `--keep-merged-chunks`) und ihr Pfad wird automatisch aus `--output` abgeleitet (z.B. `<output>/_raw/`), statt eine eigene, mitzupflegende Ordnerangabe zu verlangen.

| Skript                                     | Input                                                                            | Output                                                 | Beschreibung                                                                                                                                                                                            |
|--------------------------------------------|----------------------------------------------------------------------------------|--------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `run.py` (Wrapper für die anderen Skripte) | `modules/selection/` (Default); oder `modules/json` + `modules/studiengaenge.db` | `output/run_<run-tag>/`; optional `modules/selection/` | Führt alle Skripte der Pipeline aus (Default 01 bis 04)                                                                                                                                                 |
| `scripts/00_auswahl_modulhandbuecher.py`   | `modules/json/` + `modules/studiengaenge.db`                                     | `modules/selection/`                                   | Je Studiengang ein aktuelles Modulhandbuch auswählen, Metadaten aus der Datenbank ergänzen und unter kurzem Namen speichern (`cid_<cid>_his_<his-id>.json` bzw. `cid_<cid>_doc_<his-id \\| d<n>>.json`) |
| `scripts/01_preprocess.py`                 | `modules/selection/` (Default)                                                   | `output/run_<run-tag>/01_chunks/`                      | Module in Chunks à 10 aufteilen; ans LLM gehen nur `modul_id`, `modulbezeichnung`, `inhalte`, `qualifikationsziele` (Whitelist); `--dedup`: jedes inhaltsgleiche Modul nur einmal                       |
| `scripts/02_process.py`                    | `output/run_<run-tag>/01_chunks/`                                                | `output/run_<run-tag>/02_llm/<prompt-tag>/`            | Je Chunk ein API-Call ans LLM mit einem Prompt; ein Aufruf pro Prompt (z.B. CE, SDG)                                                                                                                    |
| `scripts/02_batch.py`                      | `output/run_<run-tag>/01_chunks/`                                                | `output/run_<run-tag>/02_llm/<prompt-tag>/`            | Wie 02_process.py, aber über die Batch API: `submit` → (bis 24 h, Rechner darf aus sein) → `status` / `collect`; identische Prompts und Ergebnisdateien                                                 |
| `scripts/03_postprocess.py`                | `modules/selection/` (Default) + beliebig viele `02_llm/<prompt-tag>/`           | `output/run_<run-tag>/03_modules_rated/`               | Chunks zusammenführen, entfernte Metadaten wieder anreichern, je Modulhandbuch als JSON + CSV exportieren; mehrere Prompt-Läufe in einem Aufruf statt verketteter Einzelaufrufe                         |
| `scripts/04_dashboard.py`                  | `output/run_<run-tag>/03_modules_rated/`                                         | `output/run_<run-tag>/04_dashboard/`                   | Statistische Auswertungen, interaktives HTML-Dashboard                                                                                                                                                  |

**Dateinamen** (die Ordnernamen zeigen den Verarbeitungsstand, nicht die Dateinamen):

| Schritt     | Beispiel                                                                                                                                               |
|-------------|--------------------------------------------------------------------------------------------------------------------------------------------------------|
| 0 Auswahl   | `modules/selection/cid_256_doc_d01.json`, `modules/selection/cid_835_his_8016.json`                                                                    |
| 1 Chunks    | `01_chunks/cid_256_doc_d01_c01of11.json` (nicht gefundene Module: `01_chunks/nf/cid_256_doc_d01_nf.json`); mit `--dedup`: `01_chunks/u_c001of211.json` |
| 2 LLM       | `02_llm/ce_v0_9/cid_256_doc_d01_c01of11.json`, roh: `02_llm/ce_v0_9/_raw/<gleicher Name>`; mit `--dedup`: `02_llm/<tag>/u_c001of211.json`              |
| 3 bewertet  | `03_modules_rated/cid_256_doc_d01.json` + `.csv`, optional `_merged_chunks/ce_v0_9/cid_256_doc_d01.json`; Modulindex `03_modules_rated/_modulindex/`   |
| 4 Dashboard | `04_dashboard/dashboard.html`                                                                                                                          |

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

- `python run.py --dedup ...` (neuer `--run-tag`): Schritt 1 schreibt jede zu bewertende Einheit einmal (`01_chunks/u_c<n>of<N>.json`), geteilte Modulhandbücher (gleiche `mhb_id`, z.B. `doc_d05` für CID 896, 1420, 1427) werden nur einmal ausgewertet (alphanumerisch erste Datei, „Dokument-Alias“), Module ohne Inhalte und Qualifikationsziele nicht gesendet. Schritt 3 verteilt die Ergebnisse auf alle Verwendungen; die Ausgabe je Modulhandbuch bleibt im bisherigen Format.
- Auswahl 19.11.2026: 4.397 Verwendungen → 2.230 Einheiten, davon 2.107 zu bewerten (−49 % der Einheiten, −53 % der Zeichen); 211 statt 470 Chunks je Prompt.
- Jedes Modul in `03_modules_rated/` trägt `inhalt_id`, `verwendungen` (alle Modulhandbücher mit demselben Inhalt) und ggf. `variante` (ähnliche, nicht gleiche Fassungen: gleiche HIS-Modulnummer oder gleicher Titel mit ähnlichem Text; nur Anzeige, nie Übertragung einer Bewertung). Die kanonische Zuordnung steht in `_modulindex/verwendungen.csv` (eine Zeile je Modul und Modulhandbuch).
- `modul_id` (= `inhalt_id`) geht in beiden Modi ans LLM und kommt zurück (Prompts ab v0.10.2 bzw. v0.9.1); 02 ordnet die Antwort darüber zu und fällt nur bei fehlender Kennung auf die Position zurück.
- Dashboard: Mehrere oder alle Studiengänge zählen standardmäßig je Modul (umschaltbar auf je Verwendung); Spalte und Schlagwort „Reichweite“ (Zahl der Studiengänge); im Modulblatt „Verwendet in …“ und „Ähnliche Fassungen“. Gleiche Inhalte mit verschiedener Bewertung (Läufe ohne `--dedup`) sind gekennzeichnet.
- Voraussetzung: Kein Prompt zieht den Studiengang heran (Begleitdokument, Abschnitt 10.2).
- `python scripts/_modulindex.py` zeigt die Kennzahlen für eine Auswahl, `python scripts/_reliabilitaet.py -i output/run_<tag>/03_modules_rated` wertet die Mehrfachbewertungen eines Laufs ohne `--dedup` aus (Krippendorffs Alpha u.a.), `--gegen <Lauf B>` vergleicht zwei Läufe.

**Batch-Modus (OpenAI Batch API,** `scripts/02_batch.py`**)**:

Schritt 2 lässt sich statt synchron (`02_process.py`) über die Batch API ausführen: Anfragen werden
als Datei hochgeladen und beim Anbieter innerhalb von 24 h abgearbeitet, typischerweise zum halben Preis.
Währenddessen muss nichts laufen; der Stand liegt in `02_llm/<prompt-tag>/_batches/` (Manifest
mit Batch-IDs, Request-, Output- und Error-Dateien).

```bash
# über run.py: --run-tag ist Pflicht, derselbe Befehl wird später wiederholt
python run.py --run-tag full --batch --prompt prompts/prompt_ce_v0_10_2.md prompts/prompt_sdg_v0_10_2.md --model gpt-6-luna
# später (holt fertige Batches ab, reicht nur fehlende Chunks neu ein, dann Schritte 3/4):
python run.py --run-tag full --batch --steps 2,3,4 --prompt prompts/prompt_ce_v0_10_2.md prompts/prompt_sdg_v0_10_2.md --model gpt-6-luna

# oder einzeln:
python scripts/02_batch.py submit  -i output/run_full/01_chunks -o output/run_full/02_llm/ce_v0_10_2 --prompt prompts/prompt_ce_v0_10_2.md --tag ce_v0_10_2 --model gpt-6-luna
python scripts/02_batch.py submit  -i output/run_full/01_chunks -o output/run_full/02_llm/sdg_v0_10_2 --prompt prompts/prompt_sdg_v0_10_2.md --tag sdg_v0_10_2 --model gpt-6-luna
python scripts/02_batch.py status  -o output/run_full/02_llm/ce_v0_10_2
python scripts/02_batch.py collect -o output/run_full/02_llm/ce_v0_10_2
python scripts/02_batch.py status  -o output/run_full/02_llm/sdg_v0_10_2
python scripts/02_batch.py collect -o output/run_full/02_llm/sdg_v0_10_2
```

Hinweise: Prompt-Entwicklung besser synchron (schnelles Feedback), Batch für Vollläufe mit fester
Prompt-Version. Chunks ohne Ergebnis lassen sich mit `submit` erneut einreichen oder synchron mit
`02_process.py` nachholen (gleiche `-o/--tag/--model`); Chunks in noch offenen Batches überspringen
beide Skripte. Über den LiteLLM-Hub ggf. `--routing header|managed` nötig (Admins fragen).

## Anpassung an eine andere Hochschule

Die Schritte 1 bis 4 sind nicht an die FH SWF gebunden. Was hochschulspezifisch ist, steht in zwei Dateien; Code und
Dashboard-Vorlage bleiben unverändert. Schritt 0 (`00_auswahl_modulhandbuecher.py`) ist dagegen auf die Quellen der
FH SWF zugeschnitten (PDF- und HISinOne-Extraktion, `studiengaenge.db`) und für andere Hochschulen durch eine eigene
Aufbereitung zu ersetzen.

**Hochschulprofil (`hochschulprofil.toml`)**: Name der Hochschule und Titel des Dashboards, LLM-Endpunkt und Modell,
Fachbereiche mit Kürzeln (z. B. `E&I`) und abweichenden Schreibweisen, die Kennungen der Studiengänge (FH SWF: CID und
EXA-ID) sowie Muster für Dateinamen und Modulnummern. Jeder Eintrag ist in der Datei kommentiert. Alle Abschnitte sind
optional; ohne sie gelten neutrale Standards (keine Kennungen, keine Fachbereichskürzel, Dashboard-Titel „Modulbewertung“).
Ein anderes Profil wählt `run.py --hochschulprofil <Datei>` (auch `04_dashboard.py`) oder die Umgebungsvariable
`HOCHSCHULPROFIL`; Angaben auf der Kommandozeile (`--model`, `--base-url`, `--dashboard-title`) gehen dem Profil vor.

```toml
# Minimales Profil einer anderen Hochschule
[hochschule]
name = "Hochschule Musterstadt"

[[kennungen]]               # Kennung der Studiengänge für Links (#sg=4711) und die Studiengangswahl
name = "SG-Nr."
felder = ["sg_nr"]          # Schlüssel in studiengang_meta
link = true
auswahl = true

[[fachbereiche]]
name = "Fakultät Technik"
kuerzel = "T"
aliase = ["Technik"]
```

**Codelisten (`prompts/codelisten.toml`)**: Bezeichnungen der Bezugsstufen, Eingriffstiefen, Bewertbarkeiten und der
Codes (R-Strategien, CE-Handlungsfelder, E&E-Fachgebiete, SDGs, SDG-Kompetenzfelder), wie sie Dashboard (Achsen,
Schlagworte, Modulblatt) und CSV (eine Spalte je Code) zeigen. Sie gehören zu einer Prompt-Version: Wer Codes oder
Bezeichnungen in einem Prompt ändert, passt die Codelisten an. Schritt 4 gleicht beide ab und warnt bei Abweichungen.

**Eingabedaten** für Schritt 1: je Modulhandbuch eine JSON-Datei `{"studiengang": "...", "modules": [...],
"studiengang_meta": {...}}`. Je Modul nötig sind `modulbezeichnung`, `inhalte` und `qualifikationsziele` (nur diese gehen
ans LLM); das Dashboard nutzt, falls vorhanden, außerdem `credits`, `ist_pflichtmodul`, `studiensemester`, `vertiefungen`,
`fachbereich`, `modulnummer` (Varianten) und `nachhaltigkeit` (SDG-Selbstauskunft). `studiengang_meta` ist optional und
liefert `name`, `fachbereich`, `standort` sowie die Felder der Kennungen. Der Dateiname ist frei wählbar; tragen ihn die
Muster unter `[dateinamen]` aus, dient er als Rückfall für eine Kennung und zur Erkennung geteilter Modulhandbücher.

**Prüfen**: `python scripts/_konfiguration.py` zeigt, was aus Profil und Codelisten gelesen wurde, meldet Fehler mit
Datei und Eintrag und gleicht die Codelisten mit den aktuellen Prompts ab. `python run.py --dry-run` zeigt Profil, Modell
und Endpunkt eines geplanten Laufs.

## Dashboard Funktionen

Ein Demo-Dashboard ist unter [Demo-Dashboard](dashboard.html) erreichbar.

Defaultmäßig gibt es drei Tabs im Dashboard: „Module“ (Status Quo), "Anknüpfung" (Potenzial) und "Studiengänge vergleichen".

### Themenbereiche, Visualisierung und darstellbare Größen

Je nachdem, ob beide Prompts aus `prompts/prompt_ce_v0_10_2.md` und `prompts/prompt_sdg_v0_10_2.md` verwendet wurden, lässt sich zwischen den Themenbereichen "CE & E&E-Industrie" und "SDG" wechseln. Wurde nur eine der beiden Prompts verwendet, erscheint nur der entsprechende Themenbereich.

Kern der Visualisierung in allen Ansichten ist ein 2D Graph (Bubble-Graph oder Punktwolke) und eine tabellarische Liste der Module oder Studiengänge. Die darzustellenden Größen entlang der Achsen im 2D Graph können einzeln ausgewählt werden. Im Template ist _hardcoded_ eine eingeschränkte Auswahl der verfügbaren Achsauswahlen getroffen, um sinnvolle Standardansichten mit funktionierendem Layout zu definieren.

Bei den darstellbaren Größen handelt es sich um verschiedene Metriken, welche über die beiden Prompts `prompts/prompt_ce_v0_10_2.md` und `prompts/prompt_sdg_v0_10_2.md` definiert sind. Darunter fallen zum Beispiel:
- **CE**: Bezug, Handlungsfelder, R-Strategien; Anknüpfung (Ziel-Bezug, Eingriffstiefe, Ziel-Handlungsfelder, Ziel-R-Strategien)
- **E&E-Industrie**: Bezug, Elektrotechnik-Fachgebiete
- **SDG**: Bezug, SDGs, SDG-Kompetenzfelder; Anknüpfung (Ziel-Bezug, Eingriffstiefe, Ziel-SDGs, Ziel-SDG-Kompetenzfelder)

### Filterung und Auswahl

Im Tab "Module" und im Tab "Anknüpfung" lassen sich Module von ausgewählten Studiengängen filtern und anzeigen (Mehrfachauswahl möglich).

Das Dashboard ermöglicht zahlreiche interaktive Filter-, Auswahl- und Sortiermöglichkeiten.

**Einige Features:**
- Filterung anhand von Studiengängen
- Filterung von Modulen mit fuzzy search (Text Suchfeld) für tabellarische Liste, berücksichtigt alle Moduldaten (z.B. Modulbezeichnung, -inhalte, -qualifikationsziele, Feldinhalte aus der LLM-Bewertung, usw.)
- Große 2D Bubble-Graph Achsenauswahl
- Filterung nach Zellen, Zeilen oder Spalten im 2D Bubble Graph (Mehrfachauswahl möglich, s. "Key Shortcuts")
- Filterung nach Schlagworten (Mehrfachauswahl möglich) wie Fachbereiche, Reichweite (Vorkommen in _n_ Studiengängen) CE-Handlungsfelder, R-Strategien, SDGs, ... mit UND-Verknüpfung zwischen Schlagwortkategorien und ODER-Verknüpfung innerhalb einer Schlagwortkategorie. (Wie typische Filter in Onlineshops.)
- Modulauswahl für Detailansicht und Highlighting im Bubblegraph (auch bei wechselnder Achsenauswahl)
- Modulvergleich in der Detailansicht (ein Modul wird "angeheftet", ein zweites zum Vergleich ausgewählt)
- Ansicht als Link: Die Adresse hält Filter, Achsen, Suche, Schlagworte, Auswahl und geöffnete Modulblätter fest (s. „Dashboard URL Parameter“)

**Varianten im Dashboard (Umschalter „Varianten: getrennt | zusammen“)**:

- Varianten sind ähnliche, nicht gleiche Fassungen eines Moduls in verschiedenen Modulhandbüchern (gleiche HIS-Modulnummer oder gleicher Titel mit ähnlichem Text; Feld `variante` aus Schritt 3). Sie sind getrennt bewertet. Keine Änderung an den Schritten 1–3 nötig.
- „getrennt“ (Standard): jede Fassung ist ein eigenes Modul, im Modulblatt unter „Ähnliche Fassungen“.
- „zusammen“: unter „je Modul“ zählt jede Variantengruppe als ein Modul. Text und Bewertung stammen von der häufigsten Fassung in den gewählten Studiengängen (Zahl der Verwendungen); bei Gleichstand alphanumerisch nach Modulname, dann nach dem ersten Studiengang der Fassung, zuletzt nach `inhalt_id`. Reichweite und „Verwendet in …“ umfassen alle Fassungen; abweichende Fassungen sind dort mit `*` und ihrer eigenen Stufe gekennzeichnet. „je Verwendung“ und die Ansicht eines einzelnen Studiengangs behalten die Bewertung jeder Verwendung.
- Startzustand: `04_dashboard.py --varianten-zusammen` bzw. `run.py --dashboard-merge-variants`; in der Adresse `&varianten=zusammen|getrennt` (nur wenn vom Startzustand abweichend). Die Konsole nennt die Zahl der Gruppen (Auswahl 19.11.2026 mit `--dedup`: 149 Gruppen mit 337 Einheiten, 2.042 statt 2.230 Module).

**Key Shortcuts**

- `Strg`/`⌘` + Klick: Mehrfachauswahl von Zellen im Raster.
- `Umschalt` + Klick (Mac: ⇧ + Klick): Modul anheften für den Vergleich.
- `Escape`: Schließt zuerst das Modulblatt mit dem Fokus.

### Dashboard URL Parameter
Die Adresse des Dashboards hält die aktuelle Ansicht fest. Ein Link führt deshalb genau zu dieser Ansicht, und sie bleibt beim Neuladen erhalten. Die Parameter stehen nach dem `#`-Zeichen, z. B. `dashboard.html#ansicht=module&sg=cid_1029&sg=cid_1031&bereich=sdg&y=ce`.

Im Kopf des Dashboards kopiert „Link zu dieser Ansicht kopieren“ die Adresse. „Ansicht zurücksetzen“ setzt alles außer Reiter und Studiengängen auf den Ausgangszustand.

- Die Adresse nennt nur, was vom Ausgangszustand abweicht. Fehlende Parameter gelten als Ausgangszustand.
- Unbekannte Parameter und unpassende Werte werden übergangen. Ein Hinweis unter der Filterzeile nennt sie.
- `x`, `y` und `darstellung` gelten für den Reiter in `ansicht`. Angaben für andere Reiter bleiben unbeachtet.
- Bei einer lokal oder über eine Cloud geteilten Datei verweist der Link auf den eigenen Dateipfad. Für andere zählt dann nur der Teil ab `#`, angehängt an den Pfad zu ihrer Kopie.

| Parameter     | Werte                                                                                                 | Reiter                 | Standard                                         |
|---------------|-------------------------------------------------------------------------------------------------------|------------------------|--------------------------------------------------|
| `ansicht`     | `module`, `anknuepfung`, `vergleich`                                                                  | alle                   | `module`                                         |
| `sg`          | Kennung (`cid_1029`) oder CID (`1029`; Kennung mit `link = true` im Hochschulprofil), mehrfach (`sg=cid_1029&sg=cid_1031`) oder durch Kommas getrennt (`sg=1029,1031`); `alle`, `keine` | Module, Anknüpfung     | erster Studiengang                               |
| `zaehlung`    | `modul`, `verwendung` (nur bei mehreren Studiengängen wirksam)                                         | Module, Anknüpfung     | `modul`                                          |
| `varianten`   | `getrennt`, `zusammen`                                                                                | Module, Anknüpfung     | `--varianten-zusammen` beim Bau, sonst `getrennt` |
| `bereich`     | `ce`, `sdg` (nur, wenn beide Auswertungen vorliegen)                                                  | alle                   | `ce`                                             |
| `art`         | `alle`, `pflicht`, `wahl`                                                                             | alle                   | `alle`                                           |
| `offen`       | `aus`, `ein` (themenoffene Module)                                                                    | alle                   | `aus`                                            |
| `einstufung`  | `alle`, `ohne_eingeschraenkt`, `sicher`                                                               | alle                   | `alle`                                           |
| `x`           | Bezugsstufe des Themenbereichs: `ce`, `ee` bzw. `sdg`                                                  | Module, Vergleich      | `ce` bzw. `sdg`                                  |
| `y`           | Bezugsstufen `ce`, `ee`, `sdg` (ohne den Wert von `x`) und Kategorienlisten `r`, `hf`, `fg`, `g`, `kf`; im Vergleich zusätzlich `ziel` | Module, Vergleich      | Module: `ee` bzw. `g`; Vergleich: `ee` bzw. `ziel` |
| `darstellung` | `ziel`, `tiefe`, `f_r`, `f_hf` (bei `bereich=sdg`: `f_g`, `f_kf`)                                       | Anknüpfung             | `ziel`                                           |
| `kennzahl`    | `mittel`, `median`, `anteil1`, `anteil2`, `anteil3`                                                   | Vergleich              | `mittel`                                         |
| `gewicht`     | `gleich`, `ects`                                                                                      | Vergleich              | `gleich`                                         |
| `suche`       | Suchtext, URL-kodiert; in „Module“ und „Anknüpfung“ die Modulsuche, im Vergleich die Studiengangssuche  | alle                   | leer                                             |
| `schlagworte` | je Gruppe einmal: Liste und Codes, z. B. `schlagworte=hf:6,7&schlagworte=r:8`; Listen siehe unten        | Module, Anknüpfung     | keine                                            |
| `auswahl`     | Raster: Zelle `3-2` (X-Y), Spalte `3-*`, Zeile `*-2`, Zeile „ohne Zuordnung“ `*-oz`, Prüfbereich `P`; Felder-Ansicht der Anknüpfung: Codes; durch Kommas getrennt | Module, Anknüpfung     | keine                                            |
| `modul`       | geöffnetes Modulblatt: `inhalt_id` (`m_e04d70388852`), bei einer Verwendung mit Studiengang (`m_e04d70388852.cid_1029`) | alle                   | keines                                           |
| `angeheftet`  | angeheftetes Modulblatt, Schreibweise wie `modul`; erst ab 1.200 px Fensterbreite                       | alle                   | keines                                           |
| `stand`       | Datenstand, 8 Hex-Zeichen; steht in Links mit Suche, Schlagworten, Auswahl oder Modulblättern          | alle                   | –                                                |

Kürzel der Kategorienlisten: `r` R-Strategien, `hf` CE-Handlungsfelder, `fg` E&E-Fachgebiete, `g` SDGs, `kf` SDG-Kompetenzfelder. Für `y` stehen nur die Listen der vorliegenden Auswertungen zur Wahl. Bei `schlagworte` kommen `fb` (Fachbereich, über das Kürzel ohne Sonderzeichen wie `ei`, `mb` oder, ohne Kürzel, über den Namen wie `sozial-und-gesundheitswissenschaften`) und `rw` (Reichweite, Zahl der Studiengänge) hinzu; die Codes sind die Nummern der Prompts.

Module und Datenstand:
- Module stehen über ihre `inhalt_id` in der Adresse, die auch neue Läufe übersteht. Ändert sich der Text eines Moduls, ändert sich die Kennung. Der Link findet das Modul dann nicht mehr, und ein Hinweis nennt es.
- Bei einer Verwendung steht der Studiengang dabei, damit das Modulblatt diesen Studiengang beschreibt. Steht dasselbe Modul mehrfach im selben Modulhandbuch (Auswahl 19.11.2026: zehn Fälle, neun davon in CID 1412), tragen die weiteren `~2`, `~3` usw.
- `stand` ist eine Prüfsumme über Studiengänge, Verwendungen und Bewertungen, nicht über Texte oder das Erstellungsdatum. Weicht sie beim Öffnen ab, weist das Dashboard darauf hin: Zellen, Treffer und Module können dann andere sein als beim Teilen. Wer eine Ansicht dauerhaft belegen will (z. B. in einem Bericht), legt die Dashboard-Datei des Laufs mit ab.

Beispiele:
- `#ansicht=module&sg=cid_1029&y=sdg`: CE- gegen SDG-Bezug eines Studiengangs, mit Prüfbereich „CE-Bezug höher als SDG-Bezug“.
- `#ansicht=anknuepfung&sg=alle&darstellung=f_hf`: CE-Handlungsfelder heute und mit Vorschlägen über alle Studiengänge.
- `#ansicht=vergleich&kennzahl=anteil3&gewicht=ects&y=ziel`: Studiengänge nach Anteil verbindlicher CE-Bezüge, heute und mit Vorschlägen, nach ECTS gewichtet.
- `#ansicht=module&sg=cid_1029&y=sdg&auswahl=P&modul=m_e04d70388852.cid_1029&stand=e471b813`: Module im Prüfbereich eines Studiengangs, eines davon geöffnet.

Nicht in der Adresse stehen Sortierung, Achsenskalierung, die Form der Verteilung, die Lage des angehefteten Modulblatts und aufgeklappte Abschnitte. Beim Wechsel des Reiters entfällt die Auswahl im Diagramm wie bisher.

Sprungmarken wie der Link zur Lesehilfe ändern die Adresse nicht.


# Datenquelle

Die aufbereiteten Modulhandbücher der Fachhochschule Südwestfalen in JSON-Format in `modules/json/` wurden dankenswerterweise von @KapyGenius und @cgawron bereitgestellt, inklusive der Datenbank `modules/studiengaenge.db`, welche für die Vorauswahl der Modulhandbücher in Schritt 0 genutzt werden.
Die Modulhandbücher entstammen einer Pipeline bei der die Website der Fachhochschule für Modulhandbücher in PDF-Format und für Einträge im HISinOne System für Modulhandbücher abge"crawl"t wurden.

Die Vollständigkeit und Korrektheit der Daten - weder der Eingangs-, noch der Ausgangsdaten - wird gewährleistet.

Die Anwendung in diesem Repository ist rein experimentell.

# Lizenz

Dieses Repository ist unter der Lizenz _Creative Commons Licence Zero 1.0_ (CC0) veröffentlicht. 

**Eingeschlossen** bei dieser Lizenz sind sämtliche Skripte, Templates und Dokumentationen z.B. in Form der `README.md`.

**Ausgenommen** von dieser Lizenz sind alle von extern eingebundene Daten in `modules/` (wie Modulhandbücher und eine Studiengangsdatenbank), sowie die sämtliche daraus erzeugten Ausgabedateien (z.B. LLM-Bewertungen der Modulhandbücher und Dashboards) in `output/`.

##########

# Run Logs

###### 

Hinweis: Die Logs unten sind ein historisches, chronologisches Protokoll - die darin
verwendeten Skriptpfade/Ordnernamen (`00_xml2json.py`, `00_modulliste_all_20261109/`,
`systemprompt_ce_v0_8.md`, ...) entsprechen dem Stand VOR der Umstrukturierung vom
10.11.26 (siehe oben) und werden hier nicht nachträglich umgeschrieben.

## 20.11.2026: 2x Full Run, prompts v0.10.2, gpt-6-luna, modules/selection/, synchron run, --dedup

Mit Deduplizierung (ca. 50 % weniger zu bewertender Module) <1,00 $ für beide Prompts, voller Durchgang.

Comparison von `output/run_dedup/` und `output_run_dedup2`:

```
❯ python scripts/_reliabilitaet.py -i output/run_dedup/03_modules_rated/ --gegen output/run_dedup2/03_modules_rated/
Vergleich zweier Läufe: 2107 bzw. 2107 bewertete Einheiten, gemeinsam 2107

Merkmal                     Einh.   Bew.  gleich    MAD     ≥2  α ord  α int  Jacc.
ce.bezug                     1927   3854     97%   0.04     1%   0.91   0.91      –
ee_industrie.bezug           1928   3856     93%   0.11     3%   0.93   0.94      –
sdg.bezug                    1933   3866     89%   0.16     3%   0.92   0.92      –
ce.eingriffstiefe            1927   3854     89%   0.26     9%   0.59   0.60      –
sdg.eingriffstiefe           1933   3866     76%   0.55    20%   0.55   0.55      –
ce.ziel_bezug                1927   3854     89%   0.24     8%   0.74   0.69      –
sdg.ziel_bezug               1933   3866     78%   0.44    14%   0.77   0.77      –
bewertbarkeit                2107   4214     98%      –      –   0.92      –      –
ce.r_strategien              1927   3854     99%      –      –      –      –   0.99
ce.handlungsfelder           1927   3854     98%      –      –      –      –   0.98
ee_industrie.fachgebiete     1928   3856     92%      –      –      –      –   0.95
sdg.ziele                    1933   3866     90%      –      –      –      –   0.93
sdg.kompetenzfelder          1933   3866     90%      –      –      –      –   0.92

gleich: Anteil der Einheiten mit überall gleichem Wert; MAD: mittlere absolute Abweichung je Paar;
≥2: Anteil der Paare mit mindestens 2 Stufen Abstand; α: Krippendorffs Alpha (Bewertbarkeit: nominal);
Jacc.: mittlerer Jaccard-Index je Paar (Codelisten).
```

**Note:** (manuelle Stichprobe)

Erneuerbare Energien führen zu keiner CE Bewertung, trotz Einsparung fossiler Energieträger, wenn nicht explizit eine R-Strategie oder die Vermeidung fossiler Energieträger oder so etwas formuliert werden.

Bsp.:  "Vertiefung regenerativer Energien" (E&I, Elektrotechnik M. Eng., Verbundstudium) hat CE 0, E&E 4, SDG 5 als Bewertung erhalten. (Begründung: Regenerative Energien allein behandeln für sich keine R-Strategie.)

Manche CE-Anknüpfvorschlage 0 -> 3 wirken immernoch etwas konstruiert.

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

## Testrun (Partial, Fortsetzung) prompt_ce_v0_2_gpt-5.5 [06.10.2026]

Start: 16:27 Uhr, 0.00 USD Budget Verbrauch, 9 .json files (zu Beginn schon), 649 Module
`python 03_postprocess_v0_3.py --all-modules --model gpt-5.5`
Ende: 2h 23m 50s später, 23.33 USD Budget Verbraucht, 32 .json files (danach), insgesamt 2068 Module
--> 1419 Module, **1.644 US-ct pro Modul**, **6.08 s pro Modul**

## Testrun (Partial) prompt_ce_v0_2_gpt-5.5 [23.09.2026]

Ausgangssituation:

- 32 `<studiengang>_modulliste.json` files
- 206 chunks à 10 Module (außer ggf. die jeweils letzten chunks)
- 1935 Modulbezeichnungen (vgl. `grep modulbezeichnung ./* | cat -n`)
- serielle Bearbeitung (je ein API call zu jeder Zeit)

Parameter:

- `python <scriptname> --all-modules --model gpt-5.5` |

**Zwischenergebnis**

- 649 Module geschafft in ca. 22 Minuten, ca. **1.7689 US-ct/Modul**, **7.5809 s/Modul**
- relativ konstant (Dauer und Kosten je Chunk alle ähnlich)
- grob Überschlagen: ca. 70 USD für 4000 Module (nur CE & EE Bewertung, ohne SDG)

# Changelog

###########

[11.12.26] Übertragbarkeit der Schritte 1–4: Hochschulspezifisches steht im Hochschulprofil (`hochschulprofil.toml`,
gelesen von `scripts/_konfiguration.py`): Name, Dashboard-Titel, LLM-Endpunkt und Modell, Fachbereiche mit Kürzeln und
Aliasen (bisher `FACHBEREICH_KUERZEL`/`FACHBEREICH_ALIASE` in `04_dashboard.py`), Kennungen der Studiengänge (bisher CID und
EXA-ID fest im Code und in der Vorlage), Dateinamen- und Modulnummernmuster (bisher in `_modulindex.py`). Neu:
`run.py --hochschulprofil`, `04_dashboard.py --hochschulprofil`. Codes und Bezeichnungen der Bewertungsschemata stehen nur
noch in `prompts/codelisten.toml`; `04_dashboard.py` (v0.16) prüft die Codes damit, gleicht sie mit den Prompts ab und gibt
sie mit den Regeln der Anknüpfung (`anknuepfung_v0_9.py`) an die Vorlage weiter, die keine eigenen Listen mehr enthält.
Studiengänge tragen im Export `kennungen` statt `cid`/`exa_id`; Links (`sg=cid_1029`) bleiben gültig. Ohne Kennungen,
Fachbereiche oder Standorte blendet das Dashboard die zugehörigen Zeilen, Suchhinweise und Zusätze aus. Für die FH SWF
bleibt das Dashboard bis auf die Spaltenüberschrift „SDG“ (statt „SDGs“) gleich.

[11.12.26] `03_postprocess.py` v0.10: Die CSV enthält wieder eine Spalte je Code (z. B. `ce.r_strategien.08_Recycle_Recyceln`)
für R-Strategien, CE-Handlungsfelder, E&E-Fachgebiete, SDGs und SDG-Kompetenzfelder. Bisher stammten die Codespalten noch
aus Schema v0.2 (`ce.liste`, `ce.kompetenzfelder`, `eeindustrie.ekompetenzfelder`) und blieben seit Schema v0.7 leer.

[11.12.26] Dashboard: Bei einem Studiengang ohne Fachbereichskürzel und CID zeigte der Auswahlknopf „null“ hinter dem Namen.

[11.12.26] Dashboard, Adresse: Suche (`suche`), Schlagworte (`schlagworte`), Auswahl von Zellen, Zeilen, Spalten und
Prüfbereich bzw. der Zeilen der Felder-Ansicht (`auswahl`) sowie geöffnetes und angeheftetes Modulblatt (`modul`,
`angeheftet`, über `inhalt_id`) stehen in der Adresse. Solche Links tragen den Datenstand (`stand`, Prüfsumme über
Bewertungen); weicht er ab oder fehlt ein Modul, nennt ein Hinweis das. Nur Vorlage. Siehe „Dashboard URL Parameter“.

[11.12.26] Dashboard, Adresse: Themenbereich, Modulart, themenoffene Module, Einstufungen, Achsen (`x`, `y`), Darstellung im
Reiter „Anknüpfung“ sowie Kennzahl und Gewichtung im Studiengangsvergleich stehen in der Adresse, also alles, was die
Kennzahlen bestimmt. Die Adresse nennt nur Abweichungen vom Ausgangszustand. Unpassende Angaben werden übergangen und in einem
Hinweis genannt. Neu im Kopf: „Link zu dieser Ansicht kopieren“ und „Ansicht zurücksetzen“. Nur Vorlage. Siehe „Dashboard URL
Parameter“.

[11.12.26] Dashboard, Adresse: Sprungmarken („Lesehilfe zu Stufen und Kennzahlen“, „Zum Inhalt springen“)
überschreiben den Anker nicht mehr. Bisher gingen dabei Studiengangswahl, Zählweise, Varianten, Zellauswahl und
Modulblatt verloren, nach dem Neuladen auch die gewählten Studiengänge. `sg` nimmt auch die CID allein (`sg=1029`) und durch
Kommas getrennte Listen; bisher wurden solche Werte stillschweigend übergangen. Nur Vorlage.

[25.11.26] Dashboard: Zwei Module nebeneinander vergleichen (Knopf „Anheften“ bzw. Umschalt+Klick, zweites
Modulblatt links daneben oder am linken Rand, gemeinsames Auf- und Zuklappen der Abschnitte; ab 1.200 px).
Nur Vorlage (`04_dashboard.py` v0.15 ohne Änderung am Export). Siehe „Zwei Module vergleichen“ unter Workflow.

[25.11.26] Dashboard: Varianten (ähnliche Fassungen eines Moduls) lassen sich zusammenfassen: Umschalter
„Varianten: getrennt | zusammen“, je Variantengruppe ein Modul mit Text und Bewertung der häufigsten Fassung
(Gleichstand: alphanumerisch), im Modulblatt alle Fassungen unter „Verwendet in …“ mit `*`. Startzustand mit
`04_dashboard.py --varianten-zusammen` bzw. `run.py --dashboard-merge-variants`. `04_dashboard.py` v0.14.
Siehe „Varianten im Dashboard“ unter Workflow.

[25.11.26] Dashboard: Studiengänge lassen sich einzeln an- und abwählen (Mehrfachauswahl mit Kästchen,
Strg/⌘+Klick, Trefferzeile für alle Suchtreffer, Merkzettel unter dem Auswahlknopf), statt nur einer oder
alle. Zählweise je Modul/je Verwendung für jede Auswahl mehrerer Studiengänge. Adresse mit mehreren `sg`.
Neben jedem Studiengang Fachbereichskürzel und CID; Suche auch nach Kürzel, CID und Standort.
`04_dashboard.py` v0.13: einheitliche Kürzel in `FACHBEREICH_KUERZEL` (AW, BG, EET, E&I, I&N, IW, MA, MB,
TBW), je Studiengang `fb_kurz` und `name_basis`; gleichnamige Studiengänge heißen `<Name> (<Kürzel>, CID <n>)`
statt `<Name> (cid_<n>)`. Siehe „Studiengangswahl im Dashboard“ unter Workflow.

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

# Projekt und Förderung

<img src="./images/Kreisel_Logo_color_RGB.svg" alt="Projektlogo KreisEL" width="120"/>

Dieses Repository wurde im Rahmen des Projektes [KreisEL](https://kreisel-nrw.de) entwickelt, welches durch die Europäische Union und das Land Nordrhein-Westfalen im Rahmen des EFRE/JTF-Programms NRW 2021-2027 ([Regio.NRW Transformation](https://www.efre.nrw/einfach-machen/foerderung-finden/regionrw-transformation)) gefördert wird.

<img src="./images/EFRE_JTF_Logokombination_Umwelt_Naturschutz_Verkehr_CMYK_100.png" alt="Förderlogos der Europäischen Union und der Landesregierung Nordrhein-Westfalen" width="600"/>