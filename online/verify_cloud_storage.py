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
        first = await store.write(key, b'Fictional storage verification - first version')
        created = True
        body, read_tag = await store.read(key)
        assert first == read_tag and b'first version' in body
        checks['private_origin_read'] = True
        second = await store.write(key, b'Fictional storage verification - second version', read_tag)
        assert second != first
        try:
            await store.write(key, b'This stale write must be rejected', first)
        except Conflict:
            checks['stale_write_rejected'] = True
        else:
            raise AssertionError('The storage service did not enforce the conditional write.')
        body, latest_tag = await store.read(key)
        assert latest_tag == second and b'second version' in body
        checks['latest_saved_version_preserved'] = True
    finally:
        if created:
            await store.delete(key)
    checks['disposable_probe_removed'] = True
    result = {'passed': True, 'scope': 'Connected private Vercel Blob store; artificial text only, no retinal image or patient record.', 'checks': checks}
    directory.mkdir(parents=True, exist_ok=True)
    (directory / 'cloud-storage-verification.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    asyncio.run(verify(parser.parse_args().output_dir.resolve()))
