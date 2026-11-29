"""Baut ein eigenständiges Quiz-ZIP für das aktuelle Betriebssystem."""
import platform
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    system = platform.system()
    if system not in ('Darwin', 'Windows'):
        raise SystemExit('Bitte auf macOS oder Windows ausführen.')
    project = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(project))
    from app import load_questions

    load_questions(project / 'questions.json')
    mac = system == 'Darwin'
    target = 'macOS' if mac else 'Windows'
    name = f'Bibelquiz-{target}-{platform.machine()}'
    output = project / 'dist'
    output.mkdir(exist_ok=True)
    executable = 'Bibelquiz' if mac else 'Bibelquiz starten.exe'

    with TemporaryDirectory() as temp:
        work = Path(temp)
        package = work / name
        package.mkdir()
        subprocess.run([
            sys.executable, '-m', 'PyInstaller', '--onefile', '--console',
            '--name', Path(executable).stem, '--distpath', str(package),
            '--workpath', str(work / 'build'), '--specpath', str(work),
            '--add-data', f'{project / "templates"}:templates',
            '--add-data', f'{project / "static"}:static',
            str(project / 'app.py'),
        ], cwd=project, check=True)
        for filename in ('questions.json', 'categories.json'):
            source = project / filename
            if source.is_file():
                shutil.copyfile(source, package / filename)

        if mac:
            launcher = package / 'Bibelquiz starten.command'
            launcher.write_text('#!/bin/bash\ncd -- "$(dirname -- "$0")" || exit 1\nexec ./Bibelquiz "$@"\n', encoding='utf-8')
            launcher.chmod(0o755)

        start = 'Bibelquiz starten.command' if mac else executable
        setup = './Bibelquiz --setup' if mac else '"Bibelquiz starten.exe" --setup'
        package.joinpath('Lies mich.txt').write_text(
            f'ZIP vollständig entpacken und „{start}“ doppelklicken.\n'
            'Das Quiz öffnet sich im Standardbrowser. Zum Beenden das Startfenster schließen.\n'
            'Für die Fragenverwaltung zuerst im Paketordner bei geschlossenem Quiz ausführen:\n'
            f'{setup}\n'
            'Danach das Quiz starten und die im Startfenster angezeigte Verwaltungsadresse öffnen.\n',
            encoding='utf-8',
        )
        archive = shutil.make_archive(str(output / name), 'zip', root_dir=work, base_dir=name)
        print(archive)


if __name__ == '__main__':
    main()
