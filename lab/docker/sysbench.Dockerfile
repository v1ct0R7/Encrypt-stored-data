# Load generator for MariaDB. Built from the pinned Ubuntu digest (see config/pinned_versions.env).
# The installed sysbench version is recorded in results/env.txt by scripts/collect_env.sh.
ARG BASE=ubuntu:24.04
FROM ${BASE}
RUN apt-get update \
 && apt-get install -y --no-install-recommends sysbench \
 && rm -rf /var/lib/apt/lists/*
