import numpy as np

from adobe_stock_uploader.hlg import N, build, write_cube


def test_black_stays_black_and_grey_stays_neutral():
    lut = build()
    assert np.allclose(lut[0, 0, 0], 0)
    i = round(0.5 * (N - 1))
    assert np.ptp(lut[i, i, i]) < 1e-3


def test_hlg_reference_white_lands_near_sdr_white():
    i = round(0.75 * (N - 1))
    assert 0.85 < build()[i, i, i, 0] < 1.0


def test_lut_is_monotonic_along_the_grey_axis():
    lut = build()
    grey = np.array([lut[i, i, i, 1] for i in range(N)])
    assert np.all(np.diff(grey) >= 0)


def test_cube_file_has_header_and_all_entries(tmp_path):
    p = tmp_path / "x.cube"
    write_cube(p)
    lines = p.read_text().splitlines()
    assert lines[0] == f"LUT_3D_SIZE {N}" and len(lines) == N**3 + 1
