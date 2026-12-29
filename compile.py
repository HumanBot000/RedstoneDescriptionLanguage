"""Source -> netlist -> cells -> placement -> routing."""
import argparse
import contextlib
import os
import sys
import time
from pathlib import Path

import build_routing

# Before the routing imports below. Importing this module only removes an outdated
# build; running it as a script also creates a new one.
if __name__ == "__main__":
    _flags = set(sys.argv[1:])
    if "--pure" in _flags:
        build_routing.remove_build()
    elif not _flags & {"-h", "--help"}:
        build_routing.prepare(build="--no-build" not in _flags, force="--rebuild" in _flags)
else:
    build_routing.prepare(build=False)

from analyzer import analyze
from netlist_builder import build_netlist
from cells.mapping import map_netlist
from emitter import build_blocks, export_litematic
from lexer import lex
from parser import Parser
from placement.levelize import levelize
from placement.placer import place
from routing.grid import Grid
from routing.router import RoutingError, route
from placement import placer
ATTEMPTS = 10
MIN_CHANNEL = 2
# A size that does not fit makes nets rip each other up until the router gives up, so trial layouts give up much earlier than the initial one.
TRIAL_ATTEMPTS_PER_NET = 5


def try_layout(netlist, cells, spacing: int, channels: list[int], **router_options):
    origins = place(netlist, cells, spacing=spacing, channels=channels)
    grid = Grid(netlist, cells, origins)
    return origins, route(netlist, cells, origins, grid, **router_options)


def find_initial_layout(netlist, cells, gap_count: int):
    for attempt in range(ATTEMPTS):
        spacing = 2 + attempt
        channels = [placer.CHANNEL_LENGTH + 2 * attempt] * gap_count
        try:
            return spacing, channels, try_layout(netlist, cells, spacing, channels)
        except RoutingError as error:
            print(f"spacing={spacing}, channels={channels}: {error}")
    raise RoutingError(f"Not routable after {ATTEMPTS} attempts")


def shrink_channels(netlist, cells, spacing: int, channels: list[int], layout):
    """Shrink one gap at a time to the smallest size that still routes."""
    for gap, current in enumerate(channels):
        for size in range(MIN_CHANNEL, current):
            candidate = [*channels[:gap], size, *channels[gap + 1:]]
            print(f"Trying channels={candidate}", flush=True)
            try:
                layout = try_layout(netlist, cells, spacing, candidate,
                                    attempts_per_net=TRIAL_ATTEMPTS_PER_NET)
            except RoutingError:
                continue
            channels = candidate
            break
    return channels, layout


def compile_source(source: str, shrink: bool = True):
    tokens = lex(source)
    syntax_tree = Parser(tokens).parse()
    print(syntax_tree)
    analyze(syntax_tree)
    netlist = build_netlist(syntax_tree)
    component_cells = map_netlist(netlist)

    gap_count = max(levelize(netlist).values(), default=0)
    spacing, channels, layout = find_initial_layout(netlist, component_cells, gap_count)
    if shrink:
        channels, layout = shrink_channels(
            netlist, component_cells, spacing, channels, layout)
    origins, routes = layout
    print(f"Final channels={channels}")
    return netlist, component_cells, origins, routes


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile RDL to a Minecraft .litematic schematic.",
        allow_abbrev=False)
    parser.add_argument("source", nargs="?", type=Path,
                        help="RDL file (default: %(default)s)")
    parser.add_argument("-o", "--output", type=Path,
                        help="output file (default: <source name>.litematic here)")
    parser.add_argument("--name", help="schematic name (default: source name)")
    parser.add_argument("--fast", action="store_true",
                        help="skip channel shrinking: quicker, but a larger build")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="hide compiler progress")
    build = parser.add_mutually_exclusive_group()
    build.add_argument("--rebuild", action="store_true", help="force a mypyc build")
    build.add_argument("--no-build", action="store_true", help="do not run mypyc")
    build.add_argument("--pure", action="store_true",
                       help="delete the mypyc build and run plain Python")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    output = args.output or Path(args.source.with_suffix(".litematic").name)
    start = time.time()
    try:
        source = args.source.read_text()
        with open(os.devnull, "w") as devnull:
            progress = devnull if args.quiet else sys.stdout
            with contextlib.redirect_stdout(progress):
                netlist, cells, origins, routes = compile_source(source, shrink=not args.fast)
        export_litematic(build_blocks(netlist, cells, origins, routes), str(output),
                         name=args.name or args.source.stem)
    except (OSError, SyntaxError, ValueError, RoutingError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"Saved {output} after {time.time() - start:.1f} seconds")
    return 0


if __name__ == "__main__":
    sys.exit(main())