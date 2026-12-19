"""Reject command-line arguments for pipeline scripts that take none."""
import argparse
from pathlib import Path


def reject_arguments(script, description):
    parser = argparse.ArgumentParser(prog=Path(script).name, description=description)
    parser.parse_args()
