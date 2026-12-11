"""A page's history from two repositories, for a migration period.

A page's "Last changed" date and its changelog come from git. Usually that is
the repository being built. When a page has moved from another repository
(a lecture series moving into a monorepo, say), its earlier history stays
behind in the old one. This module joins the two:

- the build repository's commits for the page, optionally only those after a
  boundary commit (``history_since``), following a mapped path for a page the
  build copies into place (``history_path_map``);
- then the earlier repository's commits for the page, read from a snapshot
  file made once from that repository at a fixed commit (``history_legacy``),
  each linked to that repository.

With none of the three options set, the result is the build repository's
history for the page, as before.

The snapshot is JSON::

    {
      "version": 1,
      "repository_url": "https://github.com/OWNER/REPO",
      "pin": "<full commit SHA the history was read up to>",
      "paths": {
        "lectures/intro.md": [
          {"hash": "<full SHA>", "author": "<author name>",
           "timestamp": <seconds since the epoch, UTC>, "subject": "..."},
          ...
        ]
      }
    }

Entries are newest first. It holds no email addresses. ``python -m
quantecon_book_theme.history_snapshot snapshot`` writes one; see ``main``.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

SNAPSHOT_VERSION = 1
# Entries kept for each path in a snapshot. The changelog shows at most
# `changelog_max_entries` (default 10) in all, so this leaves room.
SNAPSHOT_MAX_ENTRIES = 50
# A field separator that does not occur in names or subjects.
_SEP = "\x1f"
_FORMAT = _SEP.join(["%H", "%an", "%ct", "%s"])
_TIMEOUT = 30


def _git(args, cwd):
    """Run git; return its stdout, or None if it fails or is missing."""
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=_TIMEOUT,
        )
    except (subprocess.SubprocessError, FileNotFoundError, OSError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout


def _parse_log(output):
    entries = []
    for line in (output or "").splitlines():
        parts = line.split(_SEP, 3)
        if len(parts) != 4:
            continue
        full_hash, author, timestamp, subject = parts
        try:
            ts = int(timestamp)
        except ValueError:
            continue
        entries.append(
            {"hash": full_hash, "author": author, "timestamp": ts, "subject": subject}
        )
    return entries


def git_history(repo_dir, path, *, since=None, until=None, max_entries=None):
    """The commits that touched ``path`` in the repository at ``repo_dir``.

    Newest first, following renames. ``since``: only commits not reachable
    from this one (the boundary itself excluded). ``until``: read from this
    commit rather than ``HEAD``. Returns [] if git fails or the path has no
    history.
    """
    if _git(["rev-parse", "--git-dir"], repo_dir) is None:
        return []
    tip = until or "HEAD"
    revision = f"{since}..{tip}" if since else tip
    args = ["log", f"--format={_FORMAT}", "--follow"]
    if max_entries:
        args.append(f"-{int(max_entries)}")
    args += [revision, "--", str(path)]
    return _parse_log(_git(args, repo_dir))


@lru_cache(maxsize=16)
def _load_snapshot(path, mtime_ns):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("version") != SNAPSHOT_VERSION:
        raise ValueError(
            f"{path}: snapshot version {data.get('version')!r}, "
            f"expected {SNAPSHOT_VERSION}"
        )
    return data


def load_snapshot(path):
    """The snapshot at ``path``, read once per build."""
    p = Path(path)
    return _load_snapshot(str(p), p.stat().st_mtime_ns)


def _with_display(entry, repository_url, origin):
    when = datetime.fromtimestamp(entry["timestamp"], tz=timezone.utc)
    url = f"{repository_url.rstrip('/')}/commit/{entry['hash']}" if repository_url else None
    return {
        "hash": entry["hash"][:7],
        "full_hash": entry["hash"],
        "author": entry["author"],
        "date": when,
        "message": entry["subject"],
        "url": url,
        "origin": origin,
    }


def page_history(
    source_file,
    source_dir,
    *,
    repository_url=None,
    since=None,
    path_map=None,
    legacy=None,
    legacy_base=None,
    max_entries=10,
):
    """A page's history, newest first, for the page header.

    ``source_file`` is the page's source path relative to ``source_dir``. The
    build repository is the git repository ``source_dir`` is in. ``path_map``
    maps a page's source path (relative to ``source_dir``) to the path git
    should follow, relative to the repository's top level. ``legacy`` is
    ``{"repository_url": ..., "snapshot": <path>}``; a relative snapshot path
    is taken from ``legacy_base`` (the directory of conf.py).

    Returns ``{"entries": [...], "last_modified": datetime | None,
    "legacy": {"repository_url", "pin", "path"} | None}``. Each entry has
    ``hash`` (short), ``full_hash``, ``author``, ``date``, ``message``,
    ``url`` and ``origin`` (``"build"`` or ``"legacy"``).
    """
    source_file = str(source_file).replace("\\", "/")
    source_dir = Path(source_dir)
    mapped = (path_map or {}).get(source_file)

    build = []
    toplevel = _git(["rev-parse", "--show-toplevel"], source_dir)
    if toplevel is not None:
        top = Path(toplevel.strip())
        if mapped:
            repo_path = mapped
        else:
            try:
                repo_path = (source_dir / source_file).resolve().relative_to(top.resolve())
            except ValueError:
                repo_path = None
        if repo_path is not None:
            build = git_history(top, repo_path, since=since, max_entries=max_entries)

    old = []
    legacy_info = None
    if legacy and legacy.get("snapshot"):
        snapshot_path = Path(legacy["snapshot"])
        if not snapshot_path.is_absolute() and legacy_base is not None:
            snapshot_path = Path(legacy_base) / snapshot_path
        data = load_snapshot(snapshot_path)
        legacy_url = legacy.get("repository_url") or data.get("repository_url")
        # The snapshot is keyed by the page's path in the earlier repository,
        # which is the path the page is built from: the build copies a
        # site's own pages into place under the same name.
        key = _legacy_key(source_file, source_dir, toplevel, data)
        old = data["paths"].get(key, []) if key else []
        if old:
            legacy_info = {
                "repository_url": legacy_url,
                "pin": data.get("pin"),
                "path": key,
            }

    entries = [_with_display(e, repository_url, "build") for e in build]
    if legacy_info:
        entries += [
            _with_display(e, legacy_info["repository_url"], "legacy") for e in old
        ]
    entries = entries[: max(int(max_entries), 0)]
    newest = [e["timestamp"] for e in build[:1]] + [e["timestamp"] for e in old[:1]]
    last_modified = (
        datetime.fromtimestamp(max(newest), tz=timezone.utc) if newest else None
    )
    return {"entries": entries, "last_modified": last_modified, "legacy": legacy_info}


def _legacy_key(source_file, source_dir, toplevel, data):
    """The snapshot key for a page: its path relative to the build repository's
    top level, which is the same path in the earlier repository."""
    paths = data.get("paths", {})
    if toplevel is not None:
        top = Path(toplevel.strip()).resolve()
        try:
            rel = (Path(source_dir) / source_file).resolve().relative_to(top).as_posix()
        except ValueError:
            rel = None
        if rel in paths:
            return rel
    return source_file if source_file in paths else None


def make_snapshot(repo_dir, pin, repository_url, patterns, max_entries=SNAPSHOT_MAX_ENTRIES):
    """Read each matching path's history at ``pin`` into a snapshot dict."""
    listing = _git(["ls-tree", "-r", "--name-only", pin], repo_dir)
    if listing is None:
        raise ValueError(f"cannot list the files at {pin} in {repo_dir}")
    full_pin = (_git(["rev-parse", f"{pin}^{{commit}}"], repo_dir) or "").strip()
    paths = {}
    for path in listing.splitlines():
        if not any(fnmatch.fnmatchcase(path, p) for p in patterns):
            continue
        history = git_history(repo_dir, path, until=full_pin, max_entries=max_entries)
        if history:
            paths[path] = history
    return {
        "version": SNAPSHOT_VERSION,
        "repository_url": repository_url.rstrip("/"),
        "pin": full_pin,
        "paths": dict(sorted(paths.items())),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m quantecon_book_theme.history_snapshot",
        description="Write a page-history snapshot of a repository at a commit.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot", help="write a snapshot file")
    snap.add_argument("--repo", required=True, help="a checkout of the earlier repository")
    snap.add_argument("--pin", required=True, help="the commit to read history up to")
    snap.add_argument("--repository-url", required=True, help="its GitHub URL, for links")
    snap.add_argument(
        "--paths",
        action="append",
        required=True,
        help="glob of paths to include, e.g. 'lectures/*.md' (repeatable)",
    )
    snap.add_argument("--max-entries", type=int, default=SNAPSHOT_MAX_ENTRIES)
    snap.add_argument("--out", required=True, help="the JSON file to write")
    args = parser.parse_args(argv)
    data = make_snapshot(args.repo, args.pin, args.repository_url, args.paths, args.max_entries)
    Path(args.out).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{args.out}: {len(data['paths'])} paths at {data['pin'][:7]}", file=sys.stderr)
    return 0

