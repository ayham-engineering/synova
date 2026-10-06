# Render robusntess.Rmd (sic) unmodified and write the objects it creates to
# CSV. Values are serialised as upstream computed them; nothing is derived
# here. Called by reproduce_robustness.sh, which sets up ~/data/data.rds.
args <- commandArgs(trailingOnly = TRUE)
upstream <- args[1]
out <- args[2]
fakehome <- args[3]

env <- new.env()
rmarkdown::render(
  file.path(upstream, "scripts", "robusntess.Rmd"),
  output_dir = file.path(fakehome, "render"),
  intermediates_dir = file.path(fakehome, "render"),
  knit_root_dir = fakehome, envir = env, quiet = TRUE
)

# df_R keeps only replicate-1 rows by the end of the script; mean_R there is
# already the mean over replicates.
r <- as.data.frame(env$df_R)
r <- r[order(r$strain, r$phenotypes), c("strain", "phenotypes", "mean_R", "sem_R", "mean_v")]
names(r) <- c("strain", "phenotype", "mean_R", "sem_R", "m")
write.csv(r, file.path(out, "trivellin_robustness_upstream.csv"), row.names = FALSE)

reps <- as.data.frame(env$df_mean)
reps <- reps[order(reps$strain, reps$phenotypes, reps$replicate),
             c("strain", "phenotypes", "replicate", "mean", "stdev")]
names(reps)[2] <- "phenotype"
write.csv(reps, file.path(out, "trivellin_robustness_upstream_replicates.csv"), row.names = FALSE)

writeLines(capture.output(sessionInfo()), file.path(out, "sessionInfo.txt"))
