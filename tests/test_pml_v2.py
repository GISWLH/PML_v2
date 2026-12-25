"""pytest tests/

The R comparison needs Rscript on PATH, or its location in the RSCRIPT variable.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "python"))
import pml_v2 as pml  # noqa: E402

RSCRIPT = os.environ.get("RSCRIPT") or shutil.which("Rscript")
REFERENCE = ["GPP", "Ec", "Ei", "Es", "ET_water"]


@pytest.fixture
def forcing():
    return pd.read_csv(HERE / "data" / "forcing.csv")


def messy_table(forcing):
    """What real tables contain: shuffled rows, mixed sites, gaps, LAI = 0, night, daily data."""
    d = forcing.copy()
    d["LE"] = 60.0
    d.loc[d.index[::17], "LAI"] = 0.0
    d.loc[d.index[5::41], "LAI"] = np.nan
    d.loc[d.index[7::53], "Prcp"] = np.nan
    d.loc[d.index[11::61], "Rs"] = 0.0
    d.loc[d.index[13::67], "Landcover"] = np.nan
    daily = d[d.site == "S05"].assign(site="daily")
    daily["Date"] = pd.date_range("2020-01-01", periods=len(daily)).strftime("%Y-%m-%d")
    dekad = d[d.site == "S10"].assign(site="dekad")
    dekad["Date"] = pd.date_range("2020-01-01", periods=len(dekad), freq="10D").strftime("%Y-%m-%d")
    return pd.concat([d, daily, dekad]).sample(frac=1, random_state=1).reset_index(drop=True)


@pytest.mark.parametrize("version", ["v2", "v1"])
def test_matches_published_gee_kernel(forcing, version):
    # Class 17, unclassified: the GEE kernel masks Ei, and so ET, but keeps Ec in V1. Here
    # the whole class is no data; test_land_cover_and_edge_cases covers it.
    forcing = forcing[forcing.Landcover != 17]
    ref = pd.read_csv(HERE / "data" / "reference_v015.csv")
    ref = ref[(ref.version == version) & (ref.site != "S17")]
    out = pml.pml_site(forcing, "rse2019", version)
    assert ref["Ec"].notna().sum() == 15 * 46 and ref["ET_water"].notna().sum() == 2 * 46
    for name in REFERENCE:
        np.testing.assert_allclose(out[name], ref[name], rtol=1e-8, atol=1e-10, err_msg=name)


@pytest.mark.skipif(not RSCRIPT, reason="Rscript not found")
@pytest.mark.parametrize("params", ["rse2019", "terra"])
@pytest.mark.parametrize("version", ["v2", "v1"])
def test_r_and_python_agree(forcing, tmp_path, params, version):
    table = messy_table(forcing)
    table.to_csv(tmp_path / "in.csv", index=False)
    subprocess.run([RSCRIPT, str(HERE / "run_site.R"), str(tmp_path / "in.csv"),
                    str(tmp_path / "r.csv"), params, version], check=True)
    r = pd.read_csv(tmp_path / "r.csv")
    py = pml.pml_site(pd.read_csv(tmp_path / "in.csv"), params, version)
    assert list(r.columns) == list(py.columns)
    assert (r["site"] == py["site"]).all() and (pd.to_datetime(r["Date"]) == py["Date"]).all()
    for name in py.columns[2:]:
        np.testing.assert_allclose(r[name], py[name], rtol=1e-9, atol=1e-12, err_msg=name)


def test_sites_are_independent_of_row_order(forcing):
    whole = pml.pml_site(messy_table(forcing)).sort_values(["site", "Date"])
    alone = pd.concat(pml.pml_site(d.sort_values("Date"))
                      for _, d in messy_table(forcing).groupby("site"))
    np.testing.assert_allclose(whole["ET"], alone["ET"], rtol=1e-12)


def test_land_cover_and_edge_cases(forcing):
    out = pml.pml_site(forcing).groupby("Landcover").ET.apply(lambda x: x.notna().all())
    assert out[[0, 15, 16]].all() and not out[17]           # water, snow, barren / unclassified
    bare = pml.pml_site(forcing[forcing.Landcover == 16].assign(LAI=0.0))
    assert (bare[["GPP", "Ec", "Ei"]] == 0).all().all() and bare["Es"].notna().all()
    night = pml.pml_site(forcing[forcing.Landcover == 1].assign(Rs=0.0))
    assert (night["GPP"] == 0).all() and night["ET"].notna().all()
    with pytest.raises(ValueError, match="whole IGBP codes"):
        pml.pml_site(forcing.assign(Landcover=5.86))


def test_soil_window_is_32_days():
    assert [pml.soil_window(d) for d in (1, 8, 10, 16, 40)] == [32, 4, 3, 2, 1]
    Pi, Es_eq = np.array([[1.0], [0.0]]), np.array([[1.0], [4.0]])
    assert pml.soil_fraction(Pi, Es_eq)[0] == pytest.approx(0.2)  # not mean(1, 0) = 0.5


def test_inverse_gc_recovers_model_conductance(forcing):
    d = forcing[forcing.Landcover.between(1, 14)].reset_index(drop=True)
    first = pml.pml_site(d)
    lam = 2500 - 2.2 * d.Tavg
    back = pml.pml_site(d.assign(LE=(first.Ec + first.Es) * lam / 86.4))
    np.testing.assert_allclose(back["Gc_inv"], first["Gc"], rtol=1e-6)
