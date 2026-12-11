"""A page's history from two repositories (quantecon_book_theme.page_history).

Each test builds small git repositories in a temporary directory: a series
repository (the earlier home of a lecture) and a monorepo it moved into, with
a boundary commit, and checks what the page header would show.
"""

import json
import os
import subprocess

import pytest

from quantecon_book_theme.page_history import (
    check_settings,
    git_history,
    load_snapshot,
    main,
    make_snapshot,
    page_history,
    uncovered_pages,
)

ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}


def git(repo, *args, when=None, author="Ann Author", email="ann@example.org"):
    env = {
        **ENV,
        "GIT_AUTHOR_NAME": author,
        "GIT_AUTHOR_EMAIL": email,
        "GIT_COMMITTER_NAME": author,
        "GIT_COMMITTER_EMAIL": email,
    }
    if when is not None:
        stamp = f"{when} +0000"
        env["GIT_AUTHOR_DATE"] = stamp
        env["GIT_COMMITTER_DATE"] = stamp
    out = subprocess.run(
        ["git", *args], cwd=repo, env=env, check=True, capture_output=True, text=True
    )
    return out.stdout.strip()


def commit(repo, path, text, message, when, **kw):
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message, when=when, **kw)
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def series(tmp_path):
    """A series repository: a lecture renamed once, then edited, then a
    commit after the pin (a relayed copy) that must not show."""
    repo = tmp_path / "series"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    commit(repo, "lectures/old_name.md", "# A\n\none\n", "first draft", 1_600_000_000)
    git(repo, "mv", "lectures/old_name.md", "lectures/intro.md")
    git(repo, "commit", "-q", "-m", "rename", when=1_600_000_100)
    commit(
        repo,
        "lectures/intro.md",
        "# A\n\none\ntwo\n",
        "series edit",
        1_600_000_200,
        author="Bo Builder",
        email="bo@example.org",
    )
    pin = git(repo, "rev-parse", "HEAD")
    commit(
        repo,
        "lectures/intro.md",
        "# A\n\none\ntwo\nthree\n",
        "relayed copy of a monorepo commit",
        1_700_000_900,
    )
    return repo, pin


@pytest.fixture
def monorepo(tmp_path):
    """A monorepo: a promotion copy before the boundary (hidden), the
    boundary, then a native edit; and a site page under sites/."""
    repo = tmp_path / "mono"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    commit(
        repo,
        "lectures/intro.md",
        "# A\n\none\ntwo\n",
        "promote: refresh",
        1_650_000_000,
    )
    commit(repo, "sites/prog/home.md", "# Home\n", "site home page", 1_650_000_100)
    boundary = commit(
        repo, "sync/manifest.yml", "cutover: x\n", "switch", 1_660_000_000
    )
    commit(
        repo,
        "lectures/intro.md",
        "# A\n\none\ntwo\nfour\n",
        "monorepo edit",
        1_670_000_000,
    )
    return repo, boundary


def test_git_history_follows_renames_and_stops_at_pin(series):
    repo, pin = series
    history = git_history(repo, "lectures/intro.md", until=pin)
    assert [e["subject"] for e in history] == ["series edit", "rename", "first draft"]
    assert history[0]["author"] == "Bo Builder"


def test_git_history_since_excludes_the_boundary_and_before(monorepo):
    repo, boundary = monorepo
    history = git_history(repo, "lectures/intro.md", since=boundary)
    assert [e["subject"] for e in history] == ["monorepo edit"]


def test_snapshot_holds_history_to_the_pin_without_emails(series, tmp_path):
    repo, pin = series
    data = make_snapshot(repo, pin, "https://github.com/O/series/", ["lectures/*.md"])
    assert data["pin"] == pin
    assert data["repository_url"] == "https://github.com/O/series"
    assert list(data["paths"]) == ["lectures/intro.md"]
    entries = data["paths"]["lectures/intro.md"]
    assert [e["subject"] for e in entries] == ["series edit", "rename", "first draft"]
    assert set(entries[0]) == {"hash", "author", "timestamp", "subject"}
    assert data["max_entries"] == 50
    assert "example.org" not in json.dumps(data)


