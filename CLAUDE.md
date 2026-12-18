# Family Dashboard

Self-hosted, zweisprachige (DE/EN) Familien-App für ein Touchscreen-Display am Kühlschrank:
Routinen → Aufgaben → Erledigung → Punkte → Belohnungen.

**Die vollständige Spezifikation steht in `docs/SPEC.md`. Lies sie vor jeder neuen Etappe.**
Bei Widersprüchen gilt `docs/SPEC.md`, beim Stack gilt diese Datei.

## Stack (festgelegt)

**Backend** (`backend/`)
- Python 3.12, FastAPI, Pydantic v2
- SQLAlchemy 2.x, Alembic für alle Schemaänderungen
- PostgreSQL 16
- Passwörter und Eltern-PIN: Argon2 (argon2-cffi)
- Sessions: serverseitige Sessions per HttpOnly/SameSite-Cookie, CSRF-Schutz für schreibende Requests
- Bildverarbeitung: Pillow (Uploads prüfen, neu kodieren, auf 512 × 512 skalieren)
- Tests: pytest gegen eine echte PostgreSQL-Testdatenbank
- Paketverwaltung: uv

**Frontend** (`frontend/`)
- React + Vite + TypeScript
- Tailwind CSS
- react-i18next, Übersetzungen in `frontend/src/locales/{de,en}/*.json`
- react-easy-crop für den Avatar-Cropper
- Icons: Iconify mit einem farbigen Emoji-Set (Fluent Emoji oder OpenMoji), **lokal gebündelt**, keine CDN-Abrufe zur Laufzeit
- TanStack Query für API-Zugriffe
- Tests: Vitest; Playwright für wenige End-to-End-Tests der Familienansicht

**Deployment**
- Ein App-Image (Multi-Stage-Build): Frontend wird gebaut, FastAPI liefert die statischen Dateien und die API unter `/api` aus
- `docker-compose.yml`: Dienste `app` und `db`, Volumes für PostgreSQL-Daten und Uploads, Healthchecks
- Alembic-Migrationen laufen beim Start des App-Containers automatisch
- Konfiguration nur über Umgebungsvariablen, dokumentiert in `.env.example`

## Regeln

- Nur die aktuelle Etappe umsetzen, nichts aus späteren Etappen oder Phasen vorziehen.
- Vor dem Implementieren einen kurzen Plan zeigen.
- Keine hartcodierten UI-Texte. Jeder neue Schlüssel wird **gleichzeitig in DE und EN** angelegt.
- Die API gibt Fehler als Codes zurück (z. B. `reward.insufficient_points`), das Frontend übersetzt sie.
- Berechtigungen immer serverseitig prüfen.
- Punkte nur über `PointTransaction` buchen, nie einen Zähler direkt ändern.
- „Heute“ immer in der Zeitzone der Familie berechnen, nicht in UTC.
- UX-Test für jede Alltags-Ansicht: Versteht ein Kind, das nicht lesen kann, sie über Symbole, Farben und Avatare? Kommt ein wenig technikaffiner Erwachsener ohne Erklärung zurecht?
- Keine Secrets committen, `.env` steht in `.gitignore`.
- Nach jeder Etappe: `docker compose build`, `docker compose up -d`, Tests ausführen, Fehler beheben, README aktualisieren, committen.
- Die README gibt es zweimal: `README.md` (Englisch, Hauptdatei) und `README.de.md` (Deutsch). Beide immer gemeinsam aktualisieren.

## Etappen (Phase 1)

1. Grundgerüst: Repo-Struktur, Backend, Frontend mit i18n, Dockerfile, docker-compose, Alembic, Healthchecks, `.env.example`, `.gitignore`, README
2. First-Run-Setup, Login/Logout, Sperre der Registrierung, Eltern-PIN
3. Familienmitglieder: Name, Rolle, Farbe, Avatar-Upload mit Cropper
4. Aufgaben und Routinen im Elternbereich: Icon-Picker, Punkte, Wiederholung, Tagesabschnitt, Zuordnung
5. Familienansicht: Spalten pro Person, Antippen erledigt, erneutes Tippen macht rückgängig, Navigationsleiste mit Symbolen
6. Punkte: Buchungen, Punktestand, Tagesfortschritt, Feedback-Animation
7. Belohnungen: Verwaltung, Einlösen, Historie
8. Feinschliff: Wochenübersicht, Test auf echtem Display, Backup/Restore im README

