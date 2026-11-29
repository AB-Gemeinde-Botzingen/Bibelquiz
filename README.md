# Entdecke die Bibel!

Ein Offline-Bibelquiz für Gemeinden mit Glücksrad, drei Schwierigkeitsstufen und einer Verwaltung für Fragen, Kategorien und Logo.

## Spielen auf Windows und Mac

1. Öffne den [neuesten Release](https://github.com/AB-Gemeinde-Botzingen/Bibelquiz/releases/latest) und lade unter **Assets** die passende ZIP-Datei herunter.

   | Rechner | ZIP-Datei |
   | --- | --- |
   | Windows mit Intel- oder AMD-Prozessor | `Bibelquiz-Windows-AMD64.zip` |
   | Mac mit Apple-Chip | `Bibelquiz-macOS-arm64.zip` |
   | Mac mit Intel-Prozessor | `Bibelquiz-macOS-x86_64.zip` |

   Den Chip oder Prozessor deines Macs findest du unter ** → Über diesen Mac**.

2. Entpacke das ZIP vollständig. Wähle unter Windows per Rechtsklick **Alle extrahieren**. Auf dem Mac genügt ein Doppelklick auf das ZIP.
3. Öffne den entpackten Ordner. Doppelklicke auf dem Mac **Bibelquiz.app** und unter Windows **Bibelquiz starten.exe**. Das Quiz öffnet sich im Browser.

Zum Spielen brauchst du weder Python noch Internet. Zum Beenden schließt du das Startfenster.

**Mac meldet, dass Apple das Quiz nicht auf Schadsoftware überprüfen kann?** Wenn du das ZIP direkt aus dem GitHub-Release geladen hast, schließe die Meldung. Öffne **Systemeinstellungen → Datenschutz & Sicherheit**, scrolle nach unten und klicke auf **Dennoch öffnen**. Bestätige mit **Öffnen**. Falls der Knopf fehlt, versuche den Start erneut und öffne die Einstellungen direkt danach. [Apple-Anleitung](https://support.apple.com/de-de/102445)

## Fragen, Kategorien und Logo ändern

- **Mac:** Klicke im Bibelquiz-Fenster auf **Admin-Passwort setzen** und gib ein Passwort mit mindestens zehn Zeichen zweimal ein. Klicke danach auf **Verwaltung öffnen**.
- **Windows:** Schließe das Quiz. Tippe in die Adressleiste des entpackten Ordners `cmd` ein und führe `"Bibelquiz starten.exe" --setup` aus. Gib ein Passwort mit mindestens zehn Zeichen zweimal ein. Starte das Quiz wieder und öffne die Adresse hinter **Verwaltung** im Startfenster.

In der Verwaltung kannst du den Katalog bearbeiten, als JSON sichern und unter **Logo** ein PNG-, JPEG- oder WebP-Bild bis 2 MB und 16 Megapixel hochladen oder das Standardlogo wiederherstellen.

Für einen Umzug sichere `questions.json`, `categories.json` und, falls vorhanden, `logo.png`. Unter Windows liegen sie im Programmordner. Auf dem Mac öffnest du im Finder **Gehe zu → Gehe zum Ordner** und gibst `~/Library/Application Support/Bibelquiz` ein. Beim Wechsel vom alten Mac-Startskript kannst du diese Dateien bei geschlossener App aus dem alten Ordner dorthin kopieren. Die `config.json` enthält den Admin-Passworthash und den Sitzungsschlüssel und bleibt privat.

## Aus dem Quellcode starten

Auf macOS oder Linux im Projektordner ausführen. Kopiere den Release-Katalog nur bei einer frischen Installation in den Projektordner.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp deployment/release-catalog/{questions,categories}.json .
./start.sh
```

Öffne `http://127.0.0.1:5000/`. Für die Verwaltung zuerst bei beendetem Quiz `./start.sh --setup` ausführen und danach `/admin` öffnen.

Für eine Ubuntu-Quizstation gibt es einen [systemd-Dienst](deployment/bibelquiz.service) und ein [Chromium-Kioskskript](deployment/start-kiosk.sh). Passe im Dienst Benutzer und Installationspfad an.

## Tests und Releases

Tests ausführen mit `python -m unittest discover -s tests`.

[GitHub Actions](https://github.com/AB-Gemeinde-Botzingen/Bibelquiz/actions/workflows/desktop-release.yml) testet und baut die drei ZIPs. Ein Versions-Tag auf einem gepushten Commit veröffentlicht sie unter **Releases**.

```bash
git tag -a v1.0.1 -m "Bibelquiz v1.0.1"
git push origin v1.0.1
```

Für einen neuen Standardkatalog aktualisiere vor dem Tag die JSON-Dateien in [`deployment/release-catalog`](deployment/release-catalog/). Für einen lokalen Desktop-Build installiere auf dem Zielsystem zusätzlich `PyInstaller>=6.11,<7` und starte `python deployment/build-desktop.py`. Das ZIP liegt in `dist/`.

## Lizenz

[MIT](LICENSE)
