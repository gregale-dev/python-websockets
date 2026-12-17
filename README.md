# Python WebSocket echo on Gregale

Run a standalone [websockets](https://websockets.readthedocs.io/) 17.4 server with a JSON readiness route and an echo handler on one port. An HTTP probe can pass even when a proxy fails to upgrade a connection. This example checks each step separately.

## Local check

Use Python 3.13. From a checkout of this repository, run the following in Bash.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

In a second terminal in the same directory run `.venv/bin/python check.py`. Expect the readiness response to match and two lines reporting status 101 with a matching echo. Stop the local server with Ctrl+C. The local listener binds all interfaces, so use an isolated development machine.

## Private deployment

Use a [Gregale CLI](https://gregale.dev/docs/install) login and a plan with [WebSocket forwarding](https://gregale.dev/docs/networking#public-websockets). Long-lived sockets may keep an instance active and use compute. Use a clean checkout and a new app name for this demo. The server has no built-in authentication or durable storage. Keep it behind a platform access policy.

```bash
APP="py-echo-$(openssl rand -hex 5)"
gregale deploy --name "$APP" --size small --execution-mode service --require-authn --dry-run
gregale deploy --name "$APP" --size small --execution-mode service --require-authn --wait --yes
```

Copy the deployment ID from the output into the variable below. Use a unique test password for the Basic gate. Run on a trusted machine because the CLI takes the password as a command argument. The update replaces the deployment bearer requirement with Basic authentication in the same call. Keeping both enabled prevented a Basic-authenticated request from reaching the app in our test.

```bash
read -r -p 'Deployment ID: ' DEPLOYMENT
gregale release verify "$DEPLOYMENT" --app "$APP" --path /ready --expect-json '{"service":"echo","ready":true}'
ECHO_PASS=$(openssl rand -hex 24)
gregale app update "$APP" --no-require-authn --public-auth basic --basic-user tester --basic-pass "$ECHO_PASS" --websocket-enabled --max-concurrency 1
ECHO_PASS="$ECHO_PASS" .venv/bin/python check.py --app "$APP"
gregale app restart "$APP" --fresh --wait
ECHO_PASS="$ECHO_PASS" .venv/bin/python check.py --app "$APP"
unset ECHO_PASS
```

The remote check expects an anonymous 401, an authenticated 200 from the app and two WSS 101 upgrades with matching messages. The restart check establishes new connections after restart. Messages in flight are not replayed. Delete only this temporary app when done with `gregale app delete "$APP"`.

## Observed behavior

On 17 December 2026 the owner-authorized release check verified the expected JSON. Basic-authenticated HTTPS and two encrypted echo connections succeeded both before and after a fresh restart. The separate `gregale invocation run` GET returned 502 on the same route. Its cause remains unresolved. Use the external check to verify the route clients actually take. No browser client, traffic benchmark or continuous connection during restart was tested.
