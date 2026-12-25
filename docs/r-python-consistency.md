# Are the R and Python versions of PML_V2 consistent?

The two original scripts, `PMLV2_SILO.R` (site scale) and `PML_v2.py` (GeoTIFF grids), were not. The versions in this repository are: they agree to a relative 1e-9 and reproduce the published GEE kernel v0.1.5.

Where the originals disagreed, the deciding source was Zhang et al. (2019) and the [v0.1.5 kernel](https://github.com/gee-hydro/gee_PML/blob/stable/src/pkg_PMLV2_v0.1.5.js).

## How far apart they were

Both originals ran on the same forcing: 5 Australian sites, all 18 IGBP classes, 230 eight-day steps (2010–2014), with the same parameters and CO2. Values are against the v0.1.5 kernel.

| | Original R, one site at a time | Original Python | Both, now |
| --- | --- | --- | --- |
| Ec, mean absolute error (mm/d) | < 1e-8 | 0.056 (max 2.6) | < 1e-8 |
| Es, mean absolute error (mm/d) | < 1e-8 | 0.034 (max 1.7) | < 1e-8 |
| ET, mean absolute error (mm/d) | < 1e-8 | 0.071 (max 2.6) | < 1e-8 |
| ET missing by mistake | water, snow and ice | barren land | none |

As shipped, the originals also used different parameters and CO2. That alone put GPP 13% and interception 18% apart.

## Differences in the model

"Effect" is the change in the mean when only that item is fixed in the original Python.

| # | Item | Original R | Original Python | Now, in both | Effect |
| --- | --- | --- | --- | --- | --- |
| 1 | VPD constraint `fvpd` | on GPP only | on GPP and on Gc | on GPP only (Eq. S19) | Ec +3.8%, up to 2.6 mm/d |
| 2 | Soil wetness fraction | ratio of means | mean of ratios | ratio of sums (Eq. S6) | Es −1.4% |
| 3 | Soil water window | 4 steps | 3 steps | 32 days (Eq. S6): 4 steps of 8 days, 3 of 10 days, 32 of 1 day | Es +4.4% on 8-day data, with item 2 |
| 4 | Barren land (class 16) | computed | no data | computed | deserts were blank |
| 5 | Water, snow and ice | ET missing | ET = ET_water | ET = ET_water | |
| 6 | Water code in land cover | 0 | 0 | 0 in the kernel; `--water-code 17` for MCD12Q1 v6 files | lakes were blank |
| 7 | Stefan-Boltzmann constant | 4.903e-9 / 0.0864 | 5.67e-8 | 4.903e-9 / 0.0864 | ET −0.14% |
| 8 | Slope of the vapour pressure curve | `Tavg + 237.3` | `Tavg + 237.2` | `Tavg + 237.3` | ET −0.01% |
| 9 | CO2 | input column | fixed at 415 ppm | input | |
| 10 | Parameters | Terra recalibration | published (2019) | either, from `parameters/`; published by default | GPP, Ei |
| 11 | VPD | input column | from Tmax, Tmin and q | either; at least 0.001 kPa | |
| 12 | LAI = 0 | Ec not set to 0, Ei and ET missing | all handled | Ec = Ei = GPP = 0 | |

Item 3 was not a plain error: the Python script was written for 10-day data, where 3 steps are about 32 days. The window now follows the time step of the data.

The two codes apply the temperature factor in different places (`Am` in R, `P4` in Python). That is the same equation after dividing through, so it was never a difference.

Two choices go beyond v0.1.5. With no sunlight, GPP is 0 instead of missing. Unclassified land (class 17) is no data for every band, where v0.1.5 still gives Ec in PML_V1 mode.

## Other errors fixed

R:

- With several sites in one table, the soil water window ran across sites, and the land cover of the first row was used for all rows. On the five-site table this moved Es by 0.075 mm/d on average, against a mean of 0.29.
- It stopped with an error when given `ea` or `q`, in PML_V1 mode, and when called by its own calibration script.
- PML_V1 mode used `gsx` in mm/s where m/s was needed, and PML_V2 values of `kQ`, `kA` and `D0`.
- The inverted conductance (`Gc1`, now `Gc_inv`) subtracted equilibrium soil evaporation without the wetness fraction `f` that its own documentation gives. **Earlier `Gc1` results will change.**

Python, spatial data:

- Output was stamped with a fixed 60–150°E, 10–60°N extent. It now takes its grid from the land cover file.
- Inputs were combined by array position. LAI files were written 0.02° off the output grid. Inputs on another grid are now placed by coordinates.
- LAI smoothing could not run (`polyorder` equal to `window_length`), and it wrote every date to the same file. It now defaults to a window of 5 and order 2: **this is a new choice, so check it against your data.**
- Barren pixels with no valid LAI stayed empty. They now get LAI = 0, as in GEE.
- The whole year was held in memory. It now keeps only the soil water window.

## Parameter sets

| File | Source |
| --- | --- |
| `pml_v2_rse2019.csv` | Zhang et al. (2019), identical to v0.1.5 |
| `pml_v2_terra.csv` | Terra recalibration, from `PMLV2_parameters_TERRA_rm_pro_smooth_GEE.csv` |

Both use SI units, so `gsx` is in m/s. In the Terra file the canopy height for DNF is 8.3777 m where v0.1.5 has 10 m. It is kept as found, but looks like a slip.

## Checking it again

```sh
pip install numpy pandas scipy rasterio netCDF4 pytest
pytest tests/          # set RSCRIPT if Rscript is not on PATH
```

`tests/data/forcing.csv` is synthetic (`tests/make_forcing.py`). `tests/data/reference_v015.csv` comes from running the published kernel source (`tests/make_reference.js`). No tower data is included.
