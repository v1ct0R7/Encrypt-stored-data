# One-command entry point of the replication package (the real work is in lab/).
#   sudo make pin && sudo make all      full re-run: environment, 120-run matrix, threat tests, analysis, paper
#   make rehearsal                      1-minute rehearsal without Docker/LUKS (needs PostgreSQL server binaries; results tagged "smoke")
#   make test                           self-test of the analysis code on SYNTHETIC data
.PHONY: all pin env demo perf threats analyze paper rehearsal test help
help all pin env demo perf threats analyze paper rehearsal test:
	$(MAKE) -C lab $@
