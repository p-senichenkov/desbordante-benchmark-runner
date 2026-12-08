import typing as tp
from collections.abc import Generator
from pathlib import Path
from dataclasses import dataclass
from enum import StrEnum

from ..algo import EPacAlgo
from ..util import IOWAS_SIZES, prepare_iowas, toksyntax
from .algo_meta import DatasetMeta
from .runner import run_unified_benchmarks

from .statistics import PlotStats


IOWAS_LOW_ARITIES_EXTRA_PARAMS = {
    EPacAlgo.DOMAIN_PAC: ["{2, 3, 8, 9}", "memory::kIowaLowArityBall"],
    EPacAlgo.FD_PAC: ["{2, 3}", "{8, 9}"],
    EPacAlgo.UCC_PAC: ["{2, 3, 8, 9}"],
}
IOWAS_LOW_ARITIES_EXTRA_PARAMS[EPacAlgo.HISTOGRAM_UCC_PAC] = IOWAS_LOW_ARITIES_EXTRA_PARAMS[
    EPacAlgo.UCC_PAC
]

IOWAS_LOW_ARITIES_DATASETS = [
    DatasetMeta(
        dataset_const=f"kIowa{toksyntax(size)}",
        num=size,
        other_params={"histogram-bucket-count": "1000"},
    )
    for size in IOWAS_SIZES
]

IOWA10K_HISTOGRAM_BUCKET_COUNTS = [
    DatasetMeta(
        dataset_const="kIowa10k",
        num=bucket_count,
        other_params={"histogram-bucket-count": str(bucket_count)},
    )
    for bucket_count in [10, 100, 1000, 10_000, 100_000]
]


@dataclass
class UnifiedSuiteMeta:
    datasets: list[DatasetMeta]
    extra_params: dict[EPacAlgo, list[str]]
    name: str
    dataset_size_unit: str
    prepare_datasets: tp.Callable[[Path], None] | None = None
    allowed_algos: set[EPacAlgo] | None = None


class ESuite(StrEnum):
    IOWAS_LOW_ARITTIES = "iowas-low-arities"
    IOWA10K_HISTOGRAM_BUCKET_COUNTS = "iowa10k-hist"


SUITE_NAME_TO_META = {
    ESuite.IOWAS_LOW_ARITTIES: UnifiedSuiteMeta(
        IOWAS_LOW_ARITIES_DATASETS,
        IOWAS_LOW_ARITIES_EXTRA_PARAMS,
        "Iowas low arities",
        "rows",
        prepare_datasets=prepare_iowas,
    ),
    ESuite.IOWA10K_HISTOGRAM_BUCKET_COUNTS: UnifiedSuiteMeta(
        IOWA10K_HISTOGRAM_BUCKET_COUNTS,
        IOWAS_LOW_ARITIES_EXTRA_PARAMS,
        "Iowa10k histogram bucket counts",
        "buckets",
        prepare_datasets=prepare_iowas,
        allowed_algos={EPacAlgo.HISTOGRAM_UCC_PAC},
    ),
}


def run_unified_benchmark(
    desbordante_root: Path,
    suite_name: ESuite,
    algorithm: EPacAlgo,
    test_from: int,
    test_to: int,
    repeats: int,
) -> Generator[list[PlotStats]]:
    if suite_name not in SUITE_NAME_TO_META:
        raise ValueError(f"Unknown test suite: {suite_name.value}")
    meta = SUITE_NAME_TO_META[suite_name]
    if meta.allowed_algos is not None and algorithm not in meta.allowed_algos:
        raise ValueError(
            f"Suite {suite_name.value} is not implemented for algorithm {algorithm.value}"
        )

    if meta.prepare_datasets:
        meta.prepare_datasets(desbordante_root)
    return run_unified_benchmarks(
        meta.extra_params,
        meta.datasets,
        desbordante_root,
        algorithm,
        test_from,
        test_to,
        repeats,
        meta.name,
        meta.dataset_size_unit,
    )
