import os
import subprocess
import typing as tp
from pathlib import Path

IOWAS_SIZES = [sz * 1000 for sz in [1, 5, 10, 15, 20, 50, 100, 200, 450, 550, 650]]
REQUIRED_DATASET_ARCHIVES = (
    "datasets.zip",
    "highway-neighbors.zip",
    "performance-tests.zip",
)

EPSILON = "epsilon"
DELTA = "delta"


def toksyntax(num: int) -> str:
    magnitude_k = 0
    while num % 1000 == 0:
        magnitude_k += 1
        num //= 1000
    return f"{num}{'k' * magnitude_k}"


def iowa_fname(rows: int) -> Path:
    return Path(f"iowa{toksyntax(rows)}.csv")


# Fix absolutely harmful default check=False
def run(*args: str | os.PathLike, **kwargs: tp.Any) -> None:
    subprocess.run(args, check=True, **kwargs)


def capture(*args: str | os.PathLike, **kwargs: tp.Any) -> str:
    proc = subprocess.run(args, check=True, stdout=subprocess.PIPE, text=True, **kwargs)
    return proc.stdout


def check_desbordante_root(desbordante_root: Path) -> None:
    assert desbordante_root.is_dir()
    assert (desbordante_root / ".git").is_dir(), f"{desbordante_root} is not a git repository"


def prepare_iowas(desbordante_root: Path) -> None:
    input_data = desbordante_root / "build" / "target" / "input_data"

    for iowa_size in IOWAS_SIZES:
        out_file = input_data / iowa_fname(iowa_size)
        if not out_file.exists() or out_file.stat().st_size == 0:
            with open(out_file, "wb") as iowa_out:
                run(
                    "head",
                    "-n",
                    str(iowa_size + 1),
                    input_data / iowa_fname(1_000_000),
                    stdout=iowa_out,
                )


def build_desbordante(
    desbordante_root: Path,
    *,
    benchmarks: bool = False,
    force_fetch_datasets: bool = False,
    target: str = "",
    disable_logging: bool = True,
) -> Path:
    (desbordante_root / "build" / "CMakeCache.txt").unlink(missing_ok=True)

    cmake_args = [
        "cmake",
        "-B",
        desbordante_root / "build",
        "-S",
        desbordante_root,
        "-G",
        "Ninja",
    ]
    if benchmarks:
        cmake_args += ["-D", "DESBORDANTE_BUILD_BENCHMARKS=ON"]
    datasets_dir = desbordante_root / "datasets"
    fetch_datasets = force_fetch_datasets or any(
        not (datasets_dir / archive).is_file() for archive in REQUIRED_DATASET_ARCHIVES
    )
    if not fetch_datasets:
        cmake_args += ["-D", "DESBORDANTE_FETCH_DATASETS=OFF"]
    if disable_logging:
        cmake_args += ["-D", "DESBORDANTE_LOG_LEVEL=CRITICAL"]
    run(*cmake_args, cwd=desbordante_root)

    ninja_args = ["cmake", "--build", desbordante_root / "build", "--parallel", "8"]
    if target:
        ninja_args += ["--target", target]
    run(*ninja_args, cwd=desbordante_root)

    build_target = desbordante_root / "build" / "target"
    assert build_target.exists()
    return build_target


def check_dict_match[K, V, Res](dct: dict[K, V], trans: tp.Callable[[V], Res], msg: str) -> None:
    if not dct:
        raise ValueError("Dict is empty")
    sample: Res | None = None
    for key, value in dct.items():
        if sample is None:
            sample = trans(value)
        else:
            if sample != trans(value):
                raise ValueError(f"{msg} mismatch[{key}]: {sample} vs {trans(value)}")


def check_same_keys[K1, K2, V](dct: dict[K1, dict[K2, V]]) -> None:
    check_dict_match(dct, lambda kv: kv.keys(), "Keys")


def check_same[T](lst: tp.Iterable[T], msg: str) -> None:
    if not lst:
        return
    sample = next(iter(lst))
    for el in lst:
        if el != sample:
            raise ValueError(f"{msg} mismatch: {sample} vs {el}")
