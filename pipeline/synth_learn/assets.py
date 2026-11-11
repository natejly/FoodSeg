"""Mesh-asset splits for the learned per-item volume estimator (agent GEN).

Source of truth: cluster data/synth/splits_nv.json + assets_nv.jsonl (split_pool rule of synth/manifest.py,
`--split train|val|test|novel`), cross-checked against the gt.json asset ids of nvpilot_v3 and nvpilot_v4_test.
Only food meshes carry an asset id (source nv3d); soft pieces, toppings and leaves are procedural (asset_id None).
Containers / clutter are shared by every split and are not listed.

TRAIN_ASSETS / VAL_ASSETS are the pools new generation may draw from (`--split train` / `--split val`).
*_V3_USED are the subsets that actually occur in the v3 train (60) / val (8) scenes.
TEST_POOL_ASSETS is the 10-model `test` pool of v3 test (7 used) and v4 test (all 10): NEVER in training.
NOVEL_POOL_ASSETS are the meshes of the 5 held-out categories (v3 novel 4 used, v4 novel 7 used): NEVER in training.
"""
from __future__ import annotations

# 77 train pool (v3 train scenes use 60 of them, see TRAIN_ASSETS_V3_USED)
TRAIN_ASSETS = frozenset({
    "nv3d_id-1-salad-chicken-strip-7g_textured",
    "nv3d_id-10-nature-valley-granola-bar-18g_textured",
    "nv3d_id-100-steak-153g_poly",
    "nv3d_id-101-steak-piece-28g_poly",
    "nv3d_id-102-steak-piece-13g_poly",
    "nv3d_id-104-chocolate-granola-bar-35g_poly",
    "nv3d_id-105-stack-of-tofu-4pc-96g_poly",
    "nv3d_id-15-salad-beef-strip-9g_textured",
    "nv3d_id-17-salad-beef-strip-12g_textured",
    "nv3d_id-18-salad-beef-strip-13g_textured",
    "nv3d_id-2-salad-chicken-strip-9g_textured",
    "nv3d_id-20-cucumber-piece-46g_textured",
    "nv3d_id-21-chicken-wing-27g_textured",
    "nv3d_id-23-captain-crunch-granola-bar-27g_textured",
    "nv3d_id-24-near-whole-chicken-680g_textured",
    "nv3d_id-25-chicken-breast-128g_textured",
    "nv3d_id-26-chicken-leg-133g_textured",
    "nv3d_id-27-chicken-leg-77g_textured",
    "nv3d_id-28-chicken-breast-97g_textured",
    "nv3d_id-3-salad-chicken-strip-10g_textured",
    "nv3d_id-31-meatloaf-161g_textured",
    "nv3d_id-32-meatloaf-86g_textured",
    "nv3d_id-33-asian-pear-217g_textured",
    "nv3d_id-35-red-yellow-apple-84g_textured",
    "nv3d_id-38-costco-shrimp-sushi-roll-1-31g_poly",
    "nv3d_id-40-costco-shrimp-sushi-roll-2-35g_poly",
    "nv3d_id-42-costco-california-sushi-roll-2-27g_poly",
    "nv3d_id-43-costco-california-sushi-roll-3-28g_poly",
    "nv3d_id-44-costco-california-sushi-roll-4-27g_poly",
    "nv3d_id-45-costco-california-sushi-roll-5-24g_poly",
    "nv3d_id-46-costco-salad-sushi-roll-3-29g_poly",
    "nv3d_id-47-costco-salad-sushi-roll-4-30g_poly",
    "nv3d_id-48-costco-salad-sushi-roll-5-31g_poly",
    "nv3d_id-49-costco-shrimp-sushi-roll-3-33g_poly",
    "nv3d_id-5-salad-chicken-strip-15g_textured",
    "nv3d_id-50-costco-salad-sushi-roll-6-31g_poly",
    "nv3d_id-51-costco-shrimp-sushi-roll-4-28g_poly",
    "nv3d_id-53-meatloaf-345g_poly",
    "nv3d_id-54-meatloaf-171g_poly",
    "nv3d_id-55-hamburger-695g_poly",
    "nv3d_id-57-plain-toast-43g_poly",
    "nv3d_id-58-toast-with-strawberry-jam-66g_poly",
    "nv3d_id-59-rib-98g_poly",
    "nv3d_id-6-salad-chicken-strip-18g_textured",
    "nv3d_id-60-rib-101g_poly",
    "nv3d_id-61-rib-88g_poly",
    "nv3d_id-62-lasagna-390g_poly",
    "nv3d_id-63-meatball-37g_poly",
    "nv3d_id-64-shrimp-salad-roll-131g_poly",
    "nv3d_id-65-shrimp-salad-roll-136g_poly",
    "nv3d_id-68-chicken-leg-36g_poly",
    "nv3d_id-7-salad-chicken-strip-31g_textured",
    "nv3d_id-70-chicken-leg-31g_poly",
    "nv3d_id-71-chicken-leg-40g_poly",
    "nv3d_id-72-chicken-leg-32g_poly",
    "nv3d_id-73-chicken-leg-25g_poly",
    "nv3d_id-74-crispy-pork-rib-36g_poly",
    "nv3d_id-75-crispy-pork-rib-27g_poly",
    "nv3d_id-77-crispy-pork-rib-24g_poly",
    "nv3d_id-78-crispy-pork-rib-29g_poly",
    "nv3d_id-79-crispy-pork-rib-25g_poly",
    "nv3d_id-8-nature-valley-granola-bar-1g_textured",
    "nv3d_id-80-crispy-pork-rib-21g_poly",
    "nv3d_id-81-crispy-pork-rib-23g_poly",
    "nv3d_id-86-lamb-shank-226g_poly",
    "nv3d_id-87-veal-kebab-piece-23g_poly",
    "nv3d_id-88-chicken-wing-34g_poly",
    "nv3d_id-89-chicken-wing-33g_poly",
    "nv3d_id-9-nature-valley-granola-bar-13g_textured",
    "nv3d_id-92-chicken-wing-34g_poly",
    "nv3d_id-93-chicken-wing-22g_poly",
    "nv3d_id-94-chicken-wing-27g_poly",
    "nv3d_id-95-chicken-wing-26g_poly",
    "nv3d_id-96-corn-81g_poly",
    "nv3d_id-97-french-fry-6g_poly",
    "nv3d_id-98-lobster-75g_poly",
    "nv3d_id-99-corn-60g_poly",
})

# 60 assets present in the 240 v3 train scenes
TRAIN_ASSETS_V3_USED = frozenset({
    "nv3d_id-100-steak-153g_poly",
    "nv3d_id-101-steak-piece-28g_poly",
    "nv3d_id-102-steak-piece-13g_poly",
    "nv3d_id-104-chocolate-granola-bar-35g_poly",
    "nv3d_id-105-stack-of-tofu-4pc-96g_poly",
    "nv3d_id-18-salad-beef-strip-13g_textured",
    "nv3d_id-2-salad-chicken-strip-9g_textured",
    "nv3d_id-20-cucumber-piece-46g_textured",
    "nv3d_id-21-chicken-wing-27g_textured",
    "nv3d_id-24-near-whole-chicken-680g_textured",
    "nv3d_id-26-chicken-leg-133g_textured",
    "nv3d_id-27-chicken-leg-77g_textured",
    "nv3d_id-3-salad-chicken-strip-10g_textured",
    "nv3d_id-31-meatloaf-161g_textured",
    "nv3d_id-32-meatloaf-86g_textured",
    "nv3d_id-33-asian-pear-217g_textured",
    "nv3d_id-35-red-yellow-apple-84g_textured",
    "nv3d_id-38-costco-shrimp-sushi-roll-1-31g_poly",
    "nv3d_id-40-costco-shrimp-sushi-roll-2-35g_poly",
    "nv3d_id-42-costco-california-sushi-roll-2-27g_poly",
    "nv3d_id-43-costco-california-sushi-roll-3-28g_poly",
    "nv3d_id-44-costco-california-sushi-roll-4-27g_poly",
    "nv3d_id-45-costco-california-sushi-roll-5-24g_poly",
    "nv3d_id-46-costco-salad-sushi-roll-3-29g_poly",
    "nv3d_id-47-costco-salad-sushi-roll-4-30g_poly",
    "nv3d_id-48-costco-salad-sushi-roll-5-31g_poly",
    "nv3d_id-49-costco-shrimp-sushi-roll-3-33g_poly",
    "nv3d_id-50-costco-salad-sushi-roll-6-31g_poly",
    "nv3d_id-51-costco-shrimp-sushi-roll-4-28g_poly",
    "nv3d_id-53-meatloaf-345g_poly",
    "nv3d_id-54-meatloaf-171g_poly",
    "nv3d_id-55-hamburger-695g_poly",
    "nv3d_id-57-plain-toast-43g_poly",
    "nv3d_id-58-toast-with-strawberry-jam-66g_poly",
    "nv3d_id-59-rib-98g_poly",
    "nv3d_id-6-salad-chicken-strip-18g_textured",
    "nv3d_id-60-rib-101g_poly",
    "nv3d_id-61-rib-88g_poly",
    "nv3d_id-62-lasagna-390g_poly",
    "nv3d_id-63-meatball-37g_poly",
    "nv3d_id-64-shrimp-salad-roll-131g_poly",
    "nv3d_id-70-chicken-leg-31g_poly",
    "nv3d_id-72-chicken-leg-32g_poly",
    "nv3d_id-73-chicken-leg-25g_poly",
    "nv3d_id-74-crispy-pork-rib-36g_poly",
    "nv3d_id-75-crispy-pork-rib-27g_poly",
    "nv3d_id-77-crispy-pork-rib-24g_poly",
    "nv3d_id-78-crispy-pork-rib-29g_poly",
    "nv3d_id-79-crispy-pork-rib-25g_poly",
    "nv3d_id-80-crispy-pork-rib-21g_poly",
    "nv3d_id-86-lamb-shank-226g_poly",
    "nv3d_id-88-chicken-wing-34g_poly",
    "nv3d_id-89-chicken-wing-33g_poly",
    "nv3d_id-9-nature-valley-granola-bar-13g_textured",
    "nv3d_id-92-chicken-wing-34g_poly",
    "nv3d_id-93-chicken-wing-22g_poly",
    "nv3d_id-94-chicken-wing-27g_poly",
    "nv3d_id-95-chicken-wing-26g_poly",
    "nv3d_id-96-corn-81g_poly",
    "nv3d_id-99-corn-60g_poly",
})

# 10 val pool (v3 val scenes use 8)
VAL_ASSETS = frozenset({
    "nv3d_id-103-steak-piece-14g_poly",
    "nv3d_id-19-cucumber-piece-10g_textured",
    "nv3d_id-22-half-bread-loaf-51g_textured",
    "nv3d_id-30-meatloaf-338g_textured",
    "nv3d_id-4-salad-chicken-strip-12g_textured",
    "nv3d_id-41-costco-salad-sushi-roll-2-28g_poly",
    "nv3d_id-56-chicken-sandwich-456g_poly",
    "nv3d_id-76-crispy-pork-rib-27g_poly",
    "nv3d_id-90-chicken-wing-33g_poly",
    "nv3d_id-91-chicken-wing-33g_poly",
})

# 8 assets present in the 30 v3 val scenes
VAL_ASSETS_V3_USED = frozenset({
    "nv3d_id-19-cucumber-piece-10g_textured",
    "nv3d_id-22-half-bread-loaf-51g_textured",
    "nv3d_id-30-meatloaf-338g_textured",
    "nv3d_id-41-costco-salad-sushi-roll-2-28g_poly",
    "nv3d_id-56-chicken-sandwich-456g_poly",
    "nv3d_id-76-crispy-pork-rib-27g_poly",
    "nv3d_id-90-chicken-wing-33g_poly",
    "nv3d_id-91-chicken-wing-33g_poly",
})

# 10 test pool: v3 test uses 7, v4 test uses all 10
TEST_POOL_ASSETS = frozenset({
    "nv3d_id-11-red-apple-145g_textured",
    "nv3d_id-12-carrot-9g_textured",
    "nv3d_id-13-salad-beef-strip-1g_textured",
    "nv3d_id-14-salad-beef-strip-7g_textured",
    "nv3d_id-16-salad-beef-strip-10g_textured",
    "nv3d_id-29-meatloaf-678g_textured",
    "nv3d_id-34-costco-egg-54g_textured",
    "nv3d_id-39-costco-california-sushi-roll-1-27g_poly",
    "nv3d_id-67-half-minced-shrimp-36g_poly",
    "nv3d_id-69-chicken-leg-30g_poly",
})

# 7 assets in v3 test scenes
TEST_V3_USED = frozenset({
    "nv3d_id-12-carrot-9g_textured",
    "nv3d_id-13-salad-beef-strip-1g_textured",
    "nv3d_id-16-salad-beef-strip-10g_textured",
    "nv3d_id-29-meatloaf-678g_textured",
    "nv3d_id-34-costco-egg-54g_textured",
    "nv3d_id-39-costco-california-sushi-roll-1-27g_poly",
    "nv3d_id-67-half-minced-shrimp-36g_poly",
})

# 8 meshes of the 5 held-out novel categories
NOVEL_POOL_ASSETS = frozenset({
    "nv3d_id-36-costco-salad-sushi-roll-1-30g_poly",
    "nv3d_id-37-costco-cucumber-sushi-roll-1-16g_poly",
    "nv3d_id-52-costco-tuna-rice-ball-37g_poly",
    "nv3d_id-66-half-shrimp-salad-roll-69g_poly",
    "nv3d_id-82-pork-feet-49g_poly",
    "nv3d_id-83-pork-feet-92g_poly",
    "nv3d_id-84-pork-feet-180g_poly",
    "nv3d_id-85-pork-feet-116g_poly",
})

NOVEL_CATEGORIES = frozenset(['costco-cucumber-sushi-roll-1', 'costco-salad-sushi-roll-1', 'costco-tuna-rice-ball', 'half-shrimp-salad-roll', 'pork-feet'])


def assert_disjoint() -> None:
    """Raise if any pool overlaps another, or a *_USED subset leaves its pool."""
    pools = {"train": TRAIN_ASSETS, "val": VAL_ASSETS, "test": TEST_POOL_ASSETS, "novel": NOVEL_POOL_ASSETS}
    names = list(pools)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            both = pools[a] & pools[b]
            if both:
                raise AssertionError(f"asset pools {a} and {b} overlap: {sorted(both)}")
    for sub, sup in ((TRAIN_ASSETS_V3_USED, TRAIN_ASSETS), (VAL_ASSETS_V3_USED, VAL_ASSETS), (TEST_V3_USED, TEST_POOL_ASSETS)):
        if not sub <= sup:
            raise AssertionError(f"used subset outside pool: {sorted(sub - sup)}")


assert_disjoint()

if __name__ == "__main__":
    print(len(TRAIN_ASSETS), len(TRAIN_ASSETS_V3_USED), len(VAL_ASSETS), len(VAL_ASSETS_V3_USED),
          len(TEST_POOL_ASSETS), len(NOVEL_POOL_ASSETS), "disjoint ok")
