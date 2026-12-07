#!/usr/bin/env python3
"""Build the reading page for one pair of A Conversation with Machiavelli.

Usage:
  scripts/build.py <pair>     build one pair, e.g. "1.12" or "2.proem", reporting
                              on it, then quietly refresh every other published
                              pair (footers and pair navigation change on every
                              page when a pair is added; CI rejects a stale site/)
  scripts/build.py --all      rebuild every published pair, then the index
  scripts/build.py --index    rebuild only the index (site/index.html)

A pair is "published" when both translations/NM-DISC.<pair>.md and
translations/FG-CONS.<pair>.md exist. Building a pair emits:
  site/pairs/<pair>.html           the reading page, a full document
  build/artifact-input/pairs/<pair>-content.html
                                   page content with inline style — Artifact
                                   input; build/ is not committed or published
and always refreshes, across every published pair:
  site/index.html                  contents page, full document — GitHub Pages home
  build/artifact-input/index-content.html
  site/style.css                   the shared stylesheet every page links
  site/404.html, site/sitemap.xml, site/robots.txt
  site/data/edition.json           the whole published text, paragraph-aligned
  site/data/paragraphs.csv         the same, one row per paragraph
  site/about.html                  what the edition is, title, method, licence (once,
                                   not repeated in every page's footer)
Fonts are self-hosted from site/fonts/ (fonts.css plus woff2 files, SIL OFL).

Nothing here is hand-typed from the texts or about a specific pair:
  - paragraph text comes from corpus/ (Italian) and translations/ (English)
  - a pair's editor's summary (standfirst) and translator's notes come from that pair's
    translation front-matter and its "## Notes" section
  - source and variant apparatus come from sources/provenance/ and
    sources/comparisons/ (AGENTS.md rule 4: witness decisions become source
    notes, collation notes become variant notes)
  - commentary under each paragraph comes from annotations/<unit>.md (stage 5)
  - a pair's position ("Pair N of 39") comes from links/pairing-map.md
  - the edition version comes from SCOPE.md
The only per-work constants kept in this script are bibliographic facts true
of every pair that work answers for (which four witnesses govern the whole
corpus) and the authors' fixed biographical line — see WORKS below, sourced
from SCOPE §4.
"""
import re
import sys
import html
import pathlib
import argparse
import csv
import difflib
import datetime
import functools
import io
import json
import os
import subprocess

try:
    import yaml
except ImportError:
    sys.exit("This script needs PyYAML: pip install pyyaml --break-system-packages")

ROOT = pathlib.Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Fixed, work-level bibliographic facts (SCOPE §4). These are true of every
# pair a work answers for, so they belong here rather than in any one pair's
# front-matter.
# ---------------------------------------------------------------------------
WORKS = {
    "NM-DISC": dict(
        author="Niccolò Machiavelli",
        work_title="Discorsi sopra la prima Deca di Tito Livio",
        work_dates="written c. 1513–19, printed 1531",
        source_citation=(
            'Established from the Milan edition of 1824 (<span class="sig">M</span>), '
            "page-image-backed, which governs. It was chosen because a complete scan is freely "
            "available and legible, not on textual grounds; a future edition may rely on the first "
            "printing, Blado's (Rome, 1531). Collated against the 1554 Giglio printing, Venice "
            '(<span class="sig">G</span>), which is comparison evidence only.'
        ),
        edition_year="1824",
    ),
    "FG-CONS": dict(
        author="Francesco Guicciardini",
        work_title="Considerazioni intorno ai Discorsi del Machiavelli",
        work_dates="dated between late 1529 and the first half of 1530 (Cutinelli-Rendina 2014), printed 1857",
        source_citation=(
            "Established from Canestrini 1857, <i>Opere inedite</i> vol. 1, pp. 1–65 "
            '(<span class="sig">C</span>) — the <i>editio princeps</i>, '
            "which governs. Collated against Palmarocchi 1933 "
            '(<span class="sig">P</span>): page images and the '
            "Wikisource transcription consulted as collation evidence, not reproduced "
            "(see About this edition)."
        ),
        edition_year="1857",
    ),
}

# ---------------------------------------------------------------------------
# Parsing: unit files, front-matter, notes, YAML apparatus sources
# ---------------------------------------------------------------------------

FM_LINE = re.compile(r'^([a-z_]+):\s*(.*)$')
PARA_RE = re.compile(r'^## (\S+)\s*\n+(.+?)(?=\n## |\Z)', re.S | re.M)


def parse_frontmatter(fm_text):
    meta = {}
    for line in fm_text.splitlines():
        m = FM_LINE.match(line)
        if m:
            v = m.group(2).strip()
            v = re.sub(r'\s+#.*$', '', v).strip().strip('"')
            meta[m.group(1)] = v
    return meta


def extract_paragraphs(body):
    paras = {}
    for m in PARA_RE.finditer(body):
        paras[m.group(1)] = " ".join(m.group(2).split())
    return paras


def para_order(ids):
    def key(i):
        tail = i.rsplit(".", 1)[1]
        return (0, int(tail)) if tail.isdigit() else (1, tail)
    return sorted(ids, key=key)


def parse_corpus(unit_id, work_id):
    path = ROOT / f"corpus/{work_id}/{unit_id}.md"
    t = path.read_text(encoding="utf-8")
    _, fm_text, body = t.split("---", 2)
    meta = parse_frontmatter(fm_text)
    body = body.split("\n---\n")[0]
    return meta, extract_paragraphs(body)


def parse_translation(unit_id, work_id):
    path = ROOT / f"translations/{unit_id}.md"
    t = path.read_text(encoding="utf-8")
    _, fm_text, rest = t.split("---", 2)
    meta = parse_frontmatter(fm_text)
    parts = rest.split("\n---\n")
    body = parts[0]
    notes_raw = parts[1] if len(parts) > 1 else ""
    notes_raw = re.sub(r'^\s*## Notes\s*\n', '', notes_raw.strip())
    return meta, extract_paragraphs(body), notes_raw


def load_yaml(rel_path):
    p = ROOT / rel_path
    if not p.exists():
        return None
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def pairing_map():
    """The 39 pairs, in canonical order, from links/pairing-map.md."""
    text = (ROOT / "links/pairing-map.md").read_text(encoding="utf-8")
    rows = []
    for m in re.finditer(
        r'^\|\s*(\d+)\s*\|\s*(NM-DISC\.\S+?)\s*\|\s*(FG-CONS\.\S+?)\s*\|', text, re.M
    ):
        rows.append({"n": int(m.group(1)), "nm": m.group(2), "fg": m.group(3)})
    return rows


def edition_version():
    text = (ROOT / "SCOPE.md").read_text(encoding="utf-8")
    m = re.search(r'\*\*Version\.\*\*\s*Draft\s*(\S+)', text)
    return m.group(1) if m else "?"


# ---------------------------------------------------------------------------
# Page dates (SCOPE §7: "date every page"), derived from git, never typed
# ---------------------------------------------------------------------------

def _git(*args):
    """Read-only git query; GIT_OPTIONAL_LOCKS=0 keeps `status` from taking index.lock."""
    try:
        out = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                             env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"), check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def pair_sources(pair):
    nm, fg = f"NM-DISC.{pair}", f"FG-CONS.{pair}"
    return [f"corpus/NM-DISC/{nm}.md", f"corpus/FG-CONS/{fg}.md",
            f"translations/{nm}.md", f"translations/{fg}.md",
            f"annotations/{nm}.md", f"annotations/{fg}.md",
            f"sources/provenance/NM-DISC/{nm}-establishment.yml",
            f"sources/provenance/FG-CONS/{fg}-establishment.yml",
            f"sources/comparisons/NM-DISC/{nm}-witness-disagreements.yml",
            f"sources/comparisons/FG-CONS/{fg}-witness-disagreements.yml"]


# Front-matter fields that record provenance, not text. A commit whose changes to a
# pair's files only add, remove or alter lines starting with these keys is not a
# revision of anything a reader sees, and does not move the pair's "last revised" date.
METADATA_KEYS = ("model:", "cold_review:", "answers:", "cross_reference_added:")
# The entries of the `answers:` block (D517), which only restate the links the notes make.
ANSWERS_ENTRY = re.compile(r'^  "[0-9a-z]+": \[')


def _meta(line):
    return line.startswith(METADATA_KEYS) or bool(ANSWERS_ENTRY.match(line))

# Repository files that have moved. A commit that only rewrites references to an
# old path as the new one is housekeeping, not a revision, and does not redate.
RENAMED_PATHS = {"decisions.md": "apparatus/decision-log.md"}


def _renamed(line):
    for old, new in RENAMED_PATHS.items():
        line = line.replace(new, "\0").replace(old, new).replace("\0", new)
    return line


def last_text_revision(paths):
    """Date of the last commit touching paths that changed more than metadata lines
    (or more than references to renamed paths)."""
    log = _git("log", "--format=%H %cs", "--", *paths) or ""
    for line in log.splitlines():
        sha, date = line.split()
        diff = _git("show", "--format=", "--unified=0", sha, "--", *paths) or ""
        lines = [l for l in diff.splitlines()
                 if l[:1] in "+-" and not l.startswith(("+++ ", "--- "))]
        removed = sorted(l[1:] for l in lines if l[0] == "-" and not _meta(l[1:]))
        added = sorted(l[1:] for l in lines if l[0] == "+" and not _meta(l[1:]))
        if not removed and not added:
            continue  # metadata only
        if removed == added:
            return date  # lines moved: a revision
        if sorted(map(_renamed, removed)) != sorted(map(_renamed, added)):
            return date
        # otherwise only references to renamed paths changed
    return None


@functools.lru_cache(maxsize=None)
def pair_dates(pair):
    """(published, revised) as ISO dates.

    published: the commit that first added site/pairs/<pair>.html; today if not yet committed.
    revised: today if any of the pair's text or apparatus files has uncommitted changes;
    otherwise the date of the last commit touching them. Rebuilding an unchanged pair
    therefore leaves its dates unchanged.
    """
    today = datetime.date.today().isoformat()
    paths = [s for s in pair_sources(pair) if (ROOT / s).exists()]
    added = _git("log", "--diff-filter=A", "--format=%cs", "--", f"site/pairs/{pair}.html")
    published = added.splitlines()[-1] if added else today
    dirty = _git("status", "--porcelain", "--", *paths)
    if dirty is None or dirty:
        revised = today
    else:
        revised = last_text_revision(paths) or today
    return published, max(published, revised)


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')} {d.year}"


def dates_line(pair):
    published, revised = pair_dates(pair)
    line = f"Published {long_date(published)}"
    if revised != published:
        line += f"; last revised {long_date(revised)}"
    return line + "."


def discover_published():
    """Rows from the pairing map that have both translations on disk."""
    out = []
    for row in pairing_map():
        pair = row["nm"].split(".", 1)[1]
        if (ROOT / f"translations/{row['nm']}.md").exists() and \
           (ROOT / f"translations/{row['fg']}.md").exists():
            out.append(dict(row, pair=pair))
    return out


# ---------------------------------------------------------------------------
# Text formatting
# ---------------------------------------------------------------------------

ROMAN_VALS = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
    (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def roman(n):
    out = []
    for v, s in ROMAN_VALS:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


def nm_heading(pair, meta=None):
    """The Machiavelli column's heading, as the 1824 witness heads the unit:
    CAPITOLO N, or for a unit with no chapter number the witness's own
    heading from the corpus front-matter (`heading`), e.g. the Book II
    half-title LIBRO SECONDO over the proem (D421)."""
    _, ch = pair.split(".", 1)
    if ch.isdigit():
        return f"Capitolo {roman(int(ch))}"
    h = (meta or {}).get("heading", "")
    return h.capitalize() if h else ch.capitalize()


def fg_heading(pair, meta=None):
    """The Guicciardini column's heading, as Canestrini prints it: he adds
    `del libro II` (III) to every reply after Book I, and heads the proem's
    reply `Considerazione sul proemio del libro II` (D421)."""
    book, ch = pair.split(".", 1)
    if (meta or {}).get("heading"):
        return meta["heading"]
    of_book = f" del libro {roman(int(book))}" if book != "1" else ""
    if ch.isdigit():
        return f"Considerazione sul capitolo {roman(int(ch))}{of_book}"
    return f"Considerazione sul proemio{of_book}" if ch == "proem" else f"Considerazione sul {ch}{of_book}"


def rubric_lines(it_m, en_m, note_html=""):
    """The rubric, Italian and English; nothing where the witness prints
    none (D421), so that no empty heading line is emitted."""
    it, en = it_m.get("rubric", ""), en_m.get("rubric_en", "")
    if not it and not en:
        return ""
    em = lambda t: re.sub(r'\*([^*]+)\*', lambda m: f'<i lang="{term_lang(m.group(1))}">{m.group(1)}</i>',
                          html.escape(t))
    return (f'    <p class="rubric">{em(it)}</p>\n'
            f'    <p class="rubric">{em(en)}\n      {note_html}</p>')


def page_title(nm_en_m, fg_en_m):
    """The page heading: never an editorial title (D264). Machiavelli's
    rubric as the witness gives it; where the witness prints no rubric, its
    own heading in English (`heading_en`, D421)."""
    return (fg_en_m.get("title") or nm_en_m.get("rubric_en", "").rstrip(".")
            or nm_en_m.get("heading_en", ""))


def reader_ref(unit_id):
    """A unit as a reader cites it: Discorsi II.14, Considerazioni I.1."""
    work, book, ch = unit_id.split(".", 2)
    name = "Discorsi" if work == "NM-DISC" else "Considerazioni"
    return f"<i>{name}</i> {roman(int(book))}" + (f".{ch}" if ch.isdigit() else f", {ch}")


def sub_label(pair):
    book, ch = pair.split(".", 1)
    sep = ", " if not ch.isdigit() else "."
    return f"Discourses {roman(int(book))}{sep}{ch}, and Guicciardini's reply"


def notes_esc(s):
    """Escape and lightly render markdown used in notes/apparatus prose:
    `code` for an Italian/Latin term, *emphasis* for a loan-word."""
    s = html.escape(s)
    s = re.sub(r'`([^`]+)`', lambda m: f'<i lang="{term_lang(m.group(1))}">{m.group(1)}</i>', s)
    s = re.sub(r'\*([^*]+)\*', lambda m: f'<i lang="{term_lang(m.group(1))}">{m.group(1)}</i>', s)
    return s


_LATIN = None


def latin_terms():
    """apparatus/latin.md: the Latin words and phrases the edition italicises."""
    global _LATIN
    if _LATIN is None:
        p = ROOT / "apparatus/latin.md"
        text = p.read_text(encoding="utf-8") if p.exists() else ""
        _LATIN = {html.unescape(m.group(1)).strip().lower()
                  for m in re.finditer(r'^\|\s*`([^`]+)`\s*\|', text, re.M)}
    return _LATIN


def term_lang(phrase):
    """'la' for a term listed in apparatus/latin.md, otherwise 'it'."""
    return "la" if html.unescape(phrase).strip().lower() in latin_terms() else "it"


def parse_notes(notes_raw):
    """Split a translation's '## Notes' block into (lemma_html, text_html)
    entries. A note titled exactly "The rubric." is pulled out separately —
    it annotates the rubric line, not a numbered paragraph."""
    entries = []
    rubric_note = None
    for block in re.split(r'\n\s*\n', notes_raw.strip()):
        block = " ".join(block.split())
        if not block:
            continue
        m = re.match(r'^\*\*(.+?)\*\*\s*(.*)$', block)
        lemma, text = (m.group(1), m.group(2)) if m else (None, block)
        if lemma and lemma.strip().rstrip(".").lower() == "the rubric":
            rubric_note = link_refs(notes_esc(text))
            continue
        lem_html = notes_esc(lemma.rstrip(".")) if lemma else None
        its = re.findall(r'<i\b[^>]*>(.*?)</i>', lem_html or "")
        lem_term = its[-1] if its else (lemma or None)
        entries.append((lem_html, link_refs(notes_esc(text), term=lem_term), lemma or ""))
    return entries, rubric_note


def _norm(s):
    """Lower-case letters only, for matching a lemma against paragraph text."""
    s = html.unescape(re.sub(r'[*`]', '', s)).lower()
    return re.sub(r'[^a-zàèéìíòóùúç]+', '', s)


def locate_lemma(lemma_raw, it_paras):
    """The paragraph a note's lemma quotes. An explicit "(.02)" wins; otherwise
    the longest "..."-separated stretch of the lemma is looked for in the
    Italian. None when the lemma quotes no paragraph (the heading, say)."""
    m = re.search(r'\(\.(\d+)\)', lemma_raw)
    if m:
        for pid in it_paras:
            if pid.rsplit(".", 1)[1] == m.group(1):
                return pid
    segs = [_norm(x) for x in re.split(r'\.\.\.|…|\(\.\d+\)', lemma_raw)]
    segs = sorted((x for x in segs if len(x) >= 8), key=len, reverse=True)
    for seg in segs:
        hits = [pid for pid, t in it_paras.items() if seg in _norm(t)]
        if len(hits) == 1:
            return hits[0]
    # A word-list lemma ("sfogare, sfogarsi"): located only if every word it
    # names falls in the same single paragraph; a chapter-wide word stays unlocated.
    words = [w.strip().lower() for w in re.split(r',|/|\band\b|\.\.\.|…', re.sub(r'[*`]', '', html.unescape(lemma_raw)))]
    words = [w for w in words if len(w) >= 4 and " " not in w]
    hits = set()
    for w in words:
        pat = re.compile(r'(?<![\w])' + re.escape(w) + r'(?![\w])', re.I)
        hits |= {pid for pid, t in it_paras.items() if pat.search(html.unescape(re.sub(r'[*`]', '', t)))}
    return next(iter(hits)) if len(hits) == 1 else None


def emphasized(text, notes_raw):
    """Escape paragraph text and render markdown *emphasis* as italic,
    marking a span as Latin (rather than the Italian/loan-word default)
    when it is listed in apparatus/latin.md. Also marks up any
    [bracketed] supplied-letter notation."""
    def repl(m):
        phrase = m.group(1)
        return f'<i lang="{term_lang(phrase)}">{phrase}</i>'  # already escaped above

    out = re.sub(r'\*([^*]+)\*', lambda m: "\x00" + m.group(1) + "\x00", text)
    out = html.escape(out).replace("\x00", "\x01")
    out = re.sub(r'\x01([^\x01]+)\x01', repl, out)
    out = re.sub(r'\[([^\]\[]+)\]', r'<span class="supplied">[\1]</span>', out)
    return out


def summary_html(text):
    """The editor's summary: escaped, with markdown *emphasis* as italic
    (Latin where apparatus/latin.md lists it, otherwise Italian)."""
    out = html.escape(text)
    out = re.sub(r'\*([^*]+)\*', lambda m: f'<i lang="{term_lang(m.group(1))}">{m.group(1)}</i>', out)
    return link_refs(out)


def summary_plain(text):
    """The editor's summary as plain text, for the meta description."""
    return re.sub(r'\*([^*]+)\*', r'\1', text)


XREF = re.compile(r'\[\[((?:NM-DISC|FG-CONS)\.[0-9a-z]+\.[0-9a-z]+\.\d+)\]\]')


def xref_label(target):
    who = "Machiavelli" if target.startswith("NM-DISC") else "Guicciardini"
    return f"{who} .{target.rsplit('.', 1)[1]}"


def parse_annotations(unit_id):
    """Stage 5. annotations/<unit>.md holds one '## <paragraph id>' section per
    paragraph; each note is a '**Label.** text' block. [[UNIT.ID]] is a
    cross-reference to a paragraph on the same pair page. Returns
    {paragraph_id: [(label_html, text_html), ...]} and every target cited."""
    path = ROOT / f"annotations/{unit_id}.md"
    if not path.exists():
        return {}, set()
    text = path.read_text(encoding="utf-8")
    text = re.sub(r'^---\n.*?\n---\n', '', text, count=1, flags=re.S)
    out, targets = {}, set()
    for sec in re.split(r'^## ', text, flags=re.M)[1:]:
        pid, _, body = sec.partition("\n")
        pid = pid.strip()
        notes = []
        for block in re.split(r'\n\s*\n', body.strip()):
            block = " ".join(block.split())
            if not block:
                continue
            targets.update(XREF.findall(block))
            m = re.match(r'^\*\*(.+?)\*\*\s*(.*)$', block)
            label, t = (m.group(1).rstrip("."), m.group(2)) if m else ("Note", block)
            t = link_refs(notes_esc(t))
            t = XREF.sub(lambda x: f'<a class="xref" href="#{x.group(1)}">{xref_label(x.group(1))}</a>', t)
            notes.append((notes_esc(label), t))
        out[pid] = notes
    return out, targets


def annot_html(notes):
    """The commentary under a paragraph (Argument, History, Cross-reference),
    shown by default (review pass 5)."""
    if not notes:
        return ""
    body = "\n".join(f'<p><span class="lem">{l}.</span> {t}</p>' for l, t in notes)
    return (f'\n        <div class="annot" role="note" aria-label="Commentary">\n'
            f'          {body}\n        </div>')


def rows_html(it_paras, en_paras, notes_raw, annots=None, marks=None):
    """The facing paragraphs. Markers sit in the Italian where their lemma ends;
    on a phone reading the English alone, the same markers close the English
    paragraph."""
    annots = annots or {}
    marks = marks or {}
    out = []
    for i in para_order(it_paras):
        ms = marks.get(i) or []
        en_mk = ""
        if ms:
            en_mk = ('<span class="mk-en">' + "\u200b".join(
                re.sub(r' id="[^"]*"', "", h) for _, h in ms) + "</span>")
        out.append(
            f'''      <div class="pair" id="{i}">
        <div class="gutter"><a class="uid" href="#{i}">{i.split(".", 1)[1]}</a></div>
        <div class="col it" lang="it">{marked(it_paras[i], ms)}</div>
        <div class="col en" lang="en">{emphasized(en_paras[i], notes_raw)}{en_mk}</div>{annot_html(annots.get(i))}
      </div>''')
    return "\n".join(out)


def backlink(pid):
    return (f'<a class="loc" href="#{pid}" title="Back to the paragraph">'
            f'¶\u202f{pid.rsplit(".", 1)[1]}</a> ') if pid else ""


def notes_html(entries, unit_id, it_paras, marks):
    """Translator's notes, numbered, each linked back to a marker where its lemma
    stands in the Italian. A note whose lemma quotes no paragraph (the heading,
    say) is listed unmarked."""
    if not entries:
        return "<p>No translator's notes recorded for this pair.</p>"
    order = {p: n for n, p in enumerate(para_order(it_paras))}
    keyed, last = [], (-1, -1)
    for lemma, text, raw in entries:
        pid = locate_lemma(raw, it_paras) if raw else None
        if pid:
            pos = find_end(re.sub(r'[*`]', '', raw), it_paras[pid])
            last = (order[pid], len(it_paras[pid]) if pos is None else pos)
        keyed.append((last, lemma, text, raw, pid))   # an unplaced note stays after its predecessor
    keyed.sort(key=lambda x: x[0])
    out = []
    for k, (_, lemma, text, raw, pid) in enumerate(keyed, 1):
        nid = f"n-{unit_id}-{k}"
        if pid:
            marks.setdefault(pid, []).append(
                (re.sub(r'[*`]', '', raw), f'<sup class="mk mk-n"><a id="m-{nid}" href="#{nid}" '
                                          f'title="Note {k}">{k}</a></sup>'))
            num = f'<a class="mk" href="#m-{nid}">{k}</a> '
        else:
            num = f'<span class="mk">{k}</span> '
        lem = f'<span class="lem">{lemma}.</span> ' if lemma else ""
        out.append(f'<p id="{nid}">{num}{backlink(pid)}{lem}{text}</p>')
    return "\n".join(out)


# Review pass 2: each source note links to the page of the scan it cites, at the
# Internet Archive. The BookReader's /page/nN/ is the zero-based index of the
# item's accessible pages, which is also the index of its derived PDF, so the
# recorded `source_pdf_zero_based_pages` give the link (checked 2026-11-25: for the
# 1824 against discorsisopralap01mach_page_numbers.json, n211 is printed p. 192; for
# Canestrini by eye, n92 is printed p. 54). The two I.12
# units predate those records; their opening pages are read off the extracts.
GOVERNING_WIT = {"NM-DISC": "WIT-NM-DISC-1824-IA", "FG-CONS": "WIT-FG-CONS-1857-CANESTRINI"}
LEGACY_PAGES = {  # unit: (archive identifier, zero-based index, printed page) -- extracts' first page
    "NM-DISC.1.12": ("discorsisopralap01mach", 81, "p. 62 (where it opens)"),
    "FG-CONS.1.12": ("bub_gb_F_YZsP2XjO8C", 65, "pp. 27\u201330"),
}


def ia_link(identifier, n, label):
    return (f'<a href="https://archive.org/details/{identifier}/page/n{n}/mode/1up" '
            f'title="The page image at the Internet Archive">{label}</a>')


def witness_pages(work_id, unit_id):
    """(archive identifier, zero-based index of the opening page, printed range or page, volume)."""
    if unit_id in LEGACY_PAGES:
        ident, n, p = LEGACY_PAGES[unit_id]
        return ident, n, p, 1 if work_id == "NM-DISC" else None
    suffix = unit_id.split(".", 1)[1]
    prov = load_yaml(f"sources/provenance/{work_id}/{GOVERNING_WIT[work_id]}.{suffix}.yml") or {}
    loc = prov.get("chapter_locator") or prov.get("unit_locator") or {}
    pdf = loc.get("source_pdf_zero_based_pages") or []
    ident = (prov.get("acquisition") or {}).get("archive_identifier")
    est = load_yaml(f"sources/provenance/{work_id}/{unit_id}-establishment.yml") or {}
    m = re.search(r"printed pp?\.\s*(\d+)(?:\s*[-\u2013]\s*(\d+))?", str(est.get("boundaries", "")))
    if not (ident and pdf and m):
        return None
    first, last = m.group(1), m.group(2)
    pages = f"pp. {first}\u2013{last}" if last and last != first else f"p. {first}"
    return ident, pdf[0], pages, loc.get("volume")


def source_html(work_id, unit_id, corpus_meta):
    lines = [f'<p data-witness="{corpus_meta.get("governing_witness", GOVERNING_WIT[work_id])}">'
             f"{WORKS[work_id]['source_citation']}</p>"]
    wp = witness_pages(work_id, unit_id)
    if wp:
        ident, n, pages, vol = wp
        where = f"vol. {vol}, " if vol else ""
        lines.append(f"<p>This {'chapter' if work_id == 'NM-DISC' else 'reply'} is on "
                     f"{where}{ia_link(ident, n, pages)} of the {WORKS[work_id]['edition_year']} "
                     f"scan at the Internet Archive.</p>")
    if corpus_meta.get("paragraph_divisions") == "editorial":
        lines.append(
            "<p>Paragraph divisions are editorial. The witness prints the chapter "
            "as one unbroken block.</p>"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Reader apparatus (review pass 3). Variants as a conventional apparatus
# (lemma ] reading siglum, one entry per locus), note markers in the reading
# text, and the edition's process kept off the page: passes, the collator,
# witness and record identifiers stay in sources/; D- and O-numbers are
# links into the published decision log (site/decisions.html).
# ---------------------------------------------------------------------------

# Sigla, proposed in review pass 3. Change them here and nowhere else.
SIGLA = {"witness_1824": "M", "witness_1554": "G", "witness_1857": "C", "witness_1933": "P"}
SIGLA_TABLE = {
    "NM-DISC": [("M", "Milan 1824, which governs"), ("G", "Venice, Giglio, 1554")],
    "FG-CONS": [("C", "Canestrini 1857, which governs"),
                ("P", "Palmarocchi 1933, edited from the autograph")],
}
GOVERNING_KEY = {"NM-DISC": "witness_1824", "FG-CONS": "witness_1857"}
WITNESS_SIGLUM = {"WIT-NM-DISC-1824-IA": "M", "WIT-NM-DISC-1554-IA": "G",
                  "WIT-FG-CONS-1857-CANESTRINI": "C", "WIT-FG-CONS-1933-PALMAROCCHI": "P"}
# Rules of procedure (how a page was read), not rulings on a reading: not cited
# in an apparatus entry.
PROCEDURAL = {"D199", "D203", "D230", "D302", "D426"}
REPO_URL = "https://github.com/davidmcdougall/conversation-with-machiavelli"
DLOG = "../decisions.html"

REC_ID = re.compile(r'\b(?:FG-CONS|NM-DISC)-[IVX]+(?:\d+|proem)-[A-Z]\d{3}\b')
DREF = re.compile(r'\b([DO])(\d{1,3})\b')

_FOLD = str.maketrans("àáâäèéêëìíîïòóôöùúûüÀÁÂÈÉÊÌÍÎÒÓÔÙÚÛſßvjVJ",
                      "aaaaeeeeiiiioooouuuuAAAEEEIIIOOOUUUssuiUI")


def fold(s):
    """Lower-case, accents, long s, u/v and i/j folded; length-preserving."""
    return s.translate(_FOLD).lower()


@functools.lru_cache(maxsize=None)
def dlog_ids():
    """Every D- and O-number with a row in apparatus/decision-log.md."""
    text = (ROOT / "apparatus/decision-log.md").read_text(encoding="utf-8")
    return frozenset(re.findall(r'^\|\s*([DO]\d+)\s*\|', text, re.M))


@functools.lru_cache(maxsize=None)
def dec_files():
    return {p.name[:7]: p.name for p in (ROOT / "decisions").glob("DEC-*.md")}


@functools.lru_cache(maxsize=None)
def nota_autograph():
    """Record id -> the autograph's reading, where Palmarocchi's Nota names a
    Canestrini reading as an error against the autograph (review pass 2).
    Entries the basis file marks as an anomaly are left out."""
    d = load_yaml("sources/comparisons/FG-CONS/WIT-FG-CONS-1933-basis.yml") or {}
    return {e["record"]: str(e.get("autograph", ""))
            for e in d.get("canestrini_errors_named_by_1933") or []
            if e.get("record") and not e.get("anomaly")}


def strip_record_ids(s):
    """Drop collation-record identifiers from reader prose, tidying the brackets
    they sat in: "(FG-CONS-I16-D002; D216)" -> "(D216)"."""
    s = REC_ID.sub("\x04", s)
    s = re.sub(r'\x04\s*[;,]\s*', '', s)
    s = re.sub(r'\s*[;,]\s*\x04', '', s)
    s = re.sub(r'\s*\(\x04\)', '', s)
    return s.replace("\x04", "")


def link_refs(s, dlog=DLOG, term=None):
    """D- and O-numbers become links to their rows in the decision log; DEC-
    records link to their files in the repository; a mention of the log's
    file becomes a link to the published log. Applied to escaped HTML."""
    s = strip_record_ids(s)
    s = s.replace("apparatus/decision-log.md", f'<a href="{dlog}">the decision log</a>')
    s = re.sub(r'\bDEC-(\d{3})\b', lambda m: (
        f'<a class="dref" href="{REPO_URL}/blob/HEAD/decisions/{dec_files()[m.group(0)]}">{m.group(0)}</a>'
        if m.group(0) in dec_files() else m.group(0)), s)
    ids = dlog_ids()
    s = DREF.sub(lambda m: (
        f'<a class="dref" href="{dlog}#{m.group(1)}{int(m.group(2)):02d}">{m.group(0)}</a>'
        if f"{m.group(1)}{int(m.group(2)):02d}" in ids else m.group(0)), s)
    root = dlog[:-len("decisions.html")] if dlog.endswith("decisions.html") else ""
    # Review pass 5: who ruled is process; the reader needs only that it was ruled.
    s = re.sub(r'\b([Pp]ut to|[Rr]uled by) David\b', r'\1 the editor', s)
    s = re.sub(r'\bSCOPE §3\b', f'<a class="aref" href="{REPO_URL}/blob/HEAD/SCOPE.md">the terminology policy</a>', s)
    return link_apparatus(s, root, term)


# Review pass 5: the reference files the notes cite are published pages, and
# every mention of one on a page links to it, to the row of the term the note
# has just named where that row exists. Files that are working papers rather
# than reader pages link to the repository.
MENTION = re.compile(
    r'\b(?:apparatus/)?(?P<g>[Gg]lossary)(?:\.md)?\b'
    r'|\b(?:apparatus/)?(?P<n>names)\.md\b'
    r'|\b(?:apparatus/)?(?P<l>latin)\.md\b'
    r'|\b(?:apparatus/)?(?P<r>[Rr]egister|[Pp]roblematic)\.md\b')
REPO_FILES = {"register": "apparatus/register.md", "problematic": "apparatus/problematic.md"}


def link_apparatus(s, root="", term=None):
    """Link mentions of the glossary, the names and the Latin list in escaped
    HTML. The anchor is the row of the italic term the mention follows (or,
    for "glossary <i>term</i>", precedes), when the page lists it."""
    parts = re.split(r'(<[^>]+>)', s)
    out, depth_a, in_i, last, seen = [], 0, False, term, []
    for k, part in enumerate(parts):
        if part.startswith("<"):
            if re.match(r'<a\b', part):
                depth_a += 1
            elif part.startswith("</a"):
                depth_a = max(0, depth_a - 1)
            elif re.match(r'<i\b', part):
                in_i = True
            elif part.startswith("</i"):
                in_i = False
            out.append(part)
            continue
        if in_i:
            last = part
        if depth_a or in_i or not part:
            out.append(part)
            seen.append(part)
            continue

        def repl(m, k=k):
            kind = next(g for g in "gnlr" if m.group(g))
            word = m.group(kind)
            if kind == "r":
                return (f'<a class="aref" href="{REPO_URL}/blob/HEAD/{REPO_FILES[word.lower()]}">'
                        f'{word.lower()}</a>')
            page = {"g": "glossary", "n": "names", "l": "latin"}[kind]
            term = last
            if (kind == "g" and part[m.end():] in ("", " ") and k + 2 < len(parts)
                    and re.match(r'<i\b', parts[k + 1])):
                term = parts[k + 2]      # "glossary <i>grado</i>": the term follows
            anchor = ref_anchor(page, term) if term else None
            if kind == "n" and not anchor:
                pat, forms = names_english()
                before = html.unescape("".join(seen) + part[:m.start()])
                hit = pat.search(before[-60:]) if pat else None
                hits = [h for h in (pat.finditer(before[-60:]) if pat else [])
                        if len(before[-60:]) - h.end() <= 3]   # "Livy (names)": the form ends at the mention
                anchor = forms[hits[-1].group(1)] if hits else None
            frag = f"#{anchor}" if anchor else ""
            text = {"g": word, "n": "names", "l": "Latin words"}[kind]
            return f'<a class="aref" href="{root}{page}.html{frag}">{text}</a>'
        out.append(MENTION.sub(repl, part))
        seen.append(part)
    return "".join(out)


def find_end(needle, raw):
    """Where `needle` (a lemma, in any of the witnesses' spellings) ends in the
    paragraph's markdown `raw`, or None. Tries the whole lemma, then each
    "..."-separated piece, longest first, then its first and last four words."""
    f = fold(raw)
    pieces = [p for p in re.split(r'\.\.\.|…', re.sub(r'\(\.\d+\)', '', needle)) if p.strip()]
    tries = []
    for p in sorted(pieces, key=len, reverse=True):
        w = re.findall(r"[^\W\d_]+", fold(p))
        if w:
            tries += [w, w[:4], w[-4:]]
    # a word-list lemma ("mancando, manchino"): any one of its words, if it
    # occurs once in the paragraph
    # longest first; equal lengths, the word nearer the lemma's end first, so
    # the order never depends on set iteration (PYTHONHASHSEED)
    words = [x for p in pieces for x in re.findall(r"[^\W\d_]{4,}", fold(p))]
    tries += [[x] for x in sorted(dict.fromkeys(words),
                                  key=lambda x: (-len(x), -words.index(x)))]
    for w in tries:
        pat = r'(?<![^\W\d_])' + r'[\W\d_]+'.join(map(re.escape, w)) + r'(?![^\W\d_])'
        hits = list(re.finditer(pat, f))
        if len(hits) == 1 or (hits and w == tries[0]):
            end = hits[0].end()
            while end < len(raw) and raw[end] in "]*" and (
                    raw[end] == "]" or raw[:end].count("*") % 2 == 1):
                end += 1
            return end
    return None


def marked(raw, marks):
    """Paragraph markdown with each marker inserted where its lemma ends (at the
    paragraph's end where the lemma cannot be found), rendered to HTML."""
    spots = []
    for k, (needle, mk) in enumerate(marks):
        pos = find_end(needle, raw) if needle else None
        spots.append((len(raw) if pos is None else pos, k))
    out = raw
    for pos, k in sorted(spots, reverse=True):
        out = out[:pos] + f"\x02{k}\x03" + out[pos:]
    rendered = emphasized(out, "")
    return re.sub(r'\x02(\d+)\x03', lambda m: marks[int(m.group(1))][1], rendered)


def mk_letter(n):
    """a, b, ... z, aa, ab ... for the nth variant of a unit (1-based)."""
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(97 + r) + s
    return s


def _clean_reading(s):
    """A witness reading as a reader sees it: no paragraph hints, no notes on
    who read what; a letter the print leaves doubtful shown as alternatives."""
    s = str(s)
    s = re.sub(r'\s*\(\.\d+(?:[-–]\d+)?\)', '', s)
    s = re.sub(r'\b(?:doubtful|doubted) (?:to|by) both readers\b', 'unclear in the print', s)
    s = re.sub(r'\s*\((?=[^()]*(?:\breaders?\b|\bpass\b|doubt|\bsample\b|\bcrops?\b|collator|\b[AB]\b))[^()]*\)', '', s)
    s = re.sub(r'⟨([^|⟩]+)\|([^⟩]+)⟩', lambda m: f"{m.group(1)} (or {m.group(2).replace('|', ', ')})", s)
    s = re.sub(r'\[([^\]/\s]+)\s*/\s*([^\]]+)\]', r'\1 (or \2)', s)
    return s.replace("`", "").strip()


def _tok(s):
    """Tokens with comparison keys; a token of punctuation alone travels with
    the word before it, as the 1554 and 1857 compositors spaced it."""
    toks = []
    for t in re.findall(r"\(or [^)]*\)|\S+", s):
        if toks and (re.fullmatch(r"[^\w\[\]]+", t) or t.startswith("(or ")):
            toks[-1] = toks[-1] + " " + t
        else:
            toks.append(t)
    return [(t, re.sub(r"[\s\[\]]", "", fold(t)).replace("&", "e")) for t in toks]


def trim(lemma, readings, anchor=None):
    """The smallest stretch in which the lemma and the readings differ, found by
    aligning words (spelling folded). Where the lemma is the edition's own text,
    the governing witness's reading (`anchor`, its index) fixes the stretch, so
    that a second difference elsewhere in a comparison reading does not widen it.
    A reading that only adds or omits keeps one word of context."""
    L = _tok(lemma)
    R = [_tok(r) for r in readings]
    if not L or not all(R):
        return lemma, readings
    if anchor is not None and len(R) > 1 and len(L) < min(len(x) for x in R):
        # The edition's own reading is given for the word alone, the witnesses
        # with their context: find the stretch in which the witnesses differ
        # from each other, and keep the lemma as given.
        base = " ".join(t for t, _ in R[anchor])
        others = [r for n, r in enumerate(readings) if n != anchor]
        b_txt, o_txts = trim(base, others)
        o_iter = iter(o_txts)
        return lemma, [b_txt if n == anchor else next(o_iter) for n in range(len(readings))]
    lk = [k for _, k in L]
    ops = [difflib.SequenceMatcher(None, lk, [k for _, k in x], autojunk=False).get_opcodes() for x in R]
    use = [anchor] if anchor is not None else range(len(R))
    spans = [(i1, i2) for n in use for t, i1, i2, _, _ in ops[n] if t != "equal"]
    if not spans and anchor is not None:
        spans = [(i1, i2) for o in ops for t, i1, i2, _, _ in o if t != "equal"]
    if not spans:
        return lemma, readings          # differ in spelling only: keep the whole
    a, b = min(x for x, _ in spans), max(y for _, y in spans)
    if a == b:
        a, b = (a - 1, b) if a else (a, b + 1)
    out = []
    for x, o in zip(R, ops):
        js = []
        for t, i1, i2, j1, j2 in o:
            if t == "equal":
                lo, hi = max(i1, a), min(i2, b)
                if lo < hi:
                    js += [j1 + lo - i1, j1 + hi - i1]
            elif max(i1, a) < min(i2, b) or (i1 == i2 and a <= i1 <= b):
                js += [j1, j2]
        out.append(" ".join(t for t, _ in x[min(js):max(js)]) if js else "")
    return " ".join(t for t, _ in L[a:b]), out


def rec_pid(loc, unit_id, it_paras):
    loc = str(loc or "")
    m = re.match(re.escape(unit_id) + r'\.(\w+)', loc)
    if m and f"{unit_id}.{m.group(1)}" in it_paras:
        return f"{unit_id}.{m.group(1)}"
    m = re.match(r'paragraph \.?(\d+)', loc)
    if m and f"{unit_id}.{int(m.group(1)):02d}" in it_paras:
        return f"{unit_id}.{int(m.group(1)):02d}"
    return None


def refs_of(*texts):
    seen = []
    for t in texts:
        for kind, num in DREF.findall(str(t or "")):
            ref = f"{kind}{int(num):02d}"
            if ref not in seen and ref not in PROCEDURAL:
                seen.append(ref)
    return seen


def app_entries(work_id, unit_id, it_paras, cited):
    """One entry per locus, from the collation records and the establishment
    record's corrections. A record marked `publish_as_variant_note: false` is
    left off unless it carries a ruling cited nowhere else on the page (D230)."""
    gov = GOVERNING_KEY[work_id]
    entries, rules = [], []
    data = load_yaml(f"sources/comparisons/{work_id}/{unit_id}-witness-disagreements.yml") or {}
    systematic = False
    for r in data.get("records") or []:
        cls = str(r.get("class", ""))
        if cls.startswith("systematic"):
            systematic = True
            continue
        refs = refs_of(r.get("rationale"), r.get("established"))
        if r.get("publish_as_variant_note") is False:
            if work_id == "FG-CONS":
                rules += [d for d in refs if d not in cited and d not in rules]
            continue
        est = r.get("established")
        wkeys = [k for k in r if k.startswith("witness_")]
        provisional = ""
        if est in r:
            lem, lem_sig = r[est], (None if est == gov else SIGLA.get(est))
            rd = [(r[k], SIGLA.get(k, k)) for k in wkeys if k != est]
        else:
            lem, lem_sig = str(est or ""), None
            m = re.search(r'\s*\(provisional, (O\d+)\)', lem)
            if m:
                lem, provisional = lem.replace(m.group(0), ""), " (provisional)"
            rd = [(r[k], SIGLA.get(k, k)) for k in wkeys]
        heading = cls in ("heading", "rubric") or str(r.get("locator")) in ("heading", "rubric")
        base_pid = None if heading else rec_pid(r.get("locator"), unit_id, it_paras)
        split = lambda x: re.split(r'\s*(?:\.\.\.|…)\s*', str(x))
        segs = [split(lem)] + [split(x) for x, _ in rd]
        if len({len(x) for x in segs}) != 1:
            segs = [[str(lem)]] + [[str(x)] for x, _ in rd]
        nota = nota_autograph().get(r.get("id"))
        for i in range(len(segs[0])):
            hint = re.search(r'\(\.(\d+)\)', segs[0][i])
            pid = (f"{unit_id}.{hint.group(1)}" if hint and f"{unit_id}.{hint.group(1)}" in it_paras
                   else base_pid)
            anchor = next((n for n, (_, sg) in enumerate(rd) if sg == SIGLA[gov]), None) if est not in r else None
            l_txt, r_txts = trim(_clean_reading(segs[0][i]), [_clean_reading(x[i]) for x in segs[1:]], anchor)
            readings, agree = [], []
            for (txt, (_, sig)) in zip(r_txts, rd):
                if txt.strip() and [k for _, k in _tok(txt)] == [k for _, k in _tok(l_txt)]:
                    agree.append(sig)
                    continue
                note = ""
                if nota and sig == "P" and (len(segs[0]) == 1 or fold(nota) in fold(txt)):
                    note = " (autograph, per its Nota)"
                readings.append((txt, sig, note))
            seg_sig = lem_sig
            if agree and len(agree) < len(rd):
                seg_sig = " ".join(([lem_sig] if lem_sig else []) + agree)
            elif agree:
                readings = [(t, s_, "") for t, s_ in zip(r_txts, [sg for _, sg in rd])]
            label = ("rubric" if cls == "rubric" else "heading") if heading else str(r.get("locator", ""))
            entries.append(dict(pid=pid, label=label,
                                lemma=l_txt + provisional, lemma_sig=seg_sig, readings=readings,
                                refs=refs, needle=_clean_reading(segs[0][i])))
    prov = load_yaml(f"sources/provenance/{work_id}/{unit_id}-establishment.yml") or {}
    for c in prov.get("corrections") or []:
        ev = str(c.get("evidence", ""))
        sig = "P" if "1933" in ev else "G" if "1554" in ev else None
        loc = str(c.get("locator", ""))
        heading = loc in ("heading", "rubric")
        l_txt, (r_txt,) = trim(_clean_reading(c.get("now", "")), [_clean_reading(c.get("was", ""))])
        entries.append(dict(pid=None if heading else rec_pid(loc, unit_id, it_paras),
                            label=loc, lemma=l_txt, lemma_sig=sig,
                            readings=[(r_txt, SIGLA[gov], "")], refs=refs_of(ev),
                            needle=_clean_reading(c.get("now", ""))))
    # one entry per locus: a correction also kept as a collation record is shown once
    seen, out = set(), []
    n_records = len(entries) - len(prov.get("corrections") or [])
    for n, e in enumerate(entries):
        k = (e["pid"], re.sub(r"\W", "", fold(e["lemma"])))
        dup = k in seen or (n >= n_records and any(
            p == e["pid"] and k[1] and k[1] in lem for p, lem in seen))
        if not dup:
            seen.add(k)
            out.append(e)
    order = {pid: n for n, pid in enumerate(para_order(it_paras))}
    def key(e):
        if e["pid"] is None:
            return (-1, 0)
        pos = find_end(e["needle"], it_paras[e["pid"]])
        return (order[e["pid"]], pos if pos is not None else 10 ** 6)
    out.sort(key=key)
    return out, systematic, rules


def variants_html(work_id, unit_id, it_paras, marks, cited):
    entries, systematic, rules = app_entries(work_id, unit_id, it_paras, cited)
    out = [sigla_html(work_id)]
    for n, e in enumerate(entries, 1):
        letter = mk_letter(n)
        vid = f"v-{unit_id}-{letter}"
        if e["pid"]:
            marks.setdefault(e["pid"], []).append(
                (e["needle"], f'<sup class="mk mk-v"><a id="m-{vid}" href="#{vid}" '
                              f'title="Variant {letter}">{letter}</a></sup>'))
            head = f'<a class="mk" href="#m-{vid}">{letter}</a> {backlink(e["pid"])}'
        else:
            head = f'<span class="mk">{letter}</span> <span class="loc">{e["label"]}</span> '
        lem_sig = f' <span class="sig">{e["lemma_sig"]}</span>' if e["lemma_sig"] else ""
        rds = "; ".join((f'<span lang="it">{notes_esc(t)}</span>' if t.strip() else "<i>om.</i>")
                        + f' <span class="sig">{s}</span>{note}' for t, s, note in e["readings"])
        refs = (" (" + ", ".join(link_refs(d) for d in e["refs"]) + ")") if e["refs"] else ""
        out.append(f'<p id="{vid}">{head}<span class="lem" lang="it">{notes_esc(e["lemma"])}</span>'
                   f'{lem_sig}&#8202;]&#8202; {rds}{refs}</p>')
    if systematic:
        out.append("<p>Orthography, capitalization, word division and punctuation follow "
                   "the governing witness throughout; no reading is hybridized between "
                   "witnesses.</p>")
    if rules:
        out.append("<p>Where the 1857 print leaves a point or a letter in doubt and no entry above "
                   "says otherwise, the reading follows P ("
                   + ", ".join(link_refs(d) for d in rules) + ").</p>")
    if len(out) == 1:
        out.append("<p>No variants recorded.</p>")
    return "\n".join(out)


def sigla_html(work_id):
    return ('<p class="sigla">' + " · ".join(
        f'<span class="sig">{s}</span> {d}' for s, d in SIGLA_TABLE[work_id]) + "</p>")


def more_label(notes, variants):
    """The toggle over the lexical and textual notes: how many of each."""
    n = len(re.findall(r'<p id="n-', notes))
    v = len(re.findall(r'<p id="v-', variants))
    parts = [f"{n} note{'s' if n != 1 else ''}" if n else "", f"{v} variant{'s' if v != 1 else ''}" if v else ""]
    what = " and ".join(p for p in parts if p) or "sigla"
    return f'Notes and variants <span class="hint">· {what}</span>'


# Opens the notes-and-variants toggle when a marker in the text, or an address
# in the URL, points inside it.
OPEN_SCRIPT = """<script>
(function () {
  function reveal(id) {
    var el = id && document.getElementById(id);
    if (!el) return;
    for (var d = el.closest("details"); d; d = d.parentElement && d.parentElement.closest("details")) d.open = true;
    el.scrollIntoView();
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a) return;
    var id = decodeURIComponent(a.getAttribute("href").slice(1)), el = document.getElementById(id);
    if (el && el.closest("details:not([open])")) { e.preventDefault(); history.pushState(null, "", "#" + id); reveal(id); }
  });
  function fromHash() { reveal(decodeURIComponent(location.hash.slice(1))); }
  window.addEventListener("hashchange", fromHash);
  if (location.hash) document.addEventListener("DOMContentLoaded", fromHash);
})();
</script>"""


def open_items_note(nm_meta, fg_meta):
    items = []
    for label, meta in (("Machiavelli side", nm_meta), ("Guicciardini side", fg_meta)):
        v = meta.get("open_for_david", "none")
        if not v.lower().startswith("none"):
            items.append(f"{label} — {v}")
    # Internal detail (who, item codes) stays in the front-matter; the page says only whether any remain.
    if not items:
        return "No open questions on this pair."
    return "Some translation questions on this pair are still open."


# ---------------------------------------------------------------------------
# Shared look
# ---------------------------------------------------------------------------

# Fonts are self-hosted from site/fonts/ (SIL OFL; licences alongside), so no
# reader's request goes to a third party and a blocked font host cannot drop the
# page to Times. {root} is the path from the page to the site root.
STYLE = '''<link rel="stylesheet" href="{root}fonts/fonts.css">
<style>
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; }
img { max-width: 100%; }
[hidden] { display: none !important; }
:root {
  --paper:      #EDEEEC;
  --paper-sunk: #E4E6E3;
  --ink:        #1B1E1C;
  --ink-muted:  #4A504C;
  --ink-faint:  #606662;
  --rule:       #C9CDC8;
  --rule-faint: #DCDFDB;
  --nm:         #3A5A6B;
  --fg:         #6E5A3C;
  --serif: "EB Garamond", "Iowan Old Style", Palatino, "Palatino Linotype", Georgia, serif;
  --sans:  "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
  --mono:  "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --paper:      #161917;
    --paper-sunk: #1D211E;
    --ink:        #E3E6E1;
    --ink-muted:  #ABB1AB;
    --ink-faint:  #8C928D;
    --rule:       #343934;
    --rule-faint: #262B27;
    --nm:         #8FB4C6;
    --fg:         #C4A97C;
  }
}
:root[data-theme="dark"] {
  --paper:      #161917;
  --paper-sunk: #1D211E;
  --ink:        #E3E6E1;
  --ink-muted:  #ABB1AB;
  --ink-faint:  #8C928D;
  --rule:       #343934;
  --rule-faint: #262B27;
  --nm:         #8FB4C6;
  --fg:         #C4A97C;
}

body {
  background: var(--paper);
  color: var(--ink);
  font-family: var(--serif);
  font-size: 17px;
  line-height: 1.62;
  -webkit-font-smoothing: antialiased;
}
.wrap { max-width: 1160px; margin: 0 auto; padding-inline: 20px; padding-block: 0 0; }

/* ---- masthead ---- */
.masthead { padding-block: 56px 32px; border-bottom: 1px solid var(--rule); }
.eyebrow {
  font-family: var(--sans); font-size: 11px; font-weight: 600;
  letter-spacing: .14em; text-transform: uppercase; color: var(--ink-faint);
  margin: 0 0 18px; text-wrap: balance;
}
.eyebrow a { color: inherit; text-decoration: none; }
.eyebrow a:hover, .eyebrow a:focus { color: var(--ink); }
h1 {
  font-family: var(--serif); font-weight: 400; font-size: clamp(30px, 5vw, 44px);
  line-height: 1.12; margin: 0 0 14px; text-wrap: balance; letter-spacing: -0.01em;
}
h1 .sub { display: block; font-style: italic; color: var(--ink-muted); font-size: .52em; margin-top: 12px; letter-spacing: 0; }
.standfirst {
  font-family: var(--serif); font-size: 18px; line-height: 1.55;
  color: var(--ink); max-width: 60ch; margin: 22px 0 0;
}
.sf-label {
  display: block; font-family: var(--sans); font-weight: 600; font-size: 10.5px;
  letter-spacing: .13em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 6px;
}
.index .standfirst { font-size: 17px; color: var(--ink-muted); }

/* ---- the pairing device ---- */
.pairing {
  display: flex; align-items: stretch; gap: 0; margin: 30px 0 0;
  border: 1px solid var(--rule); border-radius: 2px; overflow: hidden;
  font-family: var(--sans); background: var(--paper-sunk);
}
.pairing > div { flex: 1 1 0; padding: 13px 16px; min-width: 0; }
.pairing .who { font-size: 11px; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; margin-bottom: 4px; }
.pairing .nm-side .who { color: var(--nm); }
.pairing .fg-side .who { color: var(--fg); }
.pairing .what { font-size: 13.5px; color: var(--ink-muted); }
.pairing .arrow {
  flex: 0 0 auto; display: flex; align-items: center; justify-content: center;
  padding-inline: 14px; color: var(--ink-faint); font-size: 15px;
  border-inline: 1px solid var(--rule);
}

/* ---- pair-to-pair navigation ---- */
.pairnav {
  display: flex; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  margin-top: 18px; font-family: var(--sans); font-size: 12.5px;
  color: var(--ink-muted);
}
.pairnav a { text-decoration: none; color: var(--ink-muted); }
.pairnav a:hover, .pairnav a:focus { color: var(--ink); text-decoration: underline; }

/* ---- work sections ---- */
.work { padding-block: 52px 0; }
.work-head { display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; margin-bottom: 6px; }
.work-head .tag {
  font-family: var(--sans); font-size: 10.5px; font-weight: 600; letter-spacing: .12em;
  text-transform: uppercase; padding: 4px 8px 3px; border-radius: 2px; color: var(--paper);
  align-self: center;
}
.work-head .cite { font-family: var(--sans); font-size: 13px; color: var(--ink-faint); }
.work.nm .tag { background: var(--nm); }
.work.fg .tag { background: var(--fg); }
h2 { font-family: var(--serif); font-weight: 500; font-size: 25px; margin: 0; letter-spacing: -0.005em; }
.rubric {
  font-style: italic; color: var(--ink-muted); max-width: 70ch;
  margin: 10px 0 0; font-size: 16.5px; line-height: 1.5;
}
.rubric i { font-style: normal; }
.rubric-note {
  font-family: var(--sans); font-style: normal; font-size: 12px;
  color: var(--ink-faint); margin-top: 7px;
}
.colheads a { color: inherit; text-decoration-color: var(--rule); }
.licence-line { font-family: var(--sans); font-size: 12px; color: var(--ink-faint); }
.colheads {
  display: grid; grid-template-columns: 66px 1fr 1fr; gap: 0 28px;
  margin-top: 30px; padding-bottom: 7px; border-bottom: 1px solid var(--rule);
  font-family: var(--sans); font-size: 10.5px; font-weight: 600;
  letter-spacing: .13em; text-transform: uppercase; color: var(--ink-faint);
}

/* ---- the facing pair ---- */
.pair {
  display: grid; grid-template-columns: 66px 1fr 1fr; gap: 0 28px;
  padding-block: 22px; border-bottom: 1px solid var(--rule-faint);
  scroll-margin-top: 20px;
}
.pair:target { background: var(--paper-sunk); }
.annot { grid-column: 2 / -1; margin-top: 14px; padding: 2px 0 2px 14px; border-left: 2px solid var(--rule);
  font-family: var(--sans); font-size: 14.5px; line-height: 1.6; color: var(--ink-muted); }
.annot p { margin: 0 0 8px; max-width: 72ch; }
.annot p:last-child { margin-bottom: 0; }
.annot .lem { font-weight: 600; color: var(--ink); }
.annot .xref { color: inherit; text-decoration: underline; text-decoration-color: var(--rule);
  text-underline-offset: 2px; white-space: nowrap; }
.gutter { padding-top: 4px; }
sup.mk { font-family: var(--sans); font-size: 10.5px; line-height: 0; vertical-align: super;
  margin-left: 1px; font-style: normal; }
sup.mk a { color: var(--nm); text-decoration: none; padding: 0 1px; }
.fg sup.mk a { color: var(--fg); }
sup.mk-v a { font-style: italic; }
sup.mk a:hover, sup.mk a:focus { text-decoration: underline; }
.mk-en { display: none; }
.col { overflow-wrap: break-word; }
.apparatus .mk { font-family: var(--sans); font-size: 11.5px; font-weight: 600; color: var(--ink);
  text-decoration: none; margin-right: .3em; }
.app-variants .mk { font-style: italic; }
.apparatus .sigla { column-span: all; margin-bottom: 14px; }
a.dref { color: inherit; text-decoration: underline; text-decoration-color: var(--rule);
  text-underline-offset: 2px; white-space: nowrap; }
.refpage, .intro { padding-block: 34px 0; }
.refpage table, .dlog table { border-collapse: collapse; width: 100%; font-family: var(--sans); font-size: 13px;
  line-height: 1.5; margin: 0 0 24px; }
.refpage th, .refpage td, .dlog th, .dlog td { text-align: left; vertical-align: top; padding: 7px 10px 7px 0;
  border-bottom: 1px solid var(--rule-faint); }
.dlog td:first-child { font-family: var(--mono); font-size: 12px; white-space: nowrap; }
.refpage td:first-child { font-family: var(--serif); font-size: 15.5px; }
.refpage td:nth-child(2) { font-family: var(--serif); font-size: 15.5px; }
.tscroll { overflow-x: auto; }
.refpage tr, .dlog tr { scroll-margin-top: 80px; }
.refpage tr:target, .dlog tr:target { background: var(--paper-sunk); box-shadow: inset 3px 0 0 var(--nm); }
.refpage h2 { margin: 36px 0 12px; }
.refpage > p { max-width: 72ch; }
.ref-filter { font-family: var(--sans); font-size: 13px; color: var(--ink-muted); }
.ref-filter input { font: inherit; font-size: 15px; margin-left: 8px; padding: 6px 9px; width: min(320px, 70vw);
  color: var(--ink); background: var(--paper); border: 1px solid var(--rule); border-radius: 2px; }
.masthead .sections { margin-top: 18px; font-family: var(--sans); font-size: 13px; color: var(--ink-muted); }
a.aref { color: inherit; text-decoration: underline; text-decoration-color: var(--rule);
  text-underline-offset: 2px; }
.intro blockquote { margin: 18px 0 18px 0; padding-left: 18px; border-left: 2px solid var(--rule);
  font-style: italic; color: var(--ink-muted); }
.intro .fnotes { font-family: var(--sans); font-size: 13.5px; line-height: 1.55; color: var(--ink-muted); padding-left: 20px; }
.intro .fnotes li { margin-bottom: 8px; }
.intro sup.mk a { color: var(--nm); }
.dlog code { font-family: var(--serif); font-size: 14.5px; font-style: italic; }
.dlog h2 { margin: 36px 0 12px; }
.dlog p { max-width: 72ch; }
.uid {
  font-family: var(--mono); font-size: 10.5px; color: var(--ink-faint);
  text-decoration: none; letter-spacing: -0.02em;
}
.uid:hover, .uid:focus { color: var(--ink); text-decoration: underline; }
.col { min-width: 0; }
.col.it { hyphens: auto; }
.col.en { hyphens: auto; }
.supplied { color: var(--ink-muted); }

/* ---- apparatus ---- */
.apparatus {
  margin-top: 34px; padding-top: 22px; border-top: 2px solid var(--rule);
  font-family: var(--sans); font-size: 14px; line-height: 1.6;
  color: var(--ink-muted);
}
/* Source is a short paragraph; variants and notes run long, so they flow in
   two balanced columns across the full width rather than in one narrow strip. */
.apparatus > div + div { margin-top: 30px; }
.app-source p { max-width: 78ch; }
.app-variants, .app-notes { columns: 2 340px; column-gap: 40px; }
.app-variants h3, .app-notes h3 { column-span: all; }
.apparatus p { break-inside: avoid; scroll-margin-top: 20px; }
.apparatus p:target { background: var(--paper-sunk); box-shadow: 0 0 0 6px var(--paper-sunk); }
.apparatus .loc {
  font-family: var(--mono); font-size: 11px; color: var(--ink-faint); text-decoration: none;
  white-space: nowrap; margin-right: .2em;
}
.apparatus .loc:hover, .apparatus .loc:focus { color: var(--ink); text-decoration: underline; }
.apparatus h3 {
  font-family: var(--sans); font-size: 10.5px; font-weight: 600; letter-spacing: .13em;
  text-transform: uppercase; color: var(--ink-faint); margin: 0 0 9px;
}
.apparatus p { margin: 0 0 9px; }
.apparatus p:last-child { margin-bottom: 0; }
.apparatus .lem { font-family: var(--serif); font-size: 15px; color: var(--ink); font-style: italic; }
.sig { font-family: var(--mono); font-size: 12px; color: var(--ink); }

.app-more { margin-top: 26px; }
.app-more > summary { cursor: pointer; font-family: var(--sans); font-size: 12.5px; font-weight: 600;
  color: var(--ink); list-style: none; display: inline-block; padding: 6px 12px;
  border: 1px solid var(--ink-faint); border-radius: 2px; }
.app-more > summary::-webkit-details-marker { display: none; }
.app-more > summary::before { content: "+ "; }
.app-more[open] > summary::before { content: "− "; }
.app-more > summary .hint { font-weight: 400; color: var(--ink-muted); }
.app-more[open] > div { margin-top: 22px; }
.app-more > div + div { margin-top: 30px; }
.jump { font-family: var(--sans); font-size: 13px; margin: 16px 0 0; }
.jump a { color: var(--ink); text-decoration-color: var(--ink-faint); text-underline-offset: 3px; }
.work-head .jump { margin: 0 0 0 auto; align-self: center; }
.jump .side { margin-left: 22px; }
.work { scroll-margin-top: 12px; }

/* ---- colophon ---- */
.pairnav-foot { margin-top: 56px; padding-top: 18px; border-top: 1px solid var(--rule); }
.colophon {
  margin-top: 40px; padding-block: 0 60px;
  font-family: var(--sans); font-size: 13px; line-height: 1.6; color: var(--ink-muted);
}
.colophon .row { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 24px 34px; }
.colophon h3 {
  font-size: 10.5px; font-weight: 600; letter-spacing: .13em; text-transform: uppercase;
  color: var(--ink-faint); margin: 0 0 8px;
}
.colophon p { margin: 0 0 8px; }
.colophon ul { margin: 0; padding-left: 16px; }
.colophon li { margin-bottom: 5px; }
.colophon .links { margin: 18px 0 0; display: flex; gap: 6px 22px; flex-wrap: wrap; }
.colophon .links a { color: var(--ink-muted); }
.about { max-width: 68ch; padding-block: 44px 0; font-family: var(--serif); font-size: 17px; }
.about h2 { margin: 38px 0 10px; }
.about h2:first-child { margin-top: 0; }
.about p { margin: 0 0 12px; }
.state {
  margin-top: 0; padding: 14px 16px; background: var(--paper-sunk);
  border-left: 2px solid var(--ink-faint); border-radius: 0 2px 2px 0;
  font-size: 12.5px;
}
.state strong { color: var(--ink); font-weight: 600; }
a { color: inherit; }
:focus-visible { outline: 2px solid var(--nm); outline-offset: 2px; }

/* ---- contents / index page ---- */
.toc { margin-top: -22px; }
.toc .book {
  font-family: var(--serif); font-weight: 500; font-size: 22px; margin: 0;
  padding: 34px 0 10px; border-bottom: 1px solid var(--rule);
  display: flex; align-items: baseline; justify-content: space-between; gap: 14px; flex-wrap: wrap;
}
.toc .book:first-child { padding-top: 0; }
.toc .book span { font-family: var(--sans); font-size: 12px; font-weight: 400; color: var(--ink-faint); }
.toc-row {
  display: grid; grid-template-columns: 40px minmax(0, 70ch) 1fr; gap: 0 20px;
  padding-block: 14px; border-bottom: 1px solid var(--rule-faint);
  font-family: var(--sans); align-items: baseline;
}
.toc-row .n { font-family: var(--mono); font-size: 12px; color: var(--ink-faint); }
.toc-row > div:nth-child(2) { line-height: 1.32; }
.toc-row a { text-decoration: none; color: var(--ink); font-family: var(--serif); font-size: 17px; }
.toc-row a:hover, .toc-row a:focus { text-decoration: underline; }
.toc-row .unpublished { color: var(--ink-faint); font-style: italic; font-size: 14px; }
.toc-row .ids { color: var(--ink-faint); font-size: 12px; font-family: var(--sans); margin-top: 3px; }
.toc-row .dated { color: var(--ink-faint); font-size: 12px; text-align: right; }
.toc-row .gist { font-family: var(--serif); font-style: italic; font-size: 16px; color: var(--ink-muted); margin-top: 3px; }
.toc-row .move { color: var(--ink-muted); }
.toc-row a.side { font-family: var(--sans); font-size: 12px; color: var(--ink-muted);
  text-decoration: underline; text-decoration-color: var(--rule); text-underline-offset: 2px; }
.toc-row a.side:hover, .toc-row a.side:focus { color: var(--ink); }
.toc-row .tags { margin-top: 6px; display: flex; flex-wrap: wrap; gap: 4px 6px; }
.toc-row:target { background: var(--paper-sunk); }
a.tag-theme { font-family: var(--sans); font-size: 11.5px; color: var(--ink-muted); text-decoration: none;
  border: 1px solid var(--rule); border-radius: 2px; padding: 1px 7px; }
a.tag-theme:hover, a.tag-theme:focus { color: var(--ink); border-color: var(--ink-faint); }
.wayin { font-family: var(--sans); font-size: 14px; color: var(--ink-muted); margin: 18px 0 0; max-width: 70ch; }
.search { margin-top: 22px; max-width: 760px; font-family: var(--sans);
  --pagefind-ui-scale: .85; --pagefind-ui-primary: var(--nm); --pagefind-ui-text: var(--ink);
  --pagefind-ui-background: var(--paper); --pagefind-ui-border: var(--ink-faint);
  --pagefind-ui-tag: var(--paper-sunk); --pagefind-ui-font: var(--sans); }
.search .pagefind-ui__search-input::placeholder { color: var(--ink-faint); opacity: 1; }
.start { padding-top: 40px; }
.start h2, .themes h2 { margin-bottom: 8px; }
.start > p, .themes > p { font-family: var(--sans); font-size: 14px; color: var(--ink-muted); max-width: 70ch; margin: 0 0 14px; }
.start ol { margin: 0; padding-left: 22px; }
.start li { margin-bottom: 10px; }
.start li a { font-size: 18px; text-decoration-color: var(--rule); text-underline-offset: 3px; }
.start .ids { display: block; font-family: var(--sans); font-size: 12px; color: var(--ink-faint); }
.themes { padding-top: 56px; }
.theme { padding: 12px 0; border-bottom: 1px solid var(--rule-faint); scroll-margin-top: 20px; }
.theme:target { background: var(--paper-sunk); }
.theme h3 { font-family: var(--serif); font-weight: 500; font-size: 19px; margin: 0 0 2px; }
.theme p { margin: 0; font-family: var(--sans); font-size: 14px; color: var(--ink-muted); max-width: 80ch; }
.theme-pairs { display: block; margin-top: 4px; color: var(--ink); }

/* ---- language toggle: on phones the facing columns stack, so the reader picks
   one language (English by default), or both; desktop always shows both ---- */
.langbar { display: none; }
@media (max-width: 760px) {
  .langbar {
    display: flex; align-items: center; gap: 6px; position: sticky; top: 0; z-index: 5;
    margin: 0 -20px; padding: 10px 20px; background: var(--paper);
    border-bottom: 1px solid var(--rule); font-family: var(--sans); font-size: 12.5px;
  }
  .langbar .lb-label { color: var(--ink-faint); margin-right: 4px; font-size: 11px;
    font-weight: 600; letter-spacing: .12em; text-transform: uppercase; }
  .langbar button {
    font: inherit; color: var(--ink-muted); background: transparent; cursor: pointer;
    border: 1px solid var(--rule); border-radius: 2px; padding: 5px 11px;
  }
  .langbar button[aria-pressed="true"] { background: var(--ink); color: var(--paper); border-color: var(--ink); }
  html[data-lang="en"] .col.it, html[data-lang="it"] .col.en { display: none; }
  html[data-lang="en"] .col.en::before, html[data-lang="it"] .col.it::before { display: none; }
  html[data-lang="it"] .col.it { margin-bottom: 0; padding-bottom: 0; border-bottom: 0; }
  .pair, sup.mk { scroll-margin-top: 56px; }
  .apparatus p { scroll-margin-top: 56px; }
}
@media (max-width: 760px) {
  body { font-size: 16.5px; }
  .colheads { display: none; }
  .pair { grid-template-columns: 1fr; gap: 0; padding-block: 20px; }
  .gutter { padding-top: 0; margin-bottom: 8px; display: flex; gap: 14px; align-items: baseline; }
  html[data-lang="en"] .mk-en { display: inline; }
  html[data-lang="en"] .mk-en sup.mk { margin-left: 3px; }
  .annot { grid-column: 1; }
  .col.it { margin-bottom: 14px; padding-bottom: 14px; border-bottom: 1px dotted var(--rule); }
  .col.it::before, .col.en::before {
    display: block; font-family: var(--sans); font-size: 10px; font-weight: 600;
    letter-spacing: .13em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 6px;
  }
  .col.it::before { content: "Italian"; }
  .col.en::before { content: "English"; }
  .pairing { flex-direction: column; }
  .pairing .arrow { border-inline: 0; border-block: 1px solid var(--rule); padding-block: 6px; }
  .toc-row { grid-template-columns: 1fr; gap: 4px; }
  .toc-row .dated { text-align: left; }
  .app-variants, .app-notes { columns: 1; }
}
/* ---- side by side (review pass 6, D517): Machiavelli's chapter and
   Guicciardini's reply in two panes, each whole and in its own order;
   a reply paragraph brings the paragraphs it answers into view ---- */
.conv-page .masthead { padding-block: 34px 18px; }
.conv-page h1 { font-size: clamp(24px, 3.4vw, 32px); }
.conv-lead { font-family: var(--sans); font-size: 14px; line-height: 1.55; color: var(--ink-muted);
  max-width: 78ch; margin: 10px 0 0; }
.conv-page .langbar {
  display: flex; align-items: center; gap: 6px; flex-wrap: wrap; position: sticky; top: 0; z-index: 5;
  margin: 0 -20px; padding: 9px 20px; background: var(--paper);
  border-bottom: 1px solid var(--rule); font-family: var(--sans); font-size: 12.5px;
}
.conv-page .langbar .lb-label { color: var(--ink-faint); margin-right: 4px; font-size: 11px;
  font-weight: 600; letter-spacing: .12em; text-transform: uppercase; }
.conv-page .langbar button {
  font: inherit; color: var(--ink-muted); background: transparent; cursor: pointer;
  border: 1px solid var(--rule); border-radius: 2px; padding: 5px 11px;
}
.conv-page .langbar button[aria-pressed="true"] { background: var(--ink); color: var(--paper); border-color: var(--ink); }
.conv-page .langbar .tabs { display: none; margin-left: auto; gap: 6px; }
.conv-page .langbar .full { margin-left: auto; color: var(--ink-muted); }
.conv {
  display: grid; grid-template-columns: 1fr 1fr; gap: 0;
  height: calc(100vh - 52px); height: calc(100dvh - 52px); min-height: 420px;
  border-bottom: 1px solid var(--rule);
}
.pane { overflow-y: auto; overscroll-behavior: contain; position: relative; padding: 0 22px 40vh; }
.pane.nm { border-right: 1px solid var(--rule); padding-left: 0; }
.pane.fg { padding-right: 0; }
.pane-head { position: sticky; top: 0; z-index: 2; background: var(--paper); margin: 0;
  padding: 14px 0 9px; border-bottom: 1px solid var(--rule-faint);
  font-family: var(--sans); font-size: 12px; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; }
.pane.nm .pane-head { color: var(--nm); }
.pane.fg .pane-head { color: var(--fg); }
.pane-head .cite { font-weight: 400; letter-spacing: 0; text-transform: none; color: var(--ink-faint); margin-left: 8px; font-size: 12.5px; }
.cp { padding: 16px 12px 16px 14px; border-left: 3px solid transparent; scroll-margin-top: 48px;
  transition: background-color .25s, border-color .25s; }
.cp + .cp { border-top: 1px solid var(--rule-faint); }
.cp .cp-num { font-family: var(--sans); font-size: 11.5px; font-weight: 600; margin-bottom: 6px; }
.cp .cp-num a { color: var(--ink-faint); text-decoration: none; }
.cp .cp-num a:hover, .cp .cp-num a:focus { color: var(--ink); text-decoration: underline; }
.cp p { margin: 0; }
html[data-lang="both"] .cp .it + .en { margin-top: 12px; padding-top: 12px; border-top: 1px dotted var(--rule); }
html[data-lang="en"] .cp .it, html[data-lang="it"] .cp .en { display: none; }
.cp .links { font-family: var(--sans); font-size: 13px; color: var(--ink-muted); margin-top: 10px; }
.cp .links a { color: var(--ink); text-underline-offset: 2px; text-decoration-color: var(--ink-faint); }
.pane.nm .cp.hl { background: var(--paper-sunk); border-left-color: var(--nm); }
.pane.fg .cp.sel { background: var(--paper-sunk); border-left-color: var(--fg); }
.cp:target { background: var(--paper-sunk); }
.pane:focus { outline: none; }
.pane:focus-visible { outline: 2px solid var(--nm); outline-offset: -2px; }
.cp:focus { outline: none; }
html:not(.js) .cp .it + .en { margin-top: 12px; padding-top: 12px; border-top: 1px dotted var(--rule); }
html:not(.js) .conv-page [data-set-lang], html:not(.js) .conv-page .langbar .lb-label { display: none; }
html:not(.js) .cp .it, html:not(.js) .cp .en { display: block; }
@media (prefers-reduced-motion: reduce) { .cp { transition: none; } }
@media (max-width: 760px) {
  .conv { display: block; height: auto; min-height: 0; border-bottom: 0; }
  .pane, .pane.nm, .pane.fg { overflow: visible; padding: 0 0 24px; border-right: 0; }
  .conv-page .langbar { position: static; }
  .conv-page .langbar .lb-label { display: none; }
  .pane-head { position: static; }
  .cp { padding-inline: 10px 4px; scroll-margin-top: 12px; }
  html.js .conv-page .langbar .tabs { display: flex; }
  html.js .conv-page .langbar .full { display: none; }
  html.js .conv[data-tab="nm"] .pane.fg, html.js .conv[data-tab="fg"] .pane.nm { display: none; }
}
</style>'''

# The edition's standing statement (what it is, the title, method, licence) is
# written once, on site/about.html; every page carries a short footer pointing there.
ABOUT = '''    <h2>What this is</h2>
        <p>A free, openly licensed, bilingual edition of Guicciardini's 39 <i>Considerazioni</i> and the
          <i>Discorsi</i> chapters they answer — 78 text units, Italian and English facing, every reading
          traceable to a named public-domain witness.</p>
        <p>It is a reading edition with a transparent apparatus, not a text of record, and it does not
          establish a critical text. Modern editions (Palmarocchi 1933 for the <i>Considerazioni</i>, Bausi 2001
          for the <i>Discorsi</i>) are consulted for their readings where the text is emended or the old
          printings disagree, and those readings are reported in the notes; their wording is never copied.</p>
        <p>Machiavelli's chapters are given from the Milan edition of 1824 because a complete scan of it is
          freely available and legible. A future edition may rely on the first printing, Blado's (Rome, 1531).
          Guicciardini's replies are given from their first printing, Canestrini's of 1857.</p>
        <p>Each pair can be read on one page, the chapter and then the reply, with the notes and the
          apparatus; or side by side, the chapter and the reply each whole and in its own order, in two
          columns on a wide screen and as two texts to switch between on a phone. Side by side, each paragraph of the reply names the paragraphs of the chapter it answers.
          That pairing is the editor's reading, argued in the notes, and is listed only where a note links
          the two paragraphs (<a class="dref" href="decisions.html#D517">D517</a>).</p>
        <p>The <i>Considerazioni</i> are unrevised working notes, and they are unfinished. Guicciardini wrote
          thirty-nine replies. His autograph manuscript sets out twenty more chapter numbers, each followed
          by blank pages he never filled: Book I, 17, 18, 35 and 36; Book II, 2, 4, 16, 17, 18, 21 and 32;
          Book III, 6, 13, 21, 22, 27, 34, 36, 37 and 38 (as reported in Roberto Palmarocchi's edition, Bari:
          Laterza, 1933, pp. 339–340).</p>
        <p>Edited by David McDougall. AI-assisted English translation edited by David McDougall. The
          commentary, the editor's summaries and the notes were drafted by AI and edited by David McDougall.</p>
    <h2>On the title</h2>
        <p>The <i>Considerazioni</i> are dated between late 1529 and the first half of 1530 by Emanuele Cutinelli-Rendina (“Guicciardini, Francesco”,
          <i>Enciclopedia machiavelliana</i>, Rome: Istituto della Enciclopedia Italiana, 2014). The edition
          adopts that dating and uses no other.</p>
        <p>Machiavelli had been dead for more than two years when Guicciardini wrote; the <i>Discorsi</i> were unpublished,
          and the <i>Considerazioni</i> stayed unprinted until 1857. Machiavelli never answers.</p>
        <p>“Conversation” is a quotation, not a description. It invokes Machiavelli's letter to Francesco Vettori of
          10 December 1513: at evening he puts on royal and curial garments (<i>panni reali e curiali</i>),
          enters the ancient courts of ancient men (<i>le antiche corti degli antichi uomini</i>), asks them the
          reason for their actions, and <i>quelli per loro umanità mi rispondono</i>, “they, for their humanity,
          answer me”. Guicciardini does to Machiavelli what Machiavelli did to Livy — and is denied the reply
          Machiavelli claimed. The letter is quoted from the 1813 <i>Opere</i>, vol. 8, p. 96, read twice from
          the page image.</p>
    <h2 id="method">Method</h2>
        <p>No image-derived reading enters the text on a single reading. Each unit is transcribed twice,
          independently, by readers who have not seen each other's work; disagreements are adjudicated against
          the page images and recorded.</p>
        <p>The English translation was produced with substantial assistance from generative AI and edited by
          David McDougall. Each draft is reviewed against the Italian by a separate AI reviewer that has not seen
          the drafting work; judgement calls are ruled by the editor and logged. The workflow, and what is and is
          not recorded about the models used, is in <span class="sig">TRANSLATION_METHOD.md</span> in the
          repository.</p>
        <p>The commentary under each paragraph, the editor's summary at the head of each pair, and the
          translator's and textual notes were drafted by AI (Anthropic's Claude models) and edited by David
          McDougall. They are not the work of a human scholar writing alone, and they should be read and cited
          as AI-drafted.</p>
    <h2 id="apparatus">Reading the apparatus</h2>
        <p>The number in the margin of each paragraph, such as 1.4.02, is its address: book, chapter,
          paragraph. Paragraph divisions are often the edition's own; the source note at the foot of each pair
          says where.</p>
        <p>Under each paragraph is a short commentary, in three kinds: Argument, which says in a sentence or two
          what is at stake in the paragraph, and is left out where the text speaks for itself; History, which identifies the people and events; and Cross-reference, which links the chapter
          and the reply at the point where one meets the other. A link marked “Guicciardini .02” goes to the
          paragraph of the reply that answers this one; “Machiavelli .02” goes back. At the foot of each text,
          under “Notes and variants”, are the notes on words and renderings, numbered, and the variants,
          lettered; a number or letter in the Italian opens its entry.</p>
        <p>Variants are given in the conventional form: the edition's reading, a closing bracket, then each
          other reading with the letter of the printing that has it. <i>om.</i> means the printing leaves the
          words out; square brackets mark a letter or word the editor supplies. A letter after the edition's
          reading names a printing that agrees with it.</p>
        <p><span class="sig">M</span> <i>Discorsi</i>, Milan 1824, which governs ·
          <span class="sig">G</span> <i>Discorsi</i>, Venice: Giglio, 1554 ·
          <span class="sig">C</span> <i>Considerazioni</i>, ed. Canestrini, <i>Opere inedite</i> vol. 1, 1857,
          which governs · <span class="sig">P</span> <i>Considerazioni</i>, ed. Palmarocchi, Bari: Laterza,
          1933, edited from the single autograph.</p>
        <p>Where Palmarocchi's Nota (pp. 339–342) names a reading of Canestrini's as an error against the
          autograph, the entry marks his reading “autograph, per its Nota”. Numbers and letters in the Italian
          lead to the notes and variants. A ruling's number, such as D38, opens its row in the
          <a href="decisions.html">decision log</a>. The English the translation keeps for its key words,
          the English forms of names, and the Latin it prints are listed in the
          <a href="glossary.html">glossary</a>, the <a href="names.html">names</a> and the
          <a href="latin.html">Latin words</a>; a note that cites one links to its entry.</p>
        <p>Existing English translations of the <i>Considerazioni</i> — Grayson (1965), Atkinson &amp; Sices
          (2002) — are never used as translation inputs.</p>
    <h2 id="data">The text as data</h2>
        <p>Every published paragraph, Italian and English aligned, with its governing witness and a link to
          its place here, is available as <a href="data/edition.json">JSON</a> (by pair and unit, with
          rubrics and versions) and as <a href="data/paragraphs.csv">CSV</a> (one row per paragraph). Both
          are regenerated with the site. The Italian is CC0; the English is CC BY 4.0.</p>
    <h2 id="licence">Licence</h2>
        <p>The established Italian text and the research and provenance data are dedicated to the public domain under
          <a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0 1.0</a>. They are Machiavelli's and
          Guicciardini's sentences, and this edition adds no condition to them.</p>
        <p>The English translation, the notes and the editorial apparatus are licensed
          <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> to the extent that rights subsist in
          them and are held by the licensor; no copyright is asserted over material solely because it was generated
          by AI. Reuse them anywhere, including commercially, with
          attribution, for example: <i>A Conversation with Machiavelli</i>, AI-assisted English translation edited
          by David McDougall, CC BY 4.0. The build tooling is MIT.</p>
        <p>The witness scans are other people's digitisations, included as evidence under their own terms; no
          grant is made over them, and no page image of Palmarocchi 1933 is reproduced here. Full terms
          are in the <span class="sig">LICENSE</span> file in the repository, and file by file in
          <span class="sig">REUSE.toml</span>; source
          rights are in <span class="sig">RIGHTS_AND_SOURCES.md</span>.</p>'''

# Machine-readable licence marking (review pass 2). The page mixes two licences,
# so each column carries its own: a visible rel="license" link in the column
# heads, a schema.org description of each column in the page's JSON-LD
# (WebPageElement by cssSelector), and a licence line in every footer.
CC0_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
CCBY_URL = "https://creativecommons.org/licenses/by/4.0/"
LIC_IT = f'<a rel="license" href="{CC0_URL}">CC0</a>'
LIC_EN = f'<a rel="license" href="{CCBY_URL}">CC BY 4.0</a>'
LICENCE_LINE = (
    f'    <p class="licence-line">Italian text: <a rel="license" href="{CC0_URL}">CC0 1.0</a>. '
    f'English translation, notes and apparatus: <a rel="license" href="{CCBY_URL}">CC BY 4.0</a>, '
    f'where rights subsist. Code: MIT.</p>')


def pair_jsonld(url, title, nm_id, fg_id):
    import json as _json
    def part(selector, lang, lic, name):
        return {"@type": "WebPageElement", "cssSelector": selector, "inLanguage": lang,
                "license": lic, "name": name}
    data = {
        "@context": "https://schema.org",
        "@type": "CreativeWork",
        "name": title,
        "url": url,
        "isPartOf": {"@type": "CreativeWork", "name": SITE_NAME, "url": SITE_URL},
        "editor": {"@type": "Person", "name": "David McDougall"},
        "author": [{"@type": "Person", "name": "Niccolò Machiavelli"},
                   {"@type": "Person", "name": "Francesco Guicciardini"}],
        "hasPart": [
            part(".col.it", "it", CC0_URL, f"Italian text of {nm_id} and {fg_id}"),
            {**part(".col.en", "en", CCBY_URL, f"English translation of {nm_id} and {fg_id}"),
             "creditText": "AI-assisted English translation edited by David McDougall"},
            {**part(".apparatus, .annot, .standfirst", "en", CCBY_URL, "Notes and editorial apparatus"),
             "creditText": "AI-drafted commentary and notes edited by David McDougall"},
        ],
    }
    return ('<script type="application/ld+json">'
            + _json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>\n")


COLOPHON = '''  <footer class="colophon">
{state}
'''
COLOPHON += LICENCE_LINE + '''
    <p class="links"><a href="{root}introduction.html">Introduction</a><a href="{about}">About this edition</a><a href="{root}glossary.html">Glossary</a><a href="{root}names.html">Names</a><a href="{root}latin.html">Latin words</a><a href="{dlog}">Decision log</a><a href="{root}index.html#search">Search</a><a href="{about}#licence">Licence</a><a href="https://github.com/davidmcdougall/conversation-with-machiavelli">Source and data on GitHub</a></p>
  </footer>'''


# Applies the reader's language choice before first paint (no flash) and wires the
# toggle. Only phones show the toggle; the attribute has no effect on wider screens.
LANG_SCRIPT = """<script>
(function () {
  var KEY = "cwm-lang", d = document.documentElement, v = "en";
  try { v = localStorage.getItem(KEY) || "en"; } catch (e) {}
  d.setAttribute("data-lang", v);
  document.addEventListener("DOMContentLoaded", function () {
    var bs = document.querySelectorAll("[data-set-lang]");
    function sync() { bs.forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.setLang === d.getAttribute("data-lang"))); }); }
    bs.forEach(function (b) { b.addEventListener("click", function () {
      d.setAttribute("data-lang", b.dataset.setLang);
      try { localStorage.setItem(KEY, b.dataset.setLang); } catch (e) {}
      sync();
    }); });
    sync();
  });
})();
</script>
"""


def style(root):
    return STYLE.replace("{root}", root)


# Content-only pages (inline style) for use as Claude artifacts. Not part of the
# published site: build/ is gitignored.
ARTIFACT_INPUT = ROOT / "build/artifact-input"


def artifact_input(rel, text):
    out = ARTIFACT_INPUT / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")


def build_shared(published):
    """site/style.css, 404.html, sitemap.xml and robots.txt."""
    site = ROOT / "site"
    css = re.search(r"<style>\n(.*?)</style>", STYLE, re.S).group(1)
    (site / "style.css").write_text(css, encoding="utf-8")

    base = "/conversation-with-machiavelli/"
    content = f'''<title>Page not found — A Conversation with Machiavelli</title>
{style(base)}

<div class="wrap">

  <header class="masthead">
    <p class="eyebrow"><a href="{base}">A Conversation with Machiavelli</a></p>
    <h1>Page not found</h1>
  </header>

  <section class="about">
    <p>There is no page at this address. The edition's pages are listed on the
      <a href="{base}">contents page</a>; what the edition is, and how it was made, is in
      <a href="{base}about.html">About this edition</a>.</p>
  </section>

</div>'''
    (site / "404.html").write_text(
        wrap(content, "Page not found.", "404.html", "Page not found — " + SITE_NAME, root=base, search=False),
        encoding="utf-8")

    entries = [(SITE_URL, None)] + [(SITE_URL + p, None) for p in (
        "introduction.html", "about.html", "glossary.html", "names.html", "latin.html", "decisions.html")]
    revised = []
    for row in published:
        _, rev = pair_dates(row["pair"])
        revised.append(rev)
        entries.append((SITE_URL + f"pairs/{row['pair']}.html", rev))
    if revised:
        entries[0] = (SITE_URL, max(revised))
    urls = "".join(
        f"  <url><loc>{html.escape(loc)}</loc>" + (f"<lastmod>{mod}</lastmod>" if mod else "") + "</url>\n"
        for loc, mod in entries)
    (site / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n",
        encoding="utf-8")
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n",
                                     encoding="utf-8")


SITE_URL = "https://davidmcdougall.github.io/conversation-with-machiavelli/"
SITE_NAME = "A Conversation with Machiavelli"

# Two facing leaves in the two authors' colours: the pairing device, as a tab icon.
FAVICON = ("data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
           "%3Crect x='3' y='5' width='12' height='22' rx='1.5' fill='%233A5A6B'/%3E"
           "%3Crect x='17' y='5' width='12' height='22' rx='1.5' fill='%236E5A3C'/%3E%3C/svg%3E")


def wrap(content, description, path, title, root=None, jsonld="", search=True):
    """A full document: the content's <title> and style go in <head>, the rest in
    <body>. `path` is the page's path under the site root, for its canonical URL.
    The inline <style> of the content is replaced by a link to site/style.css;
    `root` (default: relative, from `path`) is the path from the page to the site root."""
    head, sep, body = content.partition('\n<div class="wrap">')
    assert sep, "page content must open its body with <div class=\"wrap\">"
    if root is None:
        root = "../" * path.count("/")
    head, n = re.subn(r"<style>.*?</style>", f'<link rel="stylesheet" href="{root}style.css">',
                      head, count=1, flags=re.S)
    assert n == 1, "page content must carry the shared <style> block"
    url = SITE_URL + path
    esc = html.escape
    meta = (
        f'<meta name="description" content="{esc(description)}">\n'
        f'<link rel="canonical" href="{url}">\n'
        f'<link rel="icon" href="{FAVICON}">\n'
        f'<meta property="og:type" content="article">\n'
        f'<meta property="og:site_name" content="{SITE_NAME}">\n'
        f'<meta property="og:title" content="{esc(title)}">\n'
        f'<meta property="og:description" content="{esc(description)}">\n'
        f'<meta property="og:url" content="{url}">\n'
        f'<meta property="og:image" content="{SITE_URL}og.png">\n'
        f'<meta property="og:image:width" content="1200">\n'
        f'<meta property="og:image:height" content="630">\n'
        f'<meta property="og:image:alt" content="A Conversation with Machiavelli: Guicciardini\'s '
        f'Considerazioni on the Discorsi. Italian and English, facing.">\n'
        f'<meta name="twitter:card" content="summary_large_image">\n'
    )
    if search:   # Pagefind indexes only pages marked so (review pass 5)
        sep = sep.replace('<div class="wrap">', '<div class="wrap" data-pagefind-body>')
    body = (body.replace('<footer class="colophon">', '<footer class="colophon" data-pagefind-ignore>')
                .replace('<nav class="pairnav', '<nav data-pagefind-ignore class="pairnav')
                .replace('<div class="langbar"', '<div data-pagefind-ignore class="langbar"')
                .replace('<p class="eyebrow">', '<p class="eyebrow" data-pagefind-ignore>'))
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        + LANG_SCRIPT +
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
        + meta + jsonld + head.strip() + "\n</head>\n<body>" + sep + body + "\n</body>\n</html>\n"
    )


def pairnav_html(published, current_pair, index_href="../index.html"):
    ordered = [p["pair"] for p in published]
    i = ordered.index(current_pair) if current_pair in ordered else -1
    prev_p = ordered[i - 1] if i > 0 else None
    next_p = ordered[i + 1] if 0 <= i < len(ordered) - 1 else None
    left = f'<a href="{prev_p}.html">← Pair {prev_p}</a>' if prev_p else "<span></span>"
    right = f'<a href="{next_p}.html">Pair {next_p} →</a>' if next_p else "<span></span>"
    return (
        f'    <nav class="pairnav">{left}'
        f'<a href="{index_href}">All {len(pairing_map())} pairs</a>{right}</nav>'
    )


# ---------------------------------------------------------------------------
# Build one pair
# ---------------------------------------------------------------------------

def build_pair(pair, published):
    nm_id, fg_id = f"NM-DISC.{pair}", f"FG-CONS.{pair}"
    nm_it_m, nm_it = parse_corpus(nm_id, "NM-DISC")
    fg_it_m, fg_it = parse_corpus(fg_id, "FG-CONS")
    nm_en_m, nm_en, nm_notes_raw = parse_translation(nm_id, "NM-DISC")
    fg_en_m, fg_en, fg_notes_raw = parse_translation(fg_id, "FG-CONS")

    assert set(nm_it) == set(nm_en), f"{nm_id}: Italian and English paragraph ids do not align"
    assert set(fg_it) == set(fg_en), f"{fg_id}: Italian and English paragraph ids do not align"

    nm_ann, nm_targets = parse_annotations(nm_id)
    fg_ann, fg_targets = parse_annotations(fg_id)
    on_page = set(nm_it) | set(fg_it)
    for uid, ann in ((nm_id, nm_ann), (fg_id, fg_ann)):
        stray = set(ann) - on_page
        assert not stray, f"annotations/{uid}.md: sections for paragraphs not in the unit: {sorted(stray)}"
    dead = (nm_targets | fg_targets) - on_page
    assert not dead, f"annotation cross-references to paragraphs not on this page: {sorted(dead)}"

    nm_entries, _ = parse_notes(nm_notes_raw)
    fg_entries, fg_rubric_note = parse_notes(fg_notes_raw)

    # Notes first, then variants, so that a paragraph's markers number in that order.
    nm_marks, fg_marks = {}, {}
    def cited(uid):
        t = "".join((ROOT / d / f"{uid}.md").read_text(encoding="utf-8")
                    for d in ("translations", "annotations") if (ROOT / d / f"{uid}.md").exists())
        return set(refs_of(t))
    nm_notes = notes_html(nm_entries, nm_id, nm_it, nm_marks)
    nm_variants = variants_html("NM-DISC", nm_id, nm_it, nm_marks, cited(nm_id))
    fg_notes = notes_html(fg_entries, fg_id, fg_it, fg_marks)
    fg_variants = variants_html("FG-CONS", fg_id, fg_it, fg_marks, cited(fg_id))

    rows = pairing_map()
    row = next((r for r in rows if r["nm"] == nm_id), None)
    eyebrow = f"Pair {row['n']} of {len(rows)}" if row else pair

    title = page_title(nm_en_m, fg_en_m)
    standfirst = fg_en_m.get("standfirst", "")

    fg_rubric_note_html = (
        f'<span class="rubric-note">{fg_rubric_note}</span>' if fg_rubric_note else ""
    )

    CONTENT = f'''<title>A Conversation with Machiavelli — {html.escape(summary_plain(title))}</title>
{style("../")}

<div class="wrap">

  <header class="masthead">
    <p class="eyebrow"><a href="../index.html">A Conversation with Machiavelli</a> · {eyebrow}</p>
    <h1>{summary_html(title)}
      <span class="sub">{html.escape(sub_label(pair))}</span></h1>
    <p class="standfirst"><span class="sf-label">Editor's summary</span> {summary_html(standfirst)}</p>

    <div class="pairing">
      <div class="nm-side">
        <div class="who">{WORKS['NM-DISC']['author']}</div>
        <div class="what">{WORKS['NM-DISC']['work_title']} · {WORKS['NM-DISC']['work_dates']}</div>
      </div>
      <div class="arrow" aria-hidden="true">answered by</div>
      <div class="fg-side">
        <div class="who">{WORKS['FG-CONS']['author']}</div>
        <div class="what">{WORKS['FG-CONS']['work_title']} · {WORKS['FG-CONS']['work_dates']}</div>
      </div>
    </div>
{pairnav_html(published, pair)}
    <p class="jump"><a href="#reply">Go to Guicciardini's reply ↓</a>
      <a class="side" href="{side_href(pair)}">Read the chapter and the reply side by side →</a></p>
  </header>

  <div class="langbar" role="group" aria-label="Show which language">
    <span class="lb-label">Show</span>
    <button type="button" data-set-lang="en">English</button>
    <button type="button" data-set-lang="it">Italian</button>
    <button type="button" data-set-lang="both">Both</button>
  </div>

  <section class="work nm" id="chapter">
    <div class="work-head">
      <span class="tag" title="{nm_id}">Machiavelli</span>
      <h2>{nm_heading(pair, nm_it_m)}</h2>
      <span class="cite">{reader_ref(nm_id)}</span>
      <p class="jump"><a href="#reply">The reply ↓</a></p>
    </div>
{rubric_lines(nm_it_m, nm_en_m)}

    <div class="colheads"><div></div><div>Italian · {WORKS['NM-DISC']['edition_year']} · {LIC_IT}</div><div>English · {LIC_EN}</div></div>
{rows_html(nm_it, nm_en, nm_notes_raw, nm_ann, nm_marks)}

    <div class="apparatus">
      <div class="app-source">
        <h3>Source</h3>
        {source_html("NM-DISC", nm_id, nm_it_m)}
      </div>
      <details class="app-more">
        <summary>{more_label(nm_notes, nm_variants)}</summary>
      <div class="app-notes">
        <h3>Notes</h3>
        {nm_notes}
      </div>
      <div class="app-variants">
        <h3>Variants</h3>
        {nm_variants}
      </div>
      </details>
    </div>
  </section>

  <section class="work fg" id="reply">
    <div class="work-head">
      <span class="tag" title="{fg_id}">Guicciardini</span>
      <h2>{fg_heading(pair, fg_it_m)}</h2>
      <span class="cite">{reader_ref(fg_id)}</span>
      <p class="jump"><a href="#chapter">↑ Machiavelli's chapter</a></p>
    </div>
{rubric_lines(fg_it_m, fg_en_m, fg_rubric_note_html)}

    <div class="colheads"><div></div><div>Italian · {WORKS['FG-CONS']['edition_year']} · {LIC_IT}</div><div>English · {LIC_EN}</div></div>
{rows_html(fg_it, fg_en, fg_notes_raw, fg_ann, fg_marks)}

    <div class="apparatus">
      <div class="app-source">
        <h3>Source</h3>
        {source_html("FG-CONS", fg_id, fg_it_m)}
      </div>
      <details class="app-more">
        <summary>{more_label(fg_notes, fg_variants)}</summary>
      <div class="app-notes">
        <h3>Notes</h3>
        {fg_notes}
      </div>
      <div class="app-variants">
        <h3>Variants</h3>
        {fg_variants}
      </div>
      </details>
    </div>
  </section>

{pairnav_html(published, pair).replace('class="pairnav"', 'class="pairnav pairnav-foot"')}

{COLOPHON.format(about="../about.html", dlog="../decisions.html", root="../", state=f"""
    <div class="state">
      <p><strong>Version {edition_version()} · {len(published)} of {len(rows)} pairs published.</strong>
        {dates_line(pair)} This edition is versioned, not frozen. {open_items_note(nm_en_m, fg_en_m)}</p>
    </div>""")}

{OPEN_SCRIPT}
</div>'''

    pairs_dir = ROOT / "site/pairs"
    pairs_dir.mkdir(parents=True, exist_ok=True)
    artifact_input(f"pairs/{pair}-content.html", CONTENT)
    (pairs_dir / f"{pair}.html").write_text(
        wrap(CONTENT, summary_plain(standfirst) or summary_plain(title), f"pairs/{pair}.html", summary_plain(title),
             jsonld=pair_jsonld(SITE_URL + f"pairs/{pair}.html", summary_plain(title), nm_id, fg_id)), encoding="utf-8")
    print(f"site/pairs/{pair}.html", (pairs_dir / f"{pair}.html").stat().st_size, "bytes")
    print("paragraphs:", len(nm_it), "NM /", len(fg_it), "FG — alignment check passed")


# ---------------------------------------------------------------------------
# Side by side (review pass 6, D517)
# ---------------------------------------------------------------------------

def answers_map(fg_id):
    """{FG paragraph id: [NM paragraph ids]} from the `answers:` block of the
    Guicciardini annotation file (D517); scripts/validate check 7 holds it to
    the notes."""
    import yaml
    t = (ROOT / f"annotations/{fg_id}.md").read_text(encoding="utf-8")
    m = re.match(r'^---\n(.*?)\n---\n', t, re.S)
    raw = (yaml.safe_load(m.group(1)) or {}).get("answers") or {} if m else {}
    pair = fg_id.split(".", 1)[1]
    return {f"{fg_id}.{f}": [f"NM-DISC.{pair}.{n}" for n in ns] for f, ns in raw.items()}


def side_href(pair):
    return f"{pair}-side.html"


def para_num(pid):
    return "¶ " + pid.rsplit(".", 1)[1]


def conv_links(label, targets, who):
    if not targets:
        return ""
    links = ", ".join(f'<a href="#c-{t}" data-go aria-label="{who}, paragraph {int(t.rsplit(".", 1)[1])}">'
                      f'{para_num(t)}</a>' for t in targets)
    return f'\n          <p class="links">{label} {who} {links}</p>'


def conv_paras(unit_id, it, en, notes_raw, pair, links):
    out = []
    for i in para_order(it):
        attr, label, targets, who = links(i)
        out.append(
            f'''        <article class="cp" id="c-{i}" tabindex="-1"{attr}>
          <div class="cp-num"><a href="{pair}.html#{i}" title="This paragraph on the full page, with its notes" aria-label="Paragraph {int(i.rsplit('.', 1)[1])} on the full page, with its notes">{para_num(i)}</a></div>
          <p class="it" lang="it">{marked(it[i], [])}</p>
          <p class="en" lang="en">{emphasized(en[i], notes_raw)}</p>{conv_links(label, targets, who)}
        </article>''')
    return "\n".join(out)


CONV_SCRIPT = """<script>
(function () {
  var d = document.documentElement;
  d.classList.add("js");
  var conv = document.querySelector(".conv");
  if (!conv) return;
  var nmPane = conv.querySelector(".pane.nm"), fgPane = conv.querySelector(".pane.fg");
  var bar = document.querySelector(".conv-page .langbar");
  var narrow = window.matchMedia("(max-width: 760px)");
  var smooth = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
  var tabs = document.querySelectorAll("[data-tab]"), tabY = {};
  function setTab(t, keep) {
    var was = conv.getAttribute("data-tab");
    if (was && was !== t) tabY[was] = window.scrollY;
    conv.setAttribute("data-tab", t);
    tabs.forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.tab === t)); });
    if (!keep && was !== t) window.scrollTo(0, tabY[t] != null ? tabY[t] : conv.offsetTop - 8);
  }
  setTab("nm", true);
  tabs.forEach(function (b) { b.addEventListener("click", function () { setTab(b.dataset.tab); }); });
  function ids(el, key) { return (el.getAttribute(key) || "").split(" ").filter(Boolean); }
  function byId(id) { return document.getElementById("c-" + id); }
  function select(fg) {
    conv.querySelectorAll(".cp.sel, .cp.hl").forEach(function (e) { e.classList.remove("sel", "hl"); });
    if (!fg) return;
    fg.classList.add("sel");
    ids(fg, "data-answers").forEach(function (id) { var e = byId(id); if (e) e.classList.add("hl"); });
  }
  function settle() {   // wide: the panes fill the window under the language bar
    if (narrow.matches) return;
    var top = conv.getBoundingClientRect().top + window.scrollY - bar.offsetHeight;
    if (Math.abs(window.scrollY - top) > 2) window.scrollTo({ top: top, behavior: arguments[0] || smooth });
  }
  function paneTo(pane, el, how) { pane.scrollTo({ top: el.offsetTop - 44, behavior: how || smooth }); }
  function bring(el, how) {
    var pane = el.closest(".pane");
    if (narrow.matches) {
      setTab(pane === fgPane ? "fg" : "nm", true);
      el.scrollIntoView({ behavior: how || smooth, block: "start" });
    } else {
      settle(how);
      paneTo(pane, el, how);
    }
    el.focus({ preventScroll: true });
  }
  // Reading the reply on a wide screen: when a new paragraph of it reaches the
  // reading line, the chapter brings the paragraph it chiefly answers into view,
  // unless the reader has moved the chapter by hand since.
  var current = null, ticking = false, lock = 0, own = false, moved = 0;
  conv.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[data-go]");
    if (!a) return;
    var el = document.getElementById(a.getAttribute("href").slice(1));
    if (!el) return;
    e.preventDefault();
    lock = Date.now() + 1200; own = false;
    var from = a.closest(".cp");
    if (from.closest(".pane") === fgPane) { select(from); current = from; }
    else if (el.closest(".pane") === fgPane) { select(el); current = el; }
    bring(el);
    history.replaceState(null, "", "#" + el.id);
  });
  ["wheel", "touchstart", "keydown"].forEach(function (ev) {
    nmPane.addEventListener(ev, function () { own = true; moved = 0; }, { passive: true });
    [nmPane, fgPane].forEach(function (p) { p.addEventListener(ev, function () { if (ev !== "keydown") settle(); }, { passive: true }); });
  });
  fgPane.addEventListener("scroll", function () {
    if (ticking || narrow.matches) return;
    ticking = true;
    requestAnimationFrame(function () {
      ticking = false;
      var cps = fgPane.querySelectorAll(".cp"), pick = null;
      var line = fgPane.getBoundingClientRect().top + fgPane.clientHeight * 0.3;
      if (fgPane.scrollTop >= fgPane.scrollHeight - fgPane.clientHeight - 2) pick = cps[cps.length - 1];
      else cps.forEach(function (c) { if (!pick && c.getBoundingClientRect().bottom > line) pick = c; });
      if (!pick || pick === current) return;
      current = pick;
      select(pick);
      if (Date.now() < lock) return;
      if (own && ++moved < 2) return;
      own = false;
      var first = byId(ids(pick, "data-answers")[0]);
      if (first) paneTo(nmPane, first);
    });
  }, { passive: true });
  function start() {
    var el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (el && el.classList.contains("cp")) {
      var fg = el.closest(".pane") === fgPane ? el : byId(ids(el, "data-answered-by")[0]);
      if (fg) { select(fg); current = fg; }
      bring(el, "auto");
      if (!narrow.matches && fg) {
        if (fg === el) { var first = byId(ids(fg, "data-answers")[0]); if (first) paneTo(nmPane, first, "auto"); }
        else paneTo(fgPane, fg, "auto");
      }
    } else if (!narrow.matches) {
      current = fgPane.querySelector(".cp");
      select(current);
      var f = byId(ids(current, "data-answers")[0]);
      if (f) paneTo(nmPane, f, "auto");
    }
  }
  start();
  if (location.hash && document.fonts) document.fonts.ready.then(start);
  window.addEventListener("hashchange", start);
})();
</script>"""


def sidenav_html(published, current_pair, index_href="../index.html"):
    return (pairnav_html(published, current_pair, index_href)
            .replace('.html">← Pair', '-side.html">← Pair').replace('.html">Pair ', '-side.html">Pair '))


def build_side(pair, published):
    """pairs/<pair>-side.html: Machiavelli's chapter and Guicciardini's reply in
    two panes, each whole and in its own order. Each reply paragraph names the
    paragraphs of the chapter it answers (D517) and brings them into view;
    each chapter paragraph names the reply paragraphs that answer it. Notes
    and apparatus stay on the full page, which every paragraph number opens."""
    nm_id, fg_id = f"NM-DISC.{pair}", f"FG-CONS.{pair}"
    nm_it_m, nm_it = parse_corpus(nm_id, "NM-DISC")
    fg_it_m, fg_it = parse_corpus(fg_id, "FG-CONS")
    nm_en_m, nm_en, nm_notes_raw = parse_translation(nm_id, "NM-DISC")
    fg_en_m, fg_en, fg_notes_raw = parse_translation(fg_id, "FG-CONS")
    answers = answers_map(fg_id)
    assert set(answers) == set(fg_it), f"annotations/{fg_id}.md: answers: does not cover the unit's paragraphs"
    answered_by = {}
    for f in para_order(answers):
        for n in answers[f]:
            answered_by.setdefault(n, []).append(f)

    rows = pairing_map()
    row = next((r for r in rows if r["nm"] == nm_id), None)
    eyebrow = f"Pair {row['n']} of {len(rows)}" if row else pair
    title = page_title(nm_en_m, fg_en_m)
    full = f"{pair}.html"

    nm_html = conv_paras(nm_id, nm_it, nm_en, nm_notes_raw, pair, lambda i: (
        f' data-answered-by="{" ".join(answered_by.get(i, []))}"' if i in answered_by else "",
        "Answered by", answered_by.get(i, []), "Guicciardini"))
    fg_html = conv_paras(fg_id, fg_it, fg_en, fg_notes_raw, pair, lambda i: (
        f' data-answers="{" ".join(answers[i])}"', "Answers", answers[i], "Machiavelli"))

    CONTENT = f'''<title>A Conversation with Machiavelli — {html.escape(summary_plain(title))}, side by side</title>
{style("../")}

<div class="wrap">
<div class="conv-page">

  <header class="masthead">
    <p class="eyebrow"><a href="../index.html">A Conversation with Machiavelli</a> · {eyebrow} · Side by side</p>
    <h1>{summary_html(title)}
      <span class="sub">{html.escape(sub_label(pair))}</span></h1>
    <p class="conv-lead">Machiavelli's chapter and Guicciardini's reply, each whole and in its own
      order. Under each paragraph of the reply are the paragraphs of the chapter it answers: choose
      one to bring it into view; under each paragraph of the chapter, the replies to it. On a wide
      screen the two stand side by side, and as you read down the reply the chapter follows; on a
      phone, switch between them with the Machiavelli and Guicciardini buttons. The notes and the apparatus are on the
      <a href="{full}">full page</a>, which each paragraph number opens.</p>
{sidenav_html(published, pair)}
  </header>

  <div class="langbar" role="group" aria-label="Show which language">
    <span class="lb-label">Show</span>
    <button type="button" data-set-lang="en">English</button>
    <button type="button" data-set-lang="it">Italian</button>
    <button type="button" data-set-lang="both">Both</button>
    <span class="tabs" role="group" aria-label="Show which text">
      <button type="button" data-tab="nm">Machiavelli</button>
      <button type="button" data-tab="fg">Guicciardini</button>
    </span>
    <a class="full" href="{full}">Full page with notes</a>
  </div>

  <div class="conv">
    <section class="pane nm" tabindex="0" aria-label="Machiavelli, the chapter">
      <h2 class="pane-head">Machiavelli<span class="cite">{reader_ref(nm_id)}</span></h2>
{nm_html}
    </section>
    <section class="pane fg" tabindex="0" aria-label="Guicciardini, the reply">
      <h2 class="pane-head">Guicciardini<span class="cite">{reader_ref(fg_id)}</span></h2>
{fg_html}
    </section>
  </div>

{sidenav_html(published, pair).replace('class="pairnav"', 'class="pairnav pairnav-foot"')}

{COLOPHON.format(about="../about.html", dlog="../decisions.html", root="../", state=f"""
    <div class="state">
      <p><strong>Version {edition_version()} · {len(published)} of {len(rows)} pairs published.</strong>
        Which paragraphs of the chapter a reply paragraph answers is the editor's reading, argued in the
        notes on the <a href="{full}">full page</a> (<a class="dref" href="../decisions.html#D517">D517</a>).</p>
    </div>""")}

</div>
{CONV_SCRIPT}
</div>'''

    pairs_dir = ROOT / "site/pairs"
    path = pairs_dir / side_href(pair)
    path.write_text(
        wrap(CONTENT, f"{summary_plain(title)}: Machiavelli's chapter and Guicciardini's reply, side by side.",
             f"pairs/{side_href(pair)}", summary_plain(title) + ", side by side", search=False),
        encoding="utf-8")


# ---------------------------------------------------------------------------
# Build the index
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=None)
def themes():
    """apparatus/themes.md: key -> (name, description), in table order."""
    text = (ROOT / "apparatus/themes.md").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'^\|\s*([a-z]+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$', text, re.M):
        if m.group(1) != "key":
            out[m.group(1)] = (m.group(2), m.group(3))
    return out


