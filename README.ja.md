<img src="assets/readme/hero.svg" width="100%" alt="PML_V2の抽象画。横の掻き跡は陸と水、縦の引き上げは水蒸気、6つの色面は放射と5つのフラックスを表す。">

<div align="center">

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

</div>

# GEE 版 Penman-Monteith-Leuning 蒸発散モデル

> 公開しているのはモデルのコア部分のコードのみで、それ以外は非公開になりました。共同研究などのご相談は Dongdong Kong 氏までお願いします：https://github.com/kongdd

Penman-Monteith-Leuning モデル（`PML_V1`）は *Leuning et al. (2008)* が提案し、*Zhang et al. (2010, 2016)* が改良したモデルです。蒸発散を、植生の蒸散（Ec）、土壌からの直接蒸発（Es）、植生が遮断した降水の蒸発（Ei）の3つに分けます。

`PML_V2` は *Gan et al. (2018)* と *Zhang et al. (2019)* が開発しました。群落コンダクタンスの理論によって、蒸発散と総一次生産を結合しています。どちらの版も解像度は500 m・8日で、南緯60度から北緯90度までを対象とします。モデルは Google Earth Engine（GEE）上で動作します。

<img src="assets/readme/divider-1.svg" width="100%" alt="">

## モデル構成

<a href="assets/readme/architecture-ja-light.svg">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/architecture-ja-dark.svg">
  <img src="assets/readme/architecture-ja-light.svg" width="100%" alt="等角投影の構成図。5本の入力スクリプト、時刻の対応づけ、モデルのコア、6つの出力バンド、トレンドと出力のツール。">
</picture>
</a>

