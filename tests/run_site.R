# Used by test_pml_v2.py: Rscript run_site.R input.csv output.csv params version
args <- commandArgs(TRUE)
script <- sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE))
source(file.path(dirname(normalizePath(script)), "..", "R", "pml_v2.R"))
out <- pml_site(read.csv(args[1]), params = args[3], version = args[4])
num <- vapply(out, is.numeric, TRUE)
out[num] <- lapply(out[num], function(x) ifelse(is.na(x), "", formatC(x, digits = 17, format = "g")))
write.csv(out, args[2], row.names = FALSE, quote = FALSE)
