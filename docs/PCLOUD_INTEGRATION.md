# pCloud Integration (US Data Region)

## Region and endpoint

This account is registered in pCloud's US data center, so this adapter uses
`https://api.pcloud.com`. Set `PCLOUD_REGION=us`. The EU endpoint is
`https://eapi.pcloud.com`; do not use it for this account.

## Authentication

The adapter uses pCloud OAuth 2.0 bearer-token authentication. Register an
application in the pCloud developer area and complete its OAuth authorization
flow according to the official pCloud OAuth documentation. Put the resulting
access token in the local process environment as `PCLOUD_ACCESS_TOKEN`.
Do not paste the token into chat, commit it, put it in a .env file tracked by
Git, or include it in logs. The API supports the bearer token in the HTTP
Authorization header. Tokens are credentials: restrict local machine access
and revoke the app/token in pCloud if exposed.

Example for a temporary shell session:

```bash
export PCLOUD_REGION=us
read -rsp "pCloud OAuth access token: " PCLOUD_ACCESS_TOKEN
echo
export PCLOUD_ACCESS_TOKEN
self-funding pcloud check
unset PCLOUD_ACCESS_TOKEN
```

For recurring unattended jobs, inject the token from your operating system's
secret manager or protected service environment rather than storing it in
source control. This first implementation does not perform OAuth browser login
or refresh; the operator supplies an already-authorized token.

## First-time setup

```bash
pip install -e .
self-funding pcloud check
self-funding pcloud init-folders
self-funding pcloud list --folder-id 0
self-funding pcloud upload ./reports/weekly.md --folder AI-Self-Funding/07_Reports
```

The initializer creates this private structure (existing folders are reused):

- `AI-Self-Funding/01_Market_Research/`
- `02_Opportunity_Analysis/`
- `03_Product/`
- `04_Marketing/`
- `05_Customers/`
- `06_Finance/`
- `07_Reports/`
- `08_Backups/`

The adapter supports account check, folder listing, idempotent folder creation,
and file upload. It deliberately has no delete operation. Uploads use
`renameifexists=1` by default so reruns do not overwrite an existing report.

## Data handling boundaries

- Keep source code and tests in GitHub; this repository is public.
- Keep research, reports, product assets, and approved business records in
  private pCloud folders.
- Do not upload passwords, OAuth tokens, payment credentials, identity
  documents, or unnecessary customer personal/financial data.
- Treat customer data as restricted; obtain permission and minimize fields
  before uploading.
- pCloud Crypto Folder is not part of this API workflow. Do not assume this
  adapter can write to Crypto Folder.
- A successful upload is not proof of customer revenue. Revenue remains
  recorded only after settlement in the local cash ledger.

## API references

- pCloud documents the US endpoint as `api.pcloud.com` and the EU endpoint
  as `eapi.pcloud.com`: https://docs.pcloud.com/
- OAuth bearer authentication: https://docs.pcloud.com/methods/oauth_2.0/
- Folder listing: https://docs.pcloud.com/methods/folder/listfolder.html
- Folder creation: https://docs.pcloud.com/methods/folder/createfolder.html
- File upload: https://docs.pcloud.com/methods/file/uploadfile.html