def test_snapshot_command_writes_the_file(series, tmp_path):
    repo, pin = series
    out = tmp_path / "series.json"
    assert (
        main(
            [
                "snapshot",
                "--repo",
                str(repo),
                "--pin",
                pin,
                "--repository-url",
                "https://github.com/O/series",
                "--paths",
                "lectures/*.md",
                "--out",
                str(out),
            ]
        )
        == 0
    )
    assert (
        load_snapshot(out)["paths"]["lectures/intro.md"][0]["subject"] == "series edit"
    )


def snapshot_file(series, tmp_path):
    repo, pin = series
    path = tmp_path / "series.json"
    path.write_text(
        json.dumps(
            make_snapshot(repo, pin, "https://github.com/O/series", ["lectures/*.md"])
        )
    )
    return path


def test_page_shows_new_history_then_old_each_change_once(series, monorepo, tmp_path):
    mono, boundary = monorepo
    snap = snapshot_file(series, tmp_path)
    result = page_history(
        "intro.md",
        mono / "lectures",
        repository_url="https://github.com/O/mono",
        since=boundary,
        snapshot=snap,
    )
    messages = [e["message"] for e in result["entries"]]
    # The promotion copy before the boundary and the relayed copy after the
    # pin are both left out.
    assert messages == ["monorepo edit", "series edit", "rename", "first draft"]
    assert [e["origin"] for e in result["entries"]] == ["build"] + ["legacy"] * 3
    assert result["entries"][0]["url"].startswith("https://github.com/O/mono/commit/")
    assert result["entries"][1]["url"].startswith("https://github.com/O/series/commit/")
    assert result["last_modified"].timestamp() == 1_670_000_000
    assert result["legacy"]["path"] == "lectures/intro.md"
    assert result["legacy"]["pin"] == series[1]


def test_page_with_only_old_history_dates_from_the_snapshot(series, monorepo, tmp_path):
    mono, _ = monorepo
    snap = snapshot_file(series, tmp_path)
    # A boundary at the tip: nothing in the monorepo after it.
    tip = git(mono, "rev-parse", "HEAD")
    result = page_history(
        "intro.md",
        mono / "lectures",
        since=tip,
        snapshot=snap,
    )
    assert [e["origin"] for e in result["entries"]] == ["legacy"] * 3
    assert result["last_modified"].timestamp() == 1_600_000_200
    assert result["entries"][0]["url"].startswith("https://github.com/O/series/commit/")


def test_the_cap_applies_to_the_combined_list(series, monorepo, tmp_path):
    mono, boundary = monorepo
    snap = snapshot_file(series, tmp_path)
    result = page_history(
        "intro.md", mono / "lectures", since=boundary, snapshot=snap, max_entries=2
    )
    assert [e["message"] for e in result["entries"]] == ["monorepo edit", "series edit"]


def test_a_site_page_follows_its_mapped_path(monorepo):
    mono, _ = monorepo
    # The build copies sites/prog/home.md to lectures/home.md, untracked.
    (mono / "lectures" / "home.md").write_text("# Home\n")
    unmapped = page_history("home.md", mono / "lectures")
    assert unmapped["entries"] == []
    mapped = page_history(
        "home.md", mono / "lectures", path_map={"home.md": "sites/prog/home.md"}
    )
    assert [e["message"] for e in mapped["entries"]] == ["site home page"]


def test_a_page_in_neither_shows_nothing(series, monorepo, tmp_path):
    mono, boundary = monorepo
    snap = snapshot_file(series, tmp_path)
    (mono / "lectures" / "new.md").write_text("# New\n")
    result = page_history("new.md", mono / "lectures", since=boundary, snapshot=snap)
    assert result == {"entries": [], "last_modified": None, "legacy": None}


def test_outside_a_repository_shows_nothing(tmp_path):
    (tmp_path / "page.md").write_text("# P\n")
    assert page_history("page.md", tmp_path)["entries"] == []


def test_a_snapshot_of_another_version_is_refused(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"version": 99, "paths": {}}))
    with pytest.raises(ValueError, match="snapshot version"):
        load_snapshot(bad)


def test_a_page_renamed_after_the_boundary_finds_its_old_history(
    series, monorepo, tmp_path
):
    mono, boundary = monorepo
    snap = snapshot_file(series, tmp_path)
    git(mono, "mv", "lectures/intro.md", "lectures/welcome.md")
    git(mono, "commit", "-q", "-m", "rename in the monorepo", when=1_680_000_000)
    result = page_history(
        "welcome.md", mono / "lectures", since=boundary, snapshot=snap
    )
    assert [e["message"] for e in result["entries"]] == [
        "rename in the monorepo",
        "monorepo edit",
        "series edit",
        "rename",
        "first draft",
    ]
    assert result["legacy"]["path"] == "lectures/intro.md"


def test_last_changed_is_the_first_entry(series, monorepo, tmp_path):
    mono, boundary = monorepo
    snap = snapshot_file(series, tmp_path)
    result = page_history("intro.md", mono / "lectures", since=boundary, snapshot=snap)
    assert result["last_modified"] == result["entries"][0]["date"]


def test_settings_that_would_hide_history_are_reported(series, monorepo, tmp_path):
    mono, boundary = monorepo
    snap = snapshot_file(series, tmp_path)
    assert check_settings(mono / "lectures", since=boundary, snapshot=snap) == []
    problems = check_settings(mono / "lectures", since="0" * 40)
    assert any("history_since" in p for p in problems)
    assert not any("snapshot covers" in p for p in problems)
    problems = check_settings(mono / "lectures", since="0" * 40, snapshot=snap)
    assert any("left out of the pages the snapshot covers" in p for p in problems)
    problems = check_settings(mono / "lectures", snapshot=tmp_path / "missing.json")
    assert any("cannot be read" in p for p in problems)
    problems = check_settings(mono / "lectures", snapshot=snap, max_entries=80)
    assert any("keeps only 50" in p for p in problems)


def test_a_shallow_clone_is_reported_and_refused(series, monorepo, tmp_path):
    mono, boundary = monorepo
    shallow = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", f"file://{mono}", str(shallow)],
        check=True,
        env=ENV,
    )
    problems = check_settings(shallow / "lectures", since="HEAD")
    assert any("shallow clone" in p for p in problems)
    with pytest.raises(ValueError, match="shallow"):
        make_snapshot(shallow, "HEAD", "https://github.com/O/mono", ["lectures/*.md"])


def test_theme_conf_declares_every_option_the_theme_reads():
    """A strict build (sphinx -W) fails on an option theme.conf does not declare."""
    import re
    from pathlib import Path

    src = Path(__file__).parent.parent / "src" / "quantecon_book_theme"
    code = (src / "__init__.py").read_text() + (src / "launch.py").read_text()
    read = set(re.findall(r'config_theme\.get\(\s*"([a-z_]+)"', code))
    conf = (src / "theme" / "quantecon_book_theme" / "theme.conf").read_text()
    declared = set(re.findall(r"^([a-z_]+)\s*=", conf, re.M))
    assert read - declared == set()


@pytest.mark.parametrize(
    "options, expected",
    [
        # theme.conf's defaults, as Sphinx passes them: strings.
        ({"history_since": "", "history_path_map": ""}, (None, {})),
        ({"history_since": " ", "history_path_map": "{}"}, (None, {})),
        ({}, (None, {})),
        # A site's own values.
        (
            {"history_since": "abc123", "history_path_map": {"intro.md": "s/intro.md"}},
            ("abc123", {"intro.md": "s/intro.md"}),
        ),
        ({"history_path_map": '{"a.md": "b.md"}'}, (None, {"a.md": "b.md"})),
    ],
)
def test_history_options_are_off_unless_set(options, expected):
    from quantecon_book_theme import _history_options

    assert _history_options(options) == expected


def test_a_history_path_map_that_is_not_a_mapping_is_refused():
    from quantecon_book_theme import _history_options

    with pytest.raises(ValueError, match="history_path_map"):
        _history_options({"history_path_map": ["intro.md"]})


