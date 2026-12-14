"""Baut ein eigenständiges Quiz-ZIP für das aktuelle Betriebssystem."""

import platform
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    system = platform.system()
    if system not in ("Darwin", "Windows"):
        raise SystemExit("Bitte auf macOS oder Windows ausführen.")
    project = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(project))
    from app import load_questions

    load_questions(project / "questions.json")
    mac = system == "Darwin"
    target = "macOS" if mac else "Windows"
    name = f"Bibelquiz-{target}-{platform.machine()}"
    output = project / "dist"
    output.mkdir(exist_ok=True)
    executable = "Bibelquiz" if mac else "Bibelquiz starten.exe"

    with TemporaryDirectory() as temp:
        work = Path(temp)
        package = work / name
        package.mkdir()
        catalog = ["questions.json", "categories.json"]
        catalog = [
            project / filename for filename in catalog if (project / filename).is_file()
        ]
        if mac:
            distpath = work / "mac-build"
            options = [
                "--onedir",
                "--windowed",
                "--osx-bundle-identifier",
                "de.abgemeinde-boetzingen.bibelquiz",
                "--icon",
                str(project / "static" / "images" / "book-icon.png"),
            ]
            for source in catalog:
                options.extend(["--add-data", f"{source}:catalog"])
        else:
            distpath = package
            options = ["--onefile", "--console", "--exclude-module", "tkinter"]
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                *options,
                "--name",
                Path(executable).stem,
                "--distpath",
                str(distpath),
                "--workpath",
                str(work / "build"),
                "--specpath",
                str(work),
                "--add-data",
                f"{project / 'templates'}:templates",
                "--add-data",
                f"{project / 'static'}:static",
                str(project / "app.py"),
            ],
            cwd=project,
            check=True,
        )
        if mac:
            shutil.move(distpath / "Bibelquiz.app", package)
            instructions = (
                "ZIP entpacken und Bibelquiz.app im Finder öffnen.\n"
                "Das Quiz öffnet sich im Standardbrowser.\n"
                "Bei einer macOS-Warnung zuerst prüfen, ob das ZIP vom offiziellen Release stammt. "
                "Dann unter Systemeinstellungen → Datenschutz & Sicherheit „Dennoch öffnen“ wählen.\n"
                "Für die Verwaltung im App-Fenster zuerst „Admin-Passwort setzen“ und danach "
                "„Verwaltung öffnen“ wählen. Zum Beenden die App schließen.\n"
                "Fragen, Kategorien und das Logo liegen unter "
                "~/Library/Application Support/Bibelquiz.\n"
            )
        else:
            for source in catalog:
                shutil.copyfile(source, package / source.name)
            instructions = (
                f"ZIP vollständig entpacken und „{executable}“ doppelklicken.\n"
                "Das Quiz öffnet sich im Standardbrowser. Zum Beenden das Startfenster schließen.\n"
                "Für die Fragenverwaltung zuerst im Paketordner bei geschlossenem Quiz ausführen:\n"
                f'"{executable}" --setup\n'
                "Danach das Quiz starten und die im Startfenster angezeigte Verwaltungsadresse öffnen.\n"
            )
        package.joinpath("Lies mich.txt").write_text(instructions, encoding="utf-8")
        if mac:
            archive = output / f"{name}.zip"
            zip_path = work / archive.name
            subprocess.run(
                ["ditto", "-c", "-k", "--keepParent", str(package), str(zip_path)],
                check=True,
            )
            zip_path.replace(archive)
        else:
            archive = shutil.make_archive(
                str(output / name), "zip", root_dir=work, base_dir=name
            )
        print(archive)


if __name__ == "__main__":
    main()
