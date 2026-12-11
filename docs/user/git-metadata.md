# Git-Based Metadata

The theme automatically displays git-based metadata for each page, including the
last modified timestamp and an interactive changelog dropdown.

```{contents}
:local:
:depth: 2
```

## Requirements

1. Your documentation source files must be tracked in a git repository
2. A configured `repository_url` in your theme options

## Automatic Features

When available, the theme displays:

- **Last modified timestamp** — when the file was last changed in git
- **Changelog dropdown** — interactive button showing the last 10 commits affecting the file
- **Clickable commit hashes** — each links directly to the GitHub commit page
- **Full history link** — links to the complete commit history on GitHub
  (named after the repository when the page also has history from a
  snapshot; see "History from two repositories")

## Configuration

```python
html_theme_options = {
    ...
    "repository_url": "https://github.com/{your-org}/{your-repo}",
    "repository_branch": "main",  # default: "main"
    "path_to_docs": "docs",  # if docs are in a subfolder

    # Git metadata customization
    "last_modified_date_format": "%b %d, %Y",  # default: "%b %d, %Y"
    "changelog_max_entries": 10,  # default: 10
    ...
}
```

For Jupyter Book projects:

```yaml
sphinx:
  config:
    html_theme_options:
      repository_url: "https://github.com/{your-org}/{your-repo}"
      repository_branch: "main"
      path_to_docs: "docs"
      last_modified_date_format: "%b %d, %Y"
      changelog_max_entries: 10
```

## Date Format Options

The `last_modified_date_format` option accepts Python `strftime` format codes:

- `%b %d, %Y` → "Nov 22, 2025" (default)
- `%Y-%m-%d` → "2025-11-22"
- `%B %d, %Y` → "November 22, 2025"
- `%m/%d/%Y` → "11/22/2025"

See the [Python strftime documentation](https://docs.python.org/3/library/datetime.html#strftime-and-strptime-format-codes)
for all format codes.

## History from two repositories

A site whose pages have moved from another repository (a lecture series moving
into a shared repository, say) can show each page's history from both, for a
migration period: the build repository's commits for the page first, then the
earlier repository's, each linked to its own repository's commit page. "Last
changed" is the date of the first entry. Three options, all off by default:

| Option | Value | Effect |
|---|---|---|
| `history_since` | A commit in the build repository (a full SHA) | Lists only the page's commits after it, leaving out the copies made there before the move. With a snapshot, it applies only to the pages the snapshot has an entry for (see below). |
| `history_snapshot` | The path of a snapshot of the earlier repository's history (relative to the configuration directory, which for a Jupyter Book is the book's folder, unless absolute) | Adds the earlier repository's commits for the page, each linked to that repository, and a link to them in the changelog's header named after that repository ("earlier in lecture-dp"). The header's other link is then named after the build repository ("QuantEcon/lectures") rather than "full history". |
| `history_path_map` | A mapping from a page's source path (relative to the source directory, with its suffix) to a path from the build repository's top level | Follows the mapped path for a page the build copies into place, which has no history at its built path. The full-history link follows it too. |

```python
html_theme_options = {
    ...
    "repository_url": "https://github.com/QuantEcon/lectures",
    "history_since": "e925e58062c9dacea54d3ffca69a1213dd9bf16a",
    "history_snapshot": "../sync/history/dp.json",
    "history_path_map": {"intro.md": "sites/dp/intro.md"},
}
```

The snapshot is made once from a checkout of the earlier repository, at the
commit its history should stop at:

```bash
python -m quantecon_book_theme.history_snapshot snapshot \
  --repo path/to/lecture-dp --pin 7bc75d37c8acf2a014cd6bb99a937ce0f5e20e88 \
  --repository-url https://github.com/QuantEcon/lecture-dp \
  --paths 'lectures/*.md' --out sync/history/dp.json
```

It reads each matching file's history with `git log --follow` up to that
commit (so history from before a rename is kept), keys it by the file's path
at that commit, and keeps the newest 50 commits a file. `--paths` is a glob
matched against each path at that commit, and its `*` also matches `/`, so
`lectures/*.md` takes in files in folders under `lectures/` too. A file whose
history git cannot read stops the command, so a page's history is never left
out of the snapshot unnoticed. Each entry holds the
commit's hash, the author's name, the time and the subject; it holds no email
addresses, so it can be kept in a public repository. It also records the
earlier repository's URL, which the links use, and the commit it was read up
to. It refuses a shallow clone. The page is matched to the snapshot by its
path from the build repository's top level, which is the same path in the
earlier repository; a page renamed in the build repository after
`history_since` is matched by its name before the rename.

A page the snapshot has no entry for, one the earlier repository never had
(a page a site borrows from another series, say), keeps the build
repository's full history, as without `history_since` (for a page in
`history_path_map`, the mapped path's), so no page shows less than it would
without the options: `history_since` applies only to the pages the snapshot
has a non-empty entry for. The build names those pages once, in a line starting
`page history:`. It is information, not a warning, so a strict (`-W`) build
still passes; a snapshot made with the wrong `--paths` shows up there as a
long list.

The build repository still needs its history from `history_since` on, so a
shallow clone will not do. The earlier repository is needed only to make the
snapshot. The build warns, once, if `history_since` is not a commit in the
repository being built, if that repository is a shallow clone, if the snapshot
cannot be read (no page then has an entry, so each shows the build
repository's full history alone), or if
`changelog_max_entries` is more than the snapshot keeps; with `-W` the warning
fails the build. The warnings have the type `quantecon_book_theme.history`, so
`suppress_warnings` can silence them.

## Disabling

Git metadata features are automatically disabled if:
- The source file is not tracked in a git repository
- The `repository_url` is not configured
- The git commands fail or timeout

No additional configuration is needed.
