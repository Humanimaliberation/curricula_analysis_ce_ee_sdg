# Begleitdokument zu den Systemprompts v0.8 (CE und SDG)

**Zweck:** Dieses Dokument sammelt Begründungen, Herleitungen und Entscheidungen zum Design, die für Menschen relevant sind, das bewertende Sprachmodell aber nicht benötigt. Es dient als Materialsammlung für die geplante Dokumentation der Pipeline und der Bewertungsschemata. Die Systemprompts enthalten nur die Regeln für den Betrieb.

**Bezug:** `systemprompt_ce_v0_8.md`, `systemprompt_sdg_v0_8.md`; Dashboard: `04_build_dashboard_v0_6.py`, `dashboard_template.html`

---

## 1 Gemeinsame Grundlagen beider Schemata

### 1.1 Constructive Alignment als Bewertungsprinzip

Nach Biggs müssen Inhalte, Qualifikationsziele und Prüfung aufeinander abgestimmt sein, damit ein Thema tatsächlich lehr- und prüfungswirksam ist und nicht nur zufällig oder dekorativ vorkommt.

- **Inhalte** zeigen die Breite: welche Themen im Modul vorkommen.
- **Qualifikationsziele** zeigen die Verbindlichkeit: ob ein Thema als intendierte Kompetenz verankert ist und damit voraussichtlich geprüft wird.
- **Folge für die Skala:** Ab Stufe 3 müssen beide Quellen den Bezug zeigen. In v0.2 galt diese Schwelle erst ab Stufe 4. Damit war Stufe 3 („wesentlich für die Gesamtausrichtung“) auch ohne Verankerung in den Zielen möglich, was dem Prinzip widersprach.
- **Folge für Anknüpfungen:** Ein Vorschlag, der nur Inhalte verändert, bleibt unverbindlich. Er wird nicht geprüft, zählt nicht als Kompetenzziel und wird bei Kürzungen zuerst gestrichen. Deshalb ist der erreichbare Bezug an die Eingriffstiefe gebunden (Abschnitt 2.2).

### 1.2 Pauschal formulierte Qualifikationsziele

Viele Modulhandbücher formulieren Ziele allgemein, etwa: „Die Studierenden beherrschen die Modulinhalte und können sie anwenden.“ Ohne Sonderregel landete dann selbst ein Modul, dessen Kern ein Nachhaltigkeitsthema ist, bei Stufe 2. Die Bewertung würde den Schreibstil der Autor*innen messen, nicht die Lehre. Pauschale Verweise gelten deshalb als Verankerung aller genannten Inhalte.

### 1.3 Bezugsskala

- **Zwei Dimensionen:** Die Stufen 1–3 beschreiben, *wo* der Bezug verankert ist (Rand, eine Quelle, beide Quellen). Die Stufen 4–5 beschreiben, *wie gewichtig und wie breit* er ist (Kern, fachübergreifend). Die Skala steigt durchgehend an.
- **Ordinalskala:** Der Abstand zwischen 2 und 3 entspricht nicht zwingend dem zwischen 4 und 5. Mittelwerte für ganze Studiengänge sind als pragmatischer Index vertretbar, wenn sie nach ECTS gewichtet und transparent ausgewiesen werden. Daneben sollte der Anteil der Module mit `bezug` ≥ 3 stehen, also mit verbindlichem Bezug.
- **Pflicht und Wahlpflicht:** Auf Studiengangsebene sollten Pflicht- und Wahlpflichtmodule unterschieden werden. Sonst prägt ein einzelnes Wahlmodul das Profil.

### 1.4 Asymmetrische Grenzfallregeln

- **Ist-Bezug (`bezug`):** Bei einem Grenzfall wird die höhere Stufe vergeben, damit Module mit möglichem Bezug nicht übersehen werden. Die Untergrenze ergibt sich in der Auswertung aus `bezug − 1`, sofern `unsicher` = `true` ist.
- **Ziel-Bezug (`ziel_bezug`):** Bei einem Grenzfall wird die niedrigere Stufe vergeben. Der Wert ist eine Prognose für die Priorisierung, und überschätzte Werte würden die Auswahl geeigneter Module verzerren.
- **Nebenwirkung:** Der Zuwachs `ziel_bezug − bezug` wird dadurch systematisch unterschätzt. Für die Priorisierung im Dashboard sollten die `unsicher`-Kennzeichen deshalb mit ausgewertet werden.
- **Abgrenzung zu `bewertbarkeit`:** `unsicher` markiert ausschließlich Grenzfälle zwischen zwei Stufen. Die Qualität der Modulbeschreibung erfasst allein `bewertbarkeit`. Bis v0.2 galten Module mit Bewertbarkeit „eingeschränkt“ oder „themenoffen“ automatisch als `unsicher`.

### 1.5 Themenoffene Module

- **Bewertungsgrundlage:** Themenoffene Module (Abschlussarbeiten, Praxisphasen, Projektarbeiten) werden seit v0.4 anhand ihrer **verbindlichen Vorgaben** bewertet und nicht mehr mit `null` kodiert. Eine verbindliche Reflexion der Nachhaltigkeit in einer Abschlussarbeit ist ein echter Bezug und ginge sonst verloren.
- **Erkennbarkeit:** Über `bewertbarkeit` = `"themenoffen"` bleiben diese Module im Dashboard erkennbar. Weil sie fast immer Bezug 0 haben und viele ECTS tragen (im Testhandbuch BWL-Teilzeit 48 von 144 Pflicht-ECTS), blendet das Dashboard sie zunächst aus; ein Filter blendet sie ein.
- **Entwicklungspotenzial:** Themenoffene Module sind oft zugängliche Entwicklungsorte, weil dort nur Themenvergabe und verbindliche Vorgaben gesteuert werden müssen.
- **Keine Eingriffstiefe 4:** Ein themenoffenes Modul hat keinen thematischen Kern, den man ergänzen könnte.
- **Tiefe 2 und 3 nur mit Bewertungsvorgabe (seit v0.8):** Ob jede Abschlussarbeit CE- oder Nachhaltigkeitskriterien prüfen soll, ist eine Entscheidung des Studiengangs, keine Frage der fachlichen Passung eines einzelnen Moduls. Tiefe 2 und 3 setzen deshalb voraus, dass die verbindliche Vorgabe bereits eine Bewertung der Arbeitsergebnisse vorsieht, zu deren Kriterien der Aspekt fachlich gehört.

### 1.6 Feldreihenfolge als Argumentationskette

- **Belege vor Stufe:** Die Felder sind so angeordnet, dass zuerst die Belege erfasst und eingeordnet werden und erst danach die Stufe vergeben wird. `begruendung` geht die Kriterien der Skala der Reihe nach durch (Lerngegenstand? Quelle? Kern? fachübergreifend?). Damit lässt sich `bezug` nahezu ablesen.
- **Regeln nur rückwärts:** Seit v0.4 verweisen alle Regeln nur auf vorangehende Felder. Vorher setzten einige Bedingungen den Wert von `bezug` voraus, der erst später vergeben wird.
- **Vorschlag vor Tiefe:** Weil `vorschlag` vor `eingriffstiefe` steht, entsteht der fachliche Grund der Anknüpfung (seit v0.8 Teil des Vorschlags) im Text, bevor die Tiefe festgelegt wird.
- **Structured Outputs:** Bei Structured Outputs muss die Reihenfolge der Eigenschaften im JSON-Schema der Pipeline mit der Reihenfolge im Prompt übereinstimmen.

### 1.7 Leere Felder statt Code `0` (Entscheidung in v0.7)

Bis v0.6 gab es bei den Kompetenz- bzw. Handlungsfeldern drei Fälle:

- `[]` = keine Belege
- `[0]` = Belege, aber kein Kompetenzaufbau
- „Sonstiges“ = Kompetenzaufbau ohne passende Kategorie

**Gründe für die Abschaffung von `[0]`:**

1. **Kein Informationsgewinn:** Der Unterschied zwischen „keine Belege“ und „Belege ohne Kompetenzaufbau“ steckt bereits in `bezug` (0 bzw. 1). `[0]` war deshalb redundant.
2. **Klare Bedeutung von „Sonstiges“:** „Sonstiges“ bedeutet etwas anderes, nämlich Kompetenzaufbau ohne passende Kategorie. Es bleibt deshalb erhalten.
3. **Keine Verwechslung mit R0:** Bei den R-Strategien bezeichnet `0` die Strategie R0 (Refuse). Code `0` kommt jetzt nur noch dort vor.

**Neue Äquivalenz:** Die Felder sind genau dann leer, wenn `bezug` ≤ 1 ist. Das folgt aus den Definitionen: Ein Feld wird nur bei einem eigenen Lerngegenstand oder einem verankerten Qualifikationsziel vergeben, und genau das unterscheidet Stufe 2 von Stufe 1. Für Anknüpfungen gilt entsprechend: Bei Eingriffstiefe 1 (nur ein Beispiel wird ersetzt) bleiben die Felder leer, ab Eingriffstiefe 2 ist mindestens ein Feld vergeben.

**„Sonstiges“ als Rückfalloption:** „Sonstiges“ wird nur vergeben, wenn kein anderes Feld zutrifft, und nicht mit anderen Codes kombiniert. Damit bleibt die Äquivalenz eindeutig.

### 1.8 Ankerbeispiele

**Warum sie bleiben:** Ankerbeispiele sind ein fester Bestandteil von Kodierleitfäden in der qualitativen Inhaltsanalyse (Definition, Ankerbeispiel, Kodierregel). Bei unscharfen Grenzen wie „am Rande“, „eigener Lerngegenstand“ oder „Kern“ sind sie das wichtigste Mittel, um über Tausende von Modulen hinweg einheitlich zu bewerten.

**Risiken:**

- **Übernahme bei gleichem Titel:** Das Modell übernimmt Einstufungen oder Vorschläge bei gleichnamigen Modulen. Viele Anker tragen bewusst gängige Titel wie „Analysis“, „Werkstofftechnik“ oder „Bachelorarbeit“.
- **Abgeleitete Scheinregeln:** z. B. „Mathematikmodule haben Stufe 0“.
- **Überbetonung der Beispielkontexte** in den Vorschlägen.

**Gegenmaßnahmen:**

- ein ausdrücklicher Warnsatz in beiden Prompts (seit v0.7)
- eine Prüfung im Probelauf (Abschnitt 6)
- falls das Modell Anker übernimmt: weniger gängige Titel verwenden oder die Anker zur Anknüpfung in dieses Dokument verlagern
- die in v0.8 ergänzten Anker („Grundlagen der Metallkunde“, „Wahrnehmungspsychologie“, „Physikalische Chemie“, „Technisches Zeichnen“) tragen Titel, die im Testhandbuch BWL-Teilzeit nicht vorkommen, damit der Vergleich v0.7/v0.8 nicht durch Übernahme verfälscht wird

### 1.9 Weitere Hinweise zum Betrieb

- **Eingabefelder:** Sie werden nicht ausgegeben, um Ausgabetoken zu sparen.
- **Länge der Prompts:** v0.6 wurde verworfen. Die ausführlichen Erklärungen der Systematik halfen dem Modell kaum. Mit wachsender Zahl gleichzeitig zu beachtender Anweisungen sinkt die Regeltreue messbar, und frühere Anweisungen werden bevorzugt befolgt (Jaroslawicz et al. 2025, IFScale). Neuere Modelle sind dabei allerdings deutlich robuster geworden. v0.8 ergänzt nur Bedingungen in bestehenden Definitionen und keine neuen Ausgabefelder.
- **Zahl der Module pro Aufruf:** Derzeit sind es 10 Module. Mögliche Folgen sind Effekte der Position und eine gegenseitige Beeinflussung ähnlicher Module im selben Aufruf (Prüfung in Abschnitt 6). Die Grenze für die Ausgabetoken muss für 10 vollständige Objekte reichen; abgeschnittene Ausgaben sind bei Structured Outputs das wahrscheinlichste verbleibende Fehlerbild.

---

## 2 Anknüpfung (beide Schemata)

### 2.1 Grundsatz: Integration statt Ersetzung

- **Fester Umfang:** Der zeitliche Umfang eines Moduls ist fest. Neue Inhalte kommen nicht hinzu, sondern ersetzen bestehende: Ein Beispiel ersetzt ein anderes, ein Aspekt erhält Raum zulasten anderer Aspekte desselben Inhaltspunkts. Je höher die Eingriffstiefe, desto stärker wird gekürzt; einzelne Beispiele, Kontexte oder Teilaspekte können ganz entfallen.
- **Eingriffstiefe als Näherung für den Aufwand und die Zuständigkeit:** Tiefe 1 ändert die Modulbeschreibung nicht; Tiefe 2 und 3 ändern sie und können von Lehrenden bzw. den Verantwortlichen der Modulbeschreibung umgesetzt werden, Tiefe 3 berührt dabei die Qualifikationsziele und ist damit gegebenenfalls akkreditierungsrelevant. Tiefe 4 (Schwerpunkt) erfordert in der Regel einen Gremienbeschluss und, wenn der Modultitel in der Prüfungsordnung steht, gegebenenfalls auch deren Änderung. Im Dashboard gruppiert die Arbeitsliste die Vorschläge deshalb nach Eingriffstiefe; die Vorschläge mit Tiefe 4 sind die Kandidaten für eine Profilschärfung.

### 2.2 Herleitung der `ziel_bezug`-Tabelle

- **Tiefe 1 → höchstens 1:** Ein ersetztes Beispiel bleibt am Rande.
- **Tiefe 2 → höchstens 2:** Ein ergänzter Inhaltsaspekt ohne Qualifikationsziel bleibt auf eine Quelle beschränkt.
- **Tiefe 3 → höchstens 3:** Erst die Verankerung in Inhalten und Qualifikationszielen erreicht Stufe 3.
- **Tiefe 4 → 4, bei fachübergreifender Anlage 5:** Nur ein Eingriff in mehrere Inhaltspunkte und Ziele kann den Bezug zum Kern machen.
- **Stufe 5 setzt einen Kern voraus.** Deshalb ist sie nur von Stufe 3 mit Tiefe 4 oder von Stufe 4 mit Tiefe 3 erreichbar.
- **Sonderfall Stufe 3 mit Tiefe 3 → bleibt 3:** Auch ein fachübergreifender Vorschlag mit Tiefe 3 erzeugt keinen Kern.
- **Tiefe 4 nur ab Stufe 3:**
  - Bei `bezug` ≤ 2 wäre ein Schwerpunkt eine Neukonzeption des Moduls, keine Anknüpfung.
  - Bei `bezug` 4 besteht der Kern bereits; der Weg zu Stufe 5 führt über Tiefe 3.
- **Zur Entstehung:** Die ursprüngliche Deckelung (v0.3/v0.4) machte einen Anstieg ab Stufe 3 unmöglich. Der Weg von 4 auf 5 war fälschlich gesperrt, der von 3 auf 4 künstlich. Deshalb wurde in v0.4 die Eingriffstiefe 4 eingeführt.
- **Prüfung im Code:** Abgesehen von Grenzfällen ist `ziel_bezug` aus `bezug` und `eingriffstiefe` ableitbar. Das Build-Skript des Dashboards (v0.6) prüft den Wert gegen die Tabelle und verwendet bei Abweichung den niedrigsten Tabellenwert. Umgekehrt lässt sich die Eingriffstiefe nicht aus Ist- und Ziel-Bezug ablesen, wenn beide gleich sind (z. B. Ist 3 → Ziel 3 bei Tiefe 1, 2 oder 3); gerade dort liegt aber der organisatorisch relevante Unterschied. Deshalb bleibt die Eingriffstiefe das primäre Feld.

### 2.3 Voraussetzungen je Eingriffstiefe (Entscheidung in v0.8)

**Befund aus v0.7 (Testhandbuch BWL-Teilzeit, 176 Module):**

- Eingriffstiefe 3 erhielten 126 Module (CE) bzw. 150 Module (SDG); Tiefe 2 kam bei CE gar nicht, bei SDG dreimal vor; „kein Vorschlag“ zweimal bzw. einmal.
- Der Anteil der Module mit Bezug ≥ 3 stieg „mit Vorschlägen“ von 7 % auf 77 % (CE) bzw. von 23 % auf 93 % (SDG). Die Studiengänge wären damit kaum noch unterscheidbar.
- Praktisch unterschied das Modell nur drei Fälle: Methodenfach ohne eigenen Gegenstand → Tiefe 1; Fach mit irgendeinem Gegenstand → Tiefe 3; Ist 3 mit Kreislaufdimension → Tiefe 4. Fachlich so verschiedene Vorschläge wie Rezyklat- und Reparierbarkeitskriterien im „Beschaffungsmanagement“ und die Wiederverwendung von Requisiten in der „Kurzfilmproduktion“ erhielten dasselbe Ergebnis (0 → Tiefe 3 → Ziel 3).
- Alle Ausgaben hielten die Regeln ein; der Ziel-Bezug wich in keinem Fall von der Tabelle ab. Es lag also kein Regelverstoß vor, sondern ein Problem der Konstruktvalidität.

**Diagnose:**

1. **Machbarkeit statt Eignung:** v0.7 fragte, was formal möglich ist. Die Hürden „fachlich stimmig“ und „nicht aufgesetzt“ waren ja/nein-Fragen ohne Operationalisierung; ein leistungsfähiges Modell findet für fast jedes Fach eine logische Verbindung. Dieselbe Ursache hatte die Inflation des Anknüpfpotenzials bis v0.2 (71 % der Module mit Stufe 4 oder 5).
2. **Tiefe 3 kostete nichts:** Gegenüber Tiefe 2 kam nur ein Nebensatz im Qualifikationsziel hinzu („… um X ergänzen“). Kein Satz sagte, wann eine geringere Tiefe vorzuziehen ist; das Wort „naheliegendsten“, der Zweck „Module für eine verbindliche Integration finden“ und die Regel „Steigerung zuerst prüfen“ zogen nach oben.
3. **Nur eine Regel nach unten:** „rein illustrativ → Tiefe 1“. Daher stammte die einzige Unterscheidung (1 gegen 3).
4. **Gegensatz zur Bestandsaufnahme:** Diese trennt gut (CE: 136 von 176 Modulen mit Bezug 0), weil sie an Belege gebunden ist. Die Anknüpfung war generativ und brauchte keinen Beleg.

**Entscheidung:** Statt eines zusätzlichen Feldes `passung` erhält jede Eingriffstiefe eine inhaltliche Voraussetzung. Die Tiefe trägt damit zugleich die Passung:

| Eingriffstiefe | Voraussetzung (Kurzform) | entspricht der Passung |
|---|---|---|
| kein Vorschlag | keine Voraussetzung erfüllt | passt nicht (konstruiert) |
| 1 Kontext | Inhaltspunkt arbeitet mit Beispielen; das neue Beispiel zeigt Methode oder Gegenstand ebenso gut und vermittelt einen CE- bzw. Nachhaltigkeitssachverhalt | nur illustrativ |
| 2 Inhalt | Aspekt betrifft den Gegenstand des Inhaltspunkts selbst und ist ein fachlicher Teilaspekt, kein austauschbarer Anwendungsfall | anschlussfähig |
| 3 Qualifikationsziel | zusätzlich: Ziel beschreibt eine Auswahl-, Gestaltungs-, Planungs- oder Bewertungskompetenz, und das Kriterium gehört nach Stand der Technik, Regulierung oder Berufspraxis des Fachs zu dieser Kompetenz, sodass es sinnvoll mitgeprüft werden kann | inhärent und prüfbar |
| 4 Schwerpunkt | Bedingungen wie bisher | inhärent, Fachgegenstand mit eigener Kreislauf- bzw. Nachhaltigkeitsdimension |

Damit ist Tiefe 3 nicht mehr an einen Textvorgang gebunden, der immer möglich ist, sondern an eine inhaltliche Bedingung, die nicht überall erfüllt ist. Ziele, die nur Kennen, Verstehen, Präsentieren oder das Anwenden von Methoden beschreiben, tragen keine Tiefe 3.

**Weitere Änderungen in v0.8:**

- **Wahlregel:** „Vergib die höchste Eingriffstiefe, deren Voraussetzung erfüllt ist; im Zweifel die niedrigere.“ Normativ bleibt Stufe 3 das Ziel einer Anknüpfung (nur dann ist sie verbindlich); sie wird aber nur dort vorgeschlagen, wo sie fachlich gedeckt ist.
- **„Kein Vorschlag“ als reguläres Ergebnis:** „CE muss nicht in jedem Modul vorkommen.“ Rahmenbedingungen der Lehrveranstaltung (Materialverbrauch in Übungen, Anreise zu Exkursionen) begründen keine Anknüpfung.
- **Begründung im Vorschlag:** Der Vorschlag nennt in einem Halbsatz den fachlichen Grund (etabliertes Kriterium, Regulierung, Berufspraxis). Das ersetzt ein eigenes Begründungsfeld; die Wortgrenzen steigen auf 70 bzw. 90 Wörter.
- **Rolle und Zweck neutral:** „prüfst, ob sich … fachlich begründet integrieren lassen“ statt „erstellst … einen Anknüpfungsvorschlag“; „einschätzen, wo und wie tief“ statt „Module für eine verbindliche Integration finden“.
- **Zusammengeführt:** Die Regel „Fachlich zwingend oder illustrativ“ ist in den Voraussetzungen von Tiefe 1 und 2 aufgegangen.
- **Zwei Ankerbeispiele je Prompt:** eines für „kein Vorschlag statt konstruierter Anknüpfung“, eines für „Tiefe 2 statt 3, weil die Ziele nur Kennen und Verstehen beschreiben“.
- **Ausgabeformat unverändert.**

**Was v0.8 nicht löst:** Das Modell beurteilt weiterhin seinen eigenen Vorschlag und neigt dazu, Vorschläge zu machen; keine Formulierung schließt das aus. Ob eine Verankerung für einen Studiengang sinnvoll ist, bleibt eine Entscheidung auf Ebene des Curriculums (Reichweite, Semesterlage, Abdeckung der Handlungsfelder) und im Gespräch mit den Lehrenden (AP 3.1). Die Pipeline sortiert vor; das Dashboard stellt die dafür nötigen Merkmale bereit.

**Erwogen und zurückgestellt:**

- **Eigenes Feld `passung`** (`konstruiert`/`anschlussfaehig`/`inhaerent`) vor dem Vorschlag: Es würde die Prüfung nach außen sichtbar machen, so wie `begruendung` vor `bezug`. Bei den Voraussetzungen je Tiefe wäre es aber weitgehend doppelt. Es wird nur eingeführt, wenn der Vergleich v0.7/v0.8 zeigt, dass Tiefe 3 weiterhin überwiegt.
- **Wörtliche Zitate von Andockpunkt und Qualifikationsziel** als eigene Felder, deren Vorkommen im Code geprüft wird: wirksam gegen konstruierte Andockpunkte, aber zusätzliche Ausgabefelder. Ebenfalls zurückgestellt.
- **`ziel_bezug` aus der Ausgabe streichen** und im Code berechnen (plus Feld `fachuebergreifend` für 4/5): spart Token, ändert aber das Format. Vorerst bleibt das Feld; das Skript prüft es.

### 2.4 Darstellung im Dashboard (Build-Skript v0.6)

- **Übergangsmatrix Ist → Ziel:** waagerecht der heutige Bezug, senkrecht der Ziel-Bezug, Punktfarbe = Eingriffstiefe; vom Schema ausgeschlossene Zellen grau, Schwelle „verbindlich ab Stufe 3“, Zonen „wird verbindlich“ (Ist 0–2 → Ziel 3) und „Schwerpunkt“ (Ist 3 → 4/5). Umschaltbar auf Ist × Eingriffstiefe (Punktfarbe = Ziel-Bezug).
- **Felder heute und mit Vorschlägen:** je Handlungs- bzw. Kompetenzfeld, R-Strategie oder SDG die Zahl der Module heute und nach Umsetzung der Vorschläge. Felder, die auch mit Vorschlägen kaum erreicht werden, lassen sich nicht durch Anknüpfung schließen, sondern nur durch neue Module.
- **Studiengangsvergleich:** gleich oder nach ECTS gewichtet; Modulart (alle/Pflicht/Wahl) und Themenoffene als Filter; Ziel-Bezug als Y-Achse mit Diagonale „Ziel = heute“; Verteilung der Eingriffstiefen je Studiengang.
- **Kennzeichnung als Obergrenze:** Werte „mit Vorschlägen“ unterstellen, dass alle Vorschläge umgesetzt werden.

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

- **Pragmatische Typologie:** Es handelt sich um eine pragmatische Typologie, nicht um eine Klassifikation auf einer einzigen Achse. Überschneidungen regeln die Abgrenzungsregeln, darunter die Regel gegen Doppelzählung: Ein Zugangsfeld erfordert nicht zusätzlich das Feld seiner Dimension.
- **Alternative für Feld 6:** Feld 6 ließe sich auch als vierte, institutionelle Dimension führen, wie im „Prisma der Nachhaltigkeit“ des Wuppertal Instituts. Gewählt wurde die Einordnung als Zugang, weil sie dem klassischen Drei-Dimensionen-Modell folgt und dem phasenübergreifenden CE-Handlungsfeld 10 entspricht.
- **Bewertet und verworfen:** die Formulierung „mehrperspektivische Typologie nachhaltigkeitsbezogener Kompetenzbereiche“ und die zugehörige Beschreibung. Sie sind teilweise unzutreffend: Die Felder 1, 4 und 5 sind sehr wohl die drei klassischen Dimensionen. Zudem lassen sich die genannten Zugänge nicht eindeutig den Feldern zuordnen, und die Aufzählung „verstehen, analysieren, bewerten, gestalten“ hätte unbeabsichtigt Kompetenzniveaus eingeführt.
- **Einschränkung für das Dashboard:** Aus der Verteilung der Kompetenzfelder lassen sich keine Anteile je Dimension ablesen, denn eine ökologische Bewertung zählt zu Feld 3, nicht zu Feld 1. Für Auswertungen nach Dimensionen eignen sich die SDG-`ziele` besser, etwa mit der Zuordnung des „Wedding Cake“-Modells des Stockholm Resilience Centre:
  - Biosphäre: SDG 6, 13, 14, 15
  - Gesellschaft: SDG 1, 2, 3, 4, 5, 7, 11, 16
  - Wirtschaft: SDG 8, 9, 10, 12
  - Partnerschaften: SDG 17

### 3.3 Benennung

- **Feldname `ziele`:** Das frühere Feld `liste` heißt seit v0.4 `ziele`. Damit es nicht mit den Qualifikationszielen verwechselt wird, schreibt der SDG-Prompt „Qualifikationsziele“ stets aus.
- **Feldname `kompetenzfelder`:** Er wurde beibehalten, da „Kompetenz“ der gemeinsame Nenner von Dimensionen und Zugängen ist. Die Zwischenbezeichnung „Themenfelder“ (v0.4) wurde wieder aufgegeben.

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
- **Bezug zum Projekt:** Die Ausrichtung an der Wertschöpfung soll einen Abgleich mit dem Kompetenzbedarf der Unternehmen ermöglichen. Die Bedarfsseite liefern AP 1.1 (Handlungsschwerpunkte, Tätigkeitsfelder) und AP 2 (Qualifizierungsbedarf). Die Kategorien sollten deshalb mit den Partnern in diesen Arbeitspaketen abgestimmt werden. Später genügt dann eine Zuordnungstabelle in der Nachbearbeitung.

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

- **`ce.handlungsfelder`** statt `kompetenzfelder`: Die Felder beschreiben, wo Kreislaufstrategien umgesetzt werden. „Tätigkeitsfelder“ wäre zu eng, weil Feld 5 (Nutzung, Konsum und Gesellschaft) keine berufliche Tätigkeit der Absolvent*innen beschreibt. Die Vergaberegel (Kompetenzen werden aufgebaut) bleibt bestehen.
- **`ee_industrie.fachgebiete`** statt `eeindustrie.ekompetenzfelder`: Die Liste besteht aus technischen Fachgebieten. Das Präfix „e“ ist bei eindeutigen Feldnamen überflüssig.
- **`ee_industrie`:** Die Betonung auf „Industrie“ ist bewusst gewählt. Der Bezug ist über die Wertschöpfungskette der Branche definiert, nicht über die Disziplin. Ein BWL-Modul zu Lieferketten der Elektronikbranche hat einen E&E-Bezug ohne elektrotechnischen Inhalt. Der Unterstrich passt zur Schreibweise der übrigen Schlüssel.
- **Unterschiedliche Feldnamen:** Dass die drei Feldlisten verschieden heißen (Handlungsfelder, Fachgebiete, Kompetenzfelder), ist beabsichtigt. Die Namen zeigen dem Modell und den Nutzer*innen des Dashboards, dass jeweils eine andere Logik dahintersteht.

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

---

## 5 Bewusst nicht erfasste Achsen

- **Kompetenzniveau** (Kennen, Anwenden, Bewerten, Gestalten): nicht erfasst.
  - Ein einzelner Wert pro Modul würde die Spannweite der Qualifikationsziele verzerren. Das höchste Verb steht oft nur für einen kleinen Teil der Lehrgegenstände.
  - Auch Grundlagenfächer erreichen in einzelnen Themen hohe Niveaus, während fortgeschrittene Module oft eher Anwendung vermitteln.
  - Für Unternehmen, etwa bei einer späteren Öffnung als Zertifikatsmodule, sind Modultitel und Modulbeschreibung aussagekräftiger.
  - Abgrenzung zu v0.8: Die Voraussetzung von Tiefe 3 prüft nur, ob das zu erweiternde Qualifikationsziel eine Auswahl-, Gestaltungs-, Planungs- oder Bewertungskompetenz beschreibt. Das ist eine Bedingung für eine Anknüpfung, keine Erfassung des Kompetenzniveaus des Moduls.
- **Überfachliche Schlüsselkompetenzen** (UNESCO, GreenComp, Future Skills des Stifterverbands): vorerst nicht erfasst.
  - Modulhandbücher beschreiben solche Kompetenzen selten ausdrücklich; sie entstehen eher über Lehr- und Prüfungsformen. Eine Zuordnung durch das Modell wäre wenig zuverlässig und anfällig für Inflation, ähnlich wie bei SDG 17.
  - Für KreisEL, das auf die Wertschöpfung ausgerichtet ist, ist der Nutzen gering.
  - Eine eigene Auswertung auf Basis der Lehr- und Prüfungsformen bleibt möglich.

---

## 6 Prüfpunkte für den Probelauf (30–50 Module)

1. **Übereinstimmung mit menschlicher Kodierung:** Eine geschichtete Stichprobe wird doppelt kodiert. Gemessen wird die Übereinstimmung zwischen Menschen sowie zwischen Mensch und Modell (z. B. Krippendorffs α oder gewichtetes κ).
2. **Stabilität:** Dieselben Module werden zweimal bewertet.
3. **Übernahme von Ankern:** Gleichnamige Module wie „Analysis“, „Werkstofftechnik“ oder „Bachelorarbeit“ werden daraufhin geprüft, ob Vorschläge oder Einstufungen aus den Ankerbeispielen übernommen wurden.
4. **Position im Aufruf:** Weichen die Bewertungen der Module an den Positionen 8–10 systematisch von denen an den Positionen 1–3 ab? Gegenprobe: dieselben Module einzeln bewerten.
5. **Gegenseitige Beeinflussung:** Ähneln sich die Vorschläge für verschiedene Module im selben Aufruf auffällig? Gegenmittel: die Reihenfolge der Module über die Aufrufe hinweg mischen.
6. **Häufigkeit der Eingriffstiefe 4:** Sie sollte die Ausnahme bleiben.
7. **Konsistenzregeln im Code** (umgesetzt im Build-Skript v0.6; Verstöße erscheinen als Auffälligkeiten in der Konsole):
   - Felder leer ⇔ `bezug` ≤ 1
   - `bezug` 0 ⇔ `relevante_inhalte` leer
   - `ziel_bezug` passt zur Tabelle
   - Tiefe 1 ⇒ leere Felder in `anknuepfung`; ab Tiefe 2 mindestens ein Feld
   - Tiefe 4 nur bei `bezug` 3 und nicht themenoffen
   - „Sonstiges“ nicht kombiniert
