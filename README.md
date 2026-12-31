# Redstone Description Language
Redstone Description Language (RDL) is a source-to-schematic compiler.
It parses gate descriptions from custom ``.rdl`` syntax, builds a netlist, places cells, routes the
wiring, and exports a Minecraft Litematica `.litematic` schematic.
## Requirements
- Python 3.11 or newer
- A virtual environment is recommended

Install the project dependencies:
```bash
python -m pip install -r requirements.txt
```
## Compile an RDL file
Run the compiler from the repository root:
```bash
python compile.py example.rdl
```
This writes `example.litematic` beside the command's working directory.
Choose an output name or schematic name explicitly with:
```bash
python compile.py example.rdl -o output.litematic --name "Example"
```
Useful options:
```bash
python compile.py example.rdl --fast       # Skip channel shrinking
python compile.py example.rdl --rebuild    # Rebuild the routing modules
python compile.py example.rdl --no-build   # Run without a mypyc build
python compile.py example.rdl --pure       # Remove the build and use plain Python
python compile.py example.rdl --quiet      # Hide compiler progress
python compile.py --help                    # Show all options
```
An output file defaults to `<source name>.litematic` in the current directory.
## RDL language
Currently Supported Syntax:
- input declarations
- NAND, OR, AND gates with variable input sizes
- Nesting of any depth
- Output declarations
```text
in a
in b
x = nand(a, b)
y = and(or(a,b) x)
z = or(x, y, a)
out(z)
```
Supported gates:
| Syntax | Meaning |
|---|---|
| `in name` | Define an input signal |
| `target = and(a, b, ...)` | AND gate |
| `target = nand(a, b, ...)` | NAND gate |
| `target = or(a, b, ...)` | OR gate |
| `out(signal)` | Define an output signal (redstone lamp or further processing)|

Gates can be nested to any depth, except `out`:
```text
x = nand(or(a, b), nand(c))
```
Identifiers may contain letters, digits, and underscores, but must start with
a letter or underscore. Lines beginning with `#` are comments.
The compiler reports undefined identifiers, duplicate declarations, invalid
output gates, and lexer syntax errors with source line information.
## Routing modules and mypyc
The routing implementation is compiled as three files:
1. `routing/moves.py`
2. `routing/grid.py`
3. `routing/router.py`
Compilation must happen before `compile.py` imports those routing modules.
Normal invocations of `python compile.py ...` handle this automatically:
`build_routing.prepare()` checks the source hash and Python implementation,
then builds the three modules with `mypyc` when a valid build is missing or
outdated.
To compile the three files manually:
```bash
python -m mypyc routing/moves.py routing/grid.py routing/router.py
python compile.py example.rdl --no-build
```
Pass all three filenames in the command above together. The three-module build
must be kept in the same set; compile or update them individually only as
separate development work, not as a replacement for the grouped build.
Use `python compile.py example.rdl --rebuild` to force a rebuild. Use
`python compile.py example.rdl --pure` to remove the generated build and run
the routing modules as plain Python.
The build stamp is stored in `.routing.sha1`, and generated `*.so`, `*.pyd`,
`__pycache__`, and build output are ignored by Git.
## Tests
Run the test suite from the repository root:
```bash
python -m unittest discover -v
```
Run a focused test module with:
```bash
python -m unittest tests.test_compile -v
```
## Benchmarks
Benchmark the supplied RDL circuits with:
```bash
python -m benchmarks.run
```
Run from the repository root. Additional benchmark usage is documented in
[`benchmarks/README.md`](benchmarks/README.md). They are also run on every new commit via Github Actions and results are pushed to separate branch but because we currently can't self-host they may run on different hardware for different commits.
## Project layout
- `lexer.py` - source tokenization
- `parser.py` - RDL syntax parsing
- `analyzer.py` - declaration and dependency validation
- `netlist_builder.py` - AST to netlist conversion
- `cells/` - logic and I/O component definitions
- `placement/` - component levelization and placement
- `routing/` - routing grid, moves, and router
- `emitter.py` - Minecraft block generation and `.litematic` export
- `compile.py` - compiler pipeline and command-line entry point
- `build_routing.py` - mypyc build preparation for the routing modules
  
## Current To-dos
- Improve generation speed
- Support nested gate syntax ``x = nand(or(a,b) , nand(c))``

Contributions are welcome