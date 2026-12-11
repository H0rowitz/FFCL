"""Render benchmark/README.md from FFCL cell files and/or committed machine snapshots.

Inputs : benchmark/snapshots/*.json               (committed per-machine snapshots, 190 cells each)
         benchmark/bin/results/cells/<key>.json   (local cell files written by ffcl_benchmark)
Output : benchmark/README.md

A cell file holds one JSON measurement per dataset. A table cell is the geometric mean of those
per-dataset means, in milliseconds. Nothing here re-runs anything: the tables are a pure function of
the cell/snapshot files, so any single cell can be recomputed on its own and the whole table rebuilt
cheaply.

Usage:
    python3 benchmark/scripts/make_tables.py
    python3 benchmark/scripts/make_tables.py --save-snapshot <machine-id> [--label "..."] [--short-label "..."]
    python3 benchmark/scripts/make_tables.py --cells-only

The cross-library ratio tables live in benchmark_references/README.md.
"""

import argparse
import datetime
import glob
import json
import math
import os
import platform
import re
import subprocess
import sys

SCRIPTS_DIR = os.path.dirname(os.path.realpath(__file__))
BENCHMARK_DIR = os.path.dirname(SCRIPTS_DIR)
REPO_ROOT = os.path.dirname(BENCHMARK_DIR)
CELLS_DIR = os.environ.get("FFCL_CELLS_DIR") or os.path.join(BENCHMARK_DIR, "bin", "results", "cells")
SNAPSHOTS_DIR = os.environ.get("FFCL_SNAPSHOTS_DIR") or os.path.join(BENCHMARK_DIR, "snapshots")
README_PATH = os.path.join(BENCHMARK_DIR, "README.md")

# Put the original x86 64 baseline first so speedup ratios read consistently against it.
BASELINE_ID = "intel-i5-9600kf-linux-x86_64"

sys.path.insert(0, SCRIPTS_DIR)
import cpu_topology  # noqa: E402 - needs SCRIPTS_DIR on the path first
import matrix  # noqa: E402


def sanitize_display_text(text):
    """Remove hyphens and dashes from rendered prose while preserving inline code spans."""
    if not text:
        return ""
    parts = re.split(r"(`[^`]*`)", text)
    cleaned = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            # Normalize en dashes inside numeric range spans (e.g. `1.11–1.46×`) without touching flags.
            if "–" in part:
                part = part.replace("–", " to ")
            cleaned.append(part)
            continue
        s = part
        s = re.sub(r"\b(\d+)-D\b", r"\1D", s)
        s = re.sub(r"\bx86-64\b", "x86 64", s)
        s = re.sub(r"\bpre-(?=$)", "before ", s)
        # Protect version identifiers like clang-2100.4.1.1 as inline code before stripping word hyphens.
        placeholders = []
        def _stash(match):
            placeholders.append(f"`{match.group(1)}`")
            return f"\x00CODE{len(placeholders) - 1}\x00"
        s = re.sub(r"\b(clang-[0-9][0-9.\-]*)\b", _stash, s)
        s = re.sub(r"(\d+(?:\.\d+)?)\s*–\s*(\d+(?:\.\d+)?)", r"\1 to \2", s)
        s = s.replace("—", ", ").replace("–", " to ")
        s = re.sub(r"(?<=\w)-(?=\w)", " ", s)
        for p_idx, token in enumerate(placeholders):
            s = s.replace(f"\x00CODE{p_idx}\x00", token)
        s = re.sub(r"\s+,", ",", s)
        s = re.sub(r" {2,}", " ", s)
        cleaned.append(s)
    return "".join(cleaned).strip()


def sanitize_note(note):
    """Turn a snapshot note into a plain prose paragraph without bold label prefixes or hyphens."""
    text = re.sub(r"^\*\*([^*]+)\*\*\s*:\s*", lambda m: m.group(1) + ": ", note.strip())
    text = sanitize_display_text(text)
    if text.startswith("Single threaded: "):
        text = "On 1 thread, Apple M3 Pro is " + text[len("Single threaded: "):]
    elif text.startswith("6 threaded: "):
        text = "At 6 threads, Apple M3 Pro is " + text[len("6 threaded: "):]
    elif text.startswith("macOS OpenMP runtime note: "):
        text = text[len("macOS OpenMP runtime note: "):]
    return text


