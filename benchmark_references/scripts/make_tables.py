"""Render benchmark_references/README.md from the FFCL and reference cell files.

Inputs : benchmark/bin/results/cells/<key>.json             (ffcl_benchmark)
         benchmark_references/bin/results/cells/<key>.json  (refbench_* and benchmark_reference.py)
Output : benchmark_references/README.md

Every table cell is **library time ÷ FFCL time**: `< 1` means the library is faster, `> 1` means it
is slower, and FFCL's own column is `1.00`. The FFCL cell also carries the absolute FFCL ms and the
winner cell the winner's absolute ms, so any number in a row is recoverable:

    winner_ms = winner_ratio * ffcl_ms

A cell file holds one JSON measurement per dataset; a table cell is the geometric mean of those
per-dataset means, in milliseconds. Nothing here re-runs anything.

This pass measures the reference libraries in matrix.SELECTED_REFERENCES: the two best per workload
family plus `clustering` (DBSCAN, the whole HDBSCAN family, KMeans) and `eleobert` (sequential 2-D/3-D
DBSCAN). The other adapters still build and can be measured one cell at a time with the per-cell CLI.
"""

import argparse
import glob
import json
import math
import os
import platform
import re
import subprocess
import sys

SCRIPTS_DIR = os.path.dirname(os.path.realpath(__file__))
REFERENCES_DIR = os.path.dirname(SCRIPTS_DIR)
REPO_ROOT = os.path.dirname(REFERENCES_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "benchmark", "scripts"))
import cpu_topology  # noqa: E402
import matrix  # noqa: E402


def sanitize_display_text(text):
    """Remove hyphens and dashes from rendered prose while preserving inline code spans."""
    if not text:
        return ""
    parts = re.split(r"(`[^`]*`)", text)
    cleaned = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            cleaned.append(part)
            continue
        s = part
        s = re.sub(r"\b(\d+)-D\b", r"\1D", s)
        s = re.sub(r"\bx86-64\b", "x86 64", s)
        placeholders = []
        def _stash(match):
            placeholders.append(f"`{match.group(1)}`")
            return f"\x00CODE{len(placeholders) - 1}\x00"
        s = re.sub(r"\b(clang-[0-9][0-9.\-]*|[0-9]+(?:\.[0-9]+)+-[0-9a-zA-Z.~+\-]+)\b", _stash, s)
        s = re.sub(r"(\d+(?:\.\d+)?)\s*–\s*(\d+(?:\.\d+)?)", r"\1 to \2", s)
        s = s.replace("—", ", ").replace("–", " to ")
        s = re.sub(r"(?<=\w)-(?=\w)", " ", s)
        for p_idx, token in enumerate(placeholders):
            s = s.replace(f"\x00CODE{p_idx}\x00", token)
        s = re.sub(r"\s+,", ",", s)
        s = re.sub(r" {2,}", " ", s)
        cleaned.append(s)
    return "".join(cleaned).strip()

FFCL_CELLS = os.environ.get("FFCL_CELLS_DIR") or os.path.join(
    REPO_ROOT, "benchmark", "bin", "results", "cells"
)
REF_CELLS = os.environ.get("FFCL_REF_CELLS_DIR") or os.path.join(
    REFERENCES_DIR, "bin", "results", "cells"
)
README_PATH = os.path.join(REFERENCES_DIR, "README.md")

# Column order: FFCL first, then the references. Every table carries all of them, with a dash where a
# library was not measured, so a reader scanning down the document never re-reads a header.
REFERENCE_ORDER = ["pico_tree", "arborx", "pdbscan", "wangyiqiu", "mlpack", "sklearn", "clustering", "eleobert"]
COLUMNS         = ["ffcl"] + REFERENCE_ORDER


def geometric_mean_ms(rows):
    return math.exp(sum(math.log(r["mean"]) for r in rows) / len(rows)) * 1000.0


def expected_stage(library, algorithm):
    if library == "ffcl":
        return matrix.FFCL_ALGORITHMS[algorithm]
    return matrix.REFERENCE_ALGORITHMS[library][algorithm]


def load_cells(directory):
    """(library, algorithm, k, dim, n, threads) -> ms, from the cell files.

    A knn or radius cell file also contains the tree build the query ran against; only the row's own
    stage is averaged, because the build is the stated exception to the cumulative rule.
    """
    cells = {}
    for path in sorted(glob.glob(os.path.join(directory, "*.json"))):
        cell = matrix.parse_key(os.path.basename(path)[:-5])
        _, stage = expected_stage(cell["library"], cell["algorithm"])
        rows = [json.loads(line) for line in open(path) if line.strip()]
        rows = [r for r in rows if r["stage"] == stage]
        if len(rows) != len(matrix.DATASETS):
            continue
        cells[(cell["library"], cell["algorithm"], cell["k"], cell["dim"], cell["n"], cell["threads"])] = (
            geometric_mean_ms(rows)
        )
    return cells


