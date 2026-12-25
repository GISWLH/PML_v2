"""PML_V2 evapotranspiration and GPP: model kernel and site driver.

R/pml_v2.R is the same model with the same function names, inputs and outputs.
Change both files together; tests/test_pml_v2.py compares them.

Equations follow Zhang et al. (2019), doi:10.1016/j.rse.2018.12.031, and the
published GEE kernel v0.1.5 (Copyright (c) 2019 Dongdong Kong, MIT license),
https://github.com/gee-hydro/gee_PML/blob/stable/src/pkg_PMLV2_v0.1.5.js
"""
from pathlib import Path

import numpy as np
import pandas as pd

PARAM_DIR = Path(__file__).resolve().parents[1] / "parameters"
PARAM_NAMES = ["Alpha", "Thelta", "m", "Am_25", "D0", "kQ", "kA", "S_sls",
               "fER0", "VPDmin", "VPDmax", "gsx", "hc"]

CP = 1.0164                 # specific heat of air [J g-1 K-1]
KMAR = 0.40                 # von Karman constant
ZOB = 15.0                  # reference height, above the canopy [m]
STEFAN = 4.903e-9 / 0.0864  # Stefan-Boltzmann constant [W m-2 K-4]
LAIREF = 5.0                # reference LAI for vegetation cover
V1_PARAMS = {"D0": 0.7, "kQ": 0.4488, "kA": 0.7}  # PML_V1 uses constants here
Q50 = 30.0                  # PML_V1: absorbed PAR when gs = gsx / 2 [W m-2]
SOIL_WINDOW_DAYS = 32       # Zhang et al. (2019), Eq. S6

WATER, SNOW, UNCLASSIFIED = 0, 15, 17
FLUXES = ["GPP", "Ec", "Ei", "Es", "ET_water", "ET", "Gc"]


def pml_params(params="rse2019"):
    """Parameter table with one row per IGBP code 0-17 (0 = water, 17 = unclassified).

    `params` is "rse2019", "terra", or a table with the same columns.
    """
    if not isinstance(params, pd.DataFrame):
        params = pd.read_csv(PARAM_DIR / f"pml_v2_{params}.csv")
    params = params.sort_values("code").reset_index(drop=True)
    if list(params["code"]) != list(range(18)):
        raise ValueError("the parameter table needs one row for each code 0-17")
    return params


def vapor_pressure(t):
    """Saturation vapour pressure [kPa] at temperature t [degC]."""
    return 0.6108 * np.exp(17.27 * t / (t + 237.3))


def vapor_pressure_deficit(Tmax, Tmin, Pa=None, q=None, ea=None):
    """VPD [kPa] from ea [kPa], or from specific humidity q [kg kg-1] and Pa [kPa]."""
    if ea is None:
        ea = q * Pa / (0.622 + 0.378 * q)
    return (vapor_pressure(Tmax) + vapor_pressure(Tmin)) / 2 - ea


