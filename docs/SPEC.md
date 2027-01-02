# Family Dashboard – Spezifikation

Stand: 25.09.2026

## 1. Produktvision

Wir bauen eine self-hosted, zweisprachige (Deutsch/Englisch) Familienzentrale für ein großes Touchscreen-Display in der Wohnung. Der Kern ist ein kindgerechtes System aus **Routinen → Aufgaben → Erledigung → Punkte → Belohnungen**.

Diese Spezifikation ersetzt alle früheren Entwürfe. Bei Widersprüchen gilt dieses Dokument.

**Eckpunkte**

- Eine Installation = genau eine Familie. Keine Multi-Tenancy, kein SaaS, keine Subscriptions, kein Cloud-Backend.
- Läuft vollständig lokal in Docker, primär im LAN, optional hinter einem Reverse Proxy aus dem Internet erreichbar.
- Primäres Gerät: Touchscreen im Querformat am Kühlschrank (ca. 15", etwa 1920 × 1080), aber voll responsive.
- Die fertige App soll sich wie eine Familien-App anfühlen, nicht wie Aufgabenverwaltungssoftware.
- Später kommen hinzu: Google Kalender, Familien-Dashboard, Essensplanung, Einkaufsliste (siehe Roadmap).

**Inspiration, keine Kopie**

Wichtigste UX-Referenz ist **Daily** (einfache Bedienung, Familienmitglieder klar sichtbar, große Touchflächen, Tagesorientierung, Wanddisplay-Tauglichkeit). Weitere Referenzen: Yuvomi, Waffled, Tribu, Airzeen, OpenSkyLight. Deren grundlegende UX-Ideen sollen analysiert und kombiniert werden, sofern öffentliche Informationen verfügbar sind. Weder technisch noch visuell kopieren.

## 2. Produktgrundsätze und UX

**Alle nutzen dasselbe Display – ohne Benutzerwechsel.** Kinder und Eltern bedienen die App im Alltag gleich: antippen, fertig. Nur die Verwaltung (Aufgaben anlegen, Einstellungen) liegt getrennt im Elternbereich. Jede UI-Entscheidung im Alltagsbereich muss zwei Tests bestehen:

- *Findet ein 5–7-jähriges Kind, das noch nicht lesen kann, allein zu seinen Aufgaben?*
- *Kommt ein wenig technikaffiner Erwachsener ohne Erklärung zurecht?*

Wenn nicht, wird die UI vereinfacht.

Bei der Wahl zwischen technisch elegant, aber kompliziert und einfach, sofort benutzbar gilt immer: **einfach**. Ziel ist das Gefühl „Ich schaue auf das Display und weiß sofort, was heute zu tun ist.“

**Touch first**

- Große Buttons, große Icons, große Touchflächen (mindestens 48 px, in der Familienansicht deutlich größer)
- Wenig Text, klare Farben, deutliches visuelles Feedback
- Keine wichtigen Aktionen ausschließlich über Hover
- Keine komplizierten Formulare im Alltagsbereich
- Querformat 1920 × 1080 als Hauptziel, aber nicht fest verdrahtet: Desktop, Tablet und Smartphone müssen funktionieren

**Design**

- Modern, freundlich, hell, farbig, hochwertig
- Kindgerecht, aber nicht kitschig und nicht überladen
- Nicht wie eine klassische Business- oder Verwaltungs-App
- Profilbilder und Personenfarben sind überall deutlich erkennbar

**Gamification sparsam**

- Beim Erledigen einer Aufgabe: kurze Animation und „+2 Punkte“
- Tagesfortschritt als Balken oder als Sterne-Reihe
- Nicht überall Animationen: Die App muss auch nach Monaten täglicher Nutzung angenehm bleiben
- Animationen respektieren `prefers-reduced-motion`

**Hauptansicht offen lassen**

Ob die endgültige Startseite ein Dashboard, ein Kalender oder eine Kombination wird, entscheiden wir erst nach dem ersten funktionierenden Prototyp. In Phase 1 ist die Familienansicht (Abschnitt 4) die Hauptansicht.

*Entscheidung nach dem Prototyp:* „Heute“ wird später die Startseite als echtes Tages-Dashboard (etwas Kalender, Aufgaben, Essensplan, Einkaufsliste, Wetter). Die heutige Familienansicht wandert dann in einen eigenen Aufgabenbereich.

*Umsetzung (Phase 3):* „Heute“ (Symbol Haus) zeigt Uhr und Datum, das Wetter, die nächsten 5 Termine, die heutigen Aufgaben aller Personen als antippbare Symbole (ein Tipp erledigt, wie in der Familienansicht) und klar gekennzeichnete Plätze für Essen und Einkauf. Die Familienansicht heißt jetzt „Aufgaben“ und behält den Stern, damit Kinder ihren gewohnten Weg nicht neu lernen müssen.

**Bilderrahmen** *(Phase 4, entschieden am 2026-09-28)*

Im Leerlauf wird das Display zum digitalen Bilderrahmen.

- Fotoquelle: Eltern laden Fotos im Elternbereich hoch (eigener Bereich „Fotos“, mehrere auf einmal, am Handy aus der Galerie). Der Server verkleinert sie auf höchstens 2560 px an der langen Kante, kodiert sie als WebP neu und entfernt dabei Metadaten; das Aufnahmedatum wird vorher gelesen. Fotos lassen sich ausblenden, ohne sie zu löschen. Alle sichtbaren Fotos gehören der ganzen Familie; Alben und Immich/Nextcloud als Quelle sind Ideen für später (die Fotoquelle nicht so bauen, dass das verbaut wird).
- Start: per Symbol in der Navigationsleiste oder nach einstellbarer Leerlaufzeit. Ob und wann ein Gerät nach Leerlauf startet, gilt je Gerät (wie die Anzeigegröße), damit z. B. das Eltern-Handy keinen Bilderrahmen zeigt. Ein Tipp beendet den Bilderrahmen und führt zu „Heute“, ohne dabei etwas auszulösen.
- Einblendungen: Uhr und Datum, Wetter, nächster Termin, offene Aufgaben; jeweils ein- und ausschaltbar, dazu die Anzeigedauer je Foto. Diese Einstellungen gelten für die ganze Familie.
- Nachtmodus: Zeitfenster in der Zeitzone der Familie, dunkler Bildschirm oder gedimmte Uhr. Ein Browser kann die Hintergrundbeleuchtung nicht abschalten; echtes Abschalten braucht einen Befehl auf dem Display-Rechner (README).
**Essensplanung** *(Phase 5, entschieden am 2026-09-28)*

Einfach anfangen: festlegen, was es in der Woche gibt.

- Mahlzeiten: Standard nur Abendessen; Frühstück, Mittagessen und Snack lassen die Eltern für die ganze Familie zuschalten.
- Gerichte werden eingetippt, nicht vorher verwaltet. Vorschläge kommen aus den bisherigen Gerichten der Familie (zuletzt geplante zuerst) und aus rund 50 gängigen Standardgerichten; das Symbol wird zum Namen gewählt und ist änderbar. Gleicher Name in anderer Schreibweise ist dasselbe Gericht.
- Geplant wird direkt in der Ansicht „Essen“ (Navigationsleiste), bewusst **ohne Eltern-PIN** – eine Ausnahme vom Grundsatz „keine Verwaltung im Alltagsbereich“, weil jeder Erwachsene am Kühlschrank schnell eintragen können soll. Eine PIN lässt sich später nachrüsten.
- Gerichte verwalten (umbenennen, Symbol, eigenes Foto statt Symbol, löschen) geht ebenfalls ohne PIN über den Stift im Eintrage-Dialog.
- „Heute“ wird dabei zum Wochen-Dashboard: Kopf mit Uhr und Wetter klein, die aktuelle Routine der Kinder (sonst „Alles erledigt“), Platz für den Einkauf, darunter über die ganze Breite die nächsten sieben Tage mit Terminen und dem Essen am Tagesende (Symbol + Text). Bereiche lassen sich per Zahnrad ein- und ausschalten, die Anordnung ist fest. Aufgaben der Erwachsenen standen zunächst nur noch unter „Aufgaben“; mit Phase 7 sind sie durch den Putzplan abgelöst (siehe „Haushalt“).
- *Nach dem Praxistest (2026-09-30):* Am großen Display ist „Heute“ genau eine Bildschirmhöhe hoch; das Essen steht immer unten sichtbar, bei vielen Terminen scrollt nur der Terminbereich eines Tages (Ausblendung und Pfeil zeigen, dass es weitergeht). Terminkarten sind kompakter (Avatar in der Zeitzeile, ganztägige Termine einzeilig, vorbei gegangene Termine einzeilig und blass). Über das Zahnrad wählen die Eltern, ob die Woche ab heute rollt (Standard) oder von Montag bis Sonntag geht (vergangene Tage blass); die Wochenansicht unter „Aufgaben“ bleibt rollend.
- Später: Wünsche der Kinder. Eigene Rezepte gibt es seit Phase 9 (siehe „Rezepte“), Mealie seit Phase 12 (siehe „Mealie“).

**Einkaufsliste** *(Phase 6, entschieden am 2026-09-29)*

Eine eigene Liste in FamQuest statt der Anbindung eines fremden Dienstes (Bring! hat keine offizielle Schnittstelle, Google Keep nur für Firmenkonten); so gibt es Symbole für Kinder, die Kachel auf „Heute“ und später die Verbindung zum Essensplan.

- Eine gemeinsame Liste für die Familie, Ansicht „Einkauf“ (Einkaufswagen) in der Navigationsleiste und Kachel „Einkauf“ auf „Heute“. Eintragen und Abhaken **ohne Eltern-PIN**, wie beim Essensplan.
- Artikel werden eingetippt oder als Vorschlag angetippt: zuerst die eigenen (häufig gekaufte zuerst), dann rund 65 Standardartikel mit Symbol. Das Symbol kommt automatisch zum Namen und ist änderbar. Gleicher Name in anderer Schreibweise ist derselbe Artikel; jeder Artikel steht höchstens einmal auf der Liste. Ein Tipp auf einen Vorschlag, der schon auf der Liste steht, nimmt ihn wieder herunter.
- Optional eine Menge oder ein Hinweis („2 ×“, „laktosefrei“), gilt nur für diesen Einkauf.
- Ein Tipp auf den Kreis vorne hakt ab, ein weiterer nimmt es zurück. Ein Tipp auf den Artikel selbst öffnet ihn zum Ändern *(Feinschliff Phase 11, 2026-10-27)*: Name, Menge oder Hinweis, Symbol (folgt dem neuen Namen, wenn nicht selbst gewählt), „Laden ändern“ (nur Offenes) und „Von der Liste nehmen“. Geht ohne Eltern-PIN und ohne Netz (Warteschlange wie das Abhaken). Server: `PUT /api/shopping/list/{id}` (`name`, `icon`, `note`; nur für Artikel auf der Liste, sonst `shopping.not_on_list`). Wurde der Artikel nur für diesen Eintrag angelegt (Tippfehler), wird er umbenannt; ein gewohnter Artikel bleibt als Vorschlag, wie er ist, und stattdessen kommt der Artikel mit dem neuen Namen auf die Liste (der bekannte, wenn es ihn gibt; ein Tippfehler-Artikel verschwindet dann ganz). Steht der neue Name schon auf der Liste, wird es ein Eintrag. Abgehakt bleibt abgehakt. Abgehakte bleiben durchgestrichen sichtbar bis zum Ende des Tages in der Zeitzone der Familie, danach sind sie von der Liste; „Abgehakte entfernen“ räumt sie sofort weg.
- Am Handy im Browser (unterwegs über HTTPS hinter einem Reverse Proxy oder VPN). Die Liste lädt alle 30 Sekunden neu.
- Als App am Handy (PWA) mit Offline-Nutzung im Laden: siehe „Einkaufsliste als App“ (Phase 10).
- Nach Laden und Bereich geordnet: siehe „Einkaufsliste nach Laden“ (Phase 11).
- Später: mehrere Listen, Reihenfolge der Supermarkt-Bereiche je Familie, Läden mit KI erkennen, Export nach Obsidian.

**Einkaufsliste als App** *(Phase 10, entschieden am 2026-10-21)*

Vorgezogen aus „Unterwegs“ (jetzt Version 1.6), erschienen mit 1.3: Im Laden ist oft kein oder schlechtes Netz, die Liste muss trotzdem gehen. Die übrigen Eltern-Funktionen am Handy bleiben in 1.5.

- Eigene Adresse `/shop`: nur die Einkaufsliste, ohne Navigationsleiste (wie die Küchenansicht), damit ohne Netz nichts auf Seiten führt, die dann nicht laden. Läuft die Anmeldung ab, geht es nach dem Anmelden dorthin zurück.
- Installierbar (PWA): Manifest je Sprache („FamQuest Einkauf“ / „FamQuest Shopping“, Start und Bereich `/shop`, Logo als Symbol, auch „maskable“). Es wird nur auf `/shopping` und `/shop` eingebunden, Display und Küchen-Tablet bieten keine Installation an. Am Handy (schmaler Bildschirm) ein Knopf „Als App installieren“: unter Android das Installieren des Browsers, auf iPhone/iPad ein Hinweis („Teilen → Zum Home-Bildschirm“). Braucht HTTPS (oder localhost).
- Service Worker (Bereich `/shop`, steuert damit `/shop` und `/shopping`): speichert beim Installieren alle Dateien des Builds; Seitenaufrufe holen zuerst das Netz (höchstens 4 Sekunden, bei 5xx vom Proxy oder ohne Netz die gespeicherte App); `/api` geht nie über seinen Zwischenspeicher. Jeder neue Build bringt eine neue Version, alte Zwischenspeicher werden gelöscht.
- Daten auf dem Gerät (localStorage, 30 Tage): Anmeldung, Einkaufsliste, Vorschläge und die noch nicht gesendeten Änderungen. Abmelden löscht Liste und Vorschläge. Mit gespeicherter Anmeldung zeigt die App bei Netzfehlern den gespeicherten Stand statt einer Fehlerseite; nur 401 führt zur Anmeldung.
- Ohne Netz gehen Abhaken, Zurücknehmen, Eintragen, Entfernen und „Abgehakte entfernen“. Sie stehen in einer Warteschlange und werden der Reihe nach gesendet, sobald wieder Netz da ist (auch nach einem Neustart der App); die Liste zeigt sie sofort. Ein offline eingetragener Artikel hat bis dahin eine vorläufige ID; was mit ihm passiert (abhaken, entfernen), findet beim Senden den Artikel über den Namen. Netzfehler und 5xx werden wiederholt, 404 („gibt es nicht mehr“) gilt als erledigt. Oben steht „Offline“ und wie viele Änderungen warten bzw. „Wird gesendet …“.
- Mit Netz: eigene Artikel umbenennen oder löschen (ohne Netz kommt sofort „Keine Verbindung zum Server“), Anmelden.

**Einkaufsliste nach Laden** *(Phase 11, 2026-10-21)*

Wunsch: Die Liste soll erkennen, was in den Supermarkt, die Drogerie, den Baumarkt oder online gehört, im Supermarkt Blöcke entlang des Laufwegs bilden (Obst und Gemüse zuerst, dann Trockenes, dann Kühlung) und sich von Hand umsortieren lassen. Entschieden habe ich (Claude) die Einzelheiten, während der Nutzer unterwegs war; sie stehen zur Prüfung.

- Läden: Supermarkt, Drogerie, Baumarkt, Online (feste Reihenfolge). Bereiche im Supermarkt in dieser Reihenfolge: Obst & Gemüse, Brot & Backwaren, Vorrat (Nudeln, Reis, Konserven, Öl, Gewürze, Müsli, Aufstriche, Kaffee, Tee), Süßes & Snacks, Getränke, Haushalt & Tier (Müllbeutel, Folie, Kerzen, Batterien, Tierfutter), Kühlung (Milchprodukte, Käse, Wurst, Fleisch, Fisch, Eier), Tiefkühl, Sonstiges. Hygiene, Putz- und Waschmittel, Papier und Babybedarf gehören zur Drogerie.
- Automatische Zuordnung nach festen Regeln im Frontend (`pages/shopping/areas.ts`, kein externer Dienst): Stichwörter auf Deutsch und Englisch im Namen (klein, ohne Umlautpunkte). Gewinnt das Stichwort, das am weitesten hinten endet, bei Gleichstand das längere; so zählt das letzte Wort eines zusammengesetzten Worts („Milchschokolade“ → Süßes, „Orangensaft“ → Getränke). Stichwörter bis drei Buchstaben nur am Wortende („Kräutertee“, nicht „Teelichter“). „TK“, „Tiefkühl…“, „tiefgekühlt“, „gefroren“ und „frozen“ an beliebiger Stelle (als eigenes Wort bzw. Wortanfang) → Tiefkühl (seit dem Feinschliff 2026-11-04, vorher nur am Anfang). Ohne Stichwort entscheidet das Symbol, sonst „Sonstiges“. Die Regeln greifen bei jeder Anzeige, verbesserte Regeln gelten also auch für alte Artikel.
- Symbol beim Eintragen: Findet sich keins zum Namen, bekommt ein Artikel für einen anderen Laden das Symbol des Ladens (Drogerie: Lotionflasche, Baumarkt: Werkzeugkasten, Online: Paket) statt der Einkaufstüten.
- Anzeige: offene Artikel nach Laden, im Supermarkt nach Bereich mit Symbol und Name als Überschrift. Laden-Überschriften nur, wenn nicht alles aus dem Supermarkt kommt; die Überschrift „Sonstiges“ entfällt, wenn sie der einzige Bereich ist. Die Bereiche fließen in Spalten (am Display nebeneinander, am Handy untereinander). Abgehakte stehen wie bisher ungeordnet darunter. Die Kachel auf „Heute“ bleibt in der Reihenfolge des Eintragens.
- „Ordnen“ (ohne Eltern-PIN): Pfeile ↑/↓ je Artikel ändern die Reihenfolge innerhalb des Bereichs; ein Knopf mit dem Symbol des Bereichs öffnet „Wo gibt es …?“ mit allen Bereichen und Läden. Wer den automatischen Bereich wählt, gibt den Artikel an die Regeln zurück. Beim Ordnen wird nicht abgehakt; „Fertig“ beendet es.
- Gespeichert am Artikel (`shopping_items.area`, `shopping_items.position`), damit er beim nächsten Eintragen wieder an derselben Stelle landet. Verschieben in einen anderen Bereich setzt den Platz zurück (hinten). Ohne Platz kommt ein Artikel nach den sortierten in der Reihenfolge des Eintragens.
- API: `PUT /api/shopping/items/{id}/area` (`area` oder `null` = automatisch), `PUT /api/shopping/order` (`ids` eines Bereichs in neuer Reihenfolge, höchstens 500, Unbekanntes wird übergangen). Die Liste liefert `area` und `position` mit.
- Offline: Verschieben und Ordnen laufen über dieselbe Warteschlange wie das Abhaken (Phase 10), auch für offline Eingetragenes.
- Nur ein Laden (Feinschliff 2026-11-04): Mit Artikeln für mehr als einen Laden stehen über der Liste Knöpfe „Alle“ und je Laden (Symbol, Name, Anzahl). Die Wahl gilt je Gerät (localStorage); ist im gewählten Laden nichts mehr offen, stehen wieder alle da.
- Rezept-Herkunft (Feinschliff 2026-11-04): `shopping_items.recipes` (Text, z. B. „Chili, Lasagne“) gilt wie `note` nur, solange der Artikel auf der Liste steht. `POST /api/shopping/list` nimmt `recipes` (Liste von Rezeptnamen) und hängt neue an; die Liste liefert `recipes` mit, angezeigt mit Buch-Symbol. Beim Übernehmen der Zutaten gilt als derselbe Artikel (`pages/shopping/match.ts`): gleicher Name, oder ein Name aus einem Wort entspricht dem letzten Wort des anderen bis auf Mehrzahl („Zwiebeln“) oder Form („…schoten“, „…zehen“), und beide landen im selben Bereich („gehackte Tomaten“ ≠ „Tomaten“, „Spinat TK“ ≠ „Spinat“). Dann geht die Zutat an den vorhandenen Eintrag, dessen Name, Symbol und Hinweis bleiben.

**Rezepte** *(Phase 9, entschieden am 2026-10-12)*

Aus einer kleinen Rezeptsammlung soll sich der Essensplan füllen lassen.

- Ein Rezept gehört zu einem Gericht des Essensplans: Zutaten (je eine Zeile, Menge im Text, z. B. „ca. 600 g Pellkartoffeln“) und Schritte (je einer Zeile). Gerichte ohne beides sind einfach Gerichte wie bisher. Eine Bewertung mit 1–5 Sternen je Gericht für die ganze Familie (keine Bewertung je Kind); ein Tipp auf den gesetzten Stern nimmt sie zurück.
- Seite „Rezepte“ unter „Essen“ (`/meals/recipes`): alle Gerichte mit Rezept alphabetisch mit Bild und Sternen. Alles **ohne Eltern-PIN**, wie der Essensplan.
- „Rezepte einfügen“: Text hineinkopieren, feste Regeln zerlegen ihn (kein externer Dienst): „1. Name“ beginnt ein Rezept, ein Zusatz in Klammern am Ende („(heute)“) fällt weg; „Zutaten“ und „Zubereitung“ (auch englisch, mit oder ohne Doppelpunkt) teilen es, ohne diese Überschriften ist alles Zubereitung; Aufzählungszeichen und Nummern vor Zeilen fallen weg. Nummerierte Schritte bleiben Schritte: Ein neues Rezept beginnt nur nach einer Leerzeile mit der nächsten Nummer und ohne Satzzeichen am Ende. Ohne Nummern ist der Text ein Rezept mit der ersten Zeile als Name. Eine Vorschau zeigt sofort, was erkannt wurde, und ob es das Gericht schon gibt (dann bekommt es das Rezept, Symbol, Foto und Bewertung bleiben). Grenzen: 50 Rezepte je Einfügen, je Rezept 60 Zutaten und 60 Schritte.
- Rezeptansicht (Dialog) zum Mitkochen: Zutaten links, nummerierte Schritte groß daneben, Sterne oben. Von hier: „Rezept bearbeiten“ (Zutaten und Schritte als Text, je eine Zeile; beides leer nimmt das Rezept weg), „Rezept löschen“ (rot, mit Rückfrage, schließt danach die Ansicht; nimmt Zutaten, Schritte und Portionen weg; stand das Gericht nie im Essensplan, z. B. nur eingefügt, wird es ganz gelöscht, sonst bliebe es unsichtbar in den Vorschlägen und beim Einfügen hieße es „Gericht gibt es schon“), „Name, Symbol, Foto“, aus dem Plan heraus „Anderes Gericht“.
- Im Essensplan, auf „Heute“ und in der Küchenansicht öffnet ein Tipp auf ein geplantes Gericht mit Rezept zuerst das Rezept; ohne Rezept wie bisher den Dialog zum Eintragen, dort führt „Rezept“ zum (noch leeren) Rezept.
- „Woche füllen“ (Knopf oben im Essensplan, ohne PIN): füllt in der gezeigten Woche die leeren Tage ab heute mit Gerichten aus der Rezeptsammlung, für das Abendessen (ist es abgeschaltet, die letzte geplante Mahlzeit). Geplantes bleibt. Gewicht je Bewertung: ohne Bewertung wie 3 Sterne; 1 Stern 0,25, 2 Sterne 1, 3 Sterne 3, 4 Sterne 5, 5 Sterne 8 (schlecht Bewertetes selten, aber nicht nie). Dasselbe Gericht frühestens nach 7 Tagen wieder (gerechnet mit allem, was rundherum geplant ist), solange die Sammlung reicht; sonst wenigstens nicht dasselbe wie vorher. Ohne Rezepte meldet es `meals.no_recipes`. Höchstens 14 Tage auf einmal.
- „Neu würfeln“: In der Rezeptansicht eines geplanten Tages ab heute ersetzt der Knopf das Gericht durch ein anderes aus der Sammlung (nach denselben Regeln).
- Zutaten auf die Einkaufsliste: „Auf die Einkaufsliste“ im Rezept und „Zutaten der Woche“ oben im Essensplan (Rezepte ab heute in der gezeigten Woche). Aus jeder Zutat wird ein Artikel: Eine Menge am Anfang (auch „2-3“, „1,5“, „½“, „ca.“) samt üblicher Einheit (g, kg, ml, l, EL, TL, Packung, Dose, Handvoll …, auch englisch) wird zum Hinweis, der Rest ist der Name („ca. 600 g Pellkartoffeln“ → Pellkartoffeln, „ca. 600 g“). Gleiche Namen werden zusammengefasst, die Mengen mit „+“ verbunden. Angehakt ist anfangs alles außer Vorräten (Salz, Pfeffer, Öl, Wasser, Zucker) und dem, was schon offen auf der Liste steht (dessen Hinweis bleibt). Das Symbol kommt wie beim Eintragen in die Einkaufsliste. Ideen: Zerlegen mit KI, Zutaten mit Menge und Einheit getrennt.
- Variante für einen Tag *(Feinschliff, 2026-10-12)*: In der Rezeptansicht eines geplanten Tages führt „Nur für diesen Tag ändern“ zu einer Variante, die nur für diesen Eintrag im Essensplan gilt; das Rezept des Gerichts bleibt unverändert. Sie besteht aus einer Notiz (bis 100 Zeichen, z. B. „mit Tofu statt Hähnchen“) und einer eigenen Fassung von Portionen, Zutaten und Schritten (anfangs das Rezept). Gleicht die Fassung dem Rezept oder ist sie leer, bleibt nur die Notiz. Mit Variante zeigt die Rezeptansicht des Tages die eigene Fassung mit Hinweis und Notiz; „Original anzeigen“ wechselt zum Rezept, „Variante entfernen“ nimmt Notiz und Fassung weg. Im Essensplan, auf „Heute“ und in der Küchenansicht steht unter dem Gericht ein Notizblock mit der Notiz (ohne Notiz „angepasst“). Ein Tipp auf ein Gericht mit Variante öffnet das Rezept, auch wenn das Gericht selbst keins hat. „Zutaten der Woche“ nimmt die Zutaten der Variante. Ein anderes Gericht am Tag (eintragen, „Neu würfeln“) nimmt die Variante weg, dasselbe Gericht noch einmal eingetragen nicht. Ohne Eltern-PIN; ist am Tag nichts (mehr) geplant, meldet der Server `meals.not_planned`.
- Portionen *(Feinschliff, 2026-10-12)*: Ein Rezept kann angeben, für wie viele Portionen (1–50) seine Mengen gelten; ohne Angabe gibt es keinen Umrechner. Beim Einfügen gibt eine Zeile wie „für 4 Personen“, „4 Portionen“, „Portionen: 4“, „Zutaten für 4 Personen“, „Serves 4“ oder „4 servings“ (auch als Zusatz in Klammern hinter dem Namen) die Portionen an, bei „4-6“ die erste Zahl. Ein Feld „Portionen für alle“ unter dem Text gilt für jedes Rezept ohne eigene Angabe; die Vorschau zeigt die Portionen je Rezept. „Rezept bearbeiten“ hat ein Feld dafür; ohne Zutaten und Schritte fallen auch die Portionen weg. In der Rezeptansicht rechnen −/+ über den Zutaten die Mengen um: nur die Menge am Anfang einer Zeile (wie beim Einkauf, auch Spannen und „½“), gerundet unter 1 auf Viertel (¼ ½ ¾, nie 0), bis 10 auf halbe, bis 50 auf ganze, darüber auf 5; Dezimalzeichen nach Sprache. Nur Anzeige, gespeichert wird nichts; „Auf die Einkaufsliste“ nimmt die umgerechneten Mengen. „Zutaten der Woche“ nimmt die Mengen, wie sie im Rezept stehen.

**Mealie** *(Phase 12, 2026-10-27)*

Wunsch: Rezepte aus [Mealie](https://mealie.io) nutzen, nebenbei auch weiter die eigenen. Entschieden mit dem Nutzer: Mealie-Rezepte erscheinen in FamQuest (nicht nur als Link), live verknüpft mit Zwischenspeicher; Zutaten auf die Einkaufsliste, „Woche füllen“ und die Suche beim Eintragen kennen sie. Die Einzelheiten habe ich (Claude) entschieden, während der Nutzer unterwegs war; sie stehen zur Prüfung.

- Elternbereich → Einstellungen → „Mealie“ (mit Eltern-PIN, gilt für die Familie): vier Modi. **Aus** (Standard, nur eigene Rezepte), **Nur Knopf** (ein Knopf „Mealie“ mit Koch-Symbol in der Navigationsleiste, sonst nichts), **Gemischt** (eigene und Mealie-Rezepte), **Nur Mealie** (Rezeptsammlung und „Woche füllen“ nur aus Mealie, ohne „Rezepte einfügen“). Dazu die Adresse und ein API-Token aus Mealie (Profil → API-Tokens); der Token wird mit `TOKEN_ENCRYPTION_KEY` verschlüsselt gespeichert und nie wieder ausgegeben. Speichern prüft die Verbindung (`/api/users/self`, dabei auch die Gruppe für die Adressen der Rezepte) und gleicht gleich ab. Anzeige: Anzahl der Rezepte, letzter Abgleich, Fehler des letzten Abgleichs; „Jetzt abgleichen“.
- FamQuest liest nur. Der Abgleich holt die Liste aller Rezepte und nur die geänderten neu (`updatedAt`), im Hintergrund alle 10 Minuten (`MEALIE_SYNC_MINUTES`, 0 = nur von Hand) und beim Öffnen eines Rezepts dieses eine. Gespeichert werden Name, Bild-Kennung, Bewertung, Portionen, Zutaten und Schritte (`mealie_recipes`); ist Mealie nicht erreichbar, gilt der letzte Stand.
- Jedes Mealie-Rezept bekommt ein Gericht (`dishes.mealie_auto`): Es steht in der Rezeptsammlung (mit Koch-Symbol), in den Vorschlägen beim Eintragen und bei „Woche füllen“. Ein gleichnamiges Gericht ohne eigenes Rezept wird dabei verknüpft; hat es ein eigenes Rezept, heißt das aus Mealie „… (Mealie)“. Der Name folgt Mealie, bis die Familie ihn in FamQuest ändert. Symbol: Teller, das Bild aus Mealie ersetzt es in der Anzeige (über den Server, `GET /api/mealie/images/{id}`), bis ein eigenes Foto kommt. Gelöscht wird es in Mealie (`dish.from_mealie`). Wird ein Rezept in Mealie gelöscht, verschwindet ein nie geplantes Gericht; ein geplantes bleibt mit dem letzten Stand als eigenem Rezept.
- Zutaten aus Mealie werden zu Zeilen wie bei eigenen Rezepten: Menge (unter 1 als ¼ ½ ¾, sonst Zahl mit Dezimalzeichen der Familiensprache), Abkürzung der Einheit (sonst ihr Name), Zutat, Notiz in Klammern („200 g Langkornreis (z. B. Parboiled)“). Nicht zerlegte Zutaten bleiben Text. Beim Übertragen auf die Einkaufsliste fällt ein Zusatz in Klammern am Ende weg (gilt auch für eigene Rezepte).
- Verknüpfen von Hand (ohne PIN): In der Rezeptansicht jedes eigenen Gerichts „Mit Mealie verknüpfen“ (Suche über die Mealie-Rezepte), z. B. „Hackbällchen mit Djuvec-Reis“ mit dem Djuvec-Reis aus Mealie; „Verknüpfung lösen“ bringt ein eigenes Rezept zurück, das dahinter gespeichert bleibt. `PUT /api/dishes/{id}/mealie` (`recipe_id` oder null).
- Rezeptansicht eines verknüpften Gerichts: Zutaten, Schritte und Portionen aus Mealie, Umrechner, „Auf die Einkaufsliste“, Sterne (Bewertung in FamQuest), Variante für einen Tag und „Neu würfeln“ wie gehabt. Statt „Rezept bearbeiten“/„Rezept löschen“ „In Mealie öffnen“ (Mealie in einem Rahmen über der Ansicht).
- „Woche füllen“: Gemischt nimmt eigene Rezepte und verknüpfte Gerichte, „Nur Mealie“ nur verknüpfte. Ohne Bewertung in FamQuest zählt die aus Mealie.
- Knopf „Mealie“ in der Navigationsleiste (in allen Modi außer „Aus“; am Handy nicht, dort ist die Leiste voll) und in der Kopfzeile der Küchenansicht: Mealie in einem Rahmen (`/mealie` bzw. als Ebene), dazu „Im Browser öffnen“. Angemeldet wird in Mealie selbst, einmal je Gerät; das geht nur, wenn FamQuest und Mealie unter derselben Domain laufen (z. B. `famquest.example.org` und `mealie.example.org`), sonst „Im Browser öffnen“. Auf `/mealie` startet der Bilderrahmen nicht nach Leerlauf (Tippen im Rahmen merkt FamQuest nicht).
- Schaltet die Familie Mealie aus, bleiben Verknüpfungen und Zwischenspeicher erhalten, nur unsichtbar: Gerichte aus Mealie fehlen in Vorschlägen und Sammlung, geplante bleiben im Plan (ohne Rezept). Wieder eingeschaltet ist alles wie vorher.
- Später: Anmeldung in Mealie ohne eigenes Login am Tablet (Single Sign-on), Rezepte nach Mealie zurückschreiben, Einkaufsliste mit Mealie abgleichen.

**Küchenansicht** *(Phase 8, entschieden am 2026-10-03)*

Für ein kleines Tablet in der Küche (8 Zoll, Querformat), auf dem „Heute“ zu voll wäre.

- Eigene Adresse `/kitchen`, ohne Navigationsleiste; am Tablet als Startseite festlegen. Im Elternbereich unter „Dieses Gerät“ führt ein Knopf dorthin. Läuft die Anmeldung ab, geht es nach dem Anmelden zurück in die Küchenansicht.
- Kopfzeile: Symbole der Seiten, Datum, Wetter, Uhr.
- Erste Seite „Termine und Essen“: heute (doppelt breit) und die nächsten vier Tage nebeneinander, je Tag oben die Termine (scrollen bei vollen Tagen), unten das Essen. Ein Tipp aufs Essen trägt ein oder ändert es, ein Tipp auf einen Termin zeigt die Details, **ohne Eltern-PIN** wie auf „Heute“.
- Weitere Seiten per Wisch nach links/rechts oder über die Symbole im Kopf: die aktuelle Routine der Kinder zum Abhaken, die Ansicht „Haushalt“ („Zu erledigen“ und Putzplan) und die Einkaufsliste.
- Nach zwei Minuten ohne Berührung steht wieder die erste Seite da.
- Kein Bilderrahmen. Im Nachtfenster des Bilderrahmens (Einstellung der Familie) zeigt auch die Küchenansicht den Nachtbildschirm (schwarz oder gedimmte Uhr); ein Tipp weckt sie, nach zwei Minuten Ruhe wird es wieder dunkel.
- Später denkbar: als App installierbar (Vollbild ohne Adressleiste) zusammen mit der PWA, Auswahl der Seiten je Gerät.

**Haushalt** *(Phase 7, entschieden am 2026-10-01)*

Die Aufgaben der Erwachsenen (eigene Spalten in „Aufgaben“, „Einer für alle“, Haushaltsvorlagen) hat im Alltag niemand abgehakt: Sie standen nur noch unter „Aufgaben“, und „heute fällig je Person“ passt nicht zu Hausarbeit. Sie werden durch einen Putzplan abgelöst; die Routinen der Kinder bleiben, wie sie sind.

- Putzplan: Jede Hausarbeit gehört dem Haushalt, nicht einer Person, und liegt in einem Raum, den die Eltern frei benennen („Bad oben“, „Bad unten“, „Garten“). Sie hat keinen Termin, sondern einen eigenen Abstand (Tage, Wochen, Monate, Jahre; bis drei Jahre). Die Uhr läuft ab der letzten Erledigung; ein geänderter Abstand zählt ebenfalls ab dort.
- Ampel: grün, solange weniger als 70 % des Abstands um sind; gelb ab 70 %, aber frühestens 14 Tage vor der Fälligkeit; rot, sobald der Abstand um ist. Überfälliges stapelt sich nicht: Eine Aufgabe ist einmal fällig („seit 5 Tagen“), nicht mehrfach verpasst. „Heute“ gilt in der Zeitzone der Familie.
- Ansicht „Haushalt“ (Besen) in der Navigationsleiste, **ohne Eltern-PIN** wie Essensplan und Einkaufsliste: sortiert nach Dringlichkeit („Jetzt dran“, „Bald dran“, „Hat noch Zeit“, „Heute erledigt“) oder nach Raum. Ein Tipp erledigt, ein weiterer am selben Tag nimmt es zurück.
- „Wer war's?“: Nach dem Erledigen erscheint für einige Sekunden eine Leiste mit den Avataren (Erwachsene zuerst) und „Rückgängig“. Die Angabe ist freiwillig; ohne sie gilt die Aufgabe trotzdem als erledigt. Sie ist die Grundlage für die faire Verteilung.
- Verwaltung im Elternbereich (Bereich „Haushalt“): Räume und Aufgaben anlegen, ändern, pausieren, löschen. Beim Anlegen wählen die Eltern den Stand („gerade erledigt“, „mittendrin“, „jetzt fällig“) oder ein Datum; „Zuletzt erledigt“ lässt sich auch später von Hand setzen (kein Tag in der Zukunft), damit eine Aufgabe nicht bei null anfängt. Liegt das Datum vor schon abgehakten Erledigungen, werden diese gelöscht.
- Einrichtungs-Assistent: Fragen zum Zuhause (Wohnung oder Haus, Zahl der Bäder, Garten, Balkon/Terrasse, Saugroboter, Spülmaschine, Trockner, Haustiere, Auto, Kamin/Ofen, Kinderzimmer, Papierkram und Technik) und zum Tempo (locker, normal, gründlich: streckt oder staucht alle Abstände auf gut lesbare Werte). Daraus entsteht ein Vorschlag aus rund 60 Vorlagen. Damit er niemanden erschlägt, ist nur das Mindeste angehakt (je nach Zuhause etwa 10 bis 20 Aufgaben); alles andere wählen die Eltern dazu. Geputzt wird je Raum am Stück („Bad putzen“, „Küche gründlich putzen“); eigene Aufgaben gibt es nur für das, was seltener dran ist (z. B. „Abflüsse reinigen“). Was sich von allein ergibt (Müll rausbringen, Tonnen rausstellen), wird nicht vorgeschlagen; Gießen, Wäsche und Auto sind nicht vorgewählt. Mit Saugroboter wird aus „Staubsaugen“ das Leeren und Pflegen des Roboters plus „Ecken und Treppe saugen“. Der Assistent verteilt den Start über die Abstände, damit nicht alles am selben Tag fällig wird, und lässt sich erneut ausführen: Vorhandene Räume und Aufgaben bleiben unangetastet.
- Kachel „Haushalt“ auf „Heute“ (neben Routine und Einkauf, per Zahnrad abschaltbar): was offen in „Zu erledigen“ steht und was im Putzplan rot oder gelb ist, das Dringendste zuerst, zusammen höchstens zwei (je eine Zeile, der Rest als „+3 weitere“), damit die Woche darunter Platz behält. Ein Tipp erledigt, die Leiste „Wer war's?“ erscheint wie in der Ansicht „Haushalt“ und nimmt den Tipp mit „Rückgängig“ zurück; Erledigtes verschwindet aus der Kachel. Ohne Rotes und Gelbes steht dort „Alles im grünen Bereich“.
- Unter „Aufgaben“ ersetzt eine Spalte „Haushalt“ die Spalten der Erwachsenen: rechts neben den Kindern, mit „Jetzt dran“, „Bald dran“ und „Heute erledigt“ als Karten zum Abhaken; Grünes zeigt nur die Ansicht „Haushalt“. Über der Spalte stehen die Ampel in Zahlen und die faire Verteilung. Die Spalte erscheint, sobald es einen Putzplan gibt; am Smartphone ist sie über das Besen-Symbol neben den Avataren wählbar.
- Aufgaben gibt es nur noch für Kinder (serverseitig geprüft); Haushaltsvorlagen und „Haushalt: mehrere auswählen“ im Abschnitt „Aufgaben“ entfallen, dort verweist ein Hinweis auf den Bereich „Haushalt“. Ein Kind kann erst zum Erwachsenen werden, wenn es keine Aufgaben und Routinen mehr hat. „Einer für alle“ bleibt für Geschwister.
- Alte Erwachsenen-Aufgaben werden nicht in den Putzplan übernommen: Die Migration löscht Aufgaben, die ausschließlich Erwachsenen zugeordnet sind (samt Erledigungen), und entfernt bei gemischten Aufgaben die Zuordnung der Erwachsenen. Punktebuchungen bleiben.
- „Zu erledigen“: gemeinsame Liste für Einmaliges ohne Person und Termin („Hühnerfutter holen“), oben in der Ansicht „Haushalt“. Eintippen (Symbol wird aus dem Text vorgeschlagen und ist änderbar), ändern (Stift an offenen Einträgen: Text und Symbol), abhaken und streichen **ohne Eltern-PIN**; dasselbe steht nicht zweimal offen auf der Liste. Ein Tipp hakt ab, danach erscheint „Wer war's?“ wie im Putzplan; Abgehaktes bleibt bis zum Ende des Tages (Zeitzone der Familie) durchgestrichen stehen, ein weiterer Tipp nimmt es zurück. Offenes steht außerdem in der Kachel „Haushalt“ auf „Heute“ (vor dem Putzplan) und oben in der Haushalt-Spalte unter „Aufgaben“; Kachel und Spalte erscheinen auch ohne Putzplan, sobald etwas auf der Liste steht.
- „Kommt wieder“: Der Knopf an einem Eintrag führt in den Elternbereich (mit Eltern-PIN) und öffnet den Editor für eine neue Hausarbeit, Titel und Symbol vorausgefüllt; die Eltern wählen Raum und Abstand. Mit dem Speichern verlässt ein offener Eintrag die Liste (Stand der neuen Aufgabe: „jetzt fällig“); ein schon abgehakter bleibt bis zum Tagesende stehen (Stand: „gerade erledigt“). Ohne Raum im Putzplan weist ein Hinweis darauf hin, zuerst einen anzulegen.
- Bewusst nicht: Zuweisung an Personen, Aufwandspunkte, Tägliches wie Kochen. Später denkbar: saisonale Aufgaben (Rasen nur im Sommer), Urlaubsmodus, Reihenfolge der Räume.

**Symbole für Termine** *(Einschub zu Phase 2, entschieden am 2026-09-28)*

Kinder, die nicht lesen können, erkennen ihre Termine im Kalender sonst nicht. Deshalb bekommen Termine ein Symbol, wenn ein festgelegter Begriff im Titel steht (z. B. „Judo“ → Judoanzug, „Kinderturnen“ → Turnen).

- Die Eltern legen die Begriffe für die ganze Familie im Elternbereich unter „Kalender & Wetter“ fest: je Eintrag ein Symbol und ein oder mehrere Begriffe. Rund 20 Vorschläge (Turnen, Judo, Reiten, Schwimmen, Fußball, Musikschule, Verabredung, Geburtstag, Oma & Opa, Kita, Arzt, Zahnarzt …) lassen sich ankreuzen und danach ändern; eigene Einträge sind jederzeit möglich.
- Verglichen wird ohne Groß-/Kleinschreibung und Akzente, auch als Wortteil („Turnen“ passt zu „Kinderturnen“). Begriffe bis drei Buchstaben zählen nur als ganzes Wort (mit Plural-s), damit „Opa“ nicht in „Europa“ passt. Passen mehrere, gewinnt der längste („Zahnarzt“ vor „Arzt“).
- Ob die Termine einer Person Symbole bekommen, ist ein Schalter an der Person: Standard an bei Kindern, aus bei Erwachsenen; für ältere Kinder einfach ausschalten. Ein Termin bekommt das Symbol, wenn eine seiner Personen es an hat; Familientermine, wenn es bei irgendjemandem an ist.
- Das Symbol erscheint überall, wo Termine stehen: Kalender, Wochen-Dashboard „Heute“, Termindetails und Einblendung im Bilderrahmen. Die Zuordnung macht der Server.

**Termine ändern** *(Phase 13, entschieden am 2026-10-31)*

- Termine lassen sich in FamQuest anlegen, bearbeiten und löschen, nur mit der Eltern-PIN (serverseitig geprüft), damit Kinder nichts aus Versehen ändern. Berechtigung `calendar.events` zusätzlich zu `calendar.readonly`; ältere Verbindungen lesen weiter und zeigen im Elternbereich „Neu verbinden“.
- Angeboten werden nur angezeigte Kalender mit Rolle `owner` oder `writer`. Das **+** steht in der Kalenderansicht und im Kopf von „Heute“ und Küchenansicht, „Bearbeiten“ und „Löschen“ in den Termindetails (auch auf „Heute“); in der Küchenansicht lassen sich vorhandene Termine nur ansehen.
- Bei Serien gilt alles nur für das eine Vorkommen, neue Serien gibt es nicht; ganze Serien bearbeitet man am Handy.
- Geändert wird nur, was sich geändert hat, damit gekürzte oder von HTML befreite Beschreibungen das Original bei Google nicht überschreiben.
- Steht ein Termin in mehreren Kalendern, gilt die Aktion für alle beschreibbaren Kopien; sie schlägt nur fehl, wenn keine klappt (bei Einladungen darf nur die einladende Person ändern).
- Bewusst nicht: Termin in einen anderen Kalender verschieben, Gäste, Erinnerungen. Eigene Sync-Skripte zwischen Kalendern liegen außerhalb von FamQuest.

**Personen nach Terminfarbe** *(Phase 13, entschieden am 2026-10-31)*

Manche Familien pflegen alle Termine in einem Kalender und erkennen die Person an der Farbe. Damit das ohne Hilfskalender geht:

- Die Terminfarbe von Google (`colorId` 1–11) wird mit jedem Termin gespeichert.
- Im Elternbereich lässt sich je angezeigtem Kalender unter „Farben zuordnen“ jede Farbe einer Person zuordnen oder ausblenden. Eine Person kann mehrere Farben haben. Termine ohne Farbe oder ohne Zuordnung gehören der Person des Kalenders bzw. der Familie.
- Die Regeln gelten beim Anzeigen, Änderungen wirken sofort und ohne neuen Abruf. Ausgeblendete Termine fehlen überall, wo Termine stehen.
- Ist einer Farbe mindestens eine Person zugeordnet, fragt das Terminformular „Für wen?“ und schreibt die Wahl als Farbe zurück: bei mehreren Farben die kleinste Nummer, für die Person des Kalenders wird die Farbe entfernt. Gehört der Termin der Person schon (z. B. zweite Farbe), bleibt die Farbe unverändert.

**Kalender per Link** *(Phase 19, entschieden am 2026-12-18)*

- Neben Google lassen sich Kalender per iCal-Link abonnieren (`webcal://` wird `https://`), nur lesend: geteilte iCloud-Kalender, Untis-Stundenpläne, Outlook, Nextcloud, Vereine. Eltern fügen den Link mit PIN unter „Kalender & Wetter → Kalender“ ein, optional mit Namen (sonst `X-WR-CALNAME`, sonst der Host) und einer Person oder der Familie.
- Der Link wird beim Anlegen sofort abgerufen und geprüft; ungültige, nicht erreichbare oder nicht lesbare Links werden nicht gespeichert (Fehlercodes `calendar.feed_*`). Derselbe Link nur einmal. Nicht in der Demo.
- Der Link gilt als Geheimnis: verschlüsselt gespeichert (braucht `TOKEN_ENCRYPTION_KEY`), angezeigt und protokolliert wird nur der Host. Höchstens 10 MB, 20 s Zeitlimit.
- Abgleich mit dem Kalender-Abgleich im Hintergrund, höchstens alle 15 Minuten (nach einem Fehler beim nächsten Durchlauf), derselbe Zeitraum wie bei Google. Serien werden zu einzelnen Vorkommen aufgelöst (RRULE, EXDATE, geänderte Einzeltermine), abgesagte fehlen, Uhrzeiten ohne Zeitzone gelten in der Zeitzone der Familie. Bei Fehlern bleiben die zuletzt geladenen Termine sichtbar.
- Abonnierte Termine sind nicht bearbeitbar und haben keine Terminfarben.

**iCloud per CalDAV** *(Phase 19, Etappe 2, umgesetzt in 2.0)*

- Eltern verbinden mit PIN unter „Kalender & Wetter → Kalender“ ein CalDAV-Konto: Apple-ID und app-spezifisches Passwort, Server `https://caldav.icloud.com/`; unter „Anderer CalDAV-Server“ auch Nextcloud und Co. Die Anmeldung wird sofort geprüft (Principal → Calendar-Home → Kalender mit VEVENT), Fehlercodes `calendar.caldav_*`. Dasselbe Konto (Server + Benutzername) nur einmal; erneutes Verbinden ersetzt das Passwort. Nicht in der Demo.
- Das Passwort wird verschlüsselt gespeichert (`TOKEN_ENCRYPTION_KEY`). Weist der Server es ab (401), steht die Verbindung auf „neu anmelden“, und der Elternbereich bittet um ein neues Passwort.
- Abgleich im Hintergrund wie bei Google; Termine werden nur neu geholt, wenn sich das CTag bzw. der Sync-Token des Kalenders geändert hat, spätestens alle 6 Stunden. Weiterleitungen werden mit Anmeldung verfolgt, nie von https nach http.
- Anlegen, Ändern und Löschen mit Eltern-PIN in Kalendern mit Schreibrecht, wie bei Google: bei Serien nur das einzelne Vorkommen (geändertes Vorkommen mit RECURRENCE-ID bzw. EXDATE), Konflikte (412) werden als `calendar.caldav_conflict` gemeldet. Terminfarben gibt es bei CalDAV nicht.

**Stundenplan je Kind** *(Phase 19, Etappe 3, umgesetzt in 2.0)*

- Eigener Kasten „Stundenplan per Link abonnieren“ im Elternbereich (ohne „Familie“, das erste Kind vorgewählt); abonnierte Stundenpläne stehen dort und nicht bei den Kalendern. Außerdem lässt sich jeder Kalender, der einer Person gehört, auf „als Stundenplan zeigen“ stellen (`calendars.timetable`); ohne Person geht das nicht (`calendar.timetable_needs_member`).
- Stundenplan-Kalender erscheinen nicht in Kalenderansicht, „Heute“, Küchenansicht, Bilderrahmen, ICS-/JSON-Ausgabe und Kalender-Bon und lassen sich nicht beschreiben.
- Gibt es mindestens einen, zeigt die Navigationsleiste einen Rucksack (`/timetable`). Bei mehreren Personen mit Stundenplan zuerst die Auswahl mit Avatar, sonst direkt die Woche (`/timetable/:id`): Montag bis Freitag, Samstag und Sonntag nur mit Stunden, heute hervorgehoben, laufende Stunde mit „Jetzt“, Uhrzeit und Raum, Termin-Symbole wie im Kalender, Wochen blättern. Ohne Eltern-PIN.

**Schnittstellen** *(Phase 14, entschieden am 2026-11-12, zur Prüfung)*

- Andere Programme (Bon-Drucker, Home Assistant) melden sich mit einem API-Schlüssel an (`Authorization: Bearer fq_…`), nicht mit Session und CSRF-Token. Schlüssel legen die Eltern mit PIN im Elternbereich unter „Kalender & Wetter → Schnittstellen“ an; jeder hat einen Namen und ein Recht („nur lesen“ oder „lesen und eintragen“). Der Schlüssel erscheint nur einmal, gespeichert wird sein SHA-256-Hash. Nicht in der Demo.
- Die Schnittstelle liegt unter `/api/v1` und bleibt über Versionen stabil: Einkaufsliste (JSON und Bon-Text mit fester Breite, nach Laden und Laufweg), Artikel eintragen und abhaken, „Zu erledigen“ lesen, eintragen und abhaken, Übersicht von heute (Einkauf, Haushalt, Essen, Termine, Aufgaben und Punkte je Person). Schreiben kann sie nur, was am Display ohne Eltern-PIN geht.
- Bereiche der Einkaufsliste: Die Regeln (Stichwörter, Symbole) stehen in `frontend/src/pages/shopping/area-rules.json`; das Backend liest dieselbe Datei (im Image kopiert), damit Bon und Display gleich ordnen.
- Bon-Drucker: FamQuest druckt nicht selbst. Die Eltern tragen eine Adresse und die Breite des Bons ein (32, 42 oder 48 Zeichen); „Drucken“ auf der Einkaufsliste (ohne PIN) schickt per POST den fertigen Text und die Artikel als JSON dorthin. Die Adresse darf im Heimnetz liegen und lässt sich deshalb nur mit PIN und nicht in der Demo ändern.
- Druck-Apps: seit Phase 16 mehrere, siehe „Druckmodul“. Per Sprache druckt Home Assistant über `POST /api/v1/shopping/print` (Skript, Alexa-Routine).
- Temperatur: Die Eltern wählen unter „Wetter“ °C oder °F (`families.weather_unit`, gilt für die ganze Familie). Open-Meteo liefert immer Celsius, umgerechnet wird beim Ausliefern, damit sich alle denselben Zwischenspeicher teilen.
- Home Assistant: über die RESTful-Integration (Sensoren aus der Übersicht) und `rest_command`, Beispiele in der README. Eine eigene HA-Integration (z. B. Einkaufsliste als To-do-Liste) bleibt eine Idee.

**Kalender im Bilderrahmen** *(Phase 14, entschieden am 2026-11-12, zur Prüfung)*

- In bis zu sechs Zeitfenstern (z. B. Frühstück, Abendessen; auch über Mitternacht, Zeitzone der Familie) zeigt der Bilderrahmen den Kalender statt Fotos; außerhalb davon auf Wunsch nach 3, 5, 10 oder 20 Fotos einmal für die Anzeigedauer eines Fotos.
- Ansicht „nur heute“ oder „heute und die nächsten Tage“ (wie die Küchenansicht), jeweils mit Terminen und Essen, oben Datum, Wetter und Uhr; ohne Einblendungen. Das Nachtfenster geht vor, ein Tipp führt zu „Heute“.
- Ob jemand vor dem Display steht, erkennt FamQuest nicht; das bleibt Sache des Geräts (z. B. Bewegungserkennung von Fully Kiosk).

**Begleiter-Tier** *(Phase 15, entschieden am 2026-11-17, veröffentlicht mit 1.6)*

- Jedes Kind sucht sich am Display ein eigenes Tier aus (15 Arten: Katze, Hund, Fuchs, Drache, Einhorn, Pferd, Schneeleopard, Giraffe, Schildkröte, Hai, Delfin, Panda, Hase, Pinguin, Koala), ohne Eltern-PIN; ein Name ist freiwillig. Die Art steht danach fest, neu aussuchen lassen geht nur im Elternbereich (gekauftes Zubehör bleibt).
- Eigenes Symbol „Tier“ (Pfote) in der Navigationsleiste; bei einem Kind direkt dessen Tier, bei mehreren erst das Kind antippen. Klein neben dem Kind in „Aufgaben“ hüpft das Tier bei jeder Erledigung sofort mit einem Herz.
- Futter: Jede heute selbst erledigte Aufgabe (auch Extras und optionale Schritte) ist eine Portion Lieblingsfutter. Neue Portionen frisst das Tier mit Herzen, alle drei Portionen macht es ein Häufchen zum Wegtippen. Ist alles erledigt, was heute zählt, gibt es Konfetti und das Tier tanzt.
- Hunger: Solange heute noch etwas offen ist, das zählt, schwebt über dem Tier eine Denkblase mit dem Lieblingsfutter (beim Ei ein Stern), ohne Portion bettelt es sichtbar; ein Tipp auf die Blase öffnet die Aufgaben des Kindes. Das Ei frisst nicht, sondern wackelt kräftig, leuchtet auf und lässt Herzen steigen (bei jeder Portion und jedem Tipp).
- Keine Strafe: Das Tier stirbt nicht, wird nicht krank und schrumpft nicht. Ist heute nichts zu tun, schläft es nur (Zzz).
- Wachstum nach Pflegetagen (Tage mit mindestens einer Erledigung seit dem Aussuchen, Zeitzone der Familie): Ei (mit Riss ab Tag 1), Baby in der Eierschale ab 2, Kind ab 12, Teenager ab 25 (trägt Kopfhörer, mit Kopfschmuck um den Hals), groß ab 42 Tagen. Kunststücke lernt es je Stufe zwei, schon als Baby (Pirouette 4, Salto 8, Tanzen 16, Seifenblasen 20, Regenbogen 29, Feuerwerk 35, Raketenflug 50, Zaubern 60); ein Tier soll rund zwei Monate tägliche Pflege tragen. Es zeigt sie auf Tipp und zwischendurch von selbst. Pfoten zeigen den Weg zum nächsten Ereignis: eine neue Stufe (Tier am Ende) oder ein neues Kunststück (Geschenk am Ende). Was nach Tag 60 kommt, ist offen (Weiterentwicklung im Alltag); Idee: Tier-Album, das große Tier zieht ins Album um und das Kind zieht ein neues Ei auf.
- Zubehör mit Punkten (16 Teile für Kopf, Gesicht, Spielzeug und Umgebung, 15–80 Punkte), am Display ohne PIN wie das Einlösen; gebucht als `PointTransaction` der Art `companion_item`. Je Platz trägt das Tier ein Teil, An- und Ablegen per Tipp.
- Modus je Kind im Elternbereich unter „Belohnungen“: Tier und Belohnungen (Standard), nur Tier (das Geschenk verschwindet für dieses Kind) oder nur Belohnungen (kein Tier).
- Gezeichnet mit dem gebündelten Emoji-Set und eigenen Animationen (CSS, „Bewegung reduzieren“ wird beachtet), ohne 3D und ohne Text, den ein Kind lesen muss.
- Testmodus für Eltern: `/companion?test=1` zeigt einen Kasten, der Pflegetage, Portionen und „alles erledigt“ nur in der Anzeige verstellt (nichts wird gespeichert; Zubehör kaufen und Umbenennen bleiben echt).

**Pixel-Tiere** *(Phase 18, entschieden am 2026-12-16, veröffentlicht mit 1.9)*

- Die Tiere kommen aus dem Pack „Cozy Pixel Animals“ (CC0), nicht aus dem Emoji-Set: 30 Arten (Katze, Hund, Pferd, Hase, Fuchs, Roter Panda, Panda, Koala, Igel, Hamster, Capybara, Otter, Axolotl, Ente, Schwein, Schaf, Alpaka, Reh, Elefant, Giraffe, Löwe, Tiger, Schneeleopard, Eisbär, Pinguin, Eule, Schildkröte, Delfin, Hai, Narwal). `scripts/pixel_animals.py` schneidet aus dem Pack je Tier ein kleines Sheet (Stehen, Laufen, Rennen, Sitzen, Schlafen, Fressen, Freuen; vier Richtungen); das Pack selbst liegt nicht im Repo. Kampf, Verletzt und Tod werden nicht genutzt.
- Drache und Einhorn gibt es im Pack nicht: Bestehende Tiere dieser Arten bleiben als Emoji, neu aussuchen lassen sie sich nicht mehr.
- Ansicht von der Seite; Pinguin, Eule und Koala schauen im Stand nach vorn. Das Tier spaziert über die Wiese, setzt sich, spielt mit seinem Spielzeug (das hüpft mit), wartet bei Hunger still, schläft ohne Aufgaben (auf dem Schlafplatz, wenn es einen hat) und freut sich, wenn alles erledigt ist.
- Wachsen: je Stufe größer; Baby und Kind als Jungtier, wo das Pack eines hat (Kätzchen, Pinguinküken, Entlein, Ferkel, Lamm, Kitz, Babyelefant; das Pony fürs Pferd wirkte fremd). Hat das Tier seit dem letzten Blick (je Gerät) eine Stufe erreicht, wächst es mit Glitzern. Das Ei ist im Pixel-Stil gezeichnet.
- Kunststücke mit eigener Choreografie: Pirouette (schnell links/rechts), Sprung, Tanzen (freuen und im Takt umdrehen), Wettrennen quer über die Wiese statt Raketenflug, die übrigen mit Freu-Animation und Effekten.
- Zubehör: kein Kopfschmuck und keine Brillen für Pixel-Tiere (im Laden ausgeblendet, bereits gekaufte bleiben für Emoji-Tiere). Neu: Wollknäuel und Frisbee (Spielzeug) und der Platz „Schlafplatz“ mit Körbchen, Zelt und Bettchen.

**Druckmodul** *(Phase 16, entschieden am 2026-12-04, veröffentlicht mit 1.6)*

- Kalenderwoche drucken: Knopf „Woche drucken“ in der Kalenderansicht (ohne PIN, wie die Einkaufsliste) schickt die gezeigte Woche an den Bon-Drucker (`kind: calendar_week` mit Text fester Breite, Markup `# Woche 49` / `## Montag, 30.11.` / `- 08:00 Termin (Person)` und den Tagen als Daten). Personen wie in FamQuest zugeordnet (Kalender, Terminfarbe, Familie), Feiertage, Tage ohne Termine als „frei“.
- Druck-Apps: bis zu sechs Webseiten (Name, Adresse, Symbol aus einer festen Auswahl; `families.print_apps`), z. B. Etiketten und Pferdekarten der Druckstation. Am Display je ein Symbol in der Navigationsleiste (eine App: ihr Symbol und Name; mehrere: Drucker mit Auswahl, nicht am Handy) und oben in der Küchenansicht. Geöffnet wird eingebettet als eigene Seite (`/apps/N`), nie als Pop-up, weil Kiosk-Browser wie Fully Kiosk keine neuen Fenster öffnen. Braucht die App einen Schlüssel, steht er in ihrer Adresse (`?key=…`). Läuft FamQuest über https und die App nur über http, erklärt die Seite das, statt einen leeren Rahmen zu zeigen.
- Home Assistant: `/api/v1/calendar/week` (JSON mit Personennamen, `offset`, `member`), `/api/v1/calendar/receipt` (Text oder Markup), `POST /api/v1/calendar/print` (Schreibrecht, z. B. sonntags die nächste Woche) und `/api/v1/calendar.ics` als Abo für „Remote Calendar“ (Personen in Klammern im Titel und als CATEGORIES, je Person mit `member`). Nur beim Abo darf der Schlüssel als `?key=…` in der Adresse stehen, weil Kalender-Programme keine Header schicken.

**Mehrere Familien** *(Phase 17, entschieden am 2026-12-15, veröffentlicht mit 1.7)*

- Mehrere Familien auf einer Installation unter derselben Adresse; das Login entscheidet die Familie (keine Subdomains). Ohne `MULTI_FAMILY=true` bleibt es bei genau einer Familie wie bisher.
- Eine zentrale Kontenliste ordnet E-Mail-Adressen den Familien zu. Jede Familie hat ihre eigene Datenbank auf demselben PostgreSQL (harte Trennung); Passwörter, Sessions und alle Daten liegen dort. Die bestehende Datenbank wird die erste Familie, ohne Umkopieren.
- Je Familie getrennt: Migrationen beim Start, Kalender- und Mealie-Abgleich im Hintergrund, Uploads, API-Schlüssel (der Schlüssel trägt die Familie; bisherige gelten für die erste).
- Verwaltung nur für den Betreiber (Elternbereich der ersten Familie): Familien sehen, per Einladungslink anlegen (die neue Familie richtet sich selbst ein wie beim ersten Start), sperren. Registrierung bleibt gesperrt.
- Umsetzung Etappe 1: zentrale Datenbank `<POSTGRES_DB>_central` (Familien, Konten), weitere Familien in `<POSTGRES_DB>_f<Nummer>`; Session-Cookies weiterer Familien beginnen mit `f<Nummer>.`, API-Schlüssel mit `fq<Nummer>_` (ohne Kennung: erste Familie); Uploads unter `uploads/f<Nummer>/`; Migrationen beim Start per `python -m app.cli migrate`; Familien anlegen und sperren per Kommandozeile (`add-family`, `suspend`).
- Umsetzung Etappe 2: Abschnitt „Familien“ unter Einstellungen im Elternbereich, nur für den Admin der ersten Familie (`operator` in `/auth/me`): Liste mit Status (eingerichtet, wartet mit Ablaufdatum des Links, gesperrt), „Familie anlegen“ mit Einladungslink zum Kopieren, „Neuer Link“ für noch nicht eingerichtete Familien, Sperren mit Rückfrage und Entsperren. Seit 2.0.2 auch Löschen (Konten, Datenbank, Uploads; nur mit eingetipptem Namen, nicht die erste Familie).
- Umsetzung Etappe 3: `scripts/backup.sh` sichert zusätzlich die zentrale Liste und jede weitere Familie als eigene Datei; eine einzelne Familie lässt sich mit ihrem Dump und `uploads/f<Nummer>` zurückholen (README). Ein neuer Familienname im Elternbereich landet auch in der Übersicht des Betreibers.
- Etappe 4 (aus Issue #1): **Apps & Links** – die Druck-Apps heißen jetzt allgemein Apps (`/api/apps`, Spalte `families.apps`, bis zu acht, mehr Symbole), eigener Abschnitt unter „Einstellungen“; mehrere teilen sich in der Leiste ein Puzzle-Symbol. Nach fünf Minuten ohne Eingabe geht es von einer App zurück zu „Heute“ (Küchenansicht: die App schließt sich); ein Tipp in den Rahmen zählt über `blur` als Eingabe. **Abendmodus** – Schalter für die Familie (`/api/evening`); der Server rechnet in der Zeitzone der Familie: ab Sonnenuntergang (Open-Meteo, sonst 19:00) bis zum Ende des Nachtfensters des Bilderrahmens, wenn dessen Nachtmodus an ist, sonst 06:00. Am Display liegt dann eine warme, leicht dunkle Ebene über allem (Tippen geht durch); je Gerät abschaltbar unter „Dieses Gerät“.

## 3. Setup, Anmeldung und Familienmitglieder

**First-Run-Setup**

```
Kein Benutzer vorhanden → Setup-Seite → Admin angelegt, Familie initialisiert → Registrierung deaktiviert
```

Beim allerersten Start zeigt die App eine Setup-Seite mit Sprache (vorausgewählt nach Browsersprache), Familienname, E-Mail und Passwort. Der erste Benutzer wird Administrator, die Familie wird angelegt, danach ist jede öffentliche Registrierung serverseitig gesperrt.

**Konten und Familienmitglieder sind getrennt**

- *User* = Login-Konto (E-Mail + Passwort). In Phase 1 gibt es nur den Admin; weitere Eltern-Konten kann der Admin optional anlegen.
- Passwort ändern (seit 2.0.2): im Elternbereich unter „Einstellungen → Konto“ mit dem bisherigen Passwort; auf Wunsch werden alle anderen Sessions des Kontos beendet. Nicht in der Demo.
- *FamilyMember* = Person im Haushalt, mit oder ohne Login. Kinder haben kein Passwort.
- Ein FamilyMember kann optional mit einem User verknüpft sein. So sind echte Kinder-Konten später möglich, ohne das Modell umzubauen.

**Kein Benutzerwechsel im Alltag**

- Das Wanddisplay bleibt dauerhaft angemeldet (lange, sichere Session).
- Es gibt keine Personenauswahl, kein „Wer bist du?“ und kein Umschalten zwischen Profilen, um Aufgaben zu erledigen. Wem eine Aufgabe gehört, ergibt sich aus der Personenspalte, in der sie steht.
- Nur der Elternbereich (Verwaltung und Einstellungen) ist zusätzlich durch eine Eltern-PIN geschützt, damit ein Kind nicht versehentlich Aufgaben oder Punkte ändert. Die PIN ist in den Einstellungen abschaltbar. Nach kurzer Inaktivität kehrt das Display zur Familienansicht zurück.

**Familienmitglieder**

Jede Person hat Name, Rolle, Farbe und Profilbild. Rollen in Phase 1: *Elternteil* und *Kind*. Rollen sind als erweiterbare Werte angelegt, nicht hart verdrahtet.

**Farben**

- Jede Person hat genau eine eigene Farbe. Vorgaben: Orange, Blau, Lila, Grün, Rot, Türkis, Gelb.
- Bereits vergebene Farben werden bei der Auswahl ausgegraut, damit keine Kollisionen entstehen.
- Die Farbe wird genutzt für Avatar-Ring, Aufgabenkarten, Fortschritt, Punkte, Benutzerkarten und später Kalendertermine.
- Die Farbpalette ist so gewählt, dass Text auf und neben der Farbe ausreichend Kontrast hat (WCAG AA).

**Profilbilder mit Cropper**

1. Foto auswählen (auch direkt von der Kamera am Smartphone)
2. Bild erscheint in einem quadratischen Bereich mit Kreis-Maske
3. Verschieben und zoomen per Touch und Maus
4. Bestätigen: Gespeichert wird ein quadratisches Bild (z. B. 512 × 512 px, WebP oder JPEG)

Im UI wird das Bild überall kreisförmig mit Farbring dargestellt. Ohne Foto zeigt der Avatar die Initiale auf der Personenfarbe.

## 4. Aufgaben, Routinen und Familienansicht

**Aufgabe**

| Feld | Pflicht | Hinweis |
| --- | --- | --- |
| Titel | ja | Freitext der Eltern |
| Icon | ja | aus der Icon-Library |
| Punktwert | ja | ganze Zahl ≥ 0 |
| Zugeordnete Person(en) | ja | eine oder mehrere; je Person eigener Status |
| Wiederholung | ja | siehe unten |
| Tagesabschnitt | nein | Morgen, Mittag, Nachmittag, Abend |
| Beschreibung | nein | in der Familienansicht nicht prominent |
| Farbe | nein | Standard = Personenfarbe |
| Aktiv | ja | inaktive Aufgaben erscheinen nicht mehr |
| Eltern prüfen | nein | Punkte erst nach Kontrolle durch die Eltern (z. B. „Zimmer aufgeräumt“) |
| Einer für alle | nein | bei mehreren Personen: eine Erledigung gilt für alle |
| Extra | nein | freiwillige Aufgabe außerhalb der Routinen (z. B. Tisch abräumen); eigener Block, Punkte ja, Tagesfortschritt nein |

Ist eine Aufgabe mehreren Personen zugeordnet, erledigt und punktet jede Person sie getrennt. Mit der Option **„Einer für alle“** (z. B. „Tisch decken“ bei Geschwistern) gilt sie dagegen für alle als erledigt, sobald eine zugeordnete Person sie erledigt hat; die anderen Spalten zeigen, wer es war. Die Punkte zählen für diese Person. Seit Phase 7 lassen sich Aufgaben nur noch Kindern zuordnen; die Hausarbeit der Erwachsenen steht im Putzplan.

**Routinen und Reihenfolge** *(nach dem Praxistest, Phase 3)*

Eine Routine gehört zu einem Kind, einem Tagesabschnitt und bestimmten Wochentagen und besteht aus nummerierten Schritten in fester Reihenfolge (z. B. morgens Mo–Fr: Zähne putzen → anziehen → Brotdose → Kuscheltier; morgens Sa–So nur Zähne putzen → anziehen; abends: 1–5, dazu 6 optional). Mehrere Routinen desselben Kindes und Tagesabschnitts sind Versionen; ihre Wochentage überschneiden sich nie. Schritte sind Aufgaben; ein Schritt kann **optional** sein (Punkte ja, Tagesfortschritt nein). Ist eine Aufgabe für ein Kind Schritt einer Routine, steht sie für dieses Kind genau an den Tagen der Routine an; die Wiederholung der Aufgabe gilt dann nur für andere Personen. Eltern verwalten Routinen im Abschnitt „Routinen“ des Elternbereichs: Kind wählen, je Tagesabschnitt die Versionen mit Wochentagen, Schritte sortieren, optional markieren, herausnehmen, neu anlegen oder vorhandene übernehmen, Versionen für andere Tage („Andere Tage anders“, als Kopie) und Übertragen auf ein Geschwisterkind. Nur Kinder haben Routinen. Später geht der Abschnitt im Abschnitt „Aufgaben“ auf; ein „Urlaubsmodus“ ist als Idee vorgemerkt. Freiwillige Extras stehen in einem eigenen Block danach und zählen nicht zum Tagesfortschritt.

**Aufgaben-Vorlagen**

Beim Anlegen einer Aufgabe können Eltern aus einem Vorlagen-Pool für Kinder wählen (zweisprachig; die frühere Gruppe „Haushalt“ für Erwachsene ist mit Phase 7 im Einrichtungs-Assistenten des Putzplans aufgegangen). Eine Vorlage füllt Titel, Icon, Punkte, Tagesabschnitt und Wiederholung vor; alles bleibt änderbar. Beispiele: Zähne putzen morgens/abends (2), Spielzeug aufräumen (3), Tisch abräumen (3), Anziehen (2), Wäsche in den Wäschekorb (1), Sachen für die Kita vorbereiten (2), Bett machen (2), Müll wegbringen (3), beim Aufräumen helfen (5).

**Kontrolle durch die Eltern**

Aufgaben mit „Eltern prüfen“ werden am Display wie gewohnt angetippt, gelten dann aber als *wartet auf Kontrolle* (Sanduhr statt Haken) und bringen noch keine Punkte. Das Zahnrad der Navigationsleiste zeigt, wie viele Erledigungen warten. Im Elternbereich (nach PIN; später auch per PWA am Smartphone) bestätigen Eltern die Erledigung, dann werden die Punkte gebucht, oder lehnen sie ab, dann ist die Aufgabe wieder offen. Auch Erledigungen früherer Tage bleiben prüfbar.

**Icons**

- Etablierte Icon-Library mit vielen alltagsnahen, für Kinder verständlichen Motiven (z. B. Zahnbürste, Bett, Kleidung, Spielzeug, Schultasche, Essen, Dusche, Besen). Keine eigene Icon-Verwaltung.
- Icon-Picker mit Suche auf Deutsch und Englisch („Zahn“ und „tooth“ finden dasselbe Icon) und einer kuratierten Vorauswahl häufiger Kinderaufgaben.
- Icons groß und gut erkennbar darstellen.

**Wiederholung (Phase 1)**

- täglich
- bestimmte Wochentage (Mehrfachauswahl)
- Montag–Freitag (Schnellauswahl)
- einmalig an einem Datum
- flexibel: alle X Tage, ohne festen Wochentag (z. B. „Bad putzen, etwa einmal pro Woche“)

**Flexible Aufgaben:** Die erste Fälligkeit ist ein Startdatum, danach X Tage nach der letzten Erledigung. Ab der Fälligkeit steht die Aufgabe in der Familienansicht, bis sie erledigt ist; überfällige Aufgaben sind deutlich markiert (z. B. „seit 3 Tagen fällig“). Vor der Fälligkeit steht sie klein unter „Demnächst“ und kann schon früher erledigt werden; der Rhythmus beginnt dann ab diesem Tag neu. „Demnächst“-Aufgaben zählen nicht zum Tagesfortschritt.

Das Modell soll spätere Erweiterungen erlauben (z. B. alle zwei Wochen, monatlich). „Heute“ wird serverseitig in der Zeitzone der Familie berechnet (Standard Europe/Berlin), nicht in UTC.

**Familienansicht (Hauptansicht)**

Alle Familienmitglieder stehen nebeneinander als Spalten, oben jeweils großer Avatar mit Farbring und Tagesfortschritt. Darunter die heutigen Aufgaben dieser Person, gruppiert nach Tagesabschnitt.

- Ein Tipp auf eine Aufgabenkarte erledigt sie sofort für die Person dieser Spalte: Haken, Einfärbung, kurze Animation, „+2 Punkte“
- Erneutes Tippen am selben Tag macht die Erledigung rückgängig (Gegenbuchung)
- Aufgabenkarten: großes Icon, kurzer Titel, Punktwert mit Stern. Das Icon trägt die Bedeutung, der Text ist Zusatz
- Tagesabschnitte mit Symbol (Sonnenaufgang, Sonne, Sonne mit Wolke, Mond); der aktuelle Abschnitt ist hervorgehoben, erledigte Abschnitte klappen zusammen
- Unter jeder Spalte: Fortschritt als Sterne-Reihe (z. B. 3 von 4), heute verdiente Punkte, Gesamtpunkte
- Ein Tipp auf den Avatar öffnet die Personenansicht: dieselben Aufgaben größer, dazu Belohnungen und Punkte dieser Person. Das ist Navigation, kein Profilwechsel; ein Zurück-Symbol führt zur Familienansicht
- Viele Personen oder schmaler Bildschirm: Spalten horizontal wischbar; am Smartphone eine Person pro Seite mit Avatar-Leiste oben

**Navigation ohne Lesen**

- Feste Navigationsleiste links (am Smartphone unten) mit großen, eindeutigen Symbolen: Heute (Haus, seit Phase 3; vorher Stern), Aufgaben (Stern), Belohnungen (Geschenk), Kalender, Essen (Teller), Einkauf (Einkaufswagen), Fotos. Einstellungen (Zahnrad) abgesetzt am Ende
- Symbole, Farben und Avatare sind überall gleich; ein Kind lernt die Wege darüber, nicht über Text
- Beschriftungen unter Symbolen sind erlaubt, aber nie die einzige Orientierung
- Aufgabe erledigen: genau ein Tipp von der Startansicht. Belohnung einlösen: über den Avatar oder Geschenk → Avatar → Belohnung → Bestätigen

Keine Verwaltungsfunktionen im Alltagsbereich; Aufgaben anlegen und bearbeiten gehört in den Elternbereich.

## 5. Punkte, Belohnungen und Elternbereich

**Punkte als Transaktionen**

Punkte werden nie als einzelner Zähler gespeichert, sondern als Buchungen. Der Punktestand ist die Summe aller Buchungen einer Person.

| Buchung | Anlass |
| --- | --- |
| +2 | Zähne putzen erledigt |
| +1 | Bett machen erledigt |
| −2 | Zähne putzen rückgängig gemacht |
| −20 | Belohnung „Gaming-Zeit“ eingelöst |
| +5 | Manuelle Gutschrift durch Eltern |

- Jede Buchung verweist auf ihre Quelle (Erledigung, Einlösung oder manuelle Korrektur).
- Buchungen werden nie gelöscht oder geändert; Korrekturen sind Gegenbuchungen.
- Eine Aufgabe kann pro Person und Tag nur einmal Punkte bringen (per Datenbank-Constraint abgesichert, auch bei Doppel-Tipps).

**Belohnungen (nur für Kinder)**

Belohnungen gehören jeweils einem Kind, damit Auswahl und Kosten zum Alter passen. Eltern legen sie an: Name, Beschreibung, Icon, Punktkosten, aktiv/inaktiv (Bilder statt Icons vorerst nicht). Dafür gibt es einen vorgegebenen, zweisprachigen Pool, aus dem Eltern je Kind mehrere Belohnungen auf einmal auswählen, gruppiert nach Größe:

- klein (ca. 5–20): Eis, Süßigkeit, 15 Minuten länger fernsehen/spielen/Tablet, eine Geschichte mehr, Lied für die Autofahrt aussuchen, Kuscheltier im Elternbett, Schaumbad
- mittel (ca. 20–50): Lieblingsessen aussuchen, Filmabend mit Popcorn, gemeinsam backen, Spielplatz/Fahrradtour/Bastelprojekt aussuchen, Spiel mit Mama/Papa, Frühstückswunsch
- groß (ca. 50–100+): Kino, Pizza bestellen, Schwimmbad, Zoo, Freizeitpark, Übernachtungsabend, kleines Spielzeug, Tagesausflug, besonderer Familientag, großer Wunsch

Daneben sind eigene Belohnungen mit frei gewähltem Icon möglich.

Belohnungen erscheinen als große Karten:

- Genug Punkte: Button **Einlösen**
- Nicht genug: „Noch 8 Punkte nötig“ mit Fortschrittsanzeige

**Einlösen (Phase 1)**

Antippen von Einlösen und einmal bestätigen. Danach: Punkte abziehen, Buchung erzeugen, Einlösung speichern, visuelles Feedback. Punktestand und Kosten werden serverseitig in einer Transaktion geprüft, der Stand kann nie negativ werden.

Einlösungen haben bereits einen Status (in Phase 1 immer *eingelöst*). Ein späterer Freigabeprozess (*angefragt → genehmigt / abgelehnt*) lässt sich so ohne Umbau ergänzen.

**Faire Verteilung im Haushalt**

Erwachsene bekommen keine Punkte und keine Belohnungen. Stattdessen zeigt „Wer hat's gemacht?“, wie sich die Hausarbeit verteilt: Gezählt werden die Erledigungen im Putzplan und in „Zu erledigen“ der letzten 30 Tage (heute eingeschlossen, Zeitzone der Familie), zu denen bei „Wer war's?“ eine Person angegeben wurde; Erledigungen ohne Angabe zählen für niemanden. Die Anteile stehen als geteilter Balken in den Personenfarben, z. B. 40 % / 60 %, unten in der Ansicht „Haushalt“ (mit Namen und Anzahl) und kompakt über der Haushalt-Spalte unter „Aufgaben“. Erwachsene stehen immer dabei, Kinder nur, wenn sie mitgeholfen haben. Gezählt wird die Anzahl, nicht der Aufwand. Das ist ausdrücklich kein Wettbewerb, sondern soll helfen, die Arbeit fair zu verteilen. Solange niemand angegeben wurde oder nur eine Person dabei wäre, entfällt die Anzeige. (Bis Phase 7 zählte der Anteil an den in der Woche erledigten Aufgaben der Erwachsenen.)

**Elternbereich**

Nur nach Eltern-PIN bzw. Login erreichbar. Eltern können:

- Familienmitglieder anlegen, bearbeiten, Farben und Profilbilder ändern
- Aufgaben erstellen, bearbeiten, Personen zuordnen, Routinen und Punktwerte festlegen, aktivieren/deaktivieren
- Belohnungen verwalten
- Punktestände, Buchungshistorie und erledigte Aufgaben ansehen
- Punkte manuell gutschreiben oder abziehen (mit Begründung)
- Einstellungen: Familienname, Standardsprache, Zeitzone, Eltern-PIN

**Aufgabenübersicht für Eltern**

Tabellarische Übersicht mit Aufgabe (Icon + Titel), Person, Wiederholung, Tagesabschnitt und Punkten, filterbar nach Person. Bearbeiten direkt aus der Liste, ohne lange Formularwege.

**Wochenübersicht (verschoben)**

Eine Wochenansicht zeigt pro Person und Wochentag, welche Aufgaben anstehen und wie viele erledigt wurden (z. B. Lena: Mo–Fr je 4, Sa–So je 2). Visuell ansprechend, mit Personenfarben, nicht als reine Zahlentabelle.

*Entscheidung nach dem Praxistest (Etappe 8):* Im Elternbereich bringt sie keinen Mehrwert und wurde wieder entfernt. Sie kommt später optional in den eigenen Aufgabenbereich (blättern: was kommt noch, was ist erledigt) und als Widget auf die Startseite „Heute“ (siehe Phase 3).

*Umsetzung (Phase 3, Etappe 4):* Im Aufgabenbereich schaltet „Tag | Woche“ auf eine Wochenansicht: je Tag und Person die Aufgaben als Symbole mit Status (erledigt, wartet auf Kontrolle, kommt noch, nicht erledigt), nur zum Anschauen. Das Wochen-Widget für die Startseite folgt als optionale Kachel mit der konfigurierbaren Startseite (Etappe 5).

## 6. Mehrsprachigkeit (Deutsch/Englisch) ab Phase 1

Die App ist ab dem ersten Commit zweisprachig: **Deutsch (Standard) und Englisch**. Eine weitere Sprache soll später nur durch eine zusätzliche Übersetzungsdatei möglich sein.

**Grundregeln**

- Keine hartcodierten UI-Texte; alle Texte über Übersetzungsschlüssel mit einer etablierten i18n-Library
- Übersetzungen als Dateien im Repository, z. B. `locales/de/*.json` und `locales/en/*.json`
- Pluralformen korrekt („1 Punkt / 2 Punkte“, „1 point / 2 points“)
- Datum, Uhrzeit, Wochentage und Wochenbeginn über Locale-Formatierung (Intl-API), nie manuell

**Spracheinstellung**

- Setup: Sprache wählbar, vorausgewählt nach Browsersprache
- Die Familie hat eine Standardsprache für das Display
- Jedes Gerät (z. B. das Smartphone eines Elternteils) kann eine eigene Sprache wählen
- Umschalten in den Einstellungen; im Alltagsbereich kein auffälliger Sprachumschalter

**Inhalte der Familie**

- Von Eltern eingegebene Inhalte (Aufgabentitel, Belohnungen, Namen) werden gespeichert wie eingegeben, ohne automatische Übersetzung und ohne mehrsprachige Datenbankfelder in Phase 1
- Vorlagen und Beispielaufgaben/-belohnungen gibt es in beiden Sprachen
- Die Icon-Suche kennt deutsche und englische Suchbegriffe

**Backend und Layout**

- Die API liefert Fehler als Codes; das Frontend übersetzt sie, ebenso Validierungsmeldungen
- Deutsche Texte sind oft deutlich länger: Karten und Buttons brechen um, statt abzuschneiden

**Tests**

- Automatische Prüfung, dass jeder Schlüssel in beiden Sprachen existiert
- Die Familienansicht wird in beiden Sprachen getestet

## 7. Technik

**Architektur und Stack**

Der Stack ist in `CLAUDE.md` festgelegt. Leitlinien: schnell zu einer funktionierenden App, einfache lokale Entwicklung, Docker-tauglich, gute i18n-Unterstützung, klare Trennung von Frontend und Backend. Keine Enterprise-Architektur.

```
Internet / LAN → Reverse Proxy (optional) → Family Dashboard → PostgreSQL
                                                          └→ Upload-Volume
```

**Datenbank**

Direkt **PostgreSQL**, keine SQLite-Zwischenlösung. Schemaänderungen ausschließlich über ein Migrationssystem; Migrationen laufen beim Containerstart automatisch.

**Datenmodell (Startpunkt, darf verbessert werden)**

| Entität | Zweck | Wichtige Felder |
| --- | --- | --- |
| User | Login-Konto | E-Mail, Passwort-Hash, Rolle, Sprache |
| Family | die eine Familie | Name, Standardsprache, Zeitzone, Eltern-PIN-Hash; Phase 3: Ort fürs Wetter (Name, Koordinaten); Phase 4: Einstellungen des Bilderrahmens (Einblendungen, Anzeigedauer, Nachtmodus); Phase 5: geplante Mahlzeiten; Symbole für Termine (Symbol + Begriffe) |
| FamilyMember | Person im Haushalt | Name, Rolle, Farbe, Avatar, optional User; Symbole bei Terminen (an/aus) |
| Task | Aufgabendefinition | Titel, Icon, Beschreibung, Punkte, Tagesabschnitt, aktiv, Eltern prüfen, Einer für alle, Extra |
| TaskAssignment | Aufgabe ↔ Person | Task, FamilyMember, Position (Reihenfolge je Person außerhalb von Routinen) |
| Routine | Routine eines Kindes | FamilyMember, Tagesabschnitt, Wochentage (je Kind und Abschnitt ohne Überschneidung) |
| RoutineStep | Schritt einer Routine | Routine, Task, Position, optional |
| TaskRecurrence | Wiederholungsregel | Typ, Wochentage, Datum, Intervall in Tagen (flexibel) |
| TaskCompletion | Erledigung | Task, Person, Datum, Zeitpunkt, geprüft am; eindeutig je Task/Person/Tag |
| PointTransaction | Punktebuchung | Person, Betrag, Grund, Quelle |
| Reward | Belohnung eines Kindes | Person, Name, Beschreibung, Icon, Kosten, aktiv |
| RewardRedemption | Einlösung | Reward, Person, Status, Zeitpunkt |
| CalendarConnection | Phase 2 | OAuth-Verbindung: Konto, Tokens verschlüsselt, Status, Schreibzugriff erlaubt |
| Calendar | Phase 2 | Kalender eines Kontos: ausgewählt, Person oder Familie (ohne Person), Rolle des Kontos, Sync-Stand |
| CalendarEvent | Phase 2 | Termin im geladenen Zeitraum (Serien als Einzeltermine mit Kennzeichen), ganztägig oder mit Uhrzeit, Terminfarbe |
| CalendarColorRule | Phase 13 | Terminfarbe eines Kalenders → Person; ohne Person ausgeblendet |
| ApiToken | Phase 14 | Schlüssel für `/api/v1`: Name, Hash, Anfang, Recht, letzte Nutzung |
| Companion | Phase 15 | Tier eines Kindes: Art, Name, Beginn (Tag), getragenes Zubehör je Platz |
| CompanionItem | Phase 15 | Gekauftes Zubehör eines Kindes mit Kosten |
| Photo | Phase 4 | Foto für den Bilderrahmen: Dateischlüssel, Breite, Höhe, Aufnahmezeit (aus EXIF), sichtbar |
| Dish | Phase 5 | Gericht der Familie: Name (eindeutig ohne Groß-/Kleinschreibung), Symbol, optional eigenes Foto (512 × 512 WebP) |
| MealPlanEntry | Phase 5 | Gericht an einem Tag zu einer Mahlzeit (Frühstück, Mittag, Abend, Snack); höchstens eins je Tag und Mahlzeit |

Eine Family-Tabelle gibt es trotz Single-Family-Betrieb, damit Einstellungen einen klaren Ort haben. Es gibt aber keine Tenant-Logik. (Idee für später, ohne Version: mehrere, z. B. befreundete Familien auf einer Installation, angelegt vom ersten Admin oder über eine versteckte Funktion. Bis dahin nichts einbauen, was das unnötig verbaut.)

**Docker**

- `Dockerfile`, `docker-compose.yml` mit App und PostgreSQL, `.env.example`, `README.md`
- Start mit `docker compose up -d`, danach ist die App erreichbar
- Persistente Volumes für PostgreSQL und hochgeladene Bilder
- Healthchecks für App und Datenbank
- Läuft sauber hinter einem Reverse Proxy (Proxy-Header, konfigurierbare Basis-URL)
- Keine Abhängigkeit von externen CDNs zur Laufzeit: Fonts, Icons und Assets werden mitgeliefert

**Sicherheit**

- Passwörter und Eltern-PIN mit modernem Hash (Argon2)
- Sichere Sessions (HttpOnly-, Secure- und SameSite-Cookies), CSRF-Schutz wo relevant
- Rate-Limit für Login und PIN-Eingabe
- Alle Berechtigungen serverseitig prüfen; das Frontend setzt nichts durch
- Setup-Endpunkt ist gesperrt, sobald ein Admin existiert
- Uploads: Größenlimit, nur JPEG/PNG/WebP, Inhalt prüfen statt Endung, serverseitig neu kodieren, zufällige Dateinamen
- Keine Secrets im Repository, keine sensiblen Daten in Logs
- Phase 2: OAuth-Tokens verschlüsselt speichern
- Phase 5: Fotos zu Gerichten wie Avatare (bis 5 MB, Inhalt geprüft, 512 × 512 neu kodiert, ohne Metadaten); Abruf nur mit Anmeldung
- Phase 4: Fotos bis 25 MB, nur JPEG/PNG/WebP, serverseitig verkleinert und ohne Metadaten (GPS) neu kodiert; Abruf nur mit Anmeldung
- Phase 3: Externe Dienste (Wetter) fragt nur der Server an, mit so wenig Daten wie möglich (nur Koordinaten und Zeitzone)

**Git**

- Saubere Struktur mit `.gitignore`; `.env` wird nie committet
- Sinnvolle, kleine Commits je Schritt

**Tests**

Keine riesige Suite, aber die Geschäftslogik wird getestet: Setup/Auth und Sperre der Registrierung, Familienmitglieder, Wiederholungsregeln (welche Aufgaben an welchem Tag), Erledigen und Rückgängig, Punktebuchungen, Einlösen inklusive „nicht genug Punkte“, Berechtigungen, i18n-Vollständigkeit.

## 8. Roadmap, Definition of Done und Arbeitsweise

**Phasen (Reihenfolge ist verbindlich)**

| Phase | Inhalt |
| --- | --- |
| 1 | Aufgabensystem: Docker, PostgreSQL, Setup/Admin, Familie, Mitglieder, Farben, Profilbilder mit Cropper, Aufgaben, Icons, Zuordnung, Routinen, Tagesabschnitte, Erledigen, Punkte als Buchungen, Belohnungen und Einlösen, Familienansicht, Elternbereich, Deutsch/Englisch |
| 2 | Google Kalender: OAuth, Kalender abrufen und auswählen, Kalender Personen oder „Familie“ zuordnen, Termine in Personenfarbe anzeigen, Synchronisation, Fehlerbehandlung, Refresh-Tokens |
| 3 | Familien-Dashboard „Heute“ als Startseite: Kalender, Aufgaben, Essensplan, Einkaufsliste, Wetter, Wochen-Widget; Aufgaben in eigenem Bereich mit optionaler Wochenansicht |
| 4 | Bilderrahmen: Fotos hochladen und verwalten, Bilderrahmen im Leerlauf oder per Symbol, Einblendungen (Uhr, Wetter, Termin, Aufgaben), Nachtmodus |
| 5 | Essensplanung: Wochenplan, Mahlzeiten, Rezepte optional |
| 6 | Einkaufsliste: eintragen mit Vorschlägen und Symbolen, abhaken, Kachel auf „Heute“; später mehrere Listen und Verbindung zum Essensplan |

Phasen 2–6 werden in Phase 1 nicht implementiert. Die Struktur soll ihre spätere Integration aber nicht verbauen.

**Erster Meilenstein**

```
Setup + Admin → Kind anlegen (Foto + Farbe) → Aufgabe anlegen (Icon, Punkte, Routine)
→ Familienansicht → Aufgabe antippen → Punkte gutgeschrieben
```

**Definition of Done – Phase 1**

- [ ] `docker compose up -d` startet App und PostgreSQL, Migrationen laufen automatisch
- [ ] Beim ersten Start Registrierung möglich, erster Benutzer wird Admin, danach Registrierung gesperrt
- [ ] Familie konfigurierbar (Name, Sprache, Zeitzone, Eltern-PIN)
- [ ] Eltern und Kind anlegbar, je mit eigener Farbe
- [ ] Foto hochladen und per Touch zuschneiden, Avatar erscheint überall
- [ ] Aufgabe mit Icon, Punktwert, Tagesabschnitt und täglicher Routine anlegen und einem Kind zuordnen
- [ ] Familienansicht zeigt alle Personen mit ihren heutigen Aufgaben, ohne Benutzerwechsel; ein Kind findet sie allein über Symbole und Avatare
- [ ] Aufgabe per Touch abhaken und rückgängig machen, Punkte werden gebucht
- [ ] Punktestand und heutiger Fortschritt sichtbar
- [ ] Belohnung anlegen und mit ausreichenden Punkten einlösen; Historie im Elternbereich sichtbar
- [ ] Gesamte Oberfläche auf Deutsch und Englisch, ohne unübersetzte Texte
- [ ] Tests für die Kernlogik laufen grün, README ist aktuell

**Arbeitsweise**

- Iterativ arbeiten, nie alles in einem Schritt
- Vor dem Implementieren: Repository analysieren, vorhandene Dateien berücksichtigen, Plan kurz erklären
- Nach jedem größeren Schritt: Docker bauen, Container starten, Migration ausführen, App testen, Tests ausführen, Fehler beheben, README aktualisieren, committen
- Keine Funktion nur als Mockup darstellen, wenn sie funktionieren soll; echte Platzhalter klar kennzeichnen

**README enthält**

Projektbeschreibung, Features, Voraussetzungen, Installation mit Docker (`git clone`, `cp .env.example .env`, `docker compose up -d`), Konfiguration, Reverse-Proxy-Hinweise, Datenbank und Backup/Restore (PostgreSQL + Upload-Volume), Sprachen und neue Übersetzungen, Entwicklung, Architektur, Roadmap.

**Noch kein Google Kalender, kein Essensplan, keine Einkaufsliste.**
