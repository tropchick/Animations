"""Run from any directory. No project supplied by the user is imported as Python."""

from pathlib import Path
import os, sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from haunt.cli import main

if __name__ == "__main__":
    main()
