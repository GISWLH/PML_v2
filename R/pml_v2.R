# PML_V2 evapotranspiration and GPP: model kernel and site driver.
#
# python/pml_v2.py is the same model with the same function names, inputs and
# outputs. Change both files together; tests/test_pml_v2.py compares them.
#
# Equations follow Zhang et al. (2019), doi:10.1016/j.rse.2018.12.031, and the
# published GEE kernel v0.1.5 (Copyright (c) 2019 Dongdong Kong, MIT license),
# https://github.com/gee-hydro/gee_PML/blob/stable/src/pkg_PMLV2_v0.1.5.js
#
# Base R only. Usage, from the repository root:
#   source("R/pml_v2.R")
#   out <- pml_site(read.csv("my_sites.csv"))

PARAM_NAMES <- c("Alpha", "Thelta", "m", "Am_25", "D0", "kQ", "kA", "S_sls",
                 "fER0", "VPDmin", "VPDmax", "gsx", "hc")

CP     <- 1.0164             # specific heat of air [J g-1 K-1]
KMAR   <- 0.40               # von Karman constant
ZOB    <- 15                 # reference height, above the canopy [m]
STEFAN <- 4.903e-9 / 0.0864  # Stefan-Boltzmann constant [W m-2 K-4]
LAIREF <- 5                  # reference LAI for vegetation cover
V1_PARAMS <- list(D0 = 0.7, kQ = 0.4488, kA = 0.7)  # PML_V1 uses constants here
Q50    <- 30                 # PML_V1: absorbed PAR when gs = gsx / 2 [W m-2]
SOIL_WINDOW_DAYS <- 32       # Zhang et al. (2019), Eq. S6

WATER <- 0; SNOW <- 15; UNCLASSIFIED <- 17

# parameters/ sits next to the folder of this file, wherever source() is called from
PARAM_DIR <- local({
  file <- NULL
  for (f in sys.frames()) if (!is.null(f$ofile)) file <- f$ofile
  if (is.null(file)) "parameters" else file.path(dirname(dirname(normalizePath(file))), "parameters")
})

#' Parameter table with one row per IGBP code 0-17 (0 = water, 17 = unclassified)
#' @param params "rse2019", "terra", or a data.frame with the same columns
pml_params <- function(params = "rse2019") {
  if (!is.data.frame(params))
    params <- read.csv(file.path(PARAM_DIR, paste0("pml_v2_", params, ".csv")))
  params <- as.data.frame(params)
  params <- params[order(params$code), ]
  if (!identical(as.integer(params$code), 0:17))
    stop("the parameter table needs one row for each code 0-17")
  params
}

#' Saturation vapour pressure [kPa] at temperature t [degC]
vapor_pressure <- function(t) 0.6108 * exp(17.27 * t / (t + 237.3))

#' VPD [kPa] from ea [kPa], or from specific humidity q [kg kg-1] and Pa [kPa]
vapor_pressure_deficit <- function(Tmax, Tmin, Pa = NULL, q = NULL, ea = NULL) {
  if (is.null(ea)) ea <- q * Pa / (0.622 + 0.378 * q)
  (vapor_pressure(Tmax) + vapor_pressure(Tmin)) / 2 - ea
}