def test_a_strict_build_shows_both_histories(series, tmp_path):
    """The whole path, in a real `sphinx-build -W`: a site built from a
    monorepo shows a page's commits after the boundary, then the series'
    from the snapshot, each linked to its repository; a copied site page
    follows its mapped path. Commits before the boundary are hidden for a
    page the snapshot covers; a page it doesn't cover (page2, a site page the
    series never had) keeps its full history, and the build names it once,
    without failing -W."""
    import shutil
    from pathlib import Path

    from bs4 import BeautifulSoup

    base = Path(__file__).parent / "sites" / "base"
    mono = tmp_path / "mono"
    book = mono / "lectures"
    shutil.copytree(base, book, ignore=shutil.ignore_patterns("_build"))
    git(mono, "init", "-q", "-b", "main")
    git(mono, "add", "-A")
    git(mono, "commit", "-q", "-m", "promote: refresh", when=1_650_000_000)
    commit(mono, "sites/prog/page2.md", "# Page 2\n", "site page", 1_650_000_050)
    boundary = commit(
        mono, "sync/manifest.yml", "cutover: x\n", "switch", 1_660_000_000
    )
    page1 = (book / "page1.md").read_text()
    commit(
        mono, "lectures/page1.md", page1 + "\nMore.\n", "monorepo edit", 1_670_000_000
    )
    commit(
        mono, "sites/prog/page2.md", "# Page 2\n\nNew.\n", "site edit", 1_670_000_100
    )

    # The series had page1.md at the same path.
    repo, _ = series
    shutil.copy(book / "page1.md", repo / "lectures" / "page1.md")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "series page1", when=1_600_000_300)
    pin = git(repo, "rev-parse", "HEAD")
    snap = tmp_path / "series.json"
    snap.write_text(
        json.dumps(
            make_snapshot(repo, pin, "https://github.com/O/series", ["lectures/*.md"])
        )
    )

    options = {
        "repository_url": "https://github.com/O/mono",
        "path_to_docs": "lectures",
        "history_since": boundary,
        "history_snapshot": str(snap),
        "history_path_map": {"page2.md": "sites/prog/page2.md"},
    }
    conf = book / "conf.py"
    conf.write_text(
        conf.read_text() + "\nhtml_theme_options.update(" + repr(options) + ")\n"
    )
    build = subprocess.run(
        ["sphinx-build", ".", "_build/html", "-a", "-W"],
        cwd=book,
        check=True,
        capture_output=True,
        text=True,
        env=ENV,
    )
    [line] = [
        line for line in build.stdout.splitlines() if line.startswith("page history:")
    ]
    named = line.split(": ", 1)[1].split(": ", 1)[1].split(", ")
    assert "page2.md" in named
    assert "page1.md" not in named

    html = BeautifulSoup((book / "_build/html/page1.html").read_text(), "html.parser")
    entries = html.select("#changelog-content .changelog-entry")
    messages = [
        e.select_one(".changelog-message").get_text(strip=True) for e in entries
    ]
    assert messages[:2] == ["monorepo edit", "series page1"]
    assert "promote: refresh" not in messages
    links = [e.select_one("a.changelog-hash")["href"] for e in entries[:2]]
    assert links[0].startswith("https://github.com/O/mono/commit/")
    assert links[1].startswith("https://github.com/O/series/commit/")
    assert "changelog-entry--earlier" in entries[1]["class"]
    # The two links are named after their repositories (0.23.1).
    assert html.find("a", string="O/mono")["href"] == (
        "https://github.com/O/mono/commits/main/lectures/page1.md"
    )
    earlier = html.find("a", string="earlier in series")
    assert earlier["href"] == (
        "https://github.com/O/series/commits/" + pin + "/lectures/page1.md"
    )
    assert html.select_one("#changelog-toggle") is not None

    page2 = BeautifulSoup((book / "_build/html/page2.html").read_text(), "html.parser")
    messages = [e.get_text(strip=True) for e in page2.select(".changelog-message")]
    # Its full history, as with the options off: `git log --follow` also
    # follows the copy back to the promotion commit.
    assert messages == ["site edit", "site page", "promote: refresh"]
    full = page2.find("a", string="full history")
    assert full["href"] == "https://github.com/O/mono/commits/main/sites/prog/page2.md"


