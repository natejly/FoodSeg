## H1 diagnostics vs GT point labels: /tmp/heat/single (25 scenes)

| metric | scene mean | point-weighted | n scenes |
|---|---|---|---|
| acc_all_p | 0.896 | 0.891 | 25 |
| acc_food_p | 0.571 | 0.557 | 25 |
| acc_food_names_only_p | 0.658 | 0.644 | 25 |
| acc_food_raw | 0.571 | 0.557 | 25 |
| acc_food_names_only_raw | 0.658 | 0.644 | 25 |
| acc_food_rescale | 0.685 | 0.671 | 25 |
| acc_food_names_only_rescale | 0.772 | 0.758 | 25 |
| acc_food_h0 | 0.511 | 0.477 | 25 |
| acc_bg_p | 0.980 | 0.989 | 25 |
| acc_bg_h0 | 0.981 | 0.990 | 25 |
| acc_band_p | 0.538 | 0.530 | 20 |
| acc_interior_p | 0.663 | 0.648 | 25 |
| acc_band_h0 | 0.388 | 0.369 | 20 |
| acc_interior_h0 | 0.516 | 0.482 | 25 |
| nll_p | 0.374 | 0.396 | 25 |
| brier_p | 0.166 | 0.173 | 25 |
| brier_raw | 0.280 | 0.295 | 25 |

Per-(scene, name) AUC of the name's evidence for 'GT point is this food' vs 'GT point is another food' (67 names): raw a_k mean 0.781 (median 0.817); cross-name normalised p_k mean 0.885 (median 0.924); names with AUC_p >= 0.9: 61 %, < 0.7: 7 %.

Boundary band (labelled food points within 6 mm of another food's points, 12360 points in 20 scenes): 45.5 % of band points take another name (names-only argmax).

Entropy calibration on GT food points (names-only argmax correct vs per-point entropy tercile; every 7th point):

| entropy (nats) | top-1 accuracy | n |
|---|---|---|
| 0.19-0.58 | 74.9 % | 11851 |
| 0.58-0.92 | 75.8 % | 11850 |
| 0.92-1.70 | 42.6 % | 11851 |

Spearman(entropy, correct) = -0.291


H1 ablations (point-weighted over all labelled points of all scenes):

| posterior variant | names-only top-1 on GT food points % | top-1 over names + background, all labelled points % | NLL (nats / point) |
|---|---|---|---|
| default (beta 1, eps .02, c_t .3) | 64.4 | 90.4 | 0.348 |
| per-name rescale | 75.8 | 92.5 | 0.337 |
| no generic-food evidence (c_t term off) | 64.4 | 76.9 | 0.562 |
| no background evidence (b = 0) | 64.4 | 12.2 | 1.299 |
| beta 0.5 | 64.4 | 90.4 | 0.557 |
| beta 2 | 64.4 | 90.4 | 0.425 |
| beta 3 + rescale | 75.8 | 92.5 | 0.544 |
| beta 5 + rescale | 75.8 | 92.5 | 0.776 |
| rescale + explain-away (POST-HOC) | 79.7 | 93.1 | 0.316 |