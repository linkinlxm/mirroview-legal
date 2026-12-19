/**
 * Standalone Cloudflare Worker reference for mirroview.liljackson.org.
 * Note: For unified deployment covering both gr-link.liljackson.org and
 * mirroview.liljackson.org in a single Worker, see
 * GR_Web/cloudflare/liljackson-agentready-edge/wrangler.jsonc.
 */

const SITE_ORIGIN = "https://mirroview.liljackson.org";
const CONTENT_SIGNAL = "ai-train=no, search=yes, ai-input=yes";
const LOCALES = ["zh-Hans", "zh-Hant", "ja", "ko", "de", "fr", "es", "it", "pt-BR"];

const MARKDOWN_MAP = new Map([
  ["/", "/index.md"],
  ["/index.html", "/index.md"],
  ["/privacy.html", "/privacy.md"],
  ["/terms.html", "/terms.md"],
  ["/support.html", "/support.md"],
]);
for (const locale of LOCALES) {
  MARKDOWN_MAP.set(`/${locale}/`, "/index.md");
  MARKDOWN_MAP.set(`/${locale}/index.html`, "/index.md");
  MARKDOWN_MAP.set(`/${locale}/privacy.html`, "/privacy.md");
  MARKDOWN_MAP.set(`/${locale}/terms.html`, "/terms.md");
  MARKDOWN_MAP.set(`/${locale}/support.html`, "/support.md");
}

function parseQuality(acceptHeader, targetMime) {
  if (!acceptHeader) return -1;
  let best = -1;
  for (const part of acceptHeader.split(",")) {
    const [rawType, ...params] = part.trim().split(";");
    if (rawType.trim().toLowerCase() !== targetMime) continue;
    let q = 1;
    for (const param of params) {
      const [key, val] = param.trim().split("=");
      if (key === "q" && val !== undefined) {
        const parsed = Number.parseFloat(val);
        if (!Number.isNaN(parsed)) q = parsed;
      }
    }
    if (q > best) best = q;
  }
  return best;
}

function prefersMarkdown(acceptHeader) {
  const mdQ = parseQuality(acceptHeader, "text/markdown");
  if (mdQ <= 0) return false;
  const htmlQ = parseQuality(acceptHeader, "text/html");
  return htmlQ < 0 || mdQ >= htmlQ;
}

function estimateTokens(text) {
  const trimmed = text.trim();
  return trimmed ? Math.max(1, Math.ceil(trimmed.length / 4)) : 0;
}

function buildLinkHeader(mdPath) {
  const links = [
    `<${SITE_ORIGIN}/.well-known/api-catalog>; rel="api-catalog"; type="application/linkset+json"`,
    `<${SITE_ORIGIN}/.well-known/ai-catalog.json>; rel="ai-catalog"; type="application/ai-catalog+json"`,
    `<${SITE_ORIGIN}/llms.txt>; rel="describedby"; type="text/markdown"`,
    `<${SITE_ORIGIN}/.well-known/agent-skills/index.json>; rel="https://agentskills.io/rel/index"; type="application/json"`,
  ];
  if (mdPath) {
    links.push(`<${SITE_ORIGIN}${mdPath}>; rel="alternate"; type="text/markdown"`);
  }
  return links.join(", ");
}

function appendVaryAccept(headers) {
  const existing = headers.get("Vary");
  if (!existing) {
    headers.set("Vary", "Accept");
    return;
  }
  const values = existing.split(",").map((v) => v.trim().toLowerCase());
  if (!values.includes("accept")) {
    headers.set("Vary", `${existing}, Accept`);
  }
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const method = request.method.toUpperCase();
    if (method !== "GET" && method !== "HEAD") {
      return fetch(request);
    }

    const mdPath = MARKDOWN_MAP.get(url.pathname) || null;

    if (mdPath && prefersMarkdown(request.headers.get("Accept"))) {
      const mdUrl = new URL(mdPath, url.origin);
      const mdResponse = await fetch(
        new Request(mdUrl.toString(), {
          method: "GET",
          headers: { Accept: "text/markdown, text/plain;q=0.9" },
        }),
      );
      if (mdResponse.ok) {
        const body = await mdResponse.text();
        const headers = new Headers(mdResponse.headers);
        headers.set("Content-Type", "text/markdown; charset=utf-8");
        headers.set("Content-Signal", CONTENT_SIGNAL);
        headers.set("Link", buildLinkHeader(mdPath));
        headers.set("x-markdown-tokens", String(estimateTokens(body)));
        appendVaryAccept(headers);
        headers.delete("Content-Length");
        return new Response(method === "HEAD" ? null : body, {
          status: mdResponse.status,
          statusText: mdResponse.statusText,
          headers,
        });
      }
    }

    const originResponse = await fetch(request);
    if (!originResponse.ok) {
      return originResponse;
    }

    const pathname = url.pathname;
    const isApiCatalog = pathname === "/.well-known/api-catalog";
    const isAiCatalog = pathname === "/.well-known/ai-catalog.json" || pathname === "/.well-known/ard.json";
    const isWellKnownJson =
      pathname === "/.well-known/agent-skills/index.json" || pathname === "/.well-known/agent-card.json";
    const contentType = (originResponse.headers.get("Content-Type") || "").toLowerCase();
    const isHtmlOrMd = contentType.includes("text/html") || contentType.includes("text/markdown");

    if (!isApiCatalog && !isAiCatalog && !isWellKnownJson && !isHtmlOrMd) {
      return originResponse;
    }

    const headers = new Headers(originResponse.headers);
    if (isApiCatalog) {
      headers.set("Content-Type", "application/linkset+json; charset=utf-8");
      headers.set("Access-Control-Allow-Origin", "*");
      headers.set("Link", buildLinkHeader(null));
    } else if (isAiCatalog) {
      headers.set("Content-Type", "application/ai-catalog+json; charset=utf-8");
      headers.set("Access-Control-Allow-Origin", "*");
    } else if (isWellKnownJson) {
      headers.set("Content-Type", "application/json; charset=utf-8");
      headers.set("Access-Control-Allow-Origin", "*");
    }

    if (isHtmlOrMd) {
      headers.set("Link", buildLinkHeader(mdPath));
      headers.set("Content-Signal", CONTENT_SIGNAL);
      if (mdPath) {
        appendVaryAccept(headers);
      }
    }

    return new Response(originResponse.body, {
      status: originResponse.status,
      statusText: originResponse.statusText,
      headers,
    });
  },
};
