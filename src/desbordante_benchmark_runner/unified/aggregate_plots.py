from pathlib import Path
from dataclasses import dataclass

import matplotlib.pyplot as plt

from .plots import Plot, Plots, UnifiedSavedData, _preprocess_results, _axis_label, _convert_values

from ..algo import EPacAlgo


@dataclass(frozen=True)
class AggregateUnifiedPlotsOptions:
    y_limit: int | None = None


def _algo_name(algo: EPacAlgo) -> str:
    # Aaa! Crutch!
    return {
        EPacAlgo.UCC_PAC_NO_METRIZER: "Baseline",
        EPacAlgo.UCC_PAC: "Baseline+M",
        EPacAlgo.HISTOGRAM_UCC_PAC: "Baseline+MH",
        EPacAlgo.APPROXIMATE_UCC_PAC: "Baseline+MHA",
    }[algo]


def _get_plot(plotss: list[Plots], name: str) -> dict[str, Plot]:
    result: dict[str, Plot] = {}
    for plots in plotss:
        algo_name = _algo_name(plots.algo)
        matching_plots = [plot for plot in plots.plots if plot.axis_y.name == name]
        assert len(matching_plots) == 1
        result[algo_name] = matching_plots[0]
    return result


def build_aggregate_unified_plots(
    inputs: list[Path],
    output: Path | None,
    line_name: str,
    plot_filter: str,
    options: AggregateUnifiedPlotsOptions = AggregateUnifiedPlotsOptions(),
) -> None:
    saved_datas = [UnifiedSavedData.load(inp.read_text()) for inp in inputs]
    results = [_preprocess_results(sd.benchmarks) for sd in saved_datas]
    plots = _get_plot(results, plot_filter)
    assert plots

    for idx, (algo, plot) in enumerate(plots.items()):
        line = plot.lines[line_name]
        xs = sorted(line.keys())

        values, unit = _convert_values([line[x] for x in xs], plot.axis_y.unit)

        ys = [val.mean for val in values]
        errs = [val.conf_int_half for val in values]

        plt.errorbar(
            xs,
            ys,
            errs,
            label=algo,
            linestyle=("--", "-", ":", "-.")[idx % 4],
        )

    plt.xlabel(_axis_label(plot.axis_x.name, plot.axis_x.unit))
    plt.ylabel(_axis_label(plot.axis_y.name, unit))
    plt.legend()

    if output:
        plt.savefig(output)
    else:
        plt.show()
