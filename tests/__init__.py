"""Test package for agent_feature_flags.

Ensures the ``src/`` layout package is importable when the test suite is run
in place (e.g. ``python3 -m unittest discover -s tests``) without first
installing the package. When the package *is* installed, the already-importable
copy takes precedence and this path injection is harmless.
"""

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