#' Everything in PML that needs a single time step
#'
#' @param land    IGBP code, 0 = water and 17 = unclassified
#' @param co2     [umol mol-1]
#' @param Pa      air pressure [kPa]
#' @param U2      wind speed at 2 m [m s-1]
#' @param Tavg    [degC]
#' @param VPD     [kPa]
#' @param Rln,Rs  incoming long-wave and short-wave radiation [W m-2]
#' @param Prcp    [mm d-1]
#' @param Albedo,Emiss [0-1]
#' @param LAI     [m2 m-2]
#' @return a list. Es also needs earlier steps: see soil_fraction()
pml_step <- function(land, co2, Pa, U2, Tavg, VPD, Rln, Rs, Prcp, Albedo, Emiss, LAI,
                     params = "rse2019", version = "v2") {
  if (!version %in% c("v1", "v2")) stop("version must be 'v1' or 'v2'")
  code <- ifelse(land %in% 0:17, land, UNCLASSIFIED)
  p <- as.list(pml_params(params)[code + 1, PARAM_NAMES])
  if (version == "v1") p[names(V1_PARAMS)] <- V1_PARAMS

  water <- code == WATER | code == SNOW
  vegetated <- !water & code != UNCLASSIFIED
  LAI <- ifelse(vegetated, pmax(LAI, 0), NA)
  VPD <- pmax(VPD, 1e-3)

  # Radiation and air properties
  lam   <- 2500 - 2.2 * Tavg                               # latent heat [J g-1]
  rou_a <- 3846 * Pa / (Tavg + 273.15)                     # air density [g m-3]
  gama  <- CP * Pa / (0.622 * lam)                         # psychrometric constant [kPa K-1]
  slop  <- 4098 * vapor_pressure(Tavg) / (Tavg + 237.3)^2  # [kPa K-1]
  eps   <- slop / gama
  Rn    <- pmax((1 - Albedo) * Rs + Rln - Emiss * STEFAN * (Tavg + 273.15)^4, 0)
  PAR   <- pmax(0.45 * Rs, 0)

  # Canopy conductance Gc [m s-1] and GPP [gC m-2 d-1]
  fvpd_gc <- 1 / (1 + VPD / p$D0)
  if (version == "v2") {
    fvpd <- pmin(pmax((p$VPDmax - VPD) / (p$VPDmax - p$VPDmin), 0), 1)
    fT2  <- pmin(exp(0.031 * (Tavg - 25)) / (1 + exp(0.115 * (Tavg - 41))), 1)
    I    <- PAR * 4.57                                     # [umol m-2 s-1]
    Am   <- p$Am_25 * fT2
    P1   <- Am * p$Alpha * p$Thelta * I
    P2   <- Am * p$Alpha * I
    P3   <- Am * p$Thelta * co2
    P4   <- p$Alpha * p$Thelta * I * co2
    kL   <- p$kQ * LAI
    Ags  <- co2 * P1 / (p$kQ * (P2 + P4)) *
      (kL + log((P2 + P3 + P4) / (P2 + P3 * exp(kL) + P4)))
    Ags  <- ifelse(PAR > 0, Ags, ifelse(is.na(LAI), NA, 0))
    GPP  <- Ags * 1.0368 * fvpd                            # 1.0368 = 12 * 86400 / 1e6
    # The VPD constraint fvpd acts on GPP only (Eq. S19 and v0.1.5).
    Gc   <- p$m / co2 * Ags * 1.6 * fvpd_gc
    Gc   <- Gc * 1e-2 / (0.446 * (273 / (273 + Tavg)) * (Pa / 101.3))
  } else {
    GPP  <- rep(NA_real_, length(LAI))
    Gc   <- p$gsx / p$kQ * log((PAR + Q50) / (PAR * exp(-p$kQ * LAI) + Q50)) * fvpd_gc
  }
  Gc <- pmax(Gc, 1e-6)

  # Aerodynamic conductance Ga [m s-1]
  d   <- 0.64 * p$hc
  zom <- 0.13 * p$hc
  uz  <- log(67.8 * ZOB - 5.42) / 4.87 * U2
  Ga  <- uz * KMAR^2 / (log((ZOB - d) / zom) * log((ZOB - d) / (0.1 * zom)))

  # Transpiration Ec and equilibrium soil evaporation Es_eq [mm d-1]
  Tou     <- exp(-p$kA * LAI)
  LE_rad  <- eps * Rn * (1 - Tou)
  LE_aero <- rou_a * CP * Ga * VPD / gama
  W2mm    <- 86.4 / lam
  Ec      <- ifelse(LAI == 0, 0, (LE_rad + LE_aero) / (eps + 1 + Ga / Gc)) * W2mm
  LEs_eq  <- eps * Rn * Tou / (eps + 1)
  Es_eq   <- LEs_eq * W2mm

  # Interception Ei and throughfall Pi [mm d-1]
  fveg <- 1 - exp(-LAI / LAIREF)
  Pwet <- -log(1 - p$fER0) / p$fER0 * p$S_sls * LAI / fveg
  Ei   <- ifelse(Prcp < Pwet, fveg * Prcp,
                 fveg * Pwet + fveg * p$fER0 * (Prcp - Pwet))
  Ei   <- ifelse(LAI == 0, 0 * Prcp, Ei)
  Pi   <- Prcp - Ei

  # Penman potential evaporation, taken as actual for water, snow and ice
  Eeq      <- pmax(eps / (eps + 1) * Rn * W2mm, 1e-4)
  ET_pot   <- Eeq + gama / (slop + gama) * 6430 * (1 + 0.536 * U2) * VPD / lam
  ET_water <- ifelse(water, ET_pot, NA)

  list(GPP = GPP, Ec = Ec, Ei = Ei, Pi = Pi, Es_eq = Es_eq, Gc = Gc,
       ET_water = ET_water, ET_pot = ET_pot,
       # used by inverse_gc()
       Ga = Ga, eps = eps, LE_rad = LE_rad, LE_aero = LE_aero, LEs_eq = LEs_eq)
}

