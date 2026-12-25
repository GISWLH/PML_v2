"""Write tests/data/forcing.csv: synthetic 8-day forcing, one site per IGBP class."""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(2019)
n, frames = 46, []
for land in range(18):
    doy = np.arange(n) * 8
    season = np.sin((doy - 100) / 365 * 2 * np.pi)
    Tavg = 12 + 14 * season + rng.normal(0, 2, n)
    Tmin, Tmax = Tavg - rng.uniform(3, 7, n), Tavg + rng.uniform(3, 9, n)
    es = sum(0.6108 * np.exp(17.27 * t / (t + 237.3)) for t in (Tmax, Tmin)) / 2
    frames.append(pd.DataFrame({
        "site": f"S{land:02d}", "Date": pd.Timestamp("2019-01-01") + pd.to_timedelta(doy, "D"),
        "Landcover": land, "co2": 410.0, "Pa": 95 + rng.uniform(-3, 3, n), "U2": rng.uniform(0.6, 4, n),
        "Tmax": Tmax, "Tmin": Tmin, "Tavg": Tavg, "ea": es * rng.uniform(0.2, 0.9, n),
        "Rln": 310 + 60 * season + rng.normal(0, 10, n), "Rs": 190 + 100 * season + rng.normal(0, 20, n),
        "Prcp": rng.gamma(0.5, 5, n) * (rng.random(n) > 0.3), "Albedo": rng.uniform(0.08, 0.3, n),
        "Emiss": rng.uniform(0.95, 0.99, n), "LAI": 2.2 + 1.9 * season + rng.uniform(0, 0.8, n)}))
out = pd.concat(frames)
out.to_csv(Path(__file__).parent / "data" / "forcing.csv", index=False, float_format="%.8g",
           lineterminator="\n")
