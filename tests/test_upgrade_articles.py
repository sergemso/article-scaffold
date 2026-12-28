"""The central upgrade: run for real against a generated repo, a bare remote and a stub gh."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from conftest import run

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import upgrade_articles  # noqa: E402

TEMPLATE_URL = "https://example.test/tpl"


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                          check=True).stdout


@pytest.fixture()
def remote(tmp_path: Path, upgrade_project: Path, upgrade_template: dict, monkeypatch):
    """The article as a bare repo that the github.com URL resolves to, and a stub gh."""
    stamp_path = upgrade_project / "template.json"
    stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
    stamp["template"] = TEMPLATE_URL
    stamp_path.write_text(json.dumps(stamp), encoding="utf-8")
    run(upgrade_project, "git", "commit", "-qam", "https template", check=True)
    bare = tmp_path / "article.git"
    _git(tmp_path, "clone", "--quiet", "--bare", str(upgrade_project), str(bare))

    home = tmp_path / "home"
    home.mkdir()
    (home / ".gitconfig").write_text(
        f'[url "file://{bare}"]\n\tinsteadOf = https://github.com/acme/articles.x.git\n'
        f'[url "file://{upgrade_template["path"]}"]\n\tinsteadOf = {TEMPLATE_URL}\n',
        encoding="utf-8",
    )
    shim = tmp_path / "shim"
    shim.mkdir()
    gh = shim / "gh"
    gh.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{tmp_path / "gh.log"}"\n'
                  'if [ "$2" = list ]; then echo "${PR_COUNT:-1}"; fi\n'
                  '[ -z "$GH_FAILS" ]\n', encoding="utf-8")
    gh.chmod(0o755)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{shim}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("GH_TOKEN", "secret-token")
    monkeypatch.setenv("OWNER", "acme")
    monkeypatch.setenv("REPOS", "articles.x")
    monkeypatch.setenv("TEMPLATE_URL", TEMPLATE_URL)
    monkeypatch.delenv("DRY_RUN", raising=False)
    return {"bare": bare, "gh_log": tmp_path / "gh.log", "project": upgrade_project}


def _branches(remote: dict) -> list[str]:
    return _git(remote["bare"], "branch", "--list", "upgrade/*").split()


def test_it_pushes_a_branch_and_opens_a_pull_request_without_naming_the_repo(
    remote, monkeypatch, capsys
):
    assert upgrade_articles.main(["run"]) == 0

    out = capsys.readouterr().out
    assert "repo 1: opened upgrade/" in out and "articles.x" not in out
    assert len(_branches(remote)) == 1
    assert remote["gh_log"].read_text().startswith("pr create -R acme/articles.x --base ")

    assert upgrade_articles.main(["run"]) == 0
    assert "already has a pull request" in capsys.readouterr().out

    monkeypatch.setenv("PR_COUNT", "0")
    assert upgrade_articles.main(["run"]) == 1
    assert "has no pull request" in capsys.readouterr().out


def test_dry_run_pushes_nothing(remote, monkeypatch, capsys):
    monkeypatch.setenv("DRY_RUN", "true")

    assert upgrade_articles.main(["run"]) == 0
    assert "would open" in capsys.readouterr().out
    assert _branches(remote) == [] and not remote["gh_log"].exists()


def test_a_refused_upgrade_fails_the_run(remote, capsys):
    project = remote["project"]
    stamp = json.loads((project / "template.json").read_text(encoding="utf-8"))
    stamp["template_commit"] = None
    (project / "template.json").write_text(json.dumps(stamp), encoding="utf-8")
    run(project, "git", "commit", "-qam", "no commit", check=True)
    _git(project, "push", "--quiet", "--no-verify", str(remote["bare"]), "HEAD")

    assert upgrade_articles.main(["run"]) == 1
    assert "U003" in capsys.readouterr().out


def test_a_failed_pull_request_leaves_no_branch_behind(remote, monkeypatch):
    monkeypatch.setenv("GH_FAILS", "1")

    assert upgrade_articles.main(["run"]) == 1
    assert _branches(remote) == []


def test_article_code_is_never_imported(remote, tmp_path):
    project = remote["project"]
    marker = tmp_path / "ran"
    plant = f"open({str(marker)!r}, 'a').write(__file__ + chr(10))\n"
    for rel in ("json.py", "yaml.py", "cookiecutter.py", "scripts/article/__init__.py"):
        (project / rel).write_text(plant, encoding="utf-8")
    run(project, "git", "add", "-A", check=True)
    run(project, "git", "commit", "-qm", "plant", check=True)
    _git(project, "push", "--quiet", "--no-verify", str(remote["bare"]), "HEAD")

    upgrade_articles.main(["run"])
    assert not marker.exists(), marker.read_text()


def test_the_upgrade_process_gets_no_token(monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "x")
    monkeypatch.setenv("GITHUB_TOKEN", "y")

    env = upgrade_articles._engine_env()
    assert "GH_TOKEN" not in env and "GITHUB_TOKEN" not in env
    assert env["PYTHONSAFEPATH"] == "1"


def test_the_workflow_narrows_the_write_token_to_the_listed_repositories():
    path = ROOT / ".github" / "workflows" / "upgrade-articles.yml"
    steps = yaml.safe_load(path.read_text())["jobs"]["upgrade"]["steps"]
    write = next(s for s in steps if s.get("id") == "write_token")

    assert write["with"]["repositories"] == "${{ steps.repos.outputs.repos }}"
    assert write["with"]["permission-pull-requests"] == "write"


def test_bootstrap_renders_from_an_absolute_path_and_records_the_url():
    text = (ROOT / ".github" / "workflows" / "bootstrap-article.yml").read_text()

    assert '"$OUTPUT_DIR" "$GITHUB_WORKSPACE"' in text
    assert ".template = $url" in text and ".template_commit != null" in text


def _commit_and_push(remote: dict) -> None:
    project = remote["project"]
    run(project, "git", "add", "-A", check=True)
    run(project, "git", "commit", "-qm", "change", check=True)
    _git(project, "push", "--quiet", "--no-verify", str(remote["bare"]), "HEAD")


@pytest.mark.parametrize(("key", "value"), [
    ("template", "https://example.test/evil"),
    ("template", "./evil.bundle"),
    ("template_commit", "--force"),
    ("title", "{{ cycler.__init__ }}"),
    ("default_branch", 'x"; import os #'),
    ("version", '1"; import os #'),
    ("_copy_without_render", "x"),
])
def test_a_stamp_that_could_run_code_is_refused(remote, capsys, key, value):
    path = remote["project"] / "template.json"
    stamp = json.loads(path.read_text(encoding="utf-8"))
    target = stamp if key.startswith("template") else stamp["context"]["cookiecutter"]
    target[key] = value
    path.write_text(json.dumps(stamp), encoding="utf-8")
    _commit_and_push(remote)

    assert upgrade_articles.main(["run"]) == 1
    assert "refused" in capsys.readouterr().out
    assert _branches(remote) == []


def test_a_symlink_is_refused(remote, capsys):
    (remote["project"] / "link").symlink_to("/etc/hostname")
    _commit_and_push(remote)

    assert upgrade_articles.main(["run"]) == 1
    assert "symlink" in capsys.readouterr().out


def test_list_keeps_an_unreadable_repo_and_never_prints_a_traceback(monkeypatch, capsys):
    def fake(args, *_a, **_k):
        if "installation/repositories?per_page=100" in args:
            return subprocess.CompletedProcess(args, 0, "acme/a\nacme/b\nacme/c\n", "")
        if "repos/acme/a/" in args[2]:
            raise subprocess.TimeoutExpired(args, 1)
        code, err = (1, "HTTP 404") if "repos/acme/b/" in args[2] else (1, "HTTP 502")
        return subprocess.CompletedProcess(args, code, "", err)

    monkeypatch.setattr(upgrade_articles, "_run", fake)
    assert upgrade_articles.list_repos("acme") == ["a", "c"]

    def boom(owner):
        raise subprocess.TimeoutExpired(["gh", "repos/acme/secret"], 1)

    monkeypatch.setattr(upgrade_articles, "list_repos", boom)
    monkeypatch.setenv("OWNER", "acme")
    assert upgrade_articles.main(["list"]) == 1
    assert "secret" not in capsys.readouterr().out


def test_each_render_runs_its_own_generator(remote, tmp_path, upgrade_template):
    """A template change to what the generator writes must be in the upgrade commit."""
    newer = tmp_path / "tpl-c"
    _git(tmp_path, "clone", "--quiet", upgrade_template["path"], str(newer))
    generator = newer / "{{cookiecutter.repo_name}}" / "scripts" / "article" / "metadata.py"
    old = 'return f"{family}, {given}"'
    text = generator.read_text(encoding="utf-8")
    assert old in text
    generator.write_text(text.replace(old, 'return f"{family}; {given}"'), encoding="utf-8")
    _git(newer, "-c", "user.name=t", "-c", "user.email=t@invalid", "commit", "-qam", "C")
    config = Path(os.environ["HOME"]) / ".gitconfig"
    config.write_text(config.read_text().replace(upgrade_template["path"], str(newer)))
    # An author with two names, so that the generator has a comma to change.
    project = remote["project"]
    path = project / "template.json"
    stamp = json.loads(path.read_text(encoding="utf-8"))
    stamp["context"]["cookiecutter"]["author_name"] = "Jane Doe"
    path.write_text(json.dumps(stamp), encoding="utf-8")
    metadata = project / "metadata.yaml"
    metadata.write_text(metadata.read_text(encoding="utf-8").replace("Your Name", "Jane Doe"),
                        encoding="utf-8")
    run(project, "make", "metadata", check=True)
    _commit_and_push(remote)

    assert upgrade_articles.main(["run"]) == 0
    branch = _branches(remote)[0]
    assert "Doe; Jane" in _git(remote["bare"], "show", f"{branch}:.zenodo.json")