def cpu_model():
    if sys.platform == "darwin":
        try:
            brand = subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True, stderr=subprocess.DEVNULL
            ).strip()
            if brand:
                return brand
        except (OSError, subprocess.CalledProcessError):
            pass
    try:
        with open("/proc/cpuinfo") as stream:
            for line in stream:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown CPU"


def compiler():
    """The compiler the FFCL benchmark was actually built with.

    Read from the benchmark's CMake cache rather than guessing a name: the C++17 branch builds with
    the system g++ and the g++-16 branch with g++-16, and the report has to say which one produced
    the FFCL column.
    """
    cache = os.path.join(REPO_ROOT, "benchmark", "build", "CMakeCache.txt")
    compiler_path = None
    try:
        with open(cache) as stream:
            for line in stream:
                if line.startswith("CMAKE_CXX_COMPILER:"):
                    compiler_path = line.split("=", 1)[1].strip()
                    break
    except Exception:
        pass
    for candidate in ([compiler_path] if compiler_path else []) + ["c++", "g++", "g++-16"]:
        try:
            first = subprocess.check_output([candidate, "--version"], text=True).splitlines()[0].strip()
            if sys.platform == "darwin" and os.path.exists("/opt/homebrew/opt/libomp"):
                ver = os.path.basename(os.path.realpath("/opt/homebrew/opt/libomp"))
                return f"{first} + Homebrew libomp {ver}"
            return first
        except Exception:
            continue
    return "unknown"


def governor():
    if sys.platform == "darwin":
        try:
            ver = subprocess.check_output(["sw_vers", "-productVersion"], text=True).strip()
            return f"macOS {ver} (Darwin {platform.release()}, {platform.machine()}, AC power)"
        except (OSError, subprocess.CalledProcessError):
            return "macOS"
    try:
        with open("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor") as stream:
            return stream.read().strip()
    except OSError:
        return "unknown"


def fmt_ms(value):
    if value is None:
        return "·"
    if value >= 100:
        return f"{value:.0f}"
    if value >= 10:
        return f"{value:.1f}"
    return f"{value:.2f}" if value >= 1 else f"{value:.6f}"


def row_label(algorithm, k, row=None):
    """The workload label, with a double dagger when no complete reference competes in the row.

    A partial cell (marked †) is not competition: it is shown but excluded from the winner, so a row
    whose only reference cells are partial is still FFCL-only for ranking purposes.
    """
    label = f"{algorithm} k={k}" if k else algorithm
    if row is not None:
        references = row[1:-1]
        if all(cell == "·" or cell.endswith("†") for cell in references):
            label += " ‡"
    return label


def value(cells, library, algorithm, k, dim, n, threads):
    return cells.get((library, algorithm, k, dim, n, threads))


def complete_references(algorithm):
    """The measured references that actually finish this stage, in display order."""
    return [
        library
        for library in matrix.SELECTED_REFERENCES.get(algorithm, [])
        if (library, algorithm) not in matrix.INCOMPLETE
    ]


def libraries_for(algorithm, dim, threads):
    """The reference libraries that produce a cell for this row, in display order.

    Includes partial rows (marked †); callers that rank exclude them.
    """
    libraries = []
    for library in REFERENCE_ORDER:
        if library not in complete_references(algorithm):
            continue
        if threads == 6 and library not in matrix.PARALLEL_LIBRARIES:
            continue
        if library == "wangyiqiu" and dim < 2:
            continue
        if library == "pdbscan" and dim < 2:
            continue
        if library == "eleobert" and dim not in (2, 3):
            continue
        if library == "arborx" and algorithm == "dbscan" and dim > 4:
            continue
        libraries.append(library)
    return libraries


def contending_libraries(algorithm, dim, threads):
    """The libraries that actually compete for the winner cell: complete rows only."""
    return [
        library
        for library in libraries_for(algorithm, dim, threads)
        if (library, algorithm) not in matrix.PARTIAL
    ]


def header(leading):
    """One uniform column set for every table: the leading columns, every library, the winner."""
    return leading + [matrix.SHORT[library] for library in COLUMNS] + ["winner"]


def row_cells(cells, algorithm, k, dim, n, threads):
    """The FFCL cell, one cell per reference column, and the winner cell, for one table row."""
    ffcl_ms = value(cells, "ffcl", algorithm, k, dim, n, threads)
    # FFCL is its own baseline: its ratio is 1.00 and it is an entrant like any other, so it wins every
    # row it was measured in that no complete reference beats. A reference beats it only below 1.00, so
    # the winner is the smallest ratio.
    best = ("ffcl", 1.0, ffcl_ms) if ffcl_ms is not None else None
    # A row with no complete reference has nothing to win against, so the winner column is a dash and
    # FFCL's own column keeps the absolute time.
    contended = False

    row = [f"1.00 ({fmt_ms(ffcl_ms)} ms)" if ffcl_ms is not None else "·"]
    for library in REFERENCE_ORDER:
        library_ms = value(cells, library, algorithm, k, dim, n, threads)
        if library_ms is None or ffcl_ms is None or (library, algorithm) in matrix.INCOMPLETE:
            row.append("·")
            continue
        ratio = library_ms / ffcl_ms
        text  = f"{ratio:.2f}"
        if (library, algorithm) in matrix.PARTIAL:
            text += " †"
        else:
            contended = True
            if best is None or ratio < best[1]:
                # strictly smaller, so a reference tying FFCL at 1.00 leaves FFCL as the winner
                best = (library, ratio, library_ms)
        row.append(text)

    if best is None or not contended:
        row.append("·")
    else:
        row.append(f"**{matrix.SHORT[best[0]]}** ({best[1]:.2f}×, {fmt_ms(best[2])} ms)")
    return row


def table(cells, dim, n, threads):
    algorithms = [a for a in matrix.ROW_ORDER if a not in matrix.CAP_ALGORITHMS]
    lines      = ["| " + " | ".join(header(["workload"])) + " |", "|" + "---|" * (len(COLUMNS) + 2)]

    for algorithm in algorithms:
        ks = matrix.KS if algorithm in matrix.K_DEPENDENT else [0]
        for k in ks:
            row = row_cells(cells, algorithm, k, dim, n, threads)
            lines.append(f"| {row_label(algorithm, k, row)} | " + " | ".join(row) + " |")
    return "\n".join(lines)


def capped_table(cells, threads, dims):
    """The 5 000-sample rows, with the same library columns as the tables above."""
    lines = [
        "| " + " | ".join(header(["dim", "workload"])) + " |",
        "|" + "---|" * (len(COLUMNS) + 3),
    ]
    for dim in dims:
        for algorithm, k in (("mst_single", 2), ("kmedoids", 0)):
            row = row_cells(cells, algorithm, k, dim, matrix.CAP_SAMPLES, threads)
            lines.append(f"| {dim} | {row_label(algorithm, k, row)} | " + " | ".join(row) + " |")
    return "\n".join(lines)


def findings(cells):
    """Where FFCL wins and loses, computed from the same numbers as the tables."""
    out = ["## Findings", ""]

    ranks, off_best, wins, comparable = [], [], 0, 0
    per_workload = {}
    for (library, algorithm, k, dim, n, threads), ffcl_ms in list(cells.items()):
        if library != "ffcl":
            continue
        values = {"ffcl": ffcl_ms}
        for other in libraries_for(algorithm, dim, threads):
            other_ms = value(cells, other, algorithm, k, dim, n, threads)
            if other_ms is not None and (other, algorithm) not in matrix.PARTIAL:
                values[other] = other_ms
        if len(values) < 2:
            continue
        comparable += 1
        rank = sum(1 for v in values.values() if v < ffcl_ms) + 1
        ranks.append(rank)
        best = min(values.values())
        off_best.append(ffcl_ms / best)
        if rank == 1:
            wins += 1
        per_workload.setdefault(algorithm, []).append(rank)

    if comparable:
        ffcl_only_rows = sum(
            1
            for (library, algorithm, k, dim, n, threads) in cells
            if library == "ffcl" and not contending_libraries(algorithm, dim, threads)
        )
        out.append(
            f"FFCL is fastest in {wins} of {comparable} comparable cells, with a median rank of "
            f"{sorted(ranks)[len(ranks) // 2]} and a geometric mean of "
            f"{math.exp(sum(math.log(x) for x in off_best) / len(off_best)):.2f}× off the best "
            "measured library."
        )
        out.append("")
        out.append(
            f"The other {ffcl_only_rows} rows (‡) have no complete reference cell, so FFCL is the "
            "only entrant and the winner column shows a dot (`·`). The rankings below cover comparable "
            "cells only."
        )
        out.append("")
        out.append("| workload | FFCL median rank | fastest measured reference |")
        out.append("|---|---|---|")
        for algorithm in matrix.ROW_ORDER:
            if algorithm in matrix.CAP_ALGORITHMS or not per_workload.get(algorithm):
                continue
            best_count = {}
            for (lib, alg, k, dim, n, threads), ffcl_ms in cells.items():
                if alg != algorithm or lib != "ffcl":
                    continue
                row_values = {}
                for other in libraries_for(algorithm, dim, threads):
                    other_ms = value(cells, other, algorithm, k, dim, n, threads)
                    if other_ms is not None and (other, algorithm) not in matrix.PARTIAL:
                        row_values[other] = other_ms
                if row_values:
                    winner = min(
                        row_values,
                        key=lambda lib: (
                            row_values[lib],
                            REFERENCE_ORDER.index(lib) if lib in REFERENCE_ORDER else len(REFERENCE_ORDER),
                            lib,
                        ),
                    )
                    best_count[winner] = best_count.get(winner, 0) + 1
            if not best_count:
                continue
            dominant = min(
                best_count,
                key=lambda lib: (
                    -best_count[lib],
                    REFERENCE_ORDER.index(lib) if lib in REFERENCE_ORDER else len(REFERENCE_ORDER),
                    lib,
                ),
            )
            workload_ranks = sorted(per_workload[algorithm])
            out.append(
                f"| {algorithm} | {workload_ranks[len(workload_ranks) // 2]} | {matrix.SHORT[dominant]} "
                f"({best_count[dominant]}/{sum(best_count.values())}) |"
            )
        out.append("")

    # Head to head per row, the geometric mean of library/ffcl over every measured cell, in the same
    # direction as the tables: above 1 means FFCL is faster, below 1 means FFCL is slower.
    out.append("### By workload")
    out.append("")
    out.append("| workload | against | mean ratio (library ÷ FFCL) | cells |")
    out.append("|---|---|---|---|")
    for algorithm in matrix.ROW_ORDER:
        for other in complete_references(algorithm):
            if (other, algorithm) in matrix.PARTIAL:
                continue
            ratios = []
            for (lib, alg, k, dim, n, threads), ffcl_ms in cells.items():
                if lib != "ffcl" or alg != algorithm:
                    continue
                other_ms = value(cells, other, algorithm, k, dim, n, threads)
                if other_ms:
                    ratios.append(other_ms / ffcl_ms)
            if ratios:
                geomean = math.exp(sum(math.log(r) for r in ratios) / len(ratios))
                out.append(
                    f"| {algorithm} | {matrix.SHORT[other]} | {geomean:.2f}× | {len(ratios)} |"
                )
    out.append("")
    out.append(
        "A ratio above 1 means FFCL is faster than that library on those rows, and below 1 means "
        "slower, matching the library ÷ FFCL direction of the main tables."
    )
    out.append("")

    losses = []
    for (library, algorithm, k, dim, n, threads), ffcl_ms in cells.items():
        if library != "ffcl":
            continue
        for other in libraries_for(algorithm, dim, threads):
            other_ms = value(cells, other, algorithm, k, dim, n, threads)
            if other_ms is None or (other, algorithm) in matrix.PARTIAL:
                continue
            ratio = other_ms / ffcl_ms
            if ratio < 0.67:
                losses.append((ratio, other, algorithm, k, n, dim, threads))
    losses.sort()
    if losses:
        out.append("Cells where a measured reference is more than 1.5× faster than FFCL (ratio < 0.67):")
        out.append("")
        out.append("| library | row | samples | features | threads | ratio |")
        out.append("|---|---|---|---|---|---|")
        for ratio, other, algorithm, k, n, dim, threads in losses[:15]:
            out.append(
                f"| {matrix.SHORT[other]} | {row_label(algorithm, k)} | {n} | {dim} | {threads} | "
                f"{ratio:.2f} |"
            )
        out.append("")
    return "\n".join(out)


def save_snapshot(path, cells, meta=None):
    """Export all loaded FFCL + reference cells to a committed per-machine JSON snapshot."""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    flat = {}
    for (library, algorithm, k, dim, n, threads), ms in sorted(cells.items()):
        if library == "ffcl":
            leaf = matrix.leaf_for(n) if algorithm in matrix.TREE_ALGORITHMS else 0
        else:
            leaf = matrix.REFERENCE_LEAF if algorithm in matrix.TREE_ALGORITHMS else 0
        key = matrix.cell_key(library, algorithm, k, dim, n, threads, leaf)
        flat[key] = round(ms, 6)
    payload = {
        "cpu": meta["cpu"] if meta and "cpu" in meta else f"{cpu_model()}, {cpu_topology.description()}",
        "environment": meta["environment"] if meta and "environment" in meta else governor(),
        "compiler": meta["compiler"] if meta and "compiler" in meta else compiler(),
        "cells_ms": flat,
    }
    with open(path, "w") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")
    print(f"saved {path} ({len(flat)} cells)")


def load_snapshot(path):
    with open(path) as stream:
        payload = json.load(stream)
    cells = {}
    for key, ms in payload["cells_ms"].items():
        cell = matrix.parse_key(key)
        cells[(cell["library"], cell["algorithm"], cell["k"], cell["dim"], cell["n"], cell["threads"])] = ms
    return payload, cells


def main():
    parser = argparse.ArgumentParser(description="Render reference benchmark tables from cells or a snapshot.")
    parser.add_argument(
        "--output",
        default=None,
        help="Output markdown path (defaults to apple_m3_pro_macos.md on macOS, README.md on Linux)",
    )
    parser.add_argument("--save-snapshot", metavar="PATH", help="Save loaded cells to a JSON snapshot")
    parser.add_argument("--from-snapshot", metavar="PATH", help="Render tables from a committed JSON snapshot")
    args = parser.parse_args()

    snap_meta = None
    if args.from_snapshot:
        snap_meta, cells = load_snapshot(args.from_snapshot)
    else:
        ffcl = load_cells(FFCL_CELLS)
        refs = load_cells(REF_CELLS)
        cells = {**ffcl, **refs}
        if not ffcl:
            sys.exit(
                f"no FFCL cell files in {FFCL_CELLS}\n"
                "Run benchmark/scripts/run_cells.sh first (see the Reproducing section of this file)."
            )
    if args.save_snapshot:
        save_snapshot(args.save_snapshot, cells, meta=snap_meta)

    present = {(dim, n, threads) for (_, _, _, dim, n, threads) in cells}
    dims = [d for d in matrix.DIMS if any(c[0] == d for c in present)]

    is_darwin = (sys.platform == "darwin") if not snap_meta else ("macOS" in snap_meta.get("environment", ""))
    output_path = args.output
    if output_path is None:
        output_path = os.path.join(REFERENCES_DIR, "apple_m3_pro_macos.md") if is_darwin else README_PATH
    raw_cpu_line = (
        f"{snap_meta['cpu']}, {snap_meta['environment']}"
        if snap_meta
        else (
            f"{cpu_model()}, {cpu_topology.description()}, {governor()}"
            if is_darwin
            else f"{cpu_model()}, {cpu_topology.description()}, governor `{governor()}`"
        )
    )
    cpu_line = sanitize_display_text(raw_cpu_line)
    compiler_str = sanitize_display_text(snap_meta["compiler"] if snap_meta else compiler())
    ref_flags = "`-O3 -DNDEBUG -mcpu=native`" if is_darwin else "`-O3 -march=native`"
    ffcl_flags = "`-O3` (default Release)" if is_darwin else "default flags"

    lines = []
    if is_darwin:
        lines.append("# FFCL against the reference libraries on Apple M3 Pro (macOS arm64)")
    else:
        lines.append("# FFCL against the reference libraries")
    lines.append("")
    if is_darwin:
        lines.append(
            "These tables compare FFCL against eight reference libraries at 10 000 samples across "
            "five feature counts, at 1 and 6 threads on Apple M3 Pro (snapshot: "
            "`benchmark_references/snapshots/apple-m3-pro-macos-arm64.json`)."
        )
        lines.append("")
        lines.append(
            "The Linux x86 64 (Intel Core i5 9600KF) matrix is in "
            "[`benchmark_references/README.md`](README.md), and the 3D LiDAR and 250k scaling "
            "suite on this Apple M3 Pro is in "
            "[`benchmark_references/apple_m3_pro_robotics_scale.md`](apple_m3_pro_robotics_scale.md)."
        )
    else:
        lines.append(
            "These tables compare FFCL against eight reference libraries at 10 000 samples across "
            "five feature counts, at 1 and 6 threads, from the local cell store."
        )
        lines.append("")
        lines.append(
            "The Apple M3 Pro (macOS arm64) reference matrix is in "
            "[`benchmark_references/apple_m3_pro_macos.md`](apple_m3_pro_macos.md), and the 3D "
            "LiDAR and 250k scaling suite is in "
            "[`benchmark_references/apple_m3_pro_robotics_scale.md`](apple_m3_pro_robotics_scale.md)."
        )
    lines.append("")
    lines.append(
        "![FFCL versus eight reference libraries across x86 64 and ARM64]"
        "(../docs/figures/fig_03_reference_head_to_head.svg)"
    )
    lines.append("")
    lines.append("## Setup and protocol")
    lines.append("")
    lines.append("| item | setting |")
    lines.append("|---|---|")
    lines.append(f"| CPU | {cpu_line} |")
    lines.append(f"| compiler | {compiler_str} for FFCL ({ffcl_flags}); reference adapters at {ref_flags} |")
    lines.append(
        "| ratio convention | `library time ÷ FFCL time`: `< 1` means the reference is faster, "
        "`> 1` means FFCL is faster, FFCL is `1.00`, and `winner_ms = winner_ratio × ffcl_ms` |"
    )
    lines.append(
        "| timing | 3 tries per dataset; each cell is the geometric mean in ms over the 7 per "
        "dataset means; multi threaded cells take the best of 3 full runs ranked by median |"
    )
    lines.append(
        "| datasets | 7 generated sets of 10 000 samples at 1, 2, 3, 4, and 10 features; "
        "`kmedoids` and `mst_single` are capped at 5 000 samples |"
    )
    lines.append(
        "| leaf size | FFCL uses `max(16, sqrt(n)/3)` (33 at 10 000 samples); reference adapters "
        "use 40; `mlpack` DBSCAN stays at 20; `clustering` HDBSCAN MST backends hardcode 64 "
        "(Boruvka) and 16 (Prim); `eleobert` hardcodes 10 |"
    )
    if is_darwin:
        lines.append(
            "| threads | 1 and 6 (`OMP_NUM_THREADS` / `PARLAY_NUM_THREADS`, `OMP_PROC_BIND=true "
            "OMP_PLACES=cores`, `KMP_BLOCKTIME=200` so Homebrew `libomp` matches Linux active spin; "
            "no `taskset` on macOS); `pico_tree`, `mlpack`, and Python libraries run on 1 thread only |"
        )
    else:
        lines.append(
            "| threads | 1 and 6, pinned with `taskset` to one hardware thread per physical core "
            "(`OMP_NUM_THREADS` / `PARLAY_NUM_THREADS`, `OMP_PROC_BIND=true OMP_PLACES=cores`); "
            "`pico_tree`, `mlpack`, and Python libraries run on 1 thread only |"
        )
    lines.append(
        "| cumulative scope | every row times raw input through final output (including index "
        "build, core distances, and MST), except query only `knn` and `radius` |"
    )
    lines.append(
        "| workload parameters | `knn`: 1 000 queries at `k = 2`; `radius`: 1 000 queries at `0.5`; "
        "DBSCAN: radius `0.5` and `min_pts = 5` (FFCL `min_samples = 4`); HDBSCAN: "
        "`min_cluster_size = 20`; KMeans: 8 centroids; KMedoids: 8 medoids (FasterPAM); `k` is "
        "mutual reachability `k` for MST, dendrogram, condensed, and HDBSCAN |"
    )
    lines.append("")
    lines.append(
        "A dagger (`†`) marks a partial row where a library completes the stage under a documented "
        "difference, such as `mlpack` computing an ordinary Euclidean MST without core distance "
        "scaling or `clustering` omitting an `allow_single_cluster` switch; partial cells appear "
        "in the tables and stay excluded from the winner column. A double dagger (`‡`) marks rows "
        "with no complete reference cell (`mst_single`, `kmedoids`, and `hdbscan`), leaving a dot "
        "(`·`) in the winner column. ArborX and `wangyiqiu` stop at the dendrogram without "
        "producing a condensed tree or flat labels, so their `hdbscan` cells stay empty (`·`) and "
        "direct comparisons appear in the `dendrogram` and `condensed` rows."
    )
    lines.append("")
    lines.append(
        "The measured references pair FFCL with `pico_tree` and ArborX (`build`, `knn`, `radius`), "
        "ArborX, `pdbscan`, and `eleobert` (`dbscan`), ArborX and `wangyiqiu` (`mst`, "
        "`dendrogram`), `mlpack` and `sklearn` (`kmeans`), plus `clustering` (Lallapallooza) "
        "across DBSCAN, all HDBSCAN stages, and KMeans. `nanoflann`, FLANN, `scipy`, Python "
        "`hdbscan`, and `sklearn_extra` still compile and can be measured one cell at a time with "
        "the CLI below. The `wangyiqiu` column is the parallel HDBSCAN implementation of Wang, Yu, "
        "Gu, and Shun (*Fast Parallel Algorithms for Euclidean Minimum Spanning Tree and "
        "Hierarchical Spatial Clustering*, "
        "[github.com/wangyiqiu/hdbscan](https://github.com/wangyiqiu/hdbscan)). Raw cell files "
        "under `benchmark_references/bin/results/cells/` and `benchmark/bin/results/cells/` stay "
        "gitignored, and any single cell can be recomputed independently."
    )
    lines.append("")

    for dim in dims:
        lines.append(f"## {dim}D")
        lines.append("")
        for n in matrix.SIZES:
            for threads in matrix.THREADS:
                if (dim, n, threads) not in present:
                    continue
                n_fmt = f"{n:,}".replace(",", " ")
                lines.append(f"### {n_fmt} samples, {threads} thread{'s' if threads > 1 else ''}")
                lines.append("")
                lines.append(table(cells, dim, n, threads))
                lines.append("")

    lines.append("## KMeans settings by library")
    lines.append("")
    lines.append(
        "The `kmeans` rows do not run identical stopping rules across libraries, so treat those "
        "ratios as indicative alongside the exact settings below. All four libraries fit 8 "
        "centroids under the Lloyd objective:"
    )
    lines.append("")
    lines.append("| library | initial centroids | iteration cap | convergence test | precision |")
    lines.append("|---|---|---|---|---|")
    lines.append(
        "| FFCL | KMeans++, `n_init = 1` | `max_iter = 100` | centroids unchanged (tolerance 0) | float |"
    )
    lines.append(
        "| sklearn | KMeans++, `n_init = 1` | `max_iter = 100` | centroid shift ≤ `tol = 1e-4` | double |"
    )
    lines.append(
        "| mlpack | random sampled points (`SampleInitialization`, the `mlpack::KMeans<>` default, "
        "not KMeans++) | `max_iterations = 1000` | centroid shift norm ≤ `1e-5` | double |"
    )
    lines.append(
        "| clustering | greedy KMeans++, `n_init = 1`, seed 42 | `max_iter = 100` | centroid "
        "shift ≤ `tol = 1e-4` (relative to mean column variance) | float |"
    )
    lines.append("")
    lines.append(
        "FFCL and `sklearn` share the same initialization and iteration cap, differing in stopping "
        "rule (exact centroid equality versus `1e-4`) and floating point precision. `mlpack` starts "
        "from random samples with a 10× higher iteration cap, so its ratio reflects a different "
        "search path. `clustering` pins its greedy KMeans++ seeder (its `AutoSeeder` switches to "
        "AFK MC2 above internal shape thresholds), matching FFCL and `sklearn` on initialization "
        "and cap while stopping at `1e-4`. FFCL runs Hamerly's accelerated Lloyd step while the "
        "reference adapters run standard Lloyd iterations, cutting distance evaluations per step "
        "for the same objective. Each adapter kept its own defaults for these measurements."
    )
    lines.append("")

    if any(c[1] == matrix.CAP_SAMPLES for c in present):
        lines.append("## Capped rows, 5 000 samples")
        lines.append("")
        lines.append(
            "Single tree MST scales quadratically with sample count and KMedoids builds a full "
            "pairwise distance matrix, so both run at 5 000 samples only (`mst_single` at `k = 2`). "
            "Neither has a measured reference here, so both rows carry the `‡` marker."
        )
        lines.append("")
        for threads in matrix.THREADS:
            lines.append(f"### {threads} thread{'s' if threads > 1 else ''}")
            lines.append("")
            lines.append(capped_table(cells, threads, dims))
            lines.append("")

    lines.append(findings(cells))

    lines.append("## Reproducing")
    lines.append("")
    lines.append("```sh")
    lines.append("# datasets")
    lines.append("for d in 1 2 3 4 10; do")
    lines.append("  FFCL_MAKE_MNIST=0 FFCL_N_SAMPLES=10000 FFCL_N_FEATURES=$d \\")
    lines.append("    FFCL_DATASETS_ROOT=benchmark/bin/datasets_n10000_${d}d \\")
    lines.append("    python3 benchmark/scripts/MakeClusteringDatasets.py")
    lines.append("done")
    lines.append("for d in 1 2 3 4 10; do")
    lines.append("  FFCL_MAKE_MNIST=0 FFCL_N_SAMPLES=5000 FFCL_N_FEATURES=$d \\")
    lines.append("    FFCL_DATASETS_ROOT=benchmark/bin/datasets_n5000_${d}d \\")
    lines.append("    python3 benchmark/scripts/MakeClusteringDatasets.py")
    lines.append("done")
    lines.append("")
    lines.append("# FFCL cells")
    lines.append("cmake -B benchmark/build -DMODE=benchmark -DTHREADS_ENABLED=true . && cmake --build benchmark/build -j")
    lines.append("./benchmark/scripts/run_cells.sh benchmark/build")
    lines.append("")
    lines.append("# reference cells")
    lines.append("cmake -B benchmark_references/build benchmark_references && cmake --build benchmark_references/build -j")
    lines.append("./benchmark_references/scripts/run_cells.sh benchmark_references/build")
    lines.append("")
    if is_darwin:
        lines.append("# render from committed macOS snapshot")
        lines.append(
            "python3 benchmark_references/scripts/make_tables.py "
            "--from-snapshot benchmark_references/snapshots/apple-m3-pro-macos-arm64.json "
            "--output benchmark_references/apple_m3_pro_macos.md"
        )
    else:
        lines.append("python3 benchmark_references/scripts/make_tables.py   # -> benchmark_references/README.md")
    lines.append("```")
    lines.append("")
    lines.append(
        "The Python rows require `numpy`, `scipy`, `scikit-learn`, `hdbscan`, and "
        "`scikit-learn-extra`. The runner uses `benchmark_references/.venv/bin/python` when "
        "present, falling back to `FFCL_PYTHON`."
    )
    lines.append("")
    lines.append("### Recomputing one cell")
    lines.append("")
    lines.append(
        "Every cell is independent and its file name is its key. Copy a key from a table and run it "
        "alone to overwrite only that cell file, then rebuild the tables. This is also how the "
        "additional reference adapters outside the main sweep are measured."
    )
    lines.append("")
    lines.append("```sh")
    if is_darwin:
        lines.append("# FFCL (add KMP_BLOCKTIME=200 for multi thread runs on macOS)")
        lines.append("OMP_NUM_THREADS=1 OMP_PROC_BIND=true OMP_PLACES=cores KMP_BLOCKTIME=200 \\")
        lines.append("  ./benchmark/build/ffcl_benchmark cell ffcl__hdbscan__k2__d2__n10000__t1__leaf33")
        lines.append("")
        lines.append("# a C++ reference")
        lines.append("OMP_NUM_THREADS=1 KMP_BLOCKTIME=200 ./benchmark_references/build/refbench_nanoflann \\")
        lines.append("  --cell nanoflann__knn__k0__d2__n10000__t1__leaf40")
        lines.append("")
        lines.append("# a Python reference")
        lines.append("benchmark_references/.venv/bin/python benchmark_references/scripts/benchmark_reference.py \\")
        lines.append("  --cell hdbscan__hdbscan__k2__d2__n10000__t1__leaf40")
        lines.append("")
        lines.append("python3 benchmark_references/scripts/make_tables.py --output benchmark_references/apple_m3_pro_macos.md")
    else:
        lines.append("# FFCL")
        lines.append("OMP_NUM_THREADS=1 OMP_PROC_BIND=true OMP_PLACES=cores \\")
        lines.append("  taskset -c 0 ./benchmark/build/ffcl_benchmark cell ffcl__hdbscan__k2__d2__n10000__t1__leaf33")
        lines.append("")
        lines.append("# a C++ reference")
        lines.append("OMP_NUM_THREADS=1 taskset -c 0 ./benchmark_references/build/refbench_nanoflann \\")
        lines.append("  --cell nanoflann__knn__k0__d2__n10000__t1__leaf40")
        lines.append("")
        lines.append("# a Python reference")
        lines.append("benchmark_references/.venv/bin/python benchmark_references/scripts/benchmark_reference.py \\")
        lines.append("  --cell hdbscan__hdbscan__k2__d2__n10000__t1__leaf40")
        lines.append("")
        lines.append("python3 benchmark_references/scripts/make_tables.py")
    lines.append("```")
    lines.append("")
    lines.append("The key format is `<library>__<algorithm>__k<k>__d<dim>__n<samples>__t<threads>__leaf<leaf>`.")
    lines.append("")

    lines.append("## Cells that are empty on purpose")
    lines.append("")
    lines.append(
        "A dot (`·`) means the library either cannot run that configuration or was intentionally "
        "omitted there."
    )
    lines.append("")
    lines.append("| library | empty cells | reason |")
    lines.append("|---|---|---|")
    for library, cells_text, reason in matrix.EMPTY_CELLS:
        lines.append(
            f"| {matrix.SHORT[library]} | {sanitize_display_text(cells_text)} "
            f"| {sanitize_display_text(reason)} |"
        )
    lines.append("")

    lines.append("## Caveats")
    lines.append("")
    lines.append(
        "`mlpack` builds a plain Euclidean MST without mutual reachability scaling, so its MST row "
        "carries the `†` marker and stays excluded from winners. ArborX and `wangyiqiu` both stop "
        "at the single linkage dendrogram without building a condensed tree or flat labels, so "
        "their `hdbscan` cells stay empty (`·`) and direct comparisons happen in the `dendrogram` "
        "and `condensed` rows."
    )
    lines.append("")
    lines.append(
        "`clustering` HDBSCAN has no `allow_single_cluster` option. FFCL and Python `hdbscan` can "
        "return the root as a single cluster on uniform inputs, while `clustering` splits uniform "
        "data into small clusters during EOM extraction. Its `hdbscan` row therefore carries `†` "
        "and is excluded from winners; cluster counts match on structured datasets, and the "
        "`condensed` row compares the pipeline directly without extraction."
    )
    lines.append("")
    lines.append(
        "`eleobert` is sequential and defines `point2` and `point3` types only, so it appears in "
        "the 2D and 3D single thread tables."
    )
    lines.append("")
    lines.append(
        "FFCL, the Python references, `clustering`, `eleobert`, and ArborX (`ArborX::Point<D>` and "
        "its `float` core distances) all compute tree workloads in `float`; the C++ adapters "
        "convert double dataset files once outside the timed region. Each library builds into its "
        "own executable because linking `mlpack` and Armadillo alongside `nanoflann` slowed the "
        "`nanoflann` 4D kNN loop by 26%, and `pdbscan` and `wangyiqiu` vendor clashing Parlay "
        "schedulers."
    )
    if is_darwin:
        lines.append("")
        lines.append(
            "On Apple M3 Pro, FFCL, `pico_tree`, `eleobert`, ArborX (Kokkos 5.3.0 with `ARM_NEON` "
            "and `Kokkos::OpenMP`), `pdbscan`, `mlpack` (Armadillo 15.8.0 and Apple Accelerate), "
            "and `sklearn` ran unmodified. Three references needed minimal local portability fixes "
            "with no algorithmic changes to build or run cleanly on ARM64 macOS: "
            "`Lallapallooza/clustering@6a7ca58` lacked `#ifdef CLUSTERING_USE_AVX2` guards in "
            "`afkmc2_seeder.h` and `pairwise_argmin_outer.h` and hit a heap buffer overflow "
            "confirmed by AddressSanitizer in small `d` KMeans without AVX2 (`needsChunk` in "
            "`lloyd_fused_gemm.h`); `Lallapallooza/citor` crashed at process exit on macOS libc++ "
            "(`mutex lock failed`) from static destruction order of `FutexFallbackState` in "
            "`futex_park.h`; and `wangyiqiu/hdbscan@e120dcf` crashed (`SIGBUS`) or deadlocked at "
            "6 threads on arm64 because its vendored 2020 `parlay/scheduler.h` deque and "
            "`work_stealing_job.h` barrier used `memory_order_relaxed` (already updated to "
            "`acquire` and `release` in the author's newer `pdbscan`)."
        )
    lines.append("")

    with open(output_path, "w") as stream:
        stream.write("\n".join(lines) + "\n")

    print(f"wrote {output_path}")


if __name__ == "__main__":
    main()
