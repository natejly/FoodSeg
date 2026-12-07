import math

import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
from foodscan.volume import CARVE_SHELL_MAX_MARGIN_MM, carve_shell_corrected_ml


def test_shell_correction():
    r = 3.0                                                     # cm ball, 113.1 mL, area 113.1 cm2
    v = 4 / 3 * math.pi * r ** 3
    out = carve_shell_corrected_ml(v, 2.0, 0.7)
    assert abs((v - out) - 0.07 * 4 * math.pi * r ** 2) < 1e-6   # 0.7 mm x sphere area
    assert carve_shell_corrected_ml(v, CARVE_SHELL_MAX_MARGIN_MM + 0.1, 0.7) == v   # outside the fitted margin range
    assert carve_shell_corrected_ml(0.5, 2.0, 0.7) >= 0.25       # never below half
    assert carve_shell_corrected_ml(v, 2.0, 0.0) == v
