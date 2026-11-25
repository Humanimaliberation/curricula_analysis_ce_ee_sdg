"""
Modultexte (fiktiv) für die nichttechnischen Dummy-Studiengänge:
Betriebswirtschaftslehre M.Sc. (konsekutiv) und Soziale Arbeit M.A. (weiterbildend, berufsbegleitend).

Alle Texte sind für die Dummy-Daten neu formuliert. "forschungsmethoden" wird von beiden
Masterstudiengängen geteilt (fachbereichsübergreifendes Modul, byte-identisch).
"""

from inhalte_technik import b

P = {
    "eule":     {"full_name": "Eva Eule", "title": "Prof. Dr."},
    "kranich":  {"full_name": "Kai Kranich", "title": "Prof. Dr."},
    "luchs":    {"full_name": "Lotte Luchs", "title": "Prof. Dr."},
    "marder":   {"full_name": "Malte Marder", "title": "Prof. Dr."},
    "pinguin":  {"full_name": "Paul Pinguin", "title": "Prof. Dr."},
    "hummel":   {"full_name": "Hanna Hummel", "title": "Prof. Dr."},
    "otter":    {"full_name": "Otto Otter", "title": "Prof. Dr. jur."},
    "specht":   {"full_name": "Sina Specht", "title": "Prof. Dr."},
    "igel":     {"full_name": "Ilse Igel", "title": "Prof. Dr."},
    "dohle":    {"full_name": "Dario Dohle", "title": "Dr."},
    "pa_wi":    {"full_name": "Vorsitz des Prüfungsausschusses Wirtschaftswissenschaften", "title": None},
    "pa_sg":    {"full_name": "Studiengangsleitung Soziale Arbeit", "title": None},
    "alle_wi":  {"full_name": "alle Lehrenden des Fachbereichs Wirtschaftswissenschaften", "title": None},
    "alle_sg":  {"full_name": "alle Lehrenden des Studiengangs", "title": None},
}

M = {}

# ============================== geteilt von beiden Masterstudiengängen ==============================

M["forschungsmethoden"] = dict(
    titel="Empirische Forschungsmethoden", nr="WI5090", ects=5, mv="kranich", le=["kranich", "specht"],
    lf="Seminaristische Vorlesung 2 SWS, Übung 2 SWS", pf="Forschungsexposé mit Datenauswertung",
    vor="keine",
    inh=b("Wissenschaftstheoretische Grundlagen und Forschungslogik",
          "Forschungsdesigns: explorative, deskriptive und erklärende Studien, Quer- und Längsschnitt, Experiment",
          "Quantitative Datenerhebung: Fragebogenkonstruktion, Skalierung, Stichprobenziehung",
          "Quantitative Auswertung: Hypothesentests, Korrelations- und Regressionsanalyse",
          "Qualitative Verfahren: leitfadengestützte Interviews, Fokusgruppen, qualitative Inhaltsanalyse",
          "Mixed-Methods-Ansätze und Gütekriterien empirischer Forschung",
          "Forschungsethik, Datenschutz und Forschungsdatenmanagement",
          "Übungen mit Statistik- und QDA-Software"),
    qz="Die Studierenden entwickeln aus einer praxisrelevanten Problemstellung eine empirisch prüfbare "
       "Forschungsfrage und wählen ein passendes Forschungsdesign. Sie erheben und analysieren quantitative und "
       "qualitative Daten methodisch korrekt, interpretieren Ergebnisse kritisch und berücksichtigen "
       "forschungsethische und datenschutzrechtliche Anforderungen.",
    lit=["Döring, N.: Forschungsmethoden und Evaluation in den Sozial- und Humanwissenschaften. Springer."],
    sprache="Deutsch", max_tn=40,
)

# ============================== Betriebswirtschaftslehre M.Sc. ==============================

