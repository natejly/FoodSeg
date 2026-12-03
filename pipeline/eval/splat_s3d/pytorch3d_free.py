"""Tiny numpy equivalents of pytorch3d bits used in analyze.py."""
import numpy as np

# camera_to_pytorch3d_camera() rotation applied to row vectors (OpenCV x right,y down,z fwd -> PyTorch3D x left,y up,z fwd)
CV2P3D = np.diag([-1.0, -1.0, 1.0])


def quat_to_R(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