def pair_meta(pair):
    """What the contents page needs of a pair: rubric heading, gist, move,
    themes and start-here place, all from the translations' front matter."""
    nm_en_m, _, _ = parse_translation(f"NM-DISC.{pair}", "NM-DISC")
    fg_en_m, _, _ = parse_translation(f"FG-CONS.{pair}", "FG-CONS")
    keys = [t.strip() for t in fg_en_m.get("themes", "").split(",") if t.strip()]
    unknown = [k for k in keys if k not in themes()]
    assert not unknown, f"FG-CONS.{pair}: themes not in apparatus/themes.md: {unknown}"
    move = fg_en_m.get("move", "")
    assert move in MOVES or not move, f"FG-CONS.{pair}: move {move!r} is not one of {MOVES}"
    return dict(title=page_title(nm_en_m, fg_en_m), gist=fg_en_m.get("gist", ""), move=move,
                themes=keys, start=int(fg_en_m["start_here"]) if fg_en_m.get("start_here") else None)


MOVES = ("concedes", "distinguishes", "corrects the evidence", "rejects as impertinent")

# Search (review pass 5): Pagefind's index is built from site/ at deploy, after
# the check job, and is not committed (.gitignore). The page loads it only if it
# is there, so a local copy of the site without the index simply shows no box.
SEARCH_SCRIPT = """<script>
(function () {
  var box = document.getElementById("search"); if (!box) return;
  var root = box.getAttribute("data-root") || "";
  var css = document.createElement("link"); css.rel = "stylesheet"; css.href = root + "pagefind/pagefind-ui.css";
  var js = document.createElement("script"); js.src = root + "pagefind/pagefind-ui.js";
  js.onload = function () {
    document.head.appendChild(css);
    box.hidden = false;
    new PagefindUI({ element: "#search-ui", showSubResults: true, showImages: false,
                     baseUrl: new URL(root || "./", location.href).pathname,
                     translations: { placeholder: "Search the edition" } });
  };
  document.head.appendChild(js);
})();
</script>"""


def build_index(published):
    published_by_nm = {p["nm"]: p for p in published}
    rows = pairing_map()
    meta = {p["pair"]: pair_meta(p["pair"]) for p in published}
    theme_tag = lambda k: f'<a class="tag-theme" href="#theme-{k}">{html.escape(themes()[k][0])}</a>'

    toc = []
    revised_dates = []
    book = None
    for r in rows:
        b = r["nm"].split(".")[1]
        if b != book:
            book = b
            label = "Book I" if b == "1" else f"Book {roman(int(b))}"
            n_book = sum(1 for x in rows if x["nm"].split(".")[1] == b)
            n_pub = sum(1 for x in rows if x["nm"].split(".")[1] == b and x["nm"] in published_by_nm)
            toc.append(f'''      <h2 class="book" id="book-{b}">{label} <span>{n_pub} of {n_book} pairs published</span></h2>''')
        pub = published_by_nm.get(r["nm"])
        if pub:
            m = meta[pub["pair"]]
            _, rev_d = pair_dates(pub["pair"])
            revised_dates.append(rev_d)
            gist = f'<div class="gist">{html.escape(m["gist"])}</div>' if m["gist"] else ""
            move = f'<span class="move">Guicciardini {html.escape(m["move"])}</span>' if m["move"] else ""
            tags = "".join(theme_tag(k) for k in m["themes"])
            toc.append(
                f'''      <div class="toc-row" id="pair-{pub['pair']}">
        <div class="n">{r['n']:02d}</div>
        <div><a href="pairs/{pub['pair']}.html">{summary_html(m["title"])}</a>
          {gist}
          <div class="ids">{reader_ref(r['nm'])} · {reader_ref(r['fg'])}{" · " + move if move else ""}
            · <a class="side" href="pairs/{side_href(pub['pair'])}" aria-label="Pair {r['n']}, side by side">Side by side</a></div>
          <div class="tags">{tags}</div></div>
      </div>''')
        else:
            toc.append(
                f'''      <div class="toc-row">
        <div class="n">{r['n']:02d}</div>
        <div><span class="unpublished">Not yet published</span>
          <div class="ids">{reader_ref(r['nm'])} · {reader_ref(r['fg'])}</div></div>
        <div></div>
      </div>''')

    starts = sorted((m["start"], p) for p, m in meta.items() if m["start"])
    start_html = "\n".join(
        f'''      <li><a href="pairs/{p}.html">{html.escape(meta[p]["gist"] or meta[p]["title"])}</a>
        <span class="ids">{reader_ref("NM-DISC." + p)} · Guicciardini {html.escape(meta[p]["move"])}</span></li>'''
        for _, p in starts)
    theme_html = []
    for k, (name, desc) in themes().items():
        ps = [p for p in meta if k in meta[p]["themes"]]
        if not ps:
            continue
        links = ", ".join(f'<a href="#pair-{p}" title="{html.escape(meta[p]["gist"])}">'
                          f'{reader_ref("NM-DISC." + p).replace("<i>Discorsi</i> ", "")}</a>' for p in ps)
        theme_html.append(f'''      <div class="theme" id="theme-{k}"><h3>{html.escape(name)}</h3>
        <p>{html.escape(desc)} <span class="theme-pairs">{links}</span></p></div>''')

    CONTENT = f'''<title>A Conversation with Machiavelli</title>
{style("")}

<div class="wrap">

  <header class="masthead index">
    <p class="eyebrow">A Conversation with Machiavelli · {len(published)} of {len(rows)} pairs published</p>
    <h1>Guicciardini's <i>Considerazioni</i> on the <i>Discorsi</i>
      <span class="sub">A free, bilingual, hyperlinked edition</span></h1>
    <p class="standfirst">Guicciardini's working notes on the <i>Discorsi</i> survive as 39 replies. Each pair below
      puts the chapter and the reply on one screen, Italian and English facing, with a transparent apparatus.</p>
    <p class="wayin">New here? Read the <a href="introduction.html">introduction</a>, then start with one of the
      pairs below. <a href="about.html#apparatus">How to read a page</a> · <a href="#themes">Themes</a> ·
      <a href="glossary.html">Glossary</a></p>
    <div id="search" class="search" data-root="" hidden><div id="search-ui"></div></div>
  </header>

  <section class="start" aria-labelledby="start-here">
    <h2 id="start-here">Start here</h2>
    <p>Five disputes that need no background; each is complete on its page. Under each pair is
      Guicciardini's main move: he <b>concedes</b> Machiavelli's point with limits, <b>distinguishes</b> cases
      Machiavelli ran together, <b>corrects the evidence</b> he cites, or <b>rejects</b> an argument
      <b>as impertinent</b> to the question.</p>
    <ol>
{start_html}
    </ol>
  </section>

  <section class="work">
    <div class="toc">
{chr(10).join(toc)}
    </div>
  </section>

  <section class="themes" aria-labelledby="themes">
    <h2 id="themes">Themes</h2>
    <p>The same questions come back across the three books. Each pair is listed under one to three.</p>
{chr(10).join(theme_html)}
  </section>

{COLOPHON.format(about="about.html", dlog="decisions.html", root="", state=f"""
    <div class="state">
      <p><strong>Version {edition_version()} · {len(published)} of {len(rows)} pairs published.</strong>
        Last updated {long_date(max(revised_dates)) if revised_dates else "—"}. Each pair is dated on its page, by its last revision.
        This edition is versioned, not frozen. Publish, be wrong, fix it, publish again, and date every page.
        Edited by David McDougall. AI-assisted English translation edited by David McDougall.</p>
    </div>""")}

{SEARCH_SCRIPT}
</div>'''

    site = ROOT / "site"
    artifact_input("index-content.html", CONTENT)
    (site / "index.html").write_text(
        wrap(CONTENT, "A free, bilingual, hyperlinked edition of Guicciardini's Considerazioni "
                      "and the Discorsi chapters they answer.", "", SITE_NAME, search=False),
        encoding="utf-8",
    )
    print("site/index.html", (site / "index.html").stat().st_size, "bytes —",
          len(published), "of", len(rows), "pairs listed")
    build_about(published)
    build_decisions(published)
    for kind in REF_PAGES:
        build_reference(kind, published)
    build_introduction(published)
    build_shared(published)
    build_data(published)


def build_data(published):
    """site/data/: the published text as data. Italian CC0, English CC BY 4.0."""
    units_out, rows = [], []
    pairs_out = []
    for row in published:
        pair = row["pair"]
        pub, rev = pair_dates(pair)
        url = SITE_URL + f"pairs/{pair}.html"
        units = []
        for unit, work in ((row["nm"], "NM-DISC"), (row["fg"], "FG-CONS")):
            c_meta, it = parse_corpus(unit, work)
            t_meta, en, _ = parse_translation(unit, work)
            assert set(it) == set(en), f"{unit}: paragraph ids differ"
            paras = [{"id": pid, "it": it[pid], "en": en[pid], "url": f"{url}#{pid}"}
                     for pid in para_order(it)]
            if work == "FG-CONS":   # the chapter paragraphs each answers (D517)
                amap = answers_map(unit)
                for para in paras:
                    para["answers"] = amap[para["id"]]
            u = {
                "unit": unit,
                "author": WORKS[work]["author"],
                "work": WORKS[work]["work_title"],
                "responds_to": c_meta.get("responds_to") or None,
                "rubric_it": c_meta.get("rubric") or None,
                "rubric_en": t_meta.get("rubric_en") or None,
                "governing_witness": c_meta.get("governing_witness"),
                "source_version": c_meta.get("version"),
                "integrity_class": c_meta.get("integrity_class"),
                "translation_version": t_meta.get("version"),
                "translation_status": t_meta.get("status"),
                "paragraphs": paras,
            }
            units.append(u)
            for para in paras:
                rows.append([pair, unit, u["author"], para["id"], para["it"], para["en"],
                             u["governing_witness"], para["url"]])
        pairs_out.append({"pair": pair, "number": row["n"], "url": url,
                          "published": pub, "revised": rev, "units": units})
    data = {
        "title": "A Conversation with Machiavelli: Guicciardini's Considerazioni on the Discorsi",
        "version": edition_version(),
        "url": SITE_URL,
        "repository": "https://github.com/davidmcdougall/conversation-with-machiavelli",
        "credit": "Ed. David McDougall; AI-assisted English translation edited by David McDougall.",
        "licences": {
            "it": "CC0-1.0 (the established Italian text, rubric_it, and all metadata)",
            "en": "CC-BY-4.0, where rights subsist (the English, rubric_en)",
            "details": "LICENSE and REUSE.toml in the repository",
        },
        "conventions": ("Text keeps the edition's inline marks: *asterisks* for italics; "
                        "[square brackets] for words supplied by the editor (Italian) or the "
                        "translator (English). Each Considerazioni paragraph lists under `answers` the "
                        "Discorsi paragraphs it answers, as the commentary argues (D517). Notes, variants "
                        "and commentary are on the site and in the repository, not in this file."),
        "pairs_published": len(published),
        "pairs_total": len(pairing_map()),
        "pairs": pairs_out,
    }
    out = ROOT / "site/data"
    out.mkdir(parents=True, exist_ok=True)
    (out / "edition.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n",
                                      encoding="utf-8")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["pair", "unit", "author", "paragraph", "italian", "english", "governing_witness", "url"])
    w.writerows(rows)
    (out / "paragraphs.csv").write_text(buf.getvalue(), encoding="utf-8")
    print("site/data/edition.json and paragraphs.csv:", len(rows), "paragraphs")


def build_about(published):
    rows = pairing_map()
    CONTENT = f'''<title>About — A Conversation with Machiavelli</title>
{style("")}

<div class="wrap">

  <header class="masthead">
    <p class="eyebrow"><a href="index.html">A Conversation with Machiavelli</a> · About this edition</p>
    <h1>About this edition</h1>
  </header>

  <section class="about">
{ABOUT}
  </section>

  <nav class="pairnav pairnav-foot"><a href="index.html">← All {len(rows)} pairs</a></nav>

{COLOPHON.format(about="about.html", dlog="decisions.html", root="", state=f"""
    <div class="state">
      <p><strong>Version {edition_version()} · {len(published)} of {len(rows)} pairs published.</strong>
        This edition is versioned, not frozen.</p>
    </div>""")}

</div>'''
    site = ROOT / "site"
    (site / "about.html").write_text(
        wrap(CONTENT, "What this edition is, its title, its method and its licence.",
             "about.html", "About — " + SITE_NAME), encoding="utf-8")
    print("site/about.html", (site / "about.html").stat().st_size, "bytes")


def _dlog_inline(text):
    """A decision-log cell: escaped, `code` and *emphasis* italic, **bold**,
    D- and O-numbers linked to their rows on this page."""
    t = html.escape(text)
    t = re.sub(r'`([^`]+)`', r'<code lang="it">\1</code>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'(?<![\w*])\*([^*]+)\*(?![\w*])', r'<i>\1</i>', t)
    return link_refs(t, dlog="")


def build_decisions(published):
    """site/decisions.html: apparatus/decision-log.md as a page, one anchor per
    D- or O-number, so that every ruling cited on a pair page can be opened.
    Its final form (review pass 5): the rows as written, with a short account
    of what the log is, links to its sections, and every mention of a
    reference page linked to it."""
    rows = pairing_map()
    src = (ROOT / "apparatus/decision-log.md").read_text(encoding="utf-8")
    out, table, header, sections = [], [], None, []

    def flush():
        nonlocal table
        if table:
            th = "".join(f"<th>{_dlog_inline(c)}</th>" for c in header) if header else ""
            out.append('<div class="tscroll"><table>' + (f"<thead><tr>{th}</tr></thead>" if th else "") +
                       "<tbody>" + "".join(table) + "</tbody></table></div>")
            table = []

    for line in src.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            if cells and re.fullmatch(r"[DO]\d+", cells[0]):
                tds = "".join(f"<td>{_dlog_inline(c)}</td>" for c in cells)
                table.append(f'<tr id="{cells[0]}">{tds}</tr>')
            else:
                flush()
                header = cells
            continue
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            flush()
            head = line[3:].strip()
            sections.append((slug(head), _dlog_inline(head)))
            out.append(f'<h2 id="{slug(head)}">{_dlog_inline(head)}</h2>')
        elif line.strip():
            flush()
            out.append(f"<p>{_dlog_inline(line.strip())}</p>")
    flush()

    CONTENT = f'''<title>Decision log — A Conversation with Machiavelli</title>
{style("")}

<div class="wrap">

  <header class="masthead">
    <p class="eyebrow"><a href="index.html">A Conversation with Machiavelli</a> · Decision log</p>
    <h1>Decision log</h1>
    <p class="standfirst">Every ruling the edition has made on a reading or a rendering, numbered, with the
      words it concerns, what was decided and why. The notes on each pair cite these numbers, and each opens
      its row here. This is the edition's working record, kept as it was written: it names the
      transcription passes and the files the work was done in, which the reading pages leave out.</p>
    <nav class="sections">{" · ".join(f'<a href="#{i}">{t}</a>' for i, t in sections)}</nav>
  </header>

  <section class="dlog">
{chr(10).join(out)}
  </section>

  <nav class="pairnav pairnav-foot"><a href="index.html">← All {len(rows)} pairs</a></nav>

{COLOPHON.format(about="about.html", dlog="decisions.html", root="", state=f"""
    <div class="state">
      <p><strong>Version {edition_version()} · {len(published)} of {len(rows)} pairs published.</strong>
        {sum(1 for x in out for _ in re.finditer(r'<tr id=', x))} rulings, generated from <span class="sig">apparatus/decision-log.md</span> with the site.</p>
    </div>""")}

</div>'''
    site = ROOT / "site"
    (site / "decisions.html").write_text(
        wrap(CONTENT, "The edition's decision log: every ruling on a reading or a rendering, numbered.",
             "decisions.html", "Decision log — " + SITE_NAME, search=False), encoding="utf-8")
    print("site/decisions.html", (site / "decisions.html").stat().st_size, "bytes")


# ---------------------------------------------------------------------------
# Reference pages (review pass 5): the glossary, the names, the Latin words and
# the introduction, published from apparatus/ so that every mention on a page
# can link to them. Rendered from the files as they stand; nothing is retyped.
# ---------------------------------------------------------------------------

REF_PAGES = {
    "glossary": dict(
        src="apparatus/glossary.md", title="Glossary", prefix="g-", col0="Italian",
        description="The edition's fixed English for the words that carry the argument.",
        standfirst=(
            "The English the translation gives a word each time it carries weight, so that a word in "
            "one text can be found again in the other. The first sections hold the families ruled "
            "at the start; the rest were added pair by pair, as each word appeared a second time. "
            "Where a rendering was ruled, its number opens the ruling in the "
            '<a href="decisions.html">decision log</a>. “NM” is Machiavelli and “FG” Guicciardini; '
            "“.03” is a paragraph of the pair the section names.")),
    "names": dict(
        src="apparatus/names.md", title="Names", prefix="n-", col0="Italian",
        description="How the edition gives the names of people, peoples and places in English.",
        standfirst=(
            "Names are given in an established English form where one exists, and otherwise as the "
            "Italian prints them. Classical names take their standard English form, since the facing "
            "Italian shows the original. The notes on each pair identify the people; this list keeps "
            "the English forms the same across the edition.")),
    "latin": dict(
        src="apparatus/latin.md", title="Latin words and phrases", prefix="la-", col0="Latin",
        description="The Latin words and phrases the edition prints in italic.",
        standfirst=(
            "Both authors write Italian with Latin in it: a phrase of Livy's, a legal formula, a "
            "word of the schools. These are the Latin words and phrases the edition prints in "
            "italic and marks as Latin for browsers and screen readers. The notes on each pair "
            "translate them where they stand.")),
}


def slug(term):
    import unicodedata
    t = unicodedata.normalize("NFKD", html.unescape(term)).encode("ascii", "ignore").decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-') or "x"


def ref_heading(text):
    """Section headings without the working dates and file names."""
    text = re.sub(r'^Ruled in SCOPE §\d+\s*[—-]\s*', '', text)
    text = re.sub(r'\s*\(\d{4}-\d{2}-\d{2}\)$', '', text)
    text = re.sub(r'^Added from (?:FG-CONS|NM-DISC)\.(\d+)\.(\w+)', lambda m:
                  f"From the {roman(int(m.group(1)))}.{m.group(2)} pair", text)
    text = re.sub(r'^Added from ', 'From ', text)
    if re.fullmatch(r'Added \d{4}-\d{2}-\d{2}', text):
        text = "Further terms"
    return text[:1].upper() + text[1:]


@functools.lru_cache(maxsize=None)
def ref_blocks(kind):
    """(blocks, term map) for a reference page. Blocks are ("h", text),
    ("p", text) or ("t", header, [(anchor, cells)]). The term map takes each
    `term` in a row's first cell, folded, to that row's anchor."""
    cfg = REF_PAGES[kind]
    src = (ROOT / cfg["src"]).read_text(encoding="utf-8")
    src = re.sub(r'^---\n.*?\n---\n', '', src, count=1, flags=re.S)
    lines = src.splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith("|") or l.startswith("## ")), 0)
    blocks, terms, used = [], {}, set()
    table, header, para = None, None, []

    def flush_para():
        if para:
            blocks.append(("p", " ".join(para)))
            para.clear()

    body = lines[start:] + [""]
    sep = lambda l: l.startswith("|") and set(l.replace("|", "")) <= set("-: ")
    for i, line in enumerate(body):
        if line.startswith("|"):
            flush_para()
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if sep(line):
                continue
            if table is None:
                table = []
                if i + 1 < len(body) and sep(body[i + 1]):
                    header = cells          # a header row, with its rule under it
                    blocks.append(("t", header, table))
                    continue
                blocks.append(("t", header or ["", "English", "Note"], table))
            found = re.findall(r'`([^`]+)`', cells[0]) or [re.sub(r'[*`]', '', cells[0])]
            base = cfg["prefix"] + slug(found[0])
            anchor, n = base, 2
            while anchor in used:
                anchor, n = f"{base}-{n}", n + 1
            used.add(anchor)
            for t in found:
                terms.setdefault(fold(html.unescape(t)).lower().strip(), anchor)
            table.append((anchor, cells))
            continue
        table = None
        if line.startswith("## "):
            flush_para()
            blocks.append(("h", ref_heading(line[3:].strip())))
        elif line.startswith("#"):
            flush_para()
        elif line.strip().startswith("<!--"):
            continue
        elif line.strip():
            para.append(line.strip())
        else:
            flush_para()
    return blocks, terms


def ref_anchor(kind, term):
    """The row a term has on a reference page, or None. Tries the term as
    given, its first "..." segment, without an article, then its words, then
    a listed term that differs only in its final vowels (corrotta, corrotto)."""
    if kind not in REF_PAGES or not term:
        return None
    terms = ref_blocks(kind)[1]
    t = fold(html.unescape(re.sub(r'<[^>]+>', '', term))).lower().strip(" .,;:\"“”'")
    first = re.split(r'\s*(?:\.\.\.|…)\s*', t)[0].strip()
    bare = re.sub(r"^(?:il|la|lo|le|gli|i|l'|un|una|uno|questo|questa|quel|quella)\s+", '', first)
    cands = [t, first, bare] + sorted((w for w in bare.split() if len(w) >= 5), key=len, reverse=True)
    for c in cands:
        if c in terms:
            return terms[c]
    for c in cands:
        if " " in c or len(c) < 6:
            continue
        stem = c[:-1].rstrip("aeiou")
        if len(stem) >= 5:
            hits = sorted(k for k in terms if " " not in k and k[:-1].rstrip("aeiouj") == stem)
            if hits:
                return terms[hits[0]]
    return None


@functools.lru_cache(maxsize=None)
def names_english():
    """English forms on the names page, longest first, as one pattern, and
    each form's row."""
    blocks, _ = ref_blocks("names")
    forms = {}
    for b in blocks:
        if b[0] != "t":
            continue
        for anchor, cells in b[2]:
            if len(cells) < 2:
                continue
            for f in re.split(r'\s*[/;,]\s*|\s+\(|\)', re.sub(r'[*`]', '', cells[1])):
                f = f.strip()
                if len(f) >= 4 and f[0].isupper():
                    forms.setdefault(f, anchor)
    if not forms:
        return None, {}
    pat = re.compile(r'\b(' + "|".join(re.escape(f) for f in sorted(forms, key=len, reverse=True)) + r')\b')
    return pat, forms


def md_inline(text, root=""):
    """Markdown in an apparatus file, for a page: escaped; `term` and *emphasis*
    italic (Latin where the Latin list has it); **bold**; [text](url) links;
    record identifiers dropped; rulings and reference files linked."""
    links = []

    def keep(m):
        links.append((m.group(1), m.group(2)))
        return f"\x02{len(links) - 1}\x02"
    t = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', keep, text)
    t = html.escape(t)
    t = re.sub(r'`([^`]+)`', lambda m: f'<i lang="{term_lang(m.group(1))}">{m.group(1)}</i>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'\*([^*]+)\*', lambda m: f'<i>{m.group(1)}</i>', t)
    t = link_refs(t, dlog=root + "decisions.html")
    return re.sub(r'\x02(\d+)\x02', lambda m: (
        f'<a href="{html.escape(links[int(m.group(1))][1])}">'
        f'{html.escape(links[int(m.group(1))][0])}</a>'), t)


def ref_state(published, extra=""):
    rows = pairing_map()
    return f"""
    <div class="state">
      <p><strong>Version {edition_version()} · {len(published)} of {len(rows)} pairs published.</strong>
        {extra}This edition is versioned, not frozen.</p>
    </div>"""


def simple_page(path, title, eyebrow, standfirst, body, description, published, extra="", cls="refpage"):
    rows = pairing_map()
    CONTENT = f'''<title>{html.escape(title)} — A Conversation with Machiavelli</title>
{style("")}

<div class="wrap">

  <header class="masthead">
    <p class="eyebrow"><a href="index.html">A Conversation with Machiavelli</a> · {html.escape(eyebrow)}</p>
    <h1>{html.escape(title)}</h1>
    {f'<p class="standfirst">{standfirst}</p>' if standfirst else ""}
  </header>

  <section class="{cls}">
{body}
  </section>

  <nav class="pairnav pairnav-foot"><a href="index.html">← All {len(rows)} pairs</a></nav>

{COLOPHON.format(about="about.html", dlog="decisions.html", root="", state=ref_state(published, extra))}

</div>'''
    out = ROOT / "site" / path
    out.write_text(wrap(CONTENT, description, path, title + " — " + SITE_NAME), encoding="utf-8")
    print(f"site/{path}", out.stat().st_size, "bytes")


FILTER_SCRIPT = """<script>
(function () {
  var box = document.getElementById("ref-filter"); if (!box) return;
  box.hidden = false;
  var input = box.querySelector("input"), rows = document.querySelectorAll(".refpage tbody tr"),
      fold = function (s) { return s.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase(); };
  input.addEventListener("input", function () {
    var q = fold(input.value.trim());
    rows.forEach(function (r) { r.hidden = q && fold(r.textContent).indexOf(q) < 0; });
    document.querySelectorAll(".refpage h2, .refpage table, .refpage > p:not(.ref-filter)").forEach(function (el) {
      if (el.tagName === "TABLE") { el.parentNode.hidden = q && !el.querySelector("tbody tr:not([hidden])"); }
      else { el.hidden = !!q; }
    });
  });
})();
</script>"""


def build_reference(kind, published):
    cfg = REF_PAGES[kind]
    blocks, terms = ref_blocks(kind)
    out = []
    for b in blocks:
        if b[0] == "h":
            out.append(f'<h2 id="{slug(b[1])}">{md_inline(b[1])}</h2>')
        elif b[0] == "p":
            out.append(f"<p>{md_inline(b[1])}</p>")
        else:
            _, header, table = b
            head = [cfg["col0"]] + header[1:]
            th = "".join(f"<th>{md_inline(c)}</th>" for c in head)
            trs = "".join(
                f'<tr id="{a}">' + "".join(f"<td>{md_inline(c)}</td>" for c in cells) + "</tr>"
                for a, cells in table)
            out.append(f'<div class="tscroll"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
    n = sum(len(b[2]) for b in blocks if b[0] == "t")
    filt = (f'<p id="ref-filter" class="ref-filter" hidden><label>Find a word '
            f'<input type="search" autocomplete="off" spellcheck="false"></label></p>')
    body = filt + "\n" + "\n".join(out) + "\n" + FILTER_SCRIPT
    simple_page(f"{kind}.html", cfg["title"], cfg["title"], cfg["standfirst"], body,
                cfg["description"], published,
                extra=f"{n} entries. ")


def build_introduction(published):
    """site/introduction.html from apparatus/introduction.md: headings,
    paragraphs, block quotations and numbered footnotes."""
    src = (ROOT / "apparatus/introduction.md").read_text(encoding="utf-8")
    fm = re.match(r'^---\n(.*?)\n---\n', src, re.S)
    meta = parse_frontmatter(fm.group(1)) if fm else {}
    body = src[fm.end():] if fm else src
    notes, order = {}, []
    for m in re.finditer(r'^\[\^(\w+)\]:\s*(.+)$', body, re.M):
        notes[m.group(1)] = m.group(2).strip()
    body = re.sub(r'^\[\^\w+\]:.*$', '', body, flags=re.M)
    body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    sections = re.split(r'\n\s*\n', body.strip())
    out = []

    def fnref(m):
        key = m.group(1)
        if key not in order:
            order.append(key)
        k = order.index(key) + 1
        return f'<sup class="mk"><a id="fr-{key}" href="#fn-{key}">{k}</a></sup>'
    for block in sections:
        block = block.strip()
        if not block or block.startswith("# "):
            continue
        if block.startswith("## "):
            out.append(("h", block[3:].strip()))
            continue
        quote = block.startswith(">")
        text = " ".join(l.lstrip("> ").strip() for l in block.splitlines())
        out.append(("q" if quote else "p", text))
    # Drop a heading left with nothing under it (Further reading, until its
    # entries are catalogue-checked).
    kept = [b for i, b in enumerate(out)
            if not (b[0] == "h" and (i + 1 == len(out) or out[i + 1][0] == "h"))]
    html_out = []
    for kind, text in kept:
        t = md_inline(text)
        t = t.replace("The About page", '<a href="about.html">The About page</a>')
        t = re.sub(r'\[\^(\w+)\]', fnref, t)
        if kind == "h":
            html_out.append(f'<h2 id="{slug(text)}">{t}</h2>')
        elif kind == "q":
            html_out.append(f'<blockquote lang="it"><p>{t}</p></blockquote>')
        else:
            html_out.append(f"<p>{t}</p>")
    if order:
        html_out.append('<h2 id="notes">Notes</h2>\n<ol class="fnotes">' + "".join(
            f'<li id="fn-{k}">{md_inline(notes.get(k, ""))} <a href="#fr-{k}" title="Back">↩</a></li>'
            for k in order) + "</ol>")
    status = meta.get("status", "")
    extra = ("A draft, to be rewritten by the editor before version 1.0. "
             if status != "rewritten" else "")
    simple_page("introduction.html", "Introduction", "Introduction", "", "\n".join(html_out),
                "An introduction to Guicciardini's Considerazioni on Machiavelli's Discorsi.",
                published, extra=extra, cls="about intro")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pair", nargs="?", help='pair id, e.g. "1.12"')
    ap.add_argument("--all", action="store_true", help="rebuild every published pair")
    ap.add_argument("--index", action="store_true", help="rebuild only the index")
    args = ap.parse_args()

    published = discover_published()

    if args.index:
        pass
    elif args.all:
        for row in published:
            build_pair(row["pair"], published)
            build_side(row["pair"], published)
    elif args.pair:
        if args.pair not in [p["pair"] for p in published]:
            available = ", ".join(p["pair"] for p in published) or "none"
            sys.exit(
                f'Pair "{args.pair}" is not published yet (needs both '
                f"translations/NM-DISC.{args.pair}.md and translations/FG-CONS.{args.pair}.md). "
                f"Published pairs: {available}"
            )
        build_pair(args.pair, published)
        build_side(args.pair, published)
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            for row in published:
                if row["pair"] != args.pair:
                    build_pair(row["pair"], published)
                    build_side(row["pair"], published)
        print(f"refreshed the other {len(published) - 1} published pairs")
    else:
        ap.error('give a pair id (e.g. "1.12"), or --all')

    build_index(published)
    # SCOPE §2 and §4 tables follow the files; refresh them with every build.
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "scripts/state"), "--write"], check=True)


if __name__ == "__main__":
    main()
