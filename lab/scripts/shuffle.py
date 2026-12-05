#!/usr/bin/env python3
"""Deterministic shuffle of stdin lines. usage: shuffle.py <seed-string>
A seeded random run order removes time-drift bias (thermal throttling, noisy neighbours)
while keeping the order reproducible for the replication package."""
import random
import sys

seed = sys.argv[1] if len(sys.argv) > 1 else "0"
lines = [ln.rstrip("\n") for ln in sys.stdin if ln.strip()]
random.Random(seed).shuffle(lines)
print("\n".join(lines))
