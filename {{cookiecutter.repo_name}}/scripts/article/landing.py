"""Landing page for the public companion: a static site GitHub Pages serves from ``/docs``.

Built from ``metadata.yaml`` and the built PDF only; nothing is read from the private tree
beyond that file, so the page cannot carry anything the snapshot would not. It gives
Google Scholar what it needs to link the PDF to the citation record: Highwire Press meta
tags with ``citation_pdf_url`` on the same host as the page. Decision 0087.
"""

# ruff: noqa: E501  (HTML template lines)
from __future__ import annotations

import html
import json
import re
from typing import Any

LANDING_DIR = "docs"
PDF_NAME = "paper.pdf"
LANDING_FILES = tuple(
    f"{LANDING_DIR}/{name}"
    for name in ("index.html", "robots.txt", "sitemap.xml", ".nojekyll", PDF_NAME)
)

_CSS = (
    ":root{--bg:#fff;--fg:#1b1b1f;--mut:#5b5f6a;--acc:#0b5cad;--bd:#d9dce3;--code:#f4f5f8}"
    "@media(prefers-color-scheme:dark){:root{--bg:#15161a;--fg:#e6e7ea;--mut:#9a9eab;"
    "--acc:#6db3ff;--bd:#2c2f38;--code:#1d1f26}}"
    "body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.6 Georgia,serif}"
    "main{max-width:46rem;margin:0 auto;padding:2rem 16px 4rem}"
    "h1{font-size:1.9rem;line-height:1.25;margin:.2em 0}"
    "h2{font-size:1.15rem;margin-top:2rem;font-family:system-ui,sans-serif}"
    ".meta{color:var(--mut);font-family:system-ui,sans-serif;font-size:.95rem}"
    "a{color:var(--acc)}"
    ".btn{display:inline-block;padding:.55rem 1rem;border-radius:6px;background:var(--acc);"
    "color:var(--bg);text-decoration:none;font-family:system-ui,sans-serif;margin:0 .5rem .5rem 0}"
    ".btn.alt{background:none;border:1px solid var(--acc);color:var(--acc)}"
    "pre{background:var(--code);border:1px solid var(--bd);padding:1rem;overflow:auto;"
    "font-size:.85rem;border-radius:6px}"
    ".kw span{display:inline-block;border:1px solid var(--bd);border-radius:99px;"
    "padding:.1rem .7rem;margin:0 .3rem .3rem 0;font:.85rem system-ui,sans-serif}"
    "button{font:inherit;font-size:.85rem;padding:.3rem .7rem;cursor:pointer}"
)


class LandingError(ValueError):
    """The metadata cannot make a landing page; the message says what is missing."""


def site_url(companion_repo: str) -> str:
    """``https://<owner>.github.io/<repo>/`` for ``owner/repo``."""
    owner, name = companion_repo.split("/", 1)
    return f"https://{owner.lower()}.github.io/{name}/"


def _cite_name(author: dict[str, Any]) -> str:
    family, given = str(author.get("family", "")).strip(), str(author.get("given", "")).strip()
    if family and given:
        return f"{family}, {given}"
    parts = str(author["name"]).split()
    return f"{parts[-1]}, {' '.join(parts[:-1])}" if len(parts) > 1 else parts[0]


def _keywords(value: Any) -> list[str]:
    if isinstance(value, str):
        return [k.strip() for k in value.split(",") if k.strip()]
    return [str(k).strip() for k in (value or []) if str(k).strip()]


