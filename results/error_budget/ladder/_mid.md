

# 15 worst items at default (signed %; a/b/c0/d26 = the same item under that oracle; sheets: `sheets/<bench>_{1,2,3}.png`, rows in table order, panels = side view GT grey vs fused cloud red with table (black) / fitted plane (blue), y=0 slice grey both / blue GT only / red carve only, top view)

Reading: every MF3D and NV-clean item with a large POSITIVE error has default ~ d26 (the hull itself is that wrong: hidden volume). Every large NEGATIVE NV-clean error is a small/thin item (<= 17 mL) whose c0 (shell 0) error is within a few %: the constant 0.7 mm shell correction removes up to 38-50 % of a 1-17 mL item. Plane offset is never the cause (|off| <= 0.03 mm).

Count by cause: MF3D held-out 15/15 hidden volume (undercut/underside/overhang). NV clean: 8 hidden volume (lobster, lasagna, rib, steak, pork-feet, whole chicken, chicken strip 15g, chicken leg), 7 shell over-subtraction on tiny/thin items (beef strip 1g, french fry, granola bar, carrot, two steak pieces, chicken strip 18g). NV drifted: 14/15 pose drift (the GT-pose run b brings them to -20..+11 %), 1 (lobster) hidden volume + drift.

NV-3D drifted attribution, whole set: pose drift -9.06 pp [-13.57, -5.66]; sigma 2.8 vs 2.0: +0.44 pp [-0.10, +0.71] (GT-pose paired runs b vs clean default). The drift also inflates sigma_hat (median 5.7 mm vs 2.0) and the plane-fit offset (median -0.5 mm, p10/p90 -5.0/+6.9 mm), so the default drifted run carves with a 5.7 mm margin (above the 4.5 mm shell cap, so no shell correction) against displaced silhouettes.