## Etappen (Phase 2: Google Kalender)

Entschieden: Anbindung per Google-OAuth (`calendar.readonly`, seit Phase 13 auch `calendar.events`); iCal/ICS und andere
Anbieter erst später. Hauptansicht am Display: Woche.

1. Google-Konto verbinden: OAuth mit state + PKCE, Tokens verschlüsselt, Refresh, Trennen, Abschnitt im Elternbereich
2. Kalender abrufen, auswählen und einer Person oder „Familie“ zuordnen
3. Synchronisation im Hintergrund (inkrementell), Serientermine, ganztägige Termine, Fehlerbehandlung
4. Kalenderansicht (Woche) in der Navigationsleiste, Termine in Personenfarbe mit Avatar
5. Feinschliff
6. Einschub: Symbole für Termine (Begriffe → Symbol im Elternbereich, Vorschläge, Schalter je Person)

## Etappen (Phase 3: Tages-Dashboard „Heute“)

Entschieden: „Heute“ (Haus) wird die Startseite; die Familienansicht zieht als „Aufgaben“ (Stern)
in einen eigenen Bereich. Wetter von Open-Meteo über den Server (ohne API-Schlüssel).

1. Aufgabenbereich: Familienansicht unter `/tasks`, eigenes Symbol in der Navigationsleiste
2. Wetter: Ort im Elternbereich suchen und festlegen, Vorhersage mit Zwischenspeicher
3. Startseite: Uhr, Wetter, nächste Termine, Aufgaben aller kompakt (ein Tipp erledigt), Platz für Essen/Einkauf
4. Wochenansicht im Aufgabenbereich (blättern: was kommt noch, was ist erledigt)
5. Startseite konfigurierbar: Zahnrad auf „Heute“ (mit Eltern-PIN), Kacheln ein/aus und Reihenfolge,
   gilt für die ganze Familie; Wochen-Widget als optionale Kachel
6. Routinenverwaltung: eigener Abschnitt „Routinen“ im Elternbereich, je Kind die Tagesabschnitte
   (morgens/nachmittags/abends) als Blöcke mit Reihenfolge; geht später im Abschnitt „Aufgaben“ auf
7. Elternbereich mit Menü: 7 Bereiche (Zu prüfen & Punkte, Familie, Aufgaben, Routinen,
   Belohnungen, Kalender & Wetter, Einstellungen), Tablet Leiste links, Handy unten 4 + „Mehr“,
   eigene Adresse je Bereich
8. Routinen als eigene Blöcke: je Kind, Tagesabschnitt und Wochentagen (z. B. Morgen Mo–Fr,
   Abend Sa–So abgespeckt), nummerierte Schritte, optionale Schritte, Kopieren auf ein anderes Kind;
   bestehende Aufgaben werden automatisch übernommen
9. Feinschliff

## Etappen (Phase 4: Bilderrahmen)

Entschieden: Fotos werden im Elternbereich hochgeladen (Immich/Nextcloud später); Start per Symbol
und nach Leerlauf; Einblendungen konfigurierbar; Einstellungen für die Familie, Leerlauf-Start je Gerät.

1. Fotos verwalten: eigener Bereich „Fotos“ im Elternbereich, mehrere hochladen, verkleinern,
   Metadaten entfernen, ein-/ausblenden, löschen
2. Bilderrahmen-Ansicht: Vollbild, Überblendung, zufällige Reihenfolge ohne Wiederholung,
   Hochformat mit unscharfem Hintergrund, Start per Symbol und nach Leerlauf (je Gerät), Tipp → „Heute“
3. Einblendungen konfigurierbar (Uhr/Datum, Wetter, nächster Termin, offene Aufgaben), Anzeigedauer
4. Nachtmodus: Zeitfenster, schwarz oder gedimmte Uhr
5. Feinschliff

## Etappen (Phase 5: Essensplanung)

Entschieden: Standard nur Abendessen, Frühstück/Mittag/Snack in den Einstellungen zuschaltbar;
Gerichte einfach eintippen (Vorschläge aus bisherigen und ca. 40 Standardgerichten mit Symbol);
geplant wird direkt in der Ansicht „Essen“ ohne Eltern-PIN; keine Rezepte (Mealie/Rezepte später);
Wünsche der Kinder später (Roadmap, Ideen ohne Version).

1. Wochenplan: Ansicht „Essen“ in der Navigationsleiste, Woche blättern, Gericht je Tag und Mahlzeit
   eintippen (Vorschläge, Symbol automatisch, änderbar); Mahlzeiten in den Einstellungen;
   Kachel „Essen“ auf „Heute“ mit dem heutigen Essen
2. Gerichte verwalten: umbenennen, Symbol ändern, Foto hochladen, löschen (Stift im Eintrage-Dialog, ohne PIN)
3. „Heute“ als Wochen-Dashboard: Kopf mit Uhr und Wetter klein, darunter die aktuelle Routine der
   Kinder (sonst „Alles erledigt“) und Platz für den Einkauf, unten breit die nächsten 7 Tage mit
   Terminen und Essen (Symbol + Text); Bereiche per Zahnrad ein/aus (ohne Reihenfolge); Aufgaben der
   Erwachsenen nur noch unter „Aufgaben“
4. Feinschliff

## Etappen (Phase 6: Einkaufsliste)

Entschieden: eigene Liste statt fremdem Dienst; eintragen und abhaken ohne Eltern-PIN; Menge/Hinweis
optional; Abgehakte bleiben bis Tagesende (Zeitzone der Familie). PWA (offline im Laden) kam mit 1.3 (Phase 10);
mehrere Listen, Sortierung (evtl. KI), Zutaten aus dem Essensplan und Obsidian-Export stehen unter „Ideen“.

1. Einkaufsliste am Display und im Browser: Ansicht „Einkauf“ in der Navigationsleiste, Artikel mit
   Vorschlägen (eigene + ca. 65 Standardartikel) und automatischem Symbol eintragen, abhaken,
   Kachel „Einkauf“ auf „Heute“
2. Feinschliff

## Etappen (Phase 7: Haushalt)

Entschieden: Die Aufgaben der Erwachsenen (Spalten in „Aufgaben“, „Einer für alle“) werden abgelöst,
weil sie im Alltag niemand abgehakt hat; die Routinen der Kinder bleiben unverändert. Stattdessen ein
Putzplan nach dem Vorbild von Tody: Hausarbeit gehört dem Haushalt, nicht einer Person, hat einen
eigenen Abstand statt eines Termins und eine Ampel (grün → gelb → rot). Erledigen ohne Eltern-PIN;
„Wer war's?“ ist ein freiwilliger zweiter Tipp. Verwaltung im Elternbereich. Alte
Erwachsenen-Aufgaben werden nicht übernommen. Gearbeitet wird auf dem Branch `phase-7-haushalt`.

1. Putzplan: Räume (frei benannt, z. B. „Bad oben“), Aufgaben mit Abstand in Tagen/Wochen/Monaten/
   Jahren, Ansicht „Haushalt“ (Besen) mit Ampel nach Dringlichkeit oder nach Raum, ein Tipp
   erledigt, Bereich „Haushalt“ im Elternbereich
2. Einrichtungs-Assistent: Fragen zum Zuhause (Wohnung/Haus, Bäder, Garten, Balkon, Saugroboter,
   Spülmaschine, Trockner, Haustiere, Auto, Kamin, Kinderzimmer, Papierkram; locker/normal/gründlich)
   → Vorschlag für Räume, Aufgaben und Abstände zum An- und Abwählen
3. „Zu erledigen“: gemeinsame Liste für Einmaliges ohne Person und Termin (z. B. „Hühnerfutter
   holen“) oben in der Ansicht „Haushalt“, auch in der Kachel auf „Heute“ und in der Haushalt-Spalte
   unter „Aufgaben“; wer es macht, hakt ab (ohne Eltern-PIN, „Wer war's?“ zählt in die faire
   Verteilung); auf Wunsch „kommt wieder“ → wandert mit Eltern-PIN in den Putzplan
4. Kachel „Haushalt“ auf „Heute“ (nur Gelbes und Rotes, ein Tipp erledigt); unter „Aufgaben“
   ersetzt eine Spalte „Haushalt“ die Erwachsenen-Spalten, Aufgaben gibt es nur noch für Kinder
   (alte Erwachsenen-Aufgaben löscht die Migration), faire Verteilung aus den Erledigungen im
   Putzplan (letzte 30 Tage); vorgezogen und vor Etappe 3 umgesetzt
5. Feinschliff

## Etappen (Phase 8: Küchenansicht)

Entschieden: eigene Adresse `/kitchen` statt Schalter je Gerät; für ein 8-Zoll-Tablet im Querformat,
ohne Navigationsleiste; kein Bilderrahmen, aber das Nachtfenster des Bilderrahmens gilt auch hier.
Erscheint als Version 1.2; „Anpassen“ wird 1.3, „Unterwegs“ (PWA) 1.4. Gearbeitet wird auf dem
Branch `phase-8-kueche`.

1. Küchenansicht: Kopf mit Datum, Wetter und Uhr; erste Seite heute (doppelt breit) und die
   nächsten vier Tage mit Terminen und Essen (Essen eintragen per Tipp); per Wisch oder Symbol im
   Kopf die Routine der Kinder, der Haushalt und die Einkaufsliste; nach zwei Minuten Ruhe wieder
   die erste Seite; Nachtbildschirm im Nachtfenster, ein Tipp weckt; nach dem Anmelden zurück in
   die Küchenansicht
2. Feinschliff am echten Tablet

## Etappen (Phase 9: Rezepte)

Entschieden: Rezepte gehören zu den Gerichten des Essensplans (Zutaten, Schritte, eine Bewertung
mit 1–5 Sternen je Gericht für die Familie, keine Bewertung je Kind); eingefügt wird Text, den
feste Regeln zerlegen (kein externer Dienst, KI evtl. später); alles ohne Eltern-PIN wie der
Essensplan; „Woche füllen“ per Knopf statt automatischer Vorschläge. Gearbeitet wird auf dem
Branch `phase-9-rezepte`.

1. Rezeptsammlung: Seite „Rezepte“ unter „Essen“, Text einfügen („1. Name“, optional „Zutaten“ und
   „Zubereitung“) mit Vorschau, Rezept am Display und in der Küchenansicht zum Mitkochen öffnen,
   bearbeiten, mit Sternen bewerten
2. „Woche füllen“: leere Tage einer Woche aus der Rezeptsammlung füllen (gut bewertete öfter, keine
   Wiederholung kurz hintereinander), einzelne Tage neu würfeln
3. Zutaten auf die Einkaufsliste: je Rezept und für die Woche, Mengen werden zum Hinweis
4. Feinschliff

## Etappen (Phase 10: Einkaufsliste als App)

Entschieden: Aus „Unterwegs“ (jetzt 1.9) wird nur die Einkaufsliste vorgezogen. Eigene Adresse `/shop`
ohne Navigationsleiste, installierbar (PWA), im Laden ohne Netz: Abhaken, Eintragen, Entfernen
landen in einer Warteschlange und werden mit Netz der Reihe nach gesendet. Gearbeitet wird auf dem
Branch `phase-10-pwa` (abgezweigt von `phase-9-rezepte`).

1. Einkaufs-App: Manifest je Sprache, Service Worker (nur `/shop`), Liste und Änderungen auf dem
   Gerät gespeichert, Anzeige „Offline · X Änderungen warten“, Knopf „Als App installieren“
2. Feinschliff am echten Handy (Android und iPhone)

## Etappen (Phase 11: Einkaufsliste nach Laden)

Entschieden (von Claude, während der Nutzer unterwegs war, zur Prüfung): Läden Supermarkt, Drogerie,
Baumarkt, Online; im Supermarkt Bereiche entlang des Laufwegs (Obst & Gemüse zuerst, Kühlung und
Tiefkühl zum Schluss); automatische Zuordnung nach festen Regeln (Stichwörter DE/EN, letztes Wort
zählt, sonst Symbol); von Hand verschieben und ordnen ohne Eltern-PIN, gemerkt je Artikel, auch
offline. Gearbeitet wird auf dem Branch `phase-11-einkauf-sortieren`.

1. Läden und Bereiche: automatische Zuordnung, Gruppen in der Liste, „Ordnen“ (↑/↓ im Bereich,
   in anderen Laden/Bereich verschieben)
2. Feinschliff im Alltag

## Etappen (Phase 12: Mealie)

Entschieden: Mealie als optionale Rezeptquelle, nur lesend per API-Token (verschlüsselt); vier
Modi (aus, nur Knopf in der Leiste, gemischt, nur Mealie); Mealie-Rezepte erscheinen in FamQuest
(live verknüpft mit Zwischenspeicher), mit Zutaten auf die Einkaufsliste, „Woche füllen“ und Suche
beim Eintragen; Single Sign-on erst später. Gearbeitet wird auf dem Branch `phase-12-mealie`
(abgezweigt von `phase-11-einkauf-sortieren`).

1. Mealie anbinden: Abschnitt im Elternbereich, Abgleich im Hintergrund, Mealie-Rezepte als
   Gerichte, Gericht von Hand verknüpfen, Knopf „Mealie“ in Leiste und Küchenansicht
2. Feinschliff im Alltag

## Etappen (Phase 13: Termine ändern)

Entschieden: Termine anlegen, bearbeiten und löschen direkt in FamQuest, immer mit Eltern-PIN; nur in
Kalendern mit Schreibrecht; bei Serien nur der einzelne Termin; die Küchenansicht kann nur neue
Termine anlegen (kein Bearbeiten oder Löschen). Personen lassen sich je Kalender auch über die Terminfarbe zuordnen (1 und 3 → eine Person,
Farbe ausblenden), die Wahl im Terminformular geht als Farbe zurück; so liest und schreibt FamQuest
direkt den Quellkalender, das eigene Sync-Skript muss nichts zurückführen.
Gearbeitet wird auf dem Branch `phase-13-termine` (abgezweigt von `phase-12-mealie`).

1. Termine ändern: Schreibzugriff (Neu verbinden im Elternbereich), **+** in der Kalenderansicht,
   Bearbeiten und Löschen in den Termindetails
2. Personen nach Terminfarbe: Farbe speichern, „Farben zuordnen“ je Kalender, Rückschreiben
3. Feinschliff im Alltag

## Etappen (Phase 14: Schnittstellen)

Entschieden (von Claude, während der Nutzer unterwegs war, zur Prüfung): API-Schlüssel statt
OAuth (nur lesen oder lesen und eintragen, gespeichert als Hash, im Elternbereich unter „Kalender &
Wetter“); stabile Schnittstelle unter `/api/v1`; FamQuest druckt nicht selbst, sondern schickt die
Liste an eine eingetragene Adresse (Drucker-App oder Webhook); Home Assistant per RESTful-Sensoren
und `rest_command` (eigene HA-Integration erst später); die Bereichsregeln der Einkaufsliste stehen
in `frontend/src/pages/shopping/area-rules.json` und gelten auch im Backend. Im Bilderrahmen
Kalender statt Fotos zu festen Zeiten, Präsenz erkennt FamQuest nicht. Gearbeitet wird auf dem
Branch `phase-14-schnittstellen`.

