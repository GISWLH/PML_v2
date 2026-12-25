<img src="assets/readme/hero.svg" width="100%" alt="PML_V2. Abstract painting: horizontal drags stand for land and water, vertical pulls for vapour, and six colour planes for radiation and the five fluxes.">

<div align="center">

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

</div>

# Penman-Monteith-Leuning Evapotranspiration in Google Earth Engine

> Only the core part of the model code is open source. The rest is now closed. To collaborate, please contact Dongdong Kong: https://github.com/kongdd

The Penman-Monteith-Leuning model (`PML_V1`) was proposed by *Leuning et al. (2008)* and improved by *Zhang et al. (2010, 2016)*. It divides evaporation into three parts: transpiration from vegetation (Ec), direct evaporation from the soil (Es) and vaporization of rainfall intercepted by vegetation (Ei).

`PML_V2` was developed by *Gan et al. (2018)* and *Zhang et al. (2019)*. It couples evapotranspiration and gross primary production through canopy conductance theory. Both versions have a resolution of 500 m and 8 days, and cover 60°S to 90°N.

<img src="assets/readme/divider-1.svg" width="100%" alt="">

## Architecture

<a href="assets/readme/architecture-en-light.svg">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/architecture-en-dark.svg">
  <img src="assets/readme/architecture-en-light.svg" width="100%" alt="Isometric diagram of the pipeline: five input scripts, time matching, the model kernel, six output bands, and the trend and export tools.">
</picture>
</a>

