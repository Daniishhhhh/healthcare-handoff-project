"""Refuse a request body that is larger than any real request."""

from starlette.responses import JSONResponse


class BodyLimit:
    """ASGI middleware. Counts the bytes received, as a chunked body has no length."""

    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        declared = dict(scope["headers"]).get(b"content-length", b"")
        too_large = declared.isdigit() and int(declared) > self.max_bytes
        messages, size, more = [], 0, not too_large
        while more:
            message = await receive()
            messages.append(message)
            size += len(message.get("body", b""))
            too_large = size > self.max_bytes
            more = message.get("more_body", False) and not too_large
        if too_large:
            response = JSONResponse(status_code=413, content={
                "error": "REQUEST_TOO_LARGE",
                "message": f"The request is larger than {self.max_bytes} bytes",
            })
            return await response(scope, receive, send)

        async def replay():
            return messages.pop(0) if messages else await receive()

        await self.app(scope, replay, send)
