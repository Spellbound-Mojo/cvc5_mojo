# Release notes

## 1.5.0.0 — 2026-12-31

This upgrade pairs [cvc5 1.5.0](https://github.com/cvc5/cvc5/releases/tag/cvc5-1.5.0)
with Mojo 1.3.0 and APN Mojo 1.0.3. [Install from Mojo Forge](start/installation.md#install-the-package)
for Linux x86-64, Linux ARM64 or Apple Silicon. Each build includes the
matching native solver and parser libraries.

- Construct `Solver(tm)` and `SymbolManager(tm)` with a `TermManager`.
  Use the manager for term, sort, operator, datatype and skolem construction.
- Replace `solver.mkGrammar(vars, symbols)` with `tm.mkGrammar(vars, symbols)`.
  Solvers using the same manager can share the grammar.
- Register a [`Terminator`](reference/terminator.md) with `solver.setTerminator`
  to interrupt queries. Call `solver.setTerminator(None)` to disconnect it.
- Inspect proof annotations with `Proof.getAnnotationId` and format individual
  arguments with `Proof.getArgumentToString`. The new enum is `AnnotationId`.
- Rebuild code using enums. Values changed and `Kind.EQ_RANGE` was removed.
  The new `Kind.STAR_CONTAINS` needs a cvc5 build with Normaliz support.
- The raw layer uses the UTF-32 string entry points and `Cvc5OptionInfo.category`.
  Its grammar constructor now takes a term manager.

## 1.4.1.1 — 2026-10-25

This source release targets **Mojo 1.2.0** and **APN Mojo 1.0.2**, with
cvc5 unchanged at 1.4.1. Use the [v1.4.1.1 checkout](https://github.com/Spellbound-Mojo/cvc5_mojo/tree/v1.4.1.1)
for this revision. The older 1.4.1.0 package requires Mojo 1.1.

### Compatibility changes

- Generated enum and handle hashing imports use `std.hash`, replacing
  `std.hashlib` as required by [Mojo 1.2](https://mojolang.org/releases/v1.2.0/).
- Plugin names explicitly cast the standard library's `c_char` pointer to
  the raw binding's `Int8` view. The static string's storage and lifetime
  remain the same.
- The benchmark's compiled-loop inventory recognizes Mojo 1.2's generated
  closure symbols. Helpers do not count as timing loops; missing, duplicate,
  malformed, or unexpected loop entry points still fail the check.
- APN 1.0.1's precompiled package requires Mojo `<1.2`. The checkout now
  pins the published `apn_mojo==1.0.2` package from modular-community for all
  three platforms. Pixi installs it directly; the temporary source bootstrap
  and ARM CI's local APN build have been removed.

The default test command now compiles one shared executable at O0 with
assertions enabled. Every runnable Mojo test and documentation example uses
that executable; unchanged reruns reuse it. C helpers build separately.
Compiler rejection, alternate compiler settings and package import checks
remain separate; see [development](contributing/development.md).

On Linux x86-64 with the published APN 1.0.2 package, one shared executable
passed all 366 translated upstream tests, 22 upstream examples, 35 documentation examples, 15 boundary contracts,
the smoke and leak fixtures, 34 loader/thread scenarios, model sensitivity
controls, and benchmark semantic checks. Ten expected compiler-rejection
fixtures were excluded. Native Mojo 1.2 validation on ARM64 and macOS is
still pending.

The conda recipe targets Mojo `>=1.2.0,<1.3.0a0` and APN 1.0.2. ARM CI
uses the published APN channel package. The recipe builds from
[`v1.4.1.1`](https://github.com/Spellbound-Mojo/cvc5_mojo/releases/tag/v1.4.1.1).
Channel publication follows recipe CI and maintainer approval.

## 1.4.1.0 — 2026-10-14

The first release, published in the modular-community channel through
[modular/modular-community#399](https://github.com/modular/modular-community/pull/399). It binds **cvc5 1.4.1**
on **Linux x86-64, Linux ARM64, and macOS Apple Silicon**, using **Mojo 1.1.0** and **apn_mojo 1.0.1**. It is built
from the tag [`v1.4.1.0`](https://github.com/Spellbound-Mojo/cvc5_mojo/tree/v1.4.1.0).
The last version component is the bindings revision; a bindings-only
update would be `1.4.1.1`.

### Included functionality

- Generated bindings for the non-deprecated Python base API, with exact
  integers and rationals supplied by apn_mojo.
- Plugin callbacks for supplying lemmas and observing solver notifications.
- Oracle function callbacks through `Oracle.evaluate` and
  `Solver.declareOracleFun`, with retained state and contained callback errors.
- Python-compatible status queries on null results and synthesis results,
  and supported queries on null proofs.
- Silent sort inequality, Unicode string handling, checked numeric
  conversions, and ownership that keeps native parents alive.
- Tested tutorials, a transcendental-functions course, a scheduling
  application, and a generated API reference.

### Distribution

The recipe targets `linux-64`, `linux-aarch64`, and `osx-arm64`, selects the matching
native archive for each architecture, and includes the solver and parser with
their bundled dependencies, and installs one physical copy of each needed
library with relative symlinks for its aliases. It preserves the upstream
license notices and records the native library inventory. The package
requires Mojo 1.1 (`>=1.1.0,<1.2.0a0`), apn_mojo 1.0.1, and on Linux
`libstdcxx >=11`. See [installation](start/installation.md) for the
install commands and [packaging](architecture/packaging.md) for how the
package is built.

### Compatibility and limits

The deprecated methods from the pinned Python API, `Term.toPythonObj`, and
the Pythonic convenience layer are not included. macOS requires Apple
Silicon and macOS 15 or later; Intel Macs and 32-bit ARM are not targeted. Oracle callbacks are experimental and must
be deterministic and stay with their registering solver. See
[support and limitations](guides/status.md) for the complete boundaries,
including upstream memory behavior and solver limits.

### Release validation

On Linux x86-64 the full test gate and every documentation example pass.
The conda recipe builds and passes its tests with the channel's
`rattler-build` on Linux x86-64 and on macOS Apple Silicon, where cvc5's
translated unit tests and examples also pass. A fresh consumer project
installs the package and runs the examples on both. On Linux ARM64 the
package builds from the release tag and passes the recipe's tests on a
native ARM runner. The channel's CI built and tested all three platforms
before publishing them, and a fresh project installs the published package
and runs the quickstart. See [platform validation](architecture/packaging.md#platform-validation).