**図1** `PML_V2` のデータの流れ。中身の詰まったブロックは、このリポジトリにあるコードです。ガラスの部屋はモデルのコアで、[公開版 v0.1.5 のソース](https://github.com/gee-hydro/gee_PML/blob/stable/src/pkg_PMLV2_v0.1.5.js)に基づいて描いています。その [R版とPython版](#r版とpython版)はこのリポジトリにあります。[元のフローチャート](https://github.com/gee-hydro/gee_PML/blob/stable/doc/Figure1_flowchart_of_PML_V2.svg)もあります。

<img src="assets/readme/process-ja.svg" width="100%" alt="2枚組の3Dイラスト。(a) 大気・樹冠・土壌・水面の間での炭素と水の結合。(b) タイルの台座に載った風景で、降水、放射、光合成、4種類の蒸発を示す。">

**図2** `PML_V2` のコアの中で起きるプロセス（公開版 v0.1.5 のソースに基づく）。(a) 光合成（GPP）が群落コンダクタンス（Gc）を決め、Gcが蒸散（Ec）を決めるため、炭素と水は同時に解かれます。(b) 樹冠は純放射（Rn）をさえぎり、割合τの分が土壌に届きます。遮断されずに残った降水（Pi）が土壌蒸発（Es）を制限します。

| スクリプト | エクスポート | データ元 | 延長期間 |
| --- | --- | --- | --- |
| [`filterGLDAS.js`](filterGLDAS.js) | `GLDAS` | `NASA/GLDAS/V021/NOAH/G025/T3H` | 2021-05-09 ～ 2022-11-10 |
| [`filterAlbedo.js`](filterAlbedo.js) | `Albedo` | `MODIS/006/MCD43A3` | 2021-02-10 ～ 2022-11-23 |
| [`filterLAI.js`](filterLAI.js) | `LAI` | `MODIS/006/MCD15A3H` | 2019-09-06 ～ 2022-11-21 |
| [`filterEmiss.js`](filterEmiss.js) | `Emiss` | `MODIS/006/MOD11A2` | 2021-06-02 ～ 2022-11-18 |
| [`filterLand.js`](filterLand.js) | `Land` | `MODIS/006/MCD12Q1` | 2021年と2022年（最新版を流用） |

| パッケージ | 役割 |
| --- | --- |
| [`pkg_agg.js`](function/pkg_agg.js) | GLDAS、アルベド、LAIを8日単位に集約 |
| [`pkg_join.js`](function/pkg_join.js) | 画像コレクションを時刻で対応づけ |
| [`pkg_movmean.js`](function/pkg_movmean.js) | 画像コレクションの移動平均 |
| [`pkg_trend.js`](function/pkg_trend.js) | 線形トレンドとt値 |
| [`pkg_export.js`](function/pkg_export.js) | Drive、Cloud Storage、GEE assetへ出力（全体または分割） |

## R版とPython版

`PML_V2` のコアには、R版とPython版もあります。両者の結果は一致し、公開済みのGEE版 v0.1.5 を再現します。[確認内容と変更点（英語）](docs/r-python-consistency.md)。

| ファイル | 内容 |
| --- | --- |
| [`python/pml_v2.py`](python/pml_v2.py)、[`R/pml_v2.R`](R/pml_v2.R) | モデルのコアと地点計算。関数は両方で同じ |
| [`python/pml_grid.py`](python/pml_grid.py) | GeoTIFF格子での計算と、NetCDFからのLAIの準備 |
| [`R/calibrate_site.R`](R/calibrate_site.R) | 観測ETによるパラメータの較正（`rtop` が必要） |
| [`parameters/`](parameters) | IGBP分類ごとのパラメータ：`rse2019`（論文の値、既定）と `terra` |
| [`tests/`](tests) | R、Python、GEEのコアを比較 |

```sh
# Site table, Python
python python/pml_v2.py tests/data/forcing.csv out.csv

# Site table, R
Rscript -e 'source("R/pml_v2.R"); write.csv(pml_site(read.csv("tests/data/forcing.csv")), "out.csv")'

# GeoTIFF grids, Python
python python/pml_grid.py run --land landcover.tif --water-code 17 --co2 415 \
    --lai-dir LAI_tif --meteo-dir GLDAS_tif --surface-dir MODIS_tif --out-dir PML_tif
```

格子の入力は1時期につき1ファイルで、ファイル名に `YYYYMMDD` の日付を含めます。出力の格子は土地被覆ファイルに合わせ、格子が異なる入力はそこへリサンプリングします。

| 入力 | バンド（順番どおり） |
| --- | --- |
| 土地被覆 | IGBPコード。MCD12Q1 v6 では水域が17なので `--water-code 17` を指定 |
| LAI | LAI |
| 気象 | Tmax、Tmin、Tavg、Pa、U2、q、Prcp、Rln、Rs |
| 地表面 | Albedo、Emiss |
| **出力** | GPP、Ec、Ei、Es、ET_water、ET、LAI |

単位は[モデルの変数](#モデルの変数)と同じです。ただし風速 `U2` は高さ2 mの値です。

<img src="assets/readme/divider-2.svg" width="100%" alt="">

## データプロダクト

**表1** `PML_V1` と `PML_V2` のバンド。`PML_V1` にはGPPがなく、ほかは共通です。***注：現在利用できるのは PML_V1 のみです。***

|  | バンド | 単位 | スケール | 説明 |
| --- | --- | --- | --- | --- |
| <img src="assets/readme/band-gpp.svg" width="32" alt=""> | `GPP` | gC&nbsp;m<sup>-2</sup>&nbsp;d<sup>-1</sup> | 0.01 | 総一次生産 |
| <img src="assets/readme/band-ec.svg" width="32" alt=""> | `Ec` | mm&nbsp;d<sup>-1</sup> | 0.01 | 植生の蒸散 |
| <img src="assets/readme/band-es.svg" width="32" alt=""> | `Es` | mm&nbsp;d<sup>-1</sup> | 0.01 | 土壌蒸発 |
| <img src="assets/readme/band-ei.svg" width="32" alt=""> | `Ei` | mm&nbsp;d<sup>-1</sup> | 0.01 | 樹冠遮断蒸発 |
| <img src="assets/readme/band-et_water.svg" width="32" alt=""> | `ET_water` | mm&nbsp;d<sup>-1</sup> | 0.01 | 水面・雪・氷の蒸発。ペンマン式の蒸発散量を実蒸発量とみなす |
| <img src="assets/readme/band-qc.svg" width="32" alt=""> | `qc` | - | - | アルベドと射出率の補間フラグ |

`qc` はビットマスクです。**ビット0～2** が射出率、**ビット3～5** がアルベドを表し、値の意味は共通です。

| 値 | 意味 |
| -- | ---- |
| 0 | 良好、補間なし |
| 1 | 線形補間 |
| 2 | 過去の8日平均で補間 |
| 3 | 過去の月平均で補間 |

[![2018年のETとGPPの年間合計を示す世界地図](https://github.com/gee-hydro/gee_PML/raw/stable/doc/PML_V2_2018.png)](https://github.com/gee-hydro/gee_PML/blob/stable/doc/PML_V2_2018.png)

**図3** 2018年の蒸発散量（ET）と総一次生産（GPP）の年間合計。

### モデルの変数

| 変数 | 説明 | 単位 |
| --- | --- | --- |
| `Tmax` | 日最高気温 | °C |
| `Tmin` | 日最低気温 | °C |
| `Tavg` | 日平均気温 | °C |
| `Pa` | 気圧 | kPa |
| `U` | 高度10 mの風速 | m/s |
| `q` | 比湿 | kg/kg |
| `Prcp` | 降水量 | mm/d |
| `Rln` | 下向き長波放射 | W/m<sup>2</sup> |
| `Rs` | 下向き短波日射 | W/m<sup>2</sup> |
| `Pi` | PrcpとEiの差 | mm/d |
| `Es_eq` | 平衡蒸発量 | mm/d |
| `ET_water` | 水面・雪・氷の蒸発 | mm/d |
| `qc` | アルベドと地表面射出率の品質フラグ | - |

全球CO2データ：https://data.globalchange.gov/dataset/noaa-cmdl-co2_mm_gl

<img src="assets/readme/divider-3.svg" width="100%" alt="">

## 使い方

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

### データのダウンロード

PMLのプロダクトはGEE標準の `ee.ImageCollection` です。ポリゴンのシェープファイルで必要な地域を切り出せます。

- [ポリゴンのシェープファイルをGEEにアップロードする](https://developers.google.com/earth-engine/importing)
- [GEEからデータをエクスポートする](https://developers.google.com/earth-engine/exporting)

狭い地域なら、`ee.ImageCollection` を1枚のマルチバンド `ee.Image` に変換すると、まとめてダウンロードできます。広い地域では `ee.ImageCollection` のまま1枚ずつ出力してください。[簡単な例はこちら](https://code.earthengine.google.com/10ea4750eaae29097b118022fbf60a57)。

### 既知の問題

- LAI画像の欠落による `PML_V2` データの欠損：修正済み
- 0.1度版 `PML_V2` で `ET_water` のリサンプリングが正しくない（2021年8月25日）

### 更新履歴

- 2026-12-25：互いに一致するR版とPython版のコアを追加
- 2020-09-11：2020-05-24まで延長、Dongdong Kong
- 2019-08-02：2018年まで延長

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

## ライセンス

このリポジトリはGPL2ライセンスで公開しています。商用利用は可能ですが、派生物のソースコードは、Webサービスとして提供する場合も常に公開する必要があります。

画像は [`assets/src`](assets/src/build.py) で生成しています。

<a href="README.ja.md">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo/logo-ja-dark.svg">
  <img src="assets/logo/logo-ja-light.svg" width="340" alt="PML_V2">
</picture>
</a>