M["strategie"] = dict(
    titel="Strategisches Management", nr="WI5010", ects=5, mv="eule", le=["eule"],
    lf="Seminaristische Vorlesung 2 SWS, Fallstudienseminar 2 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh="1. Strategiebegriff und Strategieprozess\n"
        "2. Analyse der Unternehmensumwelt: PESTEL, Branchenstrukturanalyse, Szenariotechnik\n"
        "3. Unternehmensanalyse: ressourcen- und kompetenzbasierter Ansatz, Wertkette\n"
        "4. Strategieformulierung auf Geschäftsfeld- und Gesamtunternehmensebene, Portfoliomethoden\n"
        "5. Nachhaltigkeit als Gegenstand strategischer Entscheidungen\n"
        "6. Strategieimplementierung und strategische Kontrolle, Balanced Scorecard\n"
        "7. Fallstudien und Unternehmensplanspiel",
    qz="Kenntnisse: Die Studierenden kennen zentrale Konzepte und Instrumente des strategischen Managements und deren "
       "theoretische Grundlagen.\n"
       "Fertigkeiten: Sie analysieren die strategische Ausgangslage von Unternehmen, entwickeln Strategiealternativen "
       "und bewerten diese begründet.\n"
       "Kompetenzen: Sie vertreten strategische Empfehlungen gegenüber Entscheidungsträgern und reflektieren deren "
       "ökonomische, ökologische und soziale Folgen.",
    lit=["Müller-Stewens, G.; Lechner, C.: Strategisches Management. Schäffer-Poeschel."],
    sprache="Deutsch", max_tn=60,
)

M["finanzierung"] = dict(
    titel="Unternehmensfinanzierung und Unternehmensbewertung", nr="WI5020", ects=5, mv="luchs", le=["luchs"],
    lf="Seminaristische Vorlesung 2 SWS, Übung 2 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh="1. Kapitalkosten: CAPM und gewichtete Kapitalkosten (WACC)\n"
        "2. Kapitalstruktur und Ausschüttungspolitik\n"
        "3. Verfahren der Unternehmensbewertung: Discounted-Cashflow-Verfahren, Multiplikatoren\n"
        "4. Instrumente der Eigen- und Fremdkapitalfinanzierung\n"
        "5. Sustainable Finance: EU-Taxonomie, grüne Anleihen, ESG-Ratings\n"
        "6. Fallstudien zur Bewertung mittelständischer Unternehmen",
    qz="Kenntnisse: Die Studierenden kennen die Theorien der Kapitalstruktur und die gängigen Verfahren der "
       "Unternehmensbewertung.\n"
       "Fertigkeiten: Sie bestimmen Kapitalkosten, bewerten Unternehmen und Investitionsvorhaben und vergleichen "
       "Finanzierungsalternativen.\n"
       "Kompetenzen: Sie beurteilen Finanzierungsentscheidungen auch unter Berücksichtigung von "
       "Nachhaltigkeitskriterien des Kapitalmarkts.",
    lit=["Brealey, R. A.; Myers, S. C.; Allen, F.: Principles of Corporate Finance. McGraw-Hill."],
    sdg="SDG 8, SDG 13",
    sprache="Deutsch", max_tn=60,
)

M["marketing"] = dict(
    titel="Marketing Management", nr="WI5030", ects=5, mv="kranich", le=["kranich"],
    lf="Seminaristische Vorlesung 2 SWS, Fallstudienseminar 2 SWS", pf="Hausarbeit mit Präsentation", vor="keine",
    inh="1. Marketing als marktorientierte Unternehmensführung\n"
        "2. Marktforschung und Konsumentenverhalten\n"
        "3. Segmentierung, Zielgruppenauswahl und Positionierung\n"
        "4. Produkt-, Preis-, Kommunikations- und Vertriebspolitik\n"
        "5. Markenführung und Kundenbeziehungsmanagement\n"
        "6. Online-Marketing und soziale Medien\n"
        "7. Marketing-Controlling",
    qz="Kenntnisse: Die Studierenden kennen Konzepte und Instrumente des strategischen und operativen Marketings.\n"
       "Fertigkeiten: Sie analysieren Märkte und Zielgruppen und entwickeln einen in sich stimmigen Marketing-Mix.\n"
       "Kompetenzen: Sie bewerten Marketingmaßnahmen anhand von Kennzahlen und begründen Empfehlungen.",
    lit=["Homburg, C.: Marketingmanagement. Springer Gabler."],
    sdg="Nachhaltigkeitsaspekte werden in Fallstudien behandelt; Bezug zu SDG 12 (Nachhaltige/r Konsum und Produktion).",
    notiz="Für die Reakkreditierung SDG-Bezug im Modulhandbuch stärker herausstellen (Hochschulstrategie).",
    sprache="Deutsch", max_tn=60,
)

