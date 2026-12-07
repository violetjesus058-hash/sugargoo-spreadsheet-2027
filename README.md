# Sugargoo Spreadsheet 2027

An independent English design journal and product-discovery navigation site. Built with VitePress 1.6.4 and Vue 3.5.41; no backend, database, accounts, checkout or product inventory. The repository name is singular: `sugargoo-spreadsheet-2027`, distinct from the earlier plural-name annual site.

## Editorial direction

Ink navy, bright blue, lime annotations and warm paper, with licensed self-hosted Space Grotesk and Manrope. The asymmetric cover and three original conceptual textile images are independent artwork, not real product listings or warehouse QC. Sources support design/material background only; 2027 watchlist ideas are explicitly editorial hypotheses. The journal includes counterarguments rather than a universal trend ranking, seasonal calendar, capsule wardrobe or budget list.

The homepage has near-opening catalog/category links, a three-dimension reading selector, three substantive articles, a real switchable counterpoint view, practical reading context, community discussion and six visible FAQ entries. Pressed-state buttons use native keyboard behavior, live status text and controlled panels; invalid initial props fall back safely, reset actions work and component state is independent. Choices remain in page memory. The always-visible header has a single native category disclosure, not an outer Menu drawer. The shared directory footer uses the site's own data and exactly two short disclosures.

## Routes

`/`, `/notes/silhouette`, `/notes/material`, `/notes/colour`, `/before-you-browse`, `/editorial-method`, `/about`, `/privacy-policy`.

All content is statically rendered with unique title/description/canonical/OG/Twitter, meaningful body HTML, one H1, homepage FAQ schema, internal breadcrumbs and exact sitemap/route manifest. Internal Markdown records are excluded from public pages. Unknown pages use a real noindex 404; there is no wildcard SPA-success fallback. Canonical domain: `https://sugargoo-spreadsheet-2027.com`.

## Product and community destinations

Product links preserve `view=styles&platform=sugargoo` on `https://productsite-8wf.pages.dev/`, with supported category/brand filters, `utm_source=sugargoo_2027_journal`, `utm_medium=referral` and section-specific campaigns. Every product anchor opens a new tab with `nofollow sponsored noopener noreferrer`. No `qc=available`, price/search filter, fictional signup, coupon or item count is added. Brand labels are navigation, not endorsement or authenticity claims.

Discord `https://discord.gg/jtc399kUQV` is for product-finding and after-sales discussion, not official agent support. The site does not promise refunds or shipping outcomes. Order-specific action belongs in the agent's account support.

## Development and deployment

Use Node 22.23.4 and pnpm 10.15.1. From this repository root:

```sh
corepack enable
corepack prepare pnpm@10.15.1 --activate
pnpm install --frozen-lockfile
pnpm run dev --host 0.0.0.0 --port 3000
pnpm run build
pnpm run check
pnpm run check:http
```

Cloudflare Pages build command: `pnpm install --frozen-lockfile && pnpm run build`; output `.vitepress/dist`. The public repository is a standalone deployment root. Within the managed multi-site workspace the build/dev working directory is `sites/sugargoo-spreadsheet-2027`; do not point it at an earlier or plural-name site. Managed automatic publication remains disabled; source push, Preview availability and publication are separate states.

Source checks validate static metadata/schema/routes/internal fragments/resources and product-link attributes. The actual Vue custom renderer exercises state changes and cleanup without using browser automation. The finite HTTP suite serves built output, checks real statuses/resources/crawler responses and shuts down its server. Source responsive checks are not a claim of a pixel-level browser acceptance pass. A scoped read-only integration review is used before handoff; layout review is left to the user in Preview.

The new share-image design and a Google verification token remain deferred. See `ASSET-SOURCES.md` for artwork and license provenance; the original research notes are internal and not published as content pages.
