"""Archive a prepackaged Windows application; never include runtime patient records."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app-directory', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    root = args.app_directory.resolve()
    output = args.output.resolve()
    assert root.is_dir() and (root / 'ExplainDR.exe').is_file()
    assert not output.is_relative_to(root)
    files = sorted(p for p in root.rglob('*') if p.is_file())
    for file in files:
        assert not file.is_symlink(), file
        relative = file.relative_to(root)
        assert not any(part in {'.git', '.runtime', 'verification', '__pycache__'} for part in relative.parts), relative
        assert file.suffix.lower() not in {'.db', '.sqlite', '.sqlite3', '.pyc'}, relative
        assert not file.name.startswith('.env'), relative
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for file in files:
            archive.write(file, Path('ExplainDR') / file.relative_to(root))
        archive.write(Path(__file__).with_name('README.md'), 'ExplainDR/START-HERE.md')
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
    with output.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    (output.parent / 'SHA256SUMS.txt').write_text(f'{digest}  {output.name}\n', encoding='utf-8')
    receipt = {'filename': output.name, 'bytes': output.stat().st_size,
               'sha256': digest, 'files': len(files) + 1,
               'maximum_relative_path_characters': max(len(str(p.relative_to(root))) for p in files),
               'contains_patient_database': False, 'zip_integrity_passed': True}
    (output.parent / 'portable-package-check.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
