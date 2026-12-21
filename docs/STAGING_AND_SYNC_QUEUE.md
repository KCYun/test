# Local staging and pCloud sync queue

Until the pCloud OAuth application is approved, research artifacts can be
stored locally with the same eight-folder layout planned for pCloud.

## Commands

```bash
self-funding staging init
self-funding staging put ./research.md --target 01_Market_Research/research.md
self-funding staging queue
```

The queue stores the absolute local path, pCloud-relative target path, SHA-256,
and state. Staging is idempotent for identical content. A different file is
never allowed to silently overwrite an existing staged artifact.

States are `pending`, `synced`, and `failed`. The current release only
stages and inspects items; it does not pretend files have been uploaded.
After pCloud OAuth is approved, a later `pcloud sync` command will upload
pending entries, verify remote success, and only then mark them synced.

## Data safety

- The staging directory defaults to `data/staging` and should remain local.
- The SQLite database defaults to `data/self_funding.sqlite3`.
- Both are excluded from Git by the project ignore rules.
- Do not stage passwords, OAuth tokens, payment credentials, or unnecessary
  customer personal/financial data.
- The sync queue is an outbox, not a backup by itself. Keep an independent
  backup of the SQLite database.
