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
from placement import placer
ATTEMPTS = 10


def compile_source(source: str):
    tokens = lex(source)
    syntax_tree = Parser(tokens).parse()
    print(syntax_tree)
    analyze(syntax_tree)
    netlist = build_netlist(syntax_tree)
    component_cells = map_netlist(netlist)

    for attempt in range(ATTEMPTS):
        component_spacing = 2 + attempt
        routing_channel = placer.CHANNEL_LENGTH + 2 * attempt
        origins = place(
            netlist,
            component_cells,
            spacing=component_spacing,
            channel=routing_channel,
        )
        try:
            grid = Grid(netlist, component_cells, origins)
            routes = route(netlist, component_cells, origins, grid)
            return netlist, component_cells, origins, routes
        except RoutingError as error:
            print(
                f"spacing={component_spacing}, "
                f"channel={routing_channel}: {error}"
            )
    raise RoutingError(f"Not routable after {ATTEMPTS} attempts")


if __name__ == "__main__":
    source = Path("example.rdl")
    netlist, cells, origins, routes = compile_source(source.read_text())

    output = source.with_suffix(".litematic").name
    export_litematic(build_blocks(netlist, cells, origins, routes), output, name=source.stem)
    print(f"Saved {output}")