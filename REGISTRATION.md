# Appelio掲載申請 / App submissions

- Appelio automatically discovers eligible GitHub Pages web apps.
- Other publicly accessible browser apps can be submitted free of charge through
  [the registration form](https://github.com/appelio/appelio.github.io/issues/new?template=app-registration.yml).
  A GitHub account is required to submit the issue; visitors do not need an account to search.
- An Appelio maintainer reviews the URL, browser functionality, description,
  duplicates and suitability before approving. No issue is published to the catalog automatically.
- After review, add an entry to the `apps` array of `registered-apps.json`:
  `id` (stable lowercase slug), `name`, public HTTPS `url`, `description`
  (up to 240 characters), and `topics` (up to eight keywords).
- On registry changes, the discovery workflow merges it into the catalog and
  regenerates the search index. The existing translation job then handles
  descriptions. The SEO build also reads the registry directly. Remove an
  entry from the registry to delist it. External applications are identified
  as editorially reviewed and do not get fake GitHub source links.
- Registry entries are links, not remotely executed code. The crawler does
  not fetch arbitrary external URLs. No fee or new server is needed.
