"""Launch the local research demo with an isolated database and fictional accounts."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--data-dir', type=Path, default=ROOT / '.runtime')
    parser.add_argument('--block-external-network', action='store_true',
                        help='Verification mode: allow loopback connections only in this process.')
    args = parser.parse_args()
    os.environ['EXPLAINDR_DATA_DIR'] = str(args.data_dir.resolve())
    os.environ['EXPLAINDR_FRONTEND_DIST'] = str(ROOT / 'app/frontend/dist')
    os.environ['EXPLAINDR_EDUCATIONAL_DEMO'] = '1'
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    os.environ.setdefault('OMP_NUM_THREADS', '2')
    os.environ.setdefault('MKL_NUM_THREADS', '2')
    if args.block_external_network:
        import faulthandler
        faulthandler.dump_traceback_later(40, repeat=True)
        import socket
        original_connect = socket.socket.connect
        def local_connect(sock, address):
            if isinstance(address, tuple) and address[0] not in ('127.0.0.1', 'localhost', '::1'):
                raise OSError('External networking blocked for ExplainDR verification')
            return original_connect(sock, address)
        socket.socket.connect = local_connect
        # Confirm the guard is active before loading the application.
        with socket.socket() as probe:
            try:
                probe.connect(('192.0.2.1', 443))
            except OSError as exc:
                assert 'blocked' in str(exc)
            else:
                raise RuntimeError('Network guard did not block the probe')
        print('External connection guard active; loopback only.', flush=True)
    sys.path.insert(0, str(ROOT / 'app/backend'))
    import database
    import session_store
    fresh = not database.DB_PATH.is_file()
    database.init_db()
    if fresh:
        session_store.migrate(database.DB_PATH)
        database.create_user('admin', 'DemoAdmin123!', 'Fictional Administrator', 'admin', 'active')
        database.create_user('clinician', 'DemoClinician123!', 'Fictional Clinician', 'clinician', 'active')
        database.create_patient('DEMO-001', 'Fictional Research Example', 58, 'Female')
        print('Created fictional demo accounts and one empty patient record; no predictions seeded.', flush=True)
    print('Loading local application and model.', flush=True)
    import uvicorn
    uvicorn.run('main:app', host='127.0.0.1', port=args.port, log_level='info')


if __name__ == '__main__':
    main()
