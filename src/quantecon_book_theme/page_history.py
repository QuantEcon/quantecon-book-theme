"""A page's history from two repositories, for a migration period.

A page's "Last changed" date and its changelog come from git. Usually that is
the repository being built. When a page has moved from another repository
(a lecture series moving into a monorepo, say), its earlier history stays
behind in the old one. This module joins the two:

- the build repository's commits for the page, optionally only those after a
  boundary commit (``history_since``), following a mapped path for a page the
  build copies into place (``history_path_map``). With a snapshot, the
  boundary applies only to a page the snapshot has an entry for: any other
  page keeps the build repository's full history, as without
  ``history_since``,
  and ``uncovered_pages`` names such pages for the build to report;
- then the earlier repository's commits for the page, read from a snapshot
  file made once from that repository at a fixed commit (``history_snapshot``),
  each linked to that repository.

With none of the three options set, the result is the build repository's
history for the page, as before.

The snapshot is JSON::

    {
      "version": 1,
      "repository_url": "https://github.com/OWNER/REPO",
      "pin": "<full commit SHA the history was read up to>",
      "max_entries": 50,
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


def git_history(
    repo_dir, path, *, since=None, until=None, max_entries=None, strict=False
):
    """The commits that touched ``path`` in the repository at ``repo_dir``.

    Newest first, following renames. ``since``: only commits not reachable
    from this one (the boundary itself excluded). ``until``: read from this
    commit rather than ``HEAD``. Returns [] if git fails or the path has no
    history; with ``strict``, a failure raises instead.
    """
    if _git(["rev-parse", "--git-dir"], repo_dir) is None:
        if strict:
            raise ValueError(f"{repo_dir} is not a git repository")
        return []
    tip = until or "HEAD"
    revision = f"{since}..{tip}" if since else tip
    args = ["log", f"--format={_FORMAT}", "--follow"]
    if max_entries:
        args.append(f"-{int(max_entries)}")
    args += [revision, "--", str(path)]
    output = _git(args, repo_dir)
    if output is None and strict:
        raise ValueError(f"git log failed or timed out for {path} in {repo_dir}")
    return _parse_log(output)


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
    url = (
        f"{repository_url.rstrip('/')}/commit/{entry['hash']}"
        if repository_url
        else None
    )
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
    snapshot=None,
    max_entries=10,
):
    """A page's history, newest first, for the page header.

    ``source_file`` is the page's source path relative to ``source_dir``. The
    build repository is the git repository ``source_dir`` is in.
    ``path_map`` maps a page's source path (relative to ``source_dir``, with
    its suffix) to the path git should follow, relative to the repository's
    top level. ``snapshot`` is the path of an earlier repository's snapshot
    file. With both ``since`` and ``snapshot``, the boundary applies only to a
    page the snapshot has an entry for; any other page keeps the build
    repository's full history.

    Returns ``{"entries": [...], "last_modified": datetime | None,
    "legacy": {"repository_url", "pin", "path"} | None}``. Each entry has
    ``hash`` (short), ``full_hash``, ``author``, ``date``, ``message``,
    ``url`` and ``origin`` (``"build"`` or ``"legacy"``). "Last changed" is
    the first entry's date, so the header and the list agree.
    """
    source_file = str(source_file).replace("\\", "/")
    source_dir = Path(source_dir)
    mapped = (path_map or {}).get(source_file)

    data = None
    if snapshot:
        try:
            data = load_snapshot(snapshot)
        except (OSError, ValueError):
            # check_settings reports it once for the build. No page has an
            # entry, so each shows the build repository's full history alone.
            data = {}
    paths = (data or {}).get("paths", {})

    build = []
    key = None
    toplevel = _git(["rev-parse", "--show-toplevel"], source_dir)
    if toplevel is not None:
        top = Path(toplevel.strip())
        built_path = _built_path(top, source_dir, source_file)
        repo_path = mapped or built_path
        if repo_path is not None:
            build = git_history(top, repo_path, since=since, max_entries=max_entries)
            if data is not None:
                key = _snapshot_key(paths, top, repo_path, built_path, since, mapped)
                if since and key is None:
                    # The boundary applies only to a page the snapshot covers.
                    # Any other page (one the earlier repository never had)
                    # keeps the build repository's full history, as with the
                    # options off, so it shows no less than without them.
                    build = git_history(top, repo_path, max_entries=max_entries)

    old = paths.get(key, []) if key else []
    legacy_info = None
    if old:
        legacy_info = {
            "repository_url": data.get("repository_url"),
            "pin": data.get("pin"),
            "path": key,
        }

    entries = [_with_display(e, repository_url, "build") for e in build]
    if legacy_info:
        entries += [
            _with_display(e, legacy_info["repository_url"], "legacy") for e in old
        ]
    entries = entries[: max(int(max_entries), 0)]
    last_modified = entries[0]["date"] if entries else None
    return {"entries": entries, "last_modified": last_modified, "legacy": legacy_info}


def _built_path(top, source_dir, source_file):
    """The page's path from the repository's top level, or None if the source
    is outside it."""
    try:
        return (
            (Path(source_dir) / source_file)
            .resolve()
            .relative_to(top.resolve())
            .as_posix()
        )
    except ValueError:
        return None


def _snapshot_key(paths, top, repo_path, built_path, since, mapped):
    """The snapshot key for a page, or None if the snapshot has no entry for
    it (an empty entry counts as none). The snapshot is keyed by the page's
    path in the earlier repository. That is the path the page is built from
    (a site's own pages are copied into place under the same name), or, for a
    page renamed after the boundary, its name before the rename."""
    earliest_path = None
    if since and not mapped:
        earliest_path = _path_at_start(top, repo_path, since)
    return next(
        (k for k in (earliest_path, built_path) if k and paths.get(k)),
        None,
    )


def uncovered_pages(source_dir, source_files, *, since, snapshot, path_map=None):
    """The pages of ``source_files`` (paths relative to ``source_dir``) that
    the snapshot has no entry for. With ``history_since`` set, each keeps the
    build repository's full history. [] if the snapshot cannot be read
    (check_settings reports that) or the source is not in a git repository.
    """
    try:
        paths = load_snapshot(snapshot).get("paths", {})
    except (OSError, ValueError):
        return []
    source_dir = Path(source_dir)
    toplevel = _git(["rev-parse", "--show-toplevel"], source_dir)
    if toplevel is None:
        return []
    top = Path(toplevel.strip())
    uncovered = []
    for source_file in source_files:
        source_file = str(source_file).replace("\\", "/")
        mapped = (path_map or {}).get(source_file)
        built_path = _built_path(top, source_dir, source_file)
        repo_path = mapped or built_path
        if repo_path is None:
            continue
        if _snapshot_key(paths, top, repo_path, built_path, since, mapped) is None:
            uncovered.append(source_file)
    return uncovered


def _path_at_start(top, repo_path, since):
    """The page's path at the start of ``since..HEAD``: the old name if its
    oldest commit in the range renamed it, else the name it has there.

    ``-z`` keeps non-ASCII names as they are: without it git quotes them
    (core.quotePath), and the quoted form would match no snapshot key.
    """
    out = _git(
        [
            "log",
            "--follow",
            "--name-status",
            "-z",
            "--format=%x1e",
            f"{since}..HEAD",
            "--",
            str(repo_path),
        ],
        top,
    )
    if not out:
        return None
    # Each commit's record is "\x1e", then its status and path(s), each
    # ending in NUL: "R100\0old\0new\0" for a rename, "M\0path\0" otherwise.
    records = [r for r in out.split("\x1e") if r.strip("\0\n")]
    if not records:
        return None
    fields = [f.strip("\n") for f in records[-1].split("\0") if f.strip("\n")]
    if not fields:
        return None
    if fields[0][:1] in ("R", "C") and len(fields) >= 3:
        return fields[1]
    return fields[-1]


def check_settings(source_dir, *, since=None, snapshot=None, max_entries=10):
    """Problems with the history settings, as messages, for a build to warn
    about once: a boundary that does not resolve, a shallow clone (whose
    history is incomplete), a snapshot that cannot be read, and a changelog
    longer than the snapshot keeps."""
    problems = []
    if since:
        if (
            _git(
                ["rev-parse", "--verify", "--quiet", f"{since}^{{commit}}"], source_dir
            )
            is None
        ):
            problems.append(
                f"history_since {since!r} is not a commit in the repository being "
                "built (a shallow clone, or a commit from another repository?); "
                "the build repository's history is left out"
                + (" of the pages the snapshot covers" if snapshot else "")
            )
    if since or snapshot:
        shallow = _git(["rev-parse", "--is-shallow-repository"], source_dir)
        if shallow is not None and shallow.strip() == "true":
            problems.append(
                "the repository being built is a shallow clone, so page history "
                "is incomplete; fetch its full history"
            )
    if snapshot:
        try:
            data = load_snapshot(snapshot)
        except (OSError, ValueError) as error:
            problems.append(f"history_snapshot cannot be read: {error}")
        else:
            kept = data.get("max_entries")
            if kept and int(max_entries) > int(kept):
                problems.append(
                    f"changelog_max_entries is {max_entries}, but the snapshot keeps "
                    f"only {kept} commits a page"
                )
    return problems


def make_snapshot(
    repo_dir, pin, repository_url, patterns, max_entries=SNAPSHOT_MAX_ENTRIES
):
    """Read each matching path's history at ``pin`` into a snapshot dict."""
    shallow = _git(["rev-parse", "--is-shallow-repository"], repo_dir)
    if shallow is not None and shallow.strip() == "true":
        raise ValueError(f"{repo_dir} is a shallow clone, so its history is incomplete")
    # -z: non-ASCII names as they are, not quoted (core.quotePath).
    listing = _git(["ls-tree", "-r", "-z", "--name-only", pin], repo_dir)
    if listing is None:
        raise ValueError(f"cannot list the files at {pin} in {repo_dir}")
    full_pin = (_git(["rev-parse", f"{pin}^{{commit}}"], repo_dir) or "").strip()
    paths = {}
    for path in filter(None, listing.split("\0")):
        if not any(fnmatch.fnmatchcase(path, p) for p in patterns):
            continue
        history = git_history(
            repo_dir, path, until=full_pin, max_entries=max_entries, strict=True
        )
        if history:
            paths[path] = history
    return {
        "version": SNAPSHOT_VERSION,
        "repository_url": repository_url.rstrip("/"),
        "pin": full_pin,
        "max_entries": int(max_entries),
        "paths": dict(sorted(paths.items())),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m quantecon_book_theme.history_snapshot",
        description="Write a page-history snapshot of a repository at a commit.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot", help="write a snapshot file")
    snap.add_argument(
        "--repo", required=True, help="a checkout of the earlier repository"
    )
    snap.add_argument("--pin", required=True, help="the commit to read history up to")
    snap.add_argument(
        "--repository-url", required=True, help="its GitHub URL, for links"
    )
    snap.add_argument(
        "--paths",
        action="append",
        required=True,
        help="glob of paths to include, e.g. 'lectures/*.md' (repeatable)",
    )
    snap.add_argument("--max-entries", type=int, default=SNAPSHOT_MAX_ENTRIES)
    snap.add_argument("--out", required=True, help="the JSON file to write")
    args = parser.parse_args(argv)
    data = make_snapshot(
        args.repo, args.pin, args.repository_url, args.paths, args.max_entries
    )
    Path(args.out).write_text(
        json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"{args.out}: {len(data['paths'])} paths at {data['pin'][:7]}", file=sys.stderr
    )
    return 0
