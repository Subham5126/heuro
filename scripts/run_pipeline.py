"""Convenience wrapper to run the full Heuro pipeline."""

from heuro.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["run-all"]))
