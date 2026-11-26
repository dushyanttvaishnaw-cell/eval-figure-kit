"""Color accessibility math: WCAG contrast and color-blind simulation.

CVD simulation uses the Machado, Oliveira & Fernandes (2009) matrices at full
severity, applied in linear RGB. Distances are CIE76 Delta E in CIELAB (D65).
"""
import itertools

import numpy as np

CVD_MATRICES = {
    "protanopia": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deuteranopia": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritanopia": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}


def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Expected a 6-digit hex color, got #{h}")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0


def to_linear(rgb):
    rgb = np.asarray(rgb, dtype=float)
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def relative_luminance(hex_color):
    r, g, b = to_linear(hex_to_rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    la, lb = sorted([relative_luminance(a), relative_luminance(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _linear_to_lab(lin):
    lin = np.clip(lin, 0, 1)
    xyz = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]) @ lin
    xyz = xyz / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def simulate(hex_color, condition=None):
    lin = to_linear(hex_to_rgb(hex_color))
    if condition:
        lin = np.array(CVD_MATRICES[condition]) @ lin
    return lin


def delta_e(a, b, condition=None):
    return float(np.linalg.norm(_linear_to_lab(simulate(a, condition)) - _linear_to_lab(simulate(b, condition))))


def min_pairwise_delta_e(colors):
    """Smallest color distance between any two colors, under normal vision and each CVD type.

    Returns (value, condition, pair) for the worst case.
    """
    worst = (float("inf"), None, None)
    for cond in [None, *CVD_MATRICES]:
        for a, b in itertools.combinations(colors, 2):
            d = delta_e(a, b, cond)
            if d < worst[0]:
                worst = (d, cond or "normal vision", (a, b))
    return worst


def best_text_color(fill, dark="#1F2330", light="#FFFFFF"):
    """Pick whichever text color reads better on a given fill (used for heatmap labels)."""
    return dark if contrast_ratio(fill, dark) >= contrast_ratio(fill, light) else light
