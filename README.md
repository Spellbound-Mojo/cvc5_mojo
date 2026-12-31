# CVC5 Mojo

CVC5 Mojo lets Mojo programs use the [cvc5](https://cvc5.github.io) SMT
solver. Its API follows cvc5's Python bindings, with the same classes,
methods, and enum names, so cvc5's Python documentation and examples carry
over. The bindings are generated from the cvc5 release they bind.

![Mojo 1.3.0](https://img.shields.io/badge/Mojo-1.3.0-orange)
![cvc5 1.5.0](https://img.shields.io/badge/cvc5-1.5.0-blue)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20Apple%20Silicon-blue)
![License](https://img.shields.io/badge/license-Apache%202.0%20with%20LLVM%20exceptions-green)

This program asks cvc5 whether the square of a real number can be negative:

```mojo
from std.testing import assert_true
from cvc5_mojo import TermManager, Solver, Kind

def main() raises:
    var tm = TermManager()
    var solver = Solver(tm)
    solver.setLogic("QF_NRA")
    var x = tm.mkConst(tm.getRealSort(), "x")
    var negative_square = tm.mkTerm(Kind.LT, tm.mkTerm(Kind.MULT, x, x), tm.mkInteger(0))
    solver.assertFormula(negative_square)
    var result = solver.checkSat()
    assert_true(result.isUnsat())
    print(negative_square, "is", result)   # (< (* x x) 0) is unsat
```

## Install from Mojo Forge

Use the [Pixi manifest](docs/content/start/installation.md#install-the-package)
to install [cvc5_mojo 1.5.0.0](https://prefix.dev/channels/mojo-forge/packages/cvc5_mojo)
with **Mojo 1.3.0**. The package bundles **cvc5 1.5.0** and pulls in
**APN Mojo 1.0.3**. It supports Linux x86-64 and ARM64 with glibc 2.34+
and Apple Silicon with macOS 15+.

Save the example above as `quickstart.mojo` next to `pixi.toml` and run
`pixi run mojo run --Werror quickstart.mojo`. See the
[migration notes](docs/content/releases.md) for changes to grammar
ownership, solver construction and query interruption.

## Work from a checkout

To change the bindings or the generator, get the source and its
dependencies:

```sh
git clone --branch v1.5.0.0 https://github.com/Spellbound-Mojo/cvc5_mojo.git
cd cvc5_mojo
pixi install --locked
pixi run --locked generate   # downloads and checks cvc5 1.5.0, then regenerates
pixi run --locked mojo run -I src docs/examples/quickstart.mojo
```

Run the commands from the repository root. `--locked` keeps every dependency
at the version in `pixi.lock`, including APN Mojo 1.0.3 from Mojo Forge.
Each platform has its own native archive. See
[platform validation](docs/content/architecture/packaging.md#platform-validation).

## What the bindings cover

- **Python's base API.** 394 of the 395 methods of cvc5's Python API are
  available across all 20 base API types. Use the typed getters in place of
  Python's `Term.toPythonObj`.
- **Query interruption.** Connect a [`Terminator`](docs/content/reference/terminator.md)
  to a solver and interrupt a query without discarding the solver.
- **Plugin callbacks.** Implement the `Plugin` trait to supply lemmas or
  observe learned clauses and theory lemmas during solving. See the
  [plugin tutorial](docs/content/reference/plugin.md).
- **Oracle callbacks.** Implement a deterministic function with the `Oracle`
  trait and register it through `Solver.declareOracleFun`. See the
  [oracle tutorial](docs/content/reference/oracles.md).
- **Numbers of any size.** Integers and fractions are apn_mojo's `Integer`
  and `Rational`.
- **cvc5's own tests.** 375 of cvc5's 391 Python unit tests are translated to
  Mojo and pass. 22 of its 23 Python examples run. Of these, 21 reproduce the official
  Python output exactly. The floating-point example validates its models
  and matches the solver results and explanatory text. Ten generated
  compile-failure fixtures separately check arguments that Mojo rejects before execution.

## How the bindings are made

The generator extracts cvc5's API declarations, enum values, documentation,
and ownership information from a pinned release, then produces the Mojo
bindings and reference pages. Fixes go into the generator so they survive
an upstream upgrade.

See the [architecture overview](docs/content/architecture/overview.md) for
the three layers and the [contributor guide](docs/content/contributing/generator.md)
for implementation details. Maintainers can follow the
[upgrade procedure](docs/content/architecture/upgrades.md) when cvc5 changes.

## Documentation

The [tutorial course](docs/content/tutorials/index.md) teaches constraint
solving through twelve lessons, with worked examples and exercises. The
[transcendental-functions course](docs/content/tutorials/transcendentals/index.md)
covers exponentials, logarithm encodings, trigonometry, inverse branches,
exact bounds, and solver limits. Continue with a complete scheduling
application or the guides for Python migration and external consumers.

The documentation is a site built from [`docs/content`](docs/content/index.md).
It will be published when the repository becomes public. To browse it
locally:

```sh
pixi run --locked -e docs docs-serve
```

| Start with | For |
|---|---|
| [Installation](docs/content/start/installation.md) | Setting up a checkout and running programs |
| [Tutorial course](docs/content/tutorials/index.md) | Constraint solving from the first query through applications |
| [Transcendental functions](docs/content/tutorials/transcendentals/index.md) | Exponentials, logarithms, trigonometry, bounds, and solver limits |
| [Upstream examples](docs/content/examples/tutorial.md) | cvc5's own Python examples, translated to Mojo |
| [Ownership and errors](docs/content/start/ownership.md) | Lifetimes, failures, and threads |
| [Examples](docs/content/examples/index.md) | Every example program, with its output |
| [API reference](docs/content/reference/index.md) | Every mirrored class and method, generated from the snapshot |
| [Architecture](docs/content/architecture/overview.md) | A short overview of the bindings and runtime |
| [Support and limitations](docs/content/guides/status.md) | What works today, and what does not |
| [Roadmap](docs/content/contributing/roadmap.md) | Milestones and open questions |

## Development

```sh
pixi run --locked generate                                 # regenerate; then git shows no diff
pixi run --locked test                                     # one Mojo build; all runnable tests and docs
pixi run --locked docs-test --output .cache/docs-001       # every documentation example
pixi run --locked -e docs docs-check                       # the site, in strict mode
```

The test command reuses `build/shared-tests/tests` when inputs are unchanged.
Use `pixi run --locked test --run-only` to forbid rebuilding. C helpers build
separately; compiler-rejection checks and build matrices are explicit extra
checks. Run `pixi run --locked fetch` once to prepare dependencies.

See the [development guide](docs/content/contributing/development.md) for
the full set of checks, the repository layout, and the working rules.

## License

Apache License 2.0 with LLVM Exceptions; see [LICENSE](LICENSE). Built
packages include cvc5, which has its own licenses; see [NOTICE](NOTICE).
