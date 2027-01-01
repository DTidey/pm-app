#!/usr/bin/env python3
"""Split the pytest files into CI shards (packet 169).

`--shard I --of N` prints the test files of shard I, one per line. The split is by file,
deterministic, and balanced with the committed timing table `shard_timings.json` (seconds per
file). A file that is not in the table gets the median weight of the table. The files that use
the session fixture `images` (tests/conftest.py builds the Dockerfile targets) stay in one shard,
so only that shard builds the images. `--needs-image` prints `true` for that shard, else `false`.
`--timings-from JUNIT` rewrites the table from the report of a full `pytest --junitxml=JUNIT` run.
Run it from the repository root. Standard library only.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import statistics
import sys
import tomllib
import xml.etree.ElementTree as ElementTree  # nosec B405 - reads a local pytest report only
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

TIMINGS = Path(".github/scripts/shard_timings.json")
PYPROJECT = Path("pyproject.toml")
# pytest defaults for python_files and norecursedirs. pyproject.toml changes neither.
TEST_FILE_PATTERNS = ("test_*.py", "*_test.py")
SKIPPED_DIRS = ("*.egg", ".*", "_darcs", "build", "CVS", "dist", "node_modules", "venv", "{arch}")
IMAGE_FIXTURE = "images"


def testpaths(pyproject: Path = PYPROJECT) -> list[str]:
    config = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    paths: list[str] = config["tool"]["pytest"]["ini_options"]["testpaths"]
    return paths


def _skipped(part: str) -> bool:
    return any(fnmatch.fnmatch(part, pattern) for pattern in SKIPPED_DIRS)


def discover(roots: Iterable[str]) -> list[str]:
    """Every test file under the roots, as a sorted list of POSIX paths."""
    found: set[str] = set()
    for root in roots:
        for path in Path(root).rglob("*.py"):
            relative = path.relative_to(root)
            if any(_skipped(part) for part in relative.parts[:-1]):
                continue
            if any(fnmatch.fnmatch(path.name, pattern) for pattern in TEST_FILE_PATTERNS):
                found.add(path.as_posix())
    return sorted(found)


def uses_image_fixture(source: str) -> bool:
    """Whether a function in the file takes the `images` fixture as a parameter.

    Only a parameter counts. A test that gets the fixture through
    `@pytest.mark.usefixtures("images")` or `request.getfixturevalue("images")` lands in any
    shard and builds the images there again. That is slower, not wrong.
    """
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            arguments = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
            if any(argument.arg == IMAGE_FIXTURE for argument in arguments):
                return True
    return False


def load_timings(path: Path = TIMINGS) -> dict[str, float]:
    seconds: dict[str, float] = json.loads(path.read_text(encoding="utf-8"))["seconds"]
    return seconds


def _weight(files: Sequence[str], timings: Mapping[str, float], default: float) -> float:
    return sum(timings.get(name, default) for name in files)


def split(
    files: Iterable[str], image_files: Iterable[str], timings: Mapping[str, float], count: int
) -> list[list[str]]:
    """Longest first: each unit goes to the shard with the least load, the lowest index on a tie.

    The image files form one unit. Each other file is a unit of its own.
    """
    if count < 1:
        raise ValueError("the shard count must be 1 or more")
    default = statistics.median(timings.values()) if timings else 1.0
    image_unit = sorted(set(image_files))
    units = [image_unit] if image_unit else []
    units += [[name] for name in sorted(set(files) - set(image_unit))]
    units.sort(key=lambda unit: (-_weight(unit, timings, default), unit[0]))
    shards: list[list[str]] = [[] for _ in range(count)]
    loads = [0.0] * count
    for unit in units:
        index = min(range(count), key=lambda i: (loads[i], i))
        shards[index] += unit
        loads[index] += _weight(unit, timings, default)
    return [sorted(shard) for shard in shards]


def image_files(files: Iterable[str]) -> list[str]:
    return [name for name in files if uses_image_fixture(Path(name).read_text(encoding="utf-8"))]


def in_testpath_order(files: Iterable[str], roots: Sequence[str]) -> list[str]:
    """The files in the order of their testpath, then by name, as a full `pytest` run has them.

    Both conftest.py files import as the module `conftest`. pytest loads the conftest of each
    argument in order, and the api/tests files import from the one loaded last.
    """

    def key(name: str) -> tuple[int, str]:
        indexes = [i for i, root in enumerate(roots) if name.startswith(f"{root}/")]
        return (indexes[0] if indexes else len(roots), name)

    return sorted(files, key=key)


def plan(count: int) -> tuple[list[list[str]], list[str]]:
    """The shards of the repository test files and the files that need the images."""
    roots = testpaths()
    files = discover(roots)
    images = image_files(files)
    shards = split(files, images, load_timings(), count)
    return [in_testpath_order(shard, roots) for shard in shards], images


def file_of(classname: str) -> str:
    """The test file of a JUnit class name: `tests.test_a.TestB` gives `tests/test_a.py`."""
    parts = classname.split(".")
    for end in range(len(parts), 0, -1):
        candidate = "/".join(parts[:end]) + ".py"
        if Path(candidate).is_file():
            return candidate
    raise ValueError(f"no test file for the JUnit class name {classname!r}")


def timings_from_junit(report: Path) -> dict[str, float]:
    """Seconds per file: the sum of the test case times, setup and teardown included."""
    tree = ElementTree.parse(report)  # nosec B314 - a local pytest report, not untrusted input
    seconds: dict[str, float] = {}
    for case in tree.iter("testcase"):
        name = file_of(case.get("classname", ""))
        seconds[name] = seconds.get(name, 0.0) + float(case.get("time", "0"))
    return {name: round(value, 1) for name, value in sorted(seconds.items())}


def write_timings(seconds: Mapping[str, float], path: Path = TIMINGS) -> None:
    text = json.dumps({"seconds": dict(seconds)}, indent=2, sort_keys=True)
    path.write_text(text + "\n", encoding="utf-8")


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shard", type=int, help="the shard number, from 1 to --of")
    parser.add_argument("--of", type=int, help="the number of shards")
    parser.add_argument("--needs-image", action="store_true", help="print true or false")
    parser.add_argument("--timings-from", type=Path, metavar="JUNIT", help="rewrite the table")
    args = parser.parse_args(argv)
    if args.timings_from is None and (args.shard is None or args.of is None):
        parser.error("give --shard and --of, or --timings-from")
    if args.of is not None and args.of < 1:
        parser.error("--of must be 1 or more")
    if args.shard is not None and args.of is not None and not 1 <= args.shard <= args.of:
        parser.error("--shard must be from 1 to --of")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse(sys.argv[1:] if argv is None else argv)
    if args.timings_from is not None:
        write_timings(timings_from_junit(args.timings_from))
        return 0
    shards, images = plan(args.of)
    shard = shards[args.shard - 1]
    if args.needs_image:
        print("true" if set(images) & set(shard) else "false")
    else:
        print("\n".join(shard))
    return 0


if __name__ == "__main__":
    sys.exit(main())
