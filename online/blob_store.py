"""Private, origin-read workspace snapshots with atomic ETag-checked writes.

The official Python Blob SDK owns authentication and response validation. Its
HTTP-client extension supplies the conditional-write and origin-read controls
documented in Vercel's JS SDK (put-helpers.ts/get.ts). Test those controls against
the live store before release; never fall back to an unconditional overwrite.
"""
import httpx2
from vercel import blob
from vercel.api import session


class Conflict(Exception):
    pass


class PrivateBlobStore:
    def __init__(self, client_factory=None):
        self.client_factory = client_factory

    def client(self, etag=None):
        async def controls(request):
            if request.method == 'GET' and request.url.host.endswith('.private.blob.vercel-storage.com'):
                request.url = request.url.copy_set_param('cache', '0')
                # CDN compression weakens the response ETag (W/...), which
                # cannot authorise a conditional overwrite. Request the stored
                # representation so reads retain its original strong ETag.
                request.headers['accept-encoding'] = 'identity'
            if request.method == 'PUT':
                if etag is not None:
                    request.headers['x-if-match'] = etag
                # Demo workspaces expire 30 days after their last saved change.
                request.headers['x-ttl-days'] = '30'
        if self.client_factory:
            return self.client_factory(controls)
        return httpx2.AsyncClient(timeout=90, follow_redirects=False,
                                  event_hooks={'request': [controls]})

    async def read(self, key):
        async with session(httpx_client_factory=lambda: self.client()):
            try:
                result = await blob.get_blob(key, access='private')
            except blob.BlobNotFoundError:
                return None
            if not result.metadata.etag:
                raise RuntimeError('Storage did not provide a concurrency token.')
            if result.metadata.etag.startswith('W/'):
                raise RuntimeError('Storage returned a weak version tag; a safe conditional save is unavailable.')
            return result.body, result.metadata.etag

    async def write(self, key, contents, etag=None):
        async with session(httpx_client_factory=lambda: self.client(etag)):
            try:
                result = await blob.put_blob(key, contents, access='private',
                    content_type='application/octet-stream', add_random_suffix=False,
                    allow_overwrite=etag is not None, cache_control_max_age=0)
            except blob.BlobPreconditionFailedError as error:
                raise Conflict('The workspace changed. Refresh before saving again.') from error
            return result.etag

    async def delete(self, key):
        async with session(httpx_client_factory=lambda: self.client()):
            await blob.delete_blob(key)