def pml_step(land, co2, Pa, U2, Tavg, VPD, Rln, Rs, Prcp, Albedo, Emiss, LAI,
             params="rse2019", version="v2"):
    """Everything in PML that needs a single time step. Arrays must broadcast.

    land    IGBP code, 0 = water and 17 = unclassified
    co2     [umol mol-1]     Pa   [kPa]     U2      wind at 2 m [m s-1]
    Tavg    [degC]           VPD  [kPa]     Rln, Rs incoming radiation [W m-2]
    Prcp    [mm d-1]         Albedo, Emiss [0-1]    LAI [m2 m-2]

    Returns a dict. Es also needs earlier steps: see soil_fraction().
    """
    land = np.asarray(land, dtype=float)
    known = np.isin(land, np.arange(18))
    code = np.where(known, land, UNCLASSIFIED).astype(int)
    table = pml_params(params)
    p = {n: table[n].to_numpy(dtype=float)[code] for n in PARAM_NAMES}
    if version == "v1":
        p.update(V1_PARAMS)
    elif version != "v2":
        raise ValueError("version must be 'v1' or 'v2'")

    water = (code == WATER) | (code == SNOW)
    vegetated = ~water & (code != UNCLASSIFIED)
    LAI = np.where(vegetated, np.maximum(LAI, 0.0), np.nan)
    VPD = np.maximum(VPD, 1e-3)

    with np.errstate(divide="ignore", invalid="ignore"):
        # Radiation and air properties
        lam = 2500.0 - 2.2 * Tavg                          # latent heat [J g-1]
        rou_a = 3846.0 * Pa / (Tavg + 273.15)              # air density [g m-3]
        gama = CP * Pa / (0.622 * lam)                     # psychrometric constant [kPa K-1]
        slop = 4098.0 * vapor_pressure(Tavg) / (Tavg + 237.3) ** 2  # [kPa K-1]
        eps = slop / gama
        Rn = np.maximum((1 - Albedo) * Rs + Rln - Emiss * STEFAN * (Tavg + 273.15) ** 4, 0.0)
        PAR = np.maximum(0.45 * Rs, 0.0)

        # Canopy conductance Gc [m s-1] and GPP [gC m-2 d-1]
        fvpd_gc = 1 / (1 + VPD / p["D0"])
        if version == "v2":
            fvpd = np.clip((p["VPDmax"] - VPD) / (p["VPDmax"] - p["VPDmin"]), 0.0, 1.0)
            fT2 = np.minimum(np.exp(0.031 * (Tavg - 25)) / (1 + np.exp(0.115 * (Tavg - 41))), 1.0)
            I = PAR * 4.57                                 # [umol m-2 s-1]
            Am = p["Am_25"] * fT2
            P1 = Am * p["Alpha"] * p["Thelta"] * I
            P2 = Am * p["Alpha"] * I
            P3 = Am * p["Thelta"] * co2
            P4 = p["Alpha"] * p["Thelta"] * I * co2
            kL = p["kQ"] * LAI
            Ags = co2 * P1 / (p["kQ"] * (P2 + P4)) * (
                kL + np.log((P2 + P3 + P4) / (P2 + P3 * np.exp(kL) + P4)))
            Ags = np.where(PAR > 0, Ags, np.where(np.isnan(PAR) | np.isnan(LAI), np.nan, 0.0))
            GPP = Ags * 1.0368 * fvpd                      # 1.0368 = 12 * 86400 / 1e6
            # The VPD constraint fvpd acts on GPP only (Eq. S19 and v0.1.5).
            Gc = p["m"] / co2 * Ags * 1.6 * fvpd_gc
            Gc = Gc * 1e-2 / (0.446 * (273 / (273 + Tavg)) * (Pa / 101.3))
        else:
            GPP = np.full(np.shape(LAI + PAR), np.nan)
            Gc = p["gsx"] / p["kQ"] * np.log(
                (PAR + Q50) / (PAR * np.exp(-p["kQ"] * LAI) + Q50)) * fvpd_gc
        Gc = np.maximum(Gc, 1e-6)

        # Aerodynamic conductance Ga [m s-1]
        d, zom = 0.64 * p["hc"], 0.13 * p["hc"]
        uz = np.log(67.8 * ZOB - 5.42) / 4.87 * U2
        Ga = uz * KMAR ** 2 / (np.log((ZOB - d) / zom) * np.log((ZOB - d) / (0.1 * zom)))

        # Transpiration Ec and equilibrium soil evaporation Es_eq [mm d-1]
        Tou = np.exp(-p["kA"] * LAI)
        LE_rad = eps * Rn * (1 - Tou)
        LE_aero = rou_a * CP * Ga * VPD / gama
        W2mm = 86.4 / lam
        Ec = np.where(LAI == 0, 0.0, (LE_rad + LE_aero) / (eps + 1 + Ga / Gc)) * W2mm
        LEs_eq = eps * Rn * Tou / (eps + 1)
        Es_eq = LEs_eq * W2mm

        # Interception Ei and throughfall Pi [mm d-1]
        fveg = 1 - np.exp(-LAI / LAIREF)
        Pwet = -np.log(1 - p["fER0"]) / p["fER0"] * p["S_sls"] * LAI / fveg
        Ei = np.where(Prcp < Pwet, fveg * Prcp,
                      fveg * Pwet + fveg * p["fER0"] * (Prcp - Pwet))
        Ei = np.where(LAI == 0, 0.0 * Prcp, Ei)
        Pi = Prcp - Ei

        # Penman potential evaporation, taken as actual for water, snow and ice
        Eeq = np.maximum(eps / (eps + 1) * Rn * W2mm, 1e-4)
        ET_pot = Eeq + gama / (slop + gama) * 6430 * (1 + 0.536 * U2) * VPD / lam
        ET_water = np.where(water, ET_pot, np.nan)

    return {"GPP": GPP, "Ec": Ec, "Ei": Ei, "Pi": Pi, "Es_eq": Es_eq, "Gc": Gc,
            "ET_water": ET_water, "ET_pot": ET_pot,
            # used by inverse_gc()
            "Ga": Ga, "eps": eps, "LE_rad": LE_rad, "LE_aero": LE_aero, "LEs_eq": LEs_eq}


