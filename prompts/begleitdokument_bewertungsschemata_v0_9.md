# Begleitdokument zu den Systemprompts v0.9 (CE und SDG)

**Zweck:** Dieses Dokument sammelt Begründungen, Herleitungen und Entscheidungen zum Design, die für Menschen relevant sind, das bewertende Sprachmodell aber nicht benötigt. Es dient als Materialsammlung für die geplante Dokumentation der Pipeline und der Bewertungsschemata. Die Systemprompts enthalten nur die Regeln für den Betrieb.

**Bezug:** `systemprompt_ce_v0_9.md`, `systemprompt_sdg_v0_9.md`; `anknuepfung_v0_9.py` (Berechnung des Ziel-Bezugs, Konsistenzprüfungen, Abgleich der Zitate); Dashboard: `04_dashboard.py`, `dashboard_template.html`

---

## 1 Gemeinsame Grundlagen beider Schemata

### 1.1 Constructive Alignment als Bewertungsprinzip

Nach Biggs müssen Inhalte, Qualifikationsziele und Prüfung aufeinander abgestimmt sein, damit ein Thema tatsächlich lehr- und prüfungswirksam ist und nicht nur zufällig oder dekorativ vorkommt.

- **Inhalte** zeigen die Breite: welche Themen im Modul vorkommen.
- **Qualifikationsziele** zeigen die Verbindlichkeit: ob ein Thema als intendierte Kompetenz verankert ist und damit voraussichtlich geprüft wird.
- **Folge für die Skala:** Ab Stufe 3 müssen beide Quellen den Bezug zeigen. In v0.2 galt diese Schwelle erst ab Stufe 4. Damit war Stufe 3 („wesentlich für die Gesamtausrichtung“) auch ohne Verankerung in den Zielen möglich, was dem Prinzip widersprach.
- **Folge für Anknüpfungen:** Ein Vorschlag, der nur Inhalte verändert, bleibt unverbindlich. Er wird nicht geprüft, zählt nicht als Kompetenzziel und wird bei Kürzungen zuerst gestrichen. Deshalb ist der erreichbare Bezug an die Eingriffstiefe gebunden. Seit v0.9 berechnet das Auswertungsskript ihn (Abschnitt 2.2); der Prompt erklärt diese Logik nicht mehr, damit sie keinen Sog in Richtung Stufe 3 erzeugt.

### 1.2 Pauschal formulierte Qualifikationsziele

Viele Modulhandbücher formulieren Ziele allgemein, etwa: „Die Studierenden beherrschen die Modulinhalte und können sie anwenden.“ Ohne Sonderregel landete dann selbst ein Modul, dessen Kern ein Nachhaltigkeitsthema ist, bei Stufe 2. Die Bewertung würde den Schreibstil der Autor*innen messen, nicht die Lehre. Pauschale Verweise gelten deshalb im Ist-Zustand als Verankerung aller genannten Inhalte.

**Asymmetrie bei Anknüpfungen (seit v0.9):** Als Andockpunkt taugen pauschale Ziele nicht. Eingriffstiefe 3 setzt ein Ziel mit Auswahl-, Gestaltungs-, Planungs- oder Bewertungskompetenz voraus, und eine bloße Ergänzung der Inhalte (Tiefe 2) wird mit Ziel-Bezug 2 berechnet, obwohl die Ist-Regel nach Umsetzung Stufe 3 ergäbe. Das ist bewusst so gewählt: Ein pauschales Ziel ist für die Planung keine belastbare Verankerung, und die Prognose soll eher unter- als überschätzen. Dasselbe gilt für Module mit Ist-Bezug 2, deren Bezug nur in einem Ziel, nicht aber in den Inhalten steht.

**Offene Frage:** Folgt man diesem Argument konsequent, steht auch die Ist-Regel infrage. Sie bleibt vorerst bestehen, weil sie verhindert, dass die Bestandsaufnahme den Schreibstil misst. Die Asymmetrie sollte in der Methodendokumentation benannt werden.

### 1.3 Bezugsskala

- **Zwei Dimensionen:** Die Stufen 1–3 beschreiben, *wo* der Bezug verankert ist (Rand, eine Quelle, beide Quellen). Die Stufen 4–5 beschreiben, *wie gewichtig und wie breit* er ist (Kern, fachübergreifend). Die Skala steigt durchgehend an.
- **Ordinalskala:** Der Abstand zwischen 2 und 3 entspricht nicht zwingend dem zwischen 4 und 5. Mittelwerte für ganze Studiengänge sind als pragmatischer Index vertretbar, wenn sie nach ECTS gewichtet und transparent ausgewiesen werden. Daneben sollte der Anteil der Module mit `bezug` ≥ 3 stehen, also mit verbindlichem Bezug.
- **Pflicht und Wahlpflicht:** Auf Studiengangsebene sollten Pflicht- und Wahlpflichtmodule unterschieden werden. Sonst prägt ein einzelnes Wahlmodul das Profil.
- **Nicht bewertbare Module (seit v0.9):** Module mit `bezug` = `null` (Abschnitt 1.5) gehen nicht in Mittelwerte und Anteile ein.

### 1.4 Asymmetrische Grenzfallregeln

- **Ist-Bezug (`bezug`):** Bei einem Grenzfall wird die höhere Stufe vergeben, damit Module mit möglichem Bezug nicht übersehen werden. Die Untergrenze ergibt sich in der Auswertung aus `bezug − 1`, sofern `unsicher` = `true` ist.
- **Eingriffstiefe:** Im Zweifel die niedrigere. Seit v0.9 ist das die einzige Grenzfallregel der Anknüpfung. Eine eigene Regel für den Ziel-Bezug entfällt, weil dieser berechnet wird.
- **`anknuepfung.unsicher` entfallen (v0.9):** Das Kennzeichen war wenig aussagekräftig, weil die Unsicherheit über die Tiefe bereits konservativ aufgelöst wird.
- **Nebenwirkung:** Der Zuwachs `ziel_bezug − bezug` wird tendenziell unterschätzt. Die Werte „mit Vorschlägen“ sind ohnehin Obergrenzen unter der Annahme, dass alle Vorschläge umgesetzt werden (Abschnitt 2.4).
- **Abgrenzung zu `bewertbarkeit`:** `unsicher` markiert ausschließlich Grenzfälle zwischen zwei Stufen. Die Qualität der Modulbeschreibung erfasst allein `bewertbarkeit`. Bis v0.2 galten Module mit Bewertbarkeit „eingeschränkt“ oder „themenoffen“ automatisch als `unsicher`.
- **Grenzen von `unsicher`:** Im Vergleich v0.7/v0.8 war nur bei 9 von 52 geänderten Ist-Werten `unsicher` gesetzt (Abschnitt 7.3). Das Kennzeichen erfasst die tatsächliche Streuung zwischen Läufen kaum.

### 1.5 Themenoffene Module

- **Bewertungsgrundlage:** Themenoffene Module (Abschlussarbeiten, Praxisphasen, Projektarbeiten) werden seit v0.4 anhand ihrer **verbindlichen Vorgaben** bewertet, also anhand von Angaben, die für alle Arbeiten gelten und Gegenstände oder Bewertungskriterien festlegen.
- **Nicht bewertbar (seit v0.9):** Fehlen solche Vorgaben, ist `bezug` `null` statt `0`. Das trennt „nicht bewertbar“ von „kein Bezug“, wie es `bewertbarkeit` ohnehin verlangt. Es verhindert außerdem, dass diese Module mit vielen ECTS (im Testhandbuch BWL-Teilzeit 48 von 144 Pflicht-ECTS) die Mittelwerte drücken. Bei `null` entfällt auch die Anknüpfung, denn ohne Vorgabe gibt es keinen Andockpunkt. Ob Abschlussarbeiten künftig CE- oder Nachhaltigkeitskriterien enthalten sollen, entscheidet der Studiengang, nicht die Eignung eines einzelnen Moduls.
- **Bewertbar:** Liegen solche Vorgaben vor, bleibt es bei der bisherigen Regel; eine Vorgabe ohne Bezug ergibt `0`. So werden seltene Pflichtbezüge, etwa eine verbindliche Nachhaltigkeitsreflexion, korrekt erfasst.
- **Erkennbarkeit:** `bewertbarkeit` = `"themenoffen"` bleibt die Kennung. Das Dashboard blendet diese Module zunächst aus; ein Filter blendet sie ein.
- **Keine Eingriffstiefe 4:** Ein themenoffenes Modul hat keinen thematischen Kern, den man ergänzen könnte.
- **Tiefe 2 und 3 nur mit Bewertungsvorgabe (seit v0.8):** Tiefe 2 und 3 setzen voraus, dass die verbindliche Vorgabe bereits eine Bewertung der Arbeitsergebnisse vorsieht, zu deren Kriterien der Aspekt fachlich gehört.
- **Eine Stelle im Prompt (seit v0.9):** Alle Regeln zu themenoffenen Modulen stehen beim Feld `bewertbarkeit`.
- **Stabilität der Einstufung:** Im Vergleich v0.7/v0.8 wechselte die Einstufung „themenoffen“ bei 5 Modulen (Abschnitt 7.5). Seit v0.9 entscheidet sie über `null` oder `0`. Module, deren Einstufung wiederholt kippt, sollten in der Pipeline manuell festgelegt werden.
- **Technisch:** In Structured Outputs ist `bezug` als `["integer", "null"]` zu deklarieren.

### 1.6 Feldreihenfolge als Argumentationskette

- **Belege vor Stufe:** Die Felder sind so angeordnet, dass zuerst die Belege erfasst und eingeordnet werden und erst danach die Stufe vergeben wird. `begruendung` geht die Kriterien der Skala der Reihe nach durch (Lerngegenstand? Quelle? Kern? fachübergreifend?). Damit lässt sich `bezug` nahezu ablesen.
- **Regeln nur rückwärts:** Seit v0.4 verweisen alle Regeln nur auf vorangehende Felder.
- **Belege vor Tiefe vor Vorschlag (seit v0.9):** In v0.8 stand der Vorschlag vor der Tiefe, damit der fachliche Grund zuerst entsteht. Die Nebenwirkung: Der Vorschlag entstand als erstes Feld, Tiefe und Begründung wurden nachträglich passend gemacht, und ein einmal formulierter Vorschlag wird kaum wieder verworfen. Die Pflicht zur Begründung erzeugte Begründungen, statt zu filtern. Seit v0.9 legen die wörtlich zitierten Andockpunkte die Entscheidung offen, die Tiefe folgt aus ihnen, und der Vorschlag führt sie nur noch aus.
- **Structured Outputs:** Die Reihenfolge der Eigenschaften im JSON-Schema der Pipeline muss mit der Reihenfolge im Prompt übereinstimmen.

### 1.7 Leere Felder statt Code `0` (Entscheidung in v0.7)

Bis v0.6 gab es bei den Kompetenz- bzw. Handlungsfeldern drei Fälle: `[]` = keine Belege, `[0]` = Belege, aber kein Kompetenzaufbau, „Sonstiges“ = Kompetenzaufbau ohne passende Kategorie.

**Gründe für die Abschaffung von `[0]`:**

1. **Kein Informationsgewinn:** Der Unterschied zwischen „keine Belege“ und „Belege ohne Kompetenzaufbau“ steckt bereits in `bezug` (0 bzw. 1).
2. **Klare Bedeutung von „Sonstiges“:** „Sonstiges“ bedeutet Kompetenzaufbau ohne passende Kategorie und bleibt erhalten.
3. **Keine Verwechslung mit R0:** Bei den R-Strategien bezeichnet `0` die Strategie R0 (Refuse).

**Äquivalenzen:** Die Felder sind genau dann leer, wenn `bezug` ≤ 1 (oder `null`) ist. Für Anknüpfungen gilt: Bei Eingriffstiefe 1 bleiben die Felder leer, ab Eingriffstiefe 2 ist mindestens ein Feld vergeben. Seit v0.9 zusätzlich: `andock_inhalte` ist genau dann leer, wenn kein Vorschlag vorliegt; `andock_qualifikationsziele` ist genau dann belegt, wenn die Eingriffstiefe 3 oder 4 ist.

**„Sonstiges“ als Rückfalloption:** wird nur vergeben, wenn kein anderes Feld zutrifft, und nicht mit anderen Codes kombiniert.

### 1.8 Ankerbeispiele

**Bezugsanker bleiben:** Ankerbeispiele sind ein fester Bestandteil von Kodierleitfäden in der qualitativen Inhaltsanalyse (Definition, Ankerbeispiel, Kodierregel). Bei unscharfen Grenzen wie „am Rande“, „eigener Lerngegenstand“ oder „Kern“ sind sie das wichtigste Mittel, um über Tausende von Modulen hinweg einheitlich zu bewerten. Die Bezugsanker verteilen sich über alle Stufen, und die Bestandsaufnahme trennt im Testlauf gut (CE: 136 von 176 Modulen mit Bezug 0).

**Anknüpfungsanker entfernt (v0.9):**

- **Verteilung der Labels:** Im CE-Prompt v0.8 hatten von 12 Anknüpfungsankern 5 Tiefe 3, 3 Tiefe 2, 1 Tiefe 1, 1 Tiefe 4 und 2 keinen Vorschlag (SDG: 4 / 3 / 1 / 2 / 2). Beispiele verschieben Ausgaben in Richtung ihrer häufigsten Labels (Zhao et al. 2021, *majority label bias*).
- **Muster für BWL-Module:** Zwei Tiefe-3-Anker waren BWL-Module mit Ist-Bezug 0 („Logistik“, „Marketing“) – genau das Muster, das im Testhandbuch BWL-Teilzeit flächendeckend auftrat.
- **Negativanker nur als Extremfälle:** „Funktionentheorie“, „Wahrnehmungspsychologie“ und „Technisches Zeichnen“ legten nahe, dass „kein Vorschlag“ nur für offensichtlich ferne Fächer gilt.
- **Übernahme bei gleichem Titel:** Gängige Titel wie „Analysis“ oder „Abschlussarbeit“ laden zur Übernahme ein.
- **Übernahme nachgewiesen:** Im Vergleich v0.7/v0.8 wurden Anknüpfungsanker bei gleichartigen Modulen punktuell übernommen (Abschnitt 7.5).
- Die Anker bleiben für Menschen in Abschnitt 2.6 erhalten.

**Risiken der Bezugsanker und Gegenmaßnahmen:** Das Modell könnte Einstufungen bei gleichnamigen Modulen übernehmen oder Scheinregeln ableiten (z. B. „Mathematikmodule haben Stufe 0“). Gegenmaßnahmen: der Warnsatz in beiden Prompts (seit v0.7), die Prüfung im Probelauf (Abschnitt 6) und, falls nötig, die Formulierung der Anker als bloße Konstellation ohne Modultitel.

### 1.9 Weitere Hinweise zum Betrieb

- **Eingabefelder:** Sie werden nicht ausgegeben, um Ausgabetoken zu sparen.
- **Länge und Gewichtung der Prompts:** v0.6 wurde verworfen; ausführliche Erklärungen der Systematik halfen dem Modell kaum. Mit wachsender Zahl gleichzeitig zu beachtender Anweisungen sinkt die Regeltreue messbar (Jaroslawicz et al. 2025, IFScale), neuere Modelle sind dabei aber deutlich robuster. In v0.7 lag die Regeltreue bei 100 %; das Problem war die Gültigkeit des Urteils, nicht die Länge. v0.9 verschiebt deshalb vor allem das Gewicht: Die Mechanik des Ziel-Bezugs (Tabelle, Sonderfall, Wege zu Stufe 5) liegt jetzt im Skript, der Fachkanon-Test steht prominent am Anfang des Anknüpfungsabschnitts. Was ein Prompt ausführlich regelt, behandelt das Modell als wichtig.
- **Zwei getrennte Prompts:** CE und SDG laufen getrennt. Gleiche Abschnitte stehen wortgleich in beiden Prompts und werden bei Änderungen manuell oder per LLM synchronisiert.
- **Zahl der Module pro Aufruf:** derzeit 10. Mögliche Folgen sind Effekte der Position und eine gegenseitige Beeinflussung ähnlicher Module im selben Aufruf (Prüfung in Abschnitt 6). Die Grenze für Ausgabetoken muss für 10 vollständige Objekte reichen; abgeschnittene Ausgaben sind bei Structured Outputs das wahrscheinlichste verbleibende Fehlerbild.

---

## 2 Anknüpfung (beide Schemata)

### 2.1 Grundsatz: Eignung statt Machbarkeit, Integration statt Ersetzung

- **Eignung statt Machbarkeit (seit v0.9):** Die Anknüpfung fragt, ob das Modul fachlich für CE- bzw. Nachhaltigkeitsthemen geeignet ist, nicht, ob ein Eingriff formal möglich ist. Ein leistungsfähiges Modell findet zu fast jedem Gegenstand eine logische Verbindung; das genügt nicht. Standardergebnis ist „kein Vorschlag“.
- **Fachkanon-Test (seit v0.9):** Ein Aspekt gehört fachlich zu einem Modul, wenn eine Fachvertreterin *des Moduls* – nicht eine CE- bzw. Nachhaltigkeitsexpertin – ihn als Teil ihres Fachs anerkennen würde, weil er in Normen, Regulierung, Standardliteratur oder Berufspraxis dieses Fachs vorkommt. Der Test ersetzt das unscharfe „fachlich zwingend“ durch eine externe Referenz und setzt der Rolle „CE-Fachexperte“ den Blick des Fachs entgegen, in das integriert werden soll.
- **Fester Umfang:** Der zeitliche Umfang eines Moduls ist fest. Neue Inhalte kommen nicht hinzu, sondern ersetzen bestehende. Je höher die Eingriffstiefe, desto stärker wird gekürzt.
- **Keine neuen Qualifikationsziele:** Ein neues Ziel ließe sich immer schreiben, und damit wäre die Machbarkeitslogik zurück. Fehlt ein bestehendes Ziel mit einer Entscheidung, zu deren Kriterien der Aspekt gehört, ist das selbst ein Befund über die Eignung des Moduls.
- **Eingriffstiefe als Näherung für Aufwand und Zuständigkeit:** Tiefe 1 ändert die Modulbeschreibung nicht. Tiefe 2 und 3 ändern sie und können von Lehrenden bzw. den Verantwortlichen der Modulbeschreibung umgesetzt werden; Tiefe 3 berührt die Qualifikationsziele und ist damit gegebenenfalls akkreditierungsrelevant. Tiefe 4 (Schwerpunkt) erfordert in der Regel einen Gremienbeschluss und, wenn der Modultitel in der Prüfungsordnung steht, gegebenenfalls deren Änderung.

### 2.2 Ziel-Bezug: Herleitung und Berechnung

**Berechnung im Skript (seit v0.9):** Das Modell gibt `ziel_bezug` nicht mehr aus. `anknuepfung_v0_9.py` berechnet ihn so:

`ziel_bezug = max(bezug, eingriffstiefe)`, aber 5, wenn `fachuebergreifend` und (Ist 3 mit Tiefe 4 oder Ist 4 mit Tiefe 3); ohne Vorschlag `ziel_bezug = bezug`, bei nicht bewertbaren Modulen `null`.

Die Formel ist mit der Tabelle bis v0.8 identisch (im Skript getestet).

**Herleitung:**

- **Tiefe 1 → höchstens 1:** Ein ersetztes Beispiel bleibt am Rande.
- **Tiefe 2 → höchstens 2:** Ein ergänzter Inhaltsaspekt ohne Qualifikationsziel bleibt auf eine Quelle beschränkt.
- **Tiefe 3 → höchstens 3:** Erst die Verankerung in Inhalten und Qualifikationszielen erreicht Stufe 3.
- **Tiefe 4 → 4, bei fachübergreifender Anlage 5:** Nur ein Eingriff in mehrere Inhaltspunkte und Ziele kann den Bezug zum Kern machen.
- **Stufe 5 setzt einen Kern voraus.** Deshalb ist sie nur von Stufe 3 mit Tiefe 4 oder von Stufe 4 mit Tiefe 3 erreichbar. Ein fachübergreifender Vorschlag mit Tiefe 3 bei Ist 3 erzeugt keinen Kern und bleibt bei 3.
- **Tiefe 4 nur ab Stufe 3:** Bei `bezug` ≤ 2 wäre ein Schwerpunkt eine Neukonzeption des Moduls, keine Anknüpfung; bei `bezug` 4 besteht der Kern bereits.
- **Zur Entstehung:** Die ursprüngliche Deckelung (v0.3/v0.4) machte einen Anstieg ab Stufe 3 unmöglich. Deshalb wurde in v0.4 die Eingriffstiefe 4 eingeführt.

**Eingriffstiefe bleibt das primäre Feld:** Die Tiefe lässt sich nicht aus Ist- und Ziel-Bezug ablesen, wenn beide gleich sind (z. B. Ist 3 → Ziel 3 bei Tiefe 1, 2 oder 3); gerade dort liegt aber der organisatorisch relevante Unterschied.

**Erwogen und verworfen (v0.9): Deckelung `ziel_bezug ≤ bezug + 1`.** Die Deckelung hätte die zulässige Tiefe an den Ist-Zustand gekoppelt (Ist 0 → nur Tiefe 1; Tiefe 3 erst ab Ist 2).

- **Weiße Flecken würden unsichtbar:** Module ohne heutigen Bezug, aber mit hoher Eignung erhielten nur noch Beispiele. Gerade sie sind für die Integration in Studiengänge und für fehlende Handlungsfelder die wichtigsten Kandidaten.
- **Matthäus-Effekt:** Das Potenzial hinge vom Status quo ab, nicht von der Passung.
- **Stufen sind keine Aufwandseinheiten:** Die Deckelung hätte den teuersten Schritt (3 → 4: mehrere Inhaltspunkte, Titel, Gremienbeschluss) erlaubt, den Schritt 0 → 3 in einem Inhaltspunkt und einem Ziel aber verboten.
- **Keine bessere Trennschärfe:** Vermutlich hätte das Modell flächendeckend +1 vorgeschlagen; die Verteilung wäre gestaucht, aber nicht nach Passung sortiert worden.

Das Anliegen, Eingriffe klein zu halten, bedient besser ein Filter im Dashboard (z. B. „Tiefe ≤ 2“).

### 2.3 Voraussetzungen je Eingriffstiefe

**Befund aus v0.7 (Testhandbuch BWL-Teilzeit, 176 Module):**

- Eingriffstiefe 3 erhielten 126 Module (CE) bzw. 150 Module (SDG); Tiefe 2 kam bei CE gar nicht, bei SDG dreimal vor; „kein Vorschlag“ zweimal bzw. einmal.
- Der Anteil der Module mit Bezug ≥ 3 stieg „mit Vorschlägen“ von 7 % auf 77 % (CE) bzw. von 23 % auf 93 % (SDG). Die Studiengänge wären damit kaum noch unterscheidbar.
- Fachlich so verschiedene Vorschläge wie Rezyklat- und Reparierbarkeitskriterien im „Beschaffungsmanagement“ und die Wiederverwendung von Requisiten in der „Kurzfilmproduktion“ erhielten dasselbe Ergebnis (0 → Tiefe 3 → Ziel 3).
- Alle Ausgaben hielten die Regeln ein. Es lag also kein Regelverstoß vor, sondern ein Problem der Konstruktvalidität.

**Diagnose (v0.8):**

1. **Machbarkeit statt Eignung:** Die Hürden „fachlich stimmig“ und „nicht aufgesetzt“ waren ja/nein-Fragen ohne Operationalisierung.
2. **Tiefe 3 kostete nichts:** Gegenüber Tiefe 2 kam nur ein Nebensatz im Qualifikationsziel hinzu.
3. **Nur eine Regel nach unten:** „rein illustrativ → Tiefe 1“.
4. **Gegensatz zur Bestandsaufnahme:** Diese trennt gut, weil sie an Belege gebunden ist. Die Anknüpfung war generativ und brauchte keinen Beleg.

**Ergänzte Diagnose (v0.9):**

5. **Die Entscheidung hatte kein Ausgabefeld:** v0.8 verlangte „zuerst Voraussetzungen prüfen“, das erste Feld war aber der Vorschlag selbst (Abschnitt 1.6).
6. **Verknüpfbarkeit statt Zugehörigkeit:** Auch die Voraussetzungen von v0.8 prüfte das Modell nur gegen sein eigenes Weltwissen, ohne externe Referenz.
7. **Zugkräfte nach oben:** „Steigerung zuerst prüfen“, der Satz „erst die Erweiterung eines Qualifikationsziels macht einen ergänzten Inhalt verbindlich“ und die ausführliche Mechanik des Ziel-Bezugs signalisierten, dass Stufe 3 das eigentliche Ziel ist.
8. **Verteilung der Anker:** siehe Abschnitt 1.8.
9. **SDG-Suchraum:** „Prüfe neben ökologischen auch soziale und ökonomische Anknüpfungen“ forderte aktiv zur Suche auf (Abschnitt 3.4).

**Entscheidungen in v0.9:**

- **Belegbindung:** `andock_inhalte` und `andock_qualifikationsziele` enthalten wörtliche Ausschnitte (zusammenhängend, ohne Auslassungen, max. 12 Wörter). Das Skript gleicht sie mit der Eingabe ab; erfundene oder umformulierte Andockpunkte werden sichtbar. Tiefe 3 ist nur mit zitiertem Ziel möglich.
- **Fachkanon-Test** als Bedingung von Tiefe 2 und 3 (Abschnitt 2.1).
- **Tiefe 3 präzisiert:** Der Inhalt wird nur ergänzt, wenn er den Aspekt nicht schon enthält; damit ist der Schritt von Ist 2 auf 3 abgedeckt, bei dem nur ein Ziel erweitert wird. Pauschale Ziele genügen ausdrücklich nicht (Abschnitt 1.2).
- **Reihenfolge** Andockpunkte → Tiefe → Vorschlag (Abschnitt 1.6).
- **Ziel-Bezug im Skript** (Abschnitt 2.2); `anknuepfung.unsicher` entfallen; neues Feld `fachuebergreifend` (Boolean) für die zwei Wege zu Stufe 5.
- **Gestrichen:** „Steigerung zuerst prüfen“, der normative Satz zur Verbindlichkeit, die Tabelle, die Sonderfälle zum Ziel-Bezug und die Anknüpfungsanker.
- **Rolle:** „prüfst, ob das Modul … fachlich geeignet ist“ statt „ob sich CE-Themen fachlich begründet integrieren lassen“.
- **Wortgrenzen** des Vorschlags 60 bzw. 80 Wörter, da die Andockpunkte in eigenen Feldern stehen.
- **Ausgabeformat geändert:** `bezug` nullable; in `anknuepfung` neu `andock_inhalte`, `andock_qualifikationsziele`, `fachuebergreifend`; entfallen `ziel_bezug`, `unsicher`; `eingriffstiefe` vor `vorschlag`.

| Eingriffstiefe | Bedingung (Kurzform) | Beleg | Passung |
|---|---|---|---|
| kein Vorschlag | keine Bedingung erfüllt | – | konstruiert |
| 1 Kontext | Andockpunkt arbeitet mit Beispielen; ein CE- bzw. Nachhaltigkeitsbeispiel zeigt Methode oder Gegenstand ebenso gut | Inhalt | illustrativ |
| 2 Inhalt | Gegenstand des Andockpunkts hat eine Kreislauf- bzw. Nachhaltigkeitsdimension; Fachkanon-Test bestanden | Inhalt | anschlussfähig |
| 3 Qualifikationsziel | wie 2; bestehendes Ziel mit Auswahl-, Gestaltungs-, Planungs- oder Bewertungskompetenz, zu deren Kriterien der Aspekt gehört | Inhalt und Ziel | inhärent und prüfbar |
| 4 Schwerpunkt | Ist 3; Fachgegenstand mit eigener Kreislauf- bzw. Nachhaltigkeitsdimension; kerntragende Ziele bleiben | mehrere Inhalte und Ziele | gleichrangiger Kern |

**Was v0.9 nicht löst:** Das Modell beurteilt weiterhin seinen eigenen Vorschlag. Zitate machen das Urteil überprüfbar, nicht unmöglich. Ob ein Kriterium zum Fachkanon gehört, beurteilt das Modell aus seinem Wissen über das Fach, und die im Vorschlag genannte fachliche Grundlage kann ungenau oder erfunden sein. Eine stichprobenweise menschliche Prüfung bleibt nötig. Ob eine Verankerung für einen Studiengang sinnvoll ist, bleibt eine Entscheidung auf Ebene des Curriculums und im Gespräch mit den Lehrenden (AP 3.1).

**Erwogen und zurückgestellt:**

- **Feld `passung`:** nicht eingeführt. Die Tiefe trägt die Passung, die Andockfelder machen die Prüfung sichtbar.
- **Separater Prüfaufruf** für Vorschläge mit Tiefe 3 oder 4, in der Rolle der Fachvertreterin: falls Tiefe 3 weiterhin überwiegt. Selbstkorrektur im selben Kontext gilt als schwach (Huang et al. 2024).
- **Getrennte Aufrufe für Bestandsaufnahme und Anknüpfung (geplant für v0.10):** ein konvergenter, belegbasierter Prompt und ein generativer Prompt, der `bezug` als Eingabe erhält und nur Module mit möglichem Andockpunkt bearbeitet. Jeder Prompt wäre etwa halb so lang, beide ließen sich getrennt rahmen, und die Anknüpfung könnte studiengangsweise laufen und so Redundanzen zwischen Modulen erkennen.

### 2.4 Darstellung im Dashboard (Build-Skript v0.6, an v0.9 anzupassen)

- **Ziel-Bezug:** wird aus `bezug`, `eingriffstiefe` und `fachuebergreifend` berechnet (`anknuepfung_v0_9.ziel_bezug`), nicht mehr aus der Ausgabe gelesen. Die Konsistenzprüfungen übernimmt `pruefe_anknuepfung`.
- **Andockpunkte:** in der Arbeitsliste neben dem Vorschlag anzeigen; Zitate ohne Treffer in der Eingabe kennzeichnen.
- **Übergangsmatrix Ist → Ziel:** waagerecht der heutige Bezug, senkrecht der Ziel-Bezug, Punktfarbe = Eingriffstiefe; Schwelle „verbindlich ab Stufe 3“, Zonen „wird verbindlich“ (Ist 0–2 → Ziel 3) und „Schwerpunkt“ (Ist 3 → 4/5). Umschaltbar auf Ist × Eingriffstiefe.
- **Felder heute und mit Vorschlägen:** je Handlungs- bzw. Kompetenzfeld, R-Strategie oder SDG die Zahl der Module heute und nach Umsetzung der Vorschläge. Felder, die auch mit Vorschlägen kaum erreicht werden, lassen sich nur durch neue Module schließen.
- **Studiengangsvergleich:** gleich oder nach ECTS gewichtet; Modulart (alle/Pflicht/Wahl) und Themenoffene als Filter; nicht bewertbare Module (`bezug` `null`) ausgenommen; Verteilung der Eingriffstiefen je Studiengang.
- **Arbeitsliste „Tiefe ≤ 2“:** Vorschläge ohne Änderung der Qualifikationsziele.
- **Kennzeichnung als Obergrenze:** Werte „mit Vorschlägen“ unterstellen, dass alle Vorschläge umgesetzt werden.

### 2.5 Benennung der Andockfelder

„Anknüpfung“ bezeichnet den Vorschlag als Ganzes, „Andockpunkt“ die Stelle in der bestehenden Modulbeschreibung, an der er ansetzt. `anknuepf_…` innerhalb von `anknuepfung` wäre redundant. Das kürzere `andock_ziele` kollidiert im SDG-Schema mit `ziele` (SDGs); deshalb `andock_qualifikationsziele`. Beide Felder sind Arrays, weil Tiefe 4 mehrere Andockpunkte hat.

### 2.6 Beispiele zur Anknüpfung (für Menschen, nicht für das Modell)

**Fallkonstellationen:**

| Ausgangslage | Änderung | Tiefe | `andock_inhalte` | `andock_qualifikationsziele` | Ziel-Bezug |
|---|---|---|---|---|---|
| Beispiel austauschbar | Beispiel | 1 | Inhaltspunkt | `[]` | max(Ist, 1) |
| kein passendes Ziel mit Entscheidungskompetenz | Inhalt | 2 | Inhaltspunkt | `[]` | max(Ist, 2) |
| Ist 0–1, passendes Ziel vorhanden | Inhalt und Ziel | 3 | Inhaltspunkt | Ziel | 3 |
| Ist 2, Bezug nur in den Inhalten | Ziel | 3 | bestehender Inhaltspunkt mit Bezug | Ziel | 3 |
| Ist 2, Bezug nur in einem Ziel | Inhalt | 2 | Inhaltspunkt | `[]` | 2 (konservativ, Abschnitt 1.2) |
| nur pauschale Ziele | Inhalt | 2 | Inhaltspunkt | `[]` | 2 (konservativ, Abschnitt 1.2) |
| Ist 3, Fachgegenstand mit eigener Dimension | mehrere Inhalte und Ziele, ggf. Titel | 4 | mehrere | mehrere | 4, fachübergreifend 5 |
| Ist 4, Kern fachübergreifend erweitern | Inhalt und Ziel | 3 | Inhaltspunkt des Kerns | Ziel | 5 |

**Frühere Ankerbeispiele CE (bis v0.8, fiktiv):**

| Modul (Ist) | Vorschlag (Kurzform) | Tiefe | R-Strategien / Handlungsfelder | Ziel-Bezug | Einordnung |
|---|---|---|---|---|---|
| „Analysis“ (0) | In „Extremwertaufgaben“ ein Beispiel zum minimalen Materialbedarf eines Gehäuses verwenden | 1 | `[2]` / `[]` | 1 | rein illustrativ |
| „Elektronikfertigung“ (0) | In „Löt- und Verbindungstechnik“ lösbare Verbindungen und Nacharbeit als Voraussetzung für Reparatur behandeln, zulasten weiterer Sonderverfahren | 2 | `[4, 8]` / `[3, 6]` | 2 | fachlich zwingend, Ziele unverändert |
| „Grundlagen der Metallkunde“ (0) | In „Legierungen und Gefüge“ den Einfluss von Begleitelementen aus Schrott auf Gefüge und Recyclingfähigkeit behandeln | 2 | `[8]` / `[1]` | 2 | Ziele beschreiben nur Kennen und Verstehen |
| „Werkstofftechnik“ (2) | In „Werkstoffauswahl“ Recyclingfähigkeit und Rohstoffkritikalität als Kriterien; Ziel „… Werkstoffe anwendungsgerecht auswählen“ ergänzen | 3 | `[2, 8]` / `[1]` | 3 | Zielerweiterung macht den Bezug verbindlich |
| „Logistik“ (0) | In „Distributionslogistik“ die Rückführung gebrauchter Produkte und Austauschteile; Ziel „… Logistiksysteme planen“ ergänzen | 3 | `[3, 5, 8]` / `[7]` | 3 | allgemeiner CE-Kontext; Reverse Logistics gehört zum Fachkanon |
| „Marketing“ (0) | In „Produkt- und Sortimentspolitik“ die Vermarktung reparierbarer und aufbereiteter Produkte sowie Rücknahmeangebote; Ziel ergänzen | 3 | `[3, 4, 5]` / `[4]` | 3 | Anbieterseite |
| „Konstruktionslehre“ (3) | In „demontagegerechte Gestaltung“ Rücknahmekosten und Ökodesign-Anforderungen; Ziel um wirtschaftliche und rechtliche Kriterien ergänzen | 3 | `[4, 8]` / `[9, 10]` | 3 | fachübergreifend, aber Tiefe 3 erzeugt keinen Kern |
| „Kunststofftechnik“ (3) | Rezyklateinsatz und Recyclingfähigkeit auch in „Verarbeitung“ und „Formteilgestaltung“; Ziele ergänzen; Titel „Kunststofftechnik und Kreislaufwirtschaft“ | 4 | `[2, 8]` / `[1, 2, 3]` | 4 | Schwerpunkt, fachspezifisch |
| „Recyclingtechnik für Elektroaltgeräte“ (4) | In „Rückgewinnung“ Erlösmodelle und Pflichten nach ElektroG; Ziel um wirtschaftliche und rechtliche Kriterien ergänzen | 3 | `[8]` / `[9, 10]` | 5 | Kern fachübergreifend erweitert |
| „Funktionentheorie“ (0) | kein Vorschlag: ausschließlich theoretische Inhalte | – | – | 0 | gültiges Ergebnis |
| „Wahrnehmungspsychologie“ (0) | kein Vorschlag: CE nur als beliebiges Reizmaterial | – | – | 0 | gültiges Ergebnis |
| „Abschlussarbeit“ (themenoffen, 1) | Vorgabe „Lösung hinsichtlich Nachhaltigkeit bewerten“ um Kreislaufkriterien erweitern | 2 | `[4, 8]` / `[8]` | 2 | verbindliche Vorgabe für alle Arbeiten |

**Frühere Ankerbeispiele SDG (bis v0.8, fiktiv):**

