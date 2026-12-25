# Appelio

Discover hidden web apps. A no-registration, no-ad web app discovery project.

## v0.1 — live discovery prototype

- Search public GitHub repositories from your browser.
- Automatically list GitHub Pages URL candidates derived from explicit homepages or the repository's `has_pages` flag.
- Read repository descriptions and short, plain-text README excerpts. The first five results load excerpts automatically; others load on demand.
- Open the app or its original GitHub repository. No account or API token is required.
- No server, external analytics, ads or stored user data. GitHub itself may log requests.

## Publish

Settings → Pages → Deploy from a branch → main → / (root) → Save.
Open https://appelio.github.io/ when deployment finishes.

## Limits

These are candidates, not verified working or installable applications. Documentation, templates, and demos can be included, and not all web apps will be found. The site checks a bounded number of GitHub API results at a time and offers pagination. GitHub unauthenticated rate limits apply. It does not execute third-party app code nor display README HTML. README snippets are not translations or AI summaries. Report invalid results or exclusion requests via Issues.

## Next steps

- Offline/scheduled discovery index, URL verification and policy-aware crawl.
- Distinguish tools, games, documentation and demos using available metadata and manifests.
- App icons where available and permitted, language and installation information.
- Confirm discovery of BikeLogger; EsCalc and the motorcycle comparison app once deployed.

## v0.2.0 — app-focused discovery

- Includes the known EsCalc and BikeLogger public apps immediately with their current icons and Japanese search terms. No developer sign-up for other apps: live GitHub search continues automatically.
- Translates common Japanese search terms to English, then searches names/descriptions, app topics, and README text. Exact matches get priority.
- Requires a GitHub Pages URL candidate plus source-level interactive HTML evidence (e.g. a manifest or app controls and JavaScript); filters common docs, SDKs, templates and libraries. Reads raw source as text without executing it, up to 12 candidates per batch. This is conservative and can miss apps built from other paths or deployments. Neither source evidence nor a URL proves that a deployment currently runs or is safe.
- README excerpts remain available on demand. Browser-only, no registration or external analytics. Existing GitHub API limits still apply.
