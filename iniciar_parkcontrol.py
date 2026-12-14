"""Punto de entrada de ParkControl 3.0 (lo usan los lanzadores y PyInstaller)."""
import sys

from parkcontrol_app.main import main

if __name__ == "__main__":
    sys.exit(main())