1. Schnittstellen: API-Schlüssel, Einkaufsliste und Bon-Text, eintragen und abhaken, „Zu
   erledigen“, Übersicht für Home Assistant, Bon-Drucker mit Knopf „Drucken“, Druck-App in der
   Küchenansicht
2. Kalender im Bilderrahmen: Zeitfenster, zwischendurch nach einigen Fotos, nur heute oder die
   nächsten Tage
3. Feinschliff im Alltag

## Etappen (Phase 15: Begleiter-Tier)

Entschieden: Jedes Kind sucht sich ein eigenes Tier aus (15 Arten), eigenes Symbol „Tier“ in der
Navigationsleiste; erledigte Aufgaben füttern es, es wächst über Pflegetage vom Ei zum großen Tier
und lernt dann Kunststücke; nichts wird bestraft; Zubehör mit Punkten; Modus je Kind (Tier und
Belohnungen, nur Tier, nur Belohnungen); Emoji-Set mit eigenen Animationen, kein 3D. Gearbeitet
wird auf dem Branch `phase-15-begleiter` (abgezweigt von `main` nach 1.5.0).

1. Begleiter-Tier: Aussuchen, Futter und Häufchen, Wachstum und Kunststücke, Zubehör, Tier in
   „Aufgaben“, Modus und Zurücksetzen im Elternbereich
2. Feinschliff mit dem Kind (Tier auf „Heute“ und in der Küchenansicht, Feier am Blockende)

## Etappen (Phase 16: Druckmodul)

Entschieden: Die Kalenderwoche geht wie die Einkaufsliste an den Bon-Drucker (Knopf im Kalender,
ohne PIN) und lässt sich aus Home Assistant drucken; Druck-Apps (bis zu sechs, Name, Adresse,
Symbol) öffnen sich als eigene Seite eingebettet, nie als Pop-up (Fully Kiosk öffnet keine); der
Kalender geht als ICS-Abo („Remote Calendar“, Schlüssel als `?key=`) und als JSON an Home
Assistant. Mit Phase 15 als Version 1.6.0 veröffentlicht. Gearbeitet wurde auf dem Branch
`phase-16-druck` (abgezweigt von `phase-15-begleiter`).

1. Druckmodul: Woche drucken, Druck-Apps als eigene Seiten, Kalender für Home Assistant
2. Feinschliff im Alltag

## Etappen (Phase 17: Mehrere Familien)

Entschieden: Mehrere Familien auf einer Installation unter derselben Adresse, das Login entscheidet
die Familie; zentrale Kontenliste (E-Mail → Familie), je Familie eine eigene Datenbank; die
bestehende Datenbank wird die erste Familie; ohne `MULTI_FAMILY=true` alles wie bisher; neue
Familien legt nur der Betreiber an, per Einladungslink. Mit Apps & Links und Abendmodus als 1.7.0 veröffentlicht; 1.8 wird das Tier
(Teil zwei), „Anpassen“ 1.9, „Unterwegs“ 2.0. Gearbeitet wird auf dem Branch `phase-17-familien`
(abgezweigt von `main` nach 1.6.0).

1. Unterbau: Kontenliste, Login wählt die Familie, Datenbank, Migrationen, Hintergrundabgleich,
   Uploads und API-Schlüssel je Familie
2. Verwaltung: Familien per Einladungslink anlegen, sperren
3. Feinschliff: Datensicherung je Familie, Test mit einer zweiten Familie
4. Aus Issue #1 vorgezogen: Apps & Links (Druck-Apps werden allgemeine eingebettete Webseiten,
   eigener Abschnitt unter „Einstellungen“, bis zu acht) und Abendmodus (Schalter für die Familie,
   ab Sonnenuntergang laut Open-Meteo bis zum Ende des Nachtfensters bzw. 06:00, je Gerät abschaltbar)

## Etappen (Phase 18: Pixel-Tiere)

