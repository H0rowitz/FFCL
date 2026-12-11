#!/usr/bin/env python3
"""Generate the five publication-grade FFCL architectural SVG figures.

Design system: klepic.fr Swiss architectural drafting aesthetic
  - Warm bond paper (#f3f2ed), vellum plot wells (#faf9f5), alt header bands (#eae8e0)
  - Sharp 0px square corners everywhere, 3px #191919 top datum bar, 1.5px frame
  - Safety orange signal (#c94a1c / #b53e13) for FFCL & drafting dimensions
  - Pure static GitHub-compatible SVG (no <script>, no external URLs, no @font-face)
  - Zero hyphens / en-dashes / em-dashes in all figure text
  - All quantitative values read directly from repository snapshots

Outputs:
  - FFCL/docs/figures/fig_01_architecture.svg
  - FFCL/docs/figures/fig_02_cross_platform_speedup.svg
  - FFCL/docs/figures/fig_03_reference_head_to_head.svg
  - FFCL/docs/figures/fig_04_lidar_frame_budgets.svg
  - FFCL/docs/figures/fig_05_scaling_and_threads.svg
  - ../klepic_figures_gallery.html (inline preview gallery on warm architectural mat)
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
DOCS_DIR = Path(__file__).resolve().parent
REPO_ROOT = DOCS_DIR.parent
FIGURES_DIR = DOCS_DIR / "figures"
GALLERY_PATH = REPO_ROOT.parent / "klepic_figures_gallery.html"

M3_STANDALONE_JSON = REPO_ROOT / "benchmark" / "snapshots" / "apple-m3-pro-macos-arm64.json"
X86_STANDALONE_JSON = REPO_ROOT / "benchmark" / "snapshots" / "intel-i5-9600kf-linux-x86_64.json"
M3_REF_JSON = REPO_ROOT / "benchmark_references" / "snapshots" / "apple-m3-pro-macos-arm64.json"
X86_REF_README = REPO_ROOT / "benchmark_references" / "README.md"
ROBOTICS_JSON = REPO_ROOT / "benchmark_references" / "snapshots" / "apple-m3-pro-robotics-scale.json"

# ---------------------------------------------------------------------------
# klepic.fr Design Tokens (exact literals for GitHub SVG compatibility)
# ---------------------------------------------------------------------------
C_MAT = "#e6e4db"
C_PAPER = "#f3f2ed"
C_PAPER_ALT = "#eae8e0"
C_VELLUM = "#faf9f5"

C_INK = "#191919"
C_INK_MUTED = "#4f4e48"
C_INK_DISABLED = "#6a6860"

C_RULE_GRID = "#d4d1c7"
C_RULE_MID = "#ada99d"
C_RULE_STRONG = "#191919"

C_SIGNAL = "#c94a1c"
C_SIGNAL_INK = "#b53e13"
C_SIGNAL_WASH = "#f4e6df"

# Consistent series inks across all 5 figures
SERIES = {
    "ffcl": "#c94a1c",
    "pdbscan": "#191919",
    "clustering": "#1e4a5f",
    "arborx": "#8a6823",
    "wangyiqiu": "#6a6860",
    "pico_tree": "#3d5a45",
    "x86_fill": "#ada99d",
    "x86_stroke": "#4f4e48",
    "hz20": "#3d5a45",
    "hz10": "#c94a1c",
}

FONT_DISPLAY = '"Archivo", "Helvetica Neue", Arial, sans-serif'
FONT_MONO = '"Sometype Mono", ui-monospace, SFMono-Regular, Menlo, monospace'

WIDTH = 840


# ---------------------------------------------------------------------------
# Math & Formatting Helpers
# ---------------------------------------------------------------------------
def geomean(vals: list[float]) -> float:
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def fmt_ms(v: float) -> str:
    if v >= 100.0:
        return f"{v:.0f} ms"
    if v >= 10.0:
        return f"{v:.1f} ms"
    if v >= 1.0:
        return f"{v:.2f} ms"
    return f"{v:.2f} ms"


def fmt_ms_short(v: float) -> str:
    if v >= 100.0:
        return f"{v:.0f}"
    if v >= 10.0:
        return f"{v:.1f}"
    if v >= 1.0:
        return f"{v:.2f}"
    return f"{v:.3f}" if v < 0.1 else f"{v:.2f}"


def fmt_num_space(n: int) -> str:
    return f"{n:,}".replace(",", " ")


# ---------------------------------------------------------------------------
# SVG Builder Helpers
# ---------------------------------------------------------------------------
class SvgBuilder:
    def __init__(self, width: int, height: int, aria_label: str) -> None:
        self.width = width
        self.height = height
        self.aria_label = aria_label
        self.defs: list[str] = []
        self.body: list[str] = []

    def add_def(self, snippet: str) -> None:
        self.defs.append(snippet)

    def add(self, snippet: str) -> None:
        self.body.append(snippet)

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: str = "none",
        stroke: str = "none",
        stroke_width: float = 1.0,
        dash: str | None = None,
        opacity: float | None = None,
    ) -> None:
        attrs = [
            f'x="{x:.2f}"',
            f'y="{y:.2f}"',
            f'width="{w:.2f}"',
            f'height="{h:.2f}"',
            f'fill="{fill}"',
        ]
        if stroke != "none":
            attrs.append(f'stroke="{stroke}"')
            attrs.append(f'stroke-width="{stroke_width:.2f}"')
        if dash:
            attrs.append(f'stroke-dasharray="{dash}"')
        if opacity is not None:
            attrs.append(f'fill-opacity="{opacity:.2f}"')
        self.body.append(f'  <rect {" ".join(attrs)} />')

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        stroke: str = C_INK,
        stroke_width: float = 1.0,
        dash: str | None = None,
    ) -> None:
        attrs = [
            f'x1="{x1:.2f}"',
            f'y1="{y1:.2f}"',
            f'x2="{x2:.2f}"',
            f'y2="{y2:.2f}"',
            f'stroke="{stroke}"',
            f'stroke-width="{stroke_width:.2f}"',
        ]
        if dash:
            attrs.append(f'stroke-dasharray="{dash}"')
        self.body.append(f'  <line {" ".join(attrs)} />')

    def polyline(
        self,
        pts: list[tuple[float, float]],
        stroke: str = C_INK,
        stroke_width: float = 1.5,
        dash: str | None = None,
    ) -> None:
        pstr = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        attrs = [
            f'points="{pstr}"',
            'fill="none"',
            f'stroke="{stroke}"',
            f'stroke-width="{stroke_width:.2f}"',
            'stroke-linejoin="miter"',
            'stroke-linecap="square"',
        ]
        if dash:
            attrs.append(f'stroke-dasharray="{dash}"')
        self.body.append(f'  <polyline {" ".join(attrs)} />')

    def polygon(
        self,
        pts: list[tuple[float, float]],
        fill: str = C_INK,
        stroke: str = "none",
        stroke_width: float = 1.0,
    ) -> None:
        pstr = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        attrs = [f'points="{pstr}"', f'fill="{fill}"']
        if stroke != "none":
            attrs.append(f'stroke="{stroke}"')
            attrs.append(f'stroke-width="{stroke_width:.2f}"')
        self.body.append(f'  <polygon {" ".join(attrs)} />')

    def circle(
        self,
        cx: float,
        cy: float,
        r: float,
        fill: str = C_INK,
        stroke: str = "none",
        stroke_width: float = 1.0,
    ) -> None:
        attrs = [f'cx="{cx:.2f}"', f'cy="{cy:.2f}"', f'r="{r:.2f}"', f'fill="{fill}"']
        if stroke != "none":
            attrs.append(f'stroke="{stroke}"')
            attrs.append(f'stroke-width="{stroke_width:.2f}"')
        self.body.append(f'  <circle {" ".join(attrs)} />')

    def text(
        self,
        x: float,
        y: float,
        content: str,
        size: float = 10.0,
        fill: str = C_INK,
        weight: int = 400,
        mono: bool = False,
        anchor: str = "start",
        letter_spacing: float = 0.0,
        rotate: tuple[float, float, float] | None = None,
    ) -> None:
        family = FONT_MONO if mono else FONT_DISPLAY
        attrs = [
            f'x="{x:.2f}"',
            f'y="{y:.2f}"',
            f'font-family="{esc(family)}"',
            f'font-size="{size:.1f}"',
            f'font-weight="{weight}"',
            f'fill="{fill}"',
        ]
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        if letter_spacing != 0.0:
            attrs.append(f'letter-spacing="{letter_spacing:.2f}"')
        if rotate is not None:
            ang, rx, ry = rotate
            attrs.append(f'transform="rotate({ang:.1f} {rx:.2f} {ry:.2f})"')
        self.body.append(f'  <text {" ".join(attrs)}>{esc(content)}</text>')

    def dim_tick(self, x: float, y: float, r: float = 3.5, color: str = C_SIGNAL) -> None:
        """45-degree Swiss architectural slash tick."""
        self.line(x - r, y + r, x + r, y - r, stroke=color, stroke_width=1.6)

    def datum_mark(self, x: float, y: float, size: float = 5.5, color: str = C_INK) -> None:
        """Hollow architectural datum triangle resting below a datum line."""
        self.polygon(
            [(x, y), (x - size, y + size * 1.45), (x + size, y + size * 1.45)],
            fill=C_PAPER,
            stroke=color,
            stroke_width=1.35,
        )

    def marker(
        self,
        kind: str,
        x: float,
        y: float,
        color: str,
        size: float = 3.2,
        hollow: bool = False,
    ) -> None:
        fill = C_VELLUM if hollow else color
        stroke = color if hollow else C_VELLUM
        sw = 1.5 if hollow else 0.75
        if kind == "square":
            self.rect(x - size, y - size, size * 2, size * 2, fill=fill, stroke=stroke, stroke_width=sw)
        elif kind == "circle":
            self.circle(x, y, size, fill=fill, stroke=stroke, stroke_width=sw)
        elif kind == "diamond":
            s = size * 1.25
            self.polygon(
                [(x, y - s), (x + s, y), (x, y + s), (x - s, y)],
                fill=fill,
                stroke=stroke,
                stroke_width=sw,
            )
        elif kind == "triangle":
            s = size * 1.25
            self.polygon(
                [(x, y - s), (x + s, y + s * 0.85), (x - s, y + s * 0.85)],
                fill=fill,
                stroke=stroke,
                stroke_width=sw,
            )

    def render_sheet_chrome(
        self,
        stamp: str,
        title: str,
        meta_top: str,
        meta_bottom: str,
        footer_left: str,
        footer_right: str,
    ) -> None:
        """Apply exact klepic.fr outer sheet, 3px datum bar, header band, and footer."""
        # Paper background
        self.rect(0, 0, self.width, self.height, fill=C_PAPER)
        # Header metadata band
        self.rect(0, 3.0, self.width, 55.0, fill=C_PAPER_ALT)
        # Top 3px strong datum bar (tokens.css --rule-datum: 3px)
        self.rect(0, 0, self.width, 3.0, fill=C_INK)
        # Header bottom border
        self.line(0, 58, self.width, 58, stroke=C_INK, stroke_width=1.25)

        # Stamp + Title
        self.text(20, 22, stamp, size=9.5, fill=C_SIGNAL, weight=700, mono=True, letter_spacing=1.0)
        self.text(20, 45, title, size=16.5, fill=C_INK, weight=800, mono=False, letter_spacing=-0.2)

        # Right-aligned sheet metadata
        self.text(
            self.width - 20, 22, meta_top, size=9.0, fill=C_INK_MUTED, weight=600, mono=True, anchor="end", letter_spacing=0.5
        )
        self.text(
            self.width - 20, 42, meta_bottom, size=9.0, fill=C_INK_DISABLED, weight=500, mono=True, anchor="end", letter_spacing=0.4
        )

        # Footer band
        fy = self.height - 24
        self.line(0, fy, self.width, fy, stroke=C_RULE_MID, stroke_width=1.0)
        self.text(20, self.height - 9, footer_left, size=8.2, fill=C_INK_DISABLED, weight=500, mono=True)
        self.text(
            self.width - 20, self.height - 9, footer_right, size=8.2, fill=C_INK_MUTED, weight=600, mono=True, anchor="end"
        )

    def finish_frame(self) -> str:
        # Outer 1.5px crisp sheet frame drawn last so it always sits cleanly on top
        self.rect(0.75, 0.75, self.width - 1.5, self.height - 1.5, fill="none", stroke=C_INK, stroke_width=1.5)
        defs_block = ""
        if self.defs:
            defs_block = "  <defs>\n" + "\n".join(self.defs) + "\n  </defs>\n"
        style_block = (
            "  <style>\n"
            "    text { dominant-baseline: alphabetic; }\n"
            "  </style>\n"
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}" '
            f'role="img" aria-label="{esc(self.aria_label)}">\n'
            f"{style_block}"
            f"{defs_block}"
            + "\n".join(self.body)
            + "\n</svg>\n"
        )


def draw_kpi_strip(svg: SvgBuilder, y0: float, height: float, items: list[tuple[str, str, str, str]]) -> None:
    """Draw a 4-column Swiss KPI datum band directly under the sheet header."""
    svg.rect(1, y0, WIDTH - 2, height, fill=C_VELLUM)
    svg.line(1, y0 + height, WIDTH - 1, y0 + height, stroke=C_INK, stroke_width=1.25)
    col_w = (WIDTH - 2) / len(items)
    for idx, (label, val, sub, val_color) in enumerate(items):
        cx = 1 + idx * col_w
        if idx > 0:
            svg.line(cx, y0 + 6, cx, y0 + height - 6, stroke=C_RULE_MID, stroke_width=1.0)
        pad_x = cx + 16
        svg.text(pad_x, y0 + 16, label, size=8.3, fill=C_INK_MUTED, weight=600, mono=True, letter_spacing=0.6)
        svg.text(pad_x, y0 + 38, val, size=19.0, fill=val_color, weight=800, mono=False, letter_spacing=-0.3)
        svg.text(pad_x, y0 + 51, sub, size=8.4, fill=C_INK_MUTED, weight=500, mono=True)


# ---------------------------------------------------------------------------
# Data Loading
# ---------------------------------------------------------------------------
def load_all_data() -> dict[str, Any]:
    with open(M3_STANDALONE_JSON, encoding="utf-8") as f:
        m3_standalone = json.load(f)
    with open(X86_STANDALONE_JSON, encoding="utf-8") as f:
        x86_standalone = json.load(f)
    with open(M3_REF_JSON, encoding="utf-8") as f:
        m3_ref = json.load(f)
    with open(X86_REF_README, encoding="utf-8") as f:
        x86_readme = f.read()
    with open(ROBOTICS_JSON, encoding="utf-8") as f:
        robotics = json.load(f)
    return {
        "m3_standalone": m3_standalone,
        "x86_standalone": x86_standalone,
        "m3_ref": m3_ref,
        "x86_readme": x86_readme,
        "robotics": robotics,
    }


def parse_x86_reference_readme(readme_text: str) -> dict[str, Any]:
    """Parse Linux x86 64 comparable wins, per-dimension wins, off-best, and workload geomean ratios."""
    cur_dim: int | None = None
    dim_wins: dict[int, int] = {}
    dim_tot: dict[int, int] = {}
    workload_ratios: dict[tuple[str, str], float] = {}
    in_by_workload = False
    off_best = 1.33
    median_rank = 2

    m_find = re.search(
        r"FFCL is fastest in (?:\*\*)?(\d+) of (\d+)(?:\*\*)? comparable cells,\s*(?:with a )?median rank (?:of )?(?:\*\*)?(\d+)(?:\*\*)?(?:,|\s+and a)\s*(?:median|geometric mean of|geomean of)\s*(?:\*\*)?([0-9.]+)×(?:\*\*)? off the best",
        readme_text,
    )
    if not m_find:
        raise RuntimeError("Could not parse Findings summary line from benchmark_references/README.md")
    median_rank = int(m_find.group(3))
    off_best = float(m_find.group(4))

    for line in readme_text.splitlines():
        m_dim = re.match(r"^## (\d+)-?D$", line.strip())
        if m_dim:
            cur_dim = int(m_dim.group(1))
            dim_wins[cur_dim] = 0
            dim_tot[cur_dim] = 0
            continue
        if line.startswith("## KMeans") or line.startswith("## Capped") or line.startswith("## Findings"):
            cur_dim = None
        if line.startswith("### By workload"):
            in_by_workload = True
            continue
        if in_by_workload:
            if line.startswith("|") and not line.startswith("|---") and not line.startswith("| workload"):
                parts = [p.strip() for p in line.strip("|").split("|")]
                if len(parts) >= 4:
                    workload_ratios[(parts[0], parts[1])] = float(parts[2].replace("×", ""))
            elif line.strip() != "" and not line.startswith("|"):
                in_by_workload = False
        if cur_dim is not None and line.startswith("|"):
            parts = [p.strip() for p in line.strip("|").split("|")]
            if len(parts) == 11 and parts[0] != "workload" and not parts[0].startswith("---"):
                winner = parts[10]
                if winner not in ("—", "·", "-", ""):
                    dim_tot[cur_dim] += 1
                    if winner.startswith("**ffcl**"):
                        dim_wins[cur_dim] += 1

    return {
        "dim_wins": dim_wins,
        "dim_tot": dim_tot,
        "total_wins": sum(dim_wins.values()),
        "total_cells": sum(dim_tot.values()),
        "off_best": off_best,
        "median_rank": median_rank,
        "workload_ratios": workload_ratios,
    }


def compute_m3_reference_stats(m3_cells: dict[str, float]) -> dict[str, Any]:
    dims = [1, 2, 3, 4, 10]
    algs = [
        ("build", 0),
        ("knn", 0),
        ("radius", 0),
        ("dbscan", 0),
        ("mst", 2),
        ("mst", 5),
        ("mst", 10),
        ("dendrogram", 2),
        ("dendrogram", 5),
        ("dendrogram", 10),
        ("condensed", 2),
        ("condensed", 5),
        ("condensed", 10),
        ("kmeans", 0),
    ]
    libs_all = ["pico_tree", "arborx", "pdbscan", "wangyiqiu", "mlpack", "sklearn", "clustering", "eleobert"]

    dim_wins: dict[int, int] = {}
    dim_tot: dict[int, int] = {}
    ranks: list[int] = []
    off_best_list: list[float] = []
    per_alg_ranks: dict[str, list[int]] = {}

    for d in dims:
        dw = 0
        dc = 0
        for t in (1, 6):
            for alg, kk in algs:
                lf = 0 if alg == "kmeans" else 33
                fk = f"ffcl__{alg}__k{kk}__d{d}__n10000__t{t}__leaf{lf}"
                fv = m3_cells[fk]
                vals = {"ffcl": fv}
                for lib in libs_all:
                    rlf = 0 if alg == "kmeans" else 40
                    rk = f"{lib}__{alg}__k{kk}__d{d}__n10000__t{t}__leaf{rlf}"
                    if rk in m3_cells:
                        vals[lib] = m3_cells[rk]
                if len(vals) >= 2:
                    dc += 1
                    rank = sum(1 for v in vals.values() if v < fv) + 1
                    ranks.append(rank)
                    per_alg_ranks.setdefault(alg, []).append(rank)
                    best = min(vals.values())
                    off_best_list.append(fv / best)
                    if rank == 1:
                        dw += 1
        dim_wins[d] = dw
        dim_tot[d] = dc

    median_rank = sorted(ranks)[len(ranks) // 2]
    off_best = geomean(off_best_list)
    n_rank1_workloads = sum(
        1 for rs in per_alg_ranks.values() if sorted(rs)[len(rs) // 2] == 1
    )

    def pair_ratio(w: str, lib_short: str) -> float:
        lib_key = "pico_tree" if lib_short == "pico" else lib_short
        rs = []
        for k, v in m3_cells.items():
            toks = k.split("__")
            if toks[0] == lib_key and toks[1] == w:
                lf = "leaf0" if w == "kmeans" else "leaf33"
                fk = "__".join(["ffcl"] + toks[1:-1] + [lf])
                if fk in m3_cells:
                    rs.append(v / m3_cells[fk])
        return geomean(rs)

    return {
        "dim_wins": dim_wins,
        "dim_tot": dim_tot,
        "total_wins": sum(dim_wins.values()),
        "total_cells": sum(dim_tot.values()),
        "median_rank": median_rank,
        "n_rank1_workloads": n_rank1_workloads,
        "n_workloads": len(per_alg_ranks),
        "off_best": off_best,
        "pair_ratio": pair_ratio,
    }


# ---------------------------------------------------------------------------
# FIGURE 01: Architecture & HDBSCAN Pipeline
# ---------------------------------------------------------------------------
def build_fig_01(data: dict[str, Any]) -> str:
    rob = data["robotics"]
    w6 = rob["track2_lidar"]["by_threads"]["6"]["workloads"]
    voxel_ds = "kitti_000000_voxel15"
    n_voxel = w6["hdbscan"]["per_dataset"][voxel_ds]["n"]
    t_build = w6["build"]["per_dataset"][voxel_ds]["libraries"]["ffcl"]["p50_ms"]
    t_mst = w6["mst"]["per_dataset"][voxel_ds]["libraries"]["ffcl"]["p50_ms"]
    t_dend = w6["dendrogram"]["per_dataset"][voxel_ds]["libraries"]["ffcl"]["p50_ms"]
    t_hdb = w6["hdbscan"]["per_dataset"][voxel_ds]["libraries"]["ffcl"]["p50_ms"]
    t_post = max(0.0, t_hdb - t_mst)
    mst_pct = 100.0 * t_mst / t_hdb

    H = 426
    svg = SvgBuilder(
        WIDTH,
        H,
        "FFCL header only four layer C++17 architecture and six stage HDBSCAN pipeline",
    )
    svg.render_sheet_chrome(
        stamp="FIG 01 | SYSTEM ARCHITECTURE",
        title="FFCL Four Layer Architecture & HDBSCAN Execution Pipeline",
        meta_top="C++17 HEADER ONLY | OPENMP | ZERO COPY",
        meta_bottom="SHEET 01 OF 05 | 3D LIDAR REFERENCE",
        footer_left=(
            f"KITTI voxel 15cm ({fmt_num_space(n_voxel)} pts, 6t p50 on M3 Pro): "
            f"build {t_build:.1f} ms · MST {t_mst:.1f} ms ({mst_pct:.0f}%) · full HDBSCAN {t_hdb:.1f} ms"
        ),
        footer_right="SOURCE: robotics snapshot",
    )

    # Vertical zone separator
    svg.line(506, 68, 506, 392, stroke=C_RULE_MID, stroke_width=1.0, dash="3 2")

    # ---- LEFT ZONE: FOUR LAYER STACK ----
    svg.text(20, 81, "A | FOUR LAYER TEMPLATE STACK", size=9.5, fill=C_SIGNAL_INK, weight=700, mono=True, letter_spacing=0.8)
    svg.line(20, 87, 490, 87, stroke=C_INK, stroke_width=1.0)
    svg.dim_tick(20, 87, r=3.0, color=C_SIGNAL)
    svg.dim_tick(490, 87, r=3.0, color=C_SIGNAL)

    # Zero-copy iterator boundary rail on the left
    rail_x, rail_y, rail_w, rail_h = 20, 99, 36, 282
    svg.rect(rail_x, rail_y, rail_w, rail_h, fill=C_SIGNAL_WASH, stroke=C_SIGNAL, stroke_width=1.5)
    svg.text(
        rail_x + 21,
        rail_y + rail_h / 2,
        "ZERO COPY BOUNDARY · float* | Eigen | std::vector",
        size=8.6,
        fill=C_SIGNAL_INK,
        weight=700,
        mono=True,
        anchor="middle",
        letter_spacing=0.4,
        rotate=(-90, rail_x + 21, rail_y + rail_h / 2),
    )

    # Four stacked architectural layers (top = L4 API, bottom = L1 foundation)
    layers = [
        (
            "L4",
            "ffcl",
            "CLUSTERING & MST ALGORITHMS",
            "DBSCAN · GridDBSCAN · HDBSCAN · BoruvkasAlgorithm",
            "KMeans (Hamerly / Lloyd / KMeans++) · KMedoids (FasterPAM)",
            True,
        ),
        (
            "L3",
            "ffcl::search",
            "TRAVERSAL & QUERY ENGINE",
            "Searcher · TreeTraverser (single & dual tree pruning)",
            "StaticBuffer (Unsorted · WithMemory · WithUnionFind) · EdgesBuffer",
            False,
        ),
        (
            "L2",
            "ffcl::datastruct",
            "SPATIAL & GRAPH STRUCTURES",
            "KDTree + axis / split policies · AABB · Ball · SparseGrid",
            "SingleLinkageClusterTree · CondensedClusterTree · UnionFind",
            False,
        ),
        (
            "L1",
            "ffcl::common",
            "CORE FOUNDATION",
            "IteratorRange · Distances · Linear algebra · Statistics",
            "Parallel (OpenMP) · Timer · NthNearest · Random sampling",
            False,
        ),
    ]
    flow_labels = [
        "queries & neighbor buffers",
        "bounds, tree views & MST helpers",
        "metrics, math & OpenMP",
    ]

    bx = 74
    bw = 416
    bh = 56
    gap = 19
    for i, (code, ns, role, l1, l2, is_top) in enumerate(layers):
        by = 99 + i * (bh + gap)
        # Witness connector from zero-copy rail to layer box
        mid_y = by + bh / 2
        svg.line(rail_x + rail_w, mid_y, bx, mid_y, stroke=C_SIGNAL, stroke_width=1.0, dash="3 2")
        svg.dim_tick(rail_x + rail_w, mid_y, r=2.6, color=C_SIGNAL)

        box_fill = C_SIGNAL_WASH if is_top else C_VELLUM
        box_stroke = C_SIGNAL if is_top else C_INK
        box_sw = 1.75 if is_top else 1.5
        hdr_fill = C_PAPER_ALT
        svg.rect(bx, by, bw, bh, fill=box_fill, stroke=box_stroke, stroke_width=box_sw)
        svg.rect(bx + 0.75, by + 0.75, bw - 1.5, 19.5, fill=hdr_fill)
        svg.line(bx, by + 20.5, bx + bw, by + 20.5, stroke=box_stroke, stroke_width=0.9)

        # Layer tag & namespace
        svg.text(bx + 8, by + 14.2, code, size=9.0, fill=C_SIGNAL_INK, weight=700, mono=True)
        svg.text(bx + 29, by + 14.5, ns, size=11.5, fill=C_INK, weight=800, mono=False)
        svg.text(
            bx + bw - 8,
            by + 14.0,
            role,
            size=8.2,
            fill=C_SIGNAL_INK if is_top else C_INK_MUTED,
            weight=700,
            mono=True,
            anchor="end",
            letter_spacing=0.5,
        )
        # Content rows
        svg.text(bx + 10, by + 35.0, l1, size=8.8, fill=C_INK, weight=600, mono=True)
        svg.text(bx + 10, by + 48.5, l2, size=8.6, fill=C_INK_MUTED, weight=500, mono=True)

        # Upward data-flow arrow between layer i+1 -> layer i
        if i < 3:
            ax = bx + 188
            y_top = by + bh
            y_bot = by + bh + gap
            arr_col = C_SIGNAL if i == 0 else C_INK
            svg.line(ax, y_bot, ax, y_top + 4, stroke=arr_col, stroke_width=1.5)
            svg.polygon([(ax, y_top), (ax - 4.2, y_top + 6.5), (ax + 4.2, y_top + 6.5)], fill=arr_col)
            svg.text(ax + 10, y_top + 12.5, flow_labels[i], size=8.2, fill=C_INK_MUTED, weight=600, mono=True)

    # Bottom datum line under left stack
    svg.line(20, 390, 490, 390, stroke=C_INK, stroke_width=1.5)
    svg.datum_mark(38, 390, size=4.8, color=C_INK)

    # ---- RIGHT ZONE: HDBSCAN EXECUTION PIPELINE ----
    rx = 524
    svg.text(rx, 81, "B | HDBSCAN PIPELINE (KITTI 19.4k · 6t)", size=9.5, fill=C_SIGNAL_INK, weight=700, mono=True, letter_spacing=0.6)
    svg.line(rx, 87, 820, 87, stroke=C_INK, stroke_width=1.0)
    svg.dim_tick(rx, 87, r=3.0, color=C_SIGNAL)
    svg.dim_tick(820, 87, r=3.0, color=C_SIGNAL)

    stages = [
        ("01", "samples + indices", f"{fmt_num_space(n_voxel)} pts · 3D float32", "input"),
        ("02", "KDTree build", "leaf 46 · midpoint split", "normal"),
        ("03", "core distances (kNN)", "k = 5 · parallel traversal", "normal"),
        ("04", "dual tree Boruvka MST", "mutual reachability graph", "crit"),
        ("05", "single linkage dendrogram", "sorted union find merges", "normal"),
        ("06", "condensed tree + labels", "EOM stability · flat IDs", "final"),
    ]
    sw = 200
    sh = 35
    sgap = 14
    stage_mids: list[float] = []

    for idx, (num, s_title, s_sub, kind) in enumerate(stages):
        sy = 99 + idx * (sh + sgap)
        stage_mids.append(sy + sh / 2)
        if kind == "input":
            fill, stroke, stw = C_PAPER_ALT, C_INK, 1.25
            t_col, sub_col, num_col = C_INK, C_INK_MUTED, C_INK_MUTED
        elif kind == "crit":
            fill, stroke, stw = C_SIGNAL_WASH, C_SIGNAL, 1.75
            t_col, sub_col, num_col = C_INK, C_SIGNAL_INK, C_SIGNAL_INK
        elif kind == "final":
            fill, stroke, stw = C_INK, C_INK, 1.5
            t_col, sub_col, num_col = C_VELLUM, C_RULE_GRID, C_PAPER
        else:
            fill, stroke, stw = C_VELLUM, C_INK, 1.25
            t_col, sub_col, num_col = C_INK, C_INK_MUTED, C_SIGNAL_INK

        svg.rect(rx, sy, sw, sh, fill=fill, stroke=stroke, stroke_width=stw)
        svg.text(rx + 8, sy + 14.5, num, size=8.8, fill=num_col, weight=700, mono=True)
        svg.text(rx + 26, sy + 14.8, s_title, size=10.2, fill=t_col, weight=700, mono=False)
        svg.text(rx + 26, sy + 28.0, s_sub, size=8.2, fill=sub_col, weight=500, mono=True)

        if idx < len(stages) - 1:
            ax = rx + sw / 2
            y1 = sy + sh
            y2 = sy + sh + sgap
            acol = C_SIGNAL if idx in (2, 3) else C_INK
            svg.line(ax, y1, ax, y2 - 4, stroke=acol, stroke_width=1.4)
            svg.polygon([(ax, y2), (ax - 3.8, y2 - 5.5), (ax + 3.8, y2 - 5.5)], fill=acol)

    # Right timing dimension rail (x = 740, labels x = 748..820)
    rail2_x = 738
    svg.line(rail2_x, stage_mids[1], rail2_x, stage_mids[5], stroke=C_SIGNAL, stroke_width=1.25)

    callouts = [
        (1, f"{t_build:.1f} ms", "KDTree build"),
        (3, f"{t_mst:.1f} ms", "cumul. MST"),
        (5, f"{t_hdb:.1f} ms", "full HDBSCAN"),
    ]
    for sidx, big_t, sub_t in callouts:
        ym = stage_mids[sidx]
        svg.line(rx + sw, ym, rail2_x, ym, stroke=C_SIGNAL, stroke_width=0.95, dash="3 2")
        svg.dim_tick(rail2_x, ym, r=3.2, color=C_SIGNAL)
        svg.text(rail2_x + 9, ym - 1.5, big_t, size=10.5, fill=C_SIGNAL_INK, weight=700, mono=True)
        svg.text(rail2_x + 9, ym + 10.5, sub_t, size=7.8, fill=C_INK_MUTED, weight=500, mono=True)

    # Bottom datum line under right pipeline
    svg.line(rx, 390, 820, 390, stroke=C_INK, stroke_width=1.5)
    svg.datum_mark(804, 390, size=4.8, color=C_INK)

    return svg.finish_frame()


# ---------------------------------------------------------------------------
# FIGURE 02: Cross-Platform Speedup (M3 Pro vs Intel i5 9600KF)
# ---------------------------------------------------------------------------
def build_fig_02(data: dict[str, Any]) -> str:
    m3 = data["m3_standalone"]["cells_ms"]
    x86 = data["x86_standalone"]["cells_ms"]

    stats_t: dict[int, dict[str, Any]] = {}
    for t in (1, 6):
        ratios = [(x86[k] / m3[k], k, x86[k], m3[k]) for k in m3 if f"__t{t}__" in k and k in x86]
        stats_t[t] = {
            "faster": sum(1 for r in ratios if r[0] > 1.0),
            "total": len(ratios),
            "geomean": geomean([r[0] for r in ratios]),
            "best": max(ratios, key=lambda r: r[0]),
        }

    # 3D n=10000 6t bars
    workloads_3d = [
        ("build", 0, 33, "build"),
        ("knn", 0, 33, "knn"),
        ("radius", 0, 33, "radius"),
        ("dbscan", 0, 33, "dbscan"),
        ("mst", 5, 33, "mst k=5"),
        ("hdbscan", 5, 33, "hdbscan k=5"),
        ("kmeans", 0, 0, "kmeans"),
    ]
    bars_3d = []
    for alg, kk, leaf, label in workloads_3d:
        key = f"ffcl__{alg}__k{kk}__d3__n10000__t6__leaf{leaf}"
        v_m3 = m3[key]
        v_x86 = x86[key]
        bars_3d.append((label, v_m3, v_x86, v_x86 / v_m3))

    # Geomean speedup by dimension
    dims = [1, 2, 3, 4, 10]
    dim_gm: dict[int, list[float]] = {1: [], 6: []}
    for d in dims:
        for t in (1, 6):
            rs = [x86[k] / m3[k] for k in m3 if f"__d{d}__" in k and f"__t{t}__" in k and k in x86]
            dim_gm[t].append(geomean(rs))

    best6 = stats_t[6]["best"]
    best1 = stats_t[1]["best"]

    H = 454
    svg = SvgBuilder(
        WIDTH,
        H,
        "FFCL standalone speedup on Apple M3 Pro arm64 versus Intel Core i5 9600KF Linux x86 64",
    )
    svg.render_sheet_chrome(
        stamp="FIG 02 | CROSS PLATFORM SPEEDUP",
        title="FFCL Standalone: Apple M3 Pro vs Intel i5 9600KF",
        meta_top=f"{stats_t[1]['total']} CELLS PER THREAD COUNT | 1D TO 10D",
        meta_bottom="SHEET 02 OF 05 | LOWER ms IS FASTER",
        footer_left=f"M3 Pro: AppleClang 21 O3 (IEEE safe, KMP_BLOCKTIME 200) | i5 9600KF: g++ 11.4 Ofast native | {stats_t[6]['total'] - stats_t[6]['faster']} slower 6t cells: kmeans only",
        footer_right="SOURCE: benchmark/snapshots",
    )

    def key_to_kpi_label(cell_key: str) -> str:
        parts = cell_key.split("__")
        alg = parts[1].upper()
        k_part = f" {parts[2]}" if parts[2] != "k0" else ""
        dim = parts[3].lstrip("d")
        thr = parts[5].lstrip("t")
        return f"PEAK {dim}D {alg}{k_part} ({thr}t)"

    draw_kpi_strip(
        svg,
        58,
        58,
        [
            (
                "1 THREAD WIN RATE",
                f"{stats_t[1]['faster']} / {stats_t[1]['total']}",
                f"{stats_t[1]['geomean']:.2f}× geomean speedup",
                C_SIGNAL,
            ),
            (
                "6 THREAD WIN RATE",
                f"{stats_t[6]['faster']} / {stats_t[6]['total']}",
                f"{stats_t[6]['geomean']:.2f}× geomean speedup",
                C_INK,
            ),
            (
                key_to_kpi_label(best6[1]),
                f"{best6[0]:.2f}×",
                f"{best6[3]:.2f} ms vs {best6[2]:.2f} ms",
                C_SIGNAL,
            ),
            (
                key_to_kpi_label(best1[1]),
                f"{best1[0]:.2f}×",
                f"{best1[3]:.0f} ms vs {best1[2]:.0f} ms",
                C_INK,
            ),
        ],
    )

    # ---- LEFT PANEL: 3D n=10 000 Latency at 6t ----
    svg.text(20, 134, "A | 3D LATENCY AT 6 THREADS (n = 10 000, LOG10 ms)", size=9.2, fill=C_INK, weight=700, mono=True, letter_spacing=0.4)
    # Legend row
    svg.rect(20, 143, 9, 9, fill=SERIES["ffcl"])
    svg.text(33, 151, "M3 Pro (arm64, O3)", size=8.4, fill=C_INK, weight=600, mono=True)
    svg.rect(164, 143, 9, 9, fill=SERIES["x86_fill"], stroke=SERIES["x86_stroke"], stroke_width=0.9)
    svg.text(177, 151, "i5 9600KF (x86 64, Ofast)", size=8.4, fill=C_INK_MUTED, weight=500, mono=True)
    svg.text(462, 151, "SPEEDUP", size=8.0, fill=C_INK_MUTED, weight=700, mono=True, anchor="middle", letter_spacing=0.5)

    px0, py0, pw, ph = 94, 160, 338, 232
    svg.rect(px0, py0, pw, ph, fill=C_VELLUM, stroke=C_INK, stroke_width=1.25)

    log_min, log_max = math.log10(0.04), math.log10(28.0)

    def x_ms(val: float) -> float:
        return px0 + (math.log10(val) - log_min) / (log_max - log_min) * pw

    # Log gridlines & ticks
    for tv, tlbl in [(0.05, "0.05"), (0.1, "0.1"), (0.5, "0.5"), (1.0, "1"), (5.0, "5"), (10.0, "10")]:
        tx = x_ms(tv)
        svg.line(tx, py0, tx, py0 + ph, stroke=C_RULE_GRID, stroke_width=1.0)
        svg.line(tx, py0 + ph, tx, py0 + ph + 4, stroke=C_INK, stroke_width=1.0)
        svg.text(tx, py0 + ph + 15, tlbl, size=8.2, fill=C_INK_MUTED, weight=500, mono=True, anchor="middle")
    svg.text(px0 + pw / 2, py0 + ph + 28, "latency (ms, log10 scale · shorter is faster)", size=8.2, fill=C_INK_DISABLED, weight=500, mono=True, anchor="middle")

    row_h = ph / len(bars_3d)
    for idx, (lbl, vm3, vx86, sp) in enumerate(bars_3d):
        ry = py0 + idx * row_h
        if idx % 2 == 1:
            svg.rect(px0 + 0.75, ry + 0.5, pw - 1.5, row_h - 1.0, fill=C_PAPER, opacity=0.65)
        if idx > 0:
            svg.line(px0, ry, px0 + pw, ry, stroke=C_RULE_GRID, stroke_width=0.75)

        # Row label
        svg.text(px0 - 8, ry + row_h / 2 + 3.5, lbl, size=9.0, fill=C_INK, weight=700 if lbl == "dbscan" else 600, mono=True, anchor="end")

        # M3 Pro bar (top)
        b1_y = ry + 6.0
        b1_h = 9.0
        b1_w = max(2.0, x_ms(vm3) - px0)
        svg.rect(px0, b1_y, b1_w, b1_h, fill=SERIES["ffcl"])
        svg.text(px0 + b1_w + 5, b1_y + 7.8, fmt_ms_short(vm3), size=8.0, fill=C_SIGNAL_INK, weight=700, mono=True)

        # x86 64 bar (bottom)
        b2_y = b1_y + b1_h + 2.5
        b2_h = 8.5
        b2_w = max(2.0, x_ms(vx86) - px0)
        svg.rect(px0, b2_y, b2_w, b2_h, fill=SERIES["x86_fill"], stroke=SERIES["x86_stroke"], stroke_width=0.8)
        svg.text(px0 + b2_w + 5, b2_y + 7.5, fmt_ms_short(vx86), size=8.0, fill=C_INK_MUTED, weight=500, mono=True)

        # Speedup column (centered cleanly inside the right gutter)
        if lbl == "dbscan":
            svg.rect(438, ry + 6.5, 48, 20, fill=C_SIGNAL_WASH, stroke=C_SIGNAL, stroke_width=1.0)
        sp_col = C_SIGNAL_INK if sp >= 1.5 else (C_INK if sp >= 1.0 else C_INK_MUTED)
        svg.text(462, ry + row_h / 2 + 3.5, f"{sp:.2f}×", size=9.0, fill=sp_col, weight=700, mono=True, anchor="middle")

    # Re-stroke plot border cleanly
    svg.rect(px0, py0, pw, ph, fill="none", stroke=C_INK, stroke_width=1.25)

    # ---- RIGHT PANEL: Geomean Speedup Across Dimensions ----
    svg.text(510, 134, "B | GEOMEAN SPEEDUP BY DIMENSION", size=9.2, fill=C_INK, weight=700, mono=True, letter_spacing=0.4)
    # Legend row
    svg.line(510, 148, 524, 148, stroke=SERIES["ffcl"], stroke_width=2.2)
    svg.marker("square", 517, 148, SERIES["ffcl"], size=2.8)
    svg.text(529, 151, f"1 thread ({stats_t[1]['faster']}/{stats_t[1]['total']})", size=8.4, fill=C_SIGNAL_INK, weight=700, mono=True)
    svg.line(658, 148, 672, 148, stroke=C_INK, stroke_width=2.0)
    svg.marker("diamond", 665, 148, C_INK, size=2.8)
    svg.text(677, 151, f"6 threads ({stats_t[6]['faster']}/{stats_t[6]['total']})", size=8.4, fill=C_INK, weight=600, mono=True)

    rx0, ry0, rw, rh = 546, 160, 274, 232
    svg.rect(rx0, ry0, rw, rh, fill=C_VELLUM, stroke=C_INK, stroke_width=1.25)

    ymin, ymax = 0.85, 2.40

    def y_sp(val: float) -> float:
        return ry0 + (ymax - val) / (ymax - ymin) * rh

    # Y gridlines
    for yv in (1.0, 1.4, 1.8, 2.2):
        yy = y_sp(yv)
        is_parity = abs(yv - 1.0) < 1e-6
        svg.line(
            rx0,
            yy,
            rx0 + rw,
            yy,
            stroke=C_RULE_MID if is_parity else C_RULE_GRID,
            stroke_width=1.25 if is_parity else 1.0,
            dash="4 2" if is_parity else None,
        )
        svg.text(rx0 - 7, yy + 3.2, f"{yv:.1f}×", size=8.2, fill=C_INK_MUTED, weight=600 if is_parity else 500, mono=True, anchor="end")

    svg.text(rx0 + rw - 6, y_sp(1.0) - 5, "1.0× PARITY", size=7.8, fill=C_INK_MUTED, weight=700, mono=True, anchor="end", letter_spacing=0.4)

    # X positions for 1D, 2D, 3D, 4D, 10D
    xs_dim = [rx0 + 28 + i * 54.5 for i in range(5)]
    for x, d in zip(xs_dim, dims):
        svg.line(x, ry0, x, ry0 + rh, stroke=C_RULE_GRID, stroke_width=0.75)
        svg.line(x, ry0 + rh, x, ry0 + rh + 4, stroke=C_INK, stroke_width=1.0)
        svg.text(x, ry0 + rh + 15, f"{d}D", size=8.6, fill=C_INK, weight=700, mono=True, anchor="middle")
    svg.text(rx0 + rw / 2, ry0 + rh + 28, "feature dimensionality (19 cells per dim)", size=8.2, fill=C_INK_DISABLED, weight=500, mono=True, anchor="middle")

    # Series lines
    pts_1t = [(x, y_sp(v)) for x, v in zip(xs_dim, dim_gm[1])]
    pts_6t = [(x, y_sp(v)) for x, v in zip(xs_dim, dim_gm[6])]
    svg.polyline(pts_6t, stroke=C_INK, stroke_width=2.0)
    svg.polyline(pts_1t, stroke=SERIES["ffcl"], stroke_width=2.25)

    # Markers + collision-proof direct value labels
    for i, (x, v1, v6) in enumerate(zip(xs_dim, dim_gm[1], dim_gm[6])):
        y1, y6 = y_sp(v1), y_sp(v6)
        svg.marker("diamond", x, y6, C_INK, size=3.4)
        svg.marker("square", x, y1, SERIES["ffcl"], size=3.4)
        if v1 >= v6:
            # At 4D (i == 3), offset 1t label slightly left so steep 4D->10D line never kisses it
            x1_lbl = x - 8.0 if i == 3 else x
            anc1 = "end" if i == 3 else "middle"
            y1_lbl = y1 - 6.0 if i == 3 else y1 - 10.5
            x6_lbl = x + 2.0 if i == 4 else x
            svg.text(x1_lbl, y1_lbl, f"{v1:.2f}×", size=8.2, fill=C_SIGNAL_INK, weight=700, mono=True, anchor=anc1)
            svg.text(x6_lbl, y6 + 17.5, f"{v6:.2f}×", size=8.2, fill=C_INK, weight=600, mono=True, anchor="middle")
        else:
            svg.text(x, y6 - 10.5, f"{v6:.2f}×", size=8.2, fill=C_INK, weight=600, mono=True, anchor="middle")
            svg.text(x, y1 + 17.5, f"{v1:.2f}×", size=8.2, fill=C_SIGNAL_INK, weight=700, mono=True, anchor="middle")

    # Clean drafting callout box in open top-left quadrant
    svg.rect(rx0 + 10, ry0 + 10, 166, 36, fill=C_SIGNAL_WASH, stroke=C_SIGNAL, stroke_width=1.0)
    svg.text(rx0 + 17, ry0 + 24, "10D GAIN AMPLIFIES", size=8.0, fill=C_SIGNAL_INK, weight=700, mono=True, letter_spacing=0.4)
    svg.text(
        rx0 + 17,
        ry0 + 38,
        f"{dim_gm[1][-1]:.2f}× (1t) · {dim_gm[6][-1]:.2f}× (6t)",
        size=8.4,
        fill=C_INK,
        weight=700,
        mono=True,
    )

    svg.rect(rx0, ry0, rw, rh, fill="none", stroke=C_INK, stroke_width=1.25)
    return svg.finish_frame()


# ---------------------------------------------------------------------------
# FIGURE 03: Reference Head-to-Head (140 comparable cells)
# ---------------------------------------------------------------------------
def build_fig_03(data: dict[str, Any]) -> str:
    m3_stats = compute_m3_reference_stats(data["m3_ref"]["cells_ms"])
    x86_stats = parse_x86_reference_readme(data["x86_readme"])

    pairs = [
        ("dbscan", "clustering", "dbscan vs clustering"),
        ("dbscan", "arborx", "dbscan vs arborx"),
        ("radius", "arborx", "radius vs arborx"),
        ("dbscan", "eleobert", "dbscan vs eleobert"),
        ("knn", "arborx", "knn vs arborx"),
        ("mst", "arborx", "mst vs arborx"),
        ("dbscan", "pdbscan", "dbscan vs pdbscan"),
        ("mst", "wangyiqiu", "mst vs wangyiqiu"),
        ("kmeans", "clustering", "kmeans vs clustering"),
        ("mst", "clustering", "mst vs clustering"),
        ("knn", "pico", "knn vs pico"),
        ("build", "arborx", "build vs arborx"),
    ]
    paired_rows = [
        (lbl, m3_stats["pair_ratio"](w, lib), x86_stats["workload_ratios"][(w, lib)])
        for w, lib, lbl in pairs
    ]

    m3_pct = 100.0 * m3_stats["total_wins"] / m3_stats["total_cells"]
    x86_pct = 100.0 * x86_stats["total_wins"] / x86_stats["total_cells"]
    m3_3d_pct = 100.0 * m3_stats["dim_wins"][3] / m3_stats["dim_tot"][3]

    H = 548
    svg = SvgBuilder(
        WIDTH,
        H,
        "FFCL head to head against eight reference libraries across 140 comparable cells",
    )
    svg.render_sheet_chrome(
        stamp="FIG 03 | REFERENCE HEAD TO HEAD",
        title="FFCL vs Eight Reference Libraries Across 140 Comparable Cells",
        meta_top="n = 10 000 | 1t & 6t | 1D TO 10D",
        meta_bottom="SHEET 03 OF 05 | RATIO = LIB / FFCL",
        footer_left="Ratio > 1.0× means FFCL faster (geomean over comparable cells) | 50 FFCL only rows excluded from wins & rank",
        footer_right="SOURCE: benchmark_references",
    )

    draw_kpi_strip(
        svg,
        58,
        58,
        [
            (
                "M3 PRO WINS",
                f"{m3_stats['total_wins']} / {m3_stats['total_cells']}",
                f"{m3_pct:.1f}% vs {x86_pct:.1f}% x86 64",
                C_SIGNAL,
            ),
            (
                "MEDIAN RANK",
                f"#{m3_stats['median_rank']}",
                f"#1 in {m3_stats['n_rank1_workloads']} / {m3_stats['n_workloads']} workloads",
                C_INK,
            ),
            (
                "3D WIN RATE",
                f"{m3_stats['dim_wins'][3]} / {m3_stats['dim_tot'][3]}",
                f"{m3_3d_pct:.1f}% · raw build only loss",
                C_SIGNAL,
            ),
            (
                "OFF BEST GEOMEAN",
                f"{m3_stats['off_best']:.2f}×",
                f"vs {x86_stats['off_best']:.2f}× on x86 64",
                C_INK,
            ),
        ],
    )

    # ---- LEFT PANEL (62%): Paired Workload Geomean Ratios ----
    svg.text(20, 134, "A | WORKLOAD GEOMEAN RATIO (LIBRARY / FFCL · > 1× FFCL FASTER)", size=9.0, fill=C_INK, weight=700, mono=True, letter_spacing=0.3)
    svg.rect(20, 143, 9, 9, fill=SERIES["ffcl"])
    svg.text(33, 151, "Apple M3 Pro (arm64)", size=8.3, fill=C_SIGNAL_INK, weight=700, mono=True)
    svg.rect(172, 143, 9, 9, fill=SERIES["x86_fill"], stroke=SERIES["x86_stroke"], stroke_width=0.9)
    svg.text(185, 151, "Intel i5 9600KF (x86 64)", size=8.3, fill=C_INK_MUTED, weight=500, mono=True)
    svg.line(348, 147.5, 364, 147.5, stroke=C_INK, stroke_width=1.25, dash="3 2")
    svg.text(369, 151, "1.0× parity", size=8.3, fill=C_INK_MUTED, weight=600, mono=True)

    px0, py0, pw, ph = 152, 160, 376, 332
    svg.rect(px0, py0, pw, ph, fill=C_VELLUM, stroke=C_INK, stroke_width=1.25)

    max_x = 6.0

    def x_rat(v: float) -> float:
        return px0 + (v / max_x) * pw

    # Subtle < 1.0x reference-faster zone wash
    svg.rect(px0 + 0.75, py0 + 0.75, x_rat(1.0) - px0 - 0.75, ph - 1.5, fill=C_PAPER_ALT, opacity=0.75)

    # Vertical gridlines
    for tick in (0, 1, 2, 3, 4, 5, 6):
        tx = x_rat(float(tick))
        if tick == 1:
            svg.line(tx, py0, tx, py0 + ph, stroke=C_INK, stroke_width=1.35, dash="4 2")
        elif 0 < tick < 6:
            svg.line(tx, py0, tx, py0 + ph, stroke=C_RULE_GRID, stroke_width=1.0)
        svg.line(tx, py0 + ph, tx, py0 + ph + 4, stroke=C_INK, stroke_width=1.0)
        svg.text(tx, py0 + ph + 15, f"{tick}×", size=8.2, fill=C_INK if tick == 1 else C_INK_MUTED, weight=700 if tick == 1 else 500, mono=True, anchor="middle")

    row_h = ph / len(paired_rows)
    p3_labels: list[tuple[float, float, str, str, int, float]] = []
    for idx, (lbl, r_m3, r_x86) in enumerate(paired_rows):
        ry = py0 + idx * row_h
        if idx > 0:
            svg.line(px0, ry, px0 + pw, ry, stroke=C_RULE_GRID, stroke_width=0.75)
        is_loss = r_m3 < 1.0
        svg.text(px0 - 8, ry + row_h / 2 + 3.2, lbl, size=8.7, fill=C_INK_MUTED if is_loss else C_INK, weight=700 if idx == 0 else 600, mono=True, anchor="end")

        # M3 Pro bar (top)
        b1_y = ry + 4.5
        b1_h = 9.0
        b1_w = max(2.0, x_rat(r_m3) - px0)
        svg.rect(px0, b1_y, b1_w, b1_h, fill=SERIES["ffcl"])
        p3_labels.append((px0 + b1_w + 5, b1_y + 7.7, f"{r_m3:.2f}×", C_SIGNAL_INK, 700, 8.0))

        # x86 64 bar (bottom)
        b2_y = b1_y + b1_h + 2.0
        b2_h = 7.5
        b2_w = max(2.0, x_rat(r_x86) - px0)
        svg.rect(px0, b2_y, b2_w, b2_h, fill=SERIES["x86_fill"], stroke=SERIES["x86_stroke"], stroke_width=0.75)
        p3_labels.append((px0 + b2_w + 5, b2_y + 6.9, f"{r_x86:.2f}×", C_INK_MUTED, 500, 7.8))

    # Draw parity line over bars, then draw crisp knockout-backed labels so parity line never strikes text
    x_par = x_rat(1.0)
    svg.line(x_par, py0, x_par, py0 + ph, stroke=C_INK, stroke_width=1.25, dash="4 2")
    for lx, ly, ltxt, lcol, lwt, lsz in p3_labels:
        lw_est = len(ltxt) * (lsz * 0.62) + 3.0
        if lx - 2 <= x_par <= lx + lw_est:
            svg.rect(lx - 1.5, ly - lsz * 0.82, lw_est, lsz * 1.05, fill=C_VELLUM)
        svg.text(lx, ly, ltxt, size=lsz, fill=lcol, weight=lwt, mono=True)
    svg.rect(px0, py0, pw, ph, fill="none", stroke=C_INK, stroke_width=1.25)

    # ---- RIGHT PANEL (38%): Win Rate by Dimension ----
    svg.text(550, 134, "B | WIN RATE BY DIMENSION", size=9.0, fill=C_INK, weight=700, mono=True, letter_spacing=0.4)
    svg.rect(550, 141, 9, 9, fill=SERIES["x86_fill"], stroke=SERIES["x86_stroke"], stroke_width=0.9)
    svg.text(563, 149, f"x86 64 ({x86_stats['total_wins']}/{x86_stats['total_cells']})", size=8.2, fill=C_INK_MUTED, weight=500, mono=True)
    svg.rect(682, 141, 9, 9, fill=SERIES["ffcl"])
    svg.text(695, 149, f"M3 Pro ({m3_stats['total_wins']}/{m3_stats['total_cells']})", size=8.2, fill=C_SIGNAL_INK, weight=700, mono=True)

    rx0, ry0, rw, rh = 582, 164, 238, 246
    svg.rect(rx0, ry0, rw, rh, fill=C_VELLUM, stroke=C_INK, stroke_width=1.25)

    def y_pct(p: float) -> float:
        return ry0 + (100.0 - p) / 100.0 * rh

    for pv in (0, 25, 50, 75, 100):
        yy = y_pct(float(pv))
        if 0 < pv < 100:
            svg.line(rx0, yy, rx0 + rw, yy, stroke=C_RULE_GRID, stroke_width=1.0, dash="3 2" if pv == 50 else None)
        svg.text(rx0 - 6, yy + 3.0, f"{pv}%", size=8.0, fill=C_INK_MUTED, weight=500, mono=True, anchor="end")

    dims = [1, 2, 3, 4, 10]
    slot_w = rw / len(dims)
    for i, d in enumerate(dims):
        sx = rx0 + i * slot_w
        p_x86 = 100.0 * x86_stats["dim_wins"][d] / x86_stats["dim_tot"][d]
        p_m3 = 100.0 * m3_stats["dim_wins"][d] / m3_stats["dim_tot"][d]

        bw = 15.0
        x1 = sx + 6.5
        x2 = sx + 26.0
        h1 = (p_x86 / 100.0) * rh
        h2 = (p_m3 / 100.0) * rh

        svg.rect(x1, ry0 + rh - h1, bw, h1, fill=SERIES["x86_fill"], stroke=SERIES["x86_stroke"], stroke_width=0.9)
        svg.rect(x2, ry0 + rh - h2, bw, h2, fill=SERIES["ffcl"])

        # Value labels: >= 19.5px center spacing; 2-digit integers never collide even when equal at 10D
        y_lbl1 = ry0 + rh - h1 - 5.5
        y_lbl2 = ry0 + rh - h2 - 5.5
        if abs(p_x86 - p_m3) < 1.0:
            # Equal height at 10D: clean single centered annotation above both bars
            svg.text((x1 + x2 + bw) / 2, y_lbl2, f"{p_m3:.0f}%", size=8.2, fill=C_INK, weight=700, mono=True, anchor="middle")
        else:
            svg.text(x1 + bw / 2, y_lbl1, f"{p_x86:.0f}%", size=8.0, fill=C_INK_MUTED, weight=600, mono=True, anchor="middle")
            svg.text(x2 + bw / 2, y_lbl2, f"{p_m3:.0f}%", size=8.2, fill=C_SIGNAL_INK, weight=700, mono=True, anchor="middle")

        svg.text(sx + slot_w / 2, ry0 + rh + 15, f"{d}D", size=8.8, fill=C_INK, weight=700, mono=True, anchor="middle")

    svg.rect(rx0, ry0, rw, rh, fill="none", stroke=C_INK, stroke_width=1.25)

    # Compact Swiss tabular readout box below right chart (y = 434..504)
    tb_x, tb_y, tb_w, tb_h = 550, 434, 270, 72
    svg.rect(tb_x, tb_y, tb_w, tb_h, fill=C_PAPER_ALT, stroke=C_INK, stroke_width=1.15)
    svg.line(tb_x, tb_y + 20, tb_x + tb_w, tb_y + 20, stroke=C_RULE_MID, stroke_width=0.9)
    per_dim_tot = m3_stats["dim_tot"][1]
    low_d_wins = sum(m3_stats["dim_wins"][d] for d in (1, 2, 3))
    low_d_tot = sum(m3_stats["dim_tot"][d] for d in (1, 2, 3))
    low_d_pct = 100.0 * low_d_wins / low_d_tot
    svg.text(tb_x + 10, tb_y + 13.5, f"M3 PRO WINS / {per_dim_tot} CELLS PER DIM", size=8.0, fill=C_SIGNAL_INK, weight=700, mono=True, letter_spacing=0.4)
    counts_str = "  ".join(f"{d}D:{m3_stats['dim_wins'][d]}/{m3_stats['dim_tot'][d]}" for d in dims)
    svg.text(tb_x + 10, tb_y + 36, counts_str, size=8.1, fill=C_INK, weight=700, mono=True)
    svg.text(tb_x + 10, tb_y + 51, f"1D to 3D: {low_d_wins} / {low_d_tot} wins ({low_d_pct:.1f}% win rate)", size=8.0, fill=C_INK_MUTED, weight=600, mono=True)
    svg.text(tb_x + 10, tb_y + 64, "10D: clustering leads high D MST / HDBSCAN", size=7.9, fill=C_INK_DISABLED, weight=500, mono=True)

    return svg.finish_frame()


# ---------------------------------------------------------------------------
# FIGURE 04: Real LiDAR Frame Latency vs 20 Hz & 10 Hz Budgets (6t)
# ---------------------------------------------------------------------------
def build_fig_04(data: dict[str, Any]) -> str:
    rob = data["robotics"]
    w6 = rob["track2_lidar"]["by_threads"]["6"]["workloads"]
    wins6 = rob["verdict_highlights"]["lidar_6t_wins_ffcl"]

    scans = [
        ("nuscenes_n015_noground", "nuScenes n015", "10.6k · no ground"),
        ("kitti_000000_voxel15", "KITTI voxel 15cm", "19.4k · no ground"),
        ("kitti_000000_noground", "KITTI 000000", "64.6k · no ground"),
        ("kitti_000002_noground", "KITTI 000002", "82.7k · dense wall"),
        ("kitti_000000_raw", "KITTI 000000 raw", "115.4k · w/ ground"),
    ]

    H = 512
    svg = SvgBuilder(
        WIDTH,
        H,
        "Real 3D LiDAR frame latency at 6 threads on Apple M3 Pro versus 20 Hz and 10 Hz real time budgets",
    )

    # Architectural 45-degree hatch patterns for MST-only partial bars
    svg.add_def(
        '    <pattern id="fig04_hatch_grey" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">\n'
        f'      <rect width="6" height="6" fill="{C_VELLUM}" />\n'
        f'      <line x1="0" y1="0" x2="0" y2="6" stroke="{SERIES["wangyiqiu"]}" stroke-width="2.4" />\n'
        "    </pattern>"
    )
    svg.add_def(
        '    <pattern id="fig04_hatch_ochre" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">\n'
        f'      <rect width="6" height="6" fill="{C_VELLUM}" />\n'
        f'      <line x1="0" y1="0" x2="0" y2="6" stroke="{SERIES["arborx"]}" stroke-width="2.4" />\n'
        "    </pattern>"
    )

    svg.render_sheet_chrome(
        stamp="FIG 04 | ROBOTICS LIDAR BUDGETS",
        title="Real 3D LiDAR Frame Latency vs 20 Hz & 10 Hz Budgets (6t)",
        meta_top="APPLE M3 PRO (6t) | p50 BARS + p95 TICKS",
        meta_bottom="SHEET 04 OF 05 | LOG10 ms SCALE",
        footer_left=(
            f"† MST only (no condensed tree / labels) | FFCL wins {wins6['dbscan']['wins']}/{wins6['dbscan']['total']} "
            "LiDAR scans in DBSCAN & HDBSCAN (incl. crosswalk & port yard)"
        ),
        footer_right="SOURCE: robotics snapshot",
    )

    # Shared Legend Strip (y = 58..94)
    svg.rect(1, 58, WIDTH - 2, 36, fill=C_VELLUM)
    svg.line(1, 94, WIDTH - 1, 94, stroke=C_INK, stroke_width=1.15)

    # Row 1: Series (aligned to Panel A bar order: ffcl, pdbscan, arborx, clustering, then wangyiqiu)
    lx = 20
    legend_items = [
        ("ffcl", SERIES["ffcl"], SERIES["ffcl"], 108),
        ("pdbscan", SERIES["pdbscan"], SERIES["pdbscan"], 112),
        ("arborx (solid / †MST)", SERIES["arborx"], SERIES["arborx"], 180),
        ("clustering", SERIES["clustering"], SERIES["clustering"], 124),
        ("wangyiqiu† (MST only)", "url(#fig04_hatch_grey)", SERIES["wangyiqiu"], 180),
    ]
    for lbl, fill, stroke, step in legend_items:
        svg.rect(lx, 64, 10, 8.5, fill=fill, stroke=stroke, stroke_width=1.0)
        svg.text(lx + 14, 71.5, lbl, size=8.2, fill=C_INK, weight=700 if lbl == "ffcl" else 600, mono=True)
        lx += step

    # Row 2: Markers & budget datums
    svg.line(20, 84, 34, 84, stroke=C_INK, stroke_width=1.1)
    svg.line(34, 79.5, 34, 88.5, stroke=C_INK, stroke_width=1.75)
    svg.text(40, 87, "bar = p50 | tick = p95", size=8.0, fill=C_INK_MUTED, weight=600, mono=True)

    svg.line(226, 84, 248, 84, stroke=SERIES["hz20"], stroke_width=1.5, dash="4 2")
    svg.text(254, 87, "50 ms (20 Hz budget)", size=8.0, fill=SERIES["hz20"], weight=700, mono=True)

    svg.line(420, 84, 442, 84, stroke=SERIES["hz10"], stroke_width=1.5, dash="4 2")
    svg.text(448, 87, "100 ms (10 Hz budget)", size=8.0, fill=C_SIGNAL_INK, weight=700, mono=True)

    svg.rect(624, 80, 10, 8, fill="url(#fig04_hatch_ochre)", stroke=SERIES["arborx"], stroke_width=1.0)
    svg.text(638, 87, "hatched = partial MST only†", size=8.0, fill=C_INK_MUTED, weight=600, mono=True)

    # Panel geometry
    py0, ph = 132, 316
    p1_x, p1_w = 138, 330
    p2_x, p2_w = 490, 330

    svg.text(p1_x, 111, "A | 3D DBSCAN (6t · eps 0.50 m · minPts 5)", size=9.0, fill=C_INK, weight=700, mono=True, letter_spacing=0.3)
    svg.text(p2_x, 111, "B | FULL HDBSCAN & MST ONLY† (6t · k = 5)", size=9.0, fill=C_INK, weight=700, mono=True, letter_spacing=0.3)

    log_min, log_max = math.log10(1.0), math.log10(450.0)

    def x_log(x0: float, w: float, ms: float) -> float:
        return x0 + (math.log10(max(1.0, ms)) - log_min) / (log_max - log_min) * w

    # Draw both plot frames, log gridlines, and budget datums
    for px, pw in ((p1_x, p1_w), (p2_x, p2_w)):
        svg.rect(px, py0, pw, ph, fill=C_VELLUM, stroke=C_INK, stroke_width=1.25)
        for tv in (1, 5, 10, 50, 100, 200):
            tx = x_log(px, pw, float(tv))
            if tv not in (50, 100):
                svg.line(tx, py0, tx, py0 + ph, stroke=C_RULE_GRID, stroke_width=1.0)
            svg.line(tx, py0 + ph, tx, py0 + ph + 4, stroke=C_INK, stroke_width=1.0)
            lbl_col = SERIES["hz20"] if tv == 50 else (C_SIGNAL_INK if tv == 100 else C_INK_MUTED)
            svg.text(
                tx,
                py0 + ph + 15,
                f"{tv}",
                size=8.1,
                fill=lbl_col,
                weight=700 if tv in (50, 100) else 500,
                mono=True,
                anchor="middle",
            )
        svg.text(px + pw / 2, py0 + ph + 28, "frame latency (ms, log10 scale)", size=8.0, fill=C_INK_DISABLED, weight=500, mono=True, anchor="middle")

        # Budget flags above top rule (never colliding with bars)
        x50 = x_log(px, pw, 50.0)
        x100 = x_log(px, pw, 100.0)
        svg.text(x50 - 3, py0 - 5, "20 Hz", size=7.8, fill=SERIES["hz20"], weight=700, mono=True, anchor="end")
        svg.dim_tick(x50, py0, r=2.8, color=SERIES["hz20"])
        svg.text(x100 + 3, py0 - 5, "10 Hz", size=7.8, fill=C_SIGNAL_INK, weight=700, mono=True, anchor="start")
        svg.dim_tick(x100, py0, r=2.8, color=SERIES["hz10"])

    # Plot rows across 5 LiDAR scans (defer value labels until after budget lines for crisp knockouts)
    row_h = ph / len(scans)
    bar_h = 9.8
    bar_gap = 2.6
    deferred_labels: list[tuple[float, float, str, str, int, str]] = []

    for sidx, (ds_key, ds_name, ds_sub) in enumerate(scans):
        ry = py0 + sidx * row_h
        row_bg = C_PAPER if sidx % 2 == 1 else C_VELLUM
        if sidx % 2 == 1:
            svg.rect(p1_x + 0.75, ry + 0.5, p1_w - 1.5, row_h - 1.0, fill=C_PAPER, opacity=0.65)
            svg.rect(p2_x + 0.75, ry + 0.5, p2_w - 1.5, row_h - 1.0, fill=C_PAPER, opacity=0.65)
        if sidx > 0:
            svg.line(p1_x, ry, p1_x + p1_w, ry, stroke=C_RULE_MID, stroke_width=0.8)
            svg.line(p2_x, ry, p2_x + p2_w, ry, stroke=C_RULE_MID, stroke_width=0.8)

        # Shared scan label on left
        svg.text(p1_x - 8, ry + row_h / 2 - 2, ds_name, size=9.0, fill=C_INK, weight=700, mono=False, anchor="end")
        svg.text(p1_x - 8, ry + row_h / 2 + 10.5, ds_sub, size=7.8, fill=C_INK_MUTED, weight=500, mono=True, anchor="end")

        # Panel A: DBSCAN (ffcl, pdbscan, arborx, clustering)
        db_libs = w6["dbscan"]["per_dataset"][ds_key]["libraries"]
        db_order = [
            ("ffcl", SERIES["ffcl"], SERIES["ffcl"]),
            ("pdbscan", SERIES["pdbscan"], SERIES["pdbscan"]),
            ("arborx", SERIES["arborx"], SERIES["arborx"]),
            ("clustering", SERIES["clustering"], SERIES["clustering"]),
        ]
        top_pad = (row_h - (4 * bar_h + 3 * bar_gap)) / 2
        for bidx, (lib, bfill, bstroke) in enumerate(db_order):
            by = ry + top_pad + bidx * (bar_h + bar_gap)
            p50 = db_libs[lib]["p50_ms"]
            p95 = db_libs[lib]["p95_ms"]
            x50_b = x_log(p1_x, p1_w, p50)
            x95_b = x_log(p1_x, p1_w, p95)
            svg.rect(p1_x, by, max(2.0, x50_b - p1_x), bar_h, fill=bfill)
            # p95 whisker + vertical tick
            ymid = by + bar_h / 2
            svg.line(x50_b, ymid, x95_b, ymid, stroke=C_INK, stroke_width=1.0)
            svg.line(x95_b, by - 0.8, x95_b, by + bar_h + 0.8, stroke=C_INK, stroke_width=1.5)
            lbl_x = max(x50_b, x95_b) + 4.5
            deferred_labels.append((
                lbl_x,
                by + 8.0,
                fmt_ms_short(p50),
                C_SIGNAL_INK if lib == "ffcl" else C_INK_MUTED,
                700 if lib == "ffcl" else 500,
                row_bg,
            ))

        # Panel B: Full HDBSCAN (ffcl, clustering) + MST only (wangyiqiu†, arborx†)
        hdb_libs = w6["hdbscan"]["per_dataset"][ds_key]["libraries"]
        mst_libs = w6["mst"]["per_dataset"][ds_key]["libraries"]
        b_order = [
            ("ffcl", hdb_libs["ffcl"], SERIES["ffcl"], SERIES["ffcl"], False),
            ("clustering", hdb_libs["clustering"], SERIES["clustering"], SERIES["clustering"], False),
            ("wangyiqiu", mst_libs["wangyiqiu"], "url(#fig04_hatch_grey)", SERIES["wangyiqiu"], True),
            ("arborx", mst_libs["arborx"], "url(#fig04_hatch_ochre)", SERIES["arborx"], True),
        ]
        for bidx, (lib, cell, bfill, bstroke, is_partial) in enumerate(b_order):
            by = ry + top_pad + bidx * (bar_h + bar_gap)
            p50 = cell["p50_ms"]
            p95 = cell["p95_ms"]
            x50_b = x_log(p2_x, p2_w, p50)
            x95_b = x_log(p2_x, p2_w, p95)
            svg.rect(
                p2_x,
                by,
                max(2.0, x50_b - p2_x),
                bar_h,
                fill=bfill,
                stroke=bstroke if is_partial else "none",
                stroke_width=1.0 if is_partial else 0.0,
            )
            ymid = by + bar_h / 2
            svg.line(x50_b, ymid, x95_b, ymid, stroke=C_INK, stroke_width=1.0)
            svg.line(x95_b, by - 0.8, x95_b, by + bar_h + 0.8, stroke=C_INK, stroke_width=1.5)
            lbl_x = max(x50_b, x95_b) + 4.5
            suffix = "†" if is_partial else ""
            deferred_labels.append((
                lbl_x,
                by + 8.0,
                f"{fmt_ms_short(p50)}{suffix}",
                C_SIGNAL_INK if lib == "ffcl" else C_INK_MUTED,
                700 if lib == "ffcl" else 500,
                row_bg,
            ))

    # Vertical dashed budget lines drawn over bars, then knock-out backed labels drawn cleanly on top
    budget_xs = []
    for px, pw in ((p1_x, p1_w), (p2_x, p2_w)):
        x50 = x_log(px, pw, 50.0)
        x100 = x_log(px, pw, 100.0)
        budget_xs.extend([x50, x100])
        svg.line(x50, py0, x50, py0 + ph, stroke=SERIES["hz20"], stroke_width=1.45, dash="4 2")
        svg.line(x100, py0, x100, py0 + ph, stroke=SERIES["hz10"], stroke_width=1.45, dash="4 2")

    for lx, ly, ltxt, lcol, lwt, rbg in deferred_labels:
        lw_est = len(ltxt) * (7.8 * 0.62) + 3.0
        if any(lx - 2.0 <= bx <= lx + lw_est for bx in budget_xs):
            svg.rect(lx - 1.5, ly - 6.6, lw_est, 8.4, fill=rbg)
        svg.text(lx, ly, ltxt, size=7.8, fill=lcol, weight=lwt, mono=True)

    for px, pw in ((p1_x, p1_w), (p2_x, p2_w)):
        svg.rect(px, py0, pw, ph, fill="none", stroke=C_INK, stroke_width=1.25)

    return svg.finish_frame()


# ---------------------------------------------------------------------------
# FIGURE 05: 3D Scaling (10k to 250k) & Apple M3 Pro 5P + 6E Thread Sweep
# ---------------------------------------------------------------------------
def build_fig_05(data: dict[str, Any]) -> str:
    rob = data["robotics"]
    const_r = rob["track1_synthetic"]["constant_radius_dbscan_6t"]
    const_d = rob["track1_synthetic"]["constant_density"]["6"]["dbscan"]
    threads = rob["track3_threads"]

    H = 446
    svg = SvgBuilder(
        WIDTH,
        H,
        "3D DBSCAN scaling from 10k to 250k samples and Apple M3 Pro 5P plus 6E thread scaling on 65k KITTI",
    )
    svg.render_sheet_chrome(
        stamp="FIG 05 | SCALING & CORE TOPOLOGY",
        title="3D DBSCAN Scaling (10k to 250k) & M3 Pro 5P + 6E Thread Sweep",
        meta_top="6t SYNTHETIC 3D | 65k KITTI NO GROUND",
        meta_bottom="SHEET 05 OF 05 | LOG LATENCY AXES",
        footer_left="Left: 6t synthetic 3D (fixed r = 0.50 m solid; constant density dashed) | Right: 64 598 pt KITTI no ground | † MST only",
        footer_right="SOURCE: robotics snapshot",
    )

    # ---- LEFT PANEL: 3D DBSCAN Scaling 10k to 250k (log-log) ----
    svg.text(20, 79, "A | 3D DBSCAN SCALING (10k TO 250k · 6t · LOG LOG)", size=9.0, fill=C_INK, weight=700, mono=True, letter_spacing=0.3)

    # Compact two-line legend for Left Panel
    svg.line(20, 92, 34, 92, stroke=SERIES["ffcl"], stroke_width=2.1)
    svg.text(38, 95, "ffcl", size=8.1, fill=C_SIGNAL_INK, weight=700, mono=True)
    svg.line(74, 92, 88, 92, stroke=SERIES["pdbscan"], stroke_width=1.8)
    svg.text(92, 95, "pdbscan", size=8.1, fill=C_INK, weight=600, mono=True)
    svg.line(146, 92, 160, 92, stroke=SERIES["arborx"], stroke_width=1.8)
    svg.text(164, 95, "arborx", size=8.1, fill=SERIES["arborx"], weight=600, mono=True)
    svg.line(212, 92, 226, 92, stroke=SERIES["clustering"], stroke_width=1.8)
    svg.text(230, 95, "clustering", size=8.1, fill=SERIES["clustering"], weight=600, mono=True)

    svg.line(20, 106, 36, 106, stroke=C_INK, stroke_width=1.8)
    svg.text(41, 109, "solid = fixed radius 0.50 m", size=7.9, fill=C_INK_MUTED, weight=600, mono=True)
    svg.line(208, 106, 224, 106, stroke=C_INK, stroke_width=1.6, dash="4 2")
    svg.text(229, 109, "dashed = const density (cd)", size=7.9, fill=C_INK_MUTED, weight=600, mono=True)

    lx0, ly0, lw, lh = 62, 120, 342, 260
    svg.rect(lx0, ly0, lw, lh, fill=C_VELLUM, stroke=C_INK, stroke_width=1.25)

    l_xmin, l_xmax = math.log10(8000.0), math.log10(1250000.0)
    l_ymin, l_ymax = math.log10(1.0), math.log10(700.0)

    def lx_n(n: float) -> float:
        return lx0 + (math.log10(n) - l_xmin) / (l_xmax - l_xmin) * lw

    def ly_ms(ms: float) -> float:
        return ly0 + (l_ymax - math.log10(ms)) / (l_ymax - l_ymin) * lh

    # Gridlines & ticks
    for nv, nlbl in [(10000, "10k"), (50000, "50k"), (100000, "100k"), (250000, "250k")]:
        tx = lx_n(nv)
        svg.line(tx, ly0, tx, ly0 + lh, stroke=C_RULE_GRID, stroke_width=1.0)
        svg.line(tx, ly0 + lh, tx, ly0 + lh + 4, stroke=C_INK, stroke_width=1.0)
        svg.text(tx, ly0 + lh + 15, nlbl, size=8.1, fill=C_INK, weight=600, mono=True, anchor="middle")
    svg.text(lx0 + lw / 2 - 22, ly0 + lh + 28, "point count n (log10)", size=8.0, fill=C_INK_DISABLED, weight=500, mono=True, anchor="middle")

    for yv in (1, 5, 10, 50, 100, 500):
        ty = ly_ms(float(yv))
        svg.line(lx0, ty, lx0 + lw, ty, stroke=C_RULE_GRID, stroke_width=1.0)
        svg.text(lx0 - 6, ty + 3.0, f"{yv}", size=8.0, fill=C_INK_MUTED, weight=500, mono=True, anchor="end")
    svg.text(24, ly0 + lh / 2, "p50 latency (ms, log10)", size=8.0, fill=C_INK_MUTED, weight=600, mono=True, anchor="middle", rotate=(-90, 24, ly0 + lh / 2))

    # Helper to extract sorted points
    def synth_pts(section: dict[str, Any], lib: str) -> list[tuple[int, float]]:
        return sorted((int(v["n"]), float(v["p50_ms"])) for v in section[lib]["by_dataset"].values())

    # Plot constant density dashed lines first (ffcl & pdbscan)
    cd_specs = [
        ("ffcl", SERIES["ffcl"], "square"),
        ("pdbscan", SERIES["pdbscan"], "circle"),
    ]
    cd_end: dict[str, tuple[float, float, float]] = {}
    for lib, col, mk in cd_specs:
        raw = synth_pts(const_d, lib)
        pts = [(lx_n(n), ly_ms(v)) for n, v in raw]
        svg.polyline(pts, stroke=col, stroke_width=1.65, dash="5 3")
        for x, y in pts:
            svg.marker(mk, x, y, col, size=3.0, hollow=True)
        cd_end[lib] = (pts[-1][0], pts[-1][1], raw[-1][1])

    # Plot fixed-radius 0.50m solid lines (all 4 libs)
    cr_specs = [
        ("clustering", SERIES["clustering"], "diamond", 1.75),
        ("arborx", SERIES["arborx"], "triangle", 1.75),
        ("pdbscan", SERIES["pdbscan"], "circle", 1.85),
        ("ffcl", SERIES["ffcl"], "square", 2.35),
    ]
    cr_end: dict[str, tuple[float, float, float, float]] = {}
    for lib, col, mk, sw in cr_specs:
        raw = synth_pts(const_r, lib)
        pts = [(lx_n(n), ly_ms(v)) for n, v in raw]
        svg.polyline(pts, stroke=col, stroke_width=sw)
        for x, y in pts:
            svg.marker(mk, x, y, col, size=3.2, hollow=False)
        cr_end[lib] = (pts[-1][0], pts[-1][1], raw[-1][1], float(const_r[lib]["multiplier"]))

    # Crisp Swiss leader-aligned 250k endpoint labels (guaranteed >= 17px vertical separation & generous right margin)
    lbl_x = lx_n(250000) + 12
    clust_vs_ffcl = cr_end["clustering"][2] / cr_end["ffcl"][2]
    left_callouts = [
        (cr_end["clustering"][0], cr_end["clustering"][1], 143.0, f"{cr_end['clustering'][2]:.0f} ms ({clust_vs_ffcl:.1f}× FFCL)", SERIES["clustering"], 700),
        (cr_end["arborx"][0], cr_end["arborx"][1], 172.0, f"{cr_end['arborx'][2]:.0f} ms", SERIES["arborx"], 600),
        (cd_end["ffcl"][0], cd_end["ffcl"][1], 192.0, f"{cd_end['ffcl'][2]:.1f} ms cd", C_SIGNAL_INK, 700),
        (cd_end["pdbscan"][0], cd_end["pdbscan"][1], 212.0, f"{cd_end['pdbscan'][2]:.1f} ms cd", C_INK, 600),
        (cr_end["pdbscan"][0], cr_end["pdbscan"][1], 238.0, f"{cr_end['pdbscan'][2]:.1f} ms", C_INK, 600),
        (cr_end["ffcl"][0], cr_end["ffcl"][1], 258.0, f"{cr_end['ffcl'][2]:.1f} ms", C_SIGNAL_INK, 700),
    ]
    for px_pt, py_pt, ly_slot, text_s, col, wt in left_callouts:
        svg.line(px_pt + 4, py_pt, lbl_x - 3, ly_slot - 2.5, stroke=col, stroke_width=0.85, dash="2 2")
        svg.text(lbl_x, ly_slot, text_s, size=7.9, fill=col, weight=wt, mono=True)

    # Callout box in open bottom-right of Left Panel explaining constant-density crossing
    svg.rect(lx0 + 132, ly0 + lh - 40, 200, 32, fill=C_PAPER_ALT, stroke=C_RULE_MID, stroke_width=1.0)
    svg.text(lx0 + 139, ly0 + lh - 27, "250k CONST DENSITY CROSSING", size=7.6, fill=C_INK, weight=700, mono=True, letter_spacing=0.3)
    svg.text(
        lx0 + 139,
        ly0 + lh - 14,
        f"pdbscan {cd_end['pdbscan'][2]:.1f} ms vs ffcl {cd_end['ffcl'][2]:.1f} ms",
        size=7.8,
        fill=C_INK_MUTED,
        weight=600,
        mono=True,
    )
    svg.rect(lx0, ly0, lw, lh, fill="none", stroke=C_INK, stroke_width=1.25)

    # ---- RIGHT PANEL: M3 Pro 5P + 6E Thread Scaling (65k KITTI no ground) ----
    svg.text(434, 79, "B | M3 PRO 5P + 6E THREAD SWEEP (65k KITTI)", size=9.0, fill=C_INK, weight=700, mono=True, letter_spacing=0.3)

    # Two-line legend for Right Panel
    svg.line(434, 92, 448, 92, stroke=SERIES["ffcl"], stroke_width=2.2)
    svg.text(452, 95, "ffcl HDB", size=8.0, fill=C_SIGNAL_INK, weight=700, mono=True)
    svg.line(506, 92, 520, 92, stroke=SERIES["clustering"], stroke_width=1.8)
    svg.text(524, 95, "clust HDB", size=8.0, fill=SERIES["clustering"], weight=600, mono=True)
    svg.line(586, 92, 600, 92, stroke=SERIES["wangyiqiu"], stroke_width=1.8, dash="4 2")
    svg.text(604, 95, "wangyiqiu† MST", size=8.0, fill=SERIES["wangyiqiu"], weight=600, mono=True)
    svg.line(702, 92, 716, 92, stroke=SERIES["arborx"], stroke_width=1.8, dash="4 2")
    svg.text(720, 95, "arborx† MST", size=8.0, fill=SERIES["arborx"], weight=600, mono=True)

    svg.line(434, 106, 448, 106, stroke=SERIES["ffcl"], stroke_width=2.0)
    svg.marker("square", 441, 106, SERIES["ffcl"], size=2.6, hollow=True)
    svg.text(452, 109, "ffcl DBSCAN", size=8.0, fill=C_SIGNAL_INK, weight=700, mono=True)
    svg.line(534, 106, 548, 106, stroke=SERIES["pdbscan"], stroke_width=1.8)
    svg.marker("circle", 541, 106, SERIES["pdbscan"], size=2.6)
    svg.text(552, 109, "pdbscan DBSCAN", size=8.0, fill=C_INK, weight=600, mono=True)

    rx0, ry0, rw, rh = 474, 120, 346, 260
    svg.rect(rx0, ry0, rw, rh, fill=C_VELLUM, stroke=C_INK, stroke_width=1.25)

    r_tmin, r_tmax = 0.6, 12.8
    r_ymin, r_ymax = math.log10(2.0), math.log10(750.0)

    def rx_t(t: float) -> float:
        return rx0 + (t - r_tmin) / (r_tmax - r_tmin) * rw

    def ry_ms(ms: float) -> float:
        return ry0 + (r_ymax - math.log10(ms)) / (r_ymax - r_ymin) * rh

    # Subtle signal wash over E-core region (t > 5)
    x_5p = rx_t(5.0)
    svg.rect(x_5p, ry0 + 0.75, rx0 + rw - x_5p - 0.75, rh - 1.5, fill=C_SIGNAL_WASH, opacity=0.72)

    # Gridlines & ticks
    for tv in (1, 2, 4, 5, 6, 8, 10):
        tx = rx_t(float(tv))
        if tv != 5:
            svg.line(tx, ry0, tx, ry0 + rh, stroke=C_RULE_GRID, stroke_width=0.9)
        svg.line(tx, ry0 + rh, tx, ry0 + rh + 4, stroke=C_INK, stroke_width=1.0)
        svg.text(tx, ry0 + rh + 15, f"{tv}", size=8.1, fill=C_SIGNAL_INK if tv == 5 else C_INK, weight=700 if tv == 5 else 500, mono=True, anchor="middle")
    svg.text(rx0 + rw / 2 - 20, ry0 + rh + 28, "hardware threads (5 P cores + 6 E cores)", size=8.0, fill=C_INK_DISABLED, weight=500, mono=True, anchor="middle")

    for yv in (5, 10, 50, 100, 500):
        ty = ry_ms(float(yv))
        svg.line(rx0, ty, rx0 + rw, ty, stroke=C_RULE_GRID, stroke_width=1.0)
        svg.text(rx0 - 6, ty + 3.0, f"{yv}", size=8.0, fill=C_INK_MUTED, weight=500, mono=True, anchor="end")

    # 5 P-core vertical datum line + header flags
    svg.line(x_5p, ry0, x_5p, ry0 + rh, stroke=C_SIGNAL, stroke_width=1.5, dash="4 2")
    svg.dim_tick(x_5p, ry0, r=3.0, color=C_SIGNAL)
    svg.text(x_5p - 5, ry0 + 13, "5 P CORES", size=7.8, fill=C_SIGNAL_INK, weight=700, mono=True, anchor="end", letter_spacing=0.4)
    svg.text(rx0 + rw - 7, ry0 + 13, "+6 E CORES (t > 5)", size=7.8, fill=C_SIGNAL_INK, weight=700, mono=True, anchor="end", letter_spacing=0.4)

    def thread_pts(workload: str, lib: str) -> list[tuple[int, float]]:
        curve = threads["workloads"][workload][lib]["curve"]
        return sorted((int(t), float(v["p50_ms"])) for t, v in curve.items())

    t_series = [
        ("hdbscan", "clustering", SERIES["clustering"], "diamond", 1.75, None, False),
        ("mst", "arborx", SERIES["arborx"], "triangle", 1.65, "4 2", False),
        ("mst", "wangyiqiu", SERIES["wangyiqiu"], "circle", 1.75, "4 2", False),
        ("hdbscan", "ffcl", SERIES["ffcl"], "square", 2.35, None, False),
        ("dbscan", "pdbscan", SERIES["pdbscan"], "circle", 1.75, None, False),
        ("dbscan", "ffcl", SERIES["ffcl"], "square", 2.15, None, True),
    ]
    t_ends: dict[tuple[str, str], tuple[float, float, float]] = {}
    t5_vals: dict[tuple[str, str], tuple[float, float, float]] = {}

    for wk, lib, col, mk, sw, dash, hollow in t_series:
        raw = thread_pts(wk, lib)
        pts = [(rx_t(t), ry_ms(v)) for t, v in raw]
        svg.polyline(pts, stroke=col, stroke_width=sw, dash=dash)
        for (t, v), (x, y) in zip(raw, pts):
            svg.marker(mk, x, y, col, size=3.1, hollow=hollow)
            if t == 5:
                t5_vals[(wk, lib)] = (x, y, v)
        t_ends[(wk, lib)] = (pts[-1][0], pts[-1][1], raw[-1][1])

    # Highlight FFCL 5t sweet-spot rings
    for key in (("hdbscan", "ffcl"), ("dbscan", "ffcl")):
        x5, y5, _ = t5_vals[key]
        svg.circle(x5, y5, 6.2, fill="none", stroke=C_SIGNAL, stroke_width=1.4)

    # Crisp 10t endpoint labels with elbow leaders
    rlbl_x = rx_t(10.0) + 12
    right_callouts = [
        (("hdbscan", "clustering"), 192.0, SERIES["clustering"], 600),
        (("mst", "arborx"), 212.0, SERIES["arborx"], 600),
        (("hdbscan", "ffcl"), 230.0, C_SIGNAL_INK, 700),
        (("mst", "wangyiqiu"), 248.0, SERIES["wangyiqiu"], 600),
        (("dbscan", "ffcl"), 334.0, C_SIGNAL_INK, 700),
        (("dbscan", "pdbscan"), 352.0, C_INK, 600),
    ]
    for key, yslot, col, wt in right_callouts:
        px_pt, py_pt, val10 = t_ends[key]
        svg.line(px_pt + 4, py_pt, rlbl_x - 3, yslot - 2.5, stroke=col, stroke_width=0.85, dash="2 2")
        txt = f"{val10:.0f} ms" if val10 >= 100 else (f"{val10:.1f} ms" if val10 >= 10 else f"{val10:.2f} ms")
        svg.text(rlbl_x, yslot, txt, size=7.9, fill=col, weight=wt, mono=True)

    # Sweet-spot callout box placed cleanly in the wide vertical gap between HDBSCAN (~41ms) and DBSCAN (~5ms)
    hdb5 = t5_vals[("hdbscan", "ffcl")]
    db5 = t5_vals[("dbscan", "ffcl")]
    cb_x, cb_y, cb_w, cb_h = rx0 + 114, 272, 222, 42
    svg.rect(cb_x, cb_y, cb_w, cb_h, fill=C_VELLUM, stroke=C_SIGNAL, stroke_width=1.15)
    svg.text(cb_x + 8, cb_y + 13.5, f"5t SWEET SPOT: {hdb5[2]:.1f} ms HDB | {db5[2]:.2f} ms DBS", size=7.6, fill=C_SIGNAL_INK, weight=700, mono=True)
    svg.text(cb_x + 8, cb_y + 26.0, "OpenMP barrier regresses on E cores;", size=7.6, fill=C_INK_MUTED, weight=500, mono=True)
    svg.text(cb_x + 8, cb_y + 37.0, "Parlay work stealing stays flat at 6 to 10t", size=7.6, fill=C_INK_MUTED, weight=500, mono=True)

    # Thin witness from 5t HDBSCAN ring down to callout box, plus clean downward tag under 5t DBSCAN ring (never crosses pdbscan!)
    svg.line(hdb5[0], hdb5[1] + 6.5, hdb5[0] + 8, cb_y, stroke=C_SIGNAL, stroke_width=0.95, dash="2 2")
    svg.text(db5[0], db5[1] + 16.5, f"{db5[2]:.2f} ms", size=7.6, fill=C_SIGNAL_INK, weight=700, mono=True, anchor="middle")

    svg.rect(rx0, ry0, rw, rh, fill="none", stroke=C_INK, stroke_width=1.25)
    return svg.finish_frame()


# ---------------------------------------------------------------------------
# Automated Static SVG Verification (Overlap, Clipping, Hyphens, Hygiene)
# ---------------------------------------------------------------------------
FORBIDDEN_DASHES = ("-", "\u2013", "\u2014", "\u2212")


def estimate_text_bbox(elem: ET.Element) -> tuple[float, float, float, float, str]:
    """Conservative bounding-box estimate for an SVG <text> element."""
    txt = "".join(elem.itertext())
    x = float(elem.attrib.get("x", "0"))
    y = float(elem.attrib.get("y", "0"))
    fs = float(elem.attrib.get("font-size", "10"))
    ff = elem.attrib.get("font-family", "")
    fw = int(elem.attrib.get("font-weight", "400"))
    ls = float(elem.attrib.get("letter-spacing", "0"))
    anchor = elem.attrib.get("text-anchor", "start")

    is_mono = "Mono" in ff or "monospace" in ff
    # Conservative average character width ratio
    cw_factor = 0.60 if is_mono else (0.55 if fw >= 700 else 0.51)
    est_w = len(txt) * (fs * cw_factor + ls)
    ascent = fs * 0.80
    descent = fs * 0.22

    if anchor == "middle":
        x0, x1 = x - est_w / 2.0, x + est_w / 2.0
    elif anchor == "end":
        x0, x1 = x - est_w, x
    else:
        x0, x1 = x, x + est_w
    y0, y1 = y - ascent, y + descent

    tf = elem.attrib.get("transform", "")
    m = re.match(r"rotate\(\s*([+-]?[0-9.]+)\s+([+-]?[0-9.]+)\s+([+-]?[0-9.]+)\s*\)", tf)
    if m:
        ang = math.radians(float(m.group(1)))
        cx, cy = float(m.group(2)), float(m.group(3))
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        ca, sa = math.cos(ang), math.sin(ang)
        rc = [
            (cx + (px - cx) * ca - (py - cy) * sa, cy + (px - cx) * sa + (py - cy) * ca)
            for px, py in corners
        ]
        x0 = min(p[0] for p in rc)
        x1 = max(p[0] for p in rc)
        y0 = min(p[1] for p in rc)
        y1 = max(p[1] for p in rc)

    return (x0, y0, x1, y1, txt)


def verify_svg(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    root = ET.fromstring(raw)

    vb = [float(v) for v in root.attrib["viewBox"].split()]
    vx0, vy0, vw, vh = vb
    vx1, vy1 = vx0 + vw, vy0 + vh

    errors: list[str] = []

    # 1. Hygiene checks: zero <script>, zero @font-face, zero external URLs, zero rounded corners
    if "<script" in raw.lower():
        errors.append("Found <script> tag")
    if "@font-face" in raw.lower():
        errors.append("Found @font-face rule")
    for url in re.findall(r"https?://[^\s\"'<>]+", raw):
        if url != "http://www.w3.org/2000/svg":
            errors.append(f"External URL found: {url}")

    # 2. Check aria-label for hyphens
    aria = root.attrib.get("aria-label", "")
    for ch in FORBIDDEN_DASHES:
        if ch in aria:
            errors.append(f"Forbidden dash {repr(ch)} in aria-label: {aria!r}")

    text_boxes: list[tuple[float, float, float, float, str]] = []

    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        # Zero rounded corners
        for attr in ("rx", "ry"):
            if attr in elem.attrib and float(elem.attrib[attr]) > 0:
                errors.append(f"Rounded corner {attr}={elem.attrib[attr]} on <{tag}>")

        # Coordinate bounds checks
        if tag == "rect":
            x = float(elem.attrib.get("x", "0"))
            y = float(elem.attrib.get("y", "0"))
            w = float(elem.attrib.get("width", "0"))
            h = float(elem.attrib.get("height", "0"))
            # Skip <pattern> internal geometry
            if w > 0 and h > 0 and (x < vx0 - 1 or y < vy0 - 1 or x + w > vx1 + 1 or y + h > vy1 + 1):
                errors.append(f"Rect out of viewBox: ({x},{y},{w},{h})")
        elif tag == "line":
            x1 = float(elem.attrib.get("x1", "0"))
            y1 = float(elem.attrib.get("y1", "0"))
            x2 = float(elem.attrib.get("x2", "0"))
            y2 = float(elem.attrib.get("y2", "0"))
            for px, py in ((x1, y1), (x2, y2)):
                if px < vx0 - 2 or py < vy0 - 2 or px > vx1 + 2 or py > vy1 + 2:
                    errors.append(f"Line out of viewBox: ({x1},{y1})-({x2},{y2})")
        elif tag == "text":
            txt = "".join(elem.itertext())
            for ch in FORBIDDEN_DASHES:
                if ch in txt:
                    errors.append(f"Forbidden dash {repr(ch)} in <text>: {txt!r}")
            bb = estimate_text_bbox(elem)
            x0, y0, x1, y1, _ = bb
            if x0 < vx0 + 1 or x1 > vx1 - 1 or y0 < vy0 + 1 or y1 > vy1 - 1:
                errors.append(
                    f"Text clipped/near edge: {txt!r} bbox=({x0:.1f},{y0:.1f},{x1:.1f},{y1:.1f}) vs ({vx0},{vy0},{vx1},{vy1})"
                )
            text_boxes.append(bb)

    # 3. Pairwise text bounding-box overlap check
    overlaps = 0
    for i in range(len(text_boxes)):
        ax0, ay0, ax1, ay1, at = text_boxes[i]
        for j in range(i + 1, len(text_boxes)):
            bx0, by0, bx1, by1, bt = text_boxes[j]
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            if ox > 0.5 and oy > 0.5:
                overlaps += 1
                errors.append(
                    f"Text overlap ({ox:.1f}x{oy:.1f}px): {at!r} [{ax0:.1f},{ay0:.1f},{ax1:.1f},{ay1:.1f}] "
                    f"vs {bt!r} [{bx0:.1f},{by0:.1f},{bx1:.1f},{by1:.1f}]"
                )

    return {
        "file": path.name,
        "width": int(vw),
        "height": int(vh),
        "bytes": len(raw.encode("utf-8")),
        "texts": len(text_boxes),
        "overlaps": overlaps,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Gallery HTML Builder
# ---------------------------------------------------------------------------
def build_gallery_html(svg_entries: list[tuple[str, str]]) -> str:
    plates = []
    for fname, content in svg_entries:
        plates.append(
            f'      <figure class="plate" aria-label="{esc(fname)}">\n'
            f'        <div class="plate-svg">\n{content.strip()}\n        </div>\n'
            f"      </figure>"
        )
    joined = "\n".join(plates)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>FFCL Architectural Figures Gallery</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background: transparent;
      color: {C_INK};
      font-family: {FONT_DISPLAY};
    }}
    .mat-frame {{
      width: 100%;
      max-width: 672px;
      margin: 0 auto;
      padding: 10px;
      background: {C_MAT};
      border: 1.5px solid {C_INK};
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .gallery-header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      padding-bottom: 6px;
      border-bottom: 2px solid {C_INK};
      font-family: {FONT_MONO};
      font-size: 10px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .gallery-header strong {{
      color: {C_SIGNAL_INK};
    }}
    .plate {{
      margin: 0;
    }}
    .plate-svg svg {{
      display: block;
      width: 100%;
      height: auto;
    }}
  </style>
</head>
<body>
  <div class="mat-frame">
    <div class="gallery-header">
      <span><strong>FFCL</strong> | KLEPIC SWISS DRAFTING FIGURE SET (01 TO 05)</span>
      <span>WARM BOND PAPER · 840 PX PLATES</span>
    </div>
{joined}
  </div>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="Generate FFCL klepic.fr architectural SVG figures.")
    parser.add_argument(
        "--gallery",
        metavar="PATH",
        default=None,
        help="Optional path to emit a combined inline HTML gallery preview (omitted by default).",
    )
    args = parser.parse_args()

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    data = load_all_data()

    specs = [
        ("fig_01_architecture.svg", build_fig_01),
        ("fig_02_cross_platform_speedup.svg", build_fig_02),
        ("fig_03_reference_head_to_head.svg", build_fig_03),
        ("fig_04_lidar_frame_budgets.svg", build_fig_04),
        ("fig_05_scaling_and_threads.svg", build_fig_05),
    ]

    svg_entries: list[tuple[str, str]] = []
    all_ok = True
    reports: list[dict[str, Any]] = []

    for fname, builder in specs:
        content = builder(data)
        out_path = FIGURES_DIR / fname
        out_path.write_text(content, encoding="utf-8")
        rep = verify_svg(out_path)
        reports.append(rep)
        svg_entries.append((fname, content))
        status = "PASS" if not rep["errors"] else "FAIL"
        print(
            f"[{status}] {rep['file']:36s} {rep['width']}x{rep['height']}  "
            f"bytes={rep['bytes']:6d}  texts={rep['texts']:3d}  overlaps={rep['overlaps']}  errors={len(rep['errors'])}"
        )
        for err in rep["errors"]:
            all_ok = False
            print(f"       ERROR: {err}")

    if args.gallery:
        gallery_path = Path(args.gallery)
        gallery_html = build_gallery_html(svg_entries)
        gallery_path.write_text(gallery_html, encoding="utf-8")
        print(f"[DONE] Wrote gallery preview: {gallery_path} ({len(gallery_html.encode('utf-8'))} bytes)")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