def render(metadata: dict[str, Any], companion_repo: str) -> dict[str, str]:
    """Return ``{path under docs/: text}`` for index.html, robots.txt, sitemap.xml, .nojekyll."""
    for key in ("title", "abstract", "date", "authors"):
        if not metadata.get(key):
            raise LandingError(f"metadata.yaml: '{key}' is required for the landing page")
    e = html.escape
    title = str(metadata["title"]).strip()
    paragraphs = [" ".join(p.split()) for p in str(metadata["abstract"]).split("\n\n") if p.strip()]
    abstract = " ".join(paragraphs)
    doi = str(metadata.get("doi") or "").strip()  # empty until Zenodo mints one
    date, version = str(metadata["date"]), str(metadata.get("version", ""))
    year = date[:4]
    authors = metadata["authors"]
    affs = {k: v.get("name", "") for k, v in (metadata.get("affiliations") or {}).items()}
    names = [str(a["name"]) for a in authors]
    first = authors[0]
    first_aff = affs.get((first.get("affiliations") or [None])[0], "")
    kw = _keywords(metadata.get("keywords"))
    base = site_url(companion_repo)
    pdf_url = base + PDF_NAME
    slashed = date.replace("-", "/")

    key = re.sub(r"\W", "", str(first.get("family") or names[0].split()[-1]).lower())
    key += year + re.sub(r"\W", "", title.split()[0].lower())
    bibtex = (
        f"@misc{{{key},\n"
        f"  author    = {{{' and '.join(_cite_name(a) for a in authors)}}},\n"
        f"  title     = {{{title}}},\n"
        f"  year      = {{{year}}},\n"
        f"  version   = {{{version}}},\n"
        + ("  publisher = {Zenodo},\n" if doi else "")
        + (f"  doi       = {{{doi}}},\n" if doi else "")
        + f"  url       = {{{'https://doi.org/' + doi if doi else base}}}\n}}"
    )

    meta = [("citation_title", title)]
    meta += [("citation_author", _cite_name(a)) for a in authors]
    meta += [
        ("citation_publication_date", slashed),
        ("citation_online_date", slashed),
        ("citation_pdf_url", pdf_url),
        ("citation_abstract", abstract),
        ("citation_language", "en"),
    ] + ([("citation_doi", doi), ("citation_publisher", "Zenodo")] if doi else []) + [("citation_keywords", k) for k in kw]
    meta_html = "\n".join(f'<meta name="{n}" content="{e(v, quote=True)}">' for n, v in meta)

    orcid = str(first.get("orcid") or "")
    person: dict[str, Any] = {"@type": "Person", "name": names[0]}
    if orcid:
        person["identifier"] = "https://orcid.org/" + orcid
    ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "ScholarlyArticle",
            "name": title,
            "headline": title,
            "author": [person] + [{"@type": "Person", "name": n} for n in names[1:]],
            "datePublished": date,
            "abstract": abstract,
            "keywords": kw,
            "inLanguage": "en",
            **({"identifier": f"https://doi.org/{doi}"} if doi else {}),
            "encoding": {"@type": "MediaObject", "contentUrl": pdf_url, "encodingFormat": "application/pdf"},
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")

    byline = e("; ".join(names)) + (f" · {e(first_aff)}" if first_aff else "")
    owner = companion_repo.split("/", 1)[0]
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | {e(names[0])} ({year})</title>
{meta_html}
<meta name="description" content="{e(abstract[:300], quote=True)}">
<meta name="author" content="{e(', '.join(names), quote=True)}">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title, quote=True)}">
<meta property="og:description" content="{e(abstract[:200], quote=True)}">
<meta property="og:url" content="{base}">
<link rel="canonical" href="{base}">
<link rel="alternate" type="application/pdf" href="{pdf_url}">
<script type="application/ld+json">{ld}</script>
<style>{_CSS}</style>
</head>
<body>
<main>
<p class="meta"><a href="https://{owner.lower()}.github.io/">All publications</a></p>
<h1>{e(title)}</h1>
<p class="meta">{byline}<br>
Published {e(date)} · Version {e(version)} · {e(str(metadata.get('manuscript_type', 'Preprint')))} · {e(str(metadata.get('license', '')))}</p>
<p><a class="btn" href="{pdf_url}">Download PDF</a>
{f'<a class="btn alt" href="https://doi.org/{e(doi)}">Zenodo record · DOI {e(doi)}</a>' if doi else ''}
<a class="btn alt" href="https://github.com/{e(companion_repo)}">Source repository</a></p>
<h2>Abstract</h2>
{''.join(f'<p>{e(p)}</p>' for p in paragraphs)}
<h2>Keywords</h2>
<p class="kw">{''.join(f'<span>{e(k)}</span>' for k in kw)}</p>
<h2>Cite this work</h2>
<pre id="bib">{e(bibtex)}</pre>
<button onclick="navigator.clipboard.writeText(document.getElementById('bib').textContent)">Copy BibTeX</button>
</main>
</body>
</html>
"""
    robots = f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n"
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{base}</loc><lastmod>{e(date)}</lastmod></url>\n"
        f"  <url><loc>{pdf_url}</loc><lastmod>{e(date)}</lastmod></url>\n"
        "</urlset>\n"
    )
    return {"index.html": page, "robots.txt": robots, "sitemap.xml": sitemap, ".nojekyll": ""}
