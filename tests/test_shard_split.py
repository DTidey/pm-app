"""Packet 169: the CI test shards of `.github/scripts/test_shards.py`."""

from __future__ import annotations

import importlib.util
import random
import statistics
import subprocess  # nosec B404
import sys
from collections import Counter
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(".github/scripts/test_shards.py")
SHARDS = 4


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("test_shards", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


shards_module = _load()


def _collected_files(*files: str) -> set[str]:
    """The test files that `pytest --collect-only` collects, with no argument as a plain run.

    A collection error, for example a failed import, fails the call.
    """
    command = [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"]
    result = subprocess.run(  # nosec B603 - the current interpreter with repository test files
        args=[*command, *files],
        capture_output=True,
        text=True,
        check=True,
        timeout=300,
    )
    # With the `-q` of addopts, each line is `<file>: <count>`. One `-q` gives node IDs.
    lines = [line.split("::")[0].split(": ")[0] for line in result.stdout.splitlines()]
    return {line for line in lines if line.endswith(".py")}


def partition_problems(shards: list[list[str]], expected: set[str]) -> list[str]:
    """Empty when every expected file is in exactly one shard and no other file is in a shard."""
    counts = Counter(name for shard in shards for name in shard)
    problems = [f"{name} is in {count} shards" for name, count in counts.items() if count > 1]
    problems += [f"{name} is in no shard" for name in sorted(expected - set(counts))]
    return problems + [f"{name} is not collected" for name in sorted(set(counts) - expected)]


# AC3: for 4 shards, every collected test file is in exactly one shard, and the union is the set
# that `pytest` collects from all testpaths
def test_shards_partition_the_collected_files() -> None:
    shards, _ = shards_module.plan(SHARDS)
    assert len(shards) == SHARDS
    assert all(shards), "no shard is empty"
    assert partition_problems(shards, _collected_files()) == []


# AC3: each shard collects alone without an error, and collects exactly its own files. Both
# conftest.py files import as `conftest`, so the file order of a shard matters.
@pytest.mark.parametrize("index", range(SHARDS))
def test_each_shard_collects_alone(index: int) -> None:
    shard = shards_module.plan(SHARDS)[0][index]
    assert _collected_files(*shard) == set(shard)


# AC2: each shard lists its files in testpath order, as a full run collects them
def test_shard_files_in_testpath_order() -> None:
    roots = shards_module.testpaths()
    for shard in shards_module.plan(SHARDS)[0]:
        order = [
            next(i for i, root in enumerate(roots) if name.startswith(f"{root}/")) for name in shard
        ]
        assert order == sorted(order)
    assert shards_module.in_testpath_order(
        ["api/tests/test_b.py", "tests/test_c.py", "tests/test_a.py", "other/test_d.py"],
        ["tests", "api/tests"],
    ) == ["tests/test_a.py", "tests/test_c.py", "api/tests/test_b.py", "other/test_d.py"]


# AC3: the split covers every path in the pytest testpaths
def test_split_covers_every_testpath() -> None:
    shards, _ = shards_module.plan(SHARDS)
    files = [name for shard in shards for name in shard]
    for root in shards_module.testpaths():
        assert any(name.startswith(f"{root}/") for name in files), root


# AC2, AC3: the same input gives the same split, in any input order
def test_split_is_deterministic() -> None:
    first, images = shards_module.plan(SHARDS)
    assert shards_module.plan(SHARDS) == (first, images)
    files = [name for shard in first for name in shard]
    timings = shards_module.load_timings()
    for seed in range(3):
        shuffled = files[:]
        random.Random(seed).shuffle(shuffled)
        shards = shards_module.split(shuffled, reversed(images), timings, SHARDS)
        assert [sorted(shard) for shard in shards] == [sorted(shard) for shard in first]


# AC2: longest first keeps each shard within one unit of the mean load
def test_split_is_balanced() -> None:
    shards, images = shards_module.plan(SHARDS)
    timings = shards_module.load_timings()
    default = statistics.median(timings.values()) if timings else 1.0
    loads = [sum(timings.get(name, default) for name in shard) for shard in shards]
    image_weight = sum(timings.get(name, default) for name in images)
    largest = max([image_weight, *timings.values()])
    assert max(loads) <= sum(loads) / SHARDS + largest


# AC5: the files that use the `images` fixture share one shard, and only that shard needs the image
def test_image_files_share_one_shard(capsys: pytest.CaptureFixture[str]) -> None:
    shards, images = shards_module.plan(SHARDS)
    assert "tests/test_container_image.py" in images
    holders = [index for index, shard in enumerate(shards, 1) if set(images) & set(shard)]
    assert len(holders) == 1 and set(images) <= set(shards[holders[0] - 1])
    answers = []
    for index in range(1, SHARDS + 1):
        argv = ["--shard", str(index), "--of", str(SHARDS), "--needs-image"]
        assert shards_module.main(argv) == 0
        answers.append(capsys.readouterr().out.strip())
    assert answers == ["true" if index in holders else "false" for index in range(1, SHARDS + 1)]


# AC2: the CLI prints the files of one shard, one per line
def test_cli_prints_the_shard(capsys: pytest.CaptureFixture[str]) -> None:
    shards, _ = shards_module.plan(SHARDS)
    assert shards_module.main(["--shard", "2", "--of", str(SHARDS)]) == 0
    assert capsys.readouterr().out.splitlines() == shards[1]


# AC2: a file that is not in the timing table gets the median weight of the table
def test_unknown_file_gets_the_median_weight() -> None:
    timings = {"a.py": 1.0, "b.py": 5.0, "c.py": 9.0}
    # new.py weighs 5, so it joins a.py (1) in the lighter shard, not c.py (9).
    assert shards_module.split(["a.py", "b.py", "c.py", "new.py"], [], timings, 2) == [
        ["a.py", "c.py"],
        ["b.py", "new.py"],
    ]


# AC3 adversarial: the partition check finds a missing, a duplicated and an extra file
@pytest.mark.parametrize(
    ("shards", "problem"),
    [
        ([["a.py"], []], "b.py is in no shard"),
        ([["a.py", "b.py"], ["b.py"]], "b.py is in 2 shards"),
        ([["a.py", "b.py"], ["c.py"]], "c.py is not collected"),
    ],
)
def test_adversarial_partition_problems_detected(shards: list[list[str]], problem: str) -> None:
    assert partition_problems([["a.py"], ["b.py"]], {"a.py", "b.py"}) == []
    assert partition_problems(shards, {"a.py", "b.py"}) == [problem]


# AC2 adversarial: a new test file in a new folder is found. pytest's skipped folders are not.
def test_adversarial_new_files_discovered(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [
        "tests/new/test_new.py",
        "tests/new/old_test.py",
        "tests/helper.py",
        "tests/node_modules/test_skip.py",
        "tests/.hidden/test_skip.py",
        "tests/build/test_skip.py",
    ]:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert shards_module.discover(["tests"]) == ["tests/new/old_test.py", "tests/new/test_new.py"]


# AC5 adversarial: an async test, a keyword-only fixture and a fixture that uses `images` all count.
# A variable or a string named `images` does not.
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("async def test_a(images: dict[str, str]) -> None: ...", True),
        ("def test_a(*, images): ...", True),
        ("@pytest.fixture\ndef tagged(images): ...", True),
        ("def test_a(tmp_path):\n    images = ['x']\n    assert 'images'", False),
    ],
)
def test_adversarial_image_fixture_detection(source: str, expected: bool) -> None:
    assert shards_module.uses_image_fixture(source) is expected


# AC2 adversarial: a shard number outside 1 to --of, a zero count and a missing option fail
@pytest.mark.parametrize(
    "argv",
    [
        ["--shard", "0", "--of", "4"],
        ["--shard", "5", "--of", "4"],
        ["--shard", "1", "--of", "0"],
        ["--shard", "1"],
        ["--shard", "one", "--of", "4"],
    ],
)
def test_adversarial_bad_arguments_fail(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as error:
        shards_module.main(argv)
    assert error.value.code == 2


# AC2: the table comes from a JUnit report. A class inside a file maps to the file.
def test_timings_from_junit(tmp_path: Path) -> None:
    report = tmp_path / "junit.xml"
    report.write_text(
        '<testsuites><testsuite name="pytest">'
        '<testcase classname="tests.test_shard_split" name="a" time="1.25"/>'
        '<testcase classname="tests.test_shard_split.Nested" name="b" time="2.5"/>'
        '<testcase classname="api.tests.test_app" name="c" time="0.5"/>'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )
    assert shards_module.timings_from_junit(report) == {
        "api/tests/test_app.py": 0.5,
        "tests/test_shard_split.py": 3.8,
    }


# AC2 adversarial: a class name without a test file fails, so the table never holds a wrong path
def test_adversarial_junit_unknown_file_fails(tmp_path: Path) -> None:
    report = tmp_path / "junit.xml"
    report.write_text('<testsuite><testcase classname="gone.test_x"/></testsuite>', "utf-8")
    with pytest.raises(ValueError, match="gone.test_x"):
        shards_module.timings_from_junit(report)
