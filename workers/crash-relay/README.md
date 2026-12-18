# Hell'sGate Zero-Interaction Anonymous Crash Relay (Cloudflare Worker)

Because GitHub's REST API requires authentication to open issues (`POST /repos/Madboy11/Hells-Gate/issues`) and embedding a GitHub Personal Access Token inside open-source client code would leak repository write access and get auto-revoked by GitHub Secret Scanning, this lightweight Cloudflare Worker acts as an anonymous intake endpoint for Hell'sGate clients.

## Features
- Accepts scrubbed crash payloads (`<= 24 KiB`) and runs secondary server-side regex redaction for home paths, emails, Bearer headers, and provider/GitHub tokens.
- Validates the 12-character crash fingerprint (`hellsgate-fingerprint`) and checks open GitHub issues *before* creating a new issue to prevent duplicates.
- Automatically applies `bug` and `auto-crash` labels (with clean fallback if `auto-crash` does not exist yet).

## 3-Step Deployment (Free Cloudflare Workers Plan)

1. Create a fine-grained GitHub Personal Access Token scoped **only** to `Madboy11/Hells-Gate` with **Issues: Read and write** permission (no code/contents/settings permissions needed).
2. Authenticate Wrangler, deploy the Worker, and upload the encrypted secret token:
   ```bash
   cd workers/crash-relay
   npx wrangler login
   npx wrangler deploy
   npx wrangler secret put GITHUB_TOKEN
   ```
3. Copy the deployed HTTPS URL (`https://hellsgate-crash-relay.<your-subdomain>.workers.dev`) and set `DEFAULT_CRASH_RELAY_URL` in [`src/hellgate/telemetry.py`](../../src/hellgate/telemetry.py) (or export `HELLGATE_CRASH_RELAY_URL` / paste it in **Settings -> Advanced -> Anonymous crash collector relay URL**).
