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
        import socket
        from ipaddress import ip_address
        original_connect = socket.socket.connect
        original_connect_ex = socket.socket.connect_ex
        original_sendto = socket.socket.sendto
        original_getaddrinfo = socket.getaddrinfo
        def check_address(address):
            if not isinstance(address, tuple):
                return
            host = address[0]
            try:
                local = host == 'localhost' or ip_address(host).is_loopback
            except ValueError:
                local = False
            if not local:
                raise OSError('External networking blocked for ExplainDR verification')
        def local_connect(sock, address):
            check_address(address)
            return original_connect(sock, address)
        def local_connect_ex(sock, address):
            check_address(address)
            return original_connect_ex(sock, address)
        def local_sendto(sock, *args):
            check_address(args[-1])
            return original_sendto(sock, *args)
        def local_getaddrinfo(host, *args, **kwargs):
            check_address((host, 0))
            return original_getaddrinfo(host, *args, **kwargs)
        socket.socket.connect = local_connect
        socket.socket.connect_ex = local_connect_ex
        socket.socket.sendto = local_sendto
        socket.getaddrinfo = local_getaddrinfo
        # Confirm the guard is active before loading the application.
        with socket.socket() as probe:
            try:
                probe.connect(('192.0.2.1', 443))
            except OSError as exc:
                assert 'blocked' in str(exc)
            else:
                raise RuntimeError('Network guard did not block the probe')
        for method in (lambda: socket.socket().connect_ex(('192.0.2.1', 443)),
                       lambda: socket.getaddrinfo('example.com', 443)):
            try:
                method()
            except OSError as exc:
                assert 'blocked' in str(exc)
            else:
                raise RuntimeError('Network guard probe was not blocked')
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
