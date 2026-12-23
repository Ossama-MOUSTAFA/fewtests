#!/usr/bin/env python3
"""Starts the tool. It is in skills/test-option-combinations/scripts, so that AI agents can install it in one piece."""
import runpy, sys
from pathlib import Path

folder = Path(__file__).resolve().parent / 'skills' / 'test-option-combinations' / 'scripts'
sys.path.insert(0, str(folder))
runpy.run_path(str(folder / 'fewtests.py'), run_name='__main__')
