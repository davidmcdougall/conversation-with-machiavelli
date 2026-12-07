# Changelog

The edition is versioned, not frozen. The version is set in `SCOPE.md` and
shown on every page; each page also carries its own published and revised
dates. Per-unit text versions are in each unit's front matter.

## Unreleased

### Review pass 1: doctrine and facts (DEC-013, 2026-11-25)

- The 1824 *Discorsi* governs for availability and legibility, and every
  Machiavelli source note now says so. A future edition may rely on the 1531
  Blado printing.
- Bausi 2001 is now consulted as Palmarocchi 1933 is: readings reported at
  emended or split loci, expression never copied.
- The *Considerazioni* are described as unrevised working notes, of which 39
  replies survive. "Did not stop early", "the set is closed" and "passed
  over the rest" are withdrawn.
- One dating of the *Considerazioni*, with its source, used everywhere.
- v1.0 adds a criterion: scholarship (bibliography, further reading,
  secondary literature), with every citation checked against a catalogue.
- SCOPE §7 no longer cites `qc/source-integrity/`, which was never in the
  repository; it cites FG-CONS-I12-F001, the evidence that backs the rule.
- Word counts are now real counts of the bodies: 18,642 Italian words for
  Guicciardini and 35,461 for Machiavelli.
- `CITATION.cff` has a preferred citation (an edited work, with David
  McDougall as editor), no longer says "critical edition", and maps each
  licence to its component.
- Per-version tags and snapshots: `docs/releasing.md`.

### Review pass 2: rights and licensing (2026-11-26)

- The Cutinelli-Rendina dating of the *Considerazioni* is now applied
  everywhere. It was approved in pass 1 but missing from that commit.
- `RIGHTS_AND_SOURCES.md` §6 is marked as awaiting a second reader. It now
  covers UK CDPA s. 9(3) and the current state of UK reform, and Palmarocchi
  under art. 85-*quater* and the 70-year term, with his prose entering the
  Italian public domain on 1 January 2027.
- What Palmarocchi's own Nota says about each 1933 reading we report is
  recorded in `sources/comparisons/FG-CONS/WIT-FG-CONS-1933-basis.yml`.
- Source notes link to the cited pages at the Internet Archive. No new
  witness extracts will be added.
- Licences are machine-readable: `rel="license"` on each column head,
  JSON-LD describing each column's licence, and a licence line in every
  footer.

### Follow-up to pass 2 (2026-11-26)

- The *Considerazioni* are now described as unfinished. The autograph sets
  out twenty more chapters with blank pages after them, as the 1933 edition
  reports (DEC-013 point 3, amended).
- D38 is reopened as O51, for the fifteen places where our text keeps a
  Canestrini reading that the 1933 edition calls an error against the
  autograph.

### Review pass 3: reader apparatus (2026-11-26)

- Variants are a conventional apparatus: the edition's reading, a bracket,
  each other reading with its siglum (M, G for the *Discorsi*; C, P for the
  *Considerazioni*), one entry per locus, with a sigla line on every page
  and a key on the About page. Where Palmarocchi's Nota gives a reading as
  the autograph's, the entry says so.
- Notes are numbered and variants lettered, with markers in the Italian
  where each lemma stands; the margin counts are gone. On a phone reading
  the English alone, the markers close the English paragraph.
- Transcription process is off the reader pages: passes, readers, the
  collator, witness and record identifiers. It stays in `sources/`. 177
  sentences of the translator's notes and one commentary note are reworded
  to say what the print shows rather than who read it.
- The decision log is published (`decisions.html`), and every D- and
  O-number on a page links to its row.
- The About page and the introduction say plainly that the commentary and
  notes were drafted by AI and edited by David McDougall.
- Index rows are no longer dated.
- `scripts/validate` check 6 keeps process off reader pages.

### Review pass 4: Argument notes (claude-opus-5-5, 2026-12-05)

