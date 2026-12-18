# Cloudflare Browser Run API reference

Checked against developers.cloudflare.com/browser-run (Quick Actions) on
2026-12-03. Browser Run was formerly called Browser Rendering. The full
parameter list is in Cloudflare's
[API reference](https://developers.cloudflare.com/api/resources/browser_rendering/).

Base URL: `https://api.cloudflare.com/client/v4/accounts/$CF_ACCOUNT_ID/browser-run`

All endpoints except crawl polling are POST with a JSON body containing either
`url` or `html` (raw markup). JSON responses look like
`{"success": true, "result": ...}`; errors have `success: false` and an
`errors` array. Every response carries an `X-Browser-Ms-Used` header with the
browser time that request used.

## Endpoints

### `/markdown`: rendered page as Markdown

Returns `result` as a Markdown string. Best default for reading a page.

### `/content`: full rendered HTML

Returns `result` (the HTML) and `meta: {status, title}`. `meta.status` is the
target site's HTTP status, useful for spotting blocks.

### `/scrape`: elements by CSS selector

```json
{
  "url": "https://example.com",
  "elements": [{ "selector": "h1" }, { "selector": "a" }]
}
```

`result` is one entry per selector: `{selector, results: [...]}`. Each match has
`text`, `html`, `attributes` (name/value pairs, such as `href`), and
`height`, `width`, `top`, `left`. Matches are in DOM order.

### `/json`: AI extraction

Pass `prompt`, `response_format`, or both. Uses Workers AI by default
(`@cf/meta/llama-3.3-70b-instruct-fp8-fast`), which bills Workers AI usage on
top of browser time.

```json
{
  "url": "https://example.com/products",
  "prompt": "Extract every product with its title and price",
  "response_format": {
    "type": "json_schema",
    "json_schema": {
      "type": "object",
      "properties": {
        "products": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "title": { "type": "string" },
              "price": { "type": "string" }
            },
            "required": ["title"]
          }
        }
      }
    }
  }
}
```

The schema goes under `json_schema`, as in Cloudflare's examples.

`custom_ai` uses your own model instead; entries are tried in order as
fallbacks. `model` is `<provider>/<model_name>` for an AI Gateway-supported
provider:

```json
"custom_ai": [{ "model": "<provider>/<model>", "authorization": "Bearer <key>" }]
```

The key is sent to Cloudflare, which calls the provider for you.

### `/links`: hrefs on the page

Returns `result` as an array of absolute URLs. Options: `visibleLinksOnly`,
`excludeExternalLinks`.

### `/screenshot`: PNG or JPEG (binary)

```json
{
  "url": "https://example.com",
  "screenshotOptions": { "fullPage": true, "type": "jpeg", "quality": 80 },
  "viewport": { "width": 1280, "height": 720 }
}
```

`quality` is JPEG-only (400 error with PNG). `selector` captures one element;
`viewport.deviceScaleFactor` gives hi-res output.

### `/pdf`: PDF (binary)

Page or `html` rendered to PDF. Layout options go in `pdfOptions` (for example
`{"format": "a4"}`; `pdfOptions.timeout` defaults to 30 s, max 5 min).

### `/snapshot`: several formats in one call

Returns HTML (`result.content`) and a base64 screenshot (`result.screenshot`)
by default. `formats` picks others: `content`, `screenshot`, `markdown`,
`accessibilityTree`, `pdf` (base64), `links`, `scrape` (needs `elements`),
`json` (needs `prompt`). Decode a screenshot with
`jq -r .result.screenshot | base64 -d > snap.png`.

### `/accessibilityTree`: roles, names, states

Returns `result.accessibilityTree`, a nested tree of `{role, name, children}`.
`interestingOnly` keeps only meaningful nodes; `root` selects a subtree. A
compact structural view of a page when HTML is too noisy.

### `/crawl`: multi-page crawl (beta, async)

POST starts a job and returns the job id as `result`:

```json
{
  "url": "https://docs.example.com/",
  "limit": 50,
  "formats": ["markdown"],
  "options": { "includePatterns": ["https://docs.example.com/guide/**"] }
}
```

Poll `GET /crawl/<job_id>?limit=1` until `result.status` leaves `running`
(`completed`, `errored`, `cancelled_due_to_limits`, ...), then
`GET /crawl/<job_id>` for `result.records`: each has `url`, `status`,
`outcome`, the requested formats, and `metadata.status`. Results over 10 MB
include a `cursor`; pass it back as `?cursor=`. `?status=completed` filters
records.

Parameters: `limit` (pages, default 10), `depth`, `source` (`all`,
`sitemaps`, `links`), `formats` (`html` default, `markdown`, `json` with
`jsonOptions`), `render` (`false` = plain HTML fetch without a browser),
`options.includePatterns` / `excludePatterns` (`*` within a path segment, `**`
across), `options.includeSubdomains`, `options.includeExternalLinks`. With
`render: true` (default) the usual page-loading and filtering parameters below
also apply. Results are kept 14 days; jobs time out after 7 days. The crawler
honors `robots.txt` and Content Signals (blocked URLs show in `outcome`).

## Common parameters

### Page loading

| Parameter               | Default            | Notes                                                                                       |
| ----------------------- | ------------------ | ------------------------------------------------------------------------------------------- |
| `gotoOptions.waitUntil` | `domcontentloaded` | Also `load`, `networkidle2` (≤2 connections for 500 ms), `networkidle0` (none for 500 ms)   |
| `gotoOptions.timeout`   | 30 s               | Max 60 s                                                                                    |
| `waitForSelector`       | none               | Wait for a CSS selector to appear; max 60 s                                                 |
| `waitForTimeout`        | none               | Extra wait after load; max 60 s                                                             |
| `actionTimeout`         | none               | Time for the action itself (screenshot, scrape...); max 5 min; a 422 often means raise this |

### Request filtering

| Parameter              | Description                                                     |
| ---------------------- | --------------------------------------------------------------- |
| `rejectResourceTypes`  | Block by type: `image`, `stylesheet`, `font`, `script`, `media` |
| `rejectRequestPattern` | Block by regex                                                  |
| `allowResourceTypes`   | Allow only these types                                          |
| `allowRequestPattern`  | Allow only these patterns                                       |

### Auth and headers

| Parameter             | Description                              |
| --------------------- | ---------------------------------------- |
| `cookies`             | `[{name, value, domain, path}]`          |
| `authenticate`        | HTTP basic auth: `{username, password}`  |
| `setExtraHTTPHeaders` | Key/value pairs                          |
| `userAgent`           | Custom UA; does not bypass bot detection |

### Content injection and viewport

| Parameter              | Description                                             |
| ---------------------- | ------------------------------------------------------- |
| `addScriptTag`         | `[{"content": "..."}]` or `[{"url": "..."}]`            |
| `addStyleTag`          | `[{"content": "..."}]` or `[{"url": "..."}]`            |
| `setJavaScriptEnabled` | Disable JS (default `true`)                             |
| `viewport`             | `{width, height, deviceScaleFactor}`; default 1920x1080 |

## Limits and billing

| Plan         | Requests      | Browser time                                     |
| ------------ | ------------- | ------------------------------------------------ |
| Workers Free | 1 every 10 s  | 10 min/day                                       |
| Workers Paid | 30 per second | 10 h/month included, then $0.09 per browser hour |

- Over the request rate: HTTP 429, error code 2001, with a `Retry-After` header.
  Wait that long, then retry.
- Free plan out of daily browser time: 429 "Browser time limit exceeded for
  today" until the next UTC day. Retrying won't help.
- Free plan crawl: 5 jobs per day, 100 pages per crawl.
- Quick Actions bill browser time only; a request that fails with a
  `waitForTimeout` error isn't charged. `json` (and crawl's `json` format) also
  bill Workers AI when they use the default model.
