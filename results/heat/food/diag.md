## H1 diagnostics vs GT point labels: /tmp/heat/food (40 scenes)

| metric | scene mean | point-weighted | n scenes |
|---|---|---|---|
| acc_all_p | 0.909 | 0.903 | 40 |
| acc_food_p | 0.612 | 0.605 | 40 |
| acc_food_names_only_p | 0.689 | 0.685 | 40 |
| acc_food_raw | 0.612 | 0.605 | 40 |
| acc_food_names_only_raw | 0.689 | 0.685 | 40 |
| acc_food_rescale | 0.696 | 0.688 | 40 |
| acc_food_names_only_rescale | 0.773 | 0.767 | 40 |
| acc_food_h0 | 0.584 | 0.558 | 40 |
| acc_bg_p | 0.982 | 0.990 | 40 |
| acc_bg_h0 | 0.984 | 0.990 | 40 |
| acc_band_p | 0.547 | 0.543 | 31 |
| acc_interior_p | 0.688 | 0.684 | 39 |
| acc_band_h0 | 0.407 | 0.369 | 31 |
| acc_interior_h0 | 0.586 | 0.560 | 39 |
| nll_p | 0.346 | 0.369 | 40 |
| brier_p | 0.151 | 0.160 | 40 |
| brier_raw | 0.271 | 0.281 | 40 |

Per-(scene, name) AUC of the name's evidence for 'GT point is this food' vs 'GT point is another food' (103 names): raw a_k mean 0.793 (median 0.825); cross-name normalised p_k mean 0.902 (median 0.939); names with AUC_p >= 0.9: 71 %, < 0.7: 6 %.

Boundary band (labelled food points within 6 mm of another food's points, 19328 points in 31 scenes): 46.0 % of band points take another name (names-only argmax).

Entropy calibration on GT food points (names-only argmax correct vs per-point entropy tercile; every 7th point):

| entropy (nats) | top-1 accuracy | n |
|---|---|---|
| 0.13-0.61 | 77.6 % | 19789 |
| 0.61-0.91 | 75.7 % | 19310 |
| 0.91-1.70 | 51.7 % | 19273 |

Spearman(entropy, correct) = -0.250


H1 ablations (point-weighted over all labelled points of all scenes):

| posterior variant | names-only top-1 on GT food points % | top-1 over names + background, all labelled points % | NLL (nats / point) |
|---|---|---|---|
| default (beta 1, eps .02, c_t .3) | 68.5 | 91.5 | 0.328 |
| per-name rescale | 76.7 | 92.9 | 0.321 |
| no generic-food evidence (c_t term off) | 68.5 | 79.8 | 0.522 |
| no background evidence (b = 0) | 68.5 | 12.8 | 1.271 |
| beta 0.5 | 68.5 | 91.5 | 0.538 |
| beta 2 | 68.5 | 91.5 | 0.392 |
| beta 3 + rescale | 76.7 | 92.9 | 0.520 |
| beta 5 + rescale | 76.7 | 92.9 | 0.754 |
| rescale + explain-away (POST-HOC) | 82.4 | 94.0 | 0.296 |