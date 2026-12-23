"""CLI entry point for the callisto-jupiter exporter.

Usage:
    callisto-jupiter            # run the daemon loop
    callisto-jupiter --once     # collect + push a single cycle, then exit
"""

from __future__ import annotations

import argparse
import logging
import sys

from . import __version__
from .agent import Agent, run
from .config import ConfigError, load_config

# sysexits.h EX_CONFIG: the unit sets RestartPreventExitStatus=78, so a broken
# configuration stops the service with a readable error instead of crashlooping
# every RestartSec forever.
EX_CONFIG = 78


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="callisto-jupiter", description=__doc__)
    parser.add_argument("--once", action="store_true", help="run a single collect+push cycle and exit")
    parser.add_argument("--version", action="version", version=f"callisto-jupiter {__version__}")
    args = parser.parse_args(argv)

    _setup_logging()

    try:
        config = load_config()
    except ConfigError as exc:
        print(f"configuration error: {exc}", file=sys.stderr)
        return EX_CONFIG

    if args.once:
        from .collectors import prime_cpu

        prime_cpu()
        agent = Agent(config)
        drained = agent.run_once()
        # The installer's check: ingest accepted something. A backlog left from
        # an outage (up to an hour of samples) is the service's to drain, not
        # a reason to fail an install or an update.
        return 0 if drained or agent.last_flushed > 0 else 2

    run(config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
