"""Export committed source plus public runtime data; exclude local/private files."""
import argparse
import io
import json
import subprocess
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {'.git', '.codex-tmp', 'artifacts', '__pycache__', '.venv', '.pytest_cache',
            '.mypy_cache', '.ruff_cache', 'AI_TRANSCRIPT.md'}


def allowed(name):
    parts = Path(name).parts
    return not any(p in EXCLUDED or p.endswith(('.pyc', '.pyo')) or p.startswith('.env') and p != '.env.example' for p in parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/submission.zip')
    parser.add_argument('--source-only', action='store_true', help='Omit public runtime data; rebuild before docker build')
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    archive = subprocess.check_output(['git', 'archive', '--format=tar', 'HEAD'], cwd=ROOT)
    manifest = []
    with zipfile.ZipFile(args.output, 'w', compression=zipfile.ZIP_DEFLATED) as out:
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            for member in source:
                if member.isfile() and allowed(member.name):
                    out.writestr(member.name, source.extractfile(member).read())
                    manifest.append(member.name)
        if not args.source_only:
            for directory in ('data/corpus', 'data/financials', 'chroma_index'):
                if not (ROOT / directory).is_dir():
                    raise FileNotFoundError(f'{directory} missing; run README setup first')
                for path in sorted((ROOT / directory).rglob('*')):
                    name = path.relative_to(ROOT).as_posix()
                    if path.is_file() and allowed(name):
                        out.write(path, name)
                        manifest.append(name)
    args.output.with_suffix('.manifest.json').write_text(json.dumps({'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'files': manifest}, indent=2), encoding='utf-8')
    print(json.dumps({'archive': str(args.output), 'files': len(manifest), 'bytes': args.output.stat().st_size}))


if __name__ == '__main__':
    main()
