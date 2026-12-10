import typing as tp
from dataclasses import dataclass

import numpy

from .benchmark_output import EpsilonDelta
from .plot_data import PlotData


type Comparisons = list[tuple[EpsilonDelta, EpsilonDelta]]


def _percentiles(
    sorted_results: list[Comparisons],
    get_value: tp.Callable[[EpsilonDelta, EpsilonDelta], float],
) -> PlotData:
    PERCENTILE_POINTS = (90, 100)

    result: PlotData = []
    for test_results in sorted_results:
        percentile_values = [
            float(value)
            for value in numpy.percentile(
                [get_value(baseline, actual) for baseline, actual in test_results],
                PERCENTILE_POINTS,
                method="linear",
            )
        ]

        result.append({
            f"p{percentile_point}": percentile_value
            for percentile_point, percentile_value in zip(PERCENTILE_POINTS, percentile_values)
        })
    return result


@dataclass
class EpsilonDeltaPlotData:
    epsilon: PlotData
    delta: PlotData


def _epsilon_delta_percentiles(
    sorted_results: list[Comparisons],
    get_value: tp.Callable[[float, float], float],
) -> EpsilonDeltaPlotData:
    return EpsilonDeltaPlotData(
        epsilon=_percentiles(
            sorted_results, lambda baseline, actual: get_value(baseline.epsilon, actual.epsilon)
        ),
        delta=_percentiles(
            sorted_results, lambda baseline, actual: get_value(baseline.delta, actual.delta)
        ),
    )


def _absolute_error(baseline: float, actual: float) -> float:
    return abs(actual - baseline)


def _relative_error(baseline: float, actual: float) -> float:
    error = _absolute_error(baseline, actual)
    if baseline == 0:
        return error
    return error / baseline


def absolute_error_percentiles(sorted_results: list[Comparisons]) -> EpsilonDeltaPlotData:
    return _epsilon_delta_percentiles(sorted_results, _absolute_error)


def relative_error_percentiles(sorted_results: list[Comparisons]) -> EpsilonDeltaPlotData:
    return _epsilon_delta_percentiles(sorted_results, _relative_error)
