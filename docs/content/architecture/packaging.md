# Packaging

Version **1.5.0.0** targets [Mojo Forge](https://forge.mojolang.org).
Until publication, use a [checkout](../start/installation.md#work-from-a-checkout)
or [test a local package](#platform-validation).

## Channel and recipe

Pixi uses the rattler-build backend in `pixi.toml` to build
`recipe/recipe.yaml`. The recipe selects the official cvc5 1.5.0 shared
archive for the target platform and verifies its SHA-256 checksum.

The build, host and run environments pin Mojo Compiler 1.3.0. The recipe
precompiles the bindings with warnings treated as errors and installs
`$PREFIX/lib/mojo/cvc5_mojo.mojoc`. Rebuild this module after a compiler
upgrade.

## Version and source

The first three version components identify the cvc5 release. The final
component is the binding revision. `pixi.toml` supplies the workspace
version. `bindgen.bump` updates the solver pin, checksums and recipe
when moving to another cvc5 release. See [upgrading cvc5](upgrades.md).

The recipe builds the bindings from the repository checkout (`path: ..`).
A release tag selects the source commit. The workflow checks that the tag
matches the workspace version before it builds the release.

## apn_mojo

The [base API](layers.md#base-api) takes and returns APN Mojo's `Integer`
and `Rational`. Both the checkout and the recipe require `apn_mojo` 1.0.3
from Mojo Forge. This package supplies Mojo source modules. The shared test
build tracks these files so changes invalidate the cached executable.

## Bundling libcvc5

The native libraries live in `$PREFIX/lib/cvc5_mojo/lib`, separate from
other packages' libraries. The staging command is shared by local checks
and the recipe.

```sh
pixi run --locked python -m bindgen.package_native \
  --release third_party/cvc5 --prefix build/native-package-check
```

Use a fresh destination for each run. The staging tool refuses to merge
with an existing native-library or license directory.

`bindgen.c_library` extracts each library's checksum, byte size, aliases,
SONAME or Mach-O install name, dependencies, search paths, ELF symbol
versions, and Mach-O deployment targets into the
API snapshot, keyed by conda platform. Staging verifies those facts against
the supplied release and rejects a library from the wrong architecture.
C API exports must agree across all pinned archives. Their shared library
stems receive `.so` on Linux and `.dylib` on macOS. Starting with these
C API libraries, staging
follows dependencies within the archive. Unused JNI and C++ convenience
libraries, CMake files, libtool metadata, and pkg-config files are omitted.

The release zip stores library aliases as full copies. Staging keeps the
most specific filename for each byte-identical library family and makes
relative symlinks for its aliases. Different bytes are never deduplicated.
The libraries themselves are unchanged, and binary relocation stays
disabled. Linux uses upstream relative RUNPATHs. macOS uses `@rpath`
install names with `@loader_path` search paths, preserving the upstream
code signatures as well as the library bytes. These paths are recorded in
the inventory. Missing loader-relative dependencies fail staging. Absolute
system-library references remain external.

`$PREFIX/lib/cvc5_mojo/native-libraries.json` records the shipped libraries,
aliases, external dependency names, and installed license paths. System
dependencies stay external.

- **Linux.** The shipped libraries need glibc 2.33, below the 2.34 that
  Mojo itself needs, and libstdc++ symbols up to `GLIBCXX_3.4.29`, from
  GCC 11. The recipe requires `libstdcxx >=11` on Linux.
  `tests/bindgen/test_packaging.py` checks that bound against the symbol
  versions in the snapshot, so a bump that needs a newer libstdc++ fails
  until the bound rises.
- **macOS.** The shipped libraries target macOS 11 and link only the
  system `libc++` and `libSystem`. The package declares no minimum macOS
  version. Mojo's own requirement, macOS 15, applies.

The recipe removes Mojo's `share/max/firstActivation` marker after
compilation so it is not distributed as package content.

## Platform validation

On pull requests, pushes to `main` and `upgrade/**`, and manual runs,
`.github/workflows/publish.yml` builds and checks a package on each native
runner. The same checks run before tag uploads.

| Target | Runner | Minimum system |
|---|---|---|
| `linux-64` | Ubuntu x86-64 | glibc 2.34 |
| `linux-aarch64` | Ubuntu ARM64 | glibc 2.34 |
| `osx-arm64` | macOS Apple Silicon | macOS 15 |

To run the checks on the current machine from the repository root, build
into a local directory and install from that directory in a temporary
Pixi project. These commands leave the remote channel unchanged.

```sh
pixi publish --clean --target-channel .cache/pkg-build
pixi exec --spec python=3.13 python -m scripts.check_package
```

The check verifies the installed version, platform and channel, the compiled
module, license notices, native library checksums and symlinks. It copies
the smoke, lifetime and API tests and the plugin, oracle and terminator
examples into the temporary project. Each program runs with `--Werror`,
without an `-I` path or a `CVC5_MOJO_LIBRARY` override. This exercises
[default library discovery](runtime.md#loading-the-library) from an
installed package.

## Licenses

`NOTICE` records the project's provenance and the upstream components.
Staging copies the project `LICENSE` and `NOTICE`, upstream `COPYING`, and
the complete upstream `licenses/` directory into
`$PREFIX/share/licenses/cvc5_mojo`. The recipe also includes those notices
in its package license metadata. The native inventory lists their paths
so the staged files can be checked against the source archive.

## Publication

Mojo Forge uses the trusted publisher for `Spellbound-Mojo/cvc5_mojo`
with workflow filename `publish.yml` and no GitHub environment. Only
a push of a matching `v*` tag can run the upload jobs, and all three
platforms must pass verification first. Each job authenticates with
GitHub OIDC, publishes with an attestation, then installs and checks
the exact version from Mojo Forge.

The [previous 1.4.1.0 package](https://prefix.dev/channels/modular-community/packages/cvc5_mojo)
was published through modular-community.
