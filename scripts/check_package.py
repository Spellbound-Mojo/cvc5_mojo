"""Install the local channel build (or --forge release) in a clean Pixi project."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib

from bindgen import config, package_native


def install_candidate(project, env, *, forge):
    """Allow a new Forge build to reach the index before testing the install."""
    delays = (10, 20, 40, 60, 0) if forge else (0,)
    for delay in delays:
        result = subprocess.run(
            ["pixi", "install"], cwd=project, env=env, stderr=subprocess.PIPE, text=True
        )
        sys.stderr.write(result.stderr)
        if result.returncode == 0:
            return
        if not delay or "No candidates were found for cvc5_mojo " not in result.stderr:
            result.check_returncode()
        print(f"Waiting {delay}s for cvc5_mojo to appear in the Forge index.", flush=True)
        time.sleep(delay)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forge", action="store_true", help="Check the published build on Mojo Forge")
    args = parser.parse_args()
    manifest = tomllib.loads((config.ROOT / "pixi.toml").read_text())
    workspace = manifest["workspace"]
    version = workspace["version"]
    target = config.platform_name()
    platform = next(p for p in workspace["platforms"] if p["subdir"] == target)
    platform_fields = ", ".join(f'{key} = "{value}"' for key, value in platform.items())
    channels = workspace["channels"]
    source = "https://forge.mojolang.org"
    if not args.forge:
        source = (config.ROOT / ".cache/pkg-build").as_uri()
        channels.insert(0, source)

    env = os.environ.copy()
    env.pop("CVC5_MOJO_LIBRARY", None)
    with tempfile.TemporaryDirectory(prefix="cvc5-mojo-install-") as tmp:
        project = Path(tmp)
        (project / "pixi.toml").write_text(
            f'[workspace]\nname = "verify-cvc5"\nchannels = {json.dumps(channels)}\n'
            f'platforms = [{{ {platform_fields} }}]\n\n[dependencies]\n'
            f'mojo = "{manifest["dependencies"]["mojo"]}"\ncvc5_mojo = "=={version}"\n'
            + ('c-compiler = "*"\n' if not shutil.which("cc") else "")
        )
        install_candidate(project, env, forge=args.forge)
        records = json.loads(subprocess.check_output(
            ["pixi", "list", "--locked", "--json", "^cvc5_mojo$"], cwd=project, env=env
        ))
        (package,) = records
        print(f"Checking {package['file_name']} from {package['source']}", flush=True)
        assert package["version"] == version and package["subdir"] == target
        assert package["source"].rstrip("/") == source, package["source"]

        prefix = project / ".pixi/envs/default"
        assert (prefix / "lib/mojo/cvc5_mojo.mojoc").is_file()
        for name in ("LICENSE", "NOTICE", "cvc5-COPYING"):
            assert (prefix / "share/licenses/cvc5_mojo" / name).is_file(), name
        snapshot = json.loads(config.SNAPSHOT_FILE.read_text())
        _, libraries, _ = package_native.shipped(snapshot, target)
        for name, info in libraries.items():
            lib = prefix / "lib/cvc5_mojo/lib"
            for alias in info["aliases"]:
                assert (lib / alias).readlink() == Path(name), alias
            with (lib / name).open("rb") as stream:
                assert hashlib.file_digest(stream, "sha256").hexdigest() == info["sha256"], name

        # Use only installed modules. The checkout's third_party/ must be unreachable.
        programs = ("tests/smoke/test_smoke.mojo", "tests/smoke/test_api.mojo",
                    "tests/smoke/test_lifetimes.mojo", "docs/examples/plugins.mojo",
                    "docs/examples/oracles.mojo", "docs/examples/terminator.mojo")
        for program in programs:
            shutil.copy2(config.ROOT / program, project)
            subprocess.run(
                ["pixi", "run", "--locked", "mojo", "run", "--Werror", Path(program).name],
                cwd=project, env=env, check=True,
            )


if __name__ == "__main__":
    main()