| Modul (Ist) | Vorschlag (Kurzform) | Tiefe | SDGs / Kompetenzfelder | Ziel-Bezug | Einordnung |
|---|---|---|---|---|---|
| „Analysis“ (0) | In „Exponential- und Logarithmusfunktionen“ ein Wachstumsbeispiel durch den Verlauf der CO₂-Konzentration ersetzen | 1 | `[13]` / `[]` | 1 | rein illustrativ |
| „Elektronikfertigung“ (0) | In „Löt- und Verbindungstechnik“ bleifreie Lote sowie Gesundheits- und Umweltrisiken von Gefahrstoffen behandeln | 2 | `[3, 12]` / `[2, 5, 6]` | 2 | fachlich zwingend |
| „Physikalische Chemie“ (0) | In „Thermodynamik von Verbrennungsprozessen“ Wirkungsgrade und Schadstoffbildung behandeln | 2 | `[7, 13]` / `[2]` | 2 | Ziele beschreiben nur Kennen und Verstehen |
| „Beschaffung und Einkauf“ (2) | In „Lieferantenbewertung“ soziale und ökologische Standards einschließlich Sorgfaltspflichten; Ziel „… Lieferanten bewerten und auswählen“ ergänzen | 3 | `[8, 12]` / `[4, 5, 6]` | 3 | soziale Dimension |
| „Software Engineering“ (0) | In „Anforderungsanalyse“ Barrierefreiheit als nichtfunktionale Anforderung; Ziel ergänzen | 3 | `[10]` / `[2, 5]` | 3 | fachlich zwingend |
| „Elektrische Energieversorgung“ (3) | In „Netzintegration erneuerbarer Energien“ Akzeptanz und Bürgerbeteiligung; Ziel ergänzen | 3 | `[7, 11]` / `[5, 6]` | 3 | fachübergreifend, aber Tiefe 3 erzeugt keinen Kern |
| „Nachhaltige Energietechnik“ (3) | Nachhaltigkeitsbewertung auch in „Erzeugung“, „Speicherung“ und „Netze“; Ziele um Lebenszyklusbewertung ergänzen | 4 | `[7, 12, 13]` / `[3]` | 4 | nur ökologische Dimension |
| „Kunststoffe“ (3) | Recyclingfähigkeit und biobasierte Kunststoffe auch in „Verarbeitung“ und „Anwendungen“, einschließlich Kosten und Stoffregulierung; Titel „Nachhaltige Kunststoffe“ | 4 | `[9, 12]` / `[2, 4, 6]` | 5 | fachübergreifend (ökologisch und ökonomisch) |
| „Regenerative Energiesysteme“ (4) | In „Standortplanung“ Flächenkonkurrenz, Biodiversität und Bürgerbeteiligung; Ziel ergänzen | 3 | `[7, 11, 15]` / `[1, 5]` | 5 | Kern fachübergreifend erweitert |
| „Funktionentheorie“ (0) | kein Vorschlag | – | – | 0 | gültiges Ergebnis |
| „Technisches Zeichnen“ (0) | kein Vorschlag: Darstellung, Bemaßung und Tolerierung haben keine Nachhaltigkeitsdimension | – | – | 0 | gültiges Ergebnis |
| „Abschlussarbeit“ (themenoffen, 0) | Vorgabe „Wirtschaftlichkeitsbetrachtung der Lösung“ um eine Energie- und Treibhausgasbilanz erweitern | 2 | `[7, 13]` / `[3]` | 2 | verbindliche Vorgabe für alle Arbeiten |

**Lesarten des Fachkanon-Tests (Illustration, keine Messergebnisse):**

- **„Beschaffungsmanagement“:** Rezyklat- und Reparierbarkeitskriterien bzw. Sorgfaltspflichten in Lieferketten gehören zur Standardliteratur und Regulierung der Beschaffung → besteht.
- **„Personalmanagement“:** CE ohne Andockpunkt mit Kreislaufdimension → kein Vorschlag. SDG: Arbeitsbedingungen, Gleichstellung und Arbeitsschutz gehören zum Fach → besteht, Tiefe 3, wenn ein passendes Entscheidungsziel vorhanden ist. CE und SDG können also auseinanderfallen.
- **„Kurzfilm- und Contentproduktion“:** Die Wiederverwendung von Requisiten wirkt konstruiert, doch „Green Production“ ist in der Medienbranche etablierte Praxis. Maßgeblich ist, ob die Produktionsplanung Lehrgegenstand ist, nicht der erste Eindruck.
- **Mathematische Grundlagenfächer:** allenfalls Tiefe 1.

---

## 3 SDG-spezifisch

### 3.1 Begründungen der Abgrenzungsregeln

- **SDG 4:** Auch die Vermittlung von Nachhaltigkeitskompetenzen (Bildung für nachhaltige Entwicklung, Unterziel 4.7) begründet keinen Bezug. Sonst käme SDG 4 jedem Modul mit SDG-Bezug zu.
- **SDG 7, 8, 9:** In technischen und wirtschaftlichen Curricula würden diese Ziele sonst nahezu jedem Modul zugeordnet, und die SDG-Verteilung verlöre ihre Aussagekraft. Bei SDG 9 wird Unterziel 9.5 (Forschung und Innovation an sich) bewusst ausgeschlossen. Das ist eine Setzung, die in der Methodendokumentation offen benannt werden sollte.
- **SDG 17:** Teamarbeit, Kooperation oder Praxispartner als Arbeitsform begründen keinen Bezug.

### 3.2 Systematik der SDG-Kompetenzfelder

Die Liste verbindet zwei Ordnungsgesichtspunkte:

- **Nachhaltigkeitsdimensionen** (Felder 1 ökologisch, 4 ökonomisch, 5 sozial): Wissen, Analyse und Umsetzung innerhalb der jeweiligen Dimension.
- **Zugänge quer zu den Dimensionen** (Felder 2 technisch gestalten, 3 methodisch bewerten, 6 rechtlich-politisch steuern, 7 normativ reflektieren).

Leitfrage: In welcher Dimension und auf welche Weise baut das Modul Nachhaltigkeitskompetenzen auf?

- **Pragmatische Typologie:** keine Klassifikation auf einer einzigen Achse. Überschneidungen regeln die Abgrenzungsregeln, darunter die Regel gegen Doppelzählung: Ein Zugangsfeld erfordert nicht zusätzlich das Feld seiner Dimension.
- **Alternative für Feld 6:** Feld 6 ließe sich auch als vierte, institutionelle Dimension führen, wie im „Prisma der Nachhaltigkeit“ des Wuppertal Instituts. Gewählt wurde die Einordnung als Zugang, weil sie dem klassischen Drei-Dimensionen-Modell folgt und dem phasenübergreifenden CE-Handlungsfeld 10 entspricht.
- **Bewertet und verworfen:** die Formulierung „mehrperspektivische Typologie nachhaltigkeitsbezogener Kompetenzbereiche“. Sie ist teilweise unzutreffend: Die Felder 1, 4 und 5 sind sehr wohl die drei klassischen Dimensionen, und die Aufzählung „verstehen, analysieren, bewerten, gestalten“ hätte unbeabsichtigt Kompetenzniveaus eingeführt.
- **Einschränkung für das Dashboard:** Aus der Verteilung der Kompetenzfelder lassen sich keine Anteile je Dimension ablesen, denn eine ökologische Bewertung zählt zu Feld 3, nicht zu Feld 1. Für Auswertungen nach Dimensionen eignen sich die SDG-`ziele` besser, etwa mit der Zuordnung des „Wedding Cake“-Modells des Stockholm Resilience Centre:
  - Biosphäre: SDG 6, 13, 14, 15
  - Gesellschaft: SDG 1, 2, 3, 4, 5, 7, 11, 16
  - Wirtschaft: SDG 8, 9, 10, 12
  - Partnerschaften: SDG 17

### 3.3 Benennung

- **Feldname `ziele`:** Das frühere Feld `liste` heißt seit v0.4 `ziele`. Damit es nicht mit den Qualifikationszielen verwechselt wird, schreibt der SDG-Prompt „Qualifikationsziele“ stets aus, seit v0.9 auch im Feldnamen `andock_qualifikationsziele`.
- **Feldname `kompetenzfelder`:** beibehalten, da „Kompetenz“ der gemeinsame Nenner von Dimensionen und Zugängen ist.

### 3.4 Breite des SDG-Konzepts (seit v0.9)

- **Befund:** Im Testlauf v0.7 lag der Anteil „mit Vorschlägen“ bei 93 % (CE: 77 %). Für fast jedes Modul existiert irgendein Bezug zu Arbeitsbedingungen, Gleichstellung oder Barrierefreiheit.
- **Änderung:** Die Anweisung „Prüfe neben ökologischen auch soziale und ökonomische Anknüpfungen“ erweiterte den Suchraum aktiv und ist gestrichen. Es bleibt „Bevorzuge keine Nachhaltigkeitsdimension pauschal; wähle die fachlich naheliegendste“. Der Fachkanon-Test wirkt im SDG-Prompt genauso.
- **Grenze:** Vollständig beheben lässt sich der Effekt nicht. Ein höheres SDG-Potenzial kann schlicht der Breite des Konzepts entsprechen; CE- und SDG-Werte sind deshalb nicht direkt vergleichbar.

---

## 4 CE-spezifisch

### 4.1 Systematik der CE-Handlungsfelder

- **Aufbau:** Die Handlungsfelder beschreiben Bereiche, in denen Kreislaufstrategien umgesetzt werden, orientiert am Lebenszyklus elektrotechnischer und elektronischer Produkte. Die Felder 1–7 folgen dem Weg eines Produkts von den Rohstoffen bis zur Verwertung, bilden aber nicht jeweils genau eine Lebenszyklusphase ab. Die Felder 8–10 umfassen phasenübergreifende Aufgaben: bewerten (8), wirtschaftlich und organisatorisch umsetzen (9) sowie rechtliche, politische und regulatorische Rahmenbedingungen (10).
- **Abgrenzung von 4, 5 und 9 nach der Perspektive:**
  - Organisationen planen, organisieren und finanzieren die Umsetzung → 9.
  - Anbieter bringen Angebote an den Markt → 4.
  - Anwender*innen und gesellschaftliche Akteur*innen nutzen, konsumieren oder lehnen ab → 5.
  - Beispiel „Produkt als Dienstleistung“: Geschäftsmodell und Wirtschaftlichkeit → 9, Vermarktung → 4, Akzeptanz bei den Kund*innen → 5.
- **R-Strategie und Handlungsfeld:** Beide Achsen werden bewusst getrennt geführt. Die R-Strategie benennt, *welche* Strategie verfolgt wird, das Handlungsfeld, *wo* sie umgesetzt wird. Ohne diese Trennung würde alles mit Reparaturbezug im Feld 6 landen.
- **Bezug zum Projekt:** Die Ausrichtung an der Wertschöpfung soll einen Abgleich mit dem Kompetenzbedarf der Unternehmen ermöglichen. Die Bedarfsseite liefern AP 1.1 (Handlungsschwerpunkte, Tätigkeitsfelder) und AP 2 (Qualifizierungsbedarf). Die Kategorien sollten deshalb mit den Partnern in diesen Arbeitspaketen abgestimmt werden.

### 4.2 Änderungen gegenüber der ursprünglichen Liste (bis v0.4)

| Code bis v0.4 | Bezeichnung bis v0.4 | Handlungsfeld ab v0.5 |
|---|---|---|
| 1 | Nachhaltiges Produkt- und Systemdesign | 2 |
| 2 | Materialwissenschaft und Werkstoffkreisläufe | 1 |
| 3 | Produktions- und Verfahrenstechnik | 3 |
| 4 | Recycling- und Kreislauftechnik | 6 bzw. 7 (aufgeteilt) |
| 5 | Ökobilanzierung und Umweltwirkungsanalyse | 8 |
| 6 | Management und Ökonomie | 9 (Marketing und Vertrieb neu als 4) |
| 7 | Recht, Politik und Gesellschaft | 10 (Gesellschaft → 5) |
| 8 | Metakompetenzen für die CE-Transformation | entfallen (überfachlich) |
| 9 | Sozial- und Verhaltenskompetenzen für die CE | 5 (umgedeutet zu Nutzung, Konsum und Gesellschaft) |
| 10 | Sonstiges | 11 |

### 4.3 Benennung

- **`ce.handlungsfelder`** statt `kompetenzfelder`: Die Felder beschreiben, wo Kreislaufstrategien umgesetzt werden. „Tätigkeitsfelder“ wäre zu eng, weil Feld 5 keine berufliche Tätigkeit der Absolvent*innen beschreibt.
- **`ee_industrie.fachgebiete`** statt `eeindustrie.ekompetenzfelder`: Die Liste besteht aus technischen Fachgebieten.
- **`ee_industrie`:** Der Bezug ist über die Wertschöpfungskette der Branche definiert, nicht über die Disziplin. Ein BWL-Modul zu Lieferketten der Elektronikbranche hat einen E&E-Bezug ohne elektrotechnischen Inhalt.
- **Unterschiedliche Feldnamen:** Dass die drei Feldlisten verschieden heißen (Handlungsfelder, Fachgebiete, Kompetenzfelder), ist beabsichtigt; jeweils steht eine andere Logik dahinter.

### 4.4 Beobachtungspunkt: nichttechnische E&E-Bezüge

Die Fachgebiete sind rein technisch. Nichttechnische E&E-Bezüge wie Märkte, Lieferketten oder Geschäftsmodelle der Branche fallen deshalb in „Sonstiges“ (13). Ist dieser Code im Dashboard häufig, wäre ein eigenes Fachgebiet „Wirtschaft und Märkte der E&E-Industrie“ zu erwägen.

### 4.5 Zuordnung der CE-Handlungsfelder zu den SDG-Kompetenzfeldern (für das Dashboard)

| CE-Handlungsfeld | SDG-Kompetenzfeld |
|---|---|
| 1 Rohstoffe und Werkstoffe | 2 |
| 2 Produkt- und Systementwicklung | 2 |
| 3 Produktion und Fertigung | 2 |
| 4 Marketing und Vertrieb | 4 |
| 5 Nutzung, Konsum und Gesellschaft | 5 |
| 6 Instandhaltung, Reparatur und Aufbereitung | 2 |
| 7 Rücknahme, Demontage und Verwertung | 2 |
| 8 Ökobilanzierung und Kreislaufbewertung | 3 |
| 9 Management und Geschäftsmodelle | 4 |
| 10 Recht, Regulierung und Politik | 6 |
| 11 Sonstiges | 8 |

### 4.6 Abgrenzungen des CE-Begriffs (seit v0.9)

Anlass sind die systematischen Fehler aus dem Vergleich v0.7/v0.8 (Abschnitt 7.4). Die Abgrenzungen folgen dem Muster der SDG-Abgrenzungsregeln (Abschnitt 3.1) und der bestehenden „Nicht:“-Zusätze bei R2 und R9.

- **R10 ohne erneuerbare Erzeugung:** Die Definition von R10 enthält den Zusatz „Nicht: Erzeugung erneuerbarer Energie als solche, d. h. ein Wechsel des Energieträgers ohne Senkung des Energiebedarfs oder Steigerung des Wirkungsgrads.“ Begründung: R10 betrifft den Energiebedarf in Herstellung und Nutzung. Erneuerbare Erzeugung ist ein SDG-7-Thema; als CE gewertet, würde jedes Energiemodul zum CE-Modul.
- **Natürliche Kreisläufe und Klimaanpassung:** Unter „Maßgeblich für `ce`“ steht: „Natürliche Kreisläufe (z. B. Wasser- oder Kohlenstoffkreislauf), ihre Bewirtschaftung und Maßnahmen der Klimaanpassung begründen keinen CE-Bezug.“ Das Wort „Kreislauf“ zog im Fall Schwammstadt einen CE-Bezug nach sich, den die Modulbeschreibung nicht trägt.
- **Gegenausnahme R2:** „Eine Senkung des Rohstoff- oder Materialeinsatzes in Herstellung und Nutzung, etwa durch Kreislaufführung von Prozesswasser, bleibt R2.“ Ohne diesen Satz würde die Abgrenzung auch echte Ressourceneffizienz im Umgang mit Wasser ausschließen.
- **Darstellung im Dashboard:** Die CE im engeren Sinne (R0–R9) sollte getrennt ausgewiesen werden, etwa als Filter „ohne R10“. Sonst dominieren Energiemodule die CE-Rangliste (Abschnitt 7.5). Eine Regel im Prompt, die Stufe 4 oder 5 an R0–R9 bindet, wurde erwogen, aber nicht eingeführt: Die Trennung ist eine Frage der Auswertung, nicht der Bewertung.

### 4.7 Abgrenzung des E&E-Bezugs von allgemeiner Software (seit v0.9)

- **Fachgebiet 12** heißt jetzt „Embedded Systems, hardwarenahe Softwareentwicklung und eingebettete Sicherheit“ statt „… Softwareentwicklung …“.
- **Regel unter „Maßgeblich für `ee_industrie`“:** „Allgemeine Software-, Daten- oder Wirtschaftsinformatik (z. B. Anwendungs- und Unternehmenssoftware, Datenanalyse, künstliche Intelligenz) ohne Bezug zu elektrotechnischen oder elektronischen Produkten, Komponenten oder Prozessen begründet keinen E&E-Bezug.“
- **Begründung:** Der E&E-Bezug ist über die Wertschöpfungskette der Branche definiert (Abschnitt 4.3). Allgemeine Software gehört nicht dazu; in v0.8 erhielten dennoch 10 IT-Module E&E 4 oder 5 (Abschnitt 7.4).
- **Bleibt erfasst:** Ein Modul zu ERP-Systemen in der Elektronikfertigung oder zu Lieferketten der Elektronikbranche hat weiterhin einen E&E-Bezug, weil es sich auf Prozesse der Branche bezieht.

---

## 5 Bewusst nicht erfasste Achsen

- **Kompetenzniveau** (Kennen, Anwenden, Bewerten, Gestalten): nicht erfasst.
  - Ein einzelner Wert pro Modul würde die Spannweite der Qualifikationsziele verzerren. Das höchste Verb steht oft nur für einen kleinen Teil der Lehrgegenstände.
  - Auch Grundlagenfächer erreichen in einzelnen Themen hohe Niveaus, während fortgeschrittene Module oft eher Anwendung vermitteln.
  - Für Unternehmen, etwa bei einer späteren Öffnung als Zertifikatsmodule, sind Modultitel und Modulbeschreibung aussagekräftiger.
  - Abgrenzung: Die Bedingung von Tiefe 3 prüft nur, ob das zu erweiternde Qualifikationsziel eine Auswahl-, Gestaltungs-, Planungs- oder Bewertungskompetenz beschreibt. Das ist eine Bedingung für eine Anknüpfung, keine Erfassung des Kompetenzniveaus des Moduls.
