# Pass marks of point 14 (ii) of the A11 reading, by program (`tools.realsession_a11_passmarks`)

Run folder: `rehearsal_ii`; A9 file: `support_items.csv`.  Tolerance of P5: 0.001 relative.

| mark | what | result | checked | detail |
|---|---|---|---|---|
| P1 | every stage ends without an error record for every cell | **PASS** | 13 | 13 result files read; missing 0; error records 0; COLLECT.json error_records 0 |
| P2 | the identity gate passes in every cell | **PASS** | 2 | 2 of 2 planned cells have a gate row; failing []; largest relative difference of the gate 0 |
| P3 | every scored item has the planned picked views and at least 3 usable meshes (else counted and explained) | **PASS** | 4 | 4 of 4 planned items; picked views ['12'] (planned 12); usable meshes ['12'] (at least 3); counted with a reason 0; unexplained [] |
| P4 | every arm has a value or a counted reason for every scored item | **PASS** | 4 | 4 scored rows; 90 arm values, 0 gaps with a counted reason; plates without a line ['P01']; failures [] |
| P5 | E1 to E4 and E1s to E4s equal A9's support_items.csv within 1e-3 relative | **PASS** | 48 | 48 comparisons over 4 items (A11 rows and A11 run records against A9's support_items.csv); largest relative difference 2.59e-09 (tolerance 0.001); failures [] |
| P6 | the audit receipts show no refused open (no sheet read by a task) | **PASS** | 6 | 6 receipts; refused opens 0; data files opened by kind {'SAM 3D meshes': 72, 'cell outputs': 23, 'environment (library files)': 6, 'mesh cache': 72, 'saved masks of the chain': 3822, 'scan depth maps': 2824, 'scan folder': 4, 'views': 72} |

**ALL MARKS PASS**
