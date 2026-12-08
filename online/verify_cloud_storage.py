"""Verify a connected private store using a disposable, non-patient test object."""
import argparse
import asyncio
import json
from pathlib import Path
import secrets

from blob_store import PrivateBlobStore, Conflict


async def verify(directory):
    store = PrivateBlobStore()
    key = 'verification/' + secrets.token_hex(24) + '.txt'
    created = False
    checks = {}
    try:
        # A compressible binary payload exercises the same CDN behaviour as a
        # SQLite snapshot. A tiny text probe would miss weak ETags from gzip.
        first_body = b'Fictional storage verification - first version' + b'\0' * 262144
        second_body = b'Fictional storage verification - second version' + b'\0' * 262144
        first = await store.write(key, first_body)
        created = True
        body, read_tag = await store.read(key)
        assert first == read_tag and body == first_body and not read_tag.startswith('W/')
        checks['private_origin_read'] = True
        checks['compressible_binary_strong_etag'] = True
        second = await store.write(key, second_body, read_tag)
        assert second != first
        try:
            await store.write(key, b'This stale write must be rejected', first)
        except Conflict:
            checks['stale_write_rejected'] = True
        else:
            raise AssertionError('The storage service did not enforce the conditional write.')
        body, latest_tag = await store.read(key)
        assert latest_tag == second and body == second_body
        checks['latest_saved_version_preserved'] = True
    finally:
        if created:
            await store.delete(key)
    checks['disposable_probe_removed'] = True
    result = {'passed': True, 'scope': 'Connected private Vercel Blob store; artificial compressible binary only, no retinal image or patient record.', 'checks': checks}
    directory.mkdir(parents=True, exist_ok=True)
    (directory / 'cloud-storage-verification.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    asyncio.run(verify(parser.parse_args().output_dir.resolve()))