M["ethik_csr"] = dict(
    titel="Wirtschaftsethik und Corporate Social Responsibility", nr="WI5040", ects=5, mv="pinguin", le=["pinguin"],
    lf="Seminar 4 SWS", pf="Referat mit Ausarbeitung", vor="keine",
    inh="1. Grundpositionen der Ethik und ihre Anwendung auf wirtschaftliches Handeln\n"
        "2. Unternehmensethik, Corporate Governance und Compliance\n"
        "3. CSR-Konzepte, Stakeholder-Management und Corporate Citizenship\n"
        "4. Menschenrechtliche Sorgfaltspflichten in globalen Lieferketten\n"
        "5. Greenwashing und glaubwürdige Nachhaltigkeitskommunikation\n"
        "6. Fallstudien: Rohstoffgewinnung für Batterien und Elektronik, Textilindustrie, Plattformarbeit",
    qz="Kenntnisse: Die Studierenden kennen ethische Theorien sowie Konzepte der Unternehmensverantwortung.\n"
       "Fertigkeiten: Sie identifizieren ethische Konflikte in Unternehmensentscheidungen und analysieren sie mit "
       "Hilfe ethischer Argumentationsmuster.\n"
       "Kompetenzen: Sie bewerten Sorgfaltspflichten in Lieferketten und entwickeln verantwortbare "
       "Handlungsoptionen für Unternehmen.",
    lit=["Göbel, E.: Unternehmensethik. UVK (UTB).",
         "Carroll, A. B. (1991): The Pyramid of Corporate Social Responsibility. Business Horizons 34(4), 39–48."],
    sdg="SDG 8, SDG 12 und SDG 16",
    sprache="Deutsch", max_tn=30,
)

M["controlling"] = dict(
    titel="Controlling und Nachhaltigkeitsberichterstattung", nr="WI5050", ects=5, mv="luchs", le=["luchs"],
    lf="Seminaristische Vorlesung 2 SWS, Übung 2 SWS", pf="Klausur (90 Minuten)", vor="keine",
    inh="1. Controlling-Konzeptionen und Kennzahlensysteme\n"
        "2. Nachhaltigkeitscontrolling: ökologische und soziale Kennzahlen in Planung und Steuerung\n"
        "3. Nachhaltigkeitsberichterstattung nach CSRD und ESRS: doppelte Wesentlichkeit, Themenstandards zu Klima, "
        "Ressourcennutzung und Kreislaufwirtschaft sowie eigener Belegschaft\n"
        "4. Treibhausgasbilanzierung nach dem GHG Protocol (Scope 1 bis 3)\n"
        "5. Kennzahlen zu Materialflüssen: Ressourcenzuflüsse, Rezyklatanteile, Abfallaufkommen\n"
        "6. Prüfung und Qualitätssicherung von Nachhaltigkeitsinformationen",
    qz="Kenntnisse: Die Studierenden kennen die Anforderungen an die Nachhaltigkeitsberichterstattung und deren "
       "Verbindung zum Controlling.\n"
       "Fertigkeiten: Sie führen eine Wesentlichkeitsanalyse durch und erheben Kennzahlen zu Emissionen und "
       "Materialflüssen eines Unternehmens.\n"
       "Kompetenzen: Sie bewerten Nachhaltigkeitsinformationen kritisch und nutzen sie zur Unternehmenssteuerung.",
    lit=["Weber, J.; Schäffer, U.: Einführung in das Controlling. Schäffer-Poeschel.",
         "Richtlinie (EU) 2022/2464 (CSRD)."],
    sdg="SDG 12, SDG 13",
    sprache="Deutsch", max_tn=60,
)

M["scm"] = dict(
    titel="Supply Chain Management und Kreislauflogistik", nr="WI5060", ects=5, mv="marder", le=["marder"],
    lf="Seminaristische Vorlesung 2 SWS, Fallstudienseminar 2 SWS", pf="Klausur (60 Minuten) und Fallstudienbericht",
    vor="keine",
    inh="1. Grundlagen und Ziele des Supply Chain Managements\n"
        "2. Beschaffungsstrategien und Lieferantenmanagement\n"
        "3. Netzwerkgestaltung, Bestandsmanagement und Bedarfsprognose\n"
        "4. Risiken globaler Lieferketten: Rohstoffverfügbarkeit, Engpässe bei Halbleitern und elektronischen Bauelementen\n"
        "5. Closed-Loop Supply Chains und Rücknahmelogistik (Reverse Logistics)\n"
        "6. Rücknahmesysteme für Elektro- und Elektronikaltgeräte, Ersatzteil- und Aufbereitungslogistik\n"
        "7. Nachhaltige Beschaffung und Lieferantenbewertung\n"
        "8. Fallstudie: Rücknahmelogistik eines Herstellers von IT-Geräten",
    qz="Kenntnisse: Die Studierenden kennen Planungsaufgaben und Instrumente des Supply Chain Managements "
       "einschließlich der Rücknahmelogistik.\n"
       "Fertigkeiten: Sie gestalten Lieferketten unter Kosten-, Service- und Risikogesichtspunkten und konzipieren "
       "Rücknahme- und Aufbereitungsprozesse für gebrauchte Produkte.\n"
       "Kompetenzen: Sie bewerten Kreislauflösungen in der Logistik wirtschaftlich und ökologisch.",
    lit=["Chopra, S.; Meindl, P.: Supply Chain Management. Pearson.",
         "Guide, V. D. R.; Van Wassenhove, L. N. (2009): The Evolution of Closed-Loop Supply Chain Research. "
         "Operations Research 57(1), 10–18."],
    sdg="SDG 12",
    sprache="Deutsch", max_tn=60,
)

M["digitale_transformation"] = dict(
    titel="Digitale Transformation und Geschäftsmodellinnovation", nr="WI5070", ects=5, mv="eule", le=["eule"],
    lf="Seminar 2 SWS, Projekt 2 SWS", pf="Projektarbeit mit Präsentation", vor="keine",
    inh="1. Treiber und Phasen der digitalen Transformation\n"
        "2. Geschäftsmodellkonzepte und Business Model Canvas\n"
        "3. Plattformökonomie und Netzwerkeffekte\n"
        "4. Servitization und datenbasierte Dienstleistungen\n"
        "5. Innovationsmethoden: Design Thinking, Lean Startup\n"
        "6. Organisation und Führung im digitalen Wandel",
    qz="Kenntnisse: Die Studierenden kennen Ansätze zur Beschreibung und Innovation von Geschäftsmodellen.\n"
       "Fertigkeiten: Sie analysieren bestehende Geschäftsmodelle und entwickeln mit kreativen Methoden digitale "
       "Geschäftsmodellalternativen.\n"
       "Kompetenzen: Sie beurteilen Chancen und Risiken digitaler Geschäftsmodelle für etablierte Unternehmen.",
    lit=["Osterwalder, A.; Pigneur, Y.: Business Model Generation. Campus."],
    sprache="Deutsch", max_tn=40,
)