- **Überfachliche Schlüsselkompetenzen** (UNESCO, GreenComp, Future Skills des Stifterverbands): vorerst nicht erfasst.
  - Modulhandbücher beschreiben solche Kompetenzen selten ausdrücklich; sie entstehen eher über Lehr- und Prüfungsformen. Eine Zuordnung durch das Modell wäre wenig zuverlässig und anfällig für Inflation, ähnlich wie bei SDG 17.
  - Für KreisEL, das auf die Wertschöpfung ausgerichtet ist, ist der Nutzen gering.
  - Eine eigene Auswertung auf Basis der Lehr- und Prüfungsformen bleibt möglich.

---

## 6 Prüfpunkte für den Probelauf (30–50 Module)

1. **Übereinstimmung mit menschlicher Kodierung:** Eine geschichtete Stichprobe wird doppelt kodiert. Gemessen wird die Übereinstimmung zwischen Menschen sowie zwischen Mensch und Modell (z. B. Krippendorffs α oder gewichtetes κ).
2. **Stabilität:** Dieselben Module werden zweimal bewertet. Erster Befund aus v0.7/v0.8 in Abschnitt 7.3; für die Endauswertung empfiehlt sich ein zweiter Lauf zumindest für Module mit Bezug > 0.
3. **Übernahme von Ankern:** Gleichnamige Module wie „Analysis“, „Werkstofftechnik“ oder „Bachelorarbeit“ werden daraufhin geprüft, ob Einstufungen aus den Bezugsankern übernommen wurden.
4. **Position im Aufruf:** Weichen die Bewertungen der Module an den Positionen 8–10 systematisch von denen an den Positionen 1–3 ab? Gegenprobe: dieselben Module einzeln bewerten.
5. **Gegenseitige Beeinflussung:** Ähneln sich die Vorschläge für verschiedene Module im selben Aufruf auffällig? Gegenmittel: die Reihenfolge der Module über die Aufrufe hinweg mischen.
6. **Häufigkeit der Eingriffstiefe 4:** Sie sollte die Ausnahme bleiben.
7. **Konsistenzregeln im Code** (`anknuepfung_v0_9.pruefe_anknuepfung`, ins Build-Skript zu übernehmen):
   - Felder leer ⇔ `bezug` ≤ 1 oder `null`; `bezug` 0 ⇔ `relevante_inhalte` leer (sofern nicht `null`)
   - `bezug` `null` nur bei `bewertbarkeit` = `"themenoffen"`, dann ohne Belege und ohne Vorschlag
   - kein Vorschlag ⇔ `eingriffstiefe` `null` ⇔ `vorschlag` `null` ⇔ `andock_inhalte` leer
   - Tiefe 1–3: genau ein Andock-Inhalt; Tiefe 3: genau ein Andock-Ziel; Tiefe 1–2: keine Andock-Ziele; Tiefe 4: je mindestens zwei
   - Tiefe 1 ⇒ leere Felder in `anknuepfung`; ab Tiefe 2 mindestens ein Feld; jeder Vorschlag mit mindestens einer R-Strategie bzw. einem SDG
   - Tiefe 4 nur bei `bezug` 3 und nicht themenoffen
   - `fachuebergreifend` nur bei (Ist 3, Tiefe 4) oder (Ist 4, Tiefe 3)
   - Andock-Zitate in der Eingabe auffindbar (Ähnlichkeit ≥ 0,9 nach Normalisierung)
   - „Sonstiges“ nicht kombiniert (bestehende Prüfung im Build-Skript)
   - Querprüfung CE/SDG: CE-`bezug` ≥ 2 mit einer R-Strategie aus R0–R9 ⇒ SDG 12 in `sdg.ziele` (ins Build-Skript aufzunehmen; Abschnitt 7.5)
   - Versionsangabe im Datenkopf aus den Ergebnisdateien übernehmen, nicht aus der Konfiguration (Abschnitt 7.1)
8. **Vergleich v0.7 / v0.8 / v0.9 auf denselben Modulhandbüchern (BWL-Teilzeit, Angewandte Informatik; v0.7/v0.8 ausgewertet in Abschnitt 7):**
   - Gegenlesen der Grenzfälle aus Abschnitt 7.4: „Technik – Umwelt – Ökonomie“, „Erneuerbare Energien und Wasserstoff“, „Umweltverfahrenstechnik/Schwammstadt“, „Lean Management“ und die IT-Module beim E&E-Bezug.
   - Verteilung der Eingriffstiefen und Anteil „kein Vorschlag“; als grobe Messlatte sollte keine Tiefe mehr den Großteil der Vorschläge stellen.
   - Trefferquote der Andock-Zitate (v0.9).
   - Gegenlesen derselben Beispielmodule: „Beschaffungsmanagement“ (erwartet: Tiefe 3), „Physik 1“ und „Kolloquium“ (höchstens Tiefe 2 bzw. `null`), „Gewerblicher Rechtsschutz“ (Tiefe 2), „Kurzfilm- und Contentproduktion“, „Social Influence“, „Wirtschaftskriminalität“ (kein Vorschlag oder Tiefe 1). Diese Erwartungen sind eine Lesart der Regeln, kein Messergebnis.
   - Doppelte menschliche Kodierung von 30–40 Vorschlägen auf ihre Passung.
   - Entscheidungsregel: Überwiegt Tiefe 3 weiterhin, wird ein separater Prüfaufruf eingeführt oder die Trennung der Aufrufe (v0.10) vorgezogen.
9. **Nachträgliche Prüfung v0.7/v0.8:** Kommen die im Vorschlag mit „…“ angedeuteten Qualifikationsziele in den Eingaben überhaupt vor? Das gibt einen Hinweis darauf, wie häufig Andockpunkte erfunden oder umformuliert wurden.

---

## 7 Befunde aus dem Vergleich v0.7/v0.8 (November 2026)

### 7.1 Datenbasis

- **Module:** zwei vollständig bewertete Modulhandbücher, Bachelor Angewandte Betriebswirtschaftslehre (Teilzeit, 176 Module) und Bachelor Angewandte Informatik (55 Module), je ein Lauf mit v0.7 und v0.8.
- **Versionsangabe fehlerhaft:** Beide Dashboards tragen im Datenkopf `prompt_version` „ce v0.8 / sdg v0.8“ und `schema` „v0.7“. Das Build-Skript übernimmt die Angabe also aus der Konfiguration, nicht aus den Ergebnissen. Zugeordnet wurden die Läufe über die Verteilung der Eingriffstiefen (v0.7: 126 bzw. 150 Module mit Tiefe 3 in der BWL, wie in Abschnitt 2.3). Die Version sollte beim Lauf in die Ergebnisdateien geschrieben und von dort übernommen werden.

### 7.2 Anknüpfung

| Kennzahl | BWL v0.7 → v0.8 | Angewandte Informatik v0.7 → v0.8 |
|---|---|---|
| CE: Anteil Module mit Ziel-Bezug ≥ 3 | 77 % → 55 % | 80 % → 53 % |
| SDG: Anteil Module mit Ziel-Bezug ≥ 3 | 93 % → 71 % | 89 % → 67 % |

- **Verbessert:** Tiefe 2 wird genutzt (CE 0 → 30 Module, SDG 4 → 27); themenoffene Module erhalten Tiefe 1; Grundlagenfächer wie „Physik 1“ Tiefe 2. Von den 168 CE-Vorschlägen mit Tiefe 3 in v0.7 behielten 110 diese Tiefe, 29 erhielten Tiefe 2, 26 Tiefe 1, 3 keinen Vorschlag.
- **Unverändert:** Die Inhalte der Vorschläge (Andockpunkte, Themen) sind in den gesichteten Fällen zwischen den Läufen nahezu gleich; geändert hat sich vor allem die Tiefe. Das stützt die Diagnose, dass die Tiefe nachträglich zum fertigen Vorschlag vergeben wird (Abschnitt 1.6).
- **Offen:** Tiefe 3 bleibt die häufigste Einstufung (CE 51 %, SDG 61 %), „kein Vorschlag“ bleibt selten (CE 6 %, SDG 2 %). Die Vorschläge sind thematisch gleichförmig: 23 % der CE-Vorschläge betreffen Rückführung oder Rücknahme, 29 % der SDG-Vorschläge CO₂ oder Treibhausgase. Auf Studiengangsebene ist das redundant (Argument für v0.10).
- **Erwartungen aus Prüfpunkt 6.8 (CE-Tiefe v0.7 → v0.8):** „Beschaffungsmanagement“ 3 → 3, „Physik 1“ 3 → 2, „Kolloquium“ 3 → 1, „Gewerblicher Rechtsschutz“ 3 → 1, „Social Influence“ 3 → 1, „Wirtschaftskriminalität“ 3 → 2, „Kurzfilm- und Contentproduktion“ 3 → 3. Die Erwartungen sind damit überwiegend erfüllt; „Wirtschaftskriminalität“ und „Kurzfilm- und Contentproduktion“ liegen höher als erwartet.

### 7.3 Ist-Bewertung: Reproduzierbarkeit

Die Regeln der Bestandsaufnahme sind in v0.7 und v0.8 identisch. Die Unterschiede messen deshalb die Reproduzierbarkeit der Pipeline, nicht die Wirkung der Version.

