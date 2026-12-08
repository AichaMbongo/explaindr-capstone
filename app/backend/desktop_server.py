"""Self-contained Windows research demo; never binds beyond this computer."""
import argparse
import os
from pathlib import Path


def block_external_network():
    """Verification mode: leave loopback HTTP available, block external sockets."""
    import socket
    from ipaddress import ip_address
    connect, connect_ex = socket.socket.connect, socket.socket.connect_ex
    sendto, getaddrinfo = socket.socket.sendto, socket.getaddrinfo

    def check(address):
        if not isinstance(address, tuple):
            return
        try:
            local = address[0] == 'localhost' or ip_address(address[0]).is_loopback
        except ValueError:
            local = False
        if not local:
            raise OSError('External networking blocked for ExplainDR verification')

    def guarded_connect(sock, address):
        check(address)
        return connect(sock, address)

    def guarded_connect_ex(sock, address):
        check(address)
        return connect_ex(sock, address)

    def guarded_sendto(sock, *args):
        check(args[-1])
        return sendto(sock, *args)

    def guarded_lookup(host, *args, **kwargs):
        check((host, 0))
        return getaddrinfo(host, *args, **kwargs)

    socket.socket.connect = guarded_connect
    socket.socket.connect_ex = guarded_connect_ex
    socket.socket.sendto = guarded_sendto
    socket.getaddrinfo = guarded_lookup
    try:
        socket.getaddrinfo('example.com', 443)
    except OSError as exc:
        assert 'blocked' in str(exc)
    else:
        raise RuntimeError('External connection guard did not activate.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=int(os.getenv('EXPLAINDR_PORT', '8765')))
    parser.add_argument('--data-dir', type=Path)
    parser.add_argument('--block-external-network', action='store_true')
    args = parser.parse_args()
    if args.data_dir:
        os.environ['EXPLAINDR_DATA_DIR'] = str(args.data_dir.resolve())
    os.environ['EXPLAINDR_EDUCATIONAL_DEMO'] = '1'
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    os.environ.setdefault('OMP_NUM_THREADS', '2')
    os.environ.setdefault('MKL_NUM_THREADS', '2')
    if args.block_external_network:
        block_external_network()
        print('External connection guard active; loopback only.', flush=True)
    from runtime_paths import resource_path
    os.environ.setdefault('EXPLAINDR_FRONTEND_DIST', str(resource_path('frontend-dist')))
    import database
    import session_store
    fresh = not database.DB_PATH.is_file()
    database.init_db()
    session_store.migrate(database.DB_PATH)
    if fresh:
        database.create_user('admin', 'DemoAdmin123!', 'Fictional Administrator', 'admin', 'active')
        database.create_user('clinician', 'DemoClinician123!', 'Fictional Clinician', 'clinician', 'active')
        database.create_patient('DEMO-001', 'Fictional Research Example', 58, 'Female')
    import uvicorn
    from main import app
    uvicorn.run(app, host='127.0.0.1', port=args.port, log_level='warning')


if __name__ == '__main__':
    main()
