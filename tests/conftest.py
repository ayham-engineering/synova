"""Fixtures shared by every suite in this repo.

Engine 2's reference data is read from paths given by environment
variables, and both the Engine 2 suite and the shell suite need them
pointed at the checked-in fixtures - the shell mounts Engine 2, so a
request through the shell reaches the same loader. The paths live here so
that renaming a fixture is one edit rather than one per suite.
"""

import os

ENGINE2_FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "engine2", "fixtures")

ENGINE2_REFERENCE_DATA_PATHS = {
    "ENGINE2_R64_PATH": os.path.join(ENGINE2_FIXTURES_DIR, "r64_annotation.csv"),
    "ENGINE2_GAF_PATH": os.path.join(ENGINE2_FIXTURES_DIR, "sgd_annotation.gaf"),
    "ENGINE2_CATALOG_PATH": os.path.join(ENGINE2_FIXTURES_DIR, "literature_catalog.csv"),
}
