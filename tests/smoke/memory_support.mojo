"""Shared resident-memory measurement for the built lifecycle tests."""


def proc_kb(path: String, field: String) raises -> Int:
    with open(path, "r") as f:
        for line in f.read().split("\n"):
            if line.startswith(field):
                return Int(line.removeprefix(field).strip().removesuffix("kB").strip())
    raise Error(field + " not found in " + path)


def resident_kb() raises -> Int:
    return proc_kb("/proc/self/status", "VmRSS:")


def precise_resident_kb() raises -> Int:
    """Walk the page tables for checks with small growth budgets."""
    return proc_kb("/proc/self/smaps_rollup", "Rss:")


def peak_resident_kb() raises -> Int:
    return proc_kb("/proc/self/status", "VmHWM:")


def save_maps(path: String) raises:
    """Record actual loaded library paths for the native comparison runners."""
    var maps: String
    with open("/proc/self/maps", "r") as file:
        maps = file.read()
    with open(path, "w") as file:
        file.write(maps)
