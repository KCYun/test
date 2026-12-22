# Static Preview Deployment Checklist

## What this release is

A static, browser-only preview at docs/index.html. It demonstrates the product and performs limited CSV checks on the visitor's device. It does not upload files, create accounts, charge customers, or provide cloud processing.

## Local preview

From the repository root:

```bash
python -m http.server 8000 --directory docs
```

Open http://127.0.0.1:8000.

## GitHub Pages publication

The repository is public, but publishing a website is a separate public-launch decision. Before enabling Pages:
1. Review the product copy and contact/support details.
2. Add an appropriate privacy notice and terms for the actual operator.
3. Confirm no private customer data or secrets exist in the repository.
4. Obtain owner approval to publish.
5. In GitHub repository Settings → Pages, select Deploy from a branch, branch main, folder /docs, then Save.
6. Wait for Pages deployment and verify the URL from the repository Pages settings. Do not guess the URL.
7. Test on desktop and mobile and test the demo plus a sample CSV.

## Important

The browser-only preview is not a secure customer portal and does not provide durable storage. Do not ask customers to submit sensitive or confidential production exports until the paid cloud MVP has authentication, private storage, retention controls, access authorization and an agreed data-processing/privacy policy.

No payment integration is active in this release.
