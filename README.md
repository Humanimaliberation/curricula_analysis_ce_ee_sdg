# Modulhandbuch Auswertung

Wertet Modulhandbücher in JSON Format mittels LLM (OpenAI-API kompatibel) aus und erstellt daraus angereicherte Module sowie Dashboards.

Bewertet wird mithilfe zweier Prompts (optional erweiterbar):

1. **CE** (Circular Economy) + **E&E-Industrie**
2. **SDG** (Sustainable Development Goals der UN)

Für jeden der drei Bereiche werden Ist-Zustände der Module erfasst und bewertet.
Für CE und SDG werden zudem Anknüpfungspunkte zu den jeweiligen Themenbereichen erfasst.

**Interaktives Demo Dashboard:** https://humanimaliberation.github.io/curricula_analysis_ce_ee_sdg

# Workflow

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

Dieses Repository ist unter der Lizenz _Creative Commons Licence Zero 1.0_ ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)) veröffentlicht. 

**Eingeschlossen** bei dieser Lizenz sind sämtliche Skripte, Templates und Dokumentationen z.B. in Form der `README.md`.

**Ausgenommen** von dieser Lizenz sind alle von extern eingebundene Daten in `modules/` (wie Modulhandbücher und eine Studiengangsdatenbank), sowie die sämtliche daraus erzeugten Ausgabedateien (z.B. LLM-Bewertungen der Modulhandbücher und Dashboards) in `output/`.


# Projekt und Förderung

<img src="./images/Kreisel_Logo_color_RGB.svg" alt="Projektlogo KreisEL" width="120"/>

Dieses Repository wurde im Rahmen des Projektes [KreisEL](https://kreisel-nrw.de) entwickelt, welches durch die Europäische Union und das Land Nordrhein-Westfalen im Rahmen des EFRE/JTF-Programms NRW 2021-2027 ([Regio.NRW Transformation](https://www.efre.nrw/einfach-machen/foerderung-finden/regionrw-transformation)) gefördert wird.

<img src="./images/EFRE_JTF_Logokombination_Umwelt_Naturschutz_Verkehr_CMYK_100.png" alt="Förderlogos der Europäischen Union und der Landesregierung Nordrhein-Westfalen" width="600"/>