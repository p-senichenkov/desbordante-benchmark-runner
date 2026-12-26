import typing as tp
from enum import StrEnum


class EPacAlgo(StrEnum):
    DOMAIN_PAC = "domain-pac"
    FD_PAC = "fd-pac"
    UCC_PAC = "ucc-pac"
    HISTOGRAM_UCC_PAC = "histogram-ucc-pac"
    APPROXIMATE_UCC_PAC = "approximate-histogram-ucc-pac"
    UCC_PAC_NO_METRIZER = "ucc-pac-no-metrizer"


# Human-readable names
ALGO_NAMES: dict[EPacAlgo, str] = {
    EPacAlgo.DOMAIN_PAC: "Domain PAC verifier",
    EPacAlgo.FD_PAC: "FD PAC verifier",
    EPacAlgo.UCC_PAC: "UCC PAC verifier",
    EPacAlgo.HISTOGRAM_UCC_PAC: "Histogram UCC PAC verifier",
    EPacAlgo.APPROXIMATE_UCC_PAC: "Approximate Histogram UCC PAC verifier",
}


def sorted_algos(algos: tp.Iterable[EPacAlgo]) -> list[EPacAlgo]:
    result: list[EPacAlgo] = []
    for algo in EPacAlgo:
        if algo in algos:
            result.append(algo)
    return result
