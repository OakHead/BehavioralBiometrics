"""Load the same top-level modules as the Windows launcher in source builds."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'desktop'))
(HERE/'data').mkdir(exist_ok=True)
