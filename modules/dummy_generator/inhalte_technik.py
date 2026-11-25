"""
Modultexte (fiktiv) für die technischen Dummy-Studiengänge:
Elektrotechnik B.Eng., Nachhaltige Elektrotechnik B.Eng., Mechatronik B.Eng.

Alle Texte sind für die Dummy-Daten neu formuliert. Geteilte Module stehen genau einmal
in diesem Dictionary und sind dadurch in allen Modulhandbüchern byte-identisch.
"""


def b(*zeilen):
    """Aufzählung im HISinOne-Stil: eine Zeile je Punkt, Aufzählungszeichen '•'."""
    return "\n".join("• " + z for z in zeilen)


# Personen (Fantasienamen)
P = {
    "musterfrau": {"full_name": "Erika Musterfrau", "title": "Prof. Dr."},
    "mustermann": {"full_name": "Max Mustermann", "title": "Prof. Dr. rer. nat."},
    "kupfer":     {"full_name": "Karl Kupfer", "title": "Prof. Dr.-Ing."},
    "silizium":   {"full_name": "Silke Silizium", "title": "Prof. Dr.-Ing."},
    "gallium":    {"full_name": "Gesa Gallium", "title": "Prof. Dr.-Ing."},
    "zinn":       {"full_name": "Zora Zinn", "title": "Prof. Dr.-Ing."},
    "lithium":    {"full_name": "Leo Lithium", "title": "Prof. Dr.-Ing."},
    "kobalt":     {"full_name": "Cora Kobalt", "title": "Prof. Dr.-Ing."},
    "tantal":     {"full_name": "Till Tantal", "title": "Prof. Dr.-Ing."},
    "indium":     {"full_name": "Ina Indium", "title": "Prof. Dr."},
    "byte":       {"full_name": "Bernd Byte", "title": "Prof. Dr."},
    "neodym":     {"full_name": "Nils Neodym", "title": "Dipl.-Ing."},
    "rhodium":    {"full_name": "Rita Rhodium", "title": "Ass. jur."},
    "biber":      {"full_name": "Bruno Biber", "title": "Prof. Dr.-Ing."},
    "dachs":      {"full_name": "Dana Dachs", "title": "Prof. Dr.-Ing."},
    "fuchs":      {"full_name": "Felix Fuchs", "title": "Prof. Dr.-Ing."},
    "hamster":    {"full_name": "Hilde Hamster", "title": "Prof. Dr.-Ing."},
    "pa_et":      {"full_name": "Vorsitz des Prüfungsausschusses Elektrotechnik", "title": None},
    "pa_mb":      {"full_name": "Vorsitz des Prüfungsausschusses Maschinenbau und Mechatronik", "title": None},
    "alle_et":    {"full_name": "alle Lehrenden des Fachbereichs Elektrotechnik und Informationstechnik", "title": None},
    "alle_mb":    {"full_name": "alle Lehrenden des Fachbereichs Maschinenbau und Mechatronik", "title": None},
}

# ----------------------------------------------------------------------------------------------
# Felder je Modul:
#   titel, nr, ects, inh (inhalte), qz (qualifikationsziele), mv (Modulverantwortung), le (Lehrende),
#   lf (Lehrformen), pf (Prüfungsform), vor (Voraussetzungen), lit (Literatur),
#   sdg (Selbstauskunft "nachhaltigkeit", optional), notiz (interne Bemerkung, optional),
#   sprache, max_tn
# ----------------------------------------------------------------------------------------------

M = {}

# ============================== A: geteilt von allen drei Bachelorstudiengängen ==============================

M["mathe1"] = dict(
    titel="Mathematik 1", nr="EL1010", ects=5, mv="musterfrau", le=["musterfrau"],
    lf="Vorlesung 3 SWS, Übung 2 SWS", pf="Klausur (120 Minuten)", vor="keine",
    inh=b("Mengen, Aussagen und Beweistechniken, vollständige Induktion",
          "Komplexe Zahlen: algebraische und exponentielle Darstellung, Rechenregeln, Zeigerdarstellung sinusförmiger Größen",
          "Vektorrechnung in Ebene und Raum, Skalar- und Vektorprodukt, Geraden und Ebenen",
          "Matrizen und Determinanten, lineare Gleichungssysteme, Gauß-Algorithmus",
          "Funktionen einer Veränderlichen: Grenzwert, Stetigkeit, elementare Funktionen",
          "Differentialrechnung: Ableitungsregeln, Extremwerte, Newton-Verfahren"),
    qz="Die Studierenden beherrschen die mathematischen Grundbegriffe und Rechentechniken, die in den "
       "ingenieurwissenschaftlichen Modulen des Studiums vorausgesetzt werden. Sie rechnen sicher mit komplexen "
       "Zahlen und Vektoren, lösen lineare Gleichungssysteme und untersuchen Funktionen einer Veränderlichen mit "
       "den Methoden der Differentialrechnung. Sie übersetzen einfache technische Fragestellungen in mathematische "
       "Modelle und prüfen ihre Ergebnisse auf Plausibilität.",
    lit=["Papula, L.: Mathematik für Ingenieure und Naturwissenschaftler, Band 1. Springer Vieweg."],
    sprache="Deutsch", max_tn=120,
)

M["mathe2"] = dict(
    titel="Mathematik 2", nr="EL1020", ects=5, mv="musterfrau", le=["musterfrau"],
    lf="Vorlesung 3 SWS, Übung 2 SWS", pf="Klausur (120 Minuten)", vor="Inhaltlich: Mathematik 1",
    inh=b("Integralrechnung: bestimmtes und unbestimmtes Integral, Integrationsmethoden, uneigentliche Integrale",
          "Anwendungen: Mittel- und Effektivwerte periodischer Signale, Flächen und Volumina",
          "Potenz- und Taylorreihen, Fourier-Reihen",
          "Gewöhnliche Differentialgleichungen erster und zweiter Ordnung, lineare Differentialgleichungen mit konstanten Koeffizienten",
          "Laplace-Transformation und Lösung von Anfangswertproblemen",
          "Funktionen mehrerer Veränderlicher: partielle Ableitungen, totales Differential, Fehlerfortpflanzung"),
    qz="Die Studierenden wenden die Integralrechnung auf technische Problemstellungen an und lösen gewöhnliche "
       "Differentialgleichungen, wie sie bei der Beschreibung dynamischer Systeme auftreten, analytisch und mit Hilfe "
       "der Laplace-Transformation. Sie stellen periodische Vorgänge durch Fourier-Reihen dar und schätzen die "
       "Auswirkung von Messabweichungen mit dem totalen Differential ab.",
    lit=["Papula, L.: Mathematik für Ingenieure und Naturwissenschaftler, Band 2. Springer Vieweg."],
    sprache="Deutsch", max_tn=120,
)

M["get1"] = dict(
    titel="Grundlagen der Elektrotechnik 1", nr="EL1030", ects=7.5, mv="kupfer", le=["kupfer", "neodym"],
    lf="Vorlesung 3 SWS, Übung 2 SWS, Praktikum 1 SWS",
    pf="Klausur (120 Minuten); Prüfungsvorleistung: Testat im Praktikum", vor="keine",
    inh=b("Elektrische Ladung, Strom, Spannung, Potenzial und Energie",
          "Ohmsches Gesetz, Widerstand und Leitwert, Temperaturabhängigkeit",
          "Kirchhoffsche Gesetze, Reihen- und Parallelschaltung, Spannungs- und Stromteiler",
          "Ersatzspannungs- und Ersatzstromquelle, Leistungsanpassung, Wirkungsgrad",
          "Systematische Netzwerkanalyse: Maschenstrom- und Knotenpotenzialverfahren, Überlagerungssatz",
          "Elektrostatisches Feld, Kapazität, Kondensator, Lade- und Entladevorgänge",
          "Laborversuche: Umgang mit Labornetzgerät und Multimeter, Messungen an Gleichstromnetzwerken"),
    qz="Die Studierenden kennen die grundlegenden elektrischen Größen und ihre Zusammenhänge. Sie berechnen lineare "
       "Gleichstromnetzwerke mit systematischen Verfahren, stellen Leistungsbilanzen auf und beschreiben das Verhalten "
       "von Kondensatoren in einfachen Schaltungen. Im Labor bauen sie Schaltungen sicher auf und überprüfen "
       "berechnete Werte messtechnisch.",
    lit=["Hagmann, G.: Grundlagen der Elektrotechnik. AULA-Verlag."],
    sprache="Deutsch", max_tn=120,
)

M["get2"] = dict(
    titel="Grundlagen der Elektrotechnik 2", nr="EL1040", ects=7.5, mv="kupfer", le=["kupfer", "neodym"],
    lf="Vorlesung 3 SWS, Übung 2 SWS, Praktikum 1 SWS",
    pf="Klausur (120 Minuten); Prüfungsvorleistung: Testat im Praktikum",
    vor="Inhaltlich: Grundlagen der Elektrotechnik 1",
    inh=b("Magnetisches Feld, Durchflutungsgesetz, magnetischer Kreis",
          "Induktionsgesetz, Selbst- und Gegeninduktivität, Spule, Prinzip des Transformators",
          "Sinusförmige Wechselgrößen, komplexe Wechselstromrechnung, Zeigerdiagramme",
          "Wirk-, Blind- und Scheinleistung, Blindleistungskompensation",
          "Frequenzabhängige Netzwerke: Tief- und Hochpass, Resonanzkreise, Bode-Diagramm",
          "Dreiphasensysteme: Stern- und Dreieckschaltung, Leistung im Drehstromsystem",
          "Laborversuche zu Wechselstromschaltungen und Messungen mit dem Oszilloskop"),
    qz="Die Studierenden beschreiben magnetische Felder und Induktionsvorgänge und wenden diese Kenntnisse auf Spulen "
       "und Transformatoren an. Sie berechnen Wechselstromnetzwerke mit komplexen Größen, stellen Ergebnisse in "
       "Zeiger- und Bode-Diagrammen dar und bestimmen Leistungsgrößen in Ein- und Dreiphasensystemen. Sie führen "
       "Messungen an Wechselstromschaltungen durch und interpretieren die Messergebnisse.",
    lit=["Hagmann, G.: Grundlagen der Elektrotechnik. AULA-Verlag."],
    sprache="Deutsch", max_tn=120,
)

M["physik"] = dict(
    titel="Physik", nr="EL1050", ects=5, mv="mustermann", le=["mustermann"],
    lf="Vorlesung 3 SWS, Übung 1 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh=b("Mechanik des Massenpunktes: Bewegungsgleichungen, Energie- und Impulssatz",
          "Mechanische Schwingungen und Wellen, Resonanz und Dämpfung",
          "Grundlagen der Thermodynamik: Temperatur, Wärme, Hauptsätze, Wärmetransport",
          "Geometrische Optik und Wellenoptik: Brechung, Interferenz, Beugung",
          "Atom- und Festkörperphysik: Atommodelle, Energiebänder, Leiter, Halbleiter und Isolatoren"),
    qz="Die Studierenden erklären grundlegende physikalische Phänomene aus Mechanik, Schwingungslehre, Thermodynamik "
       "und Optik und lösen dazu quantitative Aufgaben. Sie verstehen das Bändermodell als Grundlage für die "
       "elektrischen Eigenschaften von Festkörpern und übertragen physikalische Modelle auf einfache technische Systeme.",
    lit=["Tipler, P. A.; Mosca, G.: Physik für Studierende der Naturwissenschaften und Technik. Springer Spektrum."],
    sprache="Deutsch", max_tn=150,
)

M["programmieren"] = dict(
    titel="Grundlagen der Programmierung", nr="EL1060", ects=5, mv="byte", le=["byte"],
    lf="Vorlesung 2 SWS, Rechnerübung 2 SWS", pf="Klausur am Rechner (90 Minuten)", vor="keine",
    inh=b("Aufbau von Rechnersystemen, Zahlendarstellung, Compiler und Entwicklungsumgebung",
          "Programmiersprache C: Datentypen, Operatoren, Kontrollstrukturen, Funktionen",
          "Felder, Zeichenketten, Zeiger und Strukturen, dynamische Speicherverwaltung",
          "Dateiein- und -ausgabe, modulare Programmierung",
          "Einfache Algorithmen zum Suchen und Sortieren und ihre Laufzeit",
          "Debugging, Testen und Versionsverwaltung mit Git"),
    qz="Die Studierenden entwerfen strukturierte C-Programme für überschaubare technische Aufgabenstellungen, setzen "
       "Zeiger und zusammengesetzte Datentypen korrekt ein und finden Fehler systematisch mit dem Debugger. Sie "
       "dokumentieren ihren Code nachvollziehbar und verwalten ihn mit einem Versionsverwaltungssystem.",
    lit=["Kernighan, B. W.; Ritchie, D. M.: The C Programming Language. Prentice Hall."],
    sprache="Deutsch", max_tn=60,
)

M["wiss_arbeiten"] = dict(
    titel="Wissenschaftliches Arbeiten und Präsentieren", nr="EL1070", ects=2.5, mv="mustermann", le=["mustermann"],
    lf="Seminar 2 SWS", pf="Hausarbeit (technischer Kurzbericht) und Kurzvortrag", vor="keine",
    inh=b("Grundsätze guter wissenschaftlicher Praxis",
          "Literaturrecherche in Bibliothekskatalogen, Fachdatenbanken und Normensammlungen",
          "Zitieren und Belegen, Literaturverwaltung",
          "Aufbau und Sprache technischer Berichte, Gestaltung von Abbildungen und Tabellen",
          "Verantwortungsvoller und transparenter Umgang mit KI-gestützten Schreib- und Recherchewerkzeugen",
          "Präsentationstechnik und Feedback"),
    qz="Die Studierenden recherchieren Fachliteratur zielgerichtet, bewerten Quellen kritisch und belegen sie korrekt. "
       "Sie verfassen strukturierte technische Berichte, setzen KI-Werkzeuge transparent und regelkonform ein und "
       "präsentieren Arbeitsergebnisse adressatengerecht.",
    lit=["Kornmeier, M.: Wissenschaftlich schreiben leicht gemacht. Haupt (UTB)."],
    sprache="Deutsch", max_tn=30,
)

M["bauelemente"] = dict(
    titel="Elektronische Bauelemente", nr="EL2010", ects=5, mv="gallium", le=["gallium", "neodym"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Praktikum 1 SWS",
    pf="Klausur (90 Minuten); Prüfungsvorleistung: Testat im Praktikum",
    vor="Inhaltlich: Grundlagen der Elektrotechnik 1",
    inh=b("Halbleiterphysikalische Grundlagen, pn-Übergang",
          "Dioden: Kennlinien, Gleichrichterschaltungen, Z-Dioden, Leuchtdioden",
          "Bipolartransistor: Kennlinienfelder, Arbeitspunkteinstellung, Verstärker- und Schalterbetrieb",
          "Feldeffekttransistoren (MOSFET): Funktionsweise, Kennlinien, Schaltanwendungen",
          "Operationsverstärker als ideales Bauelement: Grundschaltungen",
          "Passive Bauelemente in der Praxis: Bauformen, Toleranzen, Datenblattangaben",
          "Schaltungssimulation mit SPICE"),
    qz="Die Studierenden erklären Aufbau und Funktion der wichtigsten Halbleiterbauelemente und dimensionieren einfache "
       "Schaltungen mit Dioden, Transistoren und Operationsverstärkern. Sie entnehmen Datenblättern die für die "
       "Auslegung relevanten Kenngrößen und überprüfen ihre Entwürfe durch Simulation.",
    lit=["Tietze, U.; Schenk, Ch.; Gamm, E.: Halbleiter-Schaltungstechnik. Springer Vieweg."],
    sprache="Deutsch", max_tn=90,
)

M["messtechnik"] = dict(
    titel="Messtechnik", nr="EL2020", ects=5, mv="zinn", le=["zinn", "neodym"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Praktikum 1 SWS",
    pf="Klausur (90 Minuten); Prüfungsvorleistung: Messprotokolle", vor="Inhaltlich: Grundlagen der Elektrotechnik 2",
    inh=b("Grundbegriffe: Messgröße, Messabweichung, Messunsicherheit nach GUM",
          "Messung von Strom, Spannung, Widerstand, Leistung und Impedanz",
          "Messbrücken und Messverstärker",
          "Digitale Messtechnik: Abtastung, Analog-Digital-Umsetzung, Quantisierung",
          "Oszilloskop und rechnergestützte Messdatenerfassung",
          "Statistische Auswertung von Messreihen",
          "Laborpraktikum mit Messprotokollen"),
    qz="Die Studierenden wählen geeignete Messverfahren und Messgeräte für elektrische Größen aus, führen Messungen "
       "fachgerecht durch und geben Messergebnisse mit Messunsicherheit an. Sie bewerten den Einfluss von Messgeräten "
       "auf die Messschaltung und werten Messreihen statistisch aus.",
    lit=["Lerch, R.: Elektrische Messtechnik. Springer Vieweg."],
    sprache="Deutsch", max_tn=90,
)

M["regelungstechnik"] = dict(
    titel="Regelungstechnik", nr="EL3010", ects=5, mv="zinn", le=["zinn"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Praktikum 1 SWS",
    pf="Klausur (90 Minuten); Prüfungsvorleistung: Testat im Praktikum", vor="Inhaltlich: Mathematik 2",
    inh=b("Steuerung und Regelung, Wirkungsplan",
          "Modellbildung linearer zeitinvarianter Systeme, Linearisierung",
          "Übertragungsfunktion, Frequenzgang, Bode- und Ortskurvendarstellung",
          "Stabilität: Hurwitz- und Nyquist-Kriterium",
          "Standardregler (P, PI, PID), Reglerentwurf und Einstellregeln",
          "Simulation von Regelkreisen mit MATLAB/Simulink",
          "Laborversuche an realen Regelstrecken"),
    qz="Die Studierenden modellieren einfache dynamische Systeme, analysieren deren Verhalten im Zeit- und "
       "Frequenzbereich und beurteilen die Stabilität von Regelkreisen. Sie entwerfen und parametrieren "
       "Standardregler für vorgegebene Anforderungen und überprüfen den Entwurf in Simulation und Laborversuch.",
    lit=["Lunze, J.: Regelungstechnik 1. Springer Vieweg."],
    sprache="Deutsch", max_tn=90,
)

# ============================== B: geteilt von Elektrotechnik und Nachhaltiger Elektrotechnik ==============================

M["digitaltechnik"] = dict(
    titel="Digitaltechnik", nr="EL2030", ects=5, mv="silizium", le=["silizium"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Praktikum 1 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh=b("Zahlensysteme und Codes",
          "Boolesche Algebra, Normalformen, Minimierung mit KV-Diagrammen",
          "Kombinatorische Schaltungen: Multiplexer, Decoder, Addierer",
          "Sequentielle Schaltungen: Flipflops, Register, Zähler, endliche Automaten",
          "Hardwarebeschreibung mit VHDL und Synthese auf FPGA",
          "Logikfamilien und elektrische Eigenschaften digitaler Schaltungen"),
    qz="Die Studierenden entwerfen kombinatorische und sequentielle Schaltungen systematisch, minimieren logische "
       "Funktionen und beschreiben digitale Schaltungen in VHDL. Sie implementieren einfache Steuerwerke auf einem "
       "FPGA und prüfen deren Funktion im Labor.",
    lit=["Fricke, K.: Digitaltechnik. Springer Vieweg."],
    sprache="Deutsch", max_tn=90,
)

M["analog"] = dict(
    titel="Analoge Schaltungstechnik", nr="EL2040", ects=5, mv="gallium", le=["gallium", "neodym"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Praktikum 1 SWS",
    pf="Klausur (90 Minuten); Prüfungsvorleistung: Testat im Praktikum", vor="Inhaltlich: Elektronische Bauelemente",
    inh=b("Transistorverstärker: Grundschaltungen, Kleinsignalersatzschaltbild, Frequenzgang",
          "Differenzverstärker und Stromspiegel",
          "Realer Operationsverstärker: Offset, Bandbreite, Slew-Rate, Stabilität und Frequenzkompensation",
          "Aktive Filter und Oszillatoren",
          "Lineare Spannungsregler und Referenzspannungsquellen",
          "Rauschen in elektronischen Schaltungen",
          "Laborpraktikum: Aufbau und Vermessung von Verstärker- und Filterschaltungen"),
    qz="Die Studierenden analysieren und dimensionieren analoge Verstärker-, Filter- und Versorgungsschaltungen unter "
       "Berücksichtigung realer Bauelementeeigenschaften. Sie beurteilen Stabilität und Rauschverhalten und "
       "verifizieren ihre Entwürfe durch Simulation und Messung.",
    lit=["Tietze, U.; Schenk, Ch.; Gamm, E.: Halbleiter-Schaltungstechnik. Springer Vieweg."],
    sprache="Deutsch", max_tn=60,
)

M["mikrocontroller"] = dict(
    titel="Mikrocontrollertechnik", nr="EL2050", ects=5, mv="silizium", le=["silizium", "byte"],
    lf="Vorlesung 2 SWS, Praktikum 2 SWS", pf="Projektarbeit mit Abschlusspräsentation",
    vor="Inhaltlich: Grundlagen der Programmierung, Digitaltechnik",
    inh=b("Aufbau von Mikrocontrollern am Beispiel einer ARM-Cortex-M-Architektur",
          "Speicherorganisation, Takt- und Resetsystem",
          "Peripherie: GPIO, Timer, PWM, ADC, UART, SPI, I²C",
          "Interrupt-Verarbeitung und Ereignissteuerung",
          "Hardwarenahe Programmierung in C, Registerzugriffe und Treiberbibliotheken",
          "Stromsparmodi und Energiebedarf batteriebetriebener Systeme",
          "Projekt: Entwicklung einer Mess- und Steueranwendung auf einem Evaluationsboard"),
    qz="Die Studierenden programmieren Mikrocontroller hardwarenah, binden Peripheriekomponenten an und realisieren "
       "ereignisgesteuerte Anwendungen. Sie setzen Stromsparmodi gezielt ein und dokumentieren ihr Projekt "
       "nachvollziehbar.",
    lit=["Wüst, K.: Mikroprozessortechnik. Vieweg+Teubner."],
    sprache="Deutsch", max_tn=40,
)

M["leistungselektronik"] = dict(
    titel="Leistungselektronik", nr="EL3020", ects=5, mv="lithium", le=["lithium"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Praktikum 1 SWS", pf="Klausur (90 Minuten)",
    vor="Inhaltlich: Analoge Schaltungstechnik",
    inh=b("Leistungshalbleiter: Dioden, MOSFET, IGBT, Bauelemente aus SiC und GaN",
          "Netzgeführte Gleichrichter",
          "Gleichstromsteller: Tiefsetz-, Hochsetz- und Sperrwandler",
          "Wechselrichter und Pulsweitenmodulation",
          "Verlustmechanismen, Wirkungsgradoptimierung und Entwärmung",
          "Ansteuerung, Schutz und EMV-gerechter Aufbau",
          "Anwendungen: Netzteile, Photovoltaik-Wechselrichter, Ladegeräte"),
    qz="Die Studierenden erklären Funktion und Betriebsverhalten grundlegender Stromrichterschaltungen, dimensionieren "
       "Leistungsteil und Kühlung und berechnen Verluste und Wirkungsgrad. Sie wählen Leistungshalbleiter "
       "anwendungsgerecht aus und berücksichtigen dabei EMV- und Sicherheitsaspekte.",
    lit=["Specovius, J.: Grundkurs Leistungselektronik. Springer Vieweg."],
    sdg="Das Modul trägt zu SDG 7 (Bezahlbare und saubere Energie) bei.",
    sprache="Deutsch", max_tn=60,
)

M["praxis_et"] = dict(
    titel="Praxisphase", nr="EL4010", ects=15, mv="pa_et", le=["alle_et"],
    lf="Betriebliche Tätigkeit (mindestens 12 Wochen), Praxisseminar 1 SWS",
    pf="Praxisbericht und Präsentation im Praxisseminar (unbenotet)",
    vor="Formal: mindestens 120 ECTS aus den Semestern 1 bis 5",
    inh="Mitarbeit an ingenieurmäßigen Aufgaben in einem Unternehmen oder einer Forschungseinrichtung der "
        "Elektrotechnik über mindestens zwölf Wochen. Die Aufgabenstellung wird zwischen Studierenden, Betrieb und "
        "betreuender Lehrperson abgestimmt. Begleitend findet ein Praxisseminar mit Erfahrungsaustausch statt; die "
        "Praxisphase schließt mit einem Bericht ab.",
    qz="Die Studierenden wenden die im Studium erworbenen Kenntnisse in der beruflichen Praxis an, arbeiten sich in "
       "betriebliche Abläufe ein und bearbeiten eine fachliche Aufgabe weitgehend selbstständig. Sie reflektieren "
       "ihre Tätigkeit in einem schriftlichen Bericht.",
    lit=[], sprache="Deutsch", max_tn=None,
)

M["kolloquium_et"] = dict(
    titel="Kolloquium", nr="60", ects=3, mv="pa_et", le=["alle_et"],
    lf="Mündliche Prüfung", pf="Mündliche Prüfung (30–45 Minuten)",
    vor="Formal: bestandene Bachelorarbeit",
    inh="Vortrag über die Ergebnisse der Bachelorarbeit (etwa 20 Minuten) mit anschließender Diskussion; Einordnung "
        "der Arbeit in den fachlichen Kontext.",
    qz="Die Studierenden stellen die Ergebnisse ihrer Bachelorarbeit fachgerecht dar, verteidigen ihre methodischen "
       "Entscheidungen und beantworten Fragen zu fachlichen Grundlagen und angrenzenden Gebieten.",
    lit=[], sprache="Deutsch", max_tn=None,
)

M["leiterplatte"] = dict(
    titel="Leiterplattenentwurf", nr="EL3030", ects=5, mv="tantal", le=["tantal"],
    lf="Vorlesung 1 SWS, Rechnerpraktikum 3 SWS", pf="Projektarbeit (Layout einer Baugruppe) mit Kolloquium",
    vor="Inhaltlich: Analoge Schaltungstechnik",
    inh=b("EDA-Werkzeuge im Entwicklungsprozess elektronischer Baugruppen",
          "Schaltplanerfassung, Bauteilbibliotheken und Footprints",
          "Platzierung und Entflechtung, Lagenaufbau von Mehrlagenleiterplatten",
          "Signalintegrität, Stromversorgung und EMV-gerechtes Layout",
          "Fertigungsgerechter Entwurf: Entwurfsregeln, Nutzen, Bestückungsdaten",
          "Erzeugung und Prüfung von Fertigungsunterlagen"),
    qz="Die Studierenden setzen eine Schaltung mit einem EDA-Werkzeug in ein fertigungsgerechtes Leiterplattenlayout "
       "um. Sie berücksichtigen Anforderungen an Signalintegrität und elektromagnetische Verträglichkeit und erstellen "
       "vollständige Fertigungsunterlagen.",
    lit=["IPC-2221: Generic Standard on Printed Board Design."],
    sprache="Deutsch", max_tn=30,
)

# ============================== C: geteilt von Elektrotechnik und Mechatronik ==============================

M["antriebe"] = dict(
    titel="Elektrische Antriebe", nr="EL3040", ects=5, mv="kupfer", le=["kupfer"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Praktikum 1 SWS", pf="Klausur (90 Minuten)",
    vor="Inhaltlich: Grundlagen der Elektrotechnik 2",
    inh=b("Mechanische Grundlagen: Bewegungsgleichung, Lastkennlinien, Getriebe",
          "Gleichstrommaschine: Aufbau, Betriebsverhalten, Drehzahlstellung",
          "Drehfeldmaschinen: Asynchronmaschine und permanenterregte Synchronmaschine",
          "Frequenzumrichter und Grundlagen der feldorientierten Regelung",
          "Auswahl und Auslegung von Antriebssystemen",
          "Energieeffizienz von Antrieben: Wirkungsgradklassen, Teillastbetrieb, Rückspeisung von Bremsenergie"),
    qz="Die Studierenden beschreiben Aufbau und Betriebsverhalten der wichtigsten elektrischen Maschinen und legen "
       "Antriebssysteme einschließlich Umrichter anforderungsgerecht aus. Sie beurteilen Antriebslösungen hinsichtlich "
       "Dynamik, Kosten und Energiebedarf.",
    lit=["Schröder, D.: Elektrische Antriebe – Grundlagen. Springer Vieweg."],
    sprache="Deutsch", max_tn=80,
)

M["automatisierung"] = dict(
    titel="Automatisierungstechnik", nr="EL3050", ects=5, mv="zinn", le=["zinn", "neodym"],
    lf="Vorlesung 2 SWS, Praktikum 2 SWS", pf="Klausur (60 Minuten) und Praktikumsaufgabe",
    vor="keine",
    inh=b("Aufbau von Automatisierungssystemen, Automatisierungspyramide",
          "Speicherprogrammierbare Steuerungen nach IEC 61131-3: Programmiersprachen, Zyklusbetrieb",
          "Entwurf von Verknüpfungs- und Ablaufsteuerungen",
          "Industrielle Kommunikation: Feldbusse, Industrial Ethernet, OPC UA",
          "Bedienen und Beobachten, Prozessvisualisierung",
          "Grundbegriffe der funktionalen Sicherheit",
          "Laborpraktikum an Anlagenmodellen"),
    qz="Die Studierenden entwerfen und programmieren Steuerungen für automatisierte Anlagen, binden Sensoren und "
       "Aktoren über industrielle Kommunikationssysteme an und gestalten einfache Bedienoberflächen. Sie "
       "berücksichtigen grundlegende Anforderungen der funktionalen Sicherheit.",
    lit=["Wellenreuther, G.; Zastrow, D.: Automatisieren mit SPS. Springer Vieweg."],
    sprache="Deutsch", max_tn=40,
)

# ============================== Varianten: ähnliche, aber nicht gleiche Fassungen ==============================

_werkstoffe_inh = [
    "Atomaufbau, Bindungsarten und Kristallstrukturen",
    "Leiterwerkstoffe: Kupfer, Aluminium, Kontakt- und Widerstandswerkstoffe",
    "Halbleiterwerkstoffe: Silizium, Verbindungshalbleiter, Dotierung",
    "Isolierstoffe und Dielektrika: Polarisation, dielektrische Verluste, Durchschlag",
    "Magnetische Werkstoffe: weich- und hartmagnetische Werkstoffe, Ferrite",
    "Werkstoffe für Leiterplatten, Lote und Vergussmassen",
    "Werkstoffprüfung und anwendungsbezogene Werkstoffauswahl",
]
_werkstoffe_qz = ("Die Studierenden erklären den Zusammenhang zwischen atomarem Aufbau, Gefüge und den elektrischen, "
                  "magnetischen und thermischen Eigenschaften der Werkstoffe der Elektrotechnik. Sie wählen Werkstoffe "
                  "für typische Anwendungen in Bauelementen, Leitungen und Baugruppen anhand von Kennwerten aus und "
                  "begründen ihre Auswahl")

M["werkstoffe_et"] = dict(
    titel="Werkstoffe der Elektrotechnik", nr="EL1080", ects=5, mv="kobalt", le=["kobalt"],
    lf="Vorlesung 3 SWS, Übung 1 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh=b(*_werkstoffe_inh), qz=_werkstoffe_qz + ".",
    lit=["Ivers-Tiffée, E.; von Münch, W.: Werkstoffe der Elektrotechnik. Vieweg+Teubner."],
    notiz="Modul wird bei der Reakkreditierung als Nachhaltigkeitsmodul gemeldet.",
    sprache="Deutsch", max_tn=120,
)

M["werkstoffe_net"] = dict(
    titel="Werkstoffe der Elektrotechnik", nr="EL1081", ects=5, mv="kobalt", le=["kobalt"],
    lf="Vorlesung 3 SWS, Übung 1 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh=b(*_werkstoffe_inh,
          "Kritische Rohstoffe der Elektronik (z. B. Gallium, Tantal, Seltenerdmetalle): Versorgungsrisiken, "
          "Substitution und Rückgewinnung"),
    qz=_werkstoffe_qz + " auch im Hinblick auf Rohstoffkritikalität und Recyclingfähigkeit.",
    lit=["Ivers-Tiffée, E.; von Münch, W.: Werkstoffe der Elektrotechnik. Vieweg+Teubner.",
         "Verordnung (EU) 2024/1252 (Critical Raw Materials Act)."],
    sdg="SDG 12 (Nachhaltige/r Konsum und Produktion)",
    sprache="Deutsch", max_tn=60,
)

_fertigung_inh = [
    "Prozesskette der Baugruppenfertigung vom Layout bis zur Prüfung",
    "Leiterplattentechnologie: Basismaterialien, Mehrlagen- und HDI-Leiterplatten",
    "Bauformen elektronischer Bauelemente, SMD- und THT-Bestückung",
    "Lötverfahren: Reflow-, Wellen- und Selektivlöten, bleifreie Lote",
    "Qualitätssicherung: automatische optische Inspektion, Röntgeninspektion, In-Circuit-Test",
    "Fehlerbilder und Abnahmekriterien nach IPC-A-610",
    "ESD-Schutz in der Fertigung",
    "Laborpraktikum: Bestückung und Löten einer Baugruppe",
]
_fertigung_qz = ("Die Studierenden beschreiben die Prozessschritte der Elektronikfertigung, wählen geeignete Fertigungs- "
                 "und Lötverfahren aus und legen Prüfstrategien fest. Sie erkennen typische Fehlerbilder, ordnen ihnen "
                 "Ursachen zu und beurteilen Baugruppen anhand anerkannter Abnahmekriterien.")

M["fertigung_et"] = dict(
    titel="Elektronikfertigung und Aufbau- und Verbindungstechnik", nr="EL3060", ects=5, mv="tantal",
    le=["tantal", "neodym"], lf="Vorlesung 2 SWS, Praktikum 2 SWS",
    pf="Klausur (60 Minuten); Prüfungsvorleistung: Laborbaugruppe", vor="Inhaltlich: Elektronische Bauelemente",
    inh=b(*_fertigung_inh), qz=_fertigung_qz,
    lit=["IPC-A-610: Acceptability of Electronic Assemblies."],
    sprache="Deutsch", max_tn=24,
)

M["fertigung_net"] = dict(
    titel="Elektronikfertigung und Aufbau- und Verbindungstechnik", nr="EL3061", ects=5, mv="tantal",
    le=["tantal", "neodym"], lf="Vorlesung 2 SWS, Praktikum 2 SWS",
    pf="Klausur (60 Minuten); Prüfungsvorleistung: Laborbaugruppe", vor="Inhaltlich: Elektronische Bauelemente",
    inh=b(*_fertigung_inh[:7],
          "Rework und Reparatur bestückter Baugruppen: Entlöten, Bauteiltausch, Reparaturgrenzen",
          _fertigung_inh[7]),
    qz=_fertigung_qz + " Sie planen Rework-Prozesse und bewerten Verbindungstechniken hinsichtlich ihrer "
                       "Reparaturfreundlichkeit.",
    lit=["IPC-A-610: Acceptability of Electronic Assemblies.",
         "IPC-7711/7721: Rework, Modification and Repair of Electronic Assemblies."],
    sdg="SDG 12",
    sprache="Deutsch", max_tn=24,
)

_ba_inh = ("Selbstständige Bearbeitung einer praxis- oder forschungsbezogenen Aufgabenstellung aus der Elektrotechnik "
           "innerhalb einer Frist von zwölf Wochen. Die Arbeit umfasst die Einarbeitung in den Stand der Technik, die "
           "Entwicklung und Umsetzung eines Lösungskonzepts sowie die Dokumentation und kritische Diskussion der "
           "Ergebnisse.")
_ba_qz = ("Die Studierenden bearbeiten eine fachliche Fragestellung selbstständig mit wissenschaftlichen Methoden, "
          "planen ihr Vorgehen im vorgegebenen Zeitrahmen und stellen ihre Ergebnisse schriftlich nachvollziehbar dar.")

M["ba_et"] = dict(
    titel="Bachelorarbeit", nr="50", ects=12, mv="pa_et", le=["alle_et"],
    lf="Selbstständige Arbeit mit Betreuung", pf="Schriftliche Abschlussarbeit",
    vor="Formal: mindestens 165 ECTS und bestandene Praxisphase",
    inh=_ba_inh, qz=_ba_qz, lit=[], sprache="Deutsch oder Englisch", max_tn=None,
)

M["ba_net"] = dict(
    titel="Bachelorarbeit", nr="50", ects=12, mv="pa_et", le=["alle_et"],
    lf="Selbstständige Arbeit mit Betreuung", pf="Schriftliche Abschlussarbeit",
    vor="Formal: mindestens 165 ECTS und bestandene Praxisphase",
    inh=_ba_inh + " Verbindlich für alle Arbeiten ist ein Kapitel, in dem die entwickelte Lösung hinsichtlich ihrer "
                  "Reparatur- und Recyclingfähigkeit bewertet wird.",
    qz=_ba_qz + " Sie bewerten die Kreislauffähigkeit ihrer Lösung anhand nachvollziehbarer Kriterien.",
    lit=[], sdg="SDG 12", sprache="Deutsch oder Englisch", max_tn=None,
)

# ============================== nur Elektrotechnik (konventionell) ==============================

M["signale"] = dict(
    titel="Signale und Systeme", nr="EL2060", ects=5, mv="silizium", le=["silizium"],
    lf="Vorlesung 2 SWS, Übung 2 SWS", pf="Klausur (90 Minuten)", vor="Inhaltlich: Mathematik 2",
    inh=b("Klassifikation von Signalen und Systemen, Elementarsignale",
          "Lineare zeitinvariante Systeme: Impulsantwort und Faltung",
          "Fourier-Reihe und Fourier-Transformation, Spektren",
          "Laplace-Transformation und Übertragungsfunktion",
          "Abtastung, Abtasttheorem, Aliasing",
          "Zeitdiskrete Signale und Systeme, z-Transformation, digitale Filter (FIR, IIR)",
          "Rechnerübungen mit Python"),
    qz="Die Studierenden beschreiben Signale und lineare Systeme im Zeit- und Frequenzbereich, wenden die "
       "Integraltransformationen sicher an und analysieren zeitdiskrete Systeme. Sie entwerfen einfache digitale "
       "Filter und überprüfen sie in Rechnerübungen.",
    lit=["Werner, M.: Signale und Systeme. Vieweg+Teubner."],
    sprache="Deutsch", max_tn=90,
)

M["netze"] = dict(
    titel="Energieversorgungsnetze", nr="EL3070", ects=5, mv="lithium", le=["lithium"],
    lf="Vorlesung 3 SWS, Übung 1 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh="Aufbau und Betrieb elektrischer Energieversorgungsnetze; Netzberechnung; aktuelle Entwicklungen.",
    qz="Die Studierenden kennen die Grundlagen elektrischer Netze.",
    lit=[],
    sdg="Das Modul adressiert SDG 7 und SDG 13 (Energiewende, Klimaschutz).",
    notiz="Modulbeschreibung unvollständig, Überarbeitung bis zum nächsten Wintersemester zugesagt.",
    sprache="Deutsch", max_tn=60,
)

# ============================== nur Nachhaltige Elektrotechnik ==============================

M["ne_ce"] = dict(
    titel="Nachhaltige Entwicklung und Kreislaufwirtschaft", nr="EL1090", ects=5, mv="indium", le=["indium", "kobalt"],
    lf="Vorlesung 2 SWS, Seminar 2 SWS, Exkursion", pf="Portfolio (Kurzreferat, Exkursionsbericht, Klausur 45 Minuten)",
    vor="keine",
    inh=b("Leitbild nachhaltiger Entwicklung, planetare Grenzen, Agenda 2030 und die 17 Nachhaltigkeitsziele",
          "Lineares und zirkuläres Wirtschaften, Prinzipien der Kreislaufwirtschaft und R-Strategien",
          "Stoffströme der Elektro- und Elektronikindustrie von der Rohstoffgewinnung bis zum Altgerät",
          "Abfallhierarchie, Kreislaufwirtschaftsgesetz und EU-Aktionsplan für die Kreislaufwirtschaft im Überblick",
          "Zirkuläre Geschäftsmodelle: Produkt-als-Dienstleistung, Leasing, Sharing, Rücknahmesysteme",
          "Suffizienz, Nutzungsverhalten und Rebound-Effekte",
          "Exkursion zu einem Betrieb für die Aufbereitung von Elektroaltgeräten"),
    qz="Die Studierenden erläutern die Prinzipien nachhaltiger Entwicklung und der Kreislaufwirtschaft, unterscheiden "
       "die R-Strategien und ordnen ihnen Maßnahmen für elektrotechnische Produkte zu. Sie beschreiben die "
       "Stoffströme der Branche, erkennen Zielkonflikte, etwa zwischen Energieeffizienz und Reparierbarkeit, und "
       "beurteilen zirkuläre Geschäftsmodelle in ihren Grundzügen.",
    lit=["Potting, J.; Hekkert, M.; Worrell, E.; Hanemaaijer, A. (2017): Circular Economy: Measuring Innovation "
         "in the Product Chain. PBL Netherlands Environmental Assessment Agency.",
         "Kirchherr, J.; Reike, D.; Hekkert, M. (2017): Conceptualizing the circular economy: An analysis of 114 "
         "definitions. Resources, Conservation and Recycling 127, 221–232."],
    sdg="Das Modul legt die Grundlagen für alle weiteren Module mit Nachhaltigkeitsbezug im Studiengang und adressiert "
        "insbesondere SDG 12 (Nachhaltige/r Konsum und Produktion), SDG 13 (Maßnahmen zum Klimaschutz) und SDG 9 "
        "(Industrie, Innovation und Infrastruktur).",
    sprache="Deutsch", max_tn=60,
)

M["lca"] = dict(
    titel="Ökobilanzierung elektronischer Produkte", nr="EL2070", ects=5, mv="indium", le=["indium"],
    lf="Vorlesung 2 SWS, Rechnerübung 2 SWS", pf="Projektbericht (Ökobilanz) mit Präsentation",
    vor="Inhaltlich: Nachhaltige Entwicklung und Kreislaufwirtschaft",
    inh=b("Methodik der Ökobilanz nach DIN EN ISO 14040/14044: Ziel und Untersuchungsrahmen, Sachbilanz, "
          "Wirkungsabschätzung, Auswertung",
          "Systemgrenzen, funktionelle Einheit und Allokation am Beispiel elektronischer Geräte",
          "Wirkungskategorien, insbesondere Treibhauspotenzial, Ressourcenverbrauch und Toxizität",
          "Datenquellen und Software für Ökobilanzen",
          "Bewertung von Kreislaufszenarien: Lebensdauerverlängerung, Reparatur, Wiederverwendung und Recycling im Vergleich",
          "Indikatoren für Zirkularität und Product Environmental Footprint",
          "Fallstudie in Kleingruppen: Ökobilanz eines Netzteils oder eines Smartphones"),
    qz="Die Studierenden erstellen vereinfachte Ökobilanzen für elektronische Produkte, identifizieren ökologische "
       "Schwerpunkte im Lebenszyklus und vergleichen Kreislaufszenarien quantitativ. Sie beurteilen die Aussagekraft "
       "von Ökobilanzergebnissen und kommunizieren Unsicherheiten und Grenzen der Methode.",
    lit=["Klöpffer, W.; Grahl, B.: Ökobilanz (LCA). Wiley-VCH.",
         "Hauschild, M.; Rosenbaum, R.; Olsen, S. (Hrsg.): Life Cycle Assessment – Theory and Practice. Springer."],
    sdg="SDG 12, SDG 13",
    sprache="Deutsch", max_tn=40,
)

M["ecodesign"] = dict(
    titel="Ecodesign und Design for Circularity", nr="EL3080", ects=5, mv="tantal", le=["tantal", "indium"],
    lf="Vorlesung 2 SWS, Projekt 2 SWS", pf="Projektarbeit (Redesign) mit Präsentation",
    vor="Inhaltlich: Ökobilanzierung elektronischer Produkte",
    inh=b("Ökodesign-Anforderungen der EU (Ökodesign-Verordnung für nachhaltige Produkte) im Überblick",
          "Gestaltungsprinzipien: Langlebigkeit, Modularität, Upgradefähigkeit, Reparierbarkeit, Demontage- und Recyclinggerechtheit",
          "Normen zur Bewertung der Materialeffizienz (Reihe EN 4555x) und Bewertung der Reparierbarkeit",
          "Werkstoffauswahl, Einsatz von Rezyklaten und Vermeidung problematischer Stoffe",
          "Energieeffizienz in Nutzungsphase und Bereitschaftsbetrieb",
          "Software-Updates und Ersatzteilverfügbarkeit als Faktoren der Nutzungsdauer",
          "Projekt: Analyse und Redesign eines elektronischen Kleingeräts"),
    qz="Die Studierenden gestalten elektronische Produkte nach den Prinzipien des zirkulären Designs, bewerten Entwürfe "
       "hinsichtlich Reparierbarkeit, Demontierbarkeit und Recyclingfähigkeit und leiten konkrete "
       "Verbesserungsmaßnahmen ab. Sie berücksichtigen regulatorische Anforderungen und Zielkonflikte zwischen "
       "Kosten, Funktion und Umweltwirkung.",
    lit=["Bakker, C.; den Hollander, M.; van Hinte, E.; Zijlstra, Y.: Products That Last. BIS Publishers.",
         "Verordnung (EU) 2024/1781 (Ökodesign-Verordnung für nachhaltige Produkte)."],
    sdg="SDG 12 und SDG 9",
    sprache="Deutsch", max_tn=30,
)

M["recycling"] = dict(
    titel="Recycling und Urban Mining von Elektroaltgeräten", nr="EL3090", ects=5, mv="kobalt", le=["kobalt"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Exkursion 1 SWS", pf="Klausur (90 Minuten)",
    vor="Inhaltlich: Werkstoffe der Elektrotechnik",
    inh=b("Mengen, Zusammensetzung und Wertstoffpotenzial von Elektro- und Elektronikaltgeräten",
          "Sammlung und Rücknahme: Sammelgruppen, Herstellerverantwortung, Erfassungsquoten",
          "Schadstoffentfrachtung und Demontage, manuell und automatisiert",
          "Mechanische Aufbereitung: Zerkleinerung, Magnet-, Wirbelstrom- und sensorgestützte Sortierung",
          "Metallurgische Rückgewinnung von Kupfer, Edel- und Sondermetallen aus Leiterplatten",
          "Recycling von Lithium-Ionen-Batterien",
          "Grenzen des Recyclings: Verdünnung, Verbundwerkstoffe, Downcycling",
          "Exkursion zu einer Erstbehandlungsanlage"),
    qz="Die Studierenden beschreiben die Verfahrenskette vom Altgerät bis zum Sekundärrohstoff und planen "
       "Aufbereitungsprozesse für ausgewählte Gerätegruppen. Sie bewerten Rückgewinnungsquoten und Recyclinghemmnisse "
       "und leiten daraus Anforderungen an die Produktgestaltung ab.",
    lit=["Martens, H.; Goldmann, D.: Recyclingtechnik. Springer Vieweg."],
    sdg="SDG 12 und SDG 15",
    sprache="Deutsch", max_tn=40,
)

M["reparatur"] = dict(
    titel="Instandhaltung, Reparatur und Refurbishment elektronischer Geräte", nr="EL3100", ects=5, mv="tantal",
    le=["tantal", "neodym"], lf="Vorlesung 2 SWS, Laborpraktikum 2 SWS",
    pf="Mündliche Prüfung (30 Minuten); Prüfungsvorleistung: Reparaturprotokolle",
    vor="Inhaltlich: Messtechnik, Analoge Schaltungstechnik",
    inh=b("Ausfallmechanismen elektronischer Baugruppen: Lötstellenermüdung, Alterung von Elektrolytkondensatoren, "
          "Feuchte, Elektromigration",
          "Zuverlässigkeitskenngrößen, Lebensdauerverteilungen und beschleunigte Alterungstests",
          "Systematische Fehlerdiagnose: Messverfahren, Thermografie, Boundary Scan",
          "Reparaturprozesse, Ersatzteilmanagement und Dokumentation",
          "Refurbishment und Remanufacturing: Prozessschritte, Prüfung, Qualitätsnachweis",
          "Weiterverwendung in neuer Funktion, z. B. Traktionsbatterien als stationäre Speicher",
          "Zustandsüberwachung und vorausschauende Instandhaltung",
          "Reparaturlabor: Diagnose und Instandsetzung defekter Geräte"),
    qz="Die Studierenden analysieren Ausfallursachen elektronischer Geräte, diagnostizieren Fehler systematisch und "
       "setzen defekte Baugruppen fachgerecht instand. Sie planen Aufbereitungsprozesse einschließlich Prüfung und "
       "beurteilen, ob Reparatur, Aufbereitung oder Weiterverwendung in neuer Funktion technisch und wirtschaftlich "
       "sinnvoll ist.",
    lit=["Birolini, A.: Reliability Engineering. Springer.",
         "IPC-7711/7721: Rework, Modification and Repair of Electronic Assemblies."],
    sdg="SDG 12",
    sprache="Deutsch", max_tn=20,
)

M["recht_dpp"] = dict(
    titel="Produktrecht und digitaler Produktpass", nr="EL3110", ects=5, mv="rhodium", le=["rhodium", "byte"],
    lf="Vorlesung 2 SWS, Übung 2 SWS", pf="Klausur (60 Minuten) und Fallübung",
    vor="keine",
    inh=b("Herstellerverantwortung nach ElektroG und WEEE-Richtlinie",
          "Stoffbeschränkungen nach RoHS und REACH",
          "EU-Batterieverordnung: Sorgfaltspflichten, Rezyklatanteile, Batteriepass",
          "Ökodesign-Verordnung und digitaler Produktpass: Datenanforderungen, Identifikatoren, Zugriffsrechte",
          "Recht auf Reparatur und Informationspflichten der Hersteller",
          "Kritische Rohstoffe und Sorgfaltspflichten in Lieferketten, Konfliktmineralien",
          "Konformitätsbewertung und CE-Kennzeichnung",
          "Fallübung: Konzeption eines Produktpasses für eine elektronische Baugruppe"),
    qz="Die Studierenden identifizieren die für ein elektrotechnisches Produkt geltenden umwelt- und produktrechtlichen "
       "Anforderungen, prüfen deren Einhaltung und leiten daraus Vorgaben für Entwicklung, Dokumentation und "
       "Lieferkette ab. Sie konzipieren die Datengrundlage eines digitalen Produktpasses.",
    lit=["Richtlinie 2012/19/EU (WEEE).", "Verordnung (EU) 2023/1542 (Batterieverordnung).",
         "Richtlinie (EU) 2024/1799 (Recht auf Reparatur)."],
    sdg="SDG 12, SDG 16",
    sprache="Deutsch", max_tn=60,
)

M["projekt_ce"] = dict(
    titel="Projekt Circular Electronics", nr="EL4020", ects=10, mv="indium", le=["indium", "tantal", "kobalt"],
    lf="Projekt 6 SWS", pf="Projektbericht und öffentliche Abschlusspräsentation",
    vor="Inhaltlich: Ecodesign und Design for Circularity",
    inh="Interdisziplinäres Teamprojekt zu wechselnden Aufgabenstellungen aus Unternehmen und Forschung. Verbindlich "
        "für alle Projekte sind: (1) eine Lebenszyklusanalyse des betrachteten Produkts oder Systems, (2) die "
        "Ausarbeitung und prototypische Umsetzung mindestens einer Maßnahme zur Lebensdauerverlängerung, Reparatur, "
        "Aufbereitung oder zum Recycling, (3) eine vergleichende Bewertung der Lösung mit einer vereinfachten "
        "Ökobilanz und einer Reparierbarkeitsbewertung, (4) Projektbericht und öffentliche Abschlusspräsentation.",
    qz="Die Studierenden bearbeiten im Team eine offene technische Aufgabenstellung unter Kreislaufgesichtspunkten, "
       "wenden Methoden des zirkulären Designs und der Ökobilanzierung an und begründen ihre Lösung gegenüber "
       "Auftraggebenden. Sie organisieren ihre Projektarbeit selbstständig und reflektieren Zielkonflikte zwischen "
       "technischen, wirtschaftlichen und ökologischen Anforderungen.",
    lit=[],
    sdg="SDG 9, SDG 12, SDG 17",
    sprache="Deutsch oder Englisch", max_tn=24,
)

# ============================== nur Mechatronik ==============================

M["tm1"] = dict(
    titel="Technische Mechanik 1", nr="MT1010", ects=5, mv="biber", le=["biber"],
    lf="Vorlesung 2 SWS, Übung 2 SWS", pf="Klausur (120 Minuten)", vor="keine",
    inh=b("Grundbegriffe: Kraft, Moment, Kräftepaar, Freischneiden",
          "Gleichgewicht ebener und räumlicher Kräftesysteme",
          "Lagerreaktionen statisch bestimmter Tragwerke",
          "Fachwerke: Knotenpunkt- und Ritterschnittverfahren",
          "Schnittgrößen an Balken und Rahmen",
          "Schwerpunktberechnung, Haftung und Reibung"),
    qz="Die Studierenden schneiden mechanische Systeme frei, stellen Gleichgewichtsbedingungen auf und berechnen "
       "Lagerreaktionen und Schnittgrößen statisch bestimmter Tragwerke. Sie schaffen damit die Grundlage für die "
       "Dimensionierung von Bauteilen in Festigkeitslehre und Konstruktion.",
    lit=["Gross, D.; Hauger, W.; Schröder, J.; Wall, W. A.: Technische Mechanik 1: Statik. Springer Vieweg."],
    sprache="Deutsch", max_tn=100,
)

M["tm2"] = dict(
    titel="Technische Mechanik 2", nr="MT1020", ects=5, mv="biber", le=["biber"],
    lf="Vorlesung 2 SWS, Übung 2 SWS", pf="Klausur (120 Minuten)", vor="Inhaltlich: Technische Mechanik 1",
    inh=b("Spannungen und Verzerrungen, Hookesches Gesetz",
          "Zug, Druck, Biegung, Torsion und Schub",
          "Flächenträgheitsmomente und Biegelinie",
          "Mehrachsige Spannungszustände und Vergleichsspannungshypothesen",
          "Stabilität schlanker Stäbe: Knicken",
          "Grundlagen der Kinematik und Kinetik starrer Körper"),
    qz="Die Studierenden berechnen Spannungen und Verformungen in einfachen Bauteilen unter verschiedenen "
       "Belastungsarten und weisen deren Festigkeit nach. Sie beschreiben Bewegungen starrer Körper und stellen die "
       "zugehörigen Bewegungsgleichungen auf.",
    lit=["Gross, D.; Hauger, W.; Schröder, J.; Wall, W. A.: Technische Mechanik 2: Elastostatik. Springer Vieweg."],
    sprache="Deutsch", max_tn=100,
)

M["werkstofftechnik"] = dict(
    titel="Werkstofftechnik", nr="MT1030", ects=5, mv="dachs", le=["dachs"],
    lf="Vorlesung 3 SWS, Praktikum 1 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh=b("Aufbau metallischer Werkstoffe, Gitterfehler, Legierungen und Zustandsdiagramme",
          "Eisen-Kohlenstoff-Diagramm und Wärmebehandlung von Stählen",
          "Normbezeichnung und Anwendung von Stählen, Gusswerkstoffen und Nichteisenmetallen",
          "Kunststoffe, technische Keramik und Verbundwerkstoffe",
          "Werkstoffprüfung: Zug-, Härte- und Kerbschlagbiegeversuch",
          "Werkstoffauswahl nach technischen und wirtschaftlichen Anforderungen"),
    qz="Die Studierenden erklären den Zusammenhang zwischen Gefüge und Eigenschaften technischer Werkstoffe, "
       "interpretieren Ergebnisse der Werkstoffprüfung und wählen Werkstoffe für Bauteile mechatronischer Systeme "
       "begründet aus.",
    lit=["Bargel, H.-J.; Schulze, G. (Hrsg.): Werkstoffkunde. Springer Vieweg."],
    sprache="Deutsch", max_tn=100,
)

M["konstruktion"] = dict(
    titel="Konstruktion und CAD", nr="MT2010", ects=5, mv="dachs", le=["dachs"],
    lf="Vorlesung 2 SWS, Rechnerpraktikum 2 SWS", pf="Konstruktionsprojekt mit Zeichnungssatz",
    vor="Inhaltlich: Technische Mechanik 1",
    inh=b("Normgerechtes technisches Zeichnen, Ansichten und Schnitte",
          "Maß-, Form- und Lagetoleranzen, Passungen, Oberflächenangaben",
          "Ausgewählte Maschinenelemente: Schraubenverbindungen, Welle-Nabe-Verbindungen, Wälzlager",
          "Methodisches Konstruieren nach VDI 2221",
          "Fertigungs- und montagegerechtes Gestalten",
          "3D-CAD: Bauteil- und Baugruppenmodellierung, Zeichnungsableitung, Stücklisten",
          "Konstruktionsprojekt: Gehäuse und Mechanik einer mechatronischen Baugruppe"),
    qz="Die Studierenden erstellen normgerechte technische Zeichnungen, legen Toleranzen funktionsgerecht fest und "
       "modellieren Einzelteile und Zusammenbauten mit einem 3D-CAD-Werkzeug. Sie entwickeln Konstruktionen methodisch und "
       "gestalten sie fertigungs- und montagegerecht.",
    lit=["Hoischen, H.; Fritz, A.: Technisches Zeichnen. Cornelsen."],
    sprache="Deutsch", max_tn=40,
)

M["sensorik"] = dict(
    titel="Sensorik und Aktorik", nr="MT2020", ects=5, mv="fuchs", le=["fuchs"],
    lf="Vorlesung 2 SWS, Übung 1 SWS, Praktikum 1 SWS", pf="Klausur (90 Minuten)",
    vor="Inhaltlich: Elektronische Bauelemente",
    inh=b("Messkette und Kenngrößen von Sensoren",
          "Sensorprinzipien für Weg, Winkel, Kraft, Druck, Temperatur und Beschleunigung",
          "Mikromechanische Sensoren (MEMS) und integrierte Signalaufbereitung",
          "Elektromagnetische, piezoelektrische und fluidische Aktoren",
          "Ansteuerung von Aktoren und Leistungsverstärker",
          "Auswahl und Integration von Sensoren und Aktoren in mechatronische Systeme",
          "Laborpraktikum"),
    qz="Die Studierenden erklären die Wirkprinzipien gängiger Sensoren und Aktoren, wählen geeignete Komponenten für "
       "mechatronische Anwendungen aus und integrieren sie einschließlich Signalaufbereitung und Ansteuerung.",
    lit=["Hering, E.; Schönfelder, G. (Hrsg.): Sensoren in Wissenschaft und Technik. Springer Vieweg."],
    sprache="Deutsch", max_tn=60,
)

M["robotik"] = dict(
    titel="Robotik", nr="MT3010", ects=5, mv="fuchs", le=["fuchs"],
    lf="Vorlesung 2 SWS, Praktikum 2 SWS", pf="Klausur (90 Minuten) und Laborprojekt",
    vor="Inhaltlich: Regelungstechnik",
    inh=b("Aufbau und Bauformen von Industrierobotern",
          "Koordinatensysteme, homogene Transformationen, Denavit-Hartenberg-Konvention",
          "Vorwärts- und Rückwärtskinematik, Jacobi-Matrix",
          "Bahnplanung und Interpolation",
          "Programmierung von Industrierobotern, Einführung in ROS",
          "Greifertechnik und Sensorintegration",
          "Sicherheit und Mensch-Roboter-Kollaboration",
          "Laborpraktikum an einer Roboterzelle"),
    qz="Die Studierenden berechnen die Kinematik serieller Roboter, planen Bewegungsbahnen und programmieren "
       "Handhabungsaufgaben an einer Roboterzelle. Sie berücksichtigen Sicherheitsanforderungen bei der Gestaltung "
       "kollaborativer Arbeitsplätze.",
    lit=["Weber, W.: Industrieroboter. Hanser."],
    sprache="Deutsch", max_tn=30,
)

M["praxis_mt"] = dict(
    titel="Praxisphase", nr="MT4010", ects=15, mv="hamster", le=["alle_mb"],
    lf="Betriebliche Tätigkeit (mindestens 10 Wochen), Begleitseminar", pf="Praxisbericht (unbenotet)",
    vor="Formal: mindestens 110 ECTS",
    inh="Mindestens zehnwöchige Tätigkeit in einem Unternehmen des Maschinen- und Anlagenbaus oder der Mechatronik. "
        "Die Studierenden arbeiten in Entwicklung, Konstruktion, Fertigung oder Inbetriebnahme mit. Die Praxisphase "
        "wird durch ein Seminar vor- und nachbereitet und mit einem Praxisbericht abgeschlossen.",
    qz="Die Studierenden lernen betriebliche Strukturen und Abläufe kennen und übertragen Studieninhalte auf "
       "praktische Aufgaben. Sie arbeiten in interdisziplinären Teams und dokumentieren ihre Tätigkeit in einem Bericht.",
    lit=[], sprache="Deutsch", max_tn=None,
)

M["ba_mt"] = dict(
    titel="Bachelorarbeit", nr="50", ects=12, mv="pa_mb", le=["alle_mb"],
    lf="Selbstständige Arbeit mit Betreuung", pf="Schriftliche Abschlussarbeit",
    vor="Formal: mindestens 160 ECTS",
    inh="Bearbeitung einer Aufgabe aus Mechatronik, Maschinenbau oder Automatisierung mit wissenschaftlichen Methoden; "
        "Themenvergabe durch Lehrende des Fachbereichs; schriftliche Ausarbeitung.",
    qz="Die Studierenden lösen eine Problemstellung der Mechatronik innerhalb einer vorgegebenen Frist selbstständig "
       "auf wissenschaftlicher Grundlage.",
    lit=[], sprache="Deutsch", max_tn=None,
)

# Absichtlich ohne Beschreibung (Testfall: Modul ohne Inhalte und Qualifikationsziele)
M["kolloquium_mt"] = dict(
    titel="Kolloquium", nr="60", ects=3, mv="pa_mb", le=["alle_mb"],
    lf="Mündliche Prüfung", pf="Mündliche Prüfung", vor="Formal: bestandene Bachelorarbeit",
    inh=None, qz=None, lit=[], sprache="Deutsch", max_tn=None,
)
