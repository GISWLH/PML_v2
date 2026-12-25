import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

rasterio = pytest.importorskip("rasterio")
from rasterio.transform import from_origin  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "python"))
import pml_grid as grid  # noqa: E402
import pml_v2 as pml  # noqa: E402

LAND_GRID = from_origin(100, 40, 0.1, 0.1)
DATES = pd.date_range("2021-01-10", periods=6, freq="10D")


def write(path, bands, transform=LAND_GRID, dtype="float64", nodata=None):
    path.parent.mkdir(exist_ok=True)
    bands = np.asarray(bands, dtype=dtype)
    with rasterio.open(path, "w", driver="GTiff", dtype=dtype, count=len(bands), nodata=nodata,
                       height=bands.shape[1], width=bands.shape[2], crs="EPSG:4326",
                       transform=transform) as f:
        f.write(bands)


@pytest.fixture
def case(tmp_path):
    """18 land classes in MCD12Q1 v6 codes on a 3 x 6 grid, with one series per pixel."""
    d = pd.read_csv(HERE / "data" / "forcing.csv")
    d["step"] = d.groupby("site").cumcount()
    d = d[(d.step >= 18) & (d.step < 18 + len(DATES))].copy()
    d["Date"] = np.tile(DATES, 18)
    d["q"] = 0.622 * d.ea / (d.Pa - 0.378 * d.ea)
    d = d.drop(columns="ea")
    codes = np.arange(18).reshape(1, 3, 6)
    write(tmp_path / "land.tif", np.select([codes == 0, codes == 17], [17, 0], codes), dtype="uint8")
    for date, x in d.groupby("Date"):
        def img(names):
            return [x[n].to_numpy().reshape(3, 6) for n in names]
        write(tmp_path / "lai" / f"FY_LAI_{date:%Y%m%d}.tif", img(["LAI"]))
        write(tmp_path / "meteo" / f"gldas_{date:%Y%m%d}.tif", img(grid.METEO_BANDS))
        write(tmp_path / "surface" / f"modis_{date:%Y%m%d}.tif", img(grid.SURFACE_BANDS))
    return tmp_path, d


def run(p, **kw):
    a = dict(land_path=p / "land.tif", water_code=17, lai_dir=p / "lai", meteo_dir=p / "meteo",
             surface_dir=p / "surface", out_dir=p / "out", co2=410)
    return grid.run_grid(**{**a, **kw})


@pytest.mark.parametrize("block_rows", [256, 2])
def test_grid_equals_site_run_and_keeps_georeferencing(case, monkeypatch, block_rows):
    monkeypatch.setattr(grid, "BLOCK_ROWS", block_rows)
    p, d = case
    site = pml.pml_site(d)
    outputs = run(p)
    assert [o.name for o in outputs] == [f"pml_v2_{x:%Y%m%d}.tif" for x in DATES]
    for path, date in zip(outputs, DATES):
        with rasterio.open(path) as f:
            assert f.transform == LAND_GRID and f.crs == "EPSG:4326" and np.isnan(f.nodata)
            assert f.descriptions == tuple(grid.OUTPUT_BANDS)
            for i, name in enumerate(grid.OUTPUT_BANDS, 1):
                expected = (d if name == "LAI" else site)[(d.Date == date).to_numpy()][name]
                np.testing.assert_allclose(f.read(i).ravel(), expected, rtol=1e-6, err_msg=name)


def test_inputs_on_another_grid_are_placed_by_coordinates(case):
    p, _ = case
    before = [rasterio.open(o).read() for o in run(p)]
    for path in (p / "lai").glob("*.tif"):               # same data on a larger, shifted raster
        with rasterio.open(path) as f:
            x = f.read(1)
        big = np.full((1, 9, 12), 5.5)
        big[0, 2:5, 4:10] = x
        write(path, big, from_origin(100 - 0.4, 40 + 0.2, 0.1, 0.1))
    for path in (p / "meteo").glob("*.tif"):             # a plane is exact under bilinear
        with rasterio.open(path) as f:
            x = f.read()
        lon = 99.0 + 0.25 * np.arange(12)
        coarse = np.repeat(x.mean(axis=(1, 2))[:, None, None], 12, 1) * np.ones((1, 1, 12))
        coarse[2] = 10 + (lon - 100)
        write(path, coarse, from_origin(99.0 - 0.125, 41.0, 0.25, 0.25))
    after = [rasterio.open(o).read() for o in run(p)]
    np.testing.assert_allclose(after[0][6], before[0][6], rtol=1e-6)
    with rasterio.open(p / "land.tif") as land:
        w = rasterio.windows.Window(0, 0, 6, 3)
        T = grid.read_on_grid(next((p / "meteo").glob("*.tif")), 9, land, w,
                              rasterio.warp.Resampling.bilinear)[2]
    np.testing.assert_allclose(T, np.tile(10.05 + 0.1 * np.arange(6), (3, 1)), atol=1e-3)


def test_input_problems_are_reported(case):
    p, _ = case
    with rasterio.open(p / "land.tif") as f:
        assert grid.read_land(f, None, 17)[0, 0] == 0 and grid.read_land(f, None, 0)[0, 0] == 17
    x = np.ones((9, 3, 6))
    first = p / "meteo" / f"gldas_{DATES[0]:%Y%m%d}.tif"
    write(first, x, from_origin(0, 10, 0.1, 0.1))
    with pytest.raises(ValueError, match="does not overlap"):
        run(p)
    first.unlink()
    with pytest.raises(FileNotFoundError, match="meteo 20210110"):
        run(p)


@pytest.mark.parametrize("south_up", [False, True])
def test_lai_smoothing(tmp_path, south_up):
    netCDF4 = pytest.importorskip("netCDF4")
    pytest.importorskip("scipy")
    dates = pd.date_range("2021-01-10", periods=9, freq="10D")
    lat, lon = 39.95 - 0.1 * np.arange(4), 100.05 + 0.1 * np.arange(5)
    truth = 100 + 10 * np.arange(9)[:, None, None] + np.arange(20).reshape(4, 5)
    raw = truth.copy()
    raw[3, 1, 1], raw[0, 2, 2], raw[:, 0, 4] = 0, 32767, 0   # gap, fill value, always empty
    (tmp_path / "nc").mkdir()
    for date, img in zip(dates, raw):
        with netCDF4.Dataset(tmp_path / "nc" / f"FY3D_LAI_{date:%Y%m%d}.nc", "w") as f:
            f.createDimension("lat", 4)
            f.createDimension("lon", 5)
            order = slice(None, None, -1) if south_up else slice(None)
            f.createVariable("lat", "f8", ("lat",))[:] = lat[order]
            f.createVariable("lon", "f8", ("lon",))[:] = lon
            f.createVariable("LAI", "i2", ("lat", "lon"))[:] = img[order]
    files = grid.smooth_lai(tmp_path / "nc", tmp_path / "tif")
    assert len(files) == len({f.name for f in files}) == 9
    out = np.stack([rasterio.open(f).read(1) for f in files])
    with rasterio.open(files[0]) as f:
        np.testing.assert_allclose(f.transform[:6], LAND_GRID[:6], atol=1e-9)
    expected = truth * 0.01                                  # linear series stay unchanged
    expected[:, 0, 4] = 0
    ok = np.ones((4, 5), bool)
    ok[2, 2] = False                                         # leading gap takes the next value
    np.testing.assert_allclose(out[:, ok], expected[:, ok], atol=1e-6)
    assert np.isfinite(out).all()
