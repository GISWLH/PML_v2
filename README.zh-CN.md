<img src="assets/readme/hero.svg" width="100%" alt="PML_V2 抽象画：横向刮痕代表陆地与水体，纵向提拉代表水汽，六块色面代表辐射与五个通量。">

<div align="center">

[English](README.md) · **简体中文** · [日本語](README.ja.md)

</div>

# GEE 版 Penman-Monteith-Leuning 蒸散发模型

> 仅开源模型核心代码部分，其余部分转为闭源。如有合作需求，请联系孔老师：https://github.com/kongdd

Penman-Monteith-Leuning 模型（`PML_V1`）由 *Leuning et al. (2008)* 提出，*Zhang et al. (2010, 2016)* 作了改进。它把蒸散发分为三部分：植被蒸腾（Ec）、土壤蒸发（Es）和冠层截留降水的蒸发（Ei）。

`PML_V2` 由 *Gan et al. (2018)* 和 *Zhang et al. (2019)* 发展而来，通过冠层导度理论将蒸散发与总初级生产力耦合。两个版本的分辨率均为 500 米、8 天，覆盖 60°S 至 90°N。模型在 Google Earth Engine（GEE）上运行。

<img src="assets/readme/divider-1.svg" width="100%" alt="">

## 模型架构

<a href="assets/readme/architecture-zh-light.svg">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/architecture-zh-dark.svg">
  <img src="assets/readme/architecture-zh-light.svg" width="100%" alt="等轴测流程图：五个输入脚本、时间匹配、模型核心、六个输出波段，以及趋势与导出工具。">
</picture>
</a>

