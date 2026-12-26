from dataclasses import dataclass, field

from ..algo import EPacAlgo


@dataclass
class DatasetMeta:
    dataset_const: str
    # Some numeric characteristic of dataset (displayed on axis X)
    num: int
    other_params: dict[str, str] = field(default_factory=dict)


@dataclass
class AlgorithmMeta:
    algo_class: str
    extra_includes: list[str] = field(default_factory=list)
    used_other_params: list[str] = field(default_factory=list)


class AlgoBuilder:
    _COMMON_INCLUDES = ("tests/common/all_csv_configs.h", "tests/memory/algorithms.h")

    def __init__(self, algo_meta: AlgorithmMeta) -> None:
        self._algo_meta = algo_meta

    def make_main(self, dataset: DatasetMeta, extra_params: list[str]) -> str:
        assert isinstance(self._algo_meta.extra_includes, list)
        includes = sorted(list(AlgoBuilder._COMMON_INCLUDES) + self._algo_meta.extra_includes)
        include_block = "\n".join(f'#include "{incl}"' for incl in includes)

        other_params = [
            dataset.other_params[par_name] for par_name in self._algo_meta.used_other_params
        ]
        params = ", ".join([f"tests::{dataset.dataset_const}"] + other_params + extra_params)

        return (
            f"{include_block}\n"
            "\n"
            "int main() {\n"
            f"    memory::{self._algo_meta.algo_class}Memory({params});\n"
            "}\n"
        )


ALGO_BUILDERS = {
    EPacAlgo.DOMAIN_PAC: AlgoBuilder(
        AlgorithmMeta(algo_class="DomainPACVerifier", extra_includes=["tests/memory/domains.h"])
    ),
    EPacAlgo.FD_PAC: AlgoBuilder(AlgorithmMeta(algo_class="FDPACVerifier")),
    EPacAlgo.UCC_PAC: AlgoBuilder(AlgorithmMeta(algo_class="UCCPACVerifier")),
    EPacAlgo.HISTOGRAM_UCC_PAC: AlgoBuilder(
        AlgorithmMeta(
            algo_class="HistogramUCCPACVerifier",
            used_other_params=["histogram-bucket-count"],
        )
    ),
    EPacAlgo.APPROXIMATE_UCC_PAC: AlgoBuilder(
        AlgorithmMeta(
            algo_class="ApproximateHistogramUCCPACVerifier",
            used_other_params=["histogram-bucket-count"],
        )
    ),
}
