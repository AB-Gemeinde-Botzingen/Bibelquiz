# Entdecke die Bibel!

Mit dem Bibelquiz kannst du am Computer spielen oder eine Quizstation für deine Gemeinde einrichten. Es gibt ein Glücksrad, drei Schwierigkeitsstufen und eine Verwaltung für Fragen, Kategorien und das Logo.

## Auf Windows oder Mac spielen

1. Öffne die [Download-Seite auf GitHub](https://github.com/AB-Gemeinde-Botzingen/Bibelquiz/releases/latest). Scrolle zum Abschnitt **Assets** und lade die passende ZIP-Datei herunter.

   | Dein Computer | Datei |
   | --- | --- |
   | Windows-PC mit Intel- oder AMD-Prozessor | `Bibelquiz-Windows-AMD64.zip` |
   | Mac mit Apple-Chip, z. B. M1, M2 oder M3 | `Bibelquiz-macOS-arm64.zip` |
   | Mac mit Intel-Prozessor | `Bibelquiz-macOS-x86_64.zip` |

   Auf dem Mac findest du diese Angabe unter ** → Über diesen Mac**. Wähle die ZIP-Datei, deren Name mit **Bibelquiz-** beginnt.

2. **Entpacke das ZIP.** Auf Windows rechtsklicken, **Alle extrahieren** und dann **Extrahieren** wählen. Auf dem Mac genügt ein Doppelklick auf das ZIP.
3. Öffne den entpackten Ordner und doppelklicke auf **Bibelquiz starten** (`.exe` auf Windows, `.command` auf dem Mac). Das Quiz öffnet sich im Browser. Falls der Browser geschlossen bleibt, kopiere die Adresse hinter **Quiz** aus dem Startfenster in die Adressleiste.

Für den Download über GitHub brauchst du Zugang zum privaten Repository.
Wenn dir jemand das passende ZIP direkt weitergibt, kannst du gleich mit
Schritt 2 anfangen. Zum Spielen brauchst du weder Python noch ein Konto.
Das Quiz funktioniert offline. Lass das Startfenster beim Spielen geöffnet
und schließe es, wenn du fertig bist.

### Fragen oder Logo ändern

Für die Verwaltung legst du einmalig ein Passwort mit mindestens zehn Zeichen an:

1. Schließe das Quiz-Startfenster, falls es gerade geöffnet ist.
2. Öffne eine Eingabeaufforderung im entpackten Ordner.
   - **Windows:** Öffne den Ordner im Explorer, klicke oben in die Adressleiste, tippe `cmd` ein und drücke **Enter**. Gib dann `"Bibelquiz starten.exe" --setup` ein.
   - **Mac:** Öffne **Terminal** über Spotlight. Ziehe die Datei **Bibelquiz** aus dem entpackten Ordner ins Terminal, tippe danach ein Leerzeichen und `--setup` ein und drücke **Enter**.
3. Gib dein neues Passwort zweimal ein. Beim Tippen bleiben die Zeichen im Fenster unsichtbar.
4. Starte das Quiz wieder. Kopiere die Adresse hinter **Verwaltung** aus dem Startfenster in den Browser und melde dich an. Unter **Logo** kannst du ein Bild hochladen und die Vorschau prüfen. [Details zum Logo-Wechsel](#logo-ändern)

Beim Start kann das Betriebssystem eine Sicherheitsmeldung zeigen, weil das Paket keine offizielle Herstellersignatur trägt. Prüfe in diesem Fall, ob das ZIP von der GitHub-Download-Seite oben stammt. [Apple-Hilfe zu Startmeldungen](https://support.apple.com/de-de/102445)

## Mit Python im Projektordner starten

Im Projektordner:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
chmod +x start.sh deployment/start-kiosk.sh
./start.sh --setup
./start.sh
```

Im Browser **http://127.0.0.1:5000/** öffnen. Verwaltung: **http://127.0.0.1:5000/admin**. Stoppen mit `Strg+C` im Terminal. `start.sh` funktioniert auch aus anderen Arbeitsverzeichnissen. Es installiert nichts und benötigt nach der Einrichtung kein Internet.

`--setup` fragt zweimal nach einem Passwort (mindestens zehn Zeichen). In `config.json` liegen nur der Passwort-Hash und ein zufälliger Sitzungsschlüssel. Ohne Einrichtung sind Verwaltungszugriffe gesperrt; Spielen ist möglich. Nach Passwortänderungen den Server neu starten. `config.json` nicht veröffentlichen. Für eine neue Sitzung aller Besucher und Administratoren kann bei gestopptem Server die Datei entfernt und anschließend `--setup` ausgeführt werden.

## Neue Version veröffentlichen

GitHub Actions baut ZIP-Dateien für Macs mit Apple-Chip, Intel-Macs und
Windows x64. Bei Pull Requests und Pushes auf `main` stehen die ZIPs im
jeweiligen Actions-Lauf als Artefakte bereit. Ein manueller Lauf über
**Actions → Desktop-Builds → Run workflow** baut dieselben Pakete.

Für eine neue Download-Version müssen die Änderungen zuerst auf GitHub sein.
Ein Tag markiert den Stand, der veröffentlicht werden soll. Die folgenden
Befehle im Projektordner auf dem gewünschten Commit ausführen und
`v1.0.0` bei späteren Releases durch die neue Versionsnummer ersetzen:

```bash
git tag -a v1.0.0 -m "Bibelquiz v1.0.0"
git push origin v1.0.0
```

Unter [Actions](https://github.com/AB-Gemeinde-Botzingen/Bibelquiz/actions/workflows/desktop-release.yml)
siehst du den Fortschritt. Sobald alle Tests und Builds erfolgreich sind,
erscheint die neue Version mit allen drei ZIPs unter
[Releases](https://github.com/AB-Gemeinde-Botzingen/Bibelquiz/releases).

Die Pakete enthalten den Katalog aus `deployment/release-catalog/` im
getaggten Commit. Für einen neuen Katalog die geprüften Fassungen von
`questions.json` und `categories.json` dorthin kopieren und vor dem Tag
committen. Die lokale `config.json` bleibt privat.

## ZIP für Mac oder Windows lokal bauen

Den Build auf dem Zielbetriebssystem im Projektordner ausführen. Python und
Internet werden für den Build benötigt. `questions.json` und, falls vorhanden,
`categories.json` vor dem Build in den Projektordner legen.

**Mac (Terminal)**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt "PyInstaller>=6.11,<7"
.venv/bin/python deployment/build-desktop.py
```

**Windows (Eingabeaufforderung)**

```bat
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt "PyInstaller>=6.11,<7"
.venv\Scripts\python.exe deployment\build-desktop.py
```

Das fertige ZIP liegt in `dist/`. Es enthält Python, Flask, den aktuellen
Fragenkatalog und die Kategorien. Die private `config.json` bleibt im
Projektordner. Für Intel-Macs und Macs mit Apple-Chip jeweils mit einer
Python-Installation für die entsprechende Architektur bauen.

Zum Spielen das ZIP vollständig entpacken und **Bibelquiz starten.command**
(Mac) oder **Bibelquiz starten.exe** (Windows) doppelklicken. Der Browser
öffnet sich automatisch. Zum Beenden das Startfenster schließen. Im ZIP
steht, wie man bei Bedarf ein eigenes Passwort für die Verwaltung einrichtet.
Die Pakete sind für die lokale Weitergabe gedacht. Bei heruntergeladenen,
nicht offiziell signierten Paketen kann das Betriebssystem beim ersten Start
eine Sicherheitsmeldung anzeigen.

## Ubuntu einrichten

Die Installation benötigt einmalig Internet oder zuvor bereitgestellte Pakete. Beispiel für einen normalen Ubuntu-Desktop:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip curl
sudo snap install chromium
```

Projekt z. B. unter `/home/bibelquiz/Bibelquiz` ablegen. Installation und Passwort wie oben **als Desktopbenutzer**, nicht als root, ausführen. Der Benutzer muss das Projektverzeichnis und `questions.json` schreiben können; temporäre Dateien werden neben dem Katalog angelegt.

### Flask beim Einschalten starten

`deployment/bibelquiz.service` bearbeiten: `User`, `Group`, `WorkingDirectory` und `ExecStart` auf den tatsächlichen Benutzer und den **absoluten** Installationspfad setzen. Die Vorlage verwendet den Benutzer `bibelquiz`.

```bash
sudo cp deployment/bibelquiz.service /etc/systemd/system/bibelquiz.service
sudo systemctl daemon-reload
sudo systemctl enable --now bibelquiz.service
systemctl status bibelquiz.service
```

Nicht gleichzeitig `./start.sh` und den Dienst starten: Beide verwenden Port 5000.

```bash
sudo systemctl restart bibelquiz.service
journalctl -u bibelquiz.service -n 50 --no-pager
```

Flask bindet ausschließlich an `127.0.0.1:5000`, ohne Debugger und ohne automatischen Reload. Für diesen einzelnen lokalen Kiosk wird bewusst der einfache Flask-Server eingesetzt. Er ist nicht als öffentlich erreichbarer Webserver vorgesehen. Laufende Runden liegen im Arbeitsspeicher und werden bei einem Serverneustart beendet.

### Chromium nach Desktopanmeldung öffnen

In Ubuntu unter **Einstellungen → Benutzer** die automatische Anmeldung für den Kioskbenutzer aktivieren. Falls nötig zunächst entsperren. Unter **Einstellungen → Energie** automatisches Suspendieren deaktivieren; unter **Datenschutz und Sicherheit → Bildschirmsperre** Bildschirmabschaltung und automatische Sperre für den Veranstaltungsbetrieb ausschalten. Die Bezeichnungen können je nach Ubuntu-Desktop etwas abweichen.

Als Kioskbenutzer diese Datei anlegen:

```bash
mkdir -p ~/.config/autostart
nano ~/.config/autostart/bibelquiz.desktop
```

Inhalt, mit dem tatsächlichen absoluten Pfad (kein `~`):

```ini
[Desktop Entry]
Type=Application
Name=Bibelquiz Kiosk
Exec=/home/bibelquiz/Bibelquiz/deployment/start-kiosk.sh
Terminal=false
X-GNOME-Autostart-enabled=true
```

Damit startet systemd den Server beim Booten; nach automatischer Desktopanmeldung wartet das Kioskskript auf den Server und öffnet Chromium im Kioskmodus. Chromium wird nach dem Schließen erneut gestartet. Für Wartung das Skript z. B. über ein separates Terminal beenden:

```bash
pkill -f '[s]tart-kiosk.sh'
```

Danach Chromium mit `Alt+F4` schließen. Der Flask-Dienst läuft weiter. Um den Browserautostart vorübergehend zu deaktivieren, die `.desktop`-Datei aus `~/.config/autostart` verschieben.

Die Skripte ersetzen keine Betriebssystemeinrichtung: Automatische Desktopanmeldung, Bildschirmverhalten und ein echter Neustart müssen auf dem Ubuntu-Zielgerät einmal überprüft werden.

## Logo ändern

Im Browser die Verwaltung unter `/admin` öffnen und anmelden. Im Bereich
**Logo** eine PNG-, JPEG- oder WebP-Datei auswählen, die Vorschau prüfen und
**Logo speichern** wählen. Die Datei darf bis zu 2 MB groß sein und bis zu
16 Megapixel haben. Das Logo erscheint auf der Quiz- und Adminseite sowie
im Browser-Tab. Eine bereits geöffnete Quizseite bei Bedarf neu laden.

**Standardlogo wiederherstellen** setzt das mitgelieferte Gemeindelogo
wieder ein. Das eigene Logo bleibt als `logo.png` neben
`questions.json` erhalten und kann beim Umzug mitkopiert werden.

Bei einer bestehenden Python-Installation vor dem Neustart die
Abhängigkeiten aus `requirements.txt` erneut installieren. Bei einem
Desktop-ZIP ist die Bildbibliothek bereits enthalten.

## Fragen bearbeiten

Unter **Kategorien** einen Namen eingeben und **Kategorie anlegen** wählen. Die neue Kategorie steht sofort im Frageneditor zur Auswahl und erscheint nach der ersten gespeicherten Frage im Glücksrad. Leere zusätzliche Kategorien werden beim Drehen ausgelassen. Selbst angelegte Kategorien lassen sich mit **Löschen** nach Bestätigung entfernen, auch mit zugeordneten Fragen entfernen. Eine zusätzliche Abfrage bestätigt das endgültige Mitlöschen dieser Fragen; bei Abbrechen bleibt alles erhalten. Mindestens fünf Fragen pro Level müssen erhalten bleiben. Die sechs vorgegebenen Kategorien bleiben für den Grundkatalog erhalten. Namen dürfen höchstens 60 Zeichen lang sein und müssen eindeutig sein. Kategorien werden in `categories.json` neben `questions.json` gespeichert und überstehen Serverneustarts. Diese Datei bei Sicherungen und beim Umzug mitnehmen; der Fragenexport enthält nur Fragen. Vor einem Import auf einem anderen Gerät die zusätzlichen Kategorien dort anlegen oder `categories.json` übernehmen.

1. `/admin` separat öffnen und mit dem lokalen Passwort anmelden.
2. Eine Frage mit **Bearbeiten** öffnen oder **Neue Frage** wählen.
3. Thema, Level, Fragetyp, Antworten, richtige Antwort, Erklärung und Bibelstelle eintragen. Vor dem Speichern die biblische Richtigkeit selbst prüfen.
4. Mit **Frage speichern** übernehmen. **Löschen** fragt nach Bestätigung.
5. **JSON exportieren** sichert den Katalog. **JSON importieren** ersetzt nach Bestätigung den gesamten Katalog; vorher exportieren.

Es bleiben mindestens fünf Fragen pro Level und eine pro Glücksradkategorie erforderlich. Ungültige Änderungen werden abgewiesen. Dateien über 2 MB und Kataloge über 2000 Fragen werden abgelehnt. Gespeichert wird in einer vollständig geschriebenen temporären Datei mit anschließendem atomarem Ersetzen; bei einem Schreibfehler bleibt die alte Datei erhalten. Ein Import wird vollständig geprüft, bevor er den Katalog ersetzt. Mehrere gleichzeitig geöffnete Editoren sollten nicht dieselbe Frage bearbeiten: Die letzte gültige Änderung gilt.

Der Browsereditor erfordert keine Programmierung. Direkte Bearbeitung von `questions.json` ist ebenfalls möglich, aber nur bei gestopptem Server und mit anschließender Validierung:

```bash
.venv/bin/python -c 'from app import load_questions; load_questions("questions.json"); print("Katalog gültig")'
```

Beispielformat eines Eintrags (ein vollständiger Katalog braucht alle Themen und Level):

```json
{
  "id": "eigene-frage-001",
  "category": "Jesus",
  "difficulty": "Entdecker",
  "type": "multiple_choice",
  "question": "Wo wurde Jesus geboren?",
  "options": ["Bethlehem", "Rom", "Athen", "Jericho"],
  "correct": 0,
  "explanation": "Lukas berichtet von Jesu Geburt in Bethlehem.",
  "reference": "Lukas 2,4–7"
}
```

`correct` ist der Index ab **0**. Wahr/Falsch verwendet `type: "true_false"` und genau `options: ["Wahr", "Falsch"]`. IDs müssen eindeutig sein. Jede Frage hat genau die oben gezeigten Felder. Kategorien und Level müssen den Schreibweisen in der Oberfläche entsprechen.

## Spielverhalten

- Das Glücksrad wählt jede der mit Fragen gefüllten Kategorien mit gleicher Wahrscheinlichkeit. Eine zufällige Frage dieses Themas folgt. Der Segmentmittelpunkt landet genau unter dem oberen Zeiger; Ergebnis und Frage verwenden dieselbe serverseitig ausgewählte Kategorie.
- Das Wissensquiz wählt fünf unterschiedliche Fragen des gewählten Levels. Jede richtige Antwort zählt 100 Punkte, maximal 500. Eine Frage lässt sich nur einmal werten.
- Beide Modi zeigen Lösung, kurze Erklärung und Bibelstelle. Die Ergebnisansicht lädt zu einer neuen Runde ein.
- Nach 90 Sekunden ohne Berührung, Maus- oder Tastaturinteraktion kehrt die Spieleroberfläche zum Start zurück. Während der Drehung einschließlich Themenanzeige pausiert der Reset. Danach beginnen neue 90 Sekunden. Die Administration hat keinen Spielerreset.
- Dezente Animationen und wechselnde Einladungstexte laufen auf dem Startbildschirm. Die Bedienung reagiert sofort auf Touch. Die Systemeinstellung für reduzierte Bewegung wird berücksichtigt.

## Offlinebetrieb

Alle Laufzeitdateien liegen lokal, einschließlich der installierten Flask-Abhängigkeiten in `.venv`. Die Oberfläche verwendet Systemschriften und lokal erzeugte SVG/CSS-Grafiken, keine Webfonts, CDNs oder Online-APIs. Quellenlinks in dieser Anleitung dienen ausschließlich der redaktionellen Prüfung und werden von der Anwendung nicht angefragt.

Für die Einrichtung auf einem bereits vom Internet getrennten Linux-Gerät zuvor auf einem passenden Rechner (gleiche Python-Version und Plattform) einen Paketordner erstellen und mitnehmen:

```bash
python3 -m pip download -r requirements.txt -d wheelhouse
```

Auf dem Zielgerät:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --no-index --find-links=wheelhouse -r requirements.txt
```

Python, `venv`, curl und Chromium müssen dort schon installiert sein oder ebenfalls als passende Ubuntu-Pakete bereitgestellt werden. Eine `.venv` von macOS nicht nach Linux kopieren; dort neu erstellen.

## Redaktionelle Quellen

36 eigene Fragen und kurze Erläuterungen, keine übernommenen längeren Bibelzitate. Je zwölf Fragen pro Schwierigkeitsgrad und sechs pro Kategorie. Maßgeblich sind die angegebenen Bibelstellen, geprüft anhand der Lutherbibel 2017 im ERF Bibleserver. Die Prüfung ist redaktionell; die Formatvalidierung ersetzt sie nicht.

- [1. Mose 1](https://www.bibleserver.com/LUT/1.Mose1), [7](https://www.bibleserver.com/LUT/1.Mose7), [9](https://www.bibleserver.com/LUT/1.Mose9)
- [2. Mose 2](https://www.bibleserver.com/LUT/2.Mose2), [20](https://www.bibleserver.com/LUT/2.Mose20)
- [Josua 6](https://www.bibleserver.com/LUT/Josua6), [Rut 1](https://www.bibleserver.com/LUT/Rut1), [1. Samuel 17](https://www.bibleserver.com/LUT/1.Samuel17)
- [1. Könige 3](https://www.bibleserver.com/LUT/1.K%C3%B6nige3), [Daniel 6](https://www.bibleserver.com/LUT/Daniel6), [Jona 2](https://www.bibleserver.com/LUT/Jona2)
- [Lukas 2](https://www.bibleserver.com/LUT/Lukas2), [15](https://www.bibleserver.com/LUT/Lukas15)
- [Markus 4](https://www.bibleserver.com/LUT/Markus4), [6](https://www.bibleserver.com/LUT/Markus6), [14](https://www.bibleserver.com/LUT/Markus14)
- [Johannes 2](https://www.bibleserver.com/LUT/Johannes2), [11](https://www.bibleserver.com/LUT/Johannes11), [20](https://www.bibleserver.com/LUT/Johannes20)
- [Apostelgeschichte 1](https://www.bibleserver.com/LUT/Apostelgeschichte1), [9](https://www.bibleserver.com/LUT/Apostelgeschichte9)

## Tests und Prüfstand

```bash
.venv/bin/python -m unittest discover -s tests -v
bash -n start.sh deployment/start-kiosk.sh
```

Automatisiert geprüft: Frageformat, Mindestumfang, doppelte IDs, Antwortindizes, Wahr/Falsch, richtige und falsche Antworten, Punkte, JSON-Rundlauf, Erhalt der alten Datei bei Validierungs- und Schreibfehlern, Administratorzugang, CSRF, Erstellen/Bearbeiten/Löschen/Import/Export, fünf unterschiedliche Quizfragen pro Level, doppelte Antwortabgabe, Reset, Kategoriezuordnung und unveränderte laufende Fragen bei Katalogänderungen.

Ergebnis am 12.10.2026: **14 Tests erfolgreich**, Shell-Syntaxprüfungen erfolgreich. Ein manueller Test auf einem echten Ubuntu-Touchmonitor samt Chromium-Animation, 90-Sekunden-Reset und Boot-Autostart steht noch aus; das Entwicklungsgerät ist macOS. Browserdarstellung und Hardwareverhalten sind damit noch nicht abschließend bestätigt.

## 17-Zoll-Touchbildschirm

Die Spieleroberfläche verwendet mindestens 64 Pixel hohe Touchziele, 72 Pixel hohe Hauptaktionen und große Antwortflächen mit 23–25 Pixel Schrift. Sie berücksichtigt neben der Breite auch die verfügbare Höhe. Die vorgesehenen Querformate sind 1280×1024, 1366×768 und 1920×1080 bei 100 % Browserzoom. Die tatsächliche Auflösung und Desktopskalierung bestimmen den nutzbaren Platz; 17 Zoll allein legt ihn nicht fest.

Auf kurzen Displays werden nach der Antwort die Auswahlflächen durch die Auswertung ersetzt. Die eigene Antwort, die richtige Lösung, die Erklärung und die Bibelstelle bleiben sichtbar. Bei langen selbst angelegten Fragen bleibt Scrollen möglich, damit kein Inhalt abgeschnitten wird. Der Frageneditor behält sein unabhängiges Wartungslayout.

Am Zielgerät Chromium mit `Strg+0` auf 100 % Browserzoom stellen und einmal alle Ansichten testen. Besonders prüfen: längste Frage, Antwortauswertung, Weiter-Schaltfläche und Glücksrad. Die Anpassungen sind noch nicht auf dem tatsächlichen Touchmonitor visuell geprüft.

## Gemeindefarben

Die Farben orientieren sich am [öffentlichen Farbstylesheet der Gemeindewebsite](https://www.ev-gemeinde-boetzingen.de/build/color-schemes/ostsee-DfUrBqtM.css): Dunkelblau `#003B73`, Hellblau `#96ADCB`, Weiß `#FFFFFF`, warme helle Flächen `#F4F2EF` und `#D2CCBE` sowie Dunkelrot `#7C1212`. Die Palette liegt vollständig im lokalen CSS und im Glücksrad-JavaScript. Richtige Antworten behalten zur eindeutigen Rückmeldung ein zurückhaltendes Grün mit Häkchen; falsche Antworten verwenden Dunkelrot mit Kreuz.

Das Original-Gemeindelogo aus der Website ist unter `static/images/gemeinde-logo.png` lokal gespeichert und wird im Kopfbereich der Spieleroberfläche und der Verwaltung proportional angezeigt. Es benötigt keine Internetverbindung.

Das Glücksrad lässt sich direkt mit dem Finger anschieben: Es folgt der Bewegung und dreht nach dem Loslassen in derselben Richtung weiter. Ein kurzer Tipp startet keine Runde. Abgebrochene Gesten setzen das Rad zurück. Die Schaltfläche bleibt verfügbar; die Kategorie wird weiterhin zufällig gewählt.