def load_cells_by_key(cells_dir):
    """cell_key -> geometric mean in ms, from local cell JSON files."""
    cells = {}
    for path in sorted(glob.glob(os.path.join(cells_dir, "ffcl__*.json"))):
        key = os.path.basename(path)[:-5]
        cell = matrix.parse_key(key)
        _, stage = matrix.FFCL_ALGORITHMS[cell["algorithm"]]
        rows = [json.loads(line) for line in open(path) if line.strip()]
        rows = [r for r in rows if r["stage"] == stage]
        if len(rows) != len(matrix.DATASETS):
            continue
        cells[key] = round(math.exp(sum(math.log(r["mean"]) for r in rows) / len(rows)) * 1000.0, 6)
    return cells


def cells_to_tuple_map(cells_by_key):
    """cell_key -> ms map converted to (algorithm, k, dim, n, threads) -> ms."""
    out = {}
    for key, ms in cells_by_key.items():
        cell = matrix.parse_key(key)
        out[(cell["algorithm"], cell["k"], cell["dim"], cell["n"], cell["threads"])] = ms
    return out


def cpu_description():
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


def os_description():
    if sys.platform == "darwin":
        try:
            ver = subprocess.check_output(["sw_vers", "-productVersion"], text=True).strip()
            return f"macOS {ver} (Darwin {platform.release()}, {platform.machine()})"
        except (OSError, subprocess.CalledProcessError):
            pass
    return f"{platform.system()} {platform.release()} ({platform.machine()})"


def compiler_description():
    cache = os.path.join(BENCHMARK_DIR, "build", "CMakeCache.txt")
    compiler_path = None
    try:
        with open(cache) as stream:
            for line in stream:
                if line.startswith("CMAKE_CXX_COMPILER:"):
                    compiler_path = line.split("=", 1)[1].strip()
                    break
    except OSError:
        pass
    for candidate in ([compiler_path] if compiler_path else []) + ["c++", "g++", "clang++"]:
        try:
            first = subprocess.check_output([candidate, "--version"], text=True).splitlines()[0].strip()
            if sys.platform == "darwin" and os.path.exists("/opt/homebrew/opt/libomp"):
                ver = os.path.basename(os.path.realpath("/opt/homebrew/opt/libomp"))
                return f"{first} + Homebrew libomp {ver}"
            return first
        except (OSError, subprocess.CalledProcessError):
            continue
    return "unknown compiler"


