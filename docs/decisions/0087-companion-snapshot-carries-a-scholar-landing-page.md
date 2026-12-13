---
id: 0087-companion-snapshot-carries-a-scholar-landing-page
title: The companion snapshot carries a generated landing page for Google Scholar
status: active
date: 2026-12-08
tags: [companion, seo, release, scholar]
track: process
accepted-by: Sergei Strebulaev
---

## Decision

- **Generated, not copied:** `article companion --build --artifacts DIR` writes `docs/index.html`, `docs/paper.pdf`, `docs/robots.txt`, `docs/sitemap.xml` and `docs/.nojekyll` into the snapshot. `scripts/article/landing.py` renders them from `metadata.yaml` and the built `manuscript.pdf` only. Nothing under the private `docs/` is read or copied.
- **Scholar contract:** the page carries Highwire Press tags (`citation_title`, `citation_author`, `citation_publication_date`, `citation_online_date`, `citation_abstract`, `citation_language`, and `citation_doi` once the record has one). `citation_pdf_url` points to `paper.pdf` on the same `<owner>.github.io` host, as Google Scholar requires to link the PDF to the record. The page also has JSON-LD, Open Graph tags and a copyable BibTeX block.
- **Default on, per-article off:** `companion.yaml` gains an optional boolean `landing` (default true). A pre-existing `companion.yaml` without the key gets the page on its next release; the owner turns it off with `landing: false`.
- **No DOI yet is fine:** a new article has no DOI before its first deposit. The page then omits the DOI tag, the Zenodo button and the DOI line of the BibTeX, so the first release is not blocked.
- **Pages is a manual, one-time switch:** the owner enables GitHub Pages on the companion from the `main` branch, `/docs` folder. Provisioning does not do it yet.

## Why

The companion is public and Zenodo archives it, but a repository page is a poor target for Google Scholar and search: no meta tags, no same-host PDF, no sitemap. The snapshot is rebuilt from an allowlist on every release, so a hand-made `docs/` in the companion would be erased by the next release. Generating the page inside the build keeps it current with `metadata.yaml` and puts it through the same leak scan as every other file.

## Consequence

- The leak scan exempts exactly the five landing paths from the `docs/**` deny pattern, because they come from the builder, not from the private tree. A private `docs/` file still never reaches the snapshot (`test_private_docs_still_never_reach_the_snapshot`). Guardrail `companion-publishes-allowlist-only` still holds: the builder is the only source of those paths.
- The page names the companion repo, never the private one.
- `docs/` in a companion repo is generated; edits there are overwritten on the next release.