- Every Argument note in the commentary is cut to one or two sentences
  saying what is at stake in the paragraph, never a retelling of the text
  beside it. Of 322 notes, 304 remain; the 18 that only restated the text
  are deleted. Every same-pair link the old notes carried is kept, in the
  cut note or in the Cross-reference note.
- Cross-reference and History notes are kept. No History note or citation
  changed, and no reading changed.
- The About page now describes the Argument note as saying "in a sentence
  or two what is at stake in the paragraph", left out "where the text
  speaks for itself".
- Cold check: four separate reviewers (claude-opus-5-5) that had not seen
  the cuts read every note against the Italian and English beside it and
  made about 125 findings. The commonest was a dropped hedge or condition
  (`credo`, `forse`, "almost always", "many times"). The rest were notes
  that still paraphrased, a few misreadings, and paragraphs that needed a
  note they lacked. All are fixed. The note at Machiavelli I.14.04 now
  says that the second "the one ... the other" must be read the other way
  round (Papirius prudent, Appius rash); the reading is unchanged.
- Each annotation file records the cut and the cold check in its
  `argument_cut` line. `docs/pass4-progress.md` lists the batches.

### Review pass 5: amateur navigation (claude-opus-5-5, 2026-12-05)

- The glossary, the names, the Latin words and the introduction are pages
  of the site, with an anchor on every row and a find-a-word filter. A note
  that cites one of them links to the row of the term it names where the list has one, otherwise
  to the page.
  The introduction is marked as a draft to be rewritten before v1.0.
- The decision log has a standfirst saying what it is, links to its
  sections, and fits a phone. `register.md` and `problematic.md` stay
  working files and link to the repository.
- Contents page: each row gives a one-line gist of the dispute,
  Guicciardini's move and theme tags; a Start here list of five pairs (I.4,
  I.7, I.12, I.58, II.24); a Themes section over nine themes
  (`apparatus/themes.md`); a line explaining the four moves. Rows stay
  undated.
- Search is Pagefind 1.6.0, built at deploy from the checked site; nothing
  generated is committed.
- Pair pages: a link from the head to Guicciardini's reply, and between the
  two section heads; the commentary (Argument, History, Cross-reference)
  shown under each paragraph; the notes on words and the variants behind
  one "Notes and variants" toggle, opened by a marker or an address that
  points inside it; the Source note stays visible. Note markers no longer
  make pages scroll sideways on phones.
- Contrast: the muted and faint greys failed WCAG AA (faint 2.9:1 light,
  4.2:1 dark) and are recoloured; every text colour now passes 4.5:1 on the
  paper and the sunk panels.
- Editor's summaries are cut to three sentences, at most 75 words, the last
  naming Guicciardini's move (D516, amending D264; the acts, hedges and
  `però` rules stand). Final count: distinguishes 26, corrects the
  evidence 11, concedes 2, rejects as impertinent 0.
- Pair pages no longer say "put to David" or "SCOPE §3".
- Cold check: four separate reviewers (claude-opus-5-5) that had not seen
  the work. Three read the summaries, gists, moves and themes against the
  Italian and English (57 findings; 33 summaries revised, five moves
  changed); one read the built site as a first-time reader on desktop and
  phone, light and dark (10 findings). All are fixed or listed as open in
  `docs/pass5-progress.md`.

### Review pass 6: conversation view (claude-opus-5-5, 2026-12-06/07)

- Pass 5's two questions are ruled: "three lines" stands as three
  sentences of at most 75 words (D516 confirmed), and "rejects as
  impertinent" stays in the move list though unused.
- Audit: 76 of Guicciardini's 77 paragraphs were linked by the commentary
  to a paragraph of the chapter they answer; I.2 .05 was not, and gains a
  Cross-reference note. The links are many-to-many and do not follow
  Machiavelli's order.
- Each Guicciardini annotation file lists, in `answers:`, the Machiavelli
  paragraphs each paragraph answers, the chief one first (D517). A pairing
  is listed only where a note argues it; `scripts/validate` check 7 holds
  the list to the notes. The mapping is also in `site/data/edition.json`.
