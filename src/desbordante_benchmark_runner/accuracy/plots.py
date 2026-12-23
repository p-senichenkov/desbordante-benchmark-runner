import typing as tp
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

from ..util import check_dict_match

from .plot_data import PlotData, PlotPage, AccuracyPlots


@dataclass
class PlottingOptions:
    log_x: bool = False
    log_y: bool = False

    page: str | None = None
    show_page_caption: bool = True
    variable: tp.Literal["epsilon", "delta"] | None = None


def _normalize_name(line_name: str) -> str:
    # Very crutchy, but better than nothing
    REPLACEMENTS = {
        "Histogram UCC PAC verifier": "Baseline+MH",
        "Approximate histogram UCC PAC verifier": "Baseline+MHA",
    }

    for left, right in REPLACEMENTS.items():
        line_name = line_name.replace(left, right)
    return line_name


def _build_plot(
    ax: Axes,
    plot_data: PlotData,
    line_indices: dict[str, int],
    axis_x_name: str,
    xs: list[int],
    opts: PlottingOptions,
    plot_kind: tp.Literal["epsilon", "delta"],
    show_variable_title: bool,
) -> None:
    assert plot_data and all(len(vert) for vert in plot_data)
    assert all(vert.keys() == line_indices.keys() for vert in plot_data)

    points_by_name: dict[str, list[float]] = defaultdict(list)
    for vert in plot_data:
        for line_name, value in vert.items():
            points_by_name[line_name].append(value)
    check_dict_match(points_by_name, lambda x: len(x), "Lengths")

    if show_variable_title:
        ax.set_title(plot_kind.capitalize())

    for line_name, points in points_by_name.items():
        index = line_indices[line_name]
        ax.plot(
            xs,
            points,
            color=f"C{index % 10}",
            linestyle=("--", "-", ":", "-.")[index % 4],
            marker=("x", "o", "s", "^")[index % 4],
            markerfacecolor="none",
            label=_normalize_name(line_name),
        )

    if opts.log_x:
        ax.set_xscale("log")
    if opts.log_y:
        ax.set_yscale("log")
    if plot_kind == "delta":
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
) -> None:
    assert page.epsilon_plot and len(page.epsilon_plot) == len(page.delta_plot)

    line_indices = {name: index for index, name in enumerate(_get_line_names(page.epsilon_plot))}

    def _build_eps_plot(ax: Axes, show_var_title: bool):
        _build_plot(
            ax,
            page.epsilon_plot,
            line_indices,
            page.axis_x_name,
            page.axis_x_values,
            opts,
            "epsilon",
            show_var_title,
        )

    def _build_delta_plot(ax: Axes, show_var_title: bool):
        _build_plot(
            ax,
            page.delta_plot,
            line_indices,
            page.axis_x_name,
            page.axis_x_values,
            opts,
            "delta",
            show_var_title,
        )

    if opts.variable is None:
        eps_ax, delta_ax = fig.subplots(1, 2, squeeze=True)
        if opts.show_page_caption:
            fig.suptitle(page.name, fontsize=14)

        _build_eps_plot(eps_ax, True)
        _build_delta_plot(delta_ax, True)
    elif opts.variable == "epsilon":
        _build_eps_plot(plt.gca(), False)
    else:
        assert opts.variable == "delta"
        _build_delta_plot(plt.gca(), False)


def _build_page_plot(page: PlotPage, opts: PlottingOptions) -> Figure:
    x_size = 12 if opts.variable is None else 6
    fig = plt.figure(figsize=(x_size, 5), layout="constrained")
    _draw_page(fig, page, opts)
    return fig


def _build_pdf_pages(plots: AccuracyPlots, output: Path, opts: PlottingOptions) -> None:
    with PdfPages(output) as pdf:
        for page in plots:
            fig = _build_page_plot(page, opts)
            pdf.savefig(fig)
            plt.close(fig)


def _build_single_page(
    page_name: str, plots: AccuracyPlots, output: Path | None, opts: PlottingOptions
) -> None:
    plot: PlotPage | None = None
    for pl in plots:
        if pl.name == opts.page:
            plot = pl
            break
    assert plot is not None

    opts.show_page_caption = False
    fig = _build_page_plot(plot, opts)
    if output:
        fig.savefig(output)
    else:
        plt.show()


def build_plots(plots: AccuracyPlots, output: Path | None, opts: PlottingOptions) -> None:
    assert plots

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)

    if opts.page:
        _build_single_page(opts.page, plots, output, opts)
    else:
        assert output, "output must be specified without page-name"
        _build_pdf_pages(plots, output, opts)