Entschieden: Die Tiere kommen aus dem gekauften Pack „Cozy Pixel Animals“ (CC0, liegt nur lokal in
`CozyPixelAnimals/`, nicht im Repo; `scripts/pixel_animals.py` schneidet die Sheets zu), keine
eigenen SVG-Zeichnungen. 30 Arten, Drache und Einhorn bleiben nur für bestehende Tiere; von der
Seite gesehen, Pinguin, Eule und Koala von vorn; kein Kopfschmuck, dafür Spielzeug, Schlafplatz und
Kulisse. Als 1.9.0 veröffentlicht. Gearbeitet wurde auf dem Branch `phase-18-tier`.

1. Pixel-Tiere: Arten, Animationen, Spielen und Schlafplatz, Kunststücke, Wachsen, Ei
2. Feinschliff mit dem Kind

## Etappen (Phase 19: Kalender per Link)

Entschieden: Wunsch nach iCloud-Kalender und Untis-Stundenplan. Zuerst Abo per ICS-Link (nur lesen,
Link verschlüsselt, alle 15 Minuten, einer Person oder der Familie zugeordnet), danach iCloud per
CalDAV zum Lesen und Schreiben (app-spezifisches Passwort). Gearbeitet wird auf dem Branch
`phase-19-kalender-abo` (abgezweigt von `main` nach 1.7.0). Etappe 1 als 1.8.0 veröffentlicht;
Etappen 2 und 3 auf dem Branch `phase-20-apple-stundenplan` als 2.0.0 (iCloud ungetestet, Beta-Tester
prüfen); „Anpassen“ wird 2.1, „Unterwegs“ 2.2.

1. Kalender per Link abonnieren: Abschnitt im Elternbereich, Abgleich im Hintergrund, Anleitung für
   iCloud und Untis
2. iCloud per CalDAV: lesen und schreiben (auch Nextcloud und andere CalDAV-Server)
3. Stundenplan je Kind: Schalter „als Stundenplan“ am Kalender, eigene Seite mit Rucksack, auf der
   das Kind seinen Stundenplan nachschaut

## Befehle

Lokal entwickeln (uv und Node sind installiert, nur PostgreSQL läuft in Docker; `.env` setzt
`COMPOSE_FILE` so, dass der DB-Port auf 127.0.0.1 veröffentlicht wird):

- DB starten: `docker compose up -d db`
- Backend: `cd backend && uv run uvicorn app.main:app --reload` (Port 8000)
- Frontend: `cd frontend && npm run dev` (Port 5173, leitet `/api` weiter)
- Migration anlegen: `cd backend && uv run alembic revision --autogenerate -m "..."`
- Migration anwenden: `cd backend && uv run alembic upgrade head`
- Backend-Tests: `cd backend && uv run pytest` (legt DB `<POSTGRES_DB>_test` neu an)
- Backend-Lint: `cd backend && uv run ruff check . && uv run ruff format --check .`
- Frontend-Tests/Lint: `cd frontend && npm test && npm run lint && npm run typecheck`
  (Lint prüft auch Prettier; formatieren mit `npm run format`)
- E2E (Playwright, braucht laufende DB): `cd frontend && npm run e2e`
  (baut das Frontend, legt DB `<POSTGRES_DB>_e2e` neu an, App auf Port 8001)
- Screenshots für die READMEs (braucht laufende DB): `cd frontend && npm run screenshots`
  (Demodaten aus `backend/app/demo.py`, DE + EN, Ergebnis in `docs/screenshots/<sprache>/`)
- Öffentliche Demo (DE + EN, Ports 8081/8082): `docker compose -f docker-compose.demo.yml up -d --build`
- Gesamtes Image: `docker compose up -d --build`, Tests im Container:
  `docker compose --profile test run --rm --build tests`

Hinweis: Die Shell ist fish. Falls Docker „permission denied“ meldet, ist die Gruppe `docker` in der
Sitzung noch nicht aktiv; dann Befehle als Bash-Skript über `echo "bash skript.sh" | newgrp docker`
ausführen.
