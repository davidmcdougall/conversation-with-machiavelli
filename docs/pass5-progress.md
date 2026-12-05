# Review pass 5 (amateur navigation): progress note

Resume from here. Prompt: David's review pass 5 prompt of 2026-12-05 (row 5
of the plan in `docs/review-2026-11-25.md`).
Started 2026-12-05 from 272308c (tree clean). Model: claude-opus-5-5.

Per batch: edit, `build.py --all`, `validate`, `state --check`,
`checklinks`, commit, update this note.

## Batches

- [x] 1. Reference pages: glossary, names, Latin words and introduction
      published; decision log in its final form; every mention of them on
      a page linked (to the row where the term has one). 836 of 895
      glossary mentions, 87 of 89 names and 9 of 10 Latin open the row of
      the term the note has just named; the rest open the page.
      `register.md` and `problematic.md` stay working files and link to the
      repository. Two notes (FG I.10, I.11) cited `problematic.md` for the
      four acts; they now cite the glossary's `non so già`.
- [x] 2. Pair pages: a jump link to the reply and back; commentary
      (Argument, History, Cross-reference) shown by default; notes and
      variants behind a toggle; contrast checked to WCAG AA. Muted and
      faint text recoloured: light #4A504C / #606662 (7.1 and 5.1 on the
      paper, 6.6 and 4.7 on the sunk panels), dark #ABB1AB / #8C928D (8.1
      and 5.6; 7.5 and 5.1). Every other text colour already passed. The
      toggle opens itself when a marker or a URL points into it (checked
      in headless Chrome).
- [x] 3–4. Editor's summaries cut to three sentences (at most 75 words)
      ending with Guicciardini's move; a one-line gist, a move and theme
      tags for each pair, in the front matter of the Guicciardini
      translation; five pairs marked `start_here`. Done for all 39 in one
      commit, since they were drafted together. Rule recorded as D516 and in
      `register.md`; themes named in `apparatus/themes.md`. Moves: 21
      distinguishes, 14 corrects the evidence, 3 concedes, 1 rejects as
      impertinent. Cold check owed.
- [x] 5. Index: gists, moves, a start-here set (I.4, I.7, I.12, I.58,
      II.24: one pair for each move), theme tags with a Themes section,
      Pagefind search (index built at deploy, not committed; pinned
      pagefind 1.6.0; tested locally: 44 pages indexed, a query returns
      pair pages and glossary rows). The index, 404 and decision log are
      not indexed.
- [ ] Cold check by a separate subagent (model recorded)
- [ ] CHANGELOG entry; full diff to `Claude outputs/pass5.diff`