def soil_window(step_days):
    """Number of steps, including the current one, that cover 32 days."""
    return max(1, round(SOIL_WINDOW_DAYS / step_days))


def soil_fraction(Pi, Es_eq):
    """Soil wetness fraction from stacked steps (axis 0): sum(Pi) / sum(Es_eq), in 0-1."""
    with np.errstate(divide="ignore", invalid="ignore"):
        Pi, Es_eq = (np.nansum(x, axis=0) / np.sum(~np.isnan(x), axis=0) for x in (Pi, Es_eq))
        return np.where(Es_eq == 0, 0.0, np.clip(Pi / Es_eq, 0.0, 1.0))


def total_et(Ec, Ei, Es, ET_water):
    """ET = Ec + Ei + Es on land, ET_water on water, snow and ice."""
    return np.where(np.isnan(ET_water), Ec + Ei + Es, ET_water)


def inverse_gc(LE, step, fval_soil):
    """Canopy conductance [m s-1] inverted from observed latent heat flux LE [W m-2]."""
    LEc = LE - fval_soil * step["LEs_eq"]
    with np.errstate(divide="ignore", invalid="ignore"):
        return step["Ga"] * LEc / (step["LE_rad"] + step["LE_aero"] - LEc * (1 + step["eps"]))


def pml_site(data, params="rse2019", version="v2", window=None):
    """Run PML on a table with one row per site and time step.

    Columns: site (or ID), Date, Landcover, co2, Pa, U2, Tavg, Rln, Rs, Prcp, Albedo,
    Emiss, LAI, and either VPD or Tmax, Tmin and one of ea, q. If LE is given, Gc_inv
    is added. Rows may be in any order; each site keeps its own soil water window.
    `window` is in steps. By default it covers 32 days at the site's own time step.
    """
    data = data.reset_index(drop=True)
    site = data["site" if "site" in data else "ID"]
    date = pd.to_datetime(data["Date"])
    x = {c: data[c].to_numpy(dtype=float) for c in
         ["co2", "Pa", "U2", "Tavg", "Rln", "Rs", "Prcp", "Albedo", "Emiss", "LAI"]}
    land = data["Landcover"].to_numpy(dtype=float)
    if not np.isin(land[~np.isnan(land)], np.arange(18)).all():
        raise ValueError("Landcover must hold whole IGBP codes from 0 to 17")
    if "VPD" in data:
        VPD = data["VPD"].to_numpy(dtype=float)
    else:
        humidity = "ea" if "ea" in data else "q"
        VPD = vapor_pressure_deficit(data["Tmax"].to_numpy(dtype=float),
                                     data["Tmin"].to_numpy(dtype=float), x["Pa"],
                                     **{humidity: data[humidity].to_numpy(dtype=float)})

    step = pml_step(land, VPD=VPD, params=params, version=version, **x)
    fval_soil = np.full(len(data), np.nan)
    for rows in data.groupby(site, sort=False).indices.values():
        rows = rows[np.argsort(date.to_numpy()[rows], kind="stable")]
        gaps = np.diff(date.to_numpy()[rows]) / np.timedelta64(1, "D")
        if (gaps == 0).any():
            raise ValueError(f"site {site[rows[0]]} has repeated dates")
        n = window or (soil_window(np.median(gaps)) if len(gaps) else 1)
        for i in range(len(rows)):
            w = rows[max(0, i - n + 1):i + 1]
            fval_soil[rows[i]] = soil_fraction(step["Pi"][w], step["Es_eq"][w])

    out = pd.DataFrame({"site": site, "Date": date, "Landcover": data["Landcover"]})
    step["Es"] = step["Es_eq"] * fval_soil
    step["ET"] = total_et(step["Ec"], step["Ei"], step["Es"], step["ET_water"])
    for name in FLUXES + ["ET_pot"]:
        out[name] = step[name]
    if "LE" in data:
        out["Gc_inv"] = inverse_gc(data["LE"].to_numpy(dtype=float), step, fval_soil)
    return out


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description="Run PML_V2 on a site table (CSV).")
    cli.add_argument("input")
    cli.add_argument("output")
    cli.add_argument("--params", default="rse2019", choices=["rse2019", "terra"])
    cli.add_argument("--version", default="v2", choices=["v1", "v2"])
    a = cli.parse_args()
    pml_site(pd.read_csv(a.input), a.params, a.version).to_csv(a.output, index=False)