- Every pair has a side-by-side page (`pairs/<pair>-side.html`), linked
  from the pair page and described on the About page: the chapter and the
  reply each whole and in its own order, each reply paragraph naming and
  bringing into view the chapter paragraphs it answers, the chapter
  following the reader down the reply on a wide screen, tabs on a phone.
  The pages are not in the search index or the sitemap.
- Each row of the contents page links to the full page and, in a second
  small link, to the side-by-side page (David, 2026-12-07).
- Cold check: four separate reviewers (claude-opus-5-5). Three read the
  mapping against the Italian (40 findings: 22 listings removed, 13 added
  with new Cross-reference sentences, the chief paragraph moved on 20);
  one tested the pages (9 findings, all fixed). See
  `docs/pass6-progress.md`.

### Introduction: the 2026-11-29 critique (claude-opus-5-5)

- The introduction is cut and corrected in one pass against three readings
  (David's, a cold reviewer's, ChatGPT's): I.58, the two republics and
  "keeps 'concur'" restored; the title given in full once; the framing cut to
  two sentences; "unrevised" rests on the autograph, the I.10 dating on a
  certain earliest date plus an inference; the twenty planned chapters
  attributed to Palmarocchi. Still Claude's draft for David to rewrite.
- The About page now lists the twenty planned chapter numbers and takes the
  paragraph addresses, commentary kinds and cross-links from the
  introduction.
- `scripts/state` counts the introduction done only at `status: rewritten`.
- Draft 3 (2026-12-01): Guicciardini's I.58 argument given; the two earlier
  English translations named and the edition's difference stated; the letter
  cited; a further-reading heading held for checked items.

### Bibliography: first pass (claude-opus-5-5, 2026-12-01)

- `apparatus/bibliography.md` started: the printings used, the modern
  editions consulted, the two English translations, the dating source, and
  nine candidates for further reading. None is catalogue-checked yet.

### Secondary literature in the commentary: first pass (claude-opus-5-5, 2026-12-01)

- Six History notes (FG I.8, I.10, I.12, I.16; Machiavelli I.2, I.7) cite
  three *Dizionario Biografico degli Italiani* entries, read online and
  checked by a separate reader; three sentences corrected to what the
  entries say.
- The introduction's VERIFY and SOURCE NEEDED markers are resolved from the
  same Guicciardini entry: condemned to exile in March 1530 (not "declared a
  rebel"), elected to Spain by the Council of Eighty, and "on the Venetian
  model" dropped from the *Dialogo* sentence.

### Secondary literature in the commentary: second pass (claude-opus-5-5, 2026-12-04)

- Ten History notes now cite nine more entries from the *Dizionario
  Biografico* and the *Enciclopedia machiavelliana*, each read in full online
  and checked by a separate reader: Machiavelli I.7, I.8, I.11, I.29, I.47,
  II.10, II.24 (three notes) and FG I.8. The English Wikipedia citation in
  Machiavelli I.47 is replaced. One date was corrected to what the entry says:
  the Lucca war ended in 1432, not 1433 (Machiavelli I.8). Volume and pages
  were added for Kent 2009 (pp. 36–43) and Zaccaria 2018 (pp. 83–86).

### Secondary literature in the commentary: third pass (claude-opus-5-5, 2026-12-04)

- Twenty-two History notes in eleven pairs now cite 24 more entries, each
  read in full online and checked by a separate reader: FG I.2, I.30, II.12,
  II.24 and Machiavelli I.1, I.5, I.6, I.12, I.23, II.12, II.15, II.19,
  II.24. Most are *Enciclopedia machiavelliana* and *Dizionario Biografico*
  entries, with one *Enciclopedia dei Papi* and one *Enciclopedia Italiana*
  entry. Where an entry covers only part of a sentence, the note now says
  which part is the editor's.
- One date was corrected to what the entry says: the castle of Milan returned
  to the Sforza in 1513, not 1512–13 (Machiavelli II.24).
- The four Fournel and Zancarini entries are cited as 2014a–d, so the
  citation in Machiavelli I.29 is now 2014b.
- Every *Enciclopedia machiavelliana* row has its volume (vol. 1 A–H,
  vol. 2 I–Z). Pages are still to add.
- Entries that disagree with a note are recorded in the bibliography, and
  those notes are unchanged: Valori's death (Machiavelli I.7), Philip I's
  death (FG I.29), Guidobaldo's fortresses (FG II.24) and Venice's recovery
  after 1509 (Machiavelli I.6, FG II.19).

### Secondary literature in the commentary: seventh pass (claude-opus-5-5, 2026-12-05)

A close-out pass: no new reference entries.

- Claims marked as the editor's now cite the ancient locus that makes
  them, where one exists, read in the Greek or Latin (Perseus texts), in
  17 History notes in 16 files: Livy, Thucydides, Cicero (*In Catilinam* 1.3, 1.4),
  Sallust (*Catiline* 57, 59), Plutarch (*Aristides*, *Themistocles*,
  *Cimon*, *Timoleon*, *Marius*, *Agis*, *Cleomenes*, *Gaius Gracchus*),
  Appian (*Civil Wars* 1.7), Diodorus (15.81, 16.2, 16.36) and Pausanias
  (10.19). Converted BC dates say "conventionally dated". No claim
  changed. Where no locus was at hand (Sulla's 81, Rutilius' year, the
  Renaissance identifications), the marking stays.
- Machiavelli I.23 .04: Costanzi 1929a gives only "nel settembre" and
  "Flaminio"; the year, Gaius Flaminius and the Roman defeat on the Ticinus
  now cite Livy 21.15, 21.38, 21.46, 21.57, 21.63 and 22.2-6.
- DEC-013 point 5 gains an "Amended 2026-12-05" paragraph recording the
  BC-date ruling.
- The editor's ruling of 2026-12-05: entries read on treccani.it are cited
  as read, with URL and date accessed, and the print volume where a record
  gives it; no print page ranges, since no library catalogue indexes these
  articles. All 117 rows that said "pages to add" now give their URL, each
  checked against the entry's author, title and volume line. Eighteen
  *Enciclopedia Italiana* rows now give the volume from an SBN OPAC record.
- A separate reader (claude-opus-5-5) cold-checked every new locus, all
  117 URLs and the 18 volumes. All passed. On its report, 366 (FG I.6) and
  217 (Machiavelli I.23) now say "conventionally dated", and Cleomenes'
  cancellation of debts is cited as announced (Plutarch, *Cleomenes* 10).
- Open: seven rows have no volume from a record (Sparta in the
  *Enciclopedia Italiana*; the *Enciclopedia dei Papi*, *Enciclopedia
  dell'Arte Antica*, *Storia di Venezia* and *Storia della civiltà europea*
  entries; the *Dizionario di Storia*'s "Venezia"). SBN gives the 1929-37
  *Enciclopedia Italiana* imprint as Milano: Treves, Treccani, Tumminelli,
  where the rows say Rome: Istituto della Enciclopedia Italiana. Ruled 2026-12-05: use SBN's imprint where a record of the first printing gives it. Vol. 14 (1932) now reads Milan: Treves, Treccani, Tumminelli; SBN confirms Rome for 1934-35; nine 1929-32 rows are marked "imprint to check".

### Secondary literature in the commentary: sixth pass (claude-opus-5-5, 2026-12-05)

- The History notes whose only citation was classical were rebuilt as a
  list (101 notes; with Machiavelli III.19 .03, which had no citation at
  all) and audited under the DEC-013 ruling of 2026-12-05: a BC date that
  only converts the cited ancient author's own dating needs no modern
  source if it says "traditional" or "conventionally dated".
- Thirty-eight BC dates in 31 notes now say "conventionally dated" (one
  qualifier per sentence; later dates in the same Livian sequence follow
  it).
- Claims the cited ancient locus does not make are now sourced in 33
  notes from 39 new entries and 13 already in the bibliography, each read
  in full on treccani.it and checked by a separate reader
  (claude-opus-5-5). The reader passed 47 of 66 citations; the other 19
  claimed more than the entry says, and each is now narrowed to what the
  entry says, with the rest marked as the editor's. Most are *Dizionario di Storia* entries (2010l–ab,
  2011h–s), with signed *Enciclopedia Italiana* articles (Columba,
  Costanzi, De Sanctis, Grosso, Levi, Motzo, Nosei), one unsigned
  *Enciclopedia Italiana* article, Lazzarini in the *Enciclopedia
  machiavelliana* and Arrighi in the *Dizionario Biografico*. Where an
  entry covers only part of a sentence, the note says which part is the
  editor's; where nothing was found, the claim is marked as the editor's.
- Machiavelli I.49 .05: the Otto di Guardia now cite Lazzarini 2014
  ("Albizzi, Rinaldo degli"), which has them created in 1378 to oversee
  justice; the identification stays the editor's.
- FG I.10 .03: Livy 1.22 and 1.32 read in the Latin; both bear out the
  people's choice and the fathers' sanction for Tullus and Ancus. Livy
  does not choose every later king so (1.41.6, 1.49.3); ruled 2026-12-05,
  the note now gives Tullus and Ancus.
- Relabelled: Costanzi 1929 is now 1929a (Machiavelli I.23), De Sanctis
  1937 now 1937a (FG I.3, FG I.39, Machiavelli I.4).
- Conflicts recorded in the bibliography (see the rulings below): the
  ostracism of Themistocles (470 in the entry, "about 471" in FG I.7
  .01), Pisistratus' tyranny (560 against 561, Machiavelli I.2 .07), the
  Hortensian law (286 against 287, FG I.6 .01 and Machiavelli I.4 .04),
  Clitus' death (the winter of 328-27 against 328, Machiavelli I.58 .03).
- The editor's rulings of 2026-12-05 on the sixth pass: FG I.10 .03
  gives the people's choice with the senate's sanction to Tullus and
  Ancus only; the Hortensian law is 287 or 286 (FG I.6 .01, Machiavelli
  I.4 .04); Clitus died in 328 or 327 (Machiavelli I.58 .03); FG I.4 .02's
  unsourced plebeian families become the noble families of Alba taken
  into the patriciate under Tullus Hostilius (*Dizionario di Storia*
  2011s); nexum is glossed "whose exact nature is disputed" (FG I.6 .01);
  FG III.24 .01's unclear "against standard chronology" becomes "dates as
  in the standard chronology"; Pisistratus' 561 (Machiavelli I.2 .07) and
  Themistocles' "about 471" (FG I.7 .01) are kept; the II.13 ruling on
  Philip II's accession applies at I.26 .02; the 2010aa and 2010ab labels
  stand.
- Further reading: the Phillips 1977 imprint is settled as Toronto; the
  Manchester printing is the British issue of the same book.
- Found by the separate reader and left open: Machiavelli I.23 .04
  (fifth pass) dates the Alpine crossing to September 218 and names
  Gaius Flaminius, where Costanzi 1929a gives only "nel settembre" and
  "Flaminio".
- Not done: volume and page numbers from a library record. The SBN OPAC
  could not be reached from this session.

### Secondary literature in the commentary: fifth pass (claude-opus-5-5, 2026-12-05)

- Twenty-seven History notes in twenty-one pairs now cite 25 more
  entries (a 26th is recorded as consulted and not cited), each read in
  full online and checked by a separate reader (claude-opus-5-5): FG I.3,
  I.4, I.10, I.16, I.39, III.19 and Machiavelli I.1, I.4, I.6, I.10, I.23, I.28,
  I.29, I.30, I.49, I.58, II.proem, II.10, II.12, II.13, II.19, II.24, III.24.
  Most are signed *Enciclopedia Italiana* articles (De Sanctis, Levi,
  Momigliano, Costanzi, Arangio-Ruiz, Vitti) and *Dizionario di Storia*
  entries, with one *Enciclopedia dell'Arte Antica* article, Najemy's
  "Firenze" in the *Enciclopedia machiavelliana*, and a second Sodano
  chapter in the *Storia della civiltà europea*. Gamberini 2000 and Ruggiero
  2014 are cited for one more note each. Where an entry covers only part of
  a sentence, the note says which part is the editor's.
- The existing Sodano 2014 citation (Machiavelli II.19) is now Sodano 2014a.
- Ruled by the editor before the pass: a modern BC date that only converts
  the cited ancient author's own dating needs no modern source; the
  classical citation is enough when the note says "traditional" or
  "conventionally dated".
- Entries that disagree with a note are recorded in the bibliography.
  The editor's rulings of 2026-12-05: Numa was chosen by the senate, his
  successors by the people with the senate's sanction (FG I.10, now
  matching FG I.11); Philip II's accession stays at 359 (Machiavelli
  II.13) and Arausio at 105 (Machiavelli II.12); "Sulla and Marius fought
  the first civil war of 88-87" becomes the march of 88 and Marius'
  return with Cinna in 87 (Machiavelli III.24); "much of his legislation
  outlived him" is cut (FG I.10 .02).
