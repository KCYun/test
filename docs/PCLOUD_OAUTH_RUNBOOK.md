# pCloud OAuth authorization — local runbook

## Status and prerequisites

The authorization-code implementation has been verified against the project's real EU pCloud account on macOS using Keychain. For a fresh authorization or another account, confirm:
- pCloud has approved the submitted app;
- the app dashboard has a Client ID and Client Secret;
- the exact Redirect URI below is registered in the app dashboard;
- the operating system has a supported secure Keyring backend.

The project's account is configured for the EU region (`locationid=2`, `https://eapi.pcloud.com`). EU is the default. The flow rejects a callback that reports a different region. Set `PCLOUD_REGION=us` only when authorizing a US-region account.

## App settings

Register this exact redirect URI (including scheme, IP, port and path):

`http://127.0.0.1:8765/oauth/callback`

Do not use a wildcard or a public callback server. The app must use the OAuth authorization-code flow.

## Install

```bash
cd /path/to/test
source .venv/bin/activate
git pull origin main
pip install -e ".[auth,dev]"
```

## Configure credentials locally

Set credentials only in the terminal session. Do not paste them into ChatGPT, shell history, a shared terminal recording, Git, .env committed to the repo, or project documents.

Bash:
```bash
read -r -p "pCloud Client ID: " PCLOUD_CLIENT_ID
export PCLOUD_CLIENT_ID
read -r -s -p "pCloud Client Secret: " PCLOUD_CLIENT_SECRET
echo
export PCLOUD_CLIENT_SECRET
export PCLOUD_REGION=eu
```

tcsh:
```tcsh
setenv PCLOUD_CLIENT_ID "YOUR_CLIENT_ID"
setenv PCLOUD_REGION eu
stty -echo
printf "pCloud Client Secret: "
setenv PCLOUD_CLIENT_SECRET "$<"
stty echo
printf "\\n"
```

Do not put the Client Secret literal in a command that will be saved in shell history. If terminal input is interrupted while echo is disabled, restore it with `stty echo`.

## Authorize

```bash
self-funding pcloud auth
```

The command opens the pCloud approval page. Sign in directly on pCloud and approve the app. The browser redirects to the loopback callback. The CLI checks OAuth state and the configured EU region, exchanges the code over HTTPS, then stores the token in the OS Keyring. The token is not printed.

## Verify and use

```bash
self-funding pcloud check
self-funding pcloud init-folders
self-funding pcloud list --folder-id 0
self-funding pcloud sync
```

To remove the locally stored token:
```bash
self-funding pcloud logout
```

## Troubleshooting

- Redirect URI mismatch: make the app dashboard URI exactly match the value above.
- Browser returns to an error page: inspect the terminal; callback URL, code, state and tokens are intentionally not logged.
- Region mismatch: stop. Do not override it blindly; confirm the pCloud account's data region and app callback metadata.
- Keyring backend unavailable: configure macOS Keychain, Windows Credential Manager, or a supported Linux Secret Service backend; the program refuses to store the token in a plaintext fallback.
- Port in use: stop the process using 8765 or coordinate a new port and update the registered Redirect URI and configuration together.
- App still pending review: do not attempt real authorization; continue using the local OAuth Mock.

## Report back

Share only command output with access tokens, callback query strings, client IDs and secrets removed. A successful `pcloud check` should report the connected EU region and account user ID; never share a bearer token.


## Verified account acceptance

The user completed a real EU account end-to-end check:
- OAuth authorization completed on macOS; token stored in macOS Keychain.
- Remote HTTP API calls were restricted to `https://eapi.pcloud.com`.
- `self-funding pcloud check` reported EU connection.
- `self-funding pcloud init-folders` created the project root and eight subfolders.
- `self-funding pcloud upload` and `list` confirmed a 591-byte report remotely.
- No token or client secret was added to the repository.

Do not copy account tokens, client secrets, or private customer exports into Git.
