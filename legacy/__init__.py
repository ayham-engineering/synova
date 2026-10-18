"""Retired code, kept so the record of what was tried is not erased.

`legacy.engine1` is the Ghose-Tyagi conditions engine that served as Engine 1
until 2026-10-19. It is no longer mounted in the shell and no live page
reaches it. Its tests still run (tests/legacy/), so the code stays honest
about what it does, but nothing here is a source of results the project
stands behind: the engine fails its date-waste consistency check and does
not close the mass balance (see docs/ENGINEERING_v2.md, cycle 22, and
docs/adr/0008-replace-engine-1-with-the-batch-kinetics-model.md).

Code inside keeps the vocabulary it was written in. Its "mechanistic yield
model" is the model the project's glossary no longer defines, and its
"date-waste validation target" is what the glossary now calls the
date-waste consistency check.
"""
