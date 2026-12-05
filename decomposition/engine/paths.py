"""Data roots for the decomposer. DECOMP_DATA (default: a temporary directory) holds working data; nothing is required."""
import os, tempfile
from pathlib import Path

DATA_ROOT = Path(os.environ.get('DECOMP_DATA') or tempfile.gettempdir()) / 'decomposition-data'
HOME = Path.home()
REPO = Path(__file__).resolve().parent
