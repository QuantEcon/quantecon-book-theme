# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **The class `dark-light` for a figure that works on both backgrounds** — put it on an image, a figure or a code cell's plot, and the figure has no white background in dark mode and no brightness filter. It is for figures with a transparent background and lines, text and colours that can be read on white and on near-black. It works on the image or on any element around it. See [Dark Mode](https://quantecon.github.io/quantecon-book-theme/user/dark-mode.html), which also has advice for authors.

### Changed
- **Every figure has a white background in dark mode** — a figure with a transparent background and black lines or text could not be read on the dark page. Every image in a page's content, plots from code cells included, now has a white background there, with 2px corners and no padding. Authors do nothing, and a figure that already has a white background looks the same apart from its corners. The theme's own images, light mode and the dimming of images in dark mode are unchanged. An image with PyData's class `only-dark` is drawn for the dark page and gets no white. A site can set another colour with `--qe-dark-figure-bg`.

### Fixed
- **A long formula in a sentence is no longer cut off on phones** — PyData's stylesheet hid whatever part of it did not fit across the page, and only displayed equations could scroll. A long formula now scrolls sideways too. One that fits looks the same.
- **A picture sized with `:scale:` or `:height:` keeps its shape on phones** — it was made narrower to fit the page but not lower, so it was squashed, some to less than half their width.
- **Printing a lecture, or saving it with "Lecture (PDF)", no longer puts the toolbar over the text of every sheet** — the toolbar, the sidebar and the "On this page" pane stay off the paper, and the page starts at the top of the first sheet. A figure no longer has the path of its file under it, nor a link within the site its relative address; links to other websites keep theirs, unless the link is a picture. Figures are not dimmed when the page is printed from dark mode.
- **The toolbar works from the keyboard and with a screen reader** — contents, search, full screen, font size, dark mode, the notebook launcher and the PDF button answered only to a mouse or a touch, and they and the icon links had no names. They are now buttons and links with names, and look the same. The toolbar comes before the page for the Tab key, after a "Skip to content" link that shows only while it has the focus. The contents sidebar and the toolbar's popups take the focus when they open from the keyboard, and close on Escape. The tooltips show on keyboard focus too, except the language menu's, which would cover the menu.
- **The Tab key no longer stops at links that can't be seen** — those in the closed contents sidebar, in the closed list of changes, in closed code warnings, and on the logo of the other colour mode.
- **The licence badge has a text alternative.**

## [0.24.0] - 2026-12-23

