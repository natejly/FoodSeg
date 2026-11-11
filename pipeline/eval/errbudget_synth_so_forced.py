"""eval.sam3d_synth_stack_oracle `run`, with the auto-carve gate's noise window opened ((0, inf) instead of (0.3 mm, 12 mm)) so scans with noise-free depth
(sigma_hat < 0.3 mm) are carved (margin = max(1 mm, sigma_hat) = 1 mm) instead of silently falling back to plane closing. Diagnosis only.

    python -m eval.errbudget_synth_so_forced run ROOT SYNTH OUT --shard k n
"""
import foodscan.volume as V

_orig = V.auto_carve


def _open_gate(views, sigma, centre, plane, **kw):
    kw["sigma_range"] = (0.0, float("inf"))
    return _orig(views, sigma, centre, plane, **kw)


V.auto_carve = _open_gate

from eval.sam3d_synth_stack_oracle import main  # noqa: E402

if __name__ == "__main__":
    main()
