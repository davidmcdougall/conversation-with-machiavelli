The build output, published to GitHub Pages by `.github/workflows/pages.yml`.
Regenerate with `scripts/build.py --all`; never edit by hand.

`og.png` is the link-preview image, a static file the build does not
generate. `data/` holds the whole published text as JSON and CSV. Pages share
`style.css`; `404.html`, `sitemap.xml` and `robots.txt` are
generated with them. The content-only pages used as Claude artifacts are
written to `build/artifact-input/`, which is not committed or published.

Versioned, not frozen. Publish v0.3, be wrong, fix it, publish v0.4, and date
every page.

Search is Pagefind. Its index (`site/pagefind/`) is built from the checked
site at deploy (`.github/workflows/pages.yml`) and is not committed; the
contents page shows the search box only when the index is there.