M["zirkulaere_gm"] = dict(
    titel="Zirkuläre Geschäftsmodelle", nr="WI5080", ects=5, mv="marder", le=["marder", "eule"],
    lf="Seminar 2 SWS, Projekt 2 SWS", pf="Projektarbeit mit Praxispartner und Präsentation", vor="keine",
    inh="1. Prinzipien der Kreislaufwirtschaft und Wertschöpfungskreisläufe\n"
        "2. Geschäftsmodellmuster: Produkt-als-Dienstleistung, Miete und Leasing, Sharing, Rücknahme- und Pfandsysteme, "
        "Refurbishment- und Remanufacturing-Modelle\n"
        "3. Ertragsmechanik und Wirtschaftlichkeit: Restwerte, Lebenszykluskosten, Risiken\n"
        "4. Kundenakzeptanz, Nutzungsverhalten und Rebound-Effekte\n"
        "5. Partnerschaften und Ökosysteme in zirkulären Wertschöpfungsnetzwerken\n"
        "6. Fallstudien: Leasing von IT-Geräten, Handel mit aufbereiteter Elektronik, nutzungsabhängige Abrechnung "
        "von Industrieanlagen\n"
        "7. Projekt: Entwicklung eines zirkulären Geschäftsmodells mit einem Praxispartner",
    qz="Kenntnisse: Die Studierenden kennen Muster zirkulärer Geschäftsmodelle und deren wirtschaftliche "
       "Funktionsweise.\n"
       "Fertigkeiten: Sie analysieren Geschäftsmodelle hinsichtlich ihrer Zirkularität, entwickeln zirkuläre "
       "Alternativen und berechnen deren Wirtschaftlichkeit.\n"
       "Kompetenzen: Sie beurteilen Kundenakzeptanz und Zielkonflikte zirkulärer Angebote und vertreten ihre "
       "Konzepte gegenüber Praxispartnern.",
    lit=["Lacy, P.; Rutqvist, J.: Waste to Wealth. Palgrave Macmillan.",
         "Bocken, N. et al. (2016): Product design and business model strategies for a circular economy. "
         "Journal of Industrial and Production Engineering 33(5), 308–320."],
    sdg="SDG 9, SDG 12",
    sprache="Deutsch oder Englisch", max_tn=25,
)

M["masterarbeit_bwl"] = dict(
    titel="Masterarbeit mit Kolloquium", nr="100", ects=30, mv="pa_wi", le=["alle_wi"],
    lf="Selbstständige Arbeit mit Betreuung, Kolloquium", pf="Masterarbeit und Kolloquium",
    vor="Formal: mindestens 45 ECTS",
    inh="Eigenständige wissenschaftliche Bearbeitung einer betriebswirtschaftlichen Fragestellung innerhalb von "
        "20 Wochen; Kolloquium mit Präsentation und Verteidigung der Ergebnisse.",
    qz="Die Studierenden bearbeiten eine komplexe betriebswirtschaftliche Fragestellung selbstständig auf dem Stand "
       "der Forschung, wählen geeignete Methoden und leiten fundierte Handlungsempfehlungen ab.",
    lit=[], sprache="Deutsch oder Englisch", max_tn=None,
)

# ============================== Soziale Arbeit M.A. (PDF-Extrakt, Fließtext mit Semikolons) ==============================

M["theorien_ethik"] = dict(
    titel="Theorien und Ethik der Sozialen Arbeit", ects=10, mv="hummel", le=["hummel"],
    lf="Seminar 4 SWS", pf="Hausarbeit (15–20 Seiten)", vor="keine",
    inh="Theorien und Handlungskonzepte der Sozialen Arbeit, u. a. Lebensweltorientierung, systemtheoretische Ansätze "
        "und Soziale Arbeit als Menschenrechtsprofession; Professionalität und professionelles Handeln; Berufsethik und "
        "internationale ethische Prinzipien der Sozialen Arbeit; Umgang mit ethischen Dilemmata in Hilfe- und "
        "Kontrollkontexten; Fallreflexion in Kleingruppen.",
    qz="Die Studierenden vergleichen Theorien der Sozialen Arbeit kritisch und nutzen sie zur Analyse komplexer "
       "Fallsituationen. Sie begründen professionelle Entscheidungen ethisch, erkennen Spannungsfelder zwischen Hilfe "
       "und Kontrolle und reflektieren ihre eigene professionelle Haltung.",
    lit=["Thiersch, H.: Lebensweltorientierte Soziale Arbeit. Beltz Juventa.",
         "Staub-Bernasconi, S.: Soziale Arbeit als Handlungswissenschaft. Barbara Budrich (UTB)."],
)

