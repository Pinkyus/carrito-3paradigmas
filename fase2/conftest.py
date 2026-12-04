"""Deja `fase2/` en sys.path para que los tests importen `src.*`."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
