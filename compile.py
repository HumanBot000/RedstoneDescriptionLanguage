"""Source -> netlist -> cells -> placement -> routing."""
from pathlib import Path
from analyzer import analyze
from netlist_builder import build_netlist
from cells.mapping import map_netlist
from emitter import build_blocks, export_litematic
from lexer import lex
from parser import Parser
from placement.placer import place
from routing.grid import Grid
from routing.router import RoutingError, route

ATTEMPTS = 12


def compile_source(source: str):
    nodes = Parser(lex(source)).parse()
    analyze(nodes)
    netlist = build_netlist(nodes)
    cells = map_netlist(netlist)

    for attempt in range(ATTEMPTS):
        spacing, channel = 2 + attempt, 6 + 2 * attempt
        origins = place(netlist, cells, spacing=spacing, channel=channel)
        try:
            routes = route(netlist, cells, origins, Grid(netlist, cells, origins))
            return netlist, cells, origins, routes
        except RoutingError as error:
            print(f"spacing={spacing}, channel={channel}: {error}")
    raise RoutingError(f"Not routable after {ATTEMPTS} attempts")


if __name__ == "__main__":
    source = Path("example.rdl")
    netlist, cells, origins, routes = compile_source(source.read_text())

    output = source.with_suffix(".litematic").name
    export_litematic(build_blocks(netlist, cells, origins, routes), output, name=source.stem)
    print(f"Saved {output}")