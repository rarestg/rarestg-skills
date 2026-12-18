---
name: cf-browser
description: >-
  Fetch rendered pages, extract structured data, take screenshots or PDFs, and
  crawl sites through Cloudflare Browser Run's REST API (needs `CF_ACCOUNT_ID`
  and `CF_API_TOKEN`). Use when a plain HTTP fetch or the agent's built-in web
  fetch returns empty or incomplete content (SPAs, JS-rendered pages,
  cookie-gated pages), or when you need selector or AI extraction, screenshots,
  or a multi-page crawl. Not for interactive multi-step browsing (clicking, form
  filling, scrolling feeds): use a browser-automation tool for that.
---

# Cloudflare Browser Run

Cloudflare Browser Run (formerly Browser Rendering) is a stateless REST browser:
one POST loads one page in headless Chrome and returns Markdown, HTML, selected
elements, AI-extracted JSON, a screenshot, or a PDF. Nothing persists between
calls, so there is no clicking, scrolling, or multi-step session.

## Setup

- `CF_ACCOUNT_ID`: the Cloudflare account ID.
- `CF_API_TOKEN`: an API token with the **Browser Run - Edit** permission.

Wrangler's `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` work as
fallbacks. Set `SKILL_DIR` to this skill's installed or repo-local path and
make every call through the helper, which adds auth and the base URL and exits
non-zero with the error body on HTTP errors:

```bash
"$SKILL_DIR/scripts/cfbr.sh" scrape '{
  "url": "https://example.com/listings",
  "waitForSelector": ".listing-card",
  "elements": [{"selector": ".listing-card .title"}, {"selector": ".listing-card .price"}]
}'
"$SKILL_DIR/scripts/cfbr.sh" screenshot '<json_body>' page.png   # also: pdf ... out.pdf
"$SKILL_DIR/scripts/cfbr.sh" "crawl/$job_id"                    # GET with the ID returned by crawl
```

## Choosing an endpoint

| Goal                              | Endpoint            | When to use                                         |
| --------------------------------- | ------------------- | --------------------------------------------------- |
| Read a page                       | `markdown`          | Default: clean and token-efficient                  |
| Extract known elements            | `scrape`            | You know the CSS selectors                          |
| Extract structured data with AI   | `json`              | Messy markup, or the data needs interpretation      |
| Full rendered DOM                 | `content`           | Raw HTML for parsing, plus the site's HTTP status   |
| Page structure without HTML noise | `accessibilityTree` | Roles and names of headings, links, controls        |
| Find subpages or pagination links | `links`             | A handful of pages you will fetch yourself          |
| Many pages of a site              | `crawl`             | Async job: POST returns a job id, then poll         |
| Visual check                      | `screenshot`        | Layout, or a page whose text doesn't explain itself |
| Printable copy                    | `pdf`               | The user wants a PDF                                |
| Several formats at once           | `snapshot`          | HTML plus screenshot by default; `formats` for more |

Parameters, response shapes, and limits for each endpoint are in
[references/api.md](references/api.md). Read it before your first `json`,
`crawl`, `pdf`, or `snapshot` call.

## What matters

- **Waiting.** The default load event (`domcontentloaded`) fires before most
  JS-rendered content exists, so SPAs come back empty or partial. Prefer
  `waitForSelector` when you know an element that signals the content is
  ready; otherwise use `"gotoOptions": {"waitUntil": "networkidle2"}`. Use
  `networkidle0` only if content is still missing: pages with analytics
  beacons, long polling, or websockets never go fully idle, and the call sits
  until the 60 s navigation limit.
- **`scrape` vs `json`.** `scrape` is deterministic and uses only browser
  time. `json` also bills Workers AI and can hallucinate or drop fields, but it
  copes with messy or semantic extraction. `scrape` returns each selector's
  matches separately, in DOM order: pairing them by index is safe only when the
  arrays have equal lengths. Otherwise select a container element and parse
  its `html`, or use `json`.
- **Multiple pages.** For a site or a section of one, use `crawl` with
  `limit`, `includePatterns`, and `formats: ["markdown"]` rather than looping
  over `links` yourself; `render: false` is a cheap fetch for static pages. For
  paginated lists, find the `?page=` or `?offset=` URL pattern and request each
  page. Infinite scroll is unreliable through a stateless API: look for the
  site's underlying paginated JSON API or URL parameters first.
- **Speed.** When you only need text, `rejectResourceTypes` (`image`, `font`,
  `media`, `stylesheet`) makes pages load faster. Keep stylesheets for
  screenshots, PDFs, and layout-dependent pages.
- **Bot detection.** Browser Run always identifies itself as a bot, and
  `userAgent` doesn't change that. If a site blocks it, report the block
  rather than retrying.
- **Auth-gated pages.** `cookies`, `authenticate`, and `setExtraHTTPHeaders`
  get past logins, and `custom_ai` takes a model provider's API key. All of
  these are sent to Cloudflare, so pass only cookies or keys the user supplied
  for this purpose.
- **Limits.** The Free plan allows 1 request every 10 s and 10 browser-minutes
  a day (crawl: 5 jobs a day, 100 pages each); Paid allows 30 requests a
  second. Plan large jobs around these, and read the `X-Browser-Ms-Used`
  response header to estimate cost. On HTTP 429, wait for `Retry-After`; "Browser
  time limit exceeded for today" lasts until the next UTC day.

## Check the result

Done means the data the user asked for is in hand, not just an HTTP 200:

- JSON endpoints: `success` is `true` and `result` is non-empty (for `crawl`,
  records have `outcome: success`).
- Screenshots and PDFs: the file is non-empty and `file <path>` reports PNG,
  JPEG, or PDF data, not JSON or text. Look at a screenshot before describing
  it: a rendered challenge or login page is still a valid image.
- The page isn't a block or challenge: check `meta.status` from `content`, or
  the start of the Markdown, for "Just a moment...", "Access denied", or a
  login form.
- Lists are complete: compare the item count with what the Markdown or a
  screenshot shows. Fewer items usually means JS hadn't finished; add a wait
  condition and retry once.

If extraction fails after that, say what you tried and what came back.
