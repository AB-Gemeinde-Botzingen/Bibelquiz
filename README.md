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
3. Öffne den entpackten Ordner und doppelklicke **Bibelquiz starten**. Falls sich der Browser nicht öffnet, kopiere die Adresse hinter **Quiz** aus dem Startfenster in den Browser.

Zum Spielen brauchst du weder Python noch Internet. Zum Beenden schließt du das Startfenster.

## Fragen, Kategorien und Logo ändern

1. Schließe das Quiz und lege einmalig ein Admin-Passwort mit mindestens zehn Zeichen an.
   - **Windows:** Tippe in die Adressleiste des entpackten Ordners `cmd` und drücke **Enter**. Führe dann `"Bibelquiz starten.exe" --setup` aus.
   - **Mac:** Öffne **Terminal**, ziehe die Datei **Bibelquiz** hinein und ergänze ein Leerzeichen und `--setup`. Drücke **Enter**.
2. Gib das Passwort zweimal ein. Die Eingabe bleibt dabei unsichtbar.
3. Starte das Quiz und öffne die Adresse hinter **Verwaltung** im Startfenster. Dort kannst du den Katalog bearbeiten, als JSON sichern und unter **Logo** ein PNG-, JPEG- oder WebP-Bild bis 2 MB und 16 Megapixel hochladen oder das Standardlogo wiederherstellen.

Für einen Umzug oder ein Update sichere `questions.json`, `categories.json` und, falls vorhanden, `logo.png` aus dem Programmordner. Behandle `config.json` mit dem Admin-Passworthash und dem Sitzungsschlüssel als privat.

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
