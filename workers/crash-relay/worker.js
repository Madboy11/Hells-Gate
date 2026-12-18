const DEFAULT_REPO = "Madboy11/Hells-Gate";

function scrubText(raw, maxLen) {
  let txt = String(raw || "");
  txt = txt.replace(/\/(?:home|Users)\/[A-Za-z0-9._-]+/g, "~");
  txt = txt.replace(/[A-Za-z]:\\Users\\[A-Za-z0-9._\-\s]+/gi, "~");
  txt = txt.replace(/(Bearer\s+|Authorization:\s*\S+\s+)[A-Za-z0-9._~+/=-]{8,}/gi, "$1<redacted-secret>");
  txt = txt.replace(/([?&](?:api_?key|key|token|secret|auth|code|access_token)=)[^&\s#"']+/gi, "$1<redacted>");
  txt = txt.replace(/(?:AIza[0-9A-Za-z_-]{18,}|sk-(?:proj-|ant-|or-v1-)?[0-9A-Za-z_-]{16,}|gh[pousr]_[0-9A-Za-z_]{20,}|github_pat_[0-9A-Za-z_]{20,}|xox[baprs]-[0-9A-Za-z-]{12,}|glpat-[0-9A-Za-z_-]{16,})/g, "<redacted-secret>");
  txt = txt.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, "<redacted-email>");
  txt = txt.replace(/\r\n/g, "\n");
  return txt.length > maxLen ? txt.slice(0, maxLen - 16) + "\n...[truncated]" : txt;
}

function ghHeaders(token) {
  return {
    Authorization: `Bearer ${token}`,
    Accept: "application/vnd.github+json",
    "Content-Type": "application/json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "HellsGate-Crash-Relay/1.1",
  };
}

async function findOpenIssue(repo, fp, title, headers) {
  const qFp = encodeURIComponent(`repo:${repo} is:issue is:open "${fp}" in:body`);
  const resp = await fetch(`https://api.github.com/search/issues?q=${qFp}&per_page=1`, { headers });
  if (resp.ok) {
    const data = await resp.json();
    if (Array.isArray(data.items) && data.items.length > 0 && data.items[0].html_url) {
      return data.items[0];
    }
  }
  const cleanTitle = String(title || "").trim();
  if (cleanTitle.startsWith("[Auto-Crash] ") && cleanTitle.length >= 20) {
    const searchPrefix = cleanTitle.slice(0, 64).replace(/"/g, "");
    const qTitle = encodeURIComponent(`repo:${repo} is:issue is:open "${searchPrefix}" in:title`);
    const tResp = await fetch(`https://api.github.com/search/issues?q=${qTitle}&per_page=5`, { headers });
    if (tResp.ok) {
      const tData = await tResp.json();
      const match = (tData.items || []).find((it) => String(it.title || "").trim() === cleanTitle);
      if (match && match.html_url) return match;
    }
  }
  return null;
}

async function createIssueWithFallback(repo, title, body, headers) {
  for (const labels of [["bug", "auto-crash"], ["bug"], []]) {
    const resp = await fetch(`https://api.github.com/repos/${repo}/issues`, {
      method: "POST",
      headers,
      body: JSON.stringify({ title, body, labels }),
    });
    if (resp.ok) {
      return await resp.json();
    }
    if (resp.status === 422 && labels.length > 0) {
      continue;
    }
    const errTxt = await resp.text();
    throw new Error(`GitHub API ${resp.status}: ${errTxt.slice(0, 200)}`);
  }
  throw new Error("Failed to create GitHub issue");
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "GET" && (url.pathname === "/" || url.pathname === "/health")) {
      return Response.json({ ok: true, service: "hellsgate-crash-relay" });
    }
    if (request.method !== "POST") {
      return Response.json({ ok: false, error: "Method Not Allowed" }, { status: 405 });
    }
    if (!env.GITHUB_TOKEN) {
      return Response.json({ ok: false, error: "Relay GITHUB_TOKEN secret is not configured" }, { status: 500 });
    }

    const rawText = await request.text();
    if (rawText.length > 24576) {
      return Response.json({ ok: false, error: "Payload too large" }, { status: 413 });
    }

    let data;
    try {
      data = JSON.parse(rawText);
    } catch {
      return Response.json({ ok: false, error: "Invalid JSON" }, { status: 400 });
    }

    const fp = String(data.fingerprint || "")
      .toLowerCase()
      .replace(/[^a-f0-9]/g, "")
      .slice(0, 16);
    if (fp.length < 8) {
      return Response.json({ ok: false, error: "Valid crash fingerprint is required" }, { status: 400 });
    }

    const title = scrubText(data.title || "[Auto-Crash] Anonymous report", 140).trim() || "[Auto-Crash] Anonymous report";
    let body = scrubText(data.body || "", 3600).trim();
    if (!body) {
      return Response.json({ ok: false, error: "Crash body is required" }, { status: 400 });
    }
    if (!body.includes(`hellsgate-fingerprint: ${fp}`)) {
      body = `<!-- hellsgate-fingerprint: ${fp} -->\n${body}`;
    }

    const repo = String(env.GITHUB_REPO || DEFAULT_REPO).trim();
    const headers = ghHeaders(env.GITHUB_TOKEN);

    try {
      const existing = await findOpenIssue(repo, fp, title, headers);
      if (existing && existing.html_url) {
        return Response.json({
          ok: true,
          duplicate: true,
          issueUrl: existing.html_url,
          issueNumber: existing.number,
        });
      }

      const created = await createIssueWithFallback(repo, title, body, headers);
      return Response.json({
        ok: true,
        duplicate: false,
        issueUrl: created.html_url || "",
        issueNumber: created.number || null,
      });
    } catch (err) {
      return Response.json({ ok: false, error: String(err.message || err).slice(0, 200) }, { status: 502 });
    }
  },
};
