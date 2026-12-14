from pathlib import Path
from dataclasses import dataclass

import matplotlib.pyplot as plt

from ..algo import ALGO_NAMES

from .statistics import StatsMeta, PlotStats, UnifiedSavedData


def _axis_label(name: str, unit: str) -> str:
    return f"{name}, {unit}" if unit else name


@dataclass
class PlotPoint:
    mean: float
    conf_int_half: float


type PlotLine = dict[int, PlotPoint]
type PlotLines = dict[str, PlotLine]


@dataclass
class Plot:
    meta: StatsMeta
    values: PlotLines


# In-place
def _substract_memory_before(lines: PlotLines) -> None:
    if "Before" in lines:
        before_values = lines["Before"]
        del lines["Before"]
        for values in lines.values():
            assert before_values.keys() == values.keys()
            for n, point in values.items():
                values[n] = PlotPoint(point.mean - before_values[n].mean, point.conf_int_half)


def _preprocess_results(results: list[PlotStats]) -> list[Plot]:
    plots: list[Plot] = []
    for plot_stats in results:
        new_lines: PlotLines = {}
        for name, values in plot_stats.values.items():
            new_values = {
                key: PlotPoint(point.mean, point.conf_int_half) for key, point in values.items()
            }
            new_lines[name] = new_values

        _substract_memory_before(new_lines)

        plots.append(Plot(plot_stats.meta, new_lines))
    return plots


@dataclass(frozen=True, kw_only=True)
class UnifiedPlotOptions:
    log_x: bool = False


def build_plots(
    saved_data: UnifiedSavedData,
    output: Path | None,
    options: UnifiedPlotOptions = UnifiedPlotOptions(),
) -> None:
    assert saved_data.benchmarks

    results = _preprocess_results(saved_data.benchmarks)

    fig, axs = plt.subplots(1, len(results), squeeze=False, figsize=(5 * len(results), 5))
    for ax, result in zip(axs[0], results):
        meta = result.meta
        for line_name, points in result.values.items():
            xs = sorted(points)
            ys = [points[x].mean for x in xs]
            line = ax.plot(xs, ys, marker="o", label=line_name)[0]
            ax.fill_between(
                xs,
                [points[x].mean - points[x].conf_int_half for x in xs],
                [points[x].mean + points[x].conf_int_half for x in xs],
                color=line.get_color(),
                alpha=0.15,
                label=f"{line_name}: 95% CI",
            )

            if options.log_x:
                ax.set_xscale("log")
        ax.set_title(f"{ALGO_NAMES[meta.algo]} — {meta.benchmark_name}")
        ax.set_xlabel(_axis_label(meta.axis_x.name, meta.axis_x.unit))
        ax.set_ylabel(_axis_label(meta.axis_y.name, meta.axis_y.unit))
        ax.legend()
    fig.tight_layout()

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output)
    else:
        plt.show()