- Not sourced: notes that report a textual
  fact or supply nothing (FG I.39 .01, III.19 .02; Machiavelli I.39 .02,
  I.40 .09 and others), and the Otto di Guardia (Machiavelli I.49 .05), for
  which no reference entry was found.
- Further reading: pre-checks added for Pocock 1975 and Phillips 1977.

### Secondary literature in the commentary: fourth pass (claude-opus-5-5, 2026-12-05)

- Nineteen History notes in nine pairs (I.1, I.2, I.6, I.7, I.29, I.49,
  II.12, II.19, II.24) now cite 19 more entries, each read in full online and
  checked by a separate reader. Most are
  *Dizionario Biografico* entries; the others come from the *Enciclopedia
  machiavelliana*, the *Enciclopedia Italiana*, the *Dizionario di Storia*,
  the *Storia di Venezia* and the *Storia della civiltà europea*.
- The editor's rulings on pass 3's contradictions: Valori was killed while
  being taken to the palace of the Priors (Tripodi 2020, with Montevecchi
  2014's version beside it), and "by kinsmen of the executed men" is withdrawn
  (Machiavelli I.7); Guidobaldo had the fortresses pulled down in December
  1502, as he left Urbino, not on his return (FG II.24); Philip I's death
  stays in September 1506, now cited (FG I.29); Venice's recovery by 1517 is
  now cited to Mallett 1996 (Machiavelli I.6, FG II.19); Francis I's crossing
  stays in August 1515, and the entry that puts it in September is recorded
  and not used (Machiavelli I.23).
- FG II.12: Paolo Orsini's action against Ladislaus is identified, on the
  editor's reading, as the battle of Roccasecca, 1411.
- The renumbered notes on unchanged pages (pairs 1.7 and 1.16 in pass 3) are
  traced to `find_end` in `scripts/build.py`. It placed word-list lemmas such
  as "riposare, riposano" from a set, whose order changed with
  `PYTHONHASHSEED`. When two words were the same length, a marker could land
  on either word, and the notes, which are sorted by marker position, swapped
  numbers. The ordering committed with pass 3 (1364e09) removes the cause.
  The earlier code swaps notes 48 and 49 on pair 1.16; the current code
  builds 1.7 and 1.16 the same as the committed pages under different seeds.

## 0.3 — 2026

Released as `v0.3.0`: 38 of 39 pairs published (76 of 78 units). III.24 is
not yet established.

### Published

- September 2026: I.1, I.2, I.3, I.4, I.12, I.14. Site launched on GitHub
  Pages, 2026-09-26.
- October 2026: I.5–I.11, I.16, I.23–I.26, I.28–I.30, I.32, I.39, I.40, I.47.
- November 2026: I.49, I.58, I.60, II.proem, II.10, II.12–II.15, II.19,
  II.24, III.17, III.19.

### Licensing and attribution (DEC-011, 2026-11-24)

- Component licensing: CC0 for the Italian text and research data, CC BY 4.0
  for the translation and editorial apparatus (where rights subsist), MIT for
  scripts.
- The English is credited as "AI-assisted translation edited by David
  McDougall"; the model used for each drafting and review step is recorded.
- Rights assessments moved from `LICENSE` to `RIGHTS_AND_SOURCES.md`.

### Licensing restructured (2026-11-25)

- Per-file licensing in `REUSE.toml`, checked in CI; licence texts in
  `LICENSES/`; `LICENSE` reduced to a summary (v0.4).
- "Apparatus data" renamed "research and provenance data", so that
  "apparatus" means only the CC BY editorial apparatus. No file changed
  licence by this.
- `SCOPE.md` is wholly CC0; §1 was CC BY.

### Rights

- 2026-11-25: the Canestrini usage question (`RIGHTS_AND_SOURCES.md` §6
  item 3) is closed: Google's download guidelines are requests, not a
  copyright or an accepted term; the witness extracts stay in the
  repository, with their watermark.

### Corrections

Made to the rights statements of `LICENSE` v0.3 (2026-09-21) when they moved
to `RIGHTS_AND_SOURCES.md`:

- Canestrini's death was given as 1891; the authority records give 1870. The
  conclusion (public domain by age) is unchanged.
- The Italian and US expiry dates for Palmarocchi's 1933 editorial
  contributions were stated as settled. They are now an assessment, with the
  question of which components are protected flagged.
- `LICENSE` stated that a faithful reproduction of a public-domain work
  "attracts no new copyright or related right" under Article 14 of Directive
  (EU) 2019/790. That was broader than the provision, and is withdrawn. The
  project does not rely on Article 14.

### Site

- 2026-11-25: 36 pages built before later pairs were added showed an
  out-of-date count of pairs published; all pages rebuilt. Building one pair
  now refreshes every page, and CI rejects a site that differs from a fresh
  build.
- 2026-11-25: pages link one shared stylesheet instead of carrying it inline
  (about a fifth smaller); the content-only duplicates of every page (Claude
  artifact input) are no longer published; `404.html`, `sitemap.xml` and
  `robots.txt` added.
- 2026-11-25: the translation decision log moved from `decisions.md` to
  `apparatus/decision-log.md`, so it no longer sits beside `decisions/` (the
  DEC records) under a near-identical name and a different licence. D-numbers
  are unchanged. References were updated everywhere except the historical
  records (`decisions/`, `PORT-NOTES.md`); the move does not redate any pair.
- 2026-11-25: CI also checks that every internal link and anchor on the site
  resolves (`scripts/checklinks`), and that the README's status line,
  citation and `CITATION.cff` agree with `SCOPE.md`.
- 2026-11-25: the whole published text is available as data, Italian and
  English aligned by paragraph: `data/edition.json` and `data/paragraphs.csv`,
  linked from the About page.
- 2026-11-25: `SCOPE.md` §5 (effort estimates and per-pair actuals) and §6
  (port manifest) moved to `docs/effort.md` and `docs/port-manifest.md`.
  They are logs, not doctrine; the section numbers stay, as pointers, so
  every "SCOPE §N" reference still resolves.
- 2026-11-25: every page carries a link-preview image (`og.png`), so shared
  links show the edition's title card rather than bare text.
- 2026-11-25: `SCOPE.md` §4's narrative was out of date (it said one pair was
  published and the witness scans were not held). It now states only current
  facts; the September history moved verbatim to `docs/history.md`.
- 2026-11-25: v1.0 defined (DEC-012): all 39 pairs, no open items, a logged
  sample read of eight randomly drawn pairs by the editor (replacing the
  three-month reread), an introduction, PDF and EPUB, and a Zenodo DOI. SCOPE
  §4 carries a checklist that `scripts/state` fills in from the files.
