# Installation and first run

## Supported environment

| Item | Requirement |
|---|---|
| Platform | Linux x86-64 (`linux-64`) or Linux ARM64 (`linux-aarch64`) with glibc 2.34+, or macOS 15+ Apple Silicon (`osx-arm64`); see [platform validation](../architecture/packaging.md#platform-validation) |
| Compiler | Mojo 1.3.0, pinned through Pixi |
| Exact numbers | APN Mojo 1.0.3 from Mojo Forge, pinned through Pixi |
| Solver | cvc5 1.5.0, the matching official shared build: included in the package, and downloaded and checked against its sha256 in a checkout |
| Tools | [Pixi](https://pixi.sh), which installs Mojo, and in a checkout also Python and a C compiler |

## Install the package

To install [cvc5_mojo 1.5.0.0 from Mojo Forge](https://prefix.dev/channels/mojo-forge/packages/cvc5_mojo),
save this as `pixi.toml` in a new directory. The platform entries tell Pixi
which system libraries the bundled solver needs.

```toml
[workspace]
name = "my-solver-project"
channels = ["https://conda.modular.com/max", "conda-forge", "https://forge.mojolang.org"]
platforms = [
    { subdir = "linux-64", glibc = "2.34" },
    { subdir = "linux-aarch64", glibc = "2.34" },
    { subdir = "osx-arm64", macos = "15.0" },
]

[dependencies]
mojo = "==1.3.0"
cvc5_mojo = "==1.5.0.0"
```

Save the [quickstart](https://github.com/Spellbound-Mojo/cvc5_mojo/blob/v1.5.0.0/docs/examples/quickstart.mojo)
as `quickstart.mojo` beside the manifest. If your system lacks a C compiler
for linking, add one with `pixi add c-compiler`.

```sh
pixi install
pixi run mojo run --Werror quickstart.mojo
```

The program prints `(< (* x x) 0) is unsat`. Pixi installs the precompiled
module, the matching cvc5 libraries and APN Mojo. The installed package
requires no `-I` flags or library path overrides.

The [older 1.4.1.0 package](https://prefix.dev/channels/modular-community/packages/cvc5_mojo)
uses Mojo 1.1.0. The [1.4.1.1 source tag](https://github.com/Spellbound-Mojo/cvc5_mojo/tree/v1.4.1.1)
uses Mojo 1.2.0.

## Work from a checkout

After installing Pixi, clone the repository and set it up:

```sh
git clone --branch v1.5.0.0 https://github.com/Spellbound-Mojo/cvc5_mojo.git
cd cvc5_mojo
pixi install --locked
pixi run --locked generate   # downloads cvc5 1.5.0 into third_party/ and regenerates
```

Run the commands in this documentation from the repository root. `--locked`
keeps every dependency at the version in `pixi.lock`, as CI does.

`pixi run --locked generate` downloads the pinned cvc5 release and its
source archive and checks both against the sha256 values in
`cvc5-version.toml`. It then regenerates every generated file. These cvc5
downloads go to `third_party/`, which Git ignores. Pixi installs
[APN Mojo](#big-numbers-apn_mojo) from the locked channel package.

## Import from source

To run a program against the sources, pass `-I src` for the bindings.
Mojo finds the installed apn_mojo package through the Pixi environment:

```sh
pixi run --locked mojo run -I src docs/examples/quickstart.mojo
```

Follow [your first solver query](../tutorials/first-query.md) for an explanation
of the program, then continue through the [learning path](../tutorials/index.md).
For an application outside this checkout, use the
[external consumer guide](../guides/consumer-project.md).

## Import a precompiled package

You can also precompile the bindings once and import the result:

```sh
pixi run --locked package   # writes build/cvc5_mojo.mojoc
pixi run --locked mojo run -I build docs/examples/quickstart.mojo
```

## Big numbers: apn_mojo

Python's cvc5 returns and accepts an `int` of any size and a `Fraction`. In
Mojo, these are `Integer` and `Rational` from apn_mojo, an arbitrary-precision
number library for Mojo. For example, `term.getIntegerValue() == 2**70`
compares exactly. Import the types with `from apn_mojo import Integer,
Rational`.

APN Mojo 1.0.3 is available from Mojo Forge for all three supported
platforms and requires Mojo 1.3. The checkout pins `apn_mojo==1.0.3` in
`pixi.toml`; `pixi.lock` records each platform's package and checksum.
Install it with the other dependencies:

```sh
pixi install --locked
```

No extra APN import path is needed. Remove old `-I third_party/apn_mojo`
overrides so they cannot shadow the installed package. Test reports record
the installed conda build and hash the installed Mojo source files.
See the [APN Mojo documentation](https://spellbound-mojo.github.io/apn_mojo/)
for the number types themselves.

## Where the library is found

The bindings load `libcvc5.so` and `libcvc5parser.so` on Linux, or
`libcvc5.dylib` and `libcvc5parser.dylib` on macOS. They select the main
library in this order and require the matching parser beside it:

1. `$CVC5_MOJO_LIBRARY`, the full path of the main library, including its
   platform suffix. The parser is taken from the same directory.
2. `$CONDA_PREFIX/lib/cvc5_mojo/lib/`, where the conda package installs them.
3. `third_party/cvc5/lib/`, relative to the working directory, where a
   checkout keeps them.

A program using checkout libraries outside the repository root needs
`CVC5_MOJO_LIBRARY`; an installed conda package uses the active environment
instead. The libraries are loaded once per process, when the
first `TermManager` is created, so set the variable before then. See
[troubleshooting](../guides/troubleshooting.md) if a library is not found.
Initialization rejects a reported cvc5 version that differs from the pin.

## Documentation site

```sh
pixi run --locked -e docs docs-serve
```

This serves the site locally and reloads it when a page changes. See
[maintaining the docs](../contributing/documentation.md).
