#!/usr/bin/env python3
"""Exercise real native NetLogo widgets; requires an available graphical display."""
import argparse
import os
from pathlib import Path
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'evidence' / ('gui-' + uuid.uuid4().hex[:8]))
    args = parser.parse_args()
    runtime = Path(os.environ.get('NETLOGO_HOME', str(Path.home() / '.local/share/netlogo/NetLogo-6.4.0-64')))
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f'Refusing nonempty evidence directory: {output}')
    output.mkdir(parents=True, exist_ok=True)
    build = Path(os.environ.get('TMPDIR', str(Path.home() / '.hermes/cache/scratch'))) / 'flocklab-gui-classes'
    build.mkdir(parents=True, exist_ok=True)
    jars = str(runtime / 'lib/app/*')
    subprocess.run(['javac', '--release', '17', '-cp', jars, '-d', str(build), str(ROOT / 'tests/GuiSmoke.java')], check=True)
    command = ['java', '-Xmx1g', '-Dfile.encoding=UTF-8',
               f'-Dnetlogo.extensions.dir={runtime}/extensions', f'-Dnetlogo.models.dir={runtime}/models',
               '--add-exports=java.base/java.lang=ALL-UNNAMED', '--add-exports=java.desktop/sun.awt=ALL-UNNAMED',
               '--add-exports=java.desktop/sun.java2d=ALL-UNNAMED',
               '-cp', f'{build}{os.pathsep}{jars}', 'GuiSmoke', str(ROOT / 'FlockLab.nlogo'), str(output)]
    subprocess.run(command, cwd=runtime, check=True, timeout=120)

if __name__ == '__main__':
    main()
