# pac-man.py (at the root of your repository)
from src.ui import PacmanUI
import sys

if __name__ == "__main__":
    try:
        ui = PacmanUI()
        ui.run()
    except KeyboardInterrupt:
        sys.exit(1)
