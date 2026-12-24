#!/usr/bin/env python3
"""opsledger is now part of supra: `supra order split|ask|score|intake`. This forwarder goes in the next release."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # a checkout; an install finds supra itself
from supra.asks import *  # noqa: E402,F401,F403
from supra.asks import main as _main  # noqa: E402


def main(argv=None):
    print("opsledger: replaced by `supra order split|ask|score|intake`; this name goes in the next release", file=sys.stderr)
    os.environ.setdefault("OPSLEDGER_DIR", "ops")  # where this tool always kept its files
    return _main(argv)


if __name__ == "__main__":
    sys.exit(main())
