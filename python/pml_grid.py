"""Run PML_V2 on GeoTIFF grids, and prepare the LAI input.

Input files, one per date except land cover:

    landcover.tif            IGBP code
    <lai-dir>/*YYYYMMDD.tif      band 1: LAI [m2 m-2]
    <meteo-dir>/*YYYYMMDD.tif    bands: Tmax Tmin Tavg Pa U2 q Prcp Rln Rs
    <surface-dir>/*YYYYMMDD.tif  bands: Albedo Emiss

The land cover raster defines the output grid. Any other input on a different grid is
resampled to it by coordinates: meteorology bilinear, LAI and surface nearest.
Output: <out-dir>/pml_v2_YYYYMMDD.tif, bands GPP Ec Ei Es ET_water ET LAI, NaN = no data.

    python python/pml_grid.py lai LAI_nc/ LAI_tif/
    python python/pml_grid.py run --land landcover.tif --water-code 17 --lai-dir LAI_tif \
        --meteo-dir GLDAS_tif --surface-dir MODIS_tif --out-dir PML_tif --co2 415
"""
import argparse
import re
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_bounds, from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import Window

from pml_v2 import (UNCLASSIFIED, WATER, pml_params, pml_step, soil_fraction, soil_window,
                    total_et, vapor_pressure_deficit)

METEO_BANDS = ["Tmax", "Tmin", "Tavg", "Pa", "U2", "q", "Prcp", "Rln", "Rs"]
SURFACE_BANDS = ["Albedo", "Emiss"]
OUTPUT_BANDS = {"GPP": "gC m-2 d-1", "Ec": "mm d-1", "Ei": "mm d-1", "Es": "mm d-1",
                "ET_water": "mm d-1", "ET": "mm d-1", "LAI": "m2 m-2"}
BLOCK_ROWS = 256


def dated_files(folder, pattern="*.tif"):
    """{date: path} for files whose name contains YYYYMMDD."""
    files = {}
    for path in sorted(Path(folder).glob(pattern)):
        found = re.findall(r"(?<!\d)(\d{8})(?!\d)", path.stem)
        if found:
            date = pd.Timestamp(found[-1])
            if date in files:
                raise ValueError(f"two files for {date:%Y-%m-%d}: {files[date]} and {path}")
            files[date] = path
    if not files:
        raise FileNotFoundError(f"no {pattern} file with a YYYYMMDD date in {folder}")
    return files


def read_land(src, window, water_code):
    """Land cover in kernel codes: 0 = water, 17 = unclassified.

    MCD12Q1 v6 stores water as 17, so 0 and 17 are swapped when water_code is 17.
    """
    land = src.read(1, window=window, masked=True).astype(float).filled(np.nan)
    if water_code == 17:
        land = np.select([land == 17, land == 0], [WATER, UNCLASSIFIED], land)
    return land


def read_on_grid(path, count, grid, window, resampling):
    """First `count` bands of `path` on `window` of the land cover grid, no data = NaN."""
    with rasterio.open(path) as src:
        if src.count < count:
            raise ValueError(f"{path} has {src.count} bands, expected {count}")
        if src.crs is None:
            raise ValueError(f"{path} has no coordinate reference system")
        if (src.crs == grid.crs and src.shape == grid.shape
                and src.transform.almost_equals(grid.transform, 1e-6)):
            bands = src.read(range(1, count + 1), window=window, masked=True)
            return bands.astype(float).filled(np.nan)
        out = np.full((count, window.height, window.width), np.nan)
        reproject(rasterio.band(src, list(range(1, count + 1))), out,
                  dst_transform=grid.window_transform(window), dst_crs=grid.crs,
                  src_nodata=src.nodata, dst_nodata=np.nan, resampling=resampling)
        return out


def run_grid(land_path, water_code, lai_dir, meteo_dir, surface_dir, out_dir, co2,
             params="rse2019", window=None):
    """Run PML_V2 for every date in lai_dir. `co2` is a number or {date: value} Series."""
    params = pml_params(params)
    lai, meteo, surface = (dated_files(d) for d in (lai_dir, meteo_dir, surface_dir))
    dates = sorted(lai)
    missing = [f"{name} {d:%Y%m%d}" for name, files in (("meteo", meteo), ("surface", surface))
               for d in dates if d not in files]
    if missing:
        raise FileNotFoundError("missing input for: " + ", ".join(missing))
    if np.ndim(co2) == 0:
        co2 = pd.Series([float(co2)] * len(dates), index=dates)
    else:
        co2 = pd.Series(np.interp(pd.DatetimeIndex(dates).to_julian_date(),
                                  co2.index.to_julian_date(), co2.to_numpy(dtype=float)), dates)
    if window is None:
        gaps = np.diff(dates) / np.timedelta64(1, "D")
        window = soil_window(np.median([float(g) for g in gaps])) if len(gaps) else 1

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    with rasterio.open(land_path) as grid:
        if grid.crs is None:
            raise ValueError(f"{land_path} has no coordinate reference system")
        profile = dict(driver="GTiff", dtype="float32", count=len(OUTPUT_BANDS), nodata=np.nan,
                       width=grid.width, height=grid.height, crs=grid.crs,
                       transform=grid.transform, compress="deflate", predictor=3,
                       BIGTIFF="IF_SAFER")
        blocks = [Window(0, r, grid.width, min(BLOCK_ROWS, grid.height - r))
                  for r in range(0, grid.height, BLOCK_ROWS)]
        lands = [read_land(grid, w, water_code) for w in blocks]
        history = [deque(maxlen=window) for _ in blocks]  # (Pi, Es_eq) of recent steps

        for date in dates:
            path = out_dir / f"pml_v2_{date:%Y%m%d}.tif"
            has_data = False
            with rasterio.open(path, "w", **profile) as dst:
                for i, (name, units) in enumerate(OUTPUT_BANDS.items(), 1):
                    dst.set_band_description(i, name)
                    dst.set_band_unit(i, units)
                for w, land, past in zip(blocks, lands, history):
                    x = dict(zip(METEO_BANDS, read_on_grid(
                        meteo[date], len(METEO_BANDS), grid, w, Resampling.bilinear)))
                    x.update(zip(SURFACE_BANDS, read_on_grid(
                        surface[date], len(SURFACE_BANDS), grid, w, Resampling.nearest)))
                    LAI = read_on_grid(lai[date], 1, grid, w, Resampling.nearest)[0]
                    LAI[LAI > 300] = np.nan                       # fill value
                    for name in SURFACE_BANDS:
                        x[name][(x[name] < 0) | (x[name] > 1)] = np.nan
                    has_data |= bool(np.isfinite(x["Tavg"]).any())

                    VPD = vapor_pressure_deficit(x.pop("Tmax"), x.pop("Tmin"), x["Pa"], x.pop("q"))
                    s = pml_step(land, co2=co2[date], VPD=VPD, LAI=LAI, params=params, **x)
                    past.append((s["Pi"], s["Es_eq"]))
                    s["Es"] = s["Es_eq"] * soil_fraction(*(np.stack(v) for v in zip(*past)))
                    s["ET"] = total_et(s["Ec"], s["Ei"], s["Es"], s["ET_water"])
                    s["LAI"] = LAI
                    dst.write(np.stack([s[b] for b in OUTPUT_BANDS]).astype("float32"), window=w)
            if not has_data:
                raise ValueError(f"{meteo[date]} does not overlap {land_path}")
            outputs.append(path)
            print(path)
    return outputs


def netcdf_transform(nc, shape, bounds):
    """(transform, flip): from the cell centres in the file, else from `bounds`."""
    names = {k.lower(): k for k in nc.variables}
    lat = next((nc[names[k]][:] for k in ("lat", "latitude") if k in names), None)
    lon = next((nc[names[k]][:] for k in ("lon", "longitude") if k in names), None)
    if lat is not None and lon is not None:
        dx = float(lon[-1] - lon[0]) / (len(lon) - 1)
        dy = float(lat[-1] - lat[0]) / (len(lat) - 1)
        north = float(max(lat[0], lat[-1]))
        return from_origin(float(lon[0]) - dx / 2, north + abs(dy) / 2, dx, abs(dy)), dy > 0
    if bounds is None:
        raise ValueError("the NetCDF file has no lat/lon variables: give the outer cell edges "
                         "with --bounds WEST SOUTH EAST NORTH")
    return from_bounds(*bounds, shape[1], shape[0]), False


def smooth_lai(nc_dir, out_dir, window_length=5, polyorder=2, scale=0.01, bounds=None):
    """NetCDF LAI (one file per date) to gap-filled, Savitzky-Golay smoothed GeoTIFF.

    Zeros and fill values are gaps, filled linearly in time. A pixel with no valid value
    in any file becomes 0, as in the GEE kernel, so that barren land still gets soil
    evaporation. Without lat/lon variables, rows are taken as north to south.
    """
    import netCDF4
    from scipy.signal import savgol_filter

    files = dated_files(nc_dir, "*.nc")
    dates = sorted(files)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = [netCDF4.Dataset(files[d]) for d in dates]
    shape = sources[0]["LAI"].shape
    if any(s["LAI"].shape != shape for s in sources):
        raise ValueError("the LAI files do not all have the same shape")
    transform, flip = netcdf_transform(sources[0], shape, bounds)
    profile = dict(driver="GTiff", dtype="float32", count=1, width=shape[1], height=shape[0],
                   crs="EPSG:4326", transform=transform, nodata=np.nan, compress="deflate")
    outputs = [rasterio.open(out_dir / f"LAI_{d:%Y%m%d}.tif", "w", **profile) for d in dates]
    try:
        for r in range(0, shape[0], BLOCK_ROWS):
            stop = min(r + BLOCK_ROWS, shape[0])
            rows = slice(shape[0] - stop, shape[0] - r) if flip else slice(r, stop)
            x = np.stack([np.ma.filled(s["LAI"][rows].astype(float), np.nan) for s in sources]) * scale
            x = x[:, ::-1] if flip else x
            x[(x <= 0) | (x > 300)] = np.nan
            series = pd.DataFrame(x.reshape(len(dates), -1), index=pd.DatetimeIndex(dates))
            series = series.interpolate("time", limit_direction="both").fillna(0.0)
            smooth = savgol_filter(series.to_numpy(), window_length, polyorder, axis=0)
            smooth = np.maximum(smooth, 0.0).reshape(x.shape).astype("float32")
            for dst, img in zip(outputs, smooth):
                dst.write(img, 1, window=Window(0, r, shape[1], stop - r))
    finally:
        for f in sources + outputs:
            f.close()
    return [Path(o.name) for o in outputs]


def main():
    cli = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = cli.add_subparsers(dest="command", required=True)
    a = sub.add_parser("lai", help="NetCDF LAI to smoothed GeoTIFF")
    a.add_argument("nc_dir")
    a.add_argument("out_dir")
    a.add_argument("--window-length", type=int, default=5)
    a.add_argument("--polyorder", type=int, default=2)
    a.add_argument("--scale", type=float, default=0.01)
    a.add_argument("--bounds", type=float, nargs=4, metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    r = sub.add_parser("run", help="run PML_V2")
    r.add_argument("--land", required=True)
    r.add_argument("--water-code", type=int, choices=[0, 17], required=True,
                   help="code for water in the land cover file; 17 for MCD12Q1 v6")
    for name in ("--lai-dir", "--meteo-dir", "--surface-dir", "--out-dir"):
        r.add_argument(name, required=True)
    r.add_argument("--co2", required=True, help="ppm, or a CSV with columns date,co2")
    r.add_argument("--params", default="rse2019", choices=["rse2019", "terra"])
    r.add_argument("--window", type=int, help="soil water window in steps (default: 32 days)")
    o = cli.parse_args()
    if o.command == "lai":
        smooth_lai(o.nc_dir, o.out_dir, o.window_length, o.polyorder, o.scale, o.bounds)
    else:
        try:
            co2 = float(o.co2)
        except ValueError:
            co2 = pd.read_csv(o.co2, index_col="date", parse_dates=["date"])["co2"].sort_index()
        run_grid(o.land, o.water_code, o.lai_dir, o.meteo_dir, o.surface_dir, o.out_dir, co2,
                 o.params, o.window)


if __name__ == "__main__":
    main()