**图 1** `PML_V2` 数据流。实心方块是本仓库中的代码。玻璃房是模型核心，依据[公开的 v0.1.5 源码](https://github.com/gee-hydro/gee_PML/blob/stable/src/pkg_PMLV2_v0.1.5.js)绘制，其 [R 与 Python 版本](#r-与-python-版本)已收入本仓库。另见[原始流程图](https://github.com/gee-hydro/gee_PML/blob/stable/doc/Figure1_flowchart_of_PML_V2.svg)。

<img src="assets/readme/process-zh.svg" width="100%" alt="两幅三维示意图。(a) 大气、冠层、土壤与水体之间的碳水耦合。(b) 砖块底座上的景观，展示降水、辐射、光合作用与四种蒸发通量。">

**图 2** `PML_V2` 核心内部的过程，依据公开的 v0.1.5 源码。(a) 光合作用（GPP）决定冠层导度（Gc），Gc 再决定植被蒸腾（Ec），碳与水因此同时求解。(b) 冠层截获净辐射（Rn），其中比例为 τ 的部分到达土壤。扣除截留后的降水（Pi）限制土壤蒸发（Es）。

| 脚本 | 导出变量 | 数据源 | 延长时段 |
| --- | --- | --- | --- |
| [`filterGLDAS.js`](filterGLDAS.js) | `GLDAS` | `NASA/GLDAS/V021/NOAH/G025/T3H` | 2021-05-09 至 2022-11-10 |
| [`filterAlbedo.js`](filterAlbedo.js) | `Albedo` | `MODIS/006/MCD43A3` | 2021-02-10 至 2022-11-23 |
| [`filterLAI.js`](filterLAI.js) | `LAI` | `MODIS/006/MCD15A3H` | 2019-09-06 至 2022-11-21 |
| [`filterEmiss.js`](filterEmiss.js) | `Emiss` | `MODIS/006/MOD11A2` | 2021-06-02 至 2022-11-18 |
| [`filterLand.js`](filterLand.js) | `Land` | `MODIS/006/MCD12Q1` | 2021 年和 2022 年，沿用最后一期 |

| 工具包 | 作用 |
| --- | --- |
| [`pkg_agg.js`](function/pkg_agg.js) | 把 GLDAS、反照率和 LAI 聚合到 8 天 |
| [`pkg_join.js`](function/pkg_join.js) | 按时间匹配影像集合 |
| [`pkg_movmean.js`](function/pkg_movmean.js) | 对影像集合作滑动平均 |
| [`pkg_trend.js`](function/pkg_trend.js) | 线性趋势及其 t 值 |
| [`pkg_export.js`](function/pkg_export.js) | 导出到 Drive、Cloud Storage 或 GEE asset，可整幅或分块 |

## R 与 Python 版本

本仓库另有 `PML_V2` 模型核心的 R 版和 Python 版。两者结果一致，并能复现已发布的 GEE v0.1.5 核心。[核对内容与改动说明（英文）](docs/r-python-consistency.md)。

| 文件 | 作用 |
| --- | --- |
| [`python/pml_v2.py`](python/pml_v2.py)、[`R/pml_v2.R`](R/pml_v2.R) | 模型核心与站点计算，两边函数相同 |
| [`python/pml_grid.py`](python/pml_grid.py) | GeoTIFF 栅格计算，以及由 NetCDF 制备 LAI |
| [`R/calibrate_site.R`](R/calibrate_site.R) | 用实测 ET 率定参数（需要 `rtop`） |
| [`parameters/`](parameters) | 各 IGBP 类型的参数：`rse2019`（论文发布值，默认）和 `terra` |
| [`tests/`](tests) | 对比 R、Python 与 GEE 核心 |

```sh
# Site table, Python
python python/pml_v2.py tests/data/forcing.csv out.csv

# Site table, R
Rscript -e 'source("R/pml_v2.R"); write.csv(pml_site(read.csv("tests/data/forcing.csv")), "out.csv")'

# GeoTIFF grids, Python
python python/pml_grid.py run --land landcover.tif --water-code 17 --co2 415 \
    --lai-dir LAI_tif --meteo-dir GLDAS_tif --surface-dir MODIS_tif --out-dir PML_tif
```

栅格输入每期一个文件，文件名中含 `YYYYMMDD` 日期。输出格网以土地覆盖文件为准，其他格网的输入会重采样到该格网。

| 输入 | 波段（按顺序） |
| --- | --- |
| 土地覆盖 | IGBP 代码。MCD12Q1 v6 中水体为 17，需指定 `--water-code 17` |
| LAI | LAI |
| 气象 | Tmax、Tmin、Tavg、Pa、U2、q、Prcp、Rln、Rs |
| 地表 | Albedo、Emiss |
| **输出** | GPP、Ec、Ei、Es、ET_water、ET、LAI |

单位见[模型变量](#模型变量)，但风速 `U2` 为 2 m 高度的值。

<img src="assets/readme/divider-2.svg" width="100%" alt="">

## 数据产品

**表 1** `PML_V1` 与 `PML_V2` 的波段。`PML_V1` 没有 GPP 波段，其余相同。***注意：目前仅提供 PML_V1。***

|  | 波段 | 单位 | 比例系数 | 说明 |
| --- | --- | --- | --- | --- |
| <img src="assets/readme/band-gpp.svg" width="32" alt=""> | `GPP` | gC&nbsp;m<sup>-2</sup>&nbsp;d<sup>-1</sup> | 0.01 | 总初级生产力 |
| <img src="assets/readme/band-ec.svg" width="32" alt=""> | `Ec` | mm&nbsp;d<sup>-1</sup> | 0.01 | 植被蒸腾 |
| <img src="assets/readme/band-es.svg" width="32" alt=""> | `Es` | mm&nbsp;d<sup>-1</sup> | 0.01 | 土壤蒸发 |
| <img src="assets/readme/band-ei.svg" width="32" alt=""> | `Ei` | mm&nbsp;d<sup>-1</sup> | 0.01 | 冠层截留蒸发 |
| <img src="assets/readme/band-et_water.svg" width="32" alt=""> | `ET_water` | mm&nbsp;d<sup>-1</sup> | 0.01 | 水体、雪和冰的蒸发，以 Penman 蒸散发作为实际蒸发 |
| <img src="assets/readme/band-qc.svg" width="32" alt=""> | `qc` | - | - | 反照率与发射率的插值标记 |

`qc` 为位掩码：**0–2 位**对应发射率，**3–5 位**对应反照率，编码相同：

| 编码 | 含义 |
| ---- | ---- |
| 0 | 数据良好，未插值 |
| 1 | 线性插值 |
| 2 | 历史 8 天平均 |
| 3 | 历史月平均 |

[![2018 年 ET 与 GPP 年总量全球分布图](https://github.com/gee-hydro/gee_PML/raw/stable/doc/PML_V2_2018.png)](https://github.com/gee-hydro/gee_PML/blob/stable/doc/PML_V2_2018.png)

**图 3** 2018 年蒸散发（ET）与总初级生产力（GPP）年总量的空间分布。

### 模型变量

| 变量 | 说明 | 单位 |
| --- | --- | --- |
| `Tmax` | 日最高气温 | °C |
| `Tmin` | 日最低气温 | °C |
| `Tavg` | 日平均气温 | °C |
| `Pa` | 气压 | kPa |
| `U` | 10 米高度风速 | m/s |
| `q` | 比湿 | kg/kg |
| `Prcp` | 降水 | mm/d |
| `Rln` | 入射长波辐射 | W/m<sup>2</sup> |
| `Rs` | 入射短波太阳辐射 | W/m<sup>2</sup> |
| `Pi` | Prcp 与 Ei 之差 | mm/d |
| `Es_eq` | 平衡蒸发 | mm/d |
| `ET_water` | 水体、雪和冰的蒸发 | mm/d |
| `qc` | 反照率与地表发射率的质量标记 | - |

全球 CO2 数据：https://data.globalchange.gov/dataset/noaa-cmdl-co2_mm_gl

<img src="assets/readme/divider-3.svg" width="100%" alt="">

## 使用方法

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

### 数据下载

PML 产品是 GEE 中标准的 `ee.ImageCollection`，可以用面状 shapefile 裁剪所需区域。

- [将面状 shapefile 上传到 GEE](https://developers.google.com/earth-engine/importing)
- [从 GEE 导出数据](https://developers.google.com/earth-engine/exporting)

区域较小时，可把 `ee.ImageCollection` 转成一幅多波段 `ee.Image`，一次下载全部数据。区域较大时，需要按 `ee.ImageCollection` 逐景导出。[这里有一个小例子](https://code.earthengine.google.com/10ea4750eaae29097b118022fbf60a57)。

### 已知问题

- LAI 影像缺失导致 `PML_V2` 数据缺失：已修复
- 0.1° `PML_V2` 产品中 `ET_water` 的重采样有误（2021 年 8 月 25 日）

### 更新记录

- 2026-12-25：新增相互一致的 R 与 Python 版模型核心
- 2020-09-11：延长至 2020-05-24，Dongdong Kong
- 2019-08-02：延长至 2018 年

<img src="assets/readme/divider-4.svg" width="100%" alt="">

## 参考文献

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

## 许可

本仓库以 GPL2 许可发布，允许商业使用，但衍生作品的源代码必须始终开放，即使以网络服务的形式提供。

图像由 [`assets/src`](assets/src/build.py) 生成。

<a href="README.zh-CN.md">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo/logo-zh-dark.svg">
  <img src="assets/logo/logo-zh-light.svg" width="340" alt="PML_V2">
</picture>
</a>
