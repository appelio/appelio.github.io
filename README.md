# Appelio

Discover hidden web apps. A no-registration, no-ad search portal for public GitHub Pages web apps.

## v0.3.0 — shared search index

- The browser searches the precomputed catalog; no GitHub REST API calls from the browser. The initial EsCalc and BikeLogger catalog uses terms extracted from their READMEs, not just the description excerpt.
- The catalog branch holds a public generated catalog, app-level indexing records, crawl checkpoints, and 64 sharded inverted-index files. The browser reads static files from raw.githubusercontent.com and falls back to the deployed seed-catalog.json if the shared index cannot be loaded.
- The scheduled workflow discovers up to four GitHub search result pages and checks up to 25 candidate deployments per run, stopping at a five-minute processing budget; runs every six hours and can be started manually under Actions. It uses the built-in GITHUB_TOKEN in the workflow only, never a token in the web app. It preserves previous data on GitHub API limits.
- Candidate searches rotate topic/date partitions and split crowded date ranges; only HTTPS github.io pages with interactive HTML evidence are accepted. The public catalog is not a comprehensive inventory or a safety guarantee.
- Each app has a description, a short README excerpt, topics, URL, and an optional same-host icon. Searchable terms are extracted across up to 512 KiB of README content; Japanese/CJK bigrams and normalized Latin tokens are indexed. English synonyms are provided for common Japanese queries. The full README is not republished.
- GitHub Pages still deploys from main. Workflow-generated files use a separate catalog branch, so a workflow push does not require a new Pages deployment. Data uses static file fetches, subject to static delivery quotas rather than per-search REST API limits.

## Test

Open https://appelio.github.io/ and search 電卓, EsCalc, トルク, ASCII, バンク角. Check the catalog count and last update. Use Actions → Discover web apps → Run workflow to collect another batch if desired.

## Limitations

The initial index includes curated known applications. First workflow run must succeed for automatic discovery to grow. Classification is intentionally conservative and may miss client-rendered apps or incorrectly classify a site; URL health and security can change. Automatic discovery is scoped to public github.io URLs with selected app-related search topics; verified GitHub Pages custom domains may be curated individually. Data is publicly available, and no user-specific information is indexed. Report invalid results or exclusion requests via Issues.

## v0.3.1
Original purple magic-wand launcher icon, favicon and Web App Manifest with a separate Android maskable icon. Search index and discovery workflow are unchanged.

## v0.4.0 — magical discovery
Deep purple theme with a star field, golden search button, keyboard accessible category state, ephemeral sparkles on interaction, wand-cast and result reveal animations, and random app discovery from the shared catalog. Users can turn decorative effects off; reduced-motion preferences are respected. Indexing, collection schedule, and search ranking are unchanged.

## v0.4.1 — curated SolidCraft listing
SolidCraft is included as a curated app: its official `app.solidcraft.io` address is deployed by the `tangency-labs/solidcraft-app` GitHub Pages project. Automatic discovery remains restricted to `github.io`. Curated seeds missing from the generated index are merged in the browser until the next scheduled crawl.