def git_short_head():
    try:
        return subprocess.check_output(
            ["git", "-C", REPO_ROOT, "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def local_snapshot_from_cells(cells_dir, snap_id="local", label=None, short_label=None):
    cells_by_key = load_cells_by_key(cells_dir)
    if not cells_by_key:
        return None
    cpu = cpu_description()
    if sys.platform == "darwin":
        flags = (
            "`-O3` (default Release, IEEE safe), OpenMP (`-Xclang -fopenmp`), "
            "`KMP_BLOCKTIME=200` (Darwin parity with Linux active spin; no `taskset` on macOS)"
        )
        machine = f"{cpu}, {cpu_topology.description()}"
    else:
        flags = "`-O3` (default Release), OpenMP, `taskset` core pinning, `OMP_PROC_BIND=true OMP_PLACES=cores`"
        machine = f"{cpu}, {cpu_topology.description()}, governor `performance`"
    return {
        "id": snap_id,
        "label": label or f"{cpu} ({platform.system()} {platform.machine()})",
        "short_label": short_label or cpu,
        "machine": machine,
        "os": os_description(),
        "compiler": compiler_description(),
        "flags": flags,
        "date": datetime.date.today().isoformat(),
        "commit": git_short_head(),
        "cells_ms": cells_by_key,
    }


def load_snapshots(snapshots_dir):
    snapshots = []
    for path in sorted(glob.glob(os.path.join(snapshots_dir, "*.json"))):
        with open(path) as stream:
            snapshots.append(json.load(stream))
    snapshots.sort(key=lambda s: (0 if s.get("id") == BASELINE_ID else 1, s.get("id", "")))
    return snapshots


def fmt(value):
    if value is None:
        return "·"
    if value >= 100:
        return f"{value:.0f}"
    if value >= 10:
        return f"{value:.1f}"
    return f"{value:.6f}" if value < 1 else f"{value:.2f}"


def fmt_speedup(base_ms, other_ms):
    if base_ms is None or other_ms is None or other_ms <= 0:
        return "·"
    return f"{base_ms / other_ms:.2f}×"


def row_label(algorithm, k):
    return f"{algorithm} k={k}" if k else algorithm


def main_table(snapshots, snap_maps, dim, threads, n_values, algorithms):
    if len(snapshots) == 1:
        cells = snap_maps[0]
        lines = [
            "| workload | " + " | ".join(f"n = {n}" for n in n_values) + " |",
            "|" + "---|" * (len(n_values) + 1),
        ]
        for algorithm in algorithms:
            ks = matrix.KS if algorithm in matrix.K_DEPENDENT else [0]
            for k in ks:
                vals = [fmt(cells.get((algorithm, k, dim, n, threads))) for n in n_values]
                lines.append(f"| {row_label(algorithm, k)} | " + " | ".join(vals) + " |")
        return "\n".join(lines)

    # Multi-machine comparison (at n = 10000): one column per machine + speedup vs baseline for each extra machine.
    n = n_values[0]
    base_short = sanitize_display_text(snapshots[0]["short_label"])
    headers = ["workload"]
    for s in snapshots:
        headers.append(f"{sanitize_display_text(s['label'])} (ms)")
    for s in snapshots[1:]:
        headers.append(f"{sanitize_display_text(s['short_label'])} vs {base_short}")
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for algorithm in algorithms:
        ks = matrix.KS if algorithm in matrix.K_DEPENDENT else [0]
        for k in ks:
            key = (algorithm, k, dim, n, threads)
            vals = [m.get(key) for m in snap_maps]
            row = [row_label(algorithm, k)] + [fmt(v) for v in vals]
            base_val = vals[0]
            for v in vals[1:]:
                row.append(fmt_speedup(base_val, v))
            lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def capped_table(snapshots, snap_maps, threads):
    if len(snapshots) == 1:
        cells = snap_maps[0]
        lines = ["| dim | mst_single k=2 | kmedoids |", "|---|---|---|"]
        for dim in matrix.DIMS:
            single = cells.get(("mst_single", 2, dim, matrix.CAP_SAMPLES, threads))
            medoids = cells.get(("kmedoids", 0, dim, matrix.CAP_SAMPLES, threads))
            lines.append(f"| {dim} | {fmt(single)} | {fmt(medoids)} |")
        return "\n".join(lines)

    base_short = sanitize_display_text(snapshots[0]["short_label"])
    headers = ["dim"]
    for algo_lbl in ("mst_single k=2", "kmedoids"):
        for s in snapshots:
            headers.append(f"{algo_lbl}, {sanitize_display_text(s['short_label'])} (ms)")
        for s in snapshots[1:]:
            headers.append(f"{algo_lbl} {sanitize_display_text(s['short_label'])} vs {base_short}")
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for dim in matrix.DIMS:
        row = [str(dim)]
        for algo, k in (("mst_single", 2), ("kmedoids", 0)):
            key = (algo, k, dim, matrix.CAP_SAMPLES, threads)
            vals = [m.get(key) for m in snap_maps]
            row.extend(fmt(v) for v in vals)
            for v in vals[1:]:
                row.append(fmt_speedup(vals[0], v))
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def summarize_vs_baseline(base_map, other_map):
    summary = {}
    for threads in matrix.THREADS:
        ratios = []
        wins = 0
        for key, base_ms in base_map.items():
            if key[4] != threads:
                continue
            other_ms = other_map.get(key)
            if base_ms and other_ms:
                r = base_ms / other_ms
                ratios.append((r, key))
                if r >= 1.0:
                    wins += 1
        ratios.sort(key=lambda x: x[0])
        gm = math.exp(sum(math.log(r) for r, _ in ratios) / len(ratios))
        med = ratios[len(ratios) // 2][0]
        summary[threads] = {
            "count": len(ratios),
            "wins": wins,
            "geomean": gm,
            "median": med,
            "min": ratios[0],
            "max": ratios[-1],
        }
    return summary


def key_short(key):
    algo, k, dim, n, _ = key
    lbl = f"{algo} k={k}" if k else algo
    suffix = f", n={n}" if n != matrix.SIZES[0] else ""
    return f"{dim}D `{lbl}`{suffix}"


def format_plain_date(iso_date):
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    parts = str(iso_date).split("-")
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
        if 1 <= m <= 12:
            return f"{d} {months[m - 1]} {y}"
    return sanitize_display_text(iso_date)


def render_markdown(snapshots):
    snap_maps = [cells_to_tuple_map(s["cells_ms"]) for s in snapshots]
    lines = []
    lines.append("# FFCL benchmark")
    lines.append("")
    lines.append(
        "These tables record standalone FFCL runtimes in milliseconds across 190 cells from "
        "committed snapshots under `benchmark/snapshots/` and local runs under "
        "`benchmark/bin/results/cells/`. Cross library comparisons against eight reference "
        "implementations are in "
        "[`benchmark_references/README.md`](../benchmark_references/README.md) (Linux x86 64), "
        "[`benchmark_references/apple_m3_pro_macos.md`](../benchmark_references/apple_m3_pro_macos.md) "
        "(Apple M3 Pro), and "
        "[`benchmark_references/apple_m3_pro_robotics_scale.md`](../benchmark_references/apple_m3_pro_robotics_scale.md) "
        "(3D LiDAR and 250k scaling)."
    )
    lines.append("")
    lines.append("## Setup and protocol")
    lines.append("")
    if len(snapshots) == 1:
        s = snapshots[0]
        lines.append("| setting | value |")
        lines.append("|---|---|")
        lines.append(f"| machine | {sanitize_display_text(s['machine'])} |")
        lines.append(f"| OS | {sanitize_display_text(s['os'])} |")
        lines.append(f"| compiler | {sanitize_display_text(s['compiler'])} |")
        lines.append(f"| flags and threading | {sanitize_display_text(s['flags'])} |")
        lines.append(f"| date | {format_plain_date(s['date'])} |")
        lines.append("")
    else:
        lines.append("### Machines")
        lines.append("")
        lines.append("| machine | CPU and topology | OS | compiler and runtime | build and threading flags | date |")
        lines.append("|---|---|---|---|---|---|")
        for s in snapshots:
            lines.append(
                f"| {sanitize_display_text(s['label'])} "
                f"| {sanitize_display_text(s['machine'])} "
                f"| {sanitize_display_text(s['os'])} "
                f"| {sanitize_display_text(s['compiler'])} "
                f"| {sanitize_display_text(s['flags'])} "
                f"| {format_plain_date(s['date'])} |"
            )
        lines.append("")

    lines.append(
        "Each workload runs 3 times per dataset across the 7 synthetic sets generated by "
        "`MakeClusteringDatasets.py`, with 10 000 samples each at 1, 2, 3, 4, and 10 features "
        "(`kmedoids` and single tree MST run at a 5 000 sample cap). Every table cell reports the "
        "geometric mean in milliseconds over the 7 per dataset means; multi threaded cells take the "
        "best of 3 full runs ranked by median. The KDTree leaf size is `max(16, sqrt(n)/3)`, which "
        "gives 33 at 10 000 samples and 23 at 5 000 samples."
    )
    lines.append("")
    lines.append(
        "Every configuration runs at 1 and 6 threads. On Linux, `taskset` pins one hardware thread "
        "per physical core with `OMP_NUM_THREADS=N OMP_PROC_BIND=true OMP_PLACES=cores`. macOS does "
        "not expose userland `taskset` core pinning, so `bench_env.sh` sets `KMP_BLOCKTIME=200` to "
        "keep Homebrew `libomp` worker threads spinning between parallel regions instead of sleeping "
        "immediately at its Darwin default of `0 ms`."
    )
    if len(snapshots) > 1:
        lines.append("")
        lines.append(
            f"Speedup columns divide `baseline_ms` by `machine_ms`, so values above 1× mean faster "
            f"than the baseline. The Intel Core i5 9600KF snapshot (`0689feb`, {format_plain_date(snapshots[0]['date'])}) was "
            f"captured under the earlier `-Ofast -march=native` default before `4eceff8` switched "
            f"Release builds to IEEE safe `-O3`; the Apple M3 Pro snapshot uses the current `-O3` "
            f"default without `-ffast-math` or `-mcpu=native`. Under `-Ofast`, KMeans changes most "
            f"(+34% to 53%; see [What the flags cost](../README.md#what-the-flags-cost)). Raw per "
            f"dataset cell files under `benchmark/bin/results/cells/` stay gitignored; committed "
            f"summaries under `benchmark/snapshots/*.json` keep the tables reproducible as new "
            f"machines are added."
        )
    else:
        lines.append("")
        lines.append(
            "Raw per dataset cell files under `benchmark/bin/results/cells/` stay gitignored while "
            "committed summaries under `benchmark/snapshots/*.json` allow deterministic regeneration."
        )
    lines.append("")

    if len(snapshots) > 1:
        lines.append("## Cross platform summary")
        lines.append("")
        base_label = sanitize_display_text(snapshots[0]["label"])
        for idx, s in enumerate(snapshots[1:], start=1):
            stats = summarize_vs_baseline(snap_maps[0], snap_maps[idx])
            s_label = sanitize_display_text(s["label"])
            lines.append(f"### {s_label} vs {base_label}")
            lines.append("")
            lines.append("| threads | faster cells | geometric mean speedup | median speedup | min | max |")
            lines.append("|---|---|---|---|---|---|")
            for threads in matrix.THREADS:
                st = stats[threads]
                lines.append(
                    f"| {threads} thread{'s' if threads > 1 else ''} | "
                    f"**{st['wins']} / {st['count']}** | "
                    f"**{st['geomean']:.2f}×** | "
                    f"{st['median']:.2f}× | "
                    f"{st['min'][0]:.2f}× ({key_short(st['min'][1])}) | "
                    f"{st['max'][0]:.2f}× ({key_short(st['max'][1])}) |"
                )
            lines.append("")
            if s.get("id") == "apple-m3-pro-macos-arm64":
                lines.append(
                    "![FFCL cross platform speedup on Apple M3 Pro versus Intel Core i5 9600KF]"
                    "(../docs/figures/fig_02_cross_platform_speedup.svg)"
                )
                lines.append("")
            for note in s.get("notes") or []:
                lines.append(sanitize_note(note))
                lines.append("")

    lines.append("## What each row times")
    lines.append("")
    lines.append(
        "Every row is cumulative and measures wall time from the raw input array to the algorithm "
        "result, except `knn` and `radius`, which time queries against a prebuilt tree and exclude "
        "construction."
    )
    lines.append("")
    lines.append("| row | timed region |")
    lines.append("|---|---|")
    lines.append("| `build` | KDTree construction |")
    lines.append("| `knn`, `radius` | query only, 1 000 queries against a prebuilt tree |")
    lines.append("| `dbscan` | index build + clustering |")
    lines.append("| `mst k` | index build + core distances + Borůvka (dual tree) |")
    lines.append("| `mst_single k` | index build + core distances + Borůvka (single tree) |")
    lines.append("| `dendrogram k` | build + core distances + Borůvka + single linkage tree |")
    lines.append("| `condensed k` | all of the above + condensed tree |")
    lines.append("| `hdbscan k` | all of the above + flat cluster extraction |")
    lines.append("| `kmeans`, `kmedoids` | raw samples directly, no tree |")
    lines.append("")
    lines.append(
        "`k` is the mutual reachability parameter (`k_nearest_neighbors` in FFCL). `knn` runs at "
        "`k = 2`, and `radius` searches at radius `0.5`. DBSCAN uses radius `0.5` and "
        "`min_samples = 4`, matching the reference libraries' `min_pts = 5` because FFCL tests "
        "`size() > min_samples` with the query sample included in the buffer. HDBSCAN uses "
        "`min_cluster_size = 20`."
    )
    lines.append("")

    main_algorithms = [a for a in matrix.ROW_ORDER if a not in matrix.CAP_ALGORITHMS]
    for dim in matrix.DIMS:
        lines.append(f"## {dim}D")
        lines.append("")
        for threads in matrix.THREADS:
            lines.append(f"### {threads} thread{'s' if threads > 1 else ''}")
            lines.append("")
            lines.append(main_table(snapshots, snap_maps, dim, threads, matrix.SIZES, main_algorithms))
            lines.append("")

    lines.append("## Capped rows, 5 000 samples")
    lines.append("")
    lines.append(
        "Single tree MST scales quadratically with sample count and KMedoids builds a full pairwise "
        "distance matrix, so both run at 5 000 samples only (with `k = 2` for `mst_single`)."
    )
    lines.append("")
    for threads in matrix.THREADS:
        lines.append(f"### {threads} thread{'s' if threads > 1 else ''}")
        lines.append("")
        lines.append(capped_table(snapshots, snap_maps, threads))
        lines.append("")

    lines.append("## Reproducing")
    lines.append("")
    lines.append("```sh")
    lines.append("# datasets, one directory per (samples, features) cell")
    lines.append("for n in 10000 5000; do")
    lines.append("  for d in 1 2 3 4 10; do")
    lines.append("    FFCL_MAKE_MNIST=0 FFCL_N_SAMPLES=$n FFCL_N_FEATURES=$d \\")
    lines.append("      FFCL_DATASETS_ROOT=benchmark/bin/datasets_n${n}_${d}d \\")
    lines.append("      python3 benchmark/scripts/MakeClusteringDatasets.py")
    lines.append("  done")
    lines.append("done")
    lines.append("")
    lines.append("# on macOS, install OpenMP once: brew install libomp")
    lines.append("cmake -B benchmark/build -DMODE=benchmark -DTHREADS_ENABLED=true . && cmake --build benchmark/build -j")
    lines.append("./benchmark/scripts/run_cells.sh benchmark/build          # -> benchmark/bin/results/cells/")
    lines.append("python3 benchmark/scripts/make_tables.py --save-snapshot <machine-id>")
    lines.append("```")
    lines.append("")
    lines.append("### Recomputing one cell")
    lines.append("")
    lines.append(
        "Every cell is independent. Copy its key from a table (the file name is the key) and run it "
        "alone; only that cell file is overwritten."
    )
    lines.append("")
    lines.append("```sh")
    lines.append("# Linux")
    lines.append("OMP_NUM_THREADS=1 OMP_PROC_BIND=true OMP_PLACES=cores \\")
    lines.append("  taskset -c 0 ./benchmark/build/ffcl_benchmark cell ffcl__hdbscan__k2__d2__n10000__t1__leaf33")
    lines.append("# macOS (6 threads: include KMP_BLOCKTIME=200 for Homebrew libomp)")
    lines.append("OMP_NUM_THREADS=6 KMP_BLOCKTIME=200 \\")
    lines.append("  ./benchmark/build/ffcl_benchmark cell ffcl__hdbscan__k2__d2__n10000__t6__leaf33")
    lines.append("python3 benchmark/scripts/make_tables.py")
    lines.append("```")
    lines.append("")
    lines.append(
        "The key format is `<library>__<algorithm>__k<k>__d<dim>__n<samples>__t<threads>__leaf<leaf>`, "
        "written to `benchmark/bin/results/cells/<key>.json`."
    )
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Render benchmark/README.md from FFCL cells or snapshots.")
    parser.add_argument("--save-snapshot", metavar="ID", help="Export local cells into benchmark/snapshots/<ID>.json")
    parser.add_argument("--label", help="Display label for --save-snapshot")
    parser.add_argument("--short-label", help="Short column label for --save-snapshot")
    parser.add_argument("--cells-only", action="store_true", help="Render only local benchmark/bin/results/cells/")
    parser.add_argument("--output", default=README_PATH, help="Output markdown path (default: benchmark/README.md)")
    args = parser.parse_args()

    if args.save_snapshot:
        snap = local_snapshot_from_cells(CELLS_DIR, args.save_snapshot, args.label, args.short_label)
        if not snap:
            sys.exit(f"no cell files in {CELLS_DIR}")
        os.makedirs(SNAPSHOTS_DIR, exist_ok=True)
        out_path = os.path.join(SNAPSHOTS_DIR, f"{args.save_snapshot}.json")
        with open(out_path, "w") as stream:
            json.dump(snap, stream, indent=2)
            stream.write("\n")
        print(f"saved {out_path} ({len(snap['cells_ms'])} cells)")

    if args.cells_only:
        snap = local_snapshot_from_cells(CELLS_DIR)
        if not snap:
            sys.exit(f"no cell files in {CELLS_DIR}")
        snapshots = [snap]
    else:
        snapshots = load_snapshots(SNAPSHOTS_DIR)
        if not snapshots:
            snap = local_snapshot_from_cells(CELLS_DIR)
            if not snap:
                sys.exit(
                    f"no snapshots in {SNAPSHOTS_DIR} and no cell files in {CELLS_DIR}\n"
                    "Generate the datasets and run the cells first (see the Reproducing section of "
                    "benchmark/README.md)."
                )
            snapshots = [snap]

    with open(args.output, "w") as stream:
        stream.write(render_markdown(snapshots))

    print(f"wrote {args.output} ({len(snapshots)} machine snapshot{'s' if len(snapshots) != 1 else ''})")


if __name__ == "__main__":
    main()
