import typing as tp
from contextlib import nullcontext
from pathlib import Path
import re
from collections import defaultdict
from dataclasses import dataclass

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from matplotlib.widgets import Button

from ..util import check_dict_match

from .plot_data import PlotData, PlotPage, AccuracyPlots


@dataclass
class PlottingOptions:
    log_x: bool = False
    fixed_delta_lim: bool = False


def _build_plot(
    ax: Axes,
    plot_data: PlotData,
    line_indices: dict[str, int],
    axis_x_name: str,
    xs: list[int],
    opts: PlottingOptions,
    plot_kind: tp.Literal["epsilon", "delta"],
) -> None:
    assert plot_data and all(len(vert) for vert in plot_data)
    assert all(vert.keys() == line_indices.keys() for vert in plot_data)

    points_by_name: dict[str, list[float]] = defaultdict(list)
    for vert in plot_data:
        for line_name, value in vert.items():
            points_by_name[line_name].append(value)
    check_dict_match(points_by_name, lambda x: len(x), "Lengths")

    for line_name, points in points_by_name.items():
        index = line_indices[line_name]
        ax.plot(
            xs,
            points,
            color=f"C{index % 10}",
            linestyle=("--", "-", ":", "-.")[index % 4],
            marker=("x", "o", "s", "^")[index % 4],
            markerfacecolor="none",
            label=line_name,
        )

    if opts.log_x:
        ax.set_xscale("log")
    if opts.fixed_delta_lim and plot_kind == "delta":
        ax.set_ylim(0, 1)

    ax.set_xlabel(axis_x_name)
    ax.legend()


def _get_line_names(data: PlotData) -> list[str]:
    assert all(vert.keys() == data[0].keys() for vert in data)
    return list(data[0].keys())


def _draw_page(
    fig: Figure,
    page: PlotPage,
    opts: PlottingOptions,
) -> tuple[Axes, Axes]:
    assert page.epsilon_plot and len(page.epsilon_plot) == len(page.delta_plot)

    eps_ax, delta_ax = fig.subplots(1, 2, squeeze=True)
    fig.suptitle(page.name, fontsize=14)
    line_indices = {name: index for index, name in enumerate(_get_line_names(page.epsilon_plot))}

    _build_plot(eps_ax, page.epsilon_plot, line_indices, page.axis_x_name, page.axis_x_values, opts, "epsilon")
    _build_plot(delta_ax, page.delta_plot, line_indices, page.axis_x_name, page.axis_x_values, opts, "delta")

    return eps_ax, delta_ax


def _build_page_plot(page: PlotPage, opts: PlottingOptions) -> Figure:
    fig = plt.figure(figsize=(max(12, 12), 5), layout="constrained")
    _draw_page(fig, page, opts)
    return fig


def build_plots(plots: AccuracyPlots, output: Path, opts: PlottingOptions) -> None:
    assert plots

    output.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(output) as pdf:
        for index, page in enumerate(plots, start=1):
            fig = _build_page_plot(page, opts)
            pdf.savefig(fig)
            plt.close(fig)