def test_a_rename_just_after_the_boundary_finds_the_old_history(
    series, monorepo, tmp_path
):
    """The rename is the first commit after the boundary, so the page's oldest
    commit in the range is the rename itself (git's R status)."""
    mono, _ = monorepo
    snap = snapshot_file(series, tmp_path)
    boundary = git(mono, "rev-parse", "HEAD")
    git(mono, "mv", "lectures/intro.md", "lectures/welcome.md")
    git(mono, "commit", "-q", "-m", "rename first", when=1_690_000_000)
    result = page_history(
        "welcome.md", mono / "lectures", since=boundary, snapshot=snap
    )
    assert result["legacy"]["path"] == "lectures/intro.md"
    assert [e["message"] for e in result["entries"]][:2] == [
        "rename first",
        "series edit",
    ]


def test_an_unreadable_snapshot_leaves_the_full_build_history(monorepo, tmp_path):
    """No page has an entry in a snapshot that cannot be read, so the
    boundary applies to none (check_settings warns about the snapshot)."""
    mono, boundary = monorepo
    result = page_history(
        "intro.md",
        mono / "lectures",
        since=boundary,
        snapshot=tmp_path / "missing.json",
    )
    assert [e["message"] for e in result["entries"]] == [
        "monorepo edit",
        "promote: refresh",
    ]
    assert result["legacy"] is None
    assert (
        uncovered_pages(
            mono / "lectures",
            ["intro.md"],
            since=boundary,
            snapshot=tmp_path / "missing.json",
        )
        == []
    )


@pytest.fixture
def borrowed(monorepo):
    """The monorepo with a page the series never had (one a site borrows from
    another series): copied in before a later boundary, edited after it."""
    mono, _ = monorepo
    commit(mono, "lectures/borrowed.md", "# B\n", "borrowed copy", 1_675_000_000)
    boundary = commit(
        mono, "sync/manifest.yml", "cutover: y\n", "second switch", 1_680_000_000
    )
    return mono, boundary


def test_a_page_the_snapshot_does_not_cover_keeps_its_full_history(
    series, borrowed, tmp_path
):
    mono, boundary = borrowed
    snap = snapshot_file(series, tmp_path)
    result = page_history(
        "borrowed.md", mono / "lectures", since=boundary, snapshot=snap
    )
    assert [e["message"] for e in result["entries"]] == ["borrowed copy"]
    assert result["last_modified"].timestamp() == 1_675_000_000
    assert result["legacy"] is None
    commit(
        mono, "lectures/borrowed.md", "# B\n\nmore\n", "borrowed edit", 1_690_000_000
    )
    result = page_history(
        "borrowed.md", mono / "lectures", since=boundary, snapshot=snap
    )
    assert [e["message"] for e in result["entries"]] == [
        "borrowed edit",
        "borrowed copy",
    ]
    # A page the snapshot covers still starts at the boundary: intro.md has
    # no commit after it, so it shows the series' history alone.
    covered = page_history("intro.md", mono / "lectures", since=boundary, snapshot=snap)
    assert [e["origin"] for e in covered["entries"]] == ["legacy"] * 3


def test_an_empty_snapshot_entry_counts_as_none(borrowed, tmp_path):
    mono, boundary = borrowed
    snap = tmp_path / "empty-entry.json"
    snap.write_text(
        json.dumps(
            {
                "version": 1,
                "repository_url": "https://github.com/O/series",
                "pin": "0" * 40,
                "max_entries": 50,
                "paths": {"lectures/borrowed.md": []},
            }
        )
    )
    result = page_history(
        "borrowed.md", mono / "lectures", since=boundary, snapshot=snap
    )
    assert [e["message"] for e in result["entries"]] == ["borrowed copy"]
    pages = uncovered_pages(
        mono / "lectures", ["borrowed.md"], since=boundary, snapshot=snap
    )
    assert pages == ["borrowed.md"]


def test_a_boundary_without_a_snapshot_applies_to_every_page(borrowed):
    mono, boundary = borrowed
    result = page_history("borrowed.md", mono / "lectures", since=boundary)
    assert result == {"entries": [], "last_modified": None, "legacy": None}


