#!/usr/bin/env python3
"""Convenience entry point. Equivalent to ``python -m dcf_csma``.

Examples:
    py main.py scenario
    py main.py deterministic data/scenario1.txt
    py main.py random --seed 0
"""

from dcf_csma.cli import main

if __name__ == "__main__":
    main()
