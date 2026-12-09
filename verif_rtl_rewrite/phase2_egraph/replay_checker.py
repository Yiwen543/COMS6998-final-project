#!/usr/bin/env python3
"""Re-elaborate original and emitted RTL and replay the archived proof."""
import argparse
from pathlib import Path

from rewriter import replay


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original",type=Path)
    parser.add_argument("certificate",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    replay(args.original.resolve(),args.certificate.resolve(),args.output.resolve())


if __name__=="__main__":
    main()
