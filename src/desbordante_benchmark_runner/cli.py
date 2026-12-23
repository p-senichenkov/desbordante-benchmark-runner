import typing as tp
from pathlib import Path

import click

from .algo import EPacAlgo
from .util import check_desbordante_root

from .unified.plots import UnifiedPlotOptions, build_plots as build_unified_plots
from .unified.aggregate_plots import AggregateUnifiedPlotsOptions, build_aggregate_unified_plots
from .unified.statistics import UnifiedSavedData
from .unified.benchmarks import ESuite, run_unified_benchmark
from .unified.merge import merge_unified

from .accuracy.runner import run_accuracy_benchmarks, build_accuracy_plots

DESBORDANTE_ROOT_TYPE = click.Path(path_type=Path, dir_okay=True, file_okay=False, exists=True)
OUTPUT_PATH = click.Path(path_type=Path, dir_okay=False, allow_dash=False)
INPUT_PATH = click.Path(path_type=Path, dir_okay=False, allow_dash=False, exists=True)

DEFAULT_DESBORDANTE_ROOT = Path.home() / "Desbordante"

POSITIVE_INT = click.IntRange(min=1)


@click.group()
def cli() -> None:
    """Benchmark Desbordante and build plots from benchmark reports."""


@cli.command()
@click.option(
    "-d", "--desbordante-root", type=DESBORDANTE_ROOT_TYPE, default=DEFAULT_DESBORDANTE_ROOT
)
@click.option("-s", "--test-suite", type=ESuite, required=True)
@click.option("-a", "--algorithm", type=EPacAlgo, required=True)
@click.option("-o", "--output", type=OUTPUT_PATH, required=True)
@click.option("--test-from", type=POSITIVE_INT, default=1, show_default=True)
@click.option("-n", "--test-to", type=int, default=-1, show_default=True)
@click.option("-r", "--repeats", type=click.IntRange(min=3), default=8, show_default=True)
def unified(
    desbordante_root: Path,
    test_suite: ESuite,
    algorithm: EPacAlgo,
    output: Path,
    test_from: int,
    test_to: int,
    repeats: int,
) -> None:
    if test_to > 0 and test_from > test_to:
        raise click.BadParameter("must be at least --test-from", param_hint="--test-to")
    check_desbordante_root(desbordante_root)
    run_unified_benchmark(
        desbordante_root, test_suite, algorithm, test_from, test_to, repeats, output
    )


@cli.command()
@click.option("-i", "--input", type=INPUT_PATH, required=True)
@click.option("-o", "--output", type=OUTPUT_PATH)
@click.option("-l", "--log-x", is_flag=True)
@click.option("--log-y", is_flag=True)
@click.option("--show-title/--no-show-title", default=True)
@click.option("-f", "--plot-filter", type=str, multiple=True)
@click.option("--values-from", type=int)
@click.option("--values-to", type=int)
@click.option("--y-limit", type=int)
def plot(
    input: Path,
    output: Path | None,
    log_x: bool,
    log_y: bool,
    show_title: bool,
    plot_filter: list[str],
    values_from: int | None,
    values_to: int | None,
    y_limit: int | None,
) -> None:
    build_unified_plots(
        UnifiedSavedData.load(input.read_text(encoding="utf-8")),
        output,
        UnifiedPlotOptions(
            log_x=log_x,
            log_y=log_y,
            show_title=show_title,
            plot_filter=plot_filter,
            values_from=values_from,
            values_to=values_to,
            y_limit=y_limit,
        ),
    )


@cli.command()
@click.option("-i", "--input", type=INPUT_PATH, required=True, multiple=True)
@click.option("-o", "--output", type=OUTPUT_PATH)
@click.option("-l", "--line", type=str, required=True)
@click.option("-f", "--plot-filter", type=str, required=True)
@click.option("--y-limit", type=int)
def aggregate_unified_plot(
    input: list[Path], output: Path | None, line: str, plot_filter: str, y_limit: int | None
) -> None:
    build_aggregate_unified_plots(
        input, output, line, plot_filter, AggregateUnifiedPlotsOptions(y_limit=y_limit)
    )


@cli.command()
@click.option("-i", "--input", type=INPUT_PATH, multiple=True, required=True)
@click.option("-o", "--output", type=OUTPUT_PATH, required=True)
def unified_merge(input: list[Path], output: Path) -> None:
    merge_unified(input, output)


@cli.command()
@click.option(
    "-d", "--desbordante-root", type=DESBORDANTE_ROOT_TYPE, default=DEFAULT_DESBORDANTE_ROOT
)
@click.option("-n", "--numeric", type=POSITIVE_INT, multiple=True, required=True)
@click.option("-o", "--output", type=OUTPUT_PATH, required=True)
def accuracy(desbordante_root: Path, numeric: list[int], output: Path) -> None:
    run_accuracy_benchmarks(desbordante_root, numeric, output)


@cli.command()
@click.option("-i", "--input", type=INPUT_PATH, required=True)
@click.option("-o", "--output", type=OUTPUT_PATH)
@click.option("-l", "--log-x", is_flag=True, help="Use logarithmic scale on axis X")
@click.option("-p", "--page-name", type=str)
@click.option("-v", "--variable", type=click.Choice(["epsilon", "delta"]))
@click.option("--log-y", is_flag=True)
def accuracy_plot(
    input: Path,
    output: Path | None,
    log_x: bool,
    page_name: str | None,
    variable: tp.Literal["epsilon", "delta"] | None,
    log_y: bool,
) -> None:
    build_accuracy_plots(input, output, log_x, page_name, variable, log_y)


if __name__ == "__main__":
    cli()
