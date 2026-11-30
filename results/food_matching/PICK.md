# Lookup pick on TUNE (written before any TEST score of the lookup arms)

Rule (PREREG s.3): maximise TUNE top-1 with VLM names among L1..L4; exclude an arm whose TUNE density APE median is worse than L0 by > 0.5 points or whose TUNE kcal/100 g APE median is worse by > 1 point (applied to both name conditions); ties go to the simpler arm.

TUNE (`lookup_tune.md`): VLM-name top-1 L0 22.7, L1 23.5, L2 23.5, L3 23.5, L4 23.5. L2, L3, L4 are excluded by the kcal rule with oracle names (+3.1, +2.5, +2.5 points of median kcal/100 g APE vs L0, top-1 up 2.3 points at oracle names, but the retrieved entry's kcal is worse because the idf scorer prefers a more specific entry than the dataset's code). Remaining: L1 (tie broken by simplicity). **Pick = L1** (bug fixes only).

L2 / L3 weights were fitted by coordinate descent on TUNE (head_in 1.5, x_head 1.0, nfs 0, raw 0, cooked 0 = the raw/cooked default prior was switched off by the fit, i.e. TUNE gives no support to it). Disclosure: during development the TEST split was printed for L0, L1 and L3 (default weights) and for the Nutrition5k ingredient benchmark's two halves once each, by mistake; no choice was changed afterwards (the pick above follows the rule on TUNE numbers alone, and L1 was already the simplest arm).