**Figure 1.** Data flow of `PML_V2`. Solid blocks are code in this repository. The glass room is the model kernel, drawn from the [public v0.1.5 source](https://github.com/gee-hydro/gee_PML/blob/stable/src/pkg_PMLV2_v0.1.5.js). [R and Python versions](#r-and-python-versions) of it are in this repository. See also the [original flowchart](https://github.com/gee-hydro/gee_PML/blob/stable/doc/Figure1_flowchart_of_PML_V2.svg).

<img src="assets/readme/process-en.svg" width="100%" alt="Two-panel 3D illustration. (a) Carbon and water coupling between atmosphere, canopy, soil and water. (b) A landscape on a tiled base showing rain, radiation, photosynthesis and the four evaporation fluxes.">

**Figure 2.** Processes inside the `PML_V2` kernel, following the public v0.1.5 source. (a) Photosynthesis (GPP) sets canopy conductance (Gc), and Gc sets transpiration (Ec), so carbon and water are solved together. (b) The canopy intercepts net radiation (Rn), and the share τ reaches the soil. Rain left after interception (Pi) limits soil evaporation (Es).

| Script | Exports | Source | Extended period |
| --- | --- | --- | --- |
| [`filterGLDAS.js`](filterGLDAS.js) | `GLDAS` | `NASA/GLDAS/V021/NOAH/G025/T3H` | 2021-05-09 to 2022-11-10 |
| [`filterAlbedo.js`](filterAlbedo.js) | `Albedo` | `MODIS/006/MCD43A3` | 2021-02-10 to 2022-11-23 |
| [`filterLAI.js`](filterLAI.js) | `LAI` | `MODIS/006/MCD15A3H` | 2019-09-06 to 2022-11-21 |
| [`filterEmiss.js`](filterEmiss.js) | `Emiss` | `MODIS/006/MOD11A2` | 2021-06-02 to 2022-11-18 |
| [`filterLand.js`](filterLand.js) | `Land` | `MODIS/006/MCD12Q1` | 2021 and 2022, reusing the last map |

| Package | What it does |
| --- | --- |
| [`pkg_agg.js`](function/pkg_agg.js) | Averages GLDAS, albedo and LAI to 8-day steps |
| [`pkg_join.js`](function/pkg_join.js) | Matches image collections by time |
| [`pkg_movmean.js`](function/pkg_movmean.js) | Moving average over an image collection |
| [`pkg_trend.js`](function/pkg_trend.js) | Linear trend and its t value |
| [`pkg_export.js`](function/pkg_export.js) | Exports to Drive, Cloud Storage or a GEE asset, whole or in tiles |

## R and Python versions

The `PML_V2` kernel is also here in R and Python. Both give the same results and reproduce the published GEE kernel v0.1.5. [What was checked and what changed](docs/r-python-consistency.md).

| File | What it does |
| --- | --- |
| [`python/pml_v2.py`](python/pml_v2.py), [`R/pml_v2.R`](R/pml_v2.R) | Model kernel and site runs, with the same functions in both |
| [`python/pml_grid.py`](python/pml_grid.py) | Runs on GeoTIFF grids, and prepares LAI from NetCDF |
| [`R/calibrate_site.R`](R/calibrate_site.R) | Calibrates parameters against observed ET (needs `rtop`) |
| [`parameters/`](parameters) | Parameters by IGBP class: `rse2019` (published, default) and `terra` |
| [`tests/`](tests) | Compares R, Python and the GEE kernel |

```sh
# Site table, Python
python python/pml_v2.py tests/data/forcing.csv out.csv

# Site table, R
Rscript -e 'source("R/pml_v2.R"); write.csv(pml_site(read.csv("tests/data/forcing.csv")), "out.csv")'

# GeoTIFF grids, Python
python python/pml_grid.py run --land landcover.tif --water-code 17 --co2 415 \
    --lai-dir LAI_tif --meteo-dir GLDAS_tif --surface-dir MODIS_tif --out-dir PML_tif
```

Grid inputs are one file per date, with the date as `YYYYMMDD` in the name. The land cover file sets the output grid, and inputs on other grids are resampled to it.

| Input | Bands, in order |
| --- | --- |
| Land cover | IGBP code. Water is 17 in MCD12Q1 v6: give `--water-code 17` |
| LAI | LAI |
| Meteorology | Tmax, Tmin, Tavg, Pa, U2, q, Prcp, Rln, Rs |
| Surface | Albedo, Emiss |
| **Output** | GPP, Ec, Ei, Es, ET_water, ET, LAI |

Units are those of [Model variables](#model-variables), except that wind speed `U2` is at 2 m.

<img src="assets/readme/divider-2.svg" width="100%" alt="">

## Data product

**Table 1.** Bands of `PML_V1` and `PML_V2`. `PML_V1` has no GPP band; the others are the same. ***Note: only PML_V1 is available currently.***

|  | Band | Units | Scale | Description |
| --- | --- | --- | --- | --- |
| <img src="assets/readme/band-gpp.svg" width="32" alt=""> | `GPP` | gC&nbsp;m<sup>-2</sup>&nbsp;d<sup>-1</sup> | 0.01 | Gross primary product |
| <img src="assets/readme/band-ec.svg" width="32" alt=""> | `Ec` | mm&nbsp;d<sup>-1</sup> | 0.01 | Vegetation transpiration |
| <img src="assets/readme/band-es.svg" width="32" alt=""> | `Es` | mm&nbsp;d<sup>-1</sup> | 0.01 | Soil evaporation |
| <img src="assets/readme/band-ei.svg" width="32" alt=""> | `Ei` | mm&nbsp;d<sup>-1</sup> | 0.01 | Interception from vegetation canopy |
| <img src="assets/readme/band-et_water.svg" width="32" alt=""> | `ET_water` | mm&nbsp;d<sup>-1</sup> | 0.01 | Evaporation from water, snow and ice. Penman evapotranspiration is taken as the actual evaporation. |
| <img src="assets/readme/band-qc.svg" width="32" alt=""> | `qc` | - | - | Interpolation flags for albedo and emissivity |

`qc` is a bitmask. **Bits 0–2** describe emissivity and **bits 3–5** describe albedo, with the same codes:

| Code | Meaning |
| ---- | ------- |
| 0 | good value, no interpolation |
| 1 | linear interpolation |
| 2 | historical 8-day average |
| 3 | historical monthly average |

[![World maps of annual ET and GPP in 2018](https://github.com/gee-hydro/gee_PML/raw/stable/doc/PML_V2_2018.png)](https://github.com/gee-hydro/gee_PML/blob/stable/doc/PML_V2_2018.png)

**Figure 3.** Annual evapotranspiration (ET) and gross primary product (GPP) in 2018.

### Model variables

| Variable | Description | Unit |
| --- | --- | --- |
| `Tmax` | daily maximum temperature | °C |
| `Tmin` | daily minimum temperature | °C |
| `Tavg` | daily mean temperature | °C |
| `Pa` | atmospheric pressure | kPa |
| `U` | wind speed at 10 m height | m/s |
| `q` | specific humidity | kg/kg |
| `Prcp` | precipitation | mm/d |
| `Rln` | inward longwave radiation | W/m<sup>2</sup> |
| `Rs` | inward shortwave solar radiation | W/m<sup>2</sup> |
| `Pi` | difference between Prcp and Ei | mm/d |
| `Es_eq` | equilibrium evaporation | mm/d |
| `ET_water` | evaporation from water, snow and ice | mm/d |
| `qc` | quality flags for albedo and surface emissivity | - |

Global CO2: https://data.globalchange.gov/dataset/noaa-cmdl-co2_mm_gl

<img src="assets/readme/divider-3.svg" width="100%" alt="">

## Usage

```js
// available from 2000-02-26 to 2020-05-24
// Update at 2020-09-11, Dongdong Kong
var imgcol_8d = ee.ImageCollection("projects/pml_evapotranspiration/PML/OUTPUT/PML_V2_8day_v016");

/**
 * Copyright (c) 2019 Dongdong Kong. All rights reserved.
 * This work is licensed under the terms of the MIT license.
 * For a copy, see <https://opensource.org/licenses/MIT>.
 */
var pkg_export = require('users/kongdd/pkgs:pkg_export.js');
// var pkg_trend  = require('users/kongdd/public:Math/pkg_trend.js');
// export parameters
var options = {
    type: "drive",
    range: [-180, -60, 180, 90], // [73, 25, 105, 40], 
    cellsize: 1 / 10,
    // crsTransform : [463.312716528, 0, -20015109.354, 0, -463.312716527, 10007554.677], // prj.crsTransform;
    // scale        : 463.3127165275, // prj.scale
    crs: 'EPSG:4326', // 'SR-ORG:6974', // EPSG:4326
    folder: 'PMLV2'
};

imgcol_8d = imgcol_8d.select([0, 1, 2, 3, 4, 5]);
print('latest:', imgcol_8d.filterDate('2020-01-01', '2023-01-01'));
pkg_export.ExportImgCol(imgcol_8d.limit(3), 'PMLV2_latest', options);
```

### Download

PML products are standard `ee.ImageCollection` objects in GEE, so you can clip a region with a polygon shapefile.

- [Upload your polygon shapefile to GEE](https://developers.google.com/earth-engine/importing)
- [Export data from GEE](https://developers.google.com/earth-engine/exporting)

For a small region, turn the `ee.ImageCollection` into one multi-band `ee.Image` and download everything at once. For a large region, export the `ee.ImageCollection` image by image. [Here is a small example](https://code.earthengine.google.com/10ea4750eaae29097b118022fbf60a57).

### Known issues

- `PML_V2` data missing because of missing LAI images: fixed
- `ET_water` is resampled incorrectly in the 0.1° `PML_V2` product (25 Aug 2021)

### Updates

- 2026-12-25: added matching R and Python versions of the kernel
- 2020-09-11: extended to 2020-05-24, Dongdong Kong
- 2019-08-02: extended to 2018

<img src="assets/readme/divider-4.svg" width="100%" alt="">

## References

> [1]. Zhang, Y.\*, Kong, D.\*, Gan, R., Chiew, F.H.S., McVicar, T.R., Zhang, Q., and Yang, Y.. (2019) Coupled estimation of 500m and 8-day resolution global evapotranspiration and gross primary production in 2002-2017. Remote Sens. Environ. 222, 165-182, https://doi.org/10.1016/j.rse.2018.12.031
>
> [2]. Kong, D., Zhang, Y., Gu, X., & Wang, D. (2019). A robust method for reconstructing global MODIS EVI time series on the Google Earth Engine. ISPRS Journal of Photogrammetry and Remote Sensing, 155(May), 13–24. https://doi.org/10.1016/j.isprsjprs.2019.06.014
>
> [3]. Zhang, Y., Peña-Arancibia, J.L., McVicar, T.R., Chiew, F.H.S., Vaze, J., Liu, C., Lu, X., Zheng, H., Wang, Y., Liu, Y.Y., Miralles, D.G., Pan, M., 2016. Multi-decadal trends in global terrestrial evapotranspiration and its components. Sci. Rep. 6, 19124. https://doi.org/10.1038/srep19124
>
> [4]. Zhang, Y., Leuning, R., Hutley, L.B., Beringer, J., McHugh, I., Walker, J.P., Using long-term water balances to parameterize surface conductances and calculate evaporation at 0.05°spatial resolution. Water Resour. Res. 46. https://doi.org/10.1029/2009WR008716
>
> [5]. Leuning, R., Zhang, Y.Q., Rajaud, A., Cleugh, H., Tu, K., 2008. A simple surface conductance model to estimate regional evaporation using MODIS leaf area index and the Penman-Monteith equation. Water Resour. Res. 44. https://doi.org/10.1029/2007WR006562
>
> [6]. Gan, R., Zhang, Y., Shi, H., Yang, Y., Eamus, D., Cheng, L., Chiew, F.H.S., Yu, Q., 2018. Use of satellite leaf area index estimating evapotranspiration and gross assimilation for Australian ecosystems. Ecohydrology. e1974. https://doi.org/10.1002/eco.1974
>
> [7]. Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., Moore, R., 2017. Google Earth Engine: Planetary-scale geospatial analysis for everyone. Remote Sens. Environ. 202, 18–27. https://doi.org/10.1016/j.rse.2017.06.031

## License

This repository is released under a GPL2 license, which permits commercial use but requires that the source code (of derivatives) is always open even if hosted as a web service.

Artwork is generated by [`assets/src`](assets/src/build.py).

<a href="README.md">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo/logo-en-dark.svg">
  <img src="assets/logo/logo-en-light.svg" width="340" alt="PML_V2">
</picture>
</a>
