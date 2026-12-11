# FFCL against the reference libraries — Apple M3 Pro (macOS arm64)

FFCL against the reference libraries under `benchmark_references/`, at 10 000 samples, five feature counts, one and six threads. Every table is a pure function of the cell files (archived in `benchmark_references/snapshots/apple-m3-pro-macos-arm64.json`); nothing is hand-edited.

The Linux x86-64 (Intel Core i5-9600KF) matrix lives in [`benchmark_references/README.md`](README.md).

## How to read this

- **CPU** Apple M3 Pro, 11 physical cores (5P + 6E), 11 hardware threads (no SMT), macOS 26.6.2 (Darwin 25.6.0, arm64, AC power).
- **Compiler** Apple clang version 21.0.0 (clang-2100.4.1.1) + Homebrew libomp 23.1.6 for FFCL (`-O3` (default Release)); the reference adapters build at `-O3 -DNDEBUG -mcpu=native`.
- **Ratio convention**: every library cell is **library time ÷ FFCL time**. `< 1` means the library is faster, `> 1` means slower, and the FFCL column is `1.00`. The winner is the smallest ratio in the row, so `winner_ms = winner_ratio × ffcl_ms` recovers the winner's absolute time from the two cells shown.
- **Timing**: 3 tries per dataset; a cell is the geometric mean over the 7 datasets of the per-dataset mean, in ms. A multi-thread cell is the best of 3 whole runs, ranked by median.
- **Datasets**: the 7 generated sets, 10 000 samples each, at 1, 2, 3, 4 and 10 features. `kmedoids` and the single-tree MST are capped at 5 000 samples.
- **Leaf size**: each library's own default. FFCL's is `max(16, sqrt(n)/3)` — 33 at 10 000 samples — and the reference adapters use 40. mlpack's DBSCAN cannot be set and stays at its own 20; `clustering`'s DBSCAN honours 40 through its range-index template but its HDBSCAN MST backends hardcode 64 (Boruvka) and 16 (Prim); `eleobert` hardcodes 10.
- **Threads**: 1 and 6, `OMP_NUM_THREADS` / `PARLAY_NUM_THREADS` set per row, `OMP_PROC_BIND=true OMP_PLACES=cores`, and `KMP_BLOCKTIME=200` on macOS so Homebrew `libomp` (which defaults to `0 ms` on Darwin) matches Linux OpenMP's active wait window. macOS does not expose userland `taskset` core pinning. pico_tree, mlpack and the Python rows are single-threaded by construction and appear in the one-thread tables only.
- **Cumulative rows**: every row is timed from the raw dataset to its own result, including the index build and, for the tree rows, the core distances and the MST. The two exceptions are the query-only `knn` and `radius` rows.
- **Conventions**: kNN 1 000 queries at k = 2; radius 1 000 queries at radius 0.5; DBSCAN radius 0.5 with `min_pts` = 5 (FFCL at `min_samples` = 4); HDBSCAN `min_cluster_size` = 20; KMeans 8 centroids; KMedoids 8 medoids, FasterPAM. `k` is the mutual-reachability k of the MST, dendrogram, condensed and HDBSCAN rows only. The KMeans rows are **not** a like-for-like workload — see the note under the tables.
- **† marks a partial row**: the library produces a result for the same stage but with a documented caveat. mlpack's MST is a plain Euclidean one, not a mutual-reachability one. Partial rows are shown but excluded from the winner column.
- **‡ marks a row with no complete reference cell**, so FFCL is the only entrant and the winner column is a dash rather than `ffcl`. That covers `mst_single` and `kmedoids`, which no measured reference implements, and `hdbscan`, where the only reference is partial (†). A † cell is shown but never wins. ArborX's and wangyiqiu's HDBSCAN stop at the dendrogram (no condensed tree, no flat labels), so their `hdbscan` cells are dashes rather than ratios against a shorter pipeline; the `dendrogram` and `condensed` rows are the like-for-like comparisons.
- **Snapshot, not a build artefact.** The tables describe one run on one machine. The cell files under `benchmark_references/bin/results/cells/` and `benchmark/bin/results/cells/` are gitignored, so a fresh clone cannot regenerate these numbers without re-running the cells. Any single cell can be recomputed with the per-cell command below and the whole document regenerated from the cell store.
- **References per family.** pico_tree and ArborX for build/kNN/radius, ArborX, pdbscan and eleobert for DBSCAN, ArborX and wangyiqiu for MST/dendrogram, mlpack and sklearn for KMeans. `clustering` (Lallapallooza) is the modern alternative measured across DBSCAN, the whole HDBSCAN family (MST, dendrogram, condensed, full labels) and KMeans; it is the only reference that completes `condensed` and the only full-HDBSCAN reference. KMedoids has no reference here. nanoflann, FLANN, scipy, the Python `hdbscan` and sklearn_extra still build and can be measured one cell at a time with the per-cell CLI below.
- **`wangyiqiu` is pargeo's `hdbscan`.** The column is the parallel HDBSCAN of Wang, Yu, Gu and Shun, *Fast Parallel Algorithms for Euclidean Minimum Spanning Tree and Hierarchical Spatial Clustering*, cloned from [github.com/wangyiqiu/hdbscan](https://github.com/wangyiqiu/hdbscan). Earlier revisions of this report labelled it `pargeo`, after the paper's implementation name, which readers did not recognise as a library; the id and the column now carry the repository owner. It computes the mutual-reachability MST and the single-linkage dendrogram, but no condensed tree and no flat labels, so its `hdbscan` cells are dashes and its `dendrogram` row is the like-for-like comparison.

## Tables

## 1-D

### 10000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.562177 ms) | 0.76 | 0.45 | — | — | — | — | — | — | **arborx** (0.45×, 0.250479 ms) |
| knn | 1.00 (0.189930 ms) | 1.14 | 1.59 | — | — | — | — | — | — | **ffcl** (1.00×, 0.189930 ms) |
| radius | 1.00 (3.14 ms) | 0.46 | 1.72 | — | — | — | — | — | — | **pico** (0.46×, 1.45 ms) |
| dbscan | 1.00 (0.161772 ms) | — | 5.57 | — | — | — | — | 38.91 | — | **ffcl** (1.00×, 0.161772 ms) |
| mst k=2 | 1.00 (6.64 ms) | — | 2.16 | — | — | — | — | 2.13 | — | **ffcl** (1.00×, 6.64 ms) |
| mst k=5 | 1.00 (7.73 ms) | — | 1.84 | — | — | — | — | 1.65 | — | **ffcl** (1.00×, 7.73 ms) |
| mst k=10 | 1.00 (7.56 ms) | — | 2.04 | — | — | — | — | 1.60 | — | **ffcl** (1.00×, 7.56 ms) |
| dendrogram k=2 | 1.00 (7.07 ms) | — | 2.13 | — | — | — | — | 1.83 | — | **ffcl** (1.00×, 7.07 ms) |
| dendrogram k=5 | 1.00 (8.37 ms) | — | 1.84 | — | — | — | — | 1.43 | — | **ffcl** (1.00×, 8.37 ms) |
| dendrogram k=10 | 1.00 (8.14 ms) | — | 1.98 | — | — | — | — | 1.56 | — | **ffcl** (1.00×, 8.14 ms) |
| condensed k=2 | 1.00 (7.42 ms) | — | — | — | — | — | — | 1.72 | — | **ffcl** (1.00×, 7.42 ms) |
| condensed k=5 | 1.00 (8.33 ms) | — | — | — | — | — | — | 1.49 | — | **ffcl** (1.00×, 8.33 ms) |
| condensed k=10 | 1.00 (8.18 ms) | — | — | — | — | — | — | 1.52 | — | **ffcl** (1.00×, 8.18 ms) |
| hdbscan k=2 ‡ | 1.00 (7.31 ms) | — | — | — | — | — | — | 1.79 † | — | — |
| hdbscan k=5 ‡ | 1.00 (8.57 ms) | — | — | — | — | — | — | 1.45 † | — | — |
| hdbscan k=10 ‡ | 1.00 (8.37 ms) | — | — | — | — | — | — | 1.51 † | — | — |
| kmeans | 1.00 (1.44 ms) | — | — | — | — | 5.05 | 1.64 | 7.86 | — | **ffcl** (1.00×, 1.44 ms) |

### 10000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.585794 ms) | — | 0.49 | — | — | — | — | — | — | **arborx** (0.49×, 0.284215 ms) |
| knn | 1.00 (0.043957 ms) | — | 3.39 | — | — | — | — | — | — | **ffcl** (1.00×, 0.043957 ms) |
| radius | 1.00 (0.820607 ms) | — | 3.07 | — | — | — | — | — | — | **ffcl** (1.00×, 0.820607 ms) |
| dbscan | 1.00 (0.179802 ms) | — | 7.86 | — | — | — | — | 11.89 | — | **ffcl** (1.00×, 0.179802 ms) |
| mst k=2 | 1.00 (3.20 ms) | — | 1.53 | — | — | — | — | 1.78 | — | **ffcl** (1.00×, 3.20 ms) |
| mst k=5 | 1.00 (3.13 ms) | — | 1.47 | — | — | — | — | 1.83 | — | **ffcl** (1.00×, 3.13 ms) |
| mst k=10 | 1.00 (2.93 ms) | — | 1.67 | — | — | — | — | 2.02 | — | **ffcl** (1.00×, 2.93 ms) |
| dendrogram k=2 | 1.00 (3.52 ms) | — | 1.63 | — | — | — | — | 1.67 | — | **ffcl** (1.00×, 3.52 ms) |
| dendrogram k=5 | 1.00 (4.38 ms) | — | 1.24 | — | — | — | — | 1.35 | — | **ffcl** (1.00×, 4.38 ms) |
| dendrogram k=10 | 1.00 (3.59 ms) | — | 1.60 | — | — | — | — | 1.64 | — | **ffcl** (1.00×, 3.59 ms) |
| condensed k=2 | 1.00 (3.58 ms) | — | — | — | — | — | — | 1.71 | — | **ffcl** (1.00×, 3.58 ms) |
| condensed k=5 | 1.00 (3.87 ms) | — | — | — | — | — | — | 1.47 | — | **ffcl** (1.00×, 3.87 ms) |
| condensed k=10 | 1.00 (3.72 ms) | — | — | — | — | — | — | 1.65 | — | **ffcl** (1.00×, 3.72 ms) |
| hdbscan k=2 ‡ | 1.00 (3.70 ms) | — | — | — | — | — | — | 1.66 † | — | — |
| hdbscan k=5 ‡ | 1.00 (4.41 ms) | — | — | — | — | — | — | 1.34 † | — | — |
| hdbscan k=10 ‡ | 1.00 (3.64 ms) | — | — | — | — | — | — | 1.74 † | — | — |
| kmeans | 1.00 (0.752928 ms) | — | — | — | — | — | — | 2.12 | — | **ffcl** (1.00×, 0.752928 ms) |

## 2-D

### 10000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.642111 ms) | 0.70 | 0.60 | — | — | — | — | — | — | **arborx** (0.60×, 0.382575 ms) |
| knn | 1.00 (0.259596 ms) | 1.06 | 1.66 | — | — | — | — | — | — | **ffcl** (1.00×, 0.259596 ms) |
| radius | 1.00 (0.652884 ms) | 1.04 | 2.50 | — | — | — | — | — | — | **ffcl** (1.00×, 0.652884 ms) |
| dbscan | 1.00 (0.985380 ms) | — | 7.73 | 5.88 | — | — | — | 7.51 | 6.85 | **ffcl** (1.00×, 0.985380 ms) |
| mst k=2 | 1.00 (11.5 ms) | — | 2.35 | — | 1.23 | — | — | 1.94 | — | **ffcl** (1.00×, 11.5 ms) |
| mst k=5 | 1.00 (13.1 ms) | — | 2.09 | — | 1.48 | — | — | 1.30 | — | **ffcl** (1.00×, 13.1 ms) |
| mst k=10 | 1.00 (11.6 ms) | — | 2.76 | — | 2.29 | — | — | 1.60 | — | **ffcl** (1.00×, 11.6 ms) |
| dendrogram k=2 | 1.00 (11.6 ms) | — | 2.35 | — | 1.27 | — | — | 1.94 | — | **ffcl** (1.00×, 11.6 ms) |
| dendrogram k=5 | 1.00 (12.8 ms) | — | 2.19 | — | 1.57 | — | — | 1.35 | — | **ffcl** (1.00×, 12.8 ms) |
| dendrogram k=10 | 1.00 (12.2 ms) | — | 2.65 | — | 2.25 | — | — | 1.53 | — | **ffcl** (1.00×, 12.2 ms) |
| condensed k=2 | 1.00 (13.1 ms) | — | — | — | — | — | — | 1.80 | — | **ffcl** (1.00×, 13.1 ms) |
| condensed k=5 | 1.00 (13.8 ms) | — | — | — | — | — | — | 1.27 | — | **ffcl** (1.00×, 13.8 ms) |
| condensed k=10 | 1.00 (12.3 ms) | — | — | — | — | — | — | 1.55 | — | **ffcl** (1.00×, 12.3 ms) |
| hdbscan k=2 ‡ | 1.00 (11.6 ms) | — | — | — | — | — | — | 1.98 † | — | — |
| hdbscan k=5 ‡ | 1.00 (14.2 ms) | — | — | — | — | — | — | 1.24 † | — | — |
| hdbscan k=10 ‡ | 1.00 (13.2 ms) | — | — | — | — | — | — | 1.54 † | — | — |
| kmeans | 1.00 (2.27 ms) | — | — | — | — | 3.81 | 1.52 | 2.50 | — | **ffcl** (1.00×, 2.27 ms) |

### 10000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.611627 ms) | — | 0.56 | — | — | — | — | — | — | **arborx** (0.56×, 0.344047 ms) |
| knn | 1.00 (0.055277 ms) | — | 3.59 | — | — | — | — | — | — | **ffcl** (1.00×, 0.055277 ms) |
| radius | 1.00 (0.163475 ms) | — | 3.12 | — | — | — | — | — | — | **ffcl** (1.00×, 0.163475 ms) |
| dbscan | 1.00 (0.432884 ms) | — | 7.03 | 4.27 | — | — | — | 5.28 | — | **ffcl** (1.00×, 0.432884 ms) |
| mst k=2 | 1.00 (3.94 ms) | — | 1.94 | — | 1.36 | — | — | 2.24 | — | **ffcl** (1.00×, 3.94 ms) |
| mst k=5 | 1.00 (4.15 ms) | — | 1.84 | — | 1.71 | — | — | 1.87 | — | **ffcl** (1.00×, 4.15 ms) |
| mst k=10 | 1.00 (3.85 ms) | — | 2.21 | — | 2.40 | — | — | 2.04 | — | **ffcl** (1.00×, 3.85 ms) |
| dendrogram k=2 | 1.00 (4.55 ms) | — | 1.80 | — | 1.37 | — | — | 1.96 | — | **ffcl** (1.00×, 4.55 ms) |
| dendrogram k=5 | 1.00 (4.96 ms) | — | 1.66 | — | 1.64 | — | — | 1.56 | — | **ffcl** (1.00×, 4.96 ms) |
| dendrogram k=10 | 1.00 (4.41 ms) | — | 2.07 | — | 2.20 | — | — | 1.80 | — | **ffcl** (1.00×, 4.41 ms) |
| condensed k=2 | 1.00 (4.62 ms) | — | — | — | — | — | — | 1.99 | — | **ffcl** (1.00×, 4.62 ms) |
| condensed k=5 | 1.00 (4.81 ms) | — | — | — | — | — | — | 1.68 | — | **ffcl** (1.00×, 4.81 ms) |
| condensed k=10 | 1.00 (4.48 ms) | — | — | — | — | — | — | 1.90 | — | **ffcl** (1.00×, 4.48 ms) |
| hdbscan k=2 ‡ | 1.00 (4.66 ms) | — | — | — | — | — | — | 2.06 † | — | — |
| hdbscan k=5 ‡ | 1.00 (4.86 ms) | — | — | — | — | — | — | 1.66 † | — | — |
| hdbscan k=10 ‡ | 1.00 (4.65 ms) | — | — | — | — | — | — | 1.76 † | — | — |
| kmeans | 1.00 (0.879447 ms) | — | — | — | — | — | — | 2.87 | — | **ffcl** (1.00×, 0.879447 ms) |

## 3-D

### 10000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.660008 ms) | 0.80 | 0.72 | — | — | — | — | — | — | **arborx** (0.72×, 0.472886 ms) |
| knn | 1.00 (0.363389 ms) | 1.07 | 1.93 | — | — | — | — | — | — | **ffcl** (1.00×, 0.363389 ms) |
| radius | 1.00 (0.394550 ms) | 1.11 | 3.12 | — | — | — | — | — | — | **ffcl** (1.00×, 0.394550 ms) |
| dbscan | 1.00 (3.23 ms) | — | 2.97 | 2.84 | — | — | — | 1.86 | 1.60 | **ffcl** (1.00×, 3.23 ms) |
| mst k=2 | 1.00 (20.3 ms) | — | 2.23 | — | 1.29 | — | — | 1.72 | — | **ffcl** (1.00×, 20.3 ms) |
| mst k=5 | 1.00 (19.9 ms) | — | 2.35 | — | 1.98 | — | — | 1.20 | — | **ffcl** (1.00×, 19.9 ms) |
| mst k=10 | 1.00 (17.9 ms) | — | 3.35 | — | 3.14 | — | — | 1.51 | — | **ffcl** (1.00×, 17.9 ms) |
| dendrogram k=2 | 1.00 (19.5 ms) | — | 2.45 | — | 1.44 | — | — | 1.84 | — | **ffcl** (1.00×, 19.5 ms) |
| dendrogram k=5 | 1.00 (20.3 ms) | — | 2.45 | — | 2.03 | — | — | 1.17 | — | **ffcl** (1.00×, 20.3 ms) |
| dendrogram k=10 | 1.00 (19.2 ms) | — | 3.12 | — | 3.14 | — | — | 1.42 | — | **ffcl** (1.00×, 19.2 ms) |
| condensed k=2 | 1.00 (21.6 ms) | — | — | — | — | — | — | 1.60 | — | **ffcl** (1.00×, 21.6 ms) |
| condensed k=5 | 1.00 (20.3 ms) | — | — | — | — | — | — | 1.16 | — | **ffcl** (1.00×, 20.3 ms) |
| condensed k=10 | 1.00 (18.8 ms) | — | — | — | — | — | — | 1.48 | — | **ffcl** (1.00×, 18.8 ms) |
| hdbscan k=2 ‡ | 1.00 (19.8 ms) | — | — | — | — | — | — | 1.78 † | — | — |
| hdbscan k=5 ‡ | 1.00 (20.2 ms) | — | — | — | — | — | — | 1.21 † | — | — |
| hdbscan k=10 ‡ | 1.00 (18.8 ms) | — | — | — | — | — | — | 1.44 † | — | — |
| kmeans | 1.00 (3.76 ms) | — | — | — | — | 3.70 | 1.38 | 1.53 | — | **ffcl** (1.00×, 3.76 ms) |

### 10000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.648397 ms) | — | 0.70 | — | — | — | — | — | — | **arborx** (0.70×, 0.454366 ms) |
| knn | 1.00 (0.076155 ms) | — | 3.62 | — | — | — | — | — | — | **ffcl** (1.00×, 0.076155 ms) |
| radius | 1.00 (0.082515 ms) | — | 5.19 | — | — | — | — | — | — | **ffcl** (1.00×, 0.082515 ms) |
| dbscan | 1.00 (1.19 ms) | — | 3.52 | 2.21 | — | — | — | 1.62 | — | **ffcl** (1.00×, 1.19 ms) |
| mst k=2 | 1.00 (5.75 ms) | — | 2.04 | — | 1.90 | — | — | 1.98 | — | **ffcl** (1.00×, 5.75 ms) |
| mst k=5 | 1.00 (5.77 ms) | — | 2.07 | — | 2.68 | — | — | 1.55 | — | **ffcl** (1.00×, 5.77 ms) |
| mst k=10 | 1.00 (5.34 ms) | — | 2.61 | — | 3.38 | — | — | 1.82 | — | **ffcl** (1.00×, 5.34 ms) |
| dendrogram k=2 | 1.00 (6.26 ms) | — | 1.98 | — | 1.39 | — | — | 1.80 | — | **ffcl** (1.00×, 6.26 ms) |
| dendrogram k=5 | 1.00 (6.29 ms) | — | 1.99 | — | 2.03 | — | — | 1.42 | — | **ffcl** (1.00×, 6.29 ms) |
| dendrogram k=10 | 1.00 (5.69 ms) | — | 2.49 | — | 3.13 | — | — | 1.74 | — | **ffcl** (1.00×, 5.69 ms) |
| condensed k=2 | 1.00 (6.40 ms) | — | — | — | — | — | — | 1.80 | — | **ffcl** (1.00×, 6.40 ms) |
| condensed k=5 | 1.00 (6.46 ms) | — | — | — | — | — | — | 1.39 | — | **ffcl** (1.00×, 6.46 ms) |
| condensed k=10 | 1.00 (5.75 ms) | — | — | — | — | — | — | 1.78 | — | **ffcl** (1.00×, 5.75 ms) |
| hdbscan k=2 ‡ | 1.00 (6.45 ms) | — | — | — | — | — | — | 1.81 † | — | — |
| hdbscan k=5 ‡ | 1.00 (6.54 ms) | — | — | — | — | — | — | 1.40 † | — | — |
| hdbscan k=10 ‡ | 1.00 (5.87 ms) | — | — | — | — | — | — | 1.68 † | — | — |
| kmeans | 1.00 (1.18 ms) | — | — | — | — | — | — | 2.23 | — | **ffcl** (1.00×, 1.18 ms) |

## 4-D

### 10000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.675652 ms) | 0.89 | 0.56 | — | — | — | — | — | — | **arborx** (0.56×, 0.378624 ms) |
| knn | 1.00 (0.547619 ms) | 1.08 | 2.32 | — | — | — | — | — | — | **ffcl** (1.00×, 0.547619 ms) |
| radius | 1.00 (0.289512 ms) | 1.20 | 3.63 | — | — | — | — | — | — | **ffcl** (1.00×, 0.289512 ms) |
| dbscan | 1.00 (3.74 ms) | — | 2.34 | 2.75 | — | — | — | 4.28 | — | **ffcl** (1.00×, 3.74 ms) |
| mst k=2 | 1.00 (32.1 ms) | — | 2.69 | — | 1.53 | — | — | 1.21 | — | **ffcl** (1.00×, 32.1 ms) |
| mst k=5 | 1.00 (30.7 ms) | — | 3.05 | — | 2.29 | — | — | 0.85 | — | **clustering** (0.85×, 26.2 ms) |
| mst k=10 | 1.00 (28.3 ms) | — | 4.01 | — | 4.05 | — | — | 1.35 | — | **ffcl** (1.00×, 28.3 ms) |
| dendrogram k=2 | 1.00 (32.8 ms) | — | 2.94 | — | 1.53 | — | — | 1.22 | — | **ffcl** (1.00×, 32.8 ms) |
| dendrogram k=5 | 1.00 (31.3 ms) | — | 3.12 | — | 2.33 | — | — | 0.83 | — | **clustering** (0.83×, 26.1 ms) |
| dendrogram k=10 | 1.00 (28.8 ms) | — | 4.07 | — | 3.91 | — | — | 1.03 | — | **ffcl** (1.00×, 28.8 ms) |
| condensed k=2 | 1.00 (32.7 ms) | — | — | — | — | — | — | 1.20 | — | **ffcl** (1.00×, 32.7 ms) |
| condensed k=5 | 1.00 (31.4 ms) | — | — | — | — | — | — | 0.84 | — | **clustering** (0.84×, 26.3 ms) |
| condensed k=10 | 1.00 (29.4 ms) | — | — | — | — | — | — | 1.06 | — | **ffcl** (1.00×, 29.4 ms) |
| hdbscan k=2 ‡ | 1.00 (33.1 ms) | — | — | — | — | — | — | 1.21 † | — | — |
| hdbscan k=5 ‡ | 1.00 (31.3 ms) | — | — | — | — | — | — | 0.86 † | — | — |
| hdbscan k=10 ‡ | 1.00 (28.8 ms) | — | — | — | — | — | — | 1.06 † | — | — |
| kmeans | 1.00 (3.98 ms) | — | — | — | — | 3.61 | 1.37 | 2.92 | — | **ffcl** (1.00×, 3.98 ms) |

### 10000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.670531 ms) | — | 0.60 | — | — | — | — | — | — | **arborx** (0.60×, 0.404097 ms) |
| knn | 1.00 (0.121873 ms) | — | 2.91 | — | — | — | — | — | — | **ffcl** (1.00×, 0.121873 ms) |
| radius | 1.00 (0.060758 ms) | — | 5.38 | — | — | — | — | — | — | **ffcl** (1.00×, 0.060758 ms) |
| dbscan | 1.00 (2.24 ms) | — | 1.69 | 0.94 | — | — | — | 1.70 | — | **pdbscan** (0.94×, 2.11 ms) |
| mst k=2 | 1.00 (8.80 ms) | — | 2.31 | — | 1.70 | — | — | 1.49 | — | **ffcl** (1.00×, 8.80 ms) |
| mst k=5 | 1.00 (8.64 ms) | — | 2.44 | — | 2.43 | — | — | 1.16 | — | **ffcl** (1.00×, 8.64 ms) |
| mst k=10 | 1.00 (7.84 ms) | — | 3.17 | — | 4.07 | — | — | 1.31 | — | **ffcl** (1.00×, 7.84 ms) |
| dendrogram k=2 | 1.00 (12.1 ms) | — | 1.76 | — | 1.26 | — | — | 1.09 | — | **ffcl** (1.00×, 12.1 ms) |
| dendrogram k=5 | 1.00 (10.6 ms) | — | 2.04 | — | 1.88 | — | — | 0.97 | — | **clustering** (0.97×, 10.3 ms) |
| dendrogram k=10 | 1.00 (8.78 ms) | — | 2.86 | — | 3.40 | — | — | 1.23 | — | **ffcl** (1.00×, 8.78 ms) |
| condensed k=2 | 1.00 (10.3 ms) | — | — | — | — | — | — | 1.21 | — | **ffcl** (1.00×, 10.3 ms) |
| condensed k=5 | 1.00 (9.38 ms) | — | — | — | — | — | — | 1.07 | — | **ffcl** (1.00×, 9.38 ms) |
| condensed k=10 | 1.00 (8.47 ms) | — | — | — | — | — | — | 1.27 | — | **ffcl** (1.00×, 8.47 ms) |
| hdbscan k=2 ‡ | 1.00 (10.6 ms) | — | — | — | — | — | — | 1.29 † | — | — |
| hdbscan k=5 ‡ | 1.00 (9.39 ms) | — | — | — | — | — | — | 1.06 † | — | — |
| hdbscan k=10 ‡ | 1.00 (8.64 ms) | — | — | — | — | — | — | 1.22 † | — | — |
| kmeans | 1.00 (1.71 ms) | — | — | — | — | — | — | 2.57 | — | **ffcl** (1.00×, 1.71 ms) |

## 10-D

### 10000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.802311 ms) | 1.24 | 0.86 | — | — | — | — | — | — | **arborx** (0.86×, 0.688499 ms) |
| knn | 1.00 (6.26 ms) | 1.06 | 3.18 | — | — | — | — | — | — | **ffcl** (1.00×, 6.26 ms) |
| radius | 1.00 (0.414340 ms) | 0.99 | 3.46 | — | — | — | — | — | — | **pico** (0.99×, 0.409582 ms) |
| dbscan | 1.00 (5.02 ms) | — | — | 2.66 | — | — | — | 8.20 | — | **ffcl** (1.00×, 5.02 ms) |
| mst k=2 | 1.00 (283 ms) | — | 3.92 | — | 6.63 | — | — | 0.78 | — | **clustering** (0.78×, 222 ms) |
| mst k=5 | 1.00 (232 ms) | — | 5.05 | — | — | — | — | 0.63 | — | **clustering** (0.63×, 146 ms) |
| mst k=10 | 1.00 (199 ms) | — | 6.00 | — | — | — | — | 0.84 | — | **clustering** (0.84×, 167 ms) |
| dendrogram k=2 | 1.00 (283 ms) | — | 3.88 | — | 6.66 | — | — | 0.80 | — | **clustering** (0.80×, 226 ms) |
| dendrogram k=5 | 1.00 (232 ms) | — | 5.02 | — | — | — | — | 0.62 | — | **clustering** (0.62×, 145 ms) |
| dendrogram k=10 | 1.00 (207 ms) | — | 6.08 | — | — | — | — | 0.77 | — | **clustering** (0.77×, 159 ms) |
| condensed k=2 | 1.00 (299 ms) | — | — | — | — | — | — | 0.75 | — | **clustering** (0.75×, 223 ms) |
| condensed k=5 | 1.00 (235 ms) | — | — | — | — | — | — | 0.62 | — | **clustering** (0.62×, 145 ms) |
| condensed k=10 | 1.00 (203 ms) | — | — | — | — | — | — | 0.78 | — | **clustering** (0.78×, 159 ms) |
| hdbscan k=2 ‡ | 1.00 (284 ms) | — | — | — | — | — | — | 0.78 † | — | — |
| hdbscan k=5 ‡ | 1.00 (237 ms) | — | — | — | — | — | — | 0.60 † | — | — |
| hdbscan k=10 ‡ | 1.00 (202 ms) | — | — | — | — | — | — | 0.79 † | — | — |
| kmeans | 1.00 (10.3 ms) | — | — | — | — | 2.33 | 0.82 | 0.65 | — | **clustering** (0.65×, 6.67 ms) |

### 10000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.810928 ms) | — | 0.76 | — | — | — | — | — | — | **arborx** (0.76×, 0.614652 ms) |
| knn | 1.00 (1.30 ms) | — | 3.39 | — | — | — | — | — | — | **ffcl** (1.00×, 1.30 ms) |
| radius | 1.00 (0.091838 ms) | — | 6.40 | — | — | — | — | — | — | **ffcl** (1.00×, 0.091838 ms) |
| dbscan | 1.00 (3.17 ms) | — | — | 1.08 | — | — | — | 3.21 | — | **ffcl** (1.00×, 3.17 ms) |
| mst k=2 | 1.00 (77.9 ms) | — | 2.86 | — | 5.61 | — | — | 0.77 | — | **clustering** (0.77×, 59.8 ms) |
| mst k=5 | 1.00 (59.3 ms) | — | 4.02 | — | — | — | — | 0.60 | — | **clustering** (0.60×, 35.5 ms) |
| mst k=10 | 1.00 (48.6 ms) | — | 5.00 | — | — | — | — | 0.79 | — | **clustering** (0.79×, 38.3 ms) |
| dendrogram k=2 | 1.00 (72.2 ms) | — | 3.02 | — | 6.17 | — | — | 0.85 | — | **clustering** (0.85×, 61.3 ms) |
| dendrogram k=5 | 1.00 (58.0 ms) | — | 4.04 | — | — | — | — | 0.61 | — | **clustering** (0.61×, 35.6 ms) |
| dendrogram k=10 | 1.00 (49.6 ms) | — | 4.90 | — | — | — | — | 0.79 | — | **clustering** (0.79×, 39.1 ms) |
| condensed k=2 | 1.00 (72.1 ms) | — | — | — | — | — | — | 0.86 | — | **clustering** (0.86×, 61.8 ms) |
| condensed k=5 | 1.00 (57.9 ms) | — | — | — | — | — | — | 0.62 | — | **clustering** (0.62×, 35.9 ms) |
| condensed k=10 | 1.00 (49.0 ms) | — | — | — | — | — | — | 0.79 | — | **clustering** (0.79×, 38.5 ms) |
| hdbscan k=2 ‡ | 1.00 (71.4 ms) | — | — | — | — | — | — | 0.87 † | — | — |
| hdbscan k=5 ‡ | 1.00 (59.5 ms) | — | — | — | — | — | — | 0.60 † | — | — |
| hdbscan k=10 ‡ | 1.00 (49.4 ms) | — | — | — | — | — | — | 0.78 † | — | — |
| kmeans | 1.00 (3.28 ms) | — | — | — | — | — | — | 0.97 | — | **clustering** (0.97×, 3.19 ms) |

## KMeans: what each side actually runs

The `kmeans` rows are the one place the two sides do not run the same workload, so the ratios are indicative rather than like-for-like. All three use 8 centroids and minimise the same Lloyd objective, but:

| | initial centroids | iteration cap | convergence test | precision |
|---|---|---|---|---|
| FFCL | k-means++, `n_init` = 1 | `max_iter` = 100 | centroids unchanged (tolerance 0) | float |
| sklearn | k-means++, `n_init` = 1 | `max_iter` = 100 | centroid shift ≤ `tol` = 1e-4 | double |
| mlpack | random sampled points (`SampleInitialization`, the `mlpack::KMeans<>` default — **not** k-means++) | `max_iterations` = 1000 | centroid shift norm ≤ 1e-5 | double |
| clustering | greedy k-means++, `n_init` = 1, seed 42 | `max_iter` = 100 | centroid shift ≤ `tol` = 1e-4 (relative to mean column variance) | float |

FFCL and sklearn therefore agree on the starting centroids and the cap, and differ only in the stopping rule (exact equality against 1e-4) and in precision. mlpack starts from a different set of centroids and is capped ten times higher, so its ratio measures a different search rather than a faster implementation of the same one. `clustering` pins the greedy k-means++ seeder (its AutoSeeder would switch to AFK-MC2 above its shape thresholds) and so agrees with FFCL and sklearn on the starting centroids and the cap, differing only in the tolerance. FFCL also runs Hamerly's accelerated iteration where the references run plain Lloyd; that changes the cost per iteration, not the result. The adapters were left at each library's own defaults rather than retuned, and the cells were not re-run for this note.

## Capped rows, 5 000 samples

The single-tree MST is quadratic in the sample count and KMedoids builds a full distance matrix, so both are measured at 5 000 samples only. The single-tree MST is at k = 2. Neither has a reference in this pass, so both rows are FFCL-only (‡).

### 1 thread

| dim | workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | mst_single k=2 ‡ | 1.00 (26.2 ms) | — | — | — | — | — | — | — | — | — |
| 1 | kmedoids ‡ | 1.00 (93.8 ms) | — | — | — | — | — | — | — | — | — |
| 2 | mst_single k=2 ‡ | 1.00 (17.0 ms) | — | — | — | — | — | — | — | — | — |
| 2 | kmedoids ‡ | 1.00 (122 ms) | — | — | — | — | — | — | — | — | — |
| 3 | mst_single k=2 ‡ | 1.00 (27.3 ms) | — | — | — | — | — | — | — | — | — |
| 3 | kmedoids ‡ | 1.00 (132 ms) | — | — | — | — | — | — | — | — | — |
| 4 | mst_single k=2 ‡ | 1.00 (46.4 ms) | — | — | — | — | — | — | — | — | — |
| 4 | kmedoids ‡ | 1.00 (122 ms) | — | — | — | — | — | — | — | — | — |
| 10 | mst_single k=2 ‡ | 1.00 (154 ms) | — | — | — | — | — | — | — | — | — |
| 10 | kmedoids ‡ | 1.00 (114 ms) | — | — | — | — | — | — | — | — | — |

### 6 threads

| dim | workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | mst_single k=2 ‡ | 1.00 (29.4 ms) | — | — | — | — | — | — | — | — | — |
| 1 | kmedoids ‡ | 1.00 (42.0 ms) | — | — | — | — | — | — | — | — | — |
| 2 | mst_single k=2 ‡ | 1.00 (17.2 ms) | — | — | — | — | — | — | — | — | — |
| 2 | kmedoids ‡ | 1.00 (35.8 ms) | — | — | — | — | — | — | — | — | — |
| 3 | mst_single k=2 ‡ | 1.00 (28.2 ms) | — | — | — | — | — | — | — | — | — |
| 3 | kmedoids ‡ | 1.00 (36.9 ms) | — | — | — | — | — | — | — | — | — |
| 4 | mst_single k=2 ‡ | 1.00 (45.8 ms) | — | — | — | — | — | — | — | — | — |
| 4 | kmedoids ‡ | 1.00 (34.4 ms) | — | — | — | — | — | — | — | — | — |
| 10 | mst_single k=2 ‡ | 1.00 (156 ms) | — | — | — | — | — | — | — | — | — |
| 10 | kmedoids ‡ | 1.00 (31.7 ms) | — | — | — | — | — | — | — | — | — |

## Findings

FFCL is fastest in **103 of 140** comparable cells, median rank **1**, median **1.09×** off the best measured library.

The other **50** rows (‡) have no complete reference cell, so FFCL is the only entrant and the winner column is a dash rather than `ffcl`. They are excluded from the ranks below, which compare measured libraries only.

| workload | FFCL median rank | fastest measured reference |
|---|---|---|
| build | 2 | arborx (10/10) |
| knn | 1 | pico (5/10) |
| radius | 1 | pico (5/10) |
| dbscan | 1 | pdbscan (5/10) |
| mst | 1 | clustering (22/30) |
| dendrogram | 1 | clustering (23/30) |
| condensed | 1 | clustering (30/30) |
| kmeans | 1 | clustering (6/10) |

### By workload

| workload | against | mean ratio (library ÷ FFCL) | cells |
|---|---|---|---|
| build | pico | 0.86× | 5 |
| build | arborx | 0.62× | 10 |
| knn | pico | 1.08× | 5 |
| knn | arborx | 2.64× | 10 |
| radius | pico | 0.91× | 5 |
| radius | arborx | 3.52× | 10 |
| dbscan | arborx | 4.21× | 8 |
| dbscan | pdbscan | 2.42× | 8 |
| dbscan | eleobert | 3.31× | 2 |
| dbscan | clustering | 5.04× | 10 |
| mst | arborx | 2.59× | 30 |
| mst | wangyiqiu | 2.36× | 20 |
| mst | clustering | 1.36× | 30 |
| dendrogram | arborx | 2.52× | 30 |
| dendrogram | wangyiqiu | 2.22× | 20 |
| dendrogram | clustering | 1.26× | 30 |
| condensed | clustering | 1.27× | 30 |
| kmeans | mlpack | 3.59× | 5 |
| kmeans | sklearn | 1.31× | 5 |
| kmeans | clustering | 2.13× | 10 |

A ratio below 1 means FFCL is faster than that library on those rows, above 1 slower — the same direction as the tables.

Cells where a measured reference is more than 1.5× faster than FFCL (ratio < 0.67):

| library | row | samples | features | threads | ratio |
|---|---|---|---|---|---|
| arborx | build | 10000 | 1 | 1 | 0.45 |
| pico | radius | 10000 | 1 | 1 | 0.46 |
| arborx | build | 10000 | 1 | 6 | 0.49 |
| arborx | build | 10000 | 4 | 1 | 0.56 |
| arborx | build | 10000 | 2 | 6 | 0.56 |
| arborx | build | 10000 | 2 | 1 | 0.60 |
| clustering | mst k=5 | 10000 | 10 | 6 | 0.60 |
| arborx | build | 10000 | 4 | 6 | 0.60 |
| clustering | dendrogram k=5 | 10000 | 10 | 6 | 0.61 |
| clustering | condensed k=5 | 10000 | 10 | 1 | 0.62 |
| clustering | condensed k=5 | 10000 | 10 | 6 | 0.62 |
| clustering | dendrogram k=5 | 10000 | 10 | 1 | 0.62 |
| clustering | mst k=5 | 10000 | 10 | 1 | 0.63 |
| clustering | kmeans | 10000 | 10 | 1 | 0.65 |

## What this replaced

The two former reports, `ffcl-benchmark-report.md` (the scaling matrix) and `ffcl-nine-steps-report.md` (the before/after of the nine upstream-gap changes), were folded into this one document and deleted. The scaling matrix is the tables above; the nine-steps before/after numbers belonged to a different branch and are not reproducible from this checkout, so they are not carried over as a table.
The old runners and aggregators (`run_references.sh`, `run_ffcl_dbscan4.sh`, `run_wangyiqiu_matrix.sh`, `run_matrix.sh`, `aggregate_references.py`, `aggregate_wangyiqiu_matrix.py`, `CompareHDBSCAN.py` and the `BoruvkasRunner` driver) were removed: they each re-ran a whole matrix and merged ad-hoc files, which the per-cell CLI and the cell store replace. One cell is now one command and one file.

## Reproducing

