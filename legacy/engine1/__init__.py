"""Engine 1: predicted evidence (conditions and genotype side).

Kept in its own package, separate from engine2 - measured and predicted
evidence must never share a module (docs/ARCHITECTURE.md). ADR-0004
covers a related but distinct rule: the optimizer searches conditions
only, never jointly with a genotype edit.
"""