M["ungleichheit"] = dict(
    titel="Soziale Ungleichheit, Armut und Teilhabe", ects=10, mv="specht", le=["specht"],
    lf="Seminar 4 SWS", pf="Mündliche Prüfung (30 Minuten)", vor="keine",
    inh="Theorien sozialer Ungleichheit; Armutskonzepte (absolute und relative Armut, Lebenslagenansatz) und "
        "Armutsberichterstattung; Bildungsungleichheit und Kinderarmut; Wohnungsnot und Wohnungslosigkeit; "
        "Energiearmut und Belastung einkommensschwacher Haushalte durch steigende Lebenshaltungskosten; Teilhabe und "
        "soziale Ausgrenzung; Handlungsansätze der Sozialen Arbeit zur Armutsprävention.",
    qz="Die Studierenden analysieren Ursachen und Erscheinungsformen sozialer Ungleichheit und Armut auf der "
       "Grundlage aktueller Daten. Sie bewerten Hilfesysteme hinsichtlich ihrer Wirksamkeit und entwickeln "
       "Handlungsansätze, die Teilhabe sichern und Ausgrenzung entgegenwirken.",
    lit=["Huster, E.-U.; Boeckh, J.; Mogge-Grotjahn, H. (Hrsg.): Handbuch Armut und soziale Ausgrenzung. Springer VS."],
)

M["sozialpolitik"] = dict(
    titel="Sozialpolitik und Sozialrecht", ects=10, mv="otter", le=["otter"],
    lf="Vorlesung 2 SWS, Seminar 2 SWS", pf="Klausur (120 Minuten)", vor="keine",
    inh="Grundlagen und Entwicklung des Sozialstaats; Systeme der sozialen Sicherung; ausgewählte Rechtsgebiete des "
        "Sozialgesetzbuchs, insbesondere Grundsicherung, Kinder- und Jugendhilfe sowie Rehabilitation und Teilhabe; "
        "Verwaltungsverfahren und Rechtsschutz; Datenschutz in der Sozialen Arbeit; sozialpolitische "
        "Interessenvertretung für Adressat*innen.",
    qz="Die Studierenden ordnen sozialpolitische Entwicklungen ein, wenden sozialrechtliche Vorschriften auf "
       "Fallkonstellationen an und unterstützen Adressat*innen bei der Durchsetzung ihrer Rechtsansprüche.",
    lit=["Sozialgesetzbuch (SGB), aktuelle Fassung."],
)

M["beratung"] = dict(
    titel="Beratung in der Sozialen Arbeit", ects=10, mv="hummel", le=["hummel", "dohle"],
    lf="Seminar 2 SWS, Übung 2 SWS", pf="Praktische Prüfung (Beratungssimulation) mit Reflexionsbericht",
    vor="keine",
    inh="Beratungsverständnis und Beratungsansätze (personzentriert, systemisch, lösungsorientiert); Gesprächsführung "
        "und Beziehungsgestaltung; Krisenintervention; Schuldner- und Sozialberatung; Online-Beratung; Beratung in "
        "Zwangskontexten; Übungen mit Videofeedback und kollegialer Fallberatung.",
    qz="Die Studierenden gestalten Beratungsprozesse methodisch fundiert und adressatengerecht, wenden Techniken der "
       "Gesprächsführung sicher an und reflektieren ihr Beratungshandeln anhand von Feedback.",
    lit=["Nestmann, F.; Engel, F.; Sickendiek, U. (Hrsg.): Das Handbuch der Beratung. dgvt."],
)

M["diversitaet"] = dict(
    titel="Diversität, Inklusion und Antidiskriminierung", ects=5, mv="dohle", le=["dohle"],
    lf="Seminar 2 SWS", pf="Referat mit Ausarbeitung", vor="keine",
    inh="Konzepte von Diversität und Intersektionalität; Formen und Mechanismen von Diskriminierung; rechtliche "
        "Grundlagen (Allgemeines Gleichbehandlungsgesetz, UN-Behindertenrechtskonvention); Geschlechterverhältnisse und "
        "Gleichstellung; Migration und Flucht; diskriminierungskritische und inklusive Organisationsentwicklung.",
    qz="Die Studierenden erkennen Diskriminierungsrisiken in Organisationen und Hilfesystemen, analysieren sie "
       "intersektional und entwickeln Maßnahmen für eine inklusive und diskriminierungskritische Praxis.",
    lit=["Walgenbach, K.: Heterogenität – Intersektionalität – Diversity in der Erziehungswissenschaft. "
         "Barbara Budrich (UTB)."],
)

