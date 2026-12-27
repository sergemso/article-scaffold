# Changelog

All notable changes to the template are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/). The version is stamped into every
generated repo as `template_version` in `template.json`.

## [Unreleased]

### Fixed

- `.zenodo.json` names each creator as "Family name, Given names". It used to copy the display
  name, which Zenodo records as the family name. A `creators:` list in `metadata.yaml` is still
  written as given.
- Authors written with the CITATION.cff keys `given-names` and `family-names` are read. They used
  to come out as "Unknown".

### Added

- `article companion --build` writes a GitHub Pages landing page into the snapshot (`docs/index.html`,
  `docs/paper.pdf`, `robots.txt`, `sitemap.xml`) from `metadata.yaml` and the built PDF
  (decision 0087). It carries Highwire Press meta tags with `citation_pdf_url` on the same
  `github.io` host, so Google Scholar can link the PDF to the record; JSON-LD, Open Graph tags and a
  BibTeX block come with it. New optional `companion.yaml` key `landing` (default true). Enable
  Pages on the companion from `main` `/docs` once.
- `publish-companion.yml` deposits the PDF and the DOCX on Zenodo as separate files, with one
  source archive and the snapshot's `.zenodo.json` metadata (decision 0086). It runs after the
  Release is created, only when the scaffold has the `ZENODO_TOKEN` secret and the new `zenodo`
  input is on. A later tag becomes a new version of the earlier record, and the record id is kept
  in the Release notes so a re-run does not deposit twice. `scripts/zenodo_deposit.py` is
  standard-library only and sends the token only to zenodo.org or sandbox.zenodo.org.
- `publish-companion.yml` compiles the standalone supplementary documents of the article
  (`paper/supplementary.tex`, `paper/supplementary/*.tex` with a `\documentclass`), attaches
  `supp/*.pdf` to the companion Release and deposits each on Zenodo as its own file, kept out of the
  source archive.
- The companion docs no longer say Zenodo archives the Release's PDF and DOCX: its GitHub
  integration archives only the source zip.

- The dialectic stage runs first and is driven by orders (decision 0084): `dialectic` precedes
  `frame` and applies when `flow.yaml` lists it under `required_stages` (the template now ships
  the line) or the map declares a contradiction. `flow next` issues `map-contradictions`,
  `move-contradiction`, `develop-move` and `trace-thesis` (dialectic procedure, tier small,
  check `theses-lint`) and the human-only `ground-niche` and `promote-dialectic`. New gap kinds
  `niche-unmapped`, `opening-undeveloped` and `thesis-restates-pole`; lint error T095 rejects an
  `aufhebung` whose `lifted` repeats a pole or its own `preserved`/`cancelled`. `theses add
  --section nodes|contradictions|moves --file -` appends proposed items from JSON and `theses
  accept` promotes a contradiction or move. The procedure is written per order kind. `upgrade
  --plan` prints notice `N005` while `flow.yaml` lacks the line; a repo without the line and
  without a contradiction is unchanged.
- The flow ratchets (decision 0085): `theses accept` records each acceptance in the ledger
  (kind `accept`: id, folded text, who, when, optional `because`); `theses lint` reports T096
  when an accepted item's text differs from every recorded acceptance and a note `N096` for an
  item accepted before the record existed; re-accepting changed text needs `theses accept
  --because <id>`. `flow next` records the accepted set on each non-gated order and
  `flow done` fails, counting a retry, when the set changed (an item missing, retired,
  proposed, rewritten or newly accepted). `flow status` gains a derived `quality` vector. A
  stale section index is rebuilt by `flow next` and `flow done` instead of being ordered; the
  `reindex` order remains only when the builder fails.
- Source-claim fidelity, tier 1 (decision 0075): optional `locator` mapping (`edition`,
  `page`, `section`), `bib`, `rests-on`, `edition-map`, `translation`, `context` and `reading`
  on a `source-claim` (lint T050 to T057). `claims quote-check` reads the named edition's file
  only, lists missing editions, reports how a quote matched (`exact`, or the folds a
  `normalised` match needed) and matches `translation.original-quote` in a local original
  (`original-unavailable` is advice). Maps without the fields are unchanged.

### Fixed

- `status` and `doctor` report the version stamped in `template.json` (they showed the
  stale constants `1.5.1` and `1.0.0`).
- `flow.yaml`, `theses.yaml` and the section and code indexes are written atomically.
- An invalid `theses.yaml` stops `theses accept` and `flow round` with a message, not a traceback.
- `make test-fast` skips the slow upgrade tests (`-m "not slow"`).
- `release` plan diff says why it could not compute the diff.

## [1.10.0] - 2026-11-11

### Added

- Dialectic stage (decision 0083): optional `contradictions` and typed `moves` (`negation`,
  `negation-of-negation`, `synthesis`, `aufhebung`, `opening`) in `theses.yaml` (hand-written proposals; structural lint T070-T094), `theses dialectic [--json]`,
  new gap kinds (`contradiction-unmoved`, `move-without-opening`, `thesis-untraced`),
  a thesis `untraced-reason` field, an advisory `dialectic` stage in `flow status` closed by
  `flow attest dialectic`, optional `required_stages: [dialectic]` in `flow.yaml`, and a
  `dialectic` procedure with its skill adapter. Maps without the section are unchanged.
  `upgrade --plan` prints notice `N004` once; `theses.yaml` and `flow.yaml` are never touched.

## [1.9.0] - 2026-11-11

### Added

- Read a source once: PDF text carries `[page N]` markers and is extracted in reading
  order, scans are OCRed once when `pdftoppm` and `tesseract` are installed,
  `sources slice KEY --pages A-B|--section N` returns only that part, and `sources read`
  records which pages or sections were read, by whom and whether verified (`sources list`
  shows what is unread). New procedure `reading-a-source` and an AGENTS.md rule.

### Fixed

- `companion --build` fails if a file under `paper/sources/` would be published, even
  when the repo's own `companion.yaml` lacks the `paper/sources/**` exclude.

## [1.8.0] - 2026-11-11

### Added

- Theses map tooling: argument nodes with numbered premises, objection and defense
  fields with an adversarial lint, a terms section with tier 0 term checks, and a gap
  report per article repo (`track-articles.yml`).
- The flow: `flow.yaml` (user-owned), `flow status`, `flow next` (one order per stage
  kind, parallel-safe marks, review rounds), `flow done` with named checks, retry caps
  and a budget, and a lifecycle procedure.
- A hash-keyed, append-only results ledger (`ledger` commands, `docs/ledger/`) holding
  tier 2 claim verdicts and named check outcomes. A release is gated on a cold run
  recorded for the current inputs. Neither the ledger nor the source store reaches the
  public companion.
- A local source store (`sources add | index | slice | find | diff`) under
  `paper/sources/`, source addresses in claims (`claims rebase`, stale-edition report)
  and an index of supplementary Python and Rust symbols for anchors.
- `flow next --brief`: a compiled brief and a call cap, orders that write the same
  file grouped under one brief, a handoff at the cap with optional `evidence` lines,
  and an advisory `max_context` threshold (`scripts/context-threshold.py`).
- `upgrade` delivers the theses tooling, the flow, the ledger and the source store to
  existing repos.

### Changed

- `make test` runs the template tests in parallel (`pytest-xdist`, `-n auto`): about
  4 minutes instead of 16.
- `release apply` builds the PDF and DOCX before it creates the tag. A failed build, or
  a missing `latexmk` or `pandoc`, leaves no tag behind; a missing `pandoc` only warns.
- Ledger hit and miss counters are written once per process instead of once per lookup.
- `code_index` prunes skipped directories (`target`, `node_modules`, venvs, dot
  directories) before walking them.

### Fixed

- A corrupt ledger entry closes the gate instead of exiting 3; a cold run fails on
  unavailable checks unless they are declared optional.
- Source handling: third-party bytes are kept out of text normalization, bib keys with
  `:` resolve from `MANIFEST.md`, a locator index from another version is refused, and
  the manifest lock is shared with scholar-mcp.

### Removed

- Unused helpers `tools.arxiv_list`, `release._semver_compare` and `metadata._q`.

## [1.7.0] - 2026-10-31

### Added

- `related_identifiers` in `metadata.yaml` (series, predecessor, successor) is
  validated (relation, scheme, DOI shape, https, no private repo URLs), DOIs are
  normalised, and `make validate` reports problems (E030 to E034). Documented in
  `docs/metadata.md`.
- One GitHub App replaces the personal tokens. `.github/actions/app-token` mints a
  per-job installation token for an owner on the `APP_OWNERS` allowlist.
- `track-articles.yml` reports daily, read only, which article tags have no companion
  release and which companions are missing or private.
- `tests/test_app_key_guardrail.py` enforces that the App key stays in the scaffold.

### Changed

- Publishing moved from the article repo to the scaffold: dispatch the scaffold's
  `publish-companion.yml` with the repo and tag. Article repos hold no publishing secret.
- `bootstrap-article.yml` and `provision-companion.yml` use App tokens and an `owner`
  input (default `strebulaev-articles`); `GH_PAT`, `COMPANION_PAT` and `COMPANION_TOKEN`
  are gone and provisioning no longer reports a secret state.

### Removed

- The article-side `.github/workflows/publish-companion.yml`; `upgrade` deletes it from
  existing repos (an edited copy conflicts instead).

## [1.6.0] - 2026-10-29

### Added

- Public companion repos: Zenodo only archives public repos, so each private article repo has a
  public companion that receives an allowlisted snapshot on every final release tag.
  - `companion.yaml` (repo, branch, allowlist, deny patterns) with a schema; `upgrade` adds it
    to repos scaffolded earlier and never overwrites it afterwards.
  - `python3 -m scripts.article companion` with `--plan`, `--build` (leak scan, deterministic
    tree hash) and `--gate` (final `vX.Y.Z` equal to the metadata version).
  - `publish-companion.yml` builds on `v*` tags and, for a final tag, commits the snapshot to
    the companion, tags it and creates the GitHub Release Zenodo listens for.
  - `provision-companion.yml` in the scaffold creates companions idempotently and installs
    `COMPANION_TOKEN` from the scaffold secret `COMPANION_PAT`.

### Changed

- `bootstrap-article.yml` creates private repos by default and provisions the companion
  (input `create_companion`).
- `CITATION.cff` and the README citation point at the companion when `companion.yaml` exists.

- CI uploads a single `manuscript` artifact (`manuscript.docx`, `manuscript.pdf`, `supp/*.pdf`)
  instead of `manuscript-docx`, `manuscript-pdf` and `manuscript-supp`.
  - The DOCX, PDF and supplementary builds in `reusable-build.yml` are now steps of a single
    `build` job; the `upload-*` inputs still switch each of them off.
  - `release.yml` downloads that artifact once; the Pages job publishes only the PDF and `supp/`.

## [1.5.1] - 2026-10-26

### Fixed

- Upgrading to 1.5.0 conflicted in `metadata.yaml` and the abstract of repos whose author had
  edited them, because the template removed placeholder lines next to the author's values and a
  text merge cannot tell the two apart.
  - `upgrade` no longer text-merges `metadata.yaml`; it applies versioned, exact-line
    migrations (`scripts/article/migrations.py`) that remove only what an earlier template
    shipped and never touch a value.
  - The blocks generated from `metadata.yaml` (title block, abstract, backmatter version,
    README and CHANGES blocks) are left out of the template diff; `upgrade --finish` regenerates
    them.
  - `upgrade --apply` runs with the upgrade code of the template being upgraded to, so a fix to
    the upgrade takes effect on the upgrade it ships in, not the one after.
- New test upgrades the previous release to the working tree for a repo with an edited
  `metadata.yaml` and abstract, and requires no conflicts.

### Upgrading

A repo still on 1.4.x or 1.5.0 carries the old upgrade code and conflicts once more. Install the
new code first: see "Repos on 1.5.0 or older" in `docs/upgrading.md`.

## [1.5.0] - 2026-10-26

### Added

- Artifact builds regenerate the files derived from `metadata.yaml` first:
  `scripts.article build pdf|docx|supp` (so `make pdf`, `make docx`, `make supp`), and
  `make html` / `make quick`. An invalid `metadata.yaml` stops the build; `--no-regenerate`
  skips the refresh and `--dry-run` writes nothing.
- `reusable-build.yml` regenerates in each build job, so CI artifacts match `metadata.yaml`.
- `metadata-sync.yml` opens a pull request from the branch `metadata/sync` when the
  committed derived files have drifted on the default branch, and updates it if one is open.
- `docs/metadata.md` documents the optional `metadata.yaml` keys.

### Changed

- A new repo's `metadata.yaml` no longer carries commented-out examples, the placeholder
  `abstract_note`, or the legacy `description` duplicate. The "A note on evidence" paragraph is
  generated only when `abstract_note` is set.

### Upgrading

`make upgrade` (to template 1.5.0). Existing leftovers in `metadata.yaml` are not removed by the
merge when you have edited those lines; delete them by hand. See `docs/upgrading.md`.

## [1.4.1] - 2026-10-25

### Fixed

- The DOCX build produced a near-empty document (one page) because pandoc resolves
  `\input{sections/...}` against its working directory, not `--resource-path`, so none of
  the sections were loaded. `make docx`, `make html`, `scripts.article build docx` and the
  `reusable-build.yml` DOCX job now run pandoc inside `paper/`, with paths relative to it.
- New test builds a DOCX and asserts text from an `\input` section is in it.

### Upgrading

Generated repos pick this up with `make upgrade` (to template 1.4.1); then re-run the build.

## [1.4.0] - 2026-10-25

### Changed

- Workflows reference actions by major version tag instead of a commit SHA, and move to
  the current majors: `actions/checkout@v7`, `setup-python@v7`, `upload-artifact@v7`,
  `download-artifact@v8`, `configure-pages@v6`, `upload-pages-artifact@v5`,
  `softprops/action-gh-release@v3` and `xu-cheng/texlive-action@v3`. Dependabot keeps
  moving the tag. `go-getter-checks.yml` is generated and keeps its SHA pins.
- The CI hardening tests now require a major tag (`@vN`) on every remote action and
  check each ref against the table of expected majors. The `RUN_NETWORK=1` test resolves
  tags and SHAs upstream.

## [1.3.1] - 2026-10-25

### Fixed

- `reusable-build.yml` pinned `xu-cheng/texlive-action` to a commit that does not exist
  upstream, so the PDF and supplementary jobs failed at action resolution. Both uses now
  point at the real v2 commit and pass `texlive_version` (the action's input name).
- `release.yml` pinned `actions/configure-pages`, `actions/upload-pages-artifact` and
  `softprops/action-gh-release` to SHAs that do not exist upstream; they now point at v5,
  v3 and v2.2.1.
- `make html` and the pre-2.11 `make docx` fallback no longer pass
  `--metadata=citation-style=numeric`; pandoc 3 reads that as a CSL file name.

### Added

- A network-gated test (`RUN_NETWORK=1`) that every SHA-pinned `uses:` resolves upstream.

## [1.3.0] - 2026-10-25

### Added

- Several PDFs per repository. `make supp-pdf` and `article build supp` now build every
  standalone supplementary document: `paper/supplementary.tex` (as before) and each
  `paper/supplementary/*.tex` that has a `\documentclass`. Each PDF is published next to
  its source and `paper/supplementary/*.pdf` is gitignored. `make clean` removes them.
- `reusable-build.yml` gains an `upload-supp` input (default `true`) and a `build-supp`
  job that uploads the `manuscript-supp` artifact the release workflow already expected.

### Fixed

- `validate` treats a standalone document other than `article.tex` as its own label
  namespace, so a supplementary file may reuse a label (`tab:tests`) from the main paper.
- `release.yml` no longer fails when there is no `manuscript-supp` artifact.

## [1.2.0] - 2026-10-24

### Added

- Optional `release_notes` in `metadata.yaml`: Markdown that `make metadata` prints under
  the current version heading in `CHANGES.md`. Until now the block held only the
  heading, so hand-written release notes there were overwritten by regeneration (and
  blocked `upgrade --finish` through the drift guard). Without the field the output is
  unchanged.

## [1.1.9] - 2026-10-24

### Fixed

- `upgrade --apply` (and so the weekly workflow) no longer creates a branch or opens a
  pull request when the template has a newer commit that changes none of the files
  generated for the repository, such as a changelog-only release. It reports
  `no_changes: true` and the workflow prints a notice. The stamp stays where it is, so
  the next real change is still diffed from the commit the files match.

## [1.1.8] - 2026-10-24

### Changed

- The pull request that `upgrade.yml` opens explains `U019` and `--regenerate`, so a
  reviewer who hits the drift guard knows the two ways out.

## [1.1.7] - 2026-10-24

### Added

- `upgrade --finish` refuses (`U019`) when a derived file (`CITATION.cff`, `README.md`,
  `CHANGES.md`, `paper/article.tex`, ...) differs from what `metadata.yaml` generates,
  and names the files. Regenerating would silently overwrite hand edits. Put the edits
  into `metadata.yaml`, or pass the new `--regenerate` to overwrite on purpose.

### Changed

- `docs/cli.md` no longer says a repo without the command must upgrade by hand; it points
  to `scripts/bootstrap-upgrader.py`.

## [1.1.6] - 2026-10-24

### Fixed

- The title block's `\date{...}` line separates the version label and the date with
  the LaTeX em-dash `---`, in `paper/article.tex` and in what `make metadata`
  regenerates, instead of a raw Unicode U+2014, which some PDF text extractors break
  on. A test checks both the rendered file and that `make metadata` writes it back
  unchanged.
- `article build pdf` copies its output to `paper/article.pdf` after a successful build,
  as `make pdf` does, and reports it as `published_to` in the JSON. `release` looks
  for that file, so a CLI-only build previously left it with no artifact. (This change
  was released in 1.1.6 without being listed; it was added here afterwards.)

## [1.1.5] - 2026-10-24

### Fixed

- `make metadata` and `metadata-check` find the abstract and backmatter sections by
  name (`NN_abstract.tex`, `NN_backmatter.tex`) instead of by the template's numbers.
  A repo whose sections were renumbered failed with `required file is missing:
  paper/sections/08_backmatter.tex`, which also stopped `upgrade --finish`.

## [1.1.4] - 2026-10-24

### Fixed

- The generated `validate-latex.yml` installs PyYAML before running the validator.
  It imported `yaml` without installing it, so the "Validate LaTeX" check failed with
  `ModuleNotFoundError` in every generated repo the first time it ran (any push or PR
  touching `paper/` or `scripts/`). A new test runs the validator with only PyYAML
  importable.

## [1.1.3] - 2026-10-24

### Changed

- `docs/upgrading.md`: step-by-step setup for the optional `UPGRADE_TOKEN` secret,
  with the permissions it needs (Contents, Pull requests and Workflows, all write),
  how to check it and what happens when it expires.

### Fixed

- The `UPGRADE_TOKEN` notes in the docs and the workflow header said Workflows takes
  "read and write"; it is write-only. They also said PRs opened with the default
  token get no checks; they are held for approval.

## [1.1.2] - 2026-10-24

### Fixed

- `upgrade` resolves `--to` by exact ref name (branch, then tag) and an annotated tag
  to its commit, instead of the first ref ending in the name.
- The scratch repository that diffs the two renders ignores the user's git config
  (signing, hooks, global ignores) and fails loudly instead of reporting "no changes".
- File names with non-ASCII characters or spaces are handled (`-z` parsing).
- A relative template path in `template.json` works for `--apply`, not only `--plan`.
- A failed `--apply` is rolled back to the starting branch; no half-applied branch.
- Only the root `template.json` is excluded from the renders, not one at any depth.
- A `template.json` whose `context` is not an object is refused (`U002`), not a crash.
- `--apply` on an up-to-date repo says "already up to date".
- The weekly workflow passes the planned commit to `--apply --to`, and uses the
  optional `UPGRADE_TOKEN` secret so it can push changes to workflow files.

## [1.1.1] - 2026-10-24

### Fixed

- `docs/upgrading.md`: the bootstrap recipe now removes the downloaded script and
  commits the installed command before `upgrade --plan`, which refuses a dirty tree.

## [1.1.0] - 2026-10-24

### Added

- `article upgrade` (`--plan`, `--apply`, `--finish`): bring a generated repo up to
  a newer template by rendering the old and new template with the stored answers
  and applying the difference on a branch `upgrade/<sha>`. `--to REF` selects a
  branch, tag or commit. JSON contract in `schemas/upgrade.schema.json`.
- A weekly `upgrade.yml` workflow in generated repos that opens an upgrade pull
  request when the template has a newer commit.
- `scripts/bootstrap-upgrader.py`: a one-file script that installs the upgrade
  command into a repo generated before it existed.
- `docs/upgrading.md`: the upgrade procedure, its limits and a manual fallback.

### Fixed

- The chosen default branch is written into the branch filters of generated
  workflows.

## [1.0.0]

Initial release: the cookiecutter template with the `scripts/article` CLI,
v2 authors/affiliations metadata, reproducible builds, hardened CI, release
planning and the empirical analysis pipeline. See `docs/improvement-plan.md`.