| Bezug | genau gleich | höchstens 1 Stufe Abweichung | gewichtetes κ (quadratisch) | genau gleich bei Modulen mit Bezug > 0 in mind. einem Lauf |
|---|---|---|---|---|
| CE | 94 % | 99 % | 0,94 | 76 % (54 Module) |
| SDG | 91 % | 97 % | 0,93 | 78 % (92 Module) |
| E&E | 92 % | 95 % | 0,83 | 74 % (72 Module) |

- **Einordnung:** Die hohe Gesamtübereinstimmung wird von den vielen Modulen mit Bezug 0 getragen. Bei Modulen mit Bezug liegt sie bei rund 75 % und damit im Bereich menschlicher Doppelkodierung; einzelne Module können dennoch um zwei oder mehr Stufen kippen.
- **Profile stabil:** Der Anteil der Module mit Ist-Bezug ≥ 3 liegt in beiden Läufen bei CE 7–9 % (BWL) bzw. 4–6 % (Angewandte Informatik) und bei SDG 21–23 % bzw. 16–18 %.
- **`unsicher` erfasst die Streuung nicht:** Von 52 geänderten Ist-Werten war nur bei 9 in einem der Läufe `unsicher` gesetzt. Für die Endauswertung empfiehlt sich ein zweiter Lauf zumindest für Module mit Bezug > 0; Abweichungen zwischen den Läufen sind die belastbarere Angabe der Unsicherheit.

### 7.4 Systematische Fehler an drei begrifflichen Grenzen

Die großen Abweichungen sind nicht zufällig verteilt, sondern häufen sich an drei Grenzen des CE- bzw. E&E-Begriffs. Seit v0.9 regeln kurze Abgrenzungen diese Fälle (Abschnitte 4.6 und 4.7).

- **Erneuerbare Energien als CE:** „Technik – Umwelt – Ökonomie“ (CE 3 → 5) und „Erneuerbare Energien und Wasserstoff“ (CE 3 → 2) zählten in einem oder beiden Läufen die Erzeugung erneuerbarer Energie zu R10. Bei „Technik – Umwelt – Ökonomie“ übertrug v0.8 zudem die Fachübergreifung des Moduls, die beim SDG-Bezug zu Recht Stufe 5 ergibt, auf die CE und übersprang die Prüfung des Kerns.
- **Natürliche Kreisläufe als CE:** „Umweltverfahrenstechnik/Schwammstadt“ (CE 1 → 4, Ziel-Bezug 3 → 5). v0.8 beschrieb den Inhalt als „ressourcenschonende Regenwassernutzung“, die so nicht dokumentiert ist; behandelt werden Rückhalt, Versickerung, Verdunstung und Kühlung, also Klimaanpassung. Daraus folgten R2, Handlungsfeld 5 und als Folgefehler Ziel-Bezug 5.
- **Software als E&E:** In v0.8 stiegen 10 IT-Module von E&E 0 auf 4 oder 5, alle über Fachgebiet 12 („Softwareentwicklung“). In der BWL erhielten „Business Intelligence“, „Data-Driven Business“, „E-Business-Management“, „ERP-Systeme“ und „Ethik der Künstlichen Intelligenz“ E&E 5; sie stehen im Handbuch direkt hintereinander, was auf eine gegenseitige Beeinflussung im selben Aufruf hindeutet (Prüfpunkt 6.5). Innerhalb von v0.8 ist die Zuordnung zudem inkonsistent („Maschinelles Lernen“ und „Programmieren, Algorithmen und Datenstrukturen 1“ blieben bei 0).
- **Ähnlich gelagert, ohne eigene Regel:** „Lean Management“ erhielt in v0.8 CE 4 über „Verschwendung“ (R2), während derselbe Lauf beim SDG-Bezug urteilte, Lean-Verschwendung sei keine Ressourcenverschwendung (SDG 0). Die Querprüfung in Abschnitt 7.5 erkennt solche Fälle.

### 7.5 Weitere Befunde

- **Hohe CE-Werte fast nur über Energieeffizienz und Leichtbau:** Von 7 Modulen mit CE ≥ 4 in v0.8 erreichen 6 diesen Wert über R10 oder R2 (Energieeffizienz, Leichtbau, Lean, Schwammstadt). Nur das „Lernlabor zur co-kreativen Wertschöpfung“ (Produkt-Service-Systeme, Rücknahme) ist Kreislaufwirtschaft im engeren Sinne. Darstellung im Dashboard: Abschnitt 4.6.
- **Querprüfung CE/SDG:** Ein CE-Bezug ≥ 2 über eine R-Strategie aus R0–R9 ohne SDG 12 ist inkonsistent. Die Prüfung markiert je Lauf 3–4 Module, darunter Schwammstadt, Lean Management und Leichtbau. Sie ist ins Build-Skript aufzunehmen (Prüfpunkt 6.7).
- **Übernahme von Ankern punktuell nachweisbar:** „Software-Engineering“ erhielt in beiden Läufen Barrierefreiheit unter „Software Requirements“ (SDG-Anker), Mathematikmodule „Extremwerte und Materialeinsatz“ bzw. „CO₂-Konzentration“, das Beschaffungsmodul „menschenrechtliche Sorgfaltspflichten“. Das betrifft jeweils höchstens 4 % der Vorschläge, bestätigt aber die Entfernung der Anknüpfungsanker in v0.9.
- **Einstufung „themenoffen“ kippt:** Bei 5 Modulen wechselte sie zwischen den Läufen (u. a. Forschungsseminare; alle mit Bezug 0). Seit v0.9 ist das folgenreich, weil diese Module zwischen `null` und `0` wechseln würden (Abschnitt 1.5).

---

## 8 Versionsverlauf (Kurzfassung)

| Version | Wesentliche Änderungen |
|---|---|
| SDG v0.2 / CE v0.3 | Ausgangsstand. CE v0.3 mit neuem Anknüpfungsschema (Eingriffstiefe 1–3, `ziel_bezug`) und Feldreihenfolge als Argumentationskette |
| v0.3 (SDG) | SDG an das CE-Schema angeglichen. Abgrenzungsregeln für SDG 7, 8 und 9 ergänzt, SDG 4 erweitert, Stufe 5 als fachübergreifend definiert |
| v0.4 | Regeln verweisen nur noch auf vorangehende Felder. `begruendung` als Entscheidungsweg. Regel zu pauschalen Qualifikationszielen. Themenoffene Module anhand verbindlicher Vorgaben bewertet. Eingriffstiefe 4 eingeführt, Tabelle für `ziel_bezug`. `liste` → `ziele` |
| v0.5 | „Kompetenzfelder“ statt „Themenfelder“ (SDG). CE-Felder entlang der Wertschöpfungskette neu gegliedert |
| v0.6 | Ausführliche Erklärungen der Systematik. Verworfen, da für das Modell ohne Mehrwert; die Inhalte stehen in diesem Dokument |
| v0.7 | Prompts verschlankt, Begründungen hierher ausgelagert. `ce.handlungsfelder`, `ee_industrie`, `fachgebiete`. Code `0` bei Feldlisten entfernt, Konsistenzregeln „Felder leer ⇔ `bezug` ≤ 1“. Regel gegen Doppelzählung (SDG), Abgrenzung der Felder 8–10 (CE), Warnsatz zu Ankerbeispielen, einheitlicher Begriff „kerntragende Qualifikationsziele“ |
| v0.8 | Voraussetzungen je Eingriffstiefe, Wahlregel „höchste erfüllte Tiefe, im Zweifel niedriger“, „kein Vorschlag“ als reguläres Ergebnis, fachlicher Grund im Vorschlag, Rolle und Zweck neutral, Voraussetzung für Tiefe 2/3 bei themenoffenen Modulen, zwei Ankerbeispiele je Prompt. Ausgabeformat unverändert |
| v0.9 | Eignung statt Machbarkeit: Fachkanon-Test, Standardergebnis „kein Vorschlag“, wörtliche Andockpunkte (`andock_inhalte`, `andock_qualifikationsziele`) vor `eingriffstiefe` vor `vorschlag`. `ziel_bezug` und `anknuepfung.unsicher` entfallen (Ziel-Bezug wird im Skript berechnet), neues Feld `fachuebergreifend`. „Steigerung zuerst prüfen“ und Anknüpfungsanker entfernt. Themenoffene Module ohne verbindliche Vorgaben: `bezug` `null`; Regeln zentral bei `bewertbarkeit`. SDG: Suchanweisung über alle Dimensionen neutralisiert. Abgrenzungen nach dem Vergleich v0.7/v0.8: Erzeugung erneuerbarer Energie ist kein R10; natürliche Kreisläufe und Klimaanpassung begründen keinen CE-Bezug; E&E-Fachgebiet 12 auf hardwarenahe Software begrenzt, allgemeine Software ohne E&E-Bezug. Ausgabeformat geändert |

---

## Literatur

- Biggs, J. (1996): Enhancing teaching through constructive alignment. *Higher Education*, 32, 347–364.
- Huang, J. et al. (2024): Large Language Models Cannot Self-Correct Reasoning Yet. *International Conference on Learning Representations (ICLR)*.
- Jaroslawicz, D. et al. (2025): How Many Instructions Can LLMs Follow at Once? arXiv:2507.11538.
- Potting, J. et al. (2017): Circular Economy: Measuring innovation in the product chain. PBL Netherlands Environmental Assessment Agency.
- Zhao, T. Z. et al. (2021): Calibrate Before Use: Improving Few-Shot Performance of Language Models. *International Conference on Machine Learning (ICML)*.
