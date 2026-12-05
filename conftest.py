"""Root conftest: make sure the v2 project root (not original/) is on sys.path."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
