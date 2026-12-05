# Seventh pass (close-out): progress note

Resume from here. Prompt: the revised seventh-pass prompt of 2026-12-05.
Started 2026-12-05 from 4c7d5b4 (tree clean). Model: claude-opus-5-5.

## Tasks

- [x] 3. DEC-013 "Amended 2026-12-05" paragraph (BC-date ruling).
- [x] 2. Machiavelli I.23 .04: year, Flaminius and the Ticinus defeat now cite Livy 21.15, 21.38, 21.46, 21.57, 21.63, 22.2-6 (read in the Latin, Perseus lat2). Cold check owed (task 5).
- [x] 1. Classical loci for the editor's residue. Inventory: `Claude outputs/pass7-editors-residue.txt` (122 marked phrases in History notes). Done files listed below.
- [x] 4a. Ruled by David 2026-12-05: cite the treccani.it entry with URL and
      read date; print volume where a record gives it; no print pages. All 117
      rows now carry their URL (list: `Claude outputs/pass7-treccani-slugs.txt`),
      each checked against the entry's author, title and volume line.
- [ ] 4b. Print volume for the 25 rows still marked "print volume not yet taken
      from a library record" (19 Enciclopedia Italiana, plus Enciclopedia dei
      Papi, Arte Antica, Storia di Venezia, Storia della civiltà europea x2,
      Dizionario di Storia "Venezia"). SBN volume records carry letter ranges,
      e.g. "14: Eno-Feo" (Milano: Treves, Treccani, Tumminelli, 1932).
- [x] 5. Cold check by a separate subagent (claude-opus-5-5): all loci, 117 URLs and 18 volumes passed; three fixes applied (366 and 217 marked, Cleomenes' debts as announced).
- [x] CHANGELOG entry, full rebuild, validate / state --check / checklinks pass.

Pass complete except the 7 volume-less rows listed below (left open for the editor's catalogue check).

## Rows done (task 4)

URLs: all 117. Volumes from SBN records: 18 Enciclopedia Italiana rows (set record IT\ICCU\CFI\0263639 lists vols 1-29 with letter ranges; vols XXXIII-XXXV from CSA 1950 reprint records). Still without a volume from a record (7): Sparta (EI 1936, vol. 32: no SBN record found by keyword), Enciclopedia dei Papi (Adriano I), Enciclopedia dell'Arte Antica (Antonino Pio), Storia di Venezia (Mallett), Storia della civiltà europea x2 (Sodano), Dizionario di Storia "Venezia".

For the editor: SBN gives the 1929-37 imprint as Milano: Treves, Treccani, Tumminelli, where the rows say Rome: Istituto della Enciclopedia Italiana.

## Files done (task 1)

NM-DISC.1.23 (via task 2); FG-CONS.1.5 (Maelius, Manlius: Livy 4.13-14, 6.11, 6.16); NM-DISC.1.5 (Sextius, 342: Livy 7.1, 7.42); FG-CONS.1.7 line 15 (Alcibiades: Thuc. 6.53, 6.61, 6.91, 6.93; Themistocles condemnation: Thuc. 1.138). Batch 3: FG-CONS.1.5 (Nasica: Cicero Cat. 1.3; Antonius: Sallust Cat. 57, 59); FG-CONS.1.7 line 23 (Opimius: Cicero Cat. 1.4, Plutarch C. Gracch. 14, 16-17); NM-DISC.1.11 (Livy 7.10); NM-DISC.1.4 (Livy 2.28, 2.32-33, 3.50-52); FG-CONS.1.16 (Livy 2.33); FG-CONS.1.6 (Appian BC 1.7; Livy 7.1).

Batch 4: NM-DISC.1.28 (Plutarch Arist. 7, Them. 22, Cim. 17); 1.9 (Plutarch Agis 19, 21; Cleom. 8, 10, 11); 1.16 (Diodorus 15.81, 16.36); 1.10 (Plutarch Tim. 37); 2.12 (Plutarch Mar. 25); 2.13 (Diodorus 16.2); 2.19 (Livy 23.18); 2.10 (Pausanias 10.19).

Left as the editor's, no locus in the Perseus texts at hand or the claim is a gloss: FG-CONS.1.10 (Sulla 81), 1.29 (Rutilius: Livy Per. 70 not in Perseus), 1.60 (146); NM-DISC.1.10 (Scipio's motive; Dion "drove out"; Dionysius reckoning), 1.2 (403, 322), 1.29 (Caesar, 50: Caesar BC 1.2 has the senate's decree in January 49, so the note's 50 is a possible ruling), 1.60 (Pompey's legal age), 1.9 (reign dates, 227), 2.10 (280), 2.12 (Agathocles 310: Diodorus 20 not in Perseus; Noreia), 2.13 (Agathocles' birth: Diodorus 19 not in Perseus). Renaissance items have no classical locus and stay.

Note: build.py <pair> takes about 30 s each on the Mac; run builds and checks in separate calls.
