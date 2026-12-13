from collections import defaultdict
from pathlib import Path

from .statistics import LineValues, Lines, StatsMeta, PlotStats, UnifiedSavedData

from ..util import check_dict_match


def _assert_list_same[T](lst: list[T], msg: str) -> None:
    assert all(value == lst[0] for value in lst), msg


def _assert_disjoint[T](sets: list[set[T]], msg: str) -> None:
    all_values = {val for se in sets for val in se}
    assert len(all_values) == sum(len(se) for se in sets), msg


def _merge_unified(saved_data: list[UnifiedSavedData]) -> UnifiedSavedData:
    system_infos = [data.system_info for data in saved_data]
    assert system_infos
    _assert_list_same(system_infos, "Cannot merge: system infos differ")
    system_info = system_infos[0]

    all_benchmakrs = [data.benchmarks for data in saved_data]
    assert all_benchmakrs
    assert all(benchmarks for benchmarks in all_benchmakrs)

    values_by_meta: dict[StatsMeta, list[Lines]] = defaultdict(list)
    for benchmarks in all_benchmakrs:
        for bench in benchmarks:
            values_by_meta[bench.meta].append(bench.values)
    assert len(values_by_meta) == len(all_benchmakrs[0])
    check_dict_match(values_by_meta, lambda liness: len(liness), "Lines count")

    new_stats_by_meta: dict[StatsMeta, Lines] = {}
    for meta, liness in values_by_meta.items():
        _assert_list_same([lines.keys() for lines in liness], "Cannot merge: lines keys mismatch")
        line_values_by_keys: dict[str, list[LineValues]] = defaultdict(list)
        for lines in liness:
            for key, line in lines.items():
                line_values_by_keys[key].append(line)
        check_dict_match(line_values_by_keys, lambda valuess: len(valuess), "Line values count")

        # The main part: check that numerics are disjoint
        new_lines: Lines = {}
        for key, valuess in line_values_by_keys.items():
            _assert_disjoint(
                [set(values.keys()) for values in valuess],
                "Cannot merge: line values are not disjoint",
            )
            merged_values = {k: v for values in valuess for k, v in values.items()}
            new_lines[key] = merged_values

        new_stats_by_meta[meta] = new_lines

    new_stats: list[PlotStats] = [
        PlotStats(meta, lines) for meta, lines in new_stats_by_meta.items()
    ]
    return UnifiedSavedData(system_info, new_stats)


def merge_unified(inputs: list[Path], output: Path) -> None:
    saved_data = [UnifiedSavedData.load(inp.read_text()) for inp in inputs]
    merged = _merge_unified(saved_data)
    output.write_text(merged.dump())