#' Number of steps, including the current one, that cover 32 days
soil_window <- function(step_days) max(1, round(SOIL_WINDOW_DAYS / step_days))

#' Soil wetness fraction from consecutive steps: sum(Pi) / sum(Es_eq), in 0-1
soil_fraction <- function(Pi, Es_eq) {
  Pi <- mean(Pi, na.rm = TRUE)
  Es_eq <- mean(Es_eq, na.rm = TRUE)
  if (is.na(Es_eq)) NA_real_ else if (Es_eq == 0) 0 else min(max(Pi / Es_eq, 0), 1)
}

#' ET = Ec + Ei + Es on land, ET_water on water, snow and ice
total_et <- function(Ec, Ei, Es, ET_water) ifelse(is.na(ET_water), Ec + Ei + Es, ET_water)

#' Canopy conductance [m s-1] inverted from observed latent heat flux LE [W m-2]
inverse_gc <- function(LE, step, fval_soil) {
  LEc <- LE - fval_soil * step$LEs_eq
  step$Ga * LEc / (step$LE_rad + step$LE_aero - LEc * (1 + step$eps))
}

#' Run PML on a table with one row per site and time step
#'
#' @param data data.frame with site (or ID), Date, Landcover, co2, Pa, U2, Tavg, Rln, Rs,
#'   Prcp, Albedo, Emiss, LAI, and either VPD or Tmax, Tmin and one of ea, q. If LE is
#'   given, Gc_inv is added. Rows may be in any order; each site keeps its own soil
#'   water window.
#' @param params "rse2019", "terra", or a parameter table
#' @param version "v2" or "v1"
#' @param window soil water window in steps. By default it covers 32 days at the site's
#'   own time step
pml_site <- function(data, params = "rse2019", version = "v2", window = NULL) {
  data <- as.data.frame(data)
  site <- if ("site" %in% names(data)) data$site else data$ID
  date <- as.Date(as.character(data$Date), tryFormats = c("%Y-%m-%d", "%Y/%m/%d"))
  land <- data$Landcover
  if (!all(land[!is.na(land)] %in% 0:17))
    stop("Landcover must hold whole IGBP codes from 0 to 17")
  VPD <- if ("VPD" %in% names(data)) data$VPD else
    vapor_pressure_deficit(data$Tmax, data$Tmin, data$Pa, q = data$q, ea = data$ea)

  step <- pml_step(land, data$co2, data$Pa, data$U2, data$Tavg, VPD, data$Rln, data$Rs,
                   data$Prcp, data$Albedo, data$Emiss, data$LAI, params, version)
  fval_soil <- rep(NA_real_, nrow(data))
  for (rows in split(seq_len(nrow(data)), site)) {
    rows <- rows[order(date[rows])]
    gaps <- as.numeric(diff(date[rows]))
    if (any(gaps == 0)) stop("site ", site[rows[1]], " has repeated dates")
    n <- if (!is.null(window)) window else if (length(gaps)) soil_window(median(gaps)) else 1
    for (i in seq_along(rows)) {
      w <- rows[max(1, i - n + 1):i]
      fval_soil[rows[i]] <- soil_fraction(step$Pi[w], step$Es_eq[w])
    }
  }

  step$Es <- step$Es_eq * fval_soil
  step$ET <- total_et(step$Ec, step$Ei, step$Es, step$ET_water)
  out <- data.frame(site = site, Date = date, Landcover = land,
                    step[c("GPP", "Ec", "Ei", "Es", "ET_water", "ET", "Gc", "ET_pot")])
  if ("LE" %in% names(data)) out$Gc_inv <- inverse_gc(data$LE, step, fval_soil)
  out
}
