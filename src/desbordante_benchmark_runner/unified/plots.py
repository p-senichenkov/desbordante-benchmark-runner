import typing as tp
from pathlib import Path
from dataclasses import dataclass, field

import matplotlib.pyplot as plt

from ..algo import ALGO_NAMES, EPacAlgo
from ..util import check_same

from .statistics import AxisMeta, PlotStats, UnifiedSavedData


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
    axis_x: AxisMeta
    axis_y: AxisMeta

    lines: PlotLines


@dataclass
class Plots:
    algo: EPacAlgo
    benchmark_name: str

    plots: list[Plot]


# In-place
def _substract_memory_before(lines: PlotLines) -> None:
    if "Before" in lines:
        before_values = lines["Before"]
        del lines["Before"]
        for values in lines.values():
            assert before_values.keys() == values.keys()
            for n, point in values.items():
                values[n] = PlotPoint(point.mean - before_values[n].mean, point.conf_int_half)


def _preprocess_results(results: list[PlotStats]) -> Plots:
    assert results

    metas = [res.meta for res in results]
    check_same([meta.algo for meta in metas], "Algorithm name")
    check_same([meta.benchmark_name for meta in metas], "Benchmark name")
    algo = metas[0].algo
    benchmark_name = metas[0].benchmark_name

    plots: list[Plot] = []
    for plot_stats in results:
        new_lines: PlotLines = {}
        for name, values in plot_stats.values.items():
            new_values = {
                key: PlotPoint(point.mean, point.conf_int_half) for key, point in values.items()
            }
            new_lines[name] = new_values

        _substract_memory_before(new_lines)

        plots.append(Plot(plot_stats.meta.axis_x, plot_stats.meta.axis_y, new_lines))
    return Plots(algo, benchmark_name, plots)


@dataclass(frozen=True, kw_only=True)
class UnifiedPlotOptions:
    log_x: bool = False
    log_y: bool = False
    show_title: bool = True
    plot_filter: list[str] = field(default_factory=list)

    values_from: int | None = None
    values_to: int | None = None

    y_limit: int | None = None


def _filter_values(values: tp.Iterable[int], from_: int | None, to: int | None) -> list[int]:
    def _is_valid(x: int):
        return (from_ is None or x >= from_) and (to is None or x <= to)

    return sorted(filter(_is_valid, values))


def build_plots(
    saved_data: UnifiedSavedData, output: Path | None, options: UnifiedPlotOptions
) -> None:
    assert saved_data.benchmarks

    results = _preprocess_results(saved_data.benchmarks)

    if options.plot_filter:
        plots = []
        for filter in options.plot_filter:
            for plot in results.plots:
                if plot.axis_y.name == filter:
                    plots.append(plot)
                    break
            else:
                plot_names = [plot.axis_y.name for plot in results.plots]
                raise ValueError(
                    f"No plots matched filter '{filter}'. Plot names present: {plot_names}"
                )
        if not plots:
            raise ValueError(f"Bad plot filter: '{options.plot_filter}'. No plots selected")
    else:
        plots = results.plots

    fig, axs = plt.subplots(1, len(plots), squeeze=False, figsize=(5 * len(plots), 5))
    if options.show_title:
        fig.suptitle(f"{ALGO_NAMES[results.algo]} — {results.benchmark_name}")

    for ax, result in zip(axs[0], plots):
        if options.plot_filter:
            plot_name = result.axis_y.name
            if plot_name not in options.plot_filter:
                continue

        for line_name, points in result.lines.items():
            xs = _filter_values(points.keys(), options.values_from, options.values_to)
            assert xs, "No X values selected"

            ys = [points[x].mean for x in xs]
            line = ax.plot(xs, ys, marker="o", label=line_name)[0]
            ax.fill_between(
                xs,
                [points[x].mean - points[x].conf_int_half for x in xs],
                [points[x].mean + points[x].conf_int_half for x in xs],
                color=line.get_color(),
                alpha=0.15,
            )

            if options.log_x:
                ax.set_xscale("log")
            if options.log_y:
                ax.set_yscale("log")
            if options.y_limit:
                ax.set_ylim(bottom=-50, top=options.y_limit)
        ax.set_xlabel(_axis_label(result.axis_x.name, result.axis_x.unit))
        ax.set_ylabel(_axis_label(result.axis_y.name, result.axis_y.unit))
        ax.legend()
    fig.tight_layout()

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output)
    else:
        plt.show()