```sh
# datasets
for d in 1 2 3 4 10; do
  FFCL_MAKE_MNIST=0 FFCL_N_SAMPLES=10000 FFCL_N_FEATURES=$d \
    FFCL_DATASETS_ROOT=benchmark/bin/datasets_n10000_${d}d \
    python3 benchmark/scripts/MakeClusteringDatasets.py
done
for d in 1 2 3 4 10; do
  FFCL_MAKE_MNIST=0 FFCL_N_SAMPLES=5000 FFCL_N_FEATURES=$d \
    FFCL_DATASETS_ROOT=benchmark/bin/datasets_n5000_${d}d \
    python3 benchmark/scripts/MakeClusteringDatasets.py
done

# FFCL cells
cmake -B benchmark/build -DMODE=benchmark -DTHREADS_ENABLED=true . && cmake --build benchmark/build -j
./benchmark/scripts/run_cells.sh benchmark/build

# reference cells
cmake -B benchmark_references/build benchmark_references && cmake --build benchmark_references/build -j
./benchmark_references/scripts/run_cells.sh benchmark_references/build

python3 benchmark_references/scripts/make_tables.py   # -> benchmark_references/README.md
```

The Python rows need numpy, scipy, scikit-learn, hdbscan and scikit-learn-extra. The runner uses `benchmark_references/.venv/bin/python` when it exists, else `FFCL_PYTHON`.

### Recomputing one cell

Every cell is independent and its file name is its key. Copy a key from a table and run it alone; only that cell file is overwritten, then the table is rebuilt from all of them. This is also how the libraries left out of this pass are measured.

```sh
# FFCL
OMP_NUM_THREADS=1 OMP_PROC_BIND=true OMP_PLACES=cores \
  taskset -c 0 ./benchmark/build/ffcl_benchmark cell ffcl__hdbscan__k2__d2__n10000__t1__leaf33

# a C++ reference
OMP_NUM_THREADS=1 taskset -c 0 ./benchmark_references/build/refbench_nanoflann \
  --cell nanoflann__knn__k0__d2__n10000__t1__leaf40

# a Python reference
benchmark_references/.venv/bin/python benchmark_references/scripts/benchmark_reference.py \
  --cell hdbscan__hdbscan__k2__d2__n10000__t1__leaf40

python3 benchmark_references/scripts/make_tables.py
```

The key is `<library>__<algorithm>__k<k>__d<dim>__n<samples>__t<threads>__leaf<leaf>`.

## Cells that are empty on purpose

A dash means the library cannot produce that cell, or was deliberately not measured there. The reason is recorded here rather than in the cell.

| library | empty cells | reason |
|---|---|---|
| wangyiqiu | 1-D; 10-D at k = 5 and k = 10 | instantiates `hdbscan<dim>()` for dim 2 to 20; its WSPD collapses at 10 features, so only k = 2 is measured there |
| pdbscan | 1-D | the grid needs two features |
| arborx | dbscan at 10-D | the DBSCAN backend is grid based and refuses more than a handful of dimensions |
| arborx | hdbscan (every cell) | stops at the dendrogram, no flat labels |
| wangyiqiu | hdbscan (every cell) | stops at the dendrogram, no flat labels |
| eleobert | 1-D, 4-D, 10-D | `point2`/`point3` point types, 2-D and 3-D only |
| eleobert | 6 threads | sequential, no thread knob |
| pico | 6 threads | single-threaded by construction |
| mlpack | 6 threads | single-threaded by construction |
| sklearn | 6 threads | single-threaded by construction |
| clustering | none | covers every measured dimension and stage, at one and six threads |

## Caveats

- **mlpack's MST is a plain Euclidean MST**, not a mutual-reachability one, so its row is marked †.
- **ArborX's HDBSCAN stops at the dendrogram** (no flat-cluster extraction) and **wangyiqiu's stops at the dendrogram** (no condensed tree, no labels). Neither computes HDBSCAN, so their `hdbscan` cells are dashes rather than daggers: a ratio there would claim a result they never produced. They are compared in the `dendrogram` and `condensed` rows instead, which all complete.
- **`clustering`'s HDBSCAN has no `allow_single_cluster` switch.** FFCL (like the Python `hdbscan` package) can return the root as one cluster; `clustering`'s EOM pass never selects the root, so on uniform data it splits into many small clusters where FFCL returns one. Its `hdbscan` row is therefore marked † and excluded from the winner; the cluster counts agree on the structured datasets. The `condensed` row has no extraction step and is a full comparison.
- **`eleobert` is sequential and 2-D/3-D only.** It has no thread knob and its point types are `point2`/`point3`, so it appears in the one-thread tables at 2-D and 3-D only.
- **Precision.** FFCL's benchmark, the Python references and `clustering` all run in `float`; ArborX is `float` by construction (`ArborX::Point<D>` and its hardcoded `float` core distances). The C++ adapters convert the double dataset files once, outside the timed region. `eleobert` is `float` only. The tree rows therefore compare like with like.
- **One executable per library**, because linking mlpack/armadillo next to nanoflann slowed the nanoflann 4-D kNN loop by 26%, and pdbscan and wangyiqiu vendor clashing parlay schedulers.
- **Upstream ARM64 / macOS portability patches required to measure three references.** FFCL, `pico_tree`, `eleobert`, `ArborX` (Kokkos 5.3.0 with `ARM_NEON` + `Kokkos::OpenMP`), `pdbscan`, `mlpack` (Armadillo 15.8.0 + Apple Accelerate) and `sklearn` ran unmodified on Apple M3 Pro. Three competing libraries needed minimal local correctness fixes (no algorithmic changes) to build or avoid crashing on arm64/macOS: (1) `Lallapallooza/clustering@6a7ca58` failed to compile without `CLUSTERING_USE_AVX2` (missing `#ifdef CLUSTERING_USE_AVX2` guards in `afkmc2_seeder.h` and `pairwise_argmin_outer.h`) and hit an ASan-confirmed heap-buffer-overflow on non-AVX2 small-`d` KMeans (`needsChunk` in `lloyd_fused_gemm.h`); (2) `Lallapallooza/citor` crashed at process exit on macOS libc++ (`mutex lock failed`) due to static destruction order of `FutexFallbackState` in `futex_park.h`; (3) `wangyiqiu/hdbscan@e120dcf` crashed (`SIGBUS`) / deadlocked on 6-thread ARM64 due to `memory_order_relaxed` on its vendored 2020 `parlay/scheduler.h` deque and `work_stealing_job.h` barrier (already fixed to `acquire`/`release` in the author's newer `pdbscan`).

