"""Bundle the official Python runtime and pinned dependencies without an installer dependency."""
import argparse
from importlib import metadata
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    base = Path(sys.base_prefix)
    for name in ['python.exe', 'pythonw.exe', 'python3.dll', 'python312.dll',
                 'vcruntime140.dll', 'vcruntime140_1.dll', 'LICENSE.txt']:
        source = base / name
        if source.is_file():
            shutil.copy2(source, out / name)
    shutil.copytree(base / 'DLLs', out / 'DLLs', dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    shutil.copytree(base / 'Lib', out / 'Lib', dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('site-packages', '__pycache__', '*.pyc', 'test', 'tests', 'idlelib', 'turtledemo'))
    packages = out / 'Lib/site-packages'
    packages.mkdir(parents=True, exist_ok=True)
    versions = {}
    for line in (ROOT / 'requirements-offline-tested.txt').read_text().splitlines():
        match = re.fullmatch(r'([^=]+)==(.+)', line.strip())
        if not match:
            continue
        name, expected = match.groups()
        dist = metadata.distribution(name)
        assert dist.version == expected, (name, expected, dist.version)
        versions[name] = dist.version
        for item in dist.files or []:
            relative = Path(str(item))
            if '..' in relative.parts or relative.suffix == '.pyc' or '__pycache__' in relative.parts:
                continue
            source = Path(dist.locate_file(item))
            if source.is_file():
                target = packages / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
    ignore = shutil.ignore_patterns('__pycache__', '*.pyc', '*.db', '*.sqlite', '*.sqlite3', '.runtime', 'node_modules')
    shutil.copytree(ROOT / 'app/backend', out / 'app/backend', dirs_exist_ok=True, ignore=ignore)
    shutil.copytree(ROOT / 'app/frontend/dist', out / 'app/frontend/dist', dirs_exist_ok=True)
    shutil.copytree(ROOT / 'app/frontend/src', out / 'app/frontend/src', dirs_exist_ok=True)
    # A bundled interpreter must not search the developer's Python installation or PYTHONPATH.
    (out / 'python312._pth').write_text('.\nLib\nDLLs\nLib/site-packages\napp/backend\nimport site\n', encoding='utf-8')
    (out / 'RUNTIME-VERSIONS.json').write_text(json.dumps({'python': sys.version, 'dependencies': versions}, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'runtime': str(out), 'packages': len(versions), 'python_bundled': True}))


if __name__ == '__main__':
    main()
