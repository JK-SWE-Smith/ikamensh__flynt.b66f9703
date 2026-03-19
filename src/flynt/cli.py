"""This module parses the command line arguments and passes them to flynt.api.fstringify."""

import argparse
import logging
import os
import sys
import warnings
from typing import List, Optional

from flynt import __version__
from flynt.api import fstringify, fstringify_code
from flynt.state import State
from flynt.utils.pyproject_finder import find_pyproject_toml, parse_pyproject_toml


def main():
    return sys.exit(run_flynt_cli())


def run_flynt_cli(arglist: Optional[List[str]]=None) -> int:
    """"""
    parser = argparse.ArgumentParser(
        description="Flynt - Convert string format to f-strings"
    )
    parser.add_argument(
        "paths",
        nargs="*",
        default=["."],
        help="Files or directories to process (default: .)",
    )
    parser.add_argument(
        "-a", "--aggressive",
        action="store_true",
        help="Make more aggressive conversions",
    )
    parser.add_argument(
        "-s", "--dry-run",
        action="store_true",
        help="Don't write any changes",
    )
    parser.add_argument(
        "-t", "--stdout",
        action="store_true",
        help="Print changes to stdout",
    )
    parser.add_argument(
        "-l", "--line-length",
        type=int,
        default=88,
        help="Set line length (default: 88)",
    )
    parser.add_argument(
        "--no-multiline",
        action="store_true",
        help="Don't convert multi-line strings",
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress output",
    )
    parser.add_argument(
        "--transform-concats",
        action="store_true",
        help="Transform string concatenations",
    )
    parser.add_argument(
        "--transform-format",
        action="store_true",
        help="Transform .format() calls",
    )
    parser.add_argument(
        "--transform-joins",
        action="store_true",
        help="Transform string joins",
    )
    parser.add_argument(
        "--transform-percent",
        action="store_true",
        help="Transform %% formatting",
    )
    parser.add_argument(
        "-r", "--report",
        action="store_true",
        help="Print a conversion report",
    )
    parser.add_argument(
        "-n", "--notebook",
        action="store_true",
        help="Process Jupyter notebooks",
    )
    parser.add_argument(
        "--pyproject",
        action="store_true",
        help="Search for pyproject.toml and read config from it",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=__version__,
    )

    args = parser.parse_args(arglist)

    # Check for pyproject.toml and load config if requested
    if args.pyproject:
        pyproject_path = find_pyproject_toml()
        if pyproject_path:
            config = parse_pyproject_toml(pyproject_path)
            # Merge pyproject config with args (args take precedence)
            if config:
                if hasattr(config, 'get') and config.get('flynt'):
                    flynt_config = config['flynt']
                    if not args.aggressive and flynt_config.get('aggressive'):
                        args.aggressive = flynt_config['aggressive']
                    if not args.dry_run and flynt_config.get('dry-run'):
                        args.dry_run = flynt_config['dry-run']
                    if flynt_config.get('line-length') and args.line_length == 88:
                        args.line_length = flynt_config['line-length']
                    if not args.no_multiline and flynt_config.get('multiline') is not None:
                        args.no_multiline = not flynt_config['multiline']
                    if not args.quiet and flynt_config.get('quiet') is not None:
                        args.quiet = flynt_config['quiet']
                    if not args.transform_concats and flynt_config.get('transform-concats'):
                        args.transform_concats = flynt_config['transform-concats']
                    if not args.transform_format and flynt_config.get('transform-format'):
                        args.transform_format = flynt_config['transform-format']
                    if not args.transform_joins and flynt_config.get('transform-joins'):
                        args.transform_joins = flynt_config['transform-joins']
                    if not args.transform_percent and flynt_config.get('transform-percent'):
                        args.transform_percent = flynt_config['transform-percent']

    state = state_from_args(args)

    # Run fstringify on the paths
    try:
        fstringify(args.paths, state=state)
    except Exception as e:
        logging.error(f"Error processing files: {e}")
        return 1

    return 0


def state_from_args(args) -> State:
    return State(
        aggressive=args.aggressive,
        dry_run=args.dry_run,
        stdout=args.stdout,
        len_limit=args.line_length,
        multiline=(not args.no_multiline),
        quiet=args.quiet or args.stdout,
        transform_concat=args.transform_concats,
        transform_format=args.transform_format,
        transform_join=args.transform_joins,
        transform_percent=args.transform_percent,
        report=args.report,
        process_notebooks=args.notebook,
    )
