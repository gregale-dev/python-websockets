import asyncio
import http
import os
import signal

from websockets.asyncio.server import serve


async def echo(socket):
    async for message in socket:
        await socket.send(message)


def health(connection, request):
    if request.path == "/ready":
        return connection.respond(http.HTTPStatus.OK, '{"service":"echo","ready":true}\n')


async def main():
    stop = asyncio.Event()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, stop.set)
    async with serve(echo, "0.0.0.0", int(os.environ.get("PORT", "8000")),
                     process_request=health, max_size=4096, close_timeout=2):
        await stop.wait()


if __name__ == "__main__":
    asyncio.run(main())
