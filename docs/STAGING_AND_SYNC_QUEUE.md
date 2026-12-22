# Local staging and pCloud sync queue

Research artifacts are staged locally first using the same eight-folder layout as the verified pCloud EU account.

## Commands

```bash
self-funding staging init
self-funding staging put ./research.md --target 01_Market_Research/research.md
self-funding staging queue
```

The queue stores the absolute local path, pCloud-relative target path, SHA-256,
and state. Staging is idempotent for identical content. A different file is
never allowed to silently overwrite an existing staged artifact.

States are `pending`, `synced`, and `failed`. The `self-funding pcloud sync` worker uploads pending items and verifies the remote SHA-256 using pCloud's EU `checksumfile` API before marking an item synced. A matching remote file is treated as already uploaded, so reruns are idempotent. A same-name/different-content collision is failed for manual review and is never intentionally overwritten.

## Data safety

- The staging directory defaults to `data/staging` and should remain local.
- The SQLite database defaults to `data/self_funding.sqlite3`.
- Both are excluded from Git by the project ignore rules.
- Do not stage passwords, OAuth tokens, payment credentials, or unnecessary
  customer personal/financial data.
- The sync queue is an outbox, not a backup by itself. Keep an independent
  backup of the SQLite database.


## Run the worker

```bash
export PCLOUD_REGION=eu
self-funding pcloud check
self-funding pcloud sync
self-funding staging queue --status all
```

Retry failed items only after reviewing the error:

```bash
self-funding pcloud sync --include-failed
```

Run only one sync worker process at a time; no cross-process queue lease is implemented yet. Use `--limit N` to cap a run. The worker verifies each staged file still matches the SHA-256 recorded in SQLite before upload. It also checks the remote SHA-256 after upload. If the upload response is lost, a later run recognizes an existing same-name/same-content file and marks the queue item synced without uploading it again.

EU pCloud's checksum endpoint provides SHA-256. The worker deliberately requires a valid remote SHA-256 and does not silently downgrade to file size or metadata hash alone.
