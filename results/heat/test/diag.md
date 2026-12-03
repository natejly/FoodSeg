## H1 diagnostics vs GT point labels: /tmp/heat/test/field (29 scenes)

| metric | scene mean | point-weighted | n scenes |
|---|---|---|---|
| acc_all_p | 0.906 | 0.900 | 29 |
| acc_food_p | 0.530 | 0.554 | 29 |
| acc_food_names_only_p | 0.642 | 0.637 | 29 |
| acc_food_raw | 0.530 | 0.554 | 29 |
| acc_food_names_only_raw | 0.642 | 0.637 | 29 |
| acc_food_rescale | 0.583 | 0.613 | 29 |
| acc_food_names_only_rescale | 0.694 | 0.693 | 29 |
| acc_food_h0 | 0.440 | 0.463 | 29 |
| acc_bg_p | 0.992 | 0.994 | 29 |
| acc_bg_h0 | 0.992 | 0.994 | 29 |
| acc_band_p | 0.490 | 0.498 | 26 |
| acc_interior_p | 0.639 | 0.643 | 28 |
| acc_band_h0 | 0.329 | 0.322 | 26 |
| acc_interior_h0 | 0.464 | 0.473 | 28 |
| nll_p | 0.372 | 0.387 | 29 |
| brier_p | 0.157 | 0.165 | 29 |
| brier_raw | 0.301 | 0.303 | 29 |

Per-(scene, name) AUC of the name's evidence for 'GT point is this food' vs 'GT point is another food' (83 names): raw a_k mean 0.742 (median 0.783); cross-name normalised p_k mean 0.847 (median 0.884); names with AUC_p >= 0.9: 46 %, < 0.7: 11 %.

Boundary band (labelled food points within 6 mm of another food's points, 19332 points in 26 scenes): 50.2 % of band points take another name (names-only argmax).

Entropy calibration on GT food points (names-only argmax correct vs per-point entropy tercile; every 7th point):

| entropy (nats) | top-1 accuracy | n |
|---|---|---|
| 0.10-0.61 | 72.0 % | 14627 |
| 0.61-0.97 | 61.8 % | 14626 |
| 0.97-1.73 | 57.7 % | 14627 |

Spearman(entropy, correct) = -0.152


H1 ablations (point-weighted over all labelled points of all scenes):

| posterior variant | names-only top-1 on GT food points % | top-1 over names + background, all labelled points % | NLL (nats / point) |
|---|---|---|---|
| default (beta 1, eps .02, c_t .3) | 63.7 | 91.6 | 0.339 |
| per-name rescale | 69.3 | 92.6 | 0.329 |
| no generic-food evidence (c_t term off) | 63.7 | 76.4 | 0.602 |
| no background evidence (b = 0) | 63.7 | 11.1 | 1.327 |
| beta 0.5 | 63.7 | 91.6 | 0.568 |
| beta 2 | 63.7 | 91.6 | 0.397 |
| beta 3 + rescale | 69.3 | 92.6 | 0.514 |
| beta 5 + rescale | 69.3 | 92.6 | 0.709 |
| rescale + explain-away (POST-HOC) | 72.1 | 93.1 | 0.316 |