"""Compatibility entry point for running DAWN from a source checkout."""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
main = importlib.import_module("dawn.cli").main


if __name__ == "__main__":
    raise SystemExit(main())
