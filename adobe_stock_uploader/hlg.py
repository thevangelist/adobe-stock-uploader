"""HLG (BT.2020) to Rec.709 SDR 3D LUT for HDR footage from phones and drones."""
import numpy as np

N = 65
A, B, C = 0.17883277, 0.28466892, 0.55991073
BT2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])


def hlg_inverse_oetf(e):
    return np.where(e <= 0.5, e**2 / 3, (np.exp((e - C) / A) + B) / 12)


def build(exposure=1.2, saturation=1.05, shoulder=0.8):
    g = np.linspace(0, 1, N)
    scene = hlg_inverse_oetf(np.stack(np.meshgrid(g, g, g, indexing="ij"), -1))
    ys = scene @ np.array([0.2627, 0.6780, 0.0593])
    display = scene * np.maximum(ys, 1e-6)[..., None] ** 0.2
    # 1.0 is the 1000 nit HLG peak; SDR diffuse white sits at 203 nit (BT.2408).
    lin = np.clip(display @ BT2020_TO_709.T, 0, None) * (1000 / 203) * exposure
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    lin = np.clip(y[..., None] + (lin - y[..., None]) * saturation, 0, None)
    k = shoulder
    lin = np.where(lin <= k, lin, k + (1 - k) * (1 - np.exp(-(lin - k) / (1 - k))))
    return np.clip(lin, 0, 1) ** (1 / 2.4)


def write_cube(path, lut=None):
    lut = build() if lut is None else lut
    with open(path, "w") as f:
        f.write(f"LUT_3D_SIZE {N}\n")
        for b in range(N):
            for g in range(N):
                for r in range(N):
                    f.write("%.6f %.6f %.6f\n" % tuple(lut[r, g, b]))
