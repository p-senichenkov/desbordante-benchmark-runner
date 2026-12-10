from .benchmark_output import TestResults, AccuracyBenchmarkOutput
from .plot_data import PlotData, PlotPage, AccuracyPlots
from .statistics import EpsilonDeltaPlotData, absolute_error_percentiles, relative_error_percentiles

NUMERIC_PARAMETER_NAME = "Histogram bucket count"


def _make_error_page(
    name: str,
    numerics: list[int],
    param_name: str,
    percentiles: dict[str, EpsilonDeltaPlotData],
) -> PlotPage:
    epsilon_plot: PlotData = [{} for _ in numerics]
    delta_plot: PlotData = [{} for _ in numerics]
    for algo, data in percentiles.items():
        for points, values in ((epsilon_plot, data.epsilon), (delta_plot, data.delta)):
            for point, vertical in zip(points, values):
                point.update({f"{algo} {label}": value for label, value in vertical.items()})

    return PlotPage(
        name=name,
        axis_x_name=param_name,
        axis_x_values=numerics,
        epsilon_plot=epsilon_plot,
        delta_plot=delta_plot,
    )


def _make_test_plots(
    numerics: list[int],
    sorted_results: list[TestResults],
    param_name: str,
    baseline_algo: str,
) -> list[PlotPage]:
    result: list[PlotPage] = []
    for name, algorithms in sorted_results[0].items():
        names = [baseline_algo, *sorted(algorithms.keys() - {baseline_algo})]
        result.append(
            PlotPage(
                name=name,
                axis_x_name=param_name,
                axis_x_values=numerics,
                epsilon_plot=[
                    {algo: tests[name][algo].epsilon for algo in names}
                    for tests in sorted_results
                ],
                delta_plot=[
                    {algo: tests[name][algo].delta for algo in names}
                    for tests in sorted_results
                ],
            )
        )
    return result


def process_results(
    results: AccuracyBenchmarkOutput,
    parameter_name: str = NUMERIC_PARAMETER_NAME,
) -> AccuracyPlots:
    numerics = sorted(results.results)
    sorted_results = [results.results[num] for num in numerics]
    baseline = results.baseline_algo
    tested_algorithms = sorted(
        {algo for algorithms in sorted_results[0].values() for algo in algorithms} - {baseline}
    )
    assert tested_algorithms, "No tested algorithms"

    comparisons = {
        algo: [
            [
                (algorithms[baseline], algorithms[algo])
                for algorithms in tests.values()
                if algo in algorithms
            ]
            for tests in sorted_results
        ]
        for algo in tested_algorithms
    }

    aggregates = [
        _make_error_page(
            name,
            numerics,
            parameter_name,
            {algo: percentiles(values) for algo, values in comparisons.items()},
        )
        for name, percentiles in (
            ("Absolute error", absolute_error_percentiles),
            ("Relative error", relative_error_percentiles),
        )
    ]

    return aggregates + _make_test_plots(numerics, sorted_results, parameter_name, baseline)
