import asyncio
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx2
from vercel import blob
from vercel.api import session
from blob_store import PrivateBlobStore, Conflict


class BlobProtocolTests(unittest.TestCase):
    def test_origin_read_and_atomic_write_controls_reach_transport(self):
        observed = []

        def handle(request):
            observed.append(request)
            if request.method == 'GET':
                return httpx2.Response(200, content=b'snapshot', headers={'etag': '"version-1"', 'content-type': 'application/octet-stream'})
            if request.headers.get('x-if-match') == 'stale':
                return httpx2.Response(412, json={'error': {'code': 'precondition_failed', 'message': 'Changed'}})
            return httpx2.Response(200, json={'url': 'https://fixture.private.blob.vercel-storage.com/research.sqlite',
                'downloadUrl': 'https://fixture.private.blob.vercel-storage.com/research.sqlite?download=1',
                'pathname': 'research.sqlite', 'contentType': 'application/octet-stream',
                'contentDisposition': 'attachment', 'etag': '"version-2"'})

        def client_factory(hook):
            return httpx2.AsyncClient(transport=httpx2.MockTransport(handle), event_hooks={'request': [hook]})

        async def check():
            options = blob.BlobServiceOptions(credentials_factory=lambda: blob.BlobCredentials(token='fixture-only', store_id='fixture', kind=blob.CredentialKind.OIDC))
            async with session(service_options=[options]):
                store = PrivateBlobStore(client_factory)
                contents, etag = await store.read('research.sqlite')
                self.assertEqual(contents, b'snapshot')
                self.assertEqual(observed[-1].url.params['cache'], '0')
                self.assertEqual(observed[-1].headers['accept-encoding'], 'identity')
                self.assertEqual(await store.write('research.sqlite', b'new snapshot', etag), '"version-2"')
                put = observed[-1]
                self.assertEqual(put.headers['x-if-match'], '"version-1"')
                self.assertEqual(put.headers['x-allow-overwrite'], '1')
                self.assertEqual(put.headers['x-vercel-blob-access'], 'private')
                self.assertEqual(put.headers['x-ttl-days'], '30')
                with self.assertRaises(Conflict):
                    await store.write('research.sqlite', b'never saved', 'stale')
        asyncio.run(check())


if __name__ == '__main__':
    unittest.main()
