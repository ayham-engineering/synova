"""Fixtures shared by every suite in this repo.

Engine 2's reference data is read from paths given by environment
variables, and both the Engine 2 suite and the shell suite need them
pointed at the checked-in fixtures - the shell mounts Engine 2, so a
request through the shell reaches the same loader. The paths live in
tests/engine2/real_fixtures.py, which also says where each real fixture
came from, so that renaming a fixture is one edit rather than one per suite.
"""

from tests.engine2.real_fixtures import FIXTURES, REFERENCE_DATA_PATHS

ENGINE2_FIXTURES_DIR = str(FIXTURES)

ENGINE2_REFERENCE_DATA_PATHS = dict(REFERENCE_DATA_PATHS)