M["sozialmanagement"] = dict(
    titel="Sozialmanagement und Organisationsentwicklung", ects=10, mv="igel", le=["igel"],
    lf="Seminar 4 SWS", pf="Projektbericht", vor="keine",
    inh="Organisationen der Sozialwirtschaft und ihre Rahmenbedingungen; Finanzierung sozialer Dienste "
        "(Leistungsentgelte, Zuwendungen, Stiftungsmittel); Qualitätsmanagement und Wirkungsorientierung; "
        "Personalgewinnung und -entwicklung angesichts des Fachkräftemangels; Organisationsentwicklung und "
        "Veränderungsmanagement; nachhaltige Bewirtschaftung sozialer Einrichtungen, u. a. Beschaffung, "
        "Energieverbrauch und Ausstattung.",
    qz="Die Studierenden analysieren Organisationen der Sozialwirtschaft, entwickeln Konzepte zu Finanzierung, "
       "Qualitätsentwicklung und Personalführung und begleiten Veränderungsprozesse in sozialen Einrichtungen.",
    lit=["Merchel, J.: Sozialmanagement. Beltz Juventa."],
)

M["gesundheit"] = dict(
    titel="Gesundheitsförderung und Prävention", ects=5, mv="igel", le=["igel"],
    lf="Seminar 2 SWS", pf="Hausarbeit", vor="keine",
    inh="Gesundheitsbegriffe und Determinanten von Gesundheit; gesundheitliche Ungleichheit; Konzepte der Prävention "
        "und Gesundheitsförderung im Anschluss an die Ottawa-Charta; Settingansatz in Kommune, Schule und Betrieb; "
        "Suchtprävention; psychische Gesundheit; Gesundheitsrisiken durch Hitze und Klimawandel für vulnerable Gruppen.",
    qz="Die Studierenden erklären Zusammenhänge zwischen sozialer Lage und Gesundheit und konzipieren "
       "zielgruppenspezifische Maßnahmen der Prävention und Gesundheitsförderung in unterschiedlichen Settings.",
    lit=["WHO (1986): Ottawa-Charta zur Gesundheitsförderung."],
)

M["sozialraum"] = dict(
    titel="Sozialraumorientierung und Gemeinwesenarbeit", ects=10, mv="specht", le=["specht"],
    lf="Seminar 2 SWS, Projekt 2 SWS", pf="Projektbericht mit Präsentation", vor="keine",
    inh="Prinzipien der Sozialraumorientierung; Methoden der Sozialraumanalyse; Gemeinwesenarbeit und "
        "Quartiersmanagement; Aktivierung und Beteiligung von Bewohner*innen; Kooperation mit Verwaltung, Vereinen und "
        "Initiativen; Praxisbeispiele aus der Nachbarschaftsarbeit wie Repair-Cafés, Leih- und Tauschbörsen und "
        "Gemeinschaftsgärten; Projektarbeit in einem Stadtteil.",
    qz="Die Studierenden führen Sozialraumanalysen durch, identifizieren Ressourcen und Bedarfe eines Quartiers und "
       "planen gemeinwesenorientierte Projekte gemeinsam mit Bewohner*innen. Sie gestalten Kooperationen zwischen "
       "professionellen Diensten und bürgerschaftlichen Initiativen.",
    lit=["Hinte, W.; Treeß, H.: Sozialraumorientierung in der Jugendhilfe. Beltz Juventa."],
)

M["masterthesis_sa"] = dict(
    titel="Masterthesis mit Kolloquium", ects=25, mv="pa_sg", le=["alle_sg"],
    lf="Selbstständige Arbeit, Kolloquium", pf="Masterthesis und Kolloquium",
    vor="Formal: mindestens 50 ECTS",
    inh="Selbstständige Bearbeitung einer Fragestellung aus Theorie oder Praxis der Sozialen Arbeit mit "
        "wissenschaftlichen Methoden; Verteidigung der Ergebnisse im Kolloquium.",
    qz="Die Studierenden bearbeiten eine Forschungsfrage der Sozialen Arbeit eigenständig, wählen ein angemessenes "
       "methodisches Vorgehen und stellen ihre Ergebnisse wissenschaftlich fundiert dar.",
    lit=[],
)
