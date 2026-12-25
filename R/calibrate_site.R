# Calibrate PML_V2 against observed ET with the SCE-UA optimiser in package rtop.
#
#   source("R/calibrate_site.R")
#   fit <- calibrate_pml(input, obs = input$ET_obs, landcover = 2)
#   out <- pml_site(input, params = fit$params)

local({
  file <- NULL
  for (f in sys.frames()) if (!is.null(f$ofile)) file <- f$ofile
  source(file.path(if (is.null(file)) "R" else dirname(file), "pml_v2.R"))
})

#' Nash-Sutcliffe efficiency, ignoring missing pairs
NSE <- function(sim, obs) {
  ok <- !is.na(sim) & !is.na(obs)
  1 - sum((sim[ok] - obs[ok])^2) / sum((obs[ok] - mean(obs[ok]))^2)
}

# Search range for evergreen broadleaf forest. gsx and hc are not calibrated in PML_V2.
CALIBRATION_RANGE <- data.frame(
  row.names = PARAM_NAMES[1:11],
  lower = c(0.030, 0.014, 10.00,  0.01, 0.40, 0.10, 0.68, 0.01, 0.01, 0.65, 3.50),
  upper = c(0.055, 0.030, 25.75, 46.37, 0.65, 1.00, 1.00, 0.17, 0.15, 1.49, 6.50))

#' Copy of a parameter table with new values for one land cover class
set_params <- function(params, landcover, values) {
  params <- pml_params(params)
  params[params$code == landcover, names(values)] <- values
  params
}

#' @param input     table for pml_site(), all rows treated as `landcover`
#' @param obs       observed ET [mm d-1], one value per row of `input`
#' @param landcover IGBP code of the class to calibrate
#' @param start     parameter set or table with the starting values
#' @param range     data.frame with columns lower and upper, one row per parameter
#' @return list with `params` (full table, ready for pml_site()), `values` and `NSE`
calibrate_pml <- function(input, obs, landcover = 2, start = "rse2019",
                          range = CALIBRATION_RANGE, maxn = 10000, optimiser = rtop::sceua) {
  input$Landcover <- landcover
  free <- rownames(range)
  first <- unlist(pml_params(start)[landcover + 1, free])
  first <- pmin(pmax(first, range$lower), range$upper)
  loss <- function(values) {
    names(values) <- free
    1 - NSE(pml_site(input, set_params(start, landcover, values))$ET, obs)
  }
  fit <- optimiser(OFUN = loss, pars = first, lower = range$lower, upper = range$upper,
                   maxn = maxn, kstop = 5, pcento = 0.01, ngs = 5, npg = 5, nps = 5, nspl = 5,
                   mings = 5, iniflg = 1, iprint = 0, iround = 3, peps = 0.0001)
  values <- setNames(fit$par, free)
  list(params = set_params(start, landcover, values), values = values, NSE = 1 - loss(values))
}