### Added
- **An "On this page" button in the toolbar where the right-hand pane is not shown** (#495) — in windows up to 1350px wide the "On this page" pane is hidden, and nothing on the page said that it had a list of sections. A button after the logo now opens the same list as a menu, with the current section marked as in the pane. It shows exactly when the pane does not, and not at all on a page without sections. It has its label from 740px wide and is an icon with a tooltip below that; to make room for the label, the toolbar's icons keep their closer spacing up to 879px, not 768px, on pages with the button. The menu closes when a section is chosen, on Escape (the focus goes back to the button), on a click or keyboard focus elsewhere, and when the window becomes wide enough for the pane. Its text follows the toolbar's font size buttons. On phones the button takes the place of Download Notebook, which stays on pages without sections.

### Changed
- **The "On this page" pane gives way to the button while the left sidebar is open in windows up to 1499px wide** (#495) — the open sidebar pushes the page to the right, which left most of the pane outside the window. The "Top" button at the foot of the pane goes with it, as it already does up to 1350px.

### Fixed
- **The "On this page" pane is no longer cut off at the window's edge between 1351px and 1407px** (#495) — it lost up to 28px on its right, 21px of it on a 1366px laptop. It now moves closer to the page at those widths.
- **Opening the toolbar's search field no longer wraps the toolbar onto a second row** (#495) — the field narrows to the room there is, and below 992px the font size and fullscreen icons make way while it is open.
- **Dark mode no longer dims the page in windows up to 1340px wide** (#497) — the left sidebar cast a dark shadow over everything beside it, even while closed, so the text was much darker than the theme sets it. The light theme lost its version of this shadow in 0.21.0. The white one on right-to-left pages goes too: it faded the page while the sidebar was open.

## [0.23.1] - 2026-12-11

### Changed
- **The changelog's two history links are named after their repositories** — on a page with history from a snapshot, the header read "Changelog (full history; earlier history)", though the first link opens only the build repository's log, which starts at the copies made before the move. It now reads, for example, "Changelog (QuantEcon/lectures; earlier in lecture-dp)": the build repository's owner and name from `repository_url`, and the earlier repository's name from the snapshot's `repository_url`. The links' targets are unchanged. A page without snapshot history, and every site with one repository, keeps "full history"; so does a URL with no owner and name to read.

### Fixed
- **A page the history snapshot does not cover keeps its history under `history_since`** — in 0.23.0 the boundary applied to every page, so a page the earlier repository never had (a page a site borrows from another series, such as `mccall_risk` on the dp site) lost the build repository's commits from before the boundary and, with none after it, showed no history and no "Last changed" at all. With a snapshot set, `history_since` now applies only to the pages the snapshot has an entry for; any other page (including one whose entry is empty) shows the build repository's full history, as without `history_since`, so no page shows less than without the options. The build names such pages once, in an information line starting `page history:` that does not fail a strict (`-W`) build, so a snapshot made with the wrong `--paths` still shows. With `history_since` and no snapshot, the boundary applies to every page, as before.

## [0.23.0] - 2026-12-11

### Added
- **A page's history from two repositories, for a migration period** (#488) — when a site's pages have moved from another repository, the "Last changed" date and the changelog can now show both: the build repository's commits for the page, then the earlier repository's, each linked to its own repository. Three new options, all off by default, so a site that sets none is unchanged: `history_since`, a commit in the build repository (the page's history there lists only later commits, leaving out copies made before the move); `history_snapshot`, a snapshot of the earlier repository's history up to a fixed commit, which adds its commits and an "earlier history" link; and `history_path_map`, for pages the build copies into place, which have no history at their built path. The snapshot is a JSON file made once with `python -m quantecon_book_theme.history_snapshot snapshot`, reading each page's history with `--follow` up to the given commit; it holds commit hashes, author names, times and subjects, and no email addresses. The build warns once if `history_since` does not resolve, the clone is shallow, the snapshot cannot be read, or `changelog_max_entries` is more than the snapshot keeps. See [Git-Based Metadata](https://quantecon.github.io/quantecon-book-theme/user/git-metadata.html).
- **`changelog_max_entries` and `last_modified_date_format` are declared theme options**, so setting either no longer warns "unsupported theme option" and fails a strict (`-W`) build.

### Fixed
- **Commit subjects and author names in the changelog are HTML-escaped** — Sphinx templates do not escape by default, so a subject such as `use List<int> & <details>` went into the page as markup and could break its layout.

## [0.22.2] - 2026-11-05

### Fixed
- **Links that open in a new tab now carry `rel="noopener"`** (#429) — the seven `target="_blank"` links in the page template had no `rel` hardening. Author and translator byline links get `noopener` (keeping `rel="author"` on authors), so the sites they point at still see referrer attribution; the toolbar's "View Source" links and the "Launch Notebook" button get `noopener noreferrer`. Browsers released since 2021 already imply `noopener` for `target="_blank"`, so this is defence in depth and keeps the template consistent for security linters.
- **The dark-mode toolbar button's tooltip now says "Toggle dark mode"** (#132) — it still said "Change contrast", the feature's pre-0.18.0 name, while the docs and the rest of the UI call it dark mode. The `localStorage` key is unchanged, so existing readers keep their setting.
- **The page header no longer shows "Author name not set"** (#428) — a site that sets neither the theme's `authors` option nor Sphinx's `author` rendered that literal text on every page. Sphinx 7.4 changed its default `author` from `unknown` to `Author name not set`, and the guard in the theme only knew the old string. The theme now treats both placeholders as unset, removes the `author` key from the page context (so the same stale value written by `sphinx_book_theme` cannot leak through either), and leaves the authors paragraph out of the header altogether instead of rendering it empty.

### Documentation
- **README links to the published docs and the developer guide** (#9) — adds PyPI and documentation badges, and replaces a link to a `docs/contributing/` path that no longer exists with the developer guide at `docs/developer/`.

## [0.22.1] - 2026-10-09

### Changed
- **Theme assets are now compiled on Node.js 24.21.0** — `sphinx-theme-builder` installs its own Node.js into `.nodeenv/` at the version pinned under `[tool.sphinx-theme-builder]` in `pyproject.toml`, and that Node runs `npm install` and webpack for every wheel: the PyPI release, CI and local installs. The pin still read `20.18.0` after CI's `setup-node` steps and `.nvmrc` moved to Node 24 in #401, so the published assets were still being built on Node 20, which reached end-of-life in April 2026. It is now `24.21.0`, the current Node 24 LTS, and `.nvmrc` names the same exact version so `nvm use` matches the build. The compiled CSS and JS are byte-identical to the Node 20 build. After pulling this change, a local checkout with an existing `.nodeenv/` fails with `nodeenv-version-mismatch` until it is removed (`rm -rf .nodeenv`); see the troubleshooting section of the developer setup guide. With `.nvmrc` pinned exactly, run `nvm install` once after each bump, since `nvm use` only switches to a version already installed. Building from source (an sdist, `pip install --no-binary`, or a git install) now needs a platform that nodejs.org ships a Node 24 binary for, which excludes 32-bit ARM Linux (`linux-armv7l`) and 32-bit Windows; the `py3-none-any` wheel on PyPI is unaffected.

### Fixed
- **"View Source" no longer links to `None` on generated pages** (#384) — Sphinx's generated pages (`genindex.html`, `search.html`, and domain indices such as sphinx-proof's `prf-prf.html`) have no source document, so the theme has no repository URL for them, and the toolbar's GitHub button rendered as `<a href="None">`, which link checkers report as a missing file. The button is now left out on those pages; every other page keeps it, with the same link as before. A site that sets no `repository_url` had the same broken button on every page, and now shows none.
- **Pages no longer request the missing `_static/scripts/sphinx-book-theme.js`** (#454) — the theme sets up `sphinx_book_theme` as an extension for its Python features, and that registers sphinx-book-theme's own script on every page. The file lives in sphinx-book-theme's static folder, which is only copied when sphinx-book-theme is the active theme, so the script has never loaded on a quantecon-book-theme site and every page 404'd on it. The theme now drops that registration straight after setting the extension up, so the request goes away and nothing else changes. This holds whether the theme sets sphinx-book-theme up itself or Jupyter Book 1 has already loaded it from its default `extensions`.

### CI
- **`/update-snapshots` regenerates all baselines again** — the workflow and `npm run test:visual:update` (used by `tox -e visual-update`) passed a bare `--update-snapshots`, which since Playwright 1.50 means `changed`: only snapshots that fail comparison are rewritten. A real change small enough to stay within the screenshot tolerance therefore left the baselines untouched, and the summary comment wrongly said the regenerated snapshots "came out identical". One example is the toolbar's GitHub icon disappearing from the fixtures site after #453. Both now pass `--update-snapshots=all`, which rewrites every baseline whose render differs, as the developer docs describe. The `snapshot-update-diff` artifact now holds only the regenerated images, so the docs and the summary comment point to the PR's *Files changed* view for before and after.

## [0.22.0] - 2026-08-25

### Added
- **Dismissible announcement banner** — a new `announcement` theme option renders a notice at the top of every page (HTML allowed, so you can include emphasis and a link to changelog notes). Readers dismiss it with a `×`; the dismissal persists in `localStorage` and is keyed to a hash of the message, so editing the text re-shows the banner for everyone who dismissed the previous one. An optional `announcement_expires` ISO date (`YYYY-MM-DD`) auto-hides the banner after that day — enforced client-side (so it disappears for visitors even without a rebuild) and at build time (an already-expired notice is omitted from the HTML). An invalid expiry date logs a warning and fails open. Two looks are available via `announcement_style`: `bar` (default) — a thin full-width strip that scrolls away below the toolbar — or `callout` — a boxed in-column notice; both adapt to dark mode and RTL. The banner defaults to empty/off, so existing sites are unaffected. The renderer iterates a list of notices internally so per-page announcements can be added additively later (tracked in #403).
- **`translators` theme option** (#426) — a new `translators` option, parallel to `authors`, takes a list of `{name, url}` entries and renders them in the page header behind a visible label, so translated editions can credit the people who produced them. Authors keep the line directly under the page title and translators sit one row lower, right-aligned on the "Last changed" line and sharing its accent rule, so crediting them costs the header no extra vertical space; on narrow screens the two stack. The label defaults to "Translated by" and is overridable via `translators_label` so each edition renders it in its own language; authors keep their current label-free rendering, and the matching `authors_label` defaults to empty, so a site that sets neither renders byte-identical HTML. Either list can also be overridden per page in MyST or notebook front matter, which is how a team-translated edition credits whoever produced each lecture: a page value replaces the project value rather than merging with it, an explicit empty list leaves the block out on that page, and an absent key inherits the project value. Only the documented list-of-mappings form counts as an override, because `authors` is shared ground — docutils treats it as a bibliographic field and nbformat defines it in the notebook schema — so a page already carrying one written for something else keeps the project credit instead of rendering it badly or losing the byline. Author links now carry `rel="author"`; translator links deliberately do not, and the two lines carry distinct classes so downstream CSS can tell them apart. Front matter is read from the source file rather than through Sphinx's document metadata, because docutils treats `authors` as a bibliographic field and returns it in a shape that varies with the `language` setting — unworkable for a feature whose whole purpose is non-English editions. Part of the cross-theme attribution work tracked in QuantEcon/meta#360.

### Fixed
- **A malformed `authors` value no longer renders one empty link per character** — `authors` given as a bare string (rather than the documented list of `{name, url}` entries) was iterated character by character, emitting an empty anchor for each. Both `authors` and `translators` now normalise a bare string, a list of strings, or a single mapping into the documented form, and drop entries with no usable name.

### Documentation
- **Developer setup troubleshooting for stale `.nodeenv`** — documented the `nodeenv-version-mismatch` error (an in-repo `.nodeenv/` left over from an older pinned Node.js version) and its fix (`rm -rf .nodeenv` then rebuild), which otherwise blocks `tox` and editable installs locally. Also clarified that `tox` keeps the toolchain fully repo-local (`.tox/`, `.nodeenv/`, `node_modules/` are all git-ignored and regenerated), so nothing is installed into the base/global environment.

### CI
- **Regenerated visual baselines are now re-checked in the same run** (#358) — the snapshot workflow wrote new baselines and committed them with nothing checking that they were any good. Both jobs now re-run the suite without `--update-snapshots` against the same built site and report the outcome in the summary comment (it reports rather than gates — the commit still happens, so the images are always there to inspect). The re-run writes to its own `test-results-verify/` directory, since Playwright clears its output directory on every run and would otherwise erase the regeneration images that the `snapshot-update-diff` artifact carries. After `/update-new-snapshots` the comment deliberately does not attribute a failure to the snapshots just added — that job leaves existing baselines untouched, so the cause may be a baseline the PR legitimately invalidated.
- **The snapshot bot's commit can now trigger CI** (#358) — commits pushed with `GITHUB_TOKEN` don't raise `push`/`pull_request` events, so regenerated baselines landed while the PR's `visual` check still showed its old failure, and the author had to push an empty commit. The workflow now pushes with an optional `SNAPSHOT_BOT_TOKEN` secret when one is set, falling back to `GITHUB_TOKEN` otherwise; the summary comment says which happened and what to do next. See `docs/developer/visual-testing.md` for how to add the secret.
- **`/update-snapshots` now reads the fixtures pin from the PR branch** — GitHub always runs the *default branch's* copy of a workflow on `issue_comment` events, so `update-snapshots.yml` was resolving `FIXTURES_SHA` from main rather than from the PR under test. A PR that bumps the pin (because it needs a fixtures change to exercise a new feature) therefore regenerated against the *old* fixtures, produced byte-identical baselines, committed nothing — and still posted "✅ regenerated and committed", leaving the PR's visual job failing with no way to fix it. Both jobs now resolve the pin out of the checked-out branch's `ci.yml`, falling back to the workflow-level value. Both summary comments also report what actually happened (committed vs. unchanged, and which fixtures commit was built against) instead of unconditionally claiming success, and note that the bot's `GITHUB_TOKEN` commit does not itself trigger CI.
- **`/update-snapshots` is now restricted to trusted actors** — both jobs check out the PR branch and execute its code (`pip install .` runs the PR's build backend) with a `contents: write` token, but had no author-association gate, so anyone able to comment on a PR could trigger that. Both now require `OWNER`, `MEMBER`, or `COLLABORATOR`.
- **CI Node bumped 20 → 24** — Node 20 reached end-of-life in April 2026, and the grouped npm updates in #400 raised engine floors (`sass-loader` 17 requires Node ≥22.11). Node 24 is the current active LTS (supported to April 2028). Applies to `ci.yml`, `docs.yml`, and `update-snapshots.yml`; `.nvmrc` and the contributor docs (`CONTRIBUTING.md`, `docs/developer/setup.md`) move to Node 24 in step so local dev matches CI.
- **Stabilized flaky mobile-chrome visual tests on math-heavy pages** — after the Playwright 1.57→1.60 (Chromium) bump in #400, `math`/`proofs`/`cross-references` full-page screenshots intermittently rendered ~60px shorter than baseline, failing Playwright's dimension check before pixel tolerances apply. `waitForReady` now waits for `document.fonts.ready` and polls until the document height holds steady for 750ms, instead of a fixed 500ms sleep after MathJax typesetting.
- **Cleared open Dependabot security alerts via `npm audit fix`** — `webpack-dev-server` 5.2.2→5.2.4 (GHSA-79cf-xcqc-c78w), `shell-quote` 1.8.1→1.8.4 (GHSA-w7jw-789q-3m8p, critical), `qs` 6.14.2→6.15.2 (GHSA-q8mj-m7cp-5q26), `ws` 8.18.0→8.21.0 (GHSA-58qx-3vcg-4xpx). All transitive dev/build-time only; built theme assets unchanged. The remaining `uuid` alert (GHSA-w5hq-g745-h8pq) was dismissed as not exploitable — `sockjs` only calls `uuid.v4()`, the advisory affects `v3`/`v5`/`v6` with a caller-provided `buf`.
- **Dependabot now watches npm** — added an `npm` ecosystem entry to `dependabot.yml` (monthly, grouped into a single PR) alongside the existing `github-actions` config.

## [0.21.0] - 2026-06-05

### Changed
- **LHS sidebar / content overlap fixed at common laptop widths** (#387, #388) — at viewports 1024–1499px (most laptops: 1280, 1366, 1440), `.qe-main` now pushes content right via a `:has(.qe-sidebar:not(.inactive))` conditional `padding-left` so the centered 900px content column no longer slides underneath the fixed sidebar. At viewports ≥1500px there's natural room for the sidebar as a left rail with content centered in the viewport (the established three-column look). Below 1024px the sidebar remains a drawer overlay (toggle to open). The pre-existing `box-shadow: ... 9999px` white halo workaround at ≤1340px is removed — it was masking the overlap; no longer needed now that the layout handles it.
- **Toolbar repositioned `sticky` → `fixed`** (#387, #388) — lets the LHS sidebar extend visually to the viewport top, anchoring it to the same top-left corner as the toolbar's toggle button. Content's toolbar clearance moves from `.qe-main` to `.qe-page` (no visible change to content position).
- **Books built with this theme will see a small layout shift at 1024–1499px viewports on upgrade** — content gets a left margin in that zone instead of overlapping the sidebar. Downstream sites should re-verify their snapshots / visual review.

### Fixed
- **RHS "On this page" TOC truncated on long lectures** (#387) — `.qe-page__toc .inner.sticky` now has a bottom fade-mask hint and switches to `overflow-y: auto` with a discreet scrollbar on `:hover` / `:focus-within`, so overflowing TOC entries are reachable.

### CI
- **Split visual regression CI into `build` / `visual` / `preview` jobs** (#394) — the Netlify preview now deploys regardless of whether visual tests pass, since reviewers need the preview link to decide whether failing visual tests reflect intentional design changes (in which case they `/update-snapshots`) or genuine regressions. Previously the preview was a later step of a single job and got skipped on visual-test failure. `visual` and `preview` both consume the fixtures build artifact produced by `build`; visual failure no longer blocks preview deploy.
- **Visual regression tests migrated to the `quantecon-book-theme-fixtures` repo** (#390, #392) — replaces the old `lecture-python-programming` dependency (cloned + conda-built per run, ~3–5 min) with the curated [`quantecon-book-theme-fixtures`](https://github.com/QuantEcon/quantecon-book-theme-fixtures) repo (pip-built in ~30–60s, pinned to a fixed SHA so test input doesn't drift between PRs). Adds first-ever `<dl>` / glossary coverage. #392 landed the `update-snapshots.yml` half early so the `issue_comment`-triggered workflow on `main` stayed consistent with the new fixture paths.
- **Cleared all open Dependabot security alerts** (#385) — `npm audit fix` plus major bumps of two build-time `devDependencies` (`css-minimizer-webpack-plugin` 7→8, `sass`) to clear `serialize-javascript` advisories. Transitive dev/build-time only; no runtime or shipped theme code changed.
- Bump `actions/upload-pages-artifact` from 4 to 5 (#382)
- Bump `conda-incubator/setup-miniconda` from 3 to 4 (#383)
- Bump `codecov/codecov-action` from 6.0.0 to 6.0.1 (#386)
- Bump `actions/download-artifact` from 7 to 8 (#395)
- Bump `daun/playwright-report-summary` from 3 to 4 (#396)

## [0.20.3] - 2026-04-14

### Fixed
- **h5 headings appearing larger than h4** (#381) — `h5` had no dedicated CSS rule, so it inherited the browser default size and "PT Serif" (a visually larger serif font) while `h4` used the more compact "Source Sans Pro" at `1.2rem`. Added explicit `h5` styling (`1rem`, Source Sans Pro, weight 900) to restore the correct heading size hierarchy.

### CI
- Bump `actions/github-script` from 8 to 9 (#380)
- Bump `pypa/gh-action-pypi-publish` from 1.13.0 to 1.14.0 (#379)

## [0.20.2] - 2026-04-06

### Fixed
- **Emphasis color on "et al." in textual citations** (#378) — the v0.20.1 fix only targeted `<em>` inside `<a class="reference">` links. With `bibtex_reference_style: author_year`, sphinxcontrib-bibtex places `<em>et al.</em>` as a sibling of the link, not a child. Added `span:has(> a.reference) > em` selector to handle this HTML structure across all theme variants.

## [0.20.1] - 2026-04-06

### Fixed
- **Emphasis color applied to "et al." in citation links** (#366) — added `a.reference em` CSS overrides so `<em>` tags inside sphinxcontrib-bibtex citation reference links inherit color and font-weight from the parent anchor instead of the theme's emphasis styling. Applied across light, dark, and gruvbox color schemes.

### Changed
- **Relaxed `sphinxcontrib-bibtex` upper bound** (#366) — updated docs dependency from `<=2.5.0` to `<3`, allowing compatibility with the 2.6.x series (latest 2.6.5).

### CI
- Bump `codecov/codecov-action` from 5.5.2 to 6.0.0 (#377)
- Bump `actions/deploy-pages` from 4 to 5 (#376)

## [0.20.0] - 2026-03-23

### Added
- **Language switcher for multilingual site support** (#374) — a globe icon dropdown in the bottom toolbar that enables users to switch between translated versions of a lecture site. Only renders when 2+ languages are configured via `html_theme_options`. Includes keyboard navigation, click-outside-to-close, and dark mode support.
- **SEO hreflang tags** (#374) — automatically injects `<link rel="alternate" hreflang="...">` meta tags in `<head>` for all configured languages, improving search engine discovery of translated content.
- **Multilingual infrastructure documentation** (#374) — new developer guide at `docs/developer/infrastructure.md` covering three hosting options (GitHub Pages, subdomains, reverse proxy) for deploying translated lecture sites.

### Changed
- **Renamed `lecture-python-programming.myst` to `lecture-python-programming`** (#374) — updated all CI workflows, tox config, Playwright config, and documentation to reflect the renamed test repository.

## [0.19.0] - 2026-03-08

### Changed
- **`sticky_contents` now defaults to `True`** (#371) — the sticky right-hand table of contents with scroll spy is now enabled by default for all projects using the theme. To revert to the classic TOC, set `sticky_contents: False` in `html_theme_options`.
- **Increased CSS specificity for custom code highlighting** (#373) — replaced `:where()` wrappers with `html body:not(.use-pygments-style)` to ensure custom token colors are not overridden by pydata-sphinx-theme's Pygments rules when `data-theme` is set.

### Added
- **`data-theme` attribute on `<html>`** (#373) — sets the standard `data-theme="light"` or `"dark"` attribute used by pydata-sphinx-theme, Furo, and sphinx-book-theme, fixing compatibility with `myst-nb` 1.4.0+ which uses this attribute for dark mode detection. Resolves dark code cell backgrounds appearing on light-themed sites for users with OS dark mode.
- **`inline_literal_box` theme option** (#373) — new boolean option (default: `False`) that controls whether inline code literals (`code.literal`) display with pydata-sphinx-theme's background box and border styling. Set to `True` to re-enable boxes.
- **`--qe-literal-color` CSS variable** (#373) — inline code literal color integrated into the text color scheme system alongside emphasis, strong, and definition colors:
  - Seoul256: `#af5f5f` (muted rust) / `#d78787` (soft rose) for dark mode
  - Gruvbox: `#9d0006` (dark red) / `#fb4934` (bright red) for dark mode
  - None: inherits text color
  - Overridable via `--qe-literal-color` in custom CSS

### Fixed
- **Dark code cells with myst-nb 1.4+** (#373) — myst-nb 1.4.0 changed CSS dark mode detection to a space-toggle technique with `@media (prefers-color-scheme)` fallback; since the theme only used `body.dark-theme` class, myst-nb fell through to OS preference causing dark backgrounds on light sites. Fixed by setting `data-theme` attribute.

### CI
- Bump `actions/upload-pages-artifact` from 3 to 4 (#370)
- Bump `actions/upload-artifact` from 6 to 7 (#369)

## [0.18.0] - 2026-02-24

### Changed
- **Complete dark theme overhaul** (#365) — rewrote the dark theme for a modern, consistent, and readable experience
  - Replaced ad-hoc grays (`#222`/`#333`/`#444`) with a cohesive navy-charcoal palette (`#1a1a2e` background, `#252540` surfaces, `#d4d4e4` text, `#6cb6ff` links)
  - Images now use subtle opacity reduction instead of aggressive CSS inversion
- **CSS custom properties for dark theme** (#365) — all 16 palette colors declared as overridable `--qe-dark-*` custom properties; downstream projects can now customize colors without duplicating selectors

### Added
- **Dark mode syntax highlighting** (#365) — complete token colors for all ~40 Pygments syntax classes using a VS Code Dark+ inspired palette
- **FOUC prevention** (#365) — early inline script applies dark mode class before first paint, eliminating the flash of white on page load
- **Dark mode documentation** (#365) — new "Dark Mode" section in `configure.md` covering palette, syntax highlighting, admonitions, image handling, and CSS customization with full reference table of all overridable custom properties
- **Dark mode coverage for unstyled elements** (#365) — modals, admonitions (type-specific accents), homepage elements, collapse/toggle bars, tooltips, autodoc, footnotes, and non-QuantEcon project overrides

### Fixed
- **Double logo in dark theme** (#365) — when a dedicated dark logo is configured, both light and dark logos were shown; fixed `:only-child` selector to check the `<a>` wrapper instead of the `<img>`
- **Page header unreadable in dark mode** (#365) — title link, authors, "Last changed" button, and changelog dropdown used `#444` text on dark backgrounds
- **Unreadable table text in dark mode** (#365) — table rows used `#333` text on dark backgrounds
- **Indistinguishable links in dark mode** (#365) — all links were `#fff`, same as body text
- **Inline code light border in dark mode** (#365) — code spans retained light-theme borders
- **Sidebar search white in dark mode** (#365) — search input area remained white
- **Toolbar border in dark mode** (#365) — toolbar border remained light gray
- **Syntax highlighting gaps** (#365) — only 3 of ~40 token types had dark mode overrides
- **Stderr warnings in dark mode** (#365) — updated to use amber accents matching the new palette

## [0.17.1] - 2026-02-19

### Fixed
- **Horizontal scrollbar on sticky TOC** (#363) — added `overflow-x: hidden` to the sticky "On this page" sidebar to prevent an unwanted horizontal scrollbar when long section titles wrap
- **npm security vulnerabilities** (#364) — resolved 9 dependency vulnerabilities (5 high, 3 moderate, 1 low) via `npm audit fix`, updating webpack, node-forge, qs, lodash, cross-spawn, ajv, and nanoid

## [0.17.0] - 2026-02-19

### Breaking Changes
- **Removed individual color options** — the following `html_theme_options` have been removed:
  `emphasis_color`, `emphasis_color_dark`, `strong_color`, `strong_color_dark`, `definition_color`, `definition_color_dark`.
  These are replaced by the new `color_scheme` option (see Changed below). Projects using the old options should migrate to either the built-in `seoul256` scheme or a `custom_color_scheme.css` file.

### Added
- **Sticky table of contents with scroll highlighting** (#350, #133)
  - New `sticky_contents` option enables a fixed-position RHS TOC that tracks scroll position
  - Scroll spy highlights the currently visible section in the TOC
  - Auto-expand subsections show the active hierarchy (configurable via `contents_autoexpand`)
  - Copy section link: hover over any TOC entry to copy the full URL with anchor
  - Back to top button appears after scrolling down 300px
  - New `scrollspy.js` module with `requestAnimationFrame` throttling
  - Full documentation in `docs/configure.md`
- **CI: `/update-snapshots` command** (#362)
  - PR comment command to regenerate all Playwright visual baselines

### Changed
- **Text color scheme system** (#360) — replaces individual color options with scheme-based approach
  - New `color_scheme` theme option (`seoul256` default, `gruvbox`, `none` to disable)
  - Seoul256-inspired palette: dark teal (`#005f5f`) for emphasis, dark amber (`#875f00`) for strong (light mode); medium-light teal (`#5fafaf`) and light amber-gold (`#d7af5f`) for dark mode
  - Gruvbox palette: earthy aqua (`#427b58`) for emphasis, warm orange (`#af3a03`) for strong (light mode); light aqua (`#8ec07c`) and bright orange (`#fe8019`) for dark mode
  - Custom override via `custom_color_scheme.css` in project `_static/` (auto-detected)
  - New `_color-schemes.scss` module for built-in scheme definitions

### Fixed
- **Math equation visual test stability** (#361)
  - Regenerated stale snapshots for consistent cross-environment rendering
  - Increased tolerance with `maxDiffPixelRatio: 0.15` for MathJax font variance

## [0.16.0] - 2026-02-06

### Added
- **Customizable emphasis and bold text colors** (#355, #356)
  - Six new `html_theme_options`: `emphasis_color`, `emphasis_color_dark`, `strong_color`, `strong_color_dark`, `definition_color`, `definition_color_dark`
  - Allows per-site color customization of italic (`<em>`), bold (`<strong>`/`<b>`), and definition list (`<dt>`) elements
  - Supports light and dark mode independently
  - CSS custom properties (`--qe-emphasis-color`, `--qe-strong-color`, `--qe-definition-color`) with SCSS fallbacks
  - Server-side validation of color values to prevent CSS injection
  - Comprehensive documentation in `docs/configure.md` with examples

### Fixed
- **Math equation visual test stability** (#357)
  - Replaced fixed 1000ms timeout with `MathJax.startup.promise` for reliable math rendering detection
  - Captures paragraph container instead of tiny MathJax element to avoid dimension mismatches
- **Update-snapshots workflow** (#357)
  - Added `continue-on-error: true` to handle missing snapshot exit codes gracefully

### Changed
- **Dependency updates** (Dependabot)
  - Bump codecov/codecov-action from 5.5.1 to 5.5.2 (#351)
  - Bump actions/upload-artifact from 5 to 6 (#352)

## [0.15.1] - 2025-12-11

### Fixed
- **Notebook launch URLs with `path_to_docs`** (#345)
  - Fixed bug where `path_to_docs` prefix was incorrectly included in notebook URLs
  - When docs are in a subdirectory (e.g., `lectures/`) but notebooks are in a flat repo structure, launch buttons (Colab, JupyterHub, Binder) now generate correct URLs
  - Added comprehensive test coverage including backward compatibility tests
- **Visual regression test stability** (#350)
  - Fixed flaky MathJax visual regression test by using `maxDiffPixels` instead of `maxDiffPixelRatio`
  - Handles minor rendering variations across different environments

### Changed
- **Dependency updates** (Dependabot)
  - Bump actions/github-script from 7 to 8 (#348)
  - Bump actions/upload-artifact from 4 to 5 (#347)
  - Bump actions/setup-node from 4 to 6 (#346)

## [0.15.0] - 2025-12-08

### Changed
- **Major refactoring and modernization** (#335)
  - Updated Node.js from 16.13.2 (EOL) to 18.18.0 LTS
  - Modularized SCSS: Split 2038-line monolithic stylesheet into 11 focused modules
  - Modularized JavaScript: Organized 565 lines into 8 feature-specific modules
  - Updated npm dependencies: sass (1.94.2), sass-loader (16.0.6), css-loader (7.1.2), webpack (5.103.0), and more
  - Updated Python dependencies: Added version constraints for pyyaml, docutils, beautifulsoup4
  - Updated flake8 constraint from <3.8.0 to >=7.0.0
  - Removed unused `click` dependency

### Added
- Performance optimizations (#335)
  - Preconnect hints for CDN resources (unpkg.com, cdn.jsdelivr.net, fonts.googleapis.com)
  - Reduces connection time by 100-300ms per CDN
- Security improvements (#335)
  - Fixed 2 npm vulnerabilities (cross-spawn HIGH severity, nanoid MODERATE severity)
  - Added SRI (Subresource Integrity) hashes to all CDN-loaded scripts
- Testing improvements (#335)
  - New test infrastructure with conftest.py and shared fixtures
  - Added test_module_structure.py with 10 new tests (13→23 total tests)
  - Validates SCSS module structure, JavaScript module exports, layout template configuration
- Documentation improvements (#335)
  - Comprehensive CONTRIBUTING.md with development guide
  - New testing guide at docs/contributing/testing.md
  - AI-assisted development guide at .github/copilot-instructions.md
  - Added .editorconfig for consistent code formatting
  - Added .nvmrc for Node.js version pinning

### Fixed
- Deprecation warnings (#335)
  - Fixed deprecated `datetime.utcnow()` → `datetime.now(timezone.utc)`
  - Fixed deprecated `datetime.utcfromtimestamp()` → `datetime.fromtimestamp(..., tz=timezone.utc)`
  - All 19 deprecation warnings resolved
- Removed obsolete console polyfill for IE8/9 (#335)
  - Reduces JavaScript bundle size from 8.91 KiB to 8.73 KiB

## [0.14.0] - 2025-12-01

### Added
- Visual regression testing with Playwright (#339)
  - Automated screenshot comparison for theme styling
  - Tests for code blocks, dark mode, math equations, headers, sidebars
  - Desktop and mobile viewport coverage
  - CI integration with GitHub Actions
- New `/update-new-snapshots` PR comment command (#340)
  - Automatically generates baseline snapshots for new visual tests
  - Only creates missing snapshots (won't overwrite existing baselines)
  - Documents workflow in tests/visual/README.md

### Fixed
- Removed italic formatting from f-string interpolation tokens (#324, #329)
  - F-string placeholders like `{variable}` now render in consistent monospace
  - Improves code readability by matching terminal/REPL output style

## [0.13.2] - 2025-11-25

### Fixed
- Updated Jupyter Book links to avoid redirects (#337)
  - Footer "Powered by Jupyter Book" link now points directly to jupyterbook.org/v1/
  - Eliminates redirect warnings in lecture linkcheckers

## [0.13.1] - 2025-11-25

### Fixed
- Colab launch button now correctly generates URLs for flat notebook repositories (#336)
  - Added `nb_path_to_notebooks` configuration option to specify notebook path independently from `path_to_docs`
  - Defaults to empty string for flat repositories, fixing incorrect URL generation

## [0.13.0] - 2024-11-24

### Added
- Collapsible stderr warnings feature (#333)
  - Automatically detects and wraps stderr output in notebook cells with a collapsible interface
  - Displays a compact "⚠ Code warnings" button for cleaner presentation
  - Improves readability when code produces verbose warnings from upstream packages
  - Includes dark theme support and accessibility features (ARIA labels)
  - Works seamlessly with myst-nb's `merge_streams` configuration option

## [0.12.0] - 2025-11-23

### Added
- Git-based metadata integration for lecture pages (#328, #331)
  - Last modified timestamp displayed below authors
  - Interactive changelog dropdown showing last 10 commits (configurable)
  - Clickable commit hashes linking to GitHub commit pages
  - Full commit history link for each document
  - Configuration options: `last_modified_date_format` and `changelog_max_entries`

### Changed
- Improved lecture header layout (#328, #331)
  - Removed redundant title display from page headers
  - Increased lecture series heading font size by 44%
  - Increased author names font size by 20%
  - Repositioned metadata elements for better visual hierarchy

## [0.11.0] - 2025-11-20

### Added
- Color-based emphasis system for `<em>` and `<strong>` tags (#327)
  - `<em>` tags now render with distinctive color emphasis instead of italics
  - `<strong>` tags render with both color emphasis and bold weight
  - New SCSS color variables for consistent emphasis styling

### Changed
- Visual treatment of emphasized text now uses color rather than italics for improved readability

## [0.10.1] - 2024-XX-XX

### Fixed
- Customized toggle button text to display 'Show'/'Hide' instead of default text (#322)

## [0.10.0] - 2024-XX-XX

### Added
- Optional custom code style feature (#319)
  - Users can now choose between custom QuantEcon syntax highlighting styles or Pygments built-in themes
  - Configuration option `quantecon_book_theme_code_style` in `conf.py`

## [0.9.3] - 2024-XX-XX

### Fixed
- Collapse functionality bugs: CSS selectors, height parsing, and toggle bar creation (#300)

### Changed
- Increased page max-width to accommodate 80-character code lines (#309)

## [0.9.2] - 2024-XX-XX

### Fixed
- Reference error in index.js (#311)

### Changed
- Fixed coverage warnings in RTL functionality tests (#313)

## [0.9.1] - 2024-XX-XX

### Changed
- Updated Jupyter Book footer link to reduce redirects (#303)

## [0.9.0] - 2024-XX-XX

### Added
- Initial stable release with core theme features

[Unreleased]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.24.0...HEAD
[0.24.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.23.1...v0.24.0
[0.23.1]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.23.0...v0.23.1
[0.23.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.22.2...v0.23.0
[0.22.2]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.22.1...v0.22.2
[0.22.1]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.22.0...v0.22.1
[0.22.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.20.3...v0.21.0
[0.20.3]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.20.2...v0.20.3
[0.20.2]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.20.1...v0.20.2
[0.20.1]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.20.0...v0.20.1
[0.20.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.17.1...v0.18.0
[0.17.1]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.17.0...v0.17.1
[0.17.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.15.1...v0.16.0
[0.15.1]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.15.0...v0.15.1
[0.15.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.13.2...v0.14.0
[0.13.2]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.13.1...v0.13.2
[0.13.1]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.13.0...v0.13.1
[0.13.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.10.1...v0.11.0
[0.10.1]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.9.3...v0.10.0
[0.9.3]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.9.2...v0.9.3
[0.9.2]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/QuantEcon/quantecon-book-theme/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/QuantEcon/quantecon-book-theme/releases/tag/v0.9.0
