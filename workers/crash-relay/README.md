# Hell'sGate Zero-Interaction Anonymous Crash Relay (Cloudflare Worker)

Because GitHub's REST API requires authentication to open issues (`POST /repos/Madboy11/Hells-Gate/issues`) and embedding a GitHub Personal Access Token inside open-source client code would leak repository write access and get auto-revoked by GitHub Secret Scanning, this lightweight Cloudflare Worker acts as an anonymous intake endpoint for Hell'sGate clients.

## Live Deployment
The official Hell'sGate relay is already deployed at `https://hellsgate-crash-relay.vanshgamer1101.workers.dev` and wired into `DEFAULT_CRASH_RELAY_URL` inside [`src/hellgate/telemetry.py`](../../src/hellgate/telemetry.py). End users do **not** deploy or configure anything.

## Protections
- Accepts scrubbed `POST` JSON payloads (`<= 24 KiB`) from `HellsGate/` user agents with strict hex fingerprint validation (`^[a-f0-9]{8,16}$`) and control-character stripping.
- Applies secondary server-side regex redaction for home paths, emails, Bearer headers, and provider/GitHub tokens.
- Includes a per-isolate rate guard (`6` POSTs / `60s` per IP -> HTTP `429`). For global DDoS/flood protection, add a **Cloudflare Dashboard -> Security -> WAF -> Rate limiting rule** (`5` POSTs / `1m` per IP -> Block).
- Checks open GitHub issues *before* creating a new issue; when a duplicate occurs, updates a compact occurrence counter (`<!-- hellsgate-occurrences: N -->`) right on the canonical issue instead of spamming comments or creating a duplicate.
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
