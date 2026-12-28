#!/usr/bin/env python3
"""Open template upgrade pull requests for every article repo of one owner (decision 0087).

Runs in the scaffold with a GitHub App token, so article repos hold no secret. The
scaffold is public and so are its logs: repo names are masked and repos are reported
by number only; file names go into the pull request, never into the output.

``list`` writes the repo names to ``$GITHUB_OUTPUT``; ``run`` upgrades the repos in
``$REPOS``. The upgrade code is the scaffold checkout's own: no article code is
imported or run.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "{{cookiecutter.repo_name}}"
_SECRETS = ("GH_TOKEN", "GITHUB_TOKEN")


class Failed(Exception):
    """A repo could not be upgraded. The text is safe for a public log."""


def _run(args: list[str], cwd: Path | None = None, env: dict[str, str] | None = None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=1200)


def _ok(step: str, args: list[str], cwd: Path | None = None, env: dict[str, str] | None = None):
    result = _run(args, cwd, env)
    if result.returncode != 0:
        raise Failed(f"{step} failed")  # never the output: it can name files of a private repo
    return result.stdout


def list_repos(owner: str) -> list[str]:
    """Non-archived repos of ``owner`` that carry a ``template.json``."""
    out = _ok("listing repos", [
        "gh", "api", "--paginate", "installation/repositories?per_page=100",
        "--jq", ".repositories[] | select(.archived | not) | .full_name",
    ])
    repos = []
    for full in out.split():
        repo_owner, _, name = full.partition("/")
        if repo_owner != owner or name.endswith(".public"):
            continue
        found = _run(["gh", "api", f"repos/{full}/contents/template.json", "--silent"])
        if found.returncode == 0:
            repos.append(name)
        elif "HTTP 404" not in found.stderr:
            raise Failed("reading template.json failed")
    return sorted(repos)


def _git_auth() -> dict[str, str]:
    """Environment that authenticates one git command without writing the token anywhere."""
    basic = base64.b64encode(f"x-access-token:{os.environ['GH_TOKEN']}".encode()).decode()
    return {
        **os.environ,
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
        "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {basic}",
    }


def _engine_env() -> dict[str, str]:
    """Environment of the upgrade itself: no token, and nothing imported from the article."""
    env = {k: v for k, v in os.environ.items() if k not in _SECRETS}
    # The last one stops the hand-over to the target template's upgrade code, which would
    # run from the article directory. This checkout's code already is the current one.
    env.update(PYTHONPATH=str(ENGINE), PYTHONSAFEPATH="1", ARTICLE_UPGRADE_ENGINE="target")
    for who in ("AUTHOR", "COMMITTER"):
        env[f"GIT_{who}_NAME"] = "github-actions[bot]"
        env[f"GIT_{who}_EMAIL"] = "41898282+github-actions[bot]@users.noreply.github.com"
    return env


def _engine(project: Path, *args: str) -> dict:
    # Run from an empty directory: the upgrade starts `python -c` children, which would
    # otherwise import from the article (PYTHONSAFEPATH only exists from Python 3.11).
    empty = project.parent / "empty"
    empty.mkdir(exist_ok=True)
    result = _run(
        [sys.executable, "-m", "scripts.article", "--root", str(project), "upgrade", *args,
         "--json"],
        cwd=empty, env=_engine_env(),
    )
    try:
        return json.loads(result.stdout)
    except ValueError:
        raise Failed("the upgrade code gave no result") from None


def _body(applied: dict) -> str:
    lines = [
        "Automated upgrade of this repository to a newer commit of its template.",
        "",
        f"Applied cleanly: {', '.join(applied['applied']) or 'nothing'}",
    ]
    if applied["conflicted"]:
        lines += ["", "Conflicts to resolve (markers are committed):"]
        lines += [f"- `{path}`" for path in applied["conflicted"]]
    if applied["skipped"]:
        lines += ["", "Skipped:"]
        lines += [f"- `{s['path']}`: {s['reason']}" for s in applied["skipped"]]
    lines += [
        "",
        "To finish: check out this branch, resolve any conflicts, then run",
        "`python3 -m scripts.article upgrade --finish`, commit and push.",
        "If it stops with U019, move the hand edits of the named derived files into",
        "metadata.yaml, or pass `--regenerate` to overwrite them.",
    ]
    return "\n".join(lines) + "\n"


def upgrade(owner: str, name: str, work: Path, *, dry_run: bool) -> str:
    """Upgrade one repo and return what happened."""
    project = work / "repo"
    _ok("clone", ["git", "clone", "--quiet", "--", f"https://github.com/{owner}/{name}.git",
                  str(project)], env=_git_auth())
    plan = _engine(project, "--plan")
    if plan.get("refusals"):
        raise Failed("refused: " + ", ".join(r["code"] for r in plan["refusals"]))
    if plan["plan"]["up_to_date"]:
        return "up to date"
    new = plan["plan"]["new"]
    branch = f"upgrade/{new[:8]}"
    if _ok("reading branches", ["git", "ls-remote", "--heads", "origin", branch],
           cwd=project, env=_git_auth()):
        return f"branch {branch} already exists"
    base = _ok("reading the default branch", ["git", "rev-parse", "--abbrev-ref", "HEAD"],
               cwd=project).strip()
    applied = _engine(project, "--apply", "--commit", "--to", new)
    if "error" in applied:
        raise Failed(f"apply failed: {applied['error']['code']}")
    if applied.get("no_changes"):
        return "nothing generated for this repo changed"
    if dry_run:
        return f"would open {branch}, {len(applied['conflicted'])} conflicted"
    _ok("push", ["git", "push", "--quiet", "origin", f"HEAD:refs/heads/{branch}"],
        cwd=project, env=_git_auth())
    body = work / "body.md"
    body.write_text(_body(applied), encoding="utf-8")
    draft = ["--draft"] if applied["conflicted"] else []
    try:
        _ok("opening the pull request", [
            "gh", "pr", "create", "-R", f"{owner}/{name}", "--base", base, "--head", branch,
            "--title", f"Upgrade to template {new[:8]}", "--body-file", str(body), *draft,
        ])
    except Failed:
        # A branch without a pull request would make every later run skip in silence.
        _run(["git", "push", "--quiet", "origin", "--delete", branch], cwd=project,
             env=_git_auth())
        raise
    return f"opened {branch}" + (" as a draft" if draft else "")


def main(argv: list[str]) -> int:
    owner = os.environ["OWNER"]
    if argv == ["list"]:
        try:
            repos = list_repos(owner)
        except Failed as exc:
            print(f"::error::{exc}")
            return 1
        for name in repos:
            print(f"::add-mask::{name}")
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"repos={','.join(repos)}\n")
        print(f"{len(repos)} article repositories")
        return 0
    if argv != ["run"]:
        print("usage: upgrade_articles.py list|run", file=sys.stderr)
        return 2
    failed = 0
    dry_run = os.environ.get("DRY_RUN") == "true"
    repos = [r for r in os.environ["REPOS"].split(",") if r]
    for number, name in enumerate(repos, 1):
        with tempfile.TemporaryDirectory(prefix="upgrade-") as tmp:
            try:
                print(f"repo {number}: {upgrade(owner, name, Path(tmp), dry_run=dry_run)}")
            except Exception as exc:  # one broken repo must not stop the others
                failed += 1
                reason = str(exc) if isinstance(exc, Failed) else type(exc).__name__
                print(f"::error::repo {number}: {reason}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
