# claude-skills

[Claude Code](https://claude.com/claude-code) skills I use in my SEO and automation work, plus three n8n skills
from another author that I keep here with credit.

Maintained by [Yeray Rodríguez](https://yerayrodri.online/?utm_source=github&utm_medium=referral&utm_campaign=claude-skills),
SEO consultant in Bizkaia (Spain). Most skills are written in Spanish.

## Installation

Copy the skill folder(s) you want into your skills directory:

```bash
# User-level (available in every project)
cp -r skills/reel ~/.claude/skills/

# Or project-level (only that repo)
cp -r skills/reel /path/to/your/project/.claude/skills/
```

## My skills

| Skill | What it does |
|---|---|
| `reel` | Extract caption, transcript and on-screen text from an Instagram / TikTok / YouTube Shorts link, trying a lightweight video MCP first. (Spanish) |
| `auditoria-local` | Local SEO audit for a business with a Google Business Profile: category, reviews and reply rate, review velocity, NAP consistency, LocalBusiness schema, service pages and an optional Maps rank grid (DataForSEO). Read-only. Method adapted from [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo) (`seo-local`, `seo-maps`). (Spanish) |
| `mejora-sistema` | Weekly review of local Claude Code session history (local script, no third parties): recurring corrections, tool errors, denied permissions, repeated requests → proposes skills, rules or memory to add, and what to delete. Proposes only. (Spanish) |
| `diseno-web` | End-to-end web design brief → build → review → platform handoff (WordPress/Elementor, HTML, Shopify, email), reusing the existing brand or extracting it from the site. Uses `hallmark` and `impeccable` if installed. (Spanish) |
| `consent-mode-v2-gtm` | Google Consent Mode V2 in GTM with the free tier of the Complianz plugin: triggers, tags, cookie mapping, Tag Assistant checks, GA4 setup. Assumes a GTM MCP server. |
| `shopify-audit-setup` | Set up a Shopify collection-page SEO audit for a new store: discovers the relevant CSS classes from a sample page, generates a config and ships the crawler script. |

## Third-party skills

| Skill | Source | License |
|---|---|---|
| `n8n-workflow-patterns`, `n8n-code-javascript`, `n8n-node-configuration` | [czlonkowski/n8n-skills](https://github.com/czlonkowski/n8n-skills) by Romuald Członkowski | MIT |

They are kept as published upstream; their own README files credit the author. Check the original repo for
updates and the rest of the set. Full license texts: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

My skills: MIT, see [LICENSE](LICENSE). Third-party skills keep their own license and copyright notice.