8. **Vergleich v0.7/v0.8 auf demselben Modulhandbuch (BWL-Teilzeit):**
   - Verteilung der Eingriffstiefen und Anteil „kein Vorschlag“; als grobe Messlatte sollte keine Tiefe mehr den Großteil der Vorschläge stellen.
   - Gegenlesen derselben Beispielmodule: „Beschaffungsmanagement“ (erwartet: bleibt bei Tiefe 3), „Physik 1“ und „Kolloquium“ (höchstens Tiefe 2), „Gewerblicher Rechtsschutz“ (Tiefe 2), „Kurzfilm- und Contentproduktion“, „Social Influence“, „Wirtschaftskriminalität“ (kein Vorschlag oder Tiefe 1). Diese Erwartungen sind eine Lesart der neuen Regeln, kein Messergebnis.
   - Doppelte menschliche Kodierung von 30–40 Vorschlägen auf ihre Passung.
   - Entscheidungsregel: Überwiegt Tiefe 3 weiterhin, wird das Feld `passung` (Abschnitt 2.3) eingeführt.

---

## 7 Versionsverlauf (Kurzfassung)

| Version | Wesentliche Änderungen |
|---|---|
| SDG v0.2 / CE v0.3 | Ausgangsstand. CE v0.3 mit neuem Anknüpfungsschema (Eingriffstiefe 1–3, `ziel_bezug`) und Feldreihenfolge als Argumentationskette |
| v0.3 (SDG) | SDG an das CE-Schema angeglichen. Abgrenzungsregeln für SDG 7, 8 und 9 ergänzt, SDG 4 erweitert, Stufe 5 als fachübergreifend definiert |
| v0.4 | Regeln verweisen nur noch auf vorangehende Felder. `begruendung` als Entscheidungsweg. Regel zu pauschalen Qualifikationszielen. Themenoffene Module anhand verbindlicher Vorgaben bewertet. Eingriffstiefe 4 eingeführt, Tabelle für `ziel_bezug`. `liste` → `ziele` |
| v0.5 | „Kompetenzfelder“ statt „Themenfelder“ (SDG). CE-Felder entlang der Wertschöpfungskette neu gegliedert |
| v0.6 | Ausführliche Erklärungen der Systematik. Verworfen, da für das Modell ohne Mehrwert; die Inhalte stehen in diesem Dokument |
| v0.7 | Prompts verschlankt, Begründungen hierher ausgelagert. `ce.handlungsfelder`, `ee_industrie`, `fachgebiete`. Code `0` bei Feldlisten entfernt, Konsistenzregeln „Felder leer ⇔ `bezug` ≤ 1“. Regel gegen Doppelzählung (SDG), Abgrenzung der Felder 8–10 (CE), Warnsatz zu Ankerbeispielen, einheitlicher Begriff „kerntragende Qualifikationsziele“ |
| v0.8 | Voraussetzungen je Eingriffstiefe (Tiefe 3 nur bei Auswahl-, Gestaltungs-, Planungs- oder Bewertungskompetenz mit fachlich etabliertem Kriterium), Wahlregel „höchste erfüllte Tiefe, im Zweifel niedriger“, „kein Vorschlag“ als reguläres Ergebnis, fachlicher Grund im Vorschlag, Rolle und Zweck neutral, Voraussetzung für Tiefe 2/3 bei themenoffenen Modulen, zwei Ankerbeispiele je Prompt. Ausgabeformat unverändert |

---

## Literatur

- Biggs, J. (1996): Enhancing teaching through constructive alignment. *Higher Education*, 32, 347–364.
- Jaroslawicz, D. et al. (2025): How Many Instructions Can LLMs Follow at Once? arXiv:2507.11538.
- Potting, J. et al. (2017): Circular Economy: Measuring innovation in the product chain. PBL Netherlands Environmental Assessment Agency.
