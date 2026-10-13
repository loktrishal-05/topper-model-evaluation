from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse


class BodyLimitMiddleware:
    """Bound streamed bodies too; Content-Length alone is not a security limit."""
    def __init__(self, app, max_bytes=12 * 1024 * 1024):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return
        total = 0

        async def bounded_receive():
            nonlocal total
            message = await receive()
            if message['type'] == 'http.request':
                total += len(message.get('body', b''))
                if total > self.max_bytes:
                    raise HTTPException(413, 'Request exceeds the 12 MB streaming upload limit.')
            return message

        await self.app(scope, bounded_receive, send)
