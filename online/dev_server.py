"""Explicit local verification server; never used by the Vercel entrypoint."""
import argparse
from pathlib import Path
import secrets

from fastapi.staticfiles import StaticFiles
import uvicorn
from server import create_app
from verify_online import VerificationStore


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--port', type=int, default=8944)
    args = parser.parse_args()
    folder = args.data_dir.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    secret_file = folder / '.session-key'
    if not secret_file.exists():
        secret_file.write_text(secrets.token_urlsafe(48), encoding='utf-8')
    app = create_app(VerificationStore(folder / 'workspaces'), secret_file.read_text(), secure=False)
    app.mount('/', StaticFiles(directory=Path(__file__).parent / 'public', html=True))
    uvicorn.run(app, host='127.0.0.1', port=args.port, log_level='warning')


if __name__ == '__main__':
    main()