def test_the_pages_the_snapshot_does_not_cover_are_named(series, borrowed, tmp_path):
    mono, boundary = borrowed
    snap = snapshot_file(series, tmp_path)
    # welcome.md was intro.md at the boundary, so the snapshot covers it.
    git(mono, "mv", "lectures/intro.md", "lectures/welcome.md")
    git(mono, "commit", "-q", "-m", "rename", when=1_690_000_000)
    (mono / "sites" / "prog").mkdir(parents=True, exist_ok=True)
    (mono / "lectures" / "home.md").write_text("# Home\n")
    pages = uncovered_pages(
        mono / "lectures",
        ["welcome.md", "borrowed.md", "home.md"],
        since=boundary,
        snapshot=snap,
        path_map={"home.md": "sites/prog/home.md"},
    )
    assert pages == ["borrowed.md", "home.md"]


@pytest.mark.parametrize(
    "url, owner, expected",
    [
        ("https://github.com/QuantEcon/lectures", True, "QuantEcon/lectures"),
        ("https://github.com/QuantEcon/lecture-dp/", False, "lecture-dp"),
        ("https://github.com/QuantEcon/lecture-dp.git", False, "lecture-dp"),
        ("https://github.com/QuantEcon/lectures/tree/main", True, "QuantEcon/lectures"),
        ("https://github.com/QuantEcon", True, None),
        ("github.com/QuantEcon/lectures", True, None),
        ("git@github.com:QuantEcon/lectures.git", True, None),
        ("", True, None),
        (None, False, None),
    ],
)
def test_repository_names_for_the_changelog_links(url, owner, expected):
    from quantecon_book_theme import _repository_name

    assert _repository_name(url, owner=owner) == expected


def test_the_links_keep_their_old_names_without_both_repository_names():
    from quantecon_book_theme import _with_repository_names

    legacy = {"repository_url": "https://github.com/O/series", "pin": "p", "path": "x"}
    assert "name" not in _with_repository_names(legacy, "")
    assert "name" not in _with_repository_names(
        {**legacy, "repository_url": None}, "https://github.com/O/mono"
    )
    named = _with_repository_names(legacy, "https://github.com/O/mono/")
    assert (named["build_name"], named["name"]) == ("O/mono", "series")
    assert _with_repository_names(None, "https://github.com/O/mono") is None


def test_the_generator_stops_when_git_cannot_read_a_history(series, monkeypatch):
    import importlib

    # The package exports a function of the same name, so import the module.
    ph = importlib.import_module("quantecon_book_theme.page_history")

    repo, pin = series
    real = ph._git

    def failing(args, cwd):
        return None if args[0] == "log" else real(args, cwd)

    monkeypatch.setattr(ph, "_git", failing)
    with pytest.raises(ValueError, match="git log failed"):
        make_snapshot(repo, pin, "https://github.com/O/series", ["lectures/*.md"])


@pytest.mark.parametrize(
    "value, expected", [(None, 10), ("", 10), ("10", 10), (5, 5), ("0", 0), (0, 0)]
)
def test_changelog_max_entries(value, expected):
    from quantecon_book_theme import _changelog_max_entries

    options = {} if value is None else {"changelog_max_entries": value}
    assert _changelog_max_entries(options) == expected


def test_non_ascii_names_are_kept_as_they_are(tmp_path):
    """git quotes non-ASCII paths by default (core.quotePath); the snapshot's
    keys and the rename lookup use the names themselves."""
    series = tmp_path / "series"
    series.mkdir()
    git(series, "init", "-q", "-b", "main")
    commit(series, "lectures/café.md", "# Café\n", "café draft", 1_600_000_000)
    pin = git(series, "rev-parse", "HEAD")
    data = make_snapshot(series, pin, "https://github.com/O/series", ["lectures/*.md"])
    assert list(data["paths"]) == ["lectures/café.md"]
    snap = tmp_path / "series.json"
    snap.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    mono = tmp_path / "mono"
    mono.mkdir()
    git(mono, "init", "-q", "-b", "main")
    commit(mono, "lectures/café.md", "# Café\n", "promote: refresh", 1_650_000_000)
    boundary = git(mono, "rev-parse", "HEAD")
    git(mono, "mv", "lectures/café.md", "lectures/welcome.md")
    git(mono, "commit", "-q", "-m", "rename café", when=1_690_000_000)
    result = page_history(
        "welcome.md", mono / "lectures", since=boundary, snapshot=snap
    )
    assert result["legacy"]["path"] == "lectures/café.md"
    assert [e["message"] for e in result["entries"]] == ["rename café", "café draft"]
