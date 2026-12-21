# pCloud OAuth Mock — design and verification

## Purpose

Build and test the authorization-code flow locally without contacting pCloud, exposing a client secret, or claiming the account is connected. This is a protocol mock only. Real OAuth requires the approved pCloud app, its registered redirect URI, and credentials stored locally.

## Official flow

pCloud documents an authorization-code flow:
1. Redirect the user to `https://my.pcloud.com/oauth2/authorize` with `client_id`, `response_type=code`, `redirect_uri`, and a random `state`.
2. pCloud redirects to the registered callback with `code`, `state`, `locationid`, and `hostname`.
3. The server exchanges the code at the matching regional API host's `/oauth2_token`, using `client_id`, `client_secret`, and `code`.
4. The response contains a bearer access token and user ID. The callback state must be checked before exchange.

The pCloud docs say authorization may return US (locationid=1 / api.pcloud.com) or EU (locationid=2 / eapi.pcloud.com). This account's selected region is US, but code should reject unexpected regional mismatch unless explicitly configured.

## Mock scope

- Generate cryptographically random state.
- Build the authorization URL.
- Parse callback query parameters and verify state.
- Validate regional host/location consistency.
- Use a fake token-exchange function in tests; no network request.
- Never print/store a real client secret or access token in source control.
- Mock success does not prove app approval, redirect registration, or real account connectivity.

## Planned real implementation

- Local loopback callback server bound to 127.0.0.1 only.
- Exact redirect URI registered in pCloud app settings.
- One-time state stored in process memory and consumed on callback.
- Authorization code exchanged server-side; client secret read from OS keychain or protected environment variable.
- Token stored in OS keychain, not .env committed to Git or SQLite.
- pCloud US API host selected from trusted callback metadata after strict validation.
- Redact callback URLs, codes, secrets and tokens from logs.
- Add a manual `userinfo` check after exchange; only then mark connection verified.

## Official references

- Authorize: https://docs.pcloud.com/methods/oauth_2.0/authorize.html
- Token exchange: https://docs.pcloud.com/methods/oauth_2.0/oauth2_token.html
- OAuth overview: https://docs.pcloud.com/methods/oauth_2.0/

## Current status

The repository's existing `PCloudClient` accepts a bearer token from `PCLOUD_ACCESS_TOKEN`; it does not yet implement the authorization-code callback or token exchange. The live pCloud connection and upload remain unverified.
