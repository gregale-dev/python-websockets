"""Check the sample on loopback or a protected Gregale app."""
import argparse
import base64
import getpass
import json
import os
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from websockets.sync.client import connect


def ready(url, headers):
    with urlopen(Request(url + "/ready", headers=headers), timeout=30) as response:
        if response.status != 200 or json.load(response) != {"service": "echo", "ready": True}:
            raise RuntimeError("Unexpected readiness response")


def check(app):
    headers = {}
    url = "http://127.0.0.1:8000"
    if app:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,61}[a-z0-9]", app):
            raise ValueError("Pass an app slug")
        url = f"https://{app}.gregale.app"
        try:
            ready(url, {})
        except HTTPError as e:
            if e.code != 401:
                raise
        else:
            raise RuntimeError("Expected the platform to require authentication")
        password = os.getenv("ECHO_PASS") or getpass.getpass("Echo test password: ")
        encoded = base64.b64encode(("tester:" + password).encode()).decode()
        headers["Authorization"] = "Basic " + encoded
    ready(url, headers)
    print("Readiness response matched")
    for i in (1, 2):
        message = f"sample-{i}"
        with connect(url.replace("http", "ws", 1) + "/", additional_headers=headers,
                     open_timeout=30, close_timeout=3) as socket:
            socket.send(message)
            if socket.recv(timeout=10) != message:
                raise RuntimeError("Echo mismatch")
            print("Connection", i, socket.response.status_code, "echo matched")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--app", help="Slug of a sample configured with Basic auth")
    check(parser.parse_args().app)
