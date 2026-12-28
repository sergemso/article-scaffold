---
id: 0087-upgrade-pull-requests-come-from-the-scaffold
title: The scaffold opens upgrade pull requests in article repos with the App token
status: active
date: 2026-12-28
tags: [upgrade, ci, github-app, security]
track: process
accepted-by: Sergei Strebulaev
---

## Decision

`upgrade-articles.yml` in the scaffold replaces the article-side `upgrade.yml`. It runs weekly, takes every non-archived repo with a `template.json` under each allowed owner, runs the scaffold's own upgrade code on a checkout, and opens the pull request. It imports and runs no article code, and the upgrade process gets no token in its environment. Because the render runs template hooks in a job that holds the key, it refuses a `template.json` that names another template or could inject code, and a repo with symlinks. The App of 0062 also gets Pull requests write. Logs name no repo and no file. A refused upgrade fails the run.

## Why

Article-side upgrades needed a per-repo `UPGRADE_TOKEN`, against 0062 ("no secret is ever set in an article repo"). An expired one failed every run, because a non-empty secret never falls back to the default token. A repo that could not be upgraded ran green and only printed a notice.

## Consequence

The scaffold holds write access to article contents, workflows and pull requests during a run. A repository outside `APP_OWNERS` gets no automatic upgrade.
