"""Source -> netlist -> cells -> placement -> routing."""
from pathlib import Path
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
import time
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


def compile_source(source: str):
    tokens = lex(source)
    syntax_tree = Parser(tokens).parse()
    print(syntax_tree)
    analyze(syntax_tree)
    netlist = build_netlist(syntax_tree)
    component_cells = map_netlist(netlist)

    gap_count = max(levelize(netlist).values(), default=0)
    spacing, channels, layout = find_initial_layout(netlist, component_cells, gap_count)
    channels, (origins, routes) = shrink_channels(
        netlist, component_cells, spacing, channels, layout)
    print(f"Final channels={channels}")
    return netlist, component_cells, origins, routes


if __name__ == "__main__":
    start = time.time()
    source = Path("example.rdl")
    netlist, cells, origins, routes = compile_source(source.read_text())

    output = source.with_suffix(".litematic").name
    export_litematic(build_blocks(netlist, cells, origins, routes), output, name=source.stem)
    print(f"Saved {output} after {time.time()-start} seconds")