# claude-skills

A collection of [Claude Code](https://claude.com/claude-code) skills for SEO
work, n8n workflow automation, and a couple of standalone setup helpers.

## Installation

Copy the skill folder(s) you want into your skills directory:

```bash
# User-level (available in every project)
cp -r skills/seo-audit ~/.claude/skills/

# Or project-level (only that repo)
cp -r skills/seo-audit /path/to/your/project/.claude/skills/
```

Claude Code picks up skills automatically — no restart needed for most
clients, though some (e.g. the VS Code extension) may need a reload.

## Skills

### SEO

| Skill | What it does |
|---|---|
| `seo` | Comprehensive SEO analysis for any website or business type — full site audits, single-page analysis, technical SEO, Core Web Vitals (incl. INP), schema markup, E-E-A-T content quality, image optimization, sitemap analysis, and GEO (AI Overviews/ChatGPT/Perplexity citation readiness). Orchestrates the other SEO skills below and 6 subagents. |
| `seo-audit` | Full-site SEO audit with parallel subagent delegation. Crawls up to 500 pages, detects business type, delegates to 6 specialists, produces a health score. |
| `seo-page` | Deep single-page SEO analysis: on-page elements, content quality, meta tags, schema, images, performance. |
| `seo-plan` | Strategic SEO planning for new or existing sites — industry-specific templates, competitive analysis, content strategy, roadmap. |
| `seo-technical` | Technical SEO audit across 8 categories: crawlability, indexability, security, URL structure, mobile, Core Web Vitals, structured data, JS rendering. |
| `seo-content` | Content quality and E-E-A-T analysis with AI-citation-readiness scoring. |
| `seo-schema` | Detect, validate and generate Schema.org structured data (JSON-LD). |
| `seo-sitemap` | Analyze existing XML sitemaps or generate new ones from industry templates. |
| `seo-images` | Image SEO/performance audit: alt text, sizes, formats, responsive images, lazy loading, CLS. |
| `seo-hreflang` | Hreflang / international SEO audit, validation and generation. |
| `seo-geo` | Generative Engine Optimization — AI Overviews, ChatGPT search, Perplexity: brand mentions, AI crawler access, llms.txt, passage-level citability. |
| `seo-programmatic` | Planning for pages generated at scale from data sources — templates, URL patterns, internal linking automation, thin-content and index-bloat safeguards. |
| `seo-competitor-pages` | Generate "X vs Y" comparison pages and "alternatives to X" pages with schema and conversion optimization. |

### n8n

| Skill | What it does |
|---|---|
| `n8n-workflow-patterns` | Proven architectural patterns from real workflows: webhook processing, HTTP API integration, database operations, AI agent workflows, scheduled tasks. |
| `n8n-code-javascript` | Writing JavaScript in n8n Code nodes — `$input`/`$json`/`$node`, `$helpers` HTTP requests, `DateTime`, common error patterns. |
| `n8n-code-python` | Writing Python in n8n Code nodes — `_input`/`_json`/`_node`, standard library, known limitations. |
| `n8n-expression-syntax` | Validating and fixing n8n `{{ }}` expression syntax, `$json`/`$node` access, common mistakes. |
| `n8n-node-configuration` | Operation-aware node configuration guidance — property dependencies, required fields, common patterns by node type. |
| `n8n-validation-expert` | Interpreting n8n validation errors/warnings, false positives, validation profiles. |
| `n8n-mcp-tools-expert` | Effective use of the [n8n-mcp](https://github.com/czlonkowski/n8n-mcp) MCP server — node search, config validation, templates, workflow management. |

### Standalone

| Skill | What it does |
|---|---|
| `consent-mode-v2-gtm` | Configure Google Consent Mode V2 in GTM against the free tier of the Complianz GDPR/CCPA plugin — triggers, tags, cookie mapping, Tag Assistant verification, GA4 setup. |
| `shopify-audit-setup` | Set up a Shopify collection-page SEO audit for a new store: auto-discovers relevant CSS classes from a sample page, generates a project config, and includes the crawler script (`scripts/shopify_colecciones.py`) that runs it. |
| `auditoria-local` | Local SEO audit for a business with a Google Business Profile: category, reviews and reply rate, review velocity, NAP consistency, LocalBusiness schema, service pages, profile searches/actions and an optional Maps rank grid (DataForSEO). Read-only. (Spanish) |
| `diseno-web` | End-to-end web design brief → build → review → platform handoff (WordPress/Elementor, HTML, Shopify, email), reusing the existing brand or extracting it from the site. Orchestrates `hallmark` and `impeccable` if installed. (Spanish) |
| `reel` | Extract caption, transcript and on-screen text from an Instagram / TikTok / YouTube Shorts link, trying a lightweight video MCP first. (Spanish) |
| `mejora-sistema` | Weekly review of local Claude Code session history (local script, no third parties): recurring corrections, tool errors, denied permissions, repeated requests → proposes skills, rules or memory to add — and what to delete. Proposes only. (Spanish) |

## Notes

- Most skills are self-contained (`SKILL.md` only). A few ship extra reference
  files (`n8n-*`, `seo`, `seo-plan`) that the skill reads on demand — keep the
  folder structure intact when copying.
- `seo` has its own `requirements.txt` for its helper scripts
  (`scripts/*.py`) — install those only if you plan to use the visual/
  screenshot analysis parts.
- `consent-mode-v2-gtm` assumes you have a `google-tag-manager` MCP server
  connected (any GTM API v2 client works, not tied to a specific one).

## License

MIT — see [LICENSE](LICENSE).
