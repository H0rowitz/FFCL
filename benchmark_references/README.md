# FFCL against the reference libraries

These tables compare FFCL against eight reference libraries at 10 000 samples across five feature counts, at 1 and 6 threads, on Linux x86 64 (Intel Core i5 9600KF).

The matching Apple M3 Pro (macOS arm64) 313 cell reference run is in [`benchmark_references/apple_m3_pro_macos.md`](apple_m3_pro_macos.md) (snapshot: [`snapshots/apple-m3-pro-macos-arm64.json`](snapshots/apple-m3-pro-macos-arm64.json)), and the 3D LiDAR and 250k scaling suite on Apple M3 Pro is in [`benchmark_references/apple_m3_pro_robotics_scale.md`](apple_m3_pro_robotics_scale.md).

| platform | FFCL wins | median rank | off best | 3D wins | `dbscan` vs `clustering` | `mst` vs `arborx` | `kmeans` vs `clustering` | `knn` vs `pico` |
|---|---|---|---|---|---|---|---|---|
| Intel Core i5 9600KF (Linux x86 64) | 67 / 140 (47.9%) | 2 | 1.33× | 18 / 28 | 2.22× | 1.16× | 1.00× | 0.87× |
| [Apple M3 Pro (macOS arm64)](apple_m3_pro_macos.md) | **103 / 140 (73.6%)** | **1** | **1.09×** | **26 / 28** | **5.04×** | **2.59×** | **2.13×** | **1.08×** |

![FFCL versus eight reference libraries across x86 64 and ARM64](../docs/figures/fig_03_reference_head_to_head.svg)

## Setup and protocol

| item | setting |
|---|---|
| CPU | Intel(R) Core(TM) i5 9600KF CPU @ 3.70GHz, 6 physical cores, 6 hardware threads (no SMT), governor `performance` |
| compiler | c++ (Ubuntu `11.4.0-1ubuntu1~22.04.3`) 11.4.0 for FFCL; reference adapters at `-O3 -march=native` |
| ratio convention | `library time ÷ FFCL time`: `< 1` means the reference is faster, `> 1` means FFCL is faster, FFCL is `1.00`, and `winner_ms = winner_ratio × ffcl_ms` |
| timing | 3 tries per dataset; each cell is the geometric mean in ms over the 7 per dataset means; multi threaded cells take the best of 3 full runs ranked by median |
| datasets | 7 generated sets of 10 000 samples at 1, 2, 3, 4, and 10 features; `kmedoids` and `mst_single` are capped at 5 000 samples |
| leaf size | FFCL uses `max(16, sqrt(n)/3)` (33 at 10 000 samples); reference adapters use 40; `mlpack` DBSCAN stays at 20; `clustering` HDBSCAN MST backends hardcode 64 (Boruvka) and 16 (Prim); `eleobert` hardcodes 10 |
| threads | 1 and 6, pinned with `taskset` to one hardware thread per physical core (`OMP_NUM_THREADS` / `PARLAY_NUM_THREADS`, `OMP_PROC_BIND=true OMP_PLACES=cores`); `pico_tree`, `mlpack`, and Python libraries run on 1 thread only |
| cumulative scope | every row times raw input through final output (including index build, core distances, and MST), except query only `knn` and `radius` |
| workload parameters | `knn`: 1 000 queries at `k = 2`; `radius`: 1 000 queries at `0.5`; DBSCAN: radius `0.5` and `min_pts = 5` (FFCL `min_samples = 4`); HDBSCAN: `min_cluster_size = 20`; KMeans: 8 centroids; KMedoids: 8 medoids (FasterPAM); `k` is mutual reachability `k` for MST, dendrogram, condensed, and HDBSCAN |

A dagger (`†`) marks a partial row where a library completes the stage under a documented difference, such as `mlpack` computing an ordinary Euclidean MST without core distance scaling or `clustering` omitting an `allow_single_cluster` switch; partial cells appear in the tables and stay excluded from the winner column. A double dagger (`‡`) marks rows with no complete reference cell (`mst_single`, `kmedoids`, and `hdbscan`), leaving a dot (`·`) in the winner column. ArborX and `wangyiqiu` stop at the dendrogram without producing a condensed tree or flat labels, so their `hdbscan` cells stay empty (`·`) and direct comparisons appear in the `dendrogram` and `condensed` rows.

The measured references pair FFCL with `pico_tree` and ArborX (`build`, `knn`, `radius`), ArborX, `pdbscan`, and `eleobert` (`dbscan`), ArborX and `wangyiqiu` (`mst`, `dendrogram`), `mlpack` and `sklearn` (`kmeans`), plus `clustering` (Lallapallooza) across DBSCAN, all HDBSCAN stages, and KMeans. `nanoflann`, FLANN, `scipy`, Python `hdbscan`, and `sklearn_extra` still compile and can be measured one cell at a time with the CLI below. The `wangyiqiu` column is the parallel HDBSCAN implementation of Wang, Yu, Gu, and Shun (*Fast Parallel Algorithms for Euclidean Minimum Spanning Tree and Hierarchical Spatial Clustering*, [github.com/wangyiqiu/hdbscan](https://github.com/wangyiqiu/hdbscan)). Raw cell files under `benchmark_references/bin/results/cells/` and `benchmark/bin/results/cells/` stay gitignored, and any single cell can be recomputed independently.

## 1D

### 10 000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.621801 ms) | 0.70 | 0.88 | · | · | · | · | · | · | **pico** (0.70×, 0.433706 ms) |
| knn | 1.00 (0.275684 ms) | 0.84 | 0.86 | · | · | · | · | · | · | **pico** (0.84×, 0.231557 ms) |
| radius | 1.00 (6.61 ms) | 0.48 | 1.15 | · | · | · | · | · | · | **pico** (0.48×, 3.15 ms) |
| dbscan | 1.00 (0.321172 ms) | · | 4.33 | · | · | · | · | 32.00 | · | **ffcl** (1.00×, 0.321172 ms) |
| mst k=2 | 1.00 (7.97 ms) | · | 1.26 | · | · | · | · | 2.65 | · | **ffcl** (1.00×, 7.97 ms) |
| mst k=5 | 1.00 (9.07 ms) | · | 1.12 | · | · | · | · | 2.15 | · | **ffcl** (1.00×, 9.07 ms) |
| mst k=10 | 1.00 (8.75 ms) | · | 1.38 | · | · | · | · | 2.26 | · | **ffcl** (1.00×, 8.75 ms) |
| dendrogram k=2 | 1.00 (8.63 ms) | · | 1.23 | · | · | · | · | 2.38 | · | **ffcl** (1.00×, 8.63 ms) |
| dendrogram k=5 | 1.00 (9.74 ms) | · | 1.11 | · | · | · | · | 1.94 | · | **ffcl** (1.00×, 9.74 ms) |
| dendrogram k=10 | 1.00 (9.31 ms) | · | 1.37 | · | · | · | · | 2.03 | · | **ffcl** (1.00×, 9.31 ms) |
| condensed k=2 | 1.00 (8.69 ms) | · | · | · | · | · | · | 2.48 | · | **ffcl** (1.00×, 8.69 ms) |
| condensed k=5 | 1.00 (9.74 ms) | · | · | · | · | · | · | 2.04 | · | **ffcl** (1.00×, 9.74 ms) |
| condensed k=10 | 1.00 (9.41 ms) | · | · | · | · | · | · | 2.15 | · | **ffcl** (1.00×, 9.41 ms) |
| hdbscan k=2 ‡ | 1.00 (8.79 ms) | · | · | · | · | · | · | 2.48 † | · | · |
| hdbscan k=5 ‡ | 1.00 (9.92 ms) | · | · | · | · | · | · | 2.03 † | · | · |
| hdbscan k=10 ‡ | 1.00 (9.46 ms) | · | · | · | · | · | · | 2.15 † | · | · |
| kmeans | 1.00 (2.62 ms) | · | · | · | · | 12.21 | 2.57 | 0.42 | · | **clustering** (0.42×, 1.11 ms) |

### 10 000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.612198 ms) | · | 0.46 | · | · | · | · | · | · | **arborx** (0.46×, 0.279948 ms) |
| knn | 1.00 (0.063957 ms) | · | 1.71 | · | · | · | · | · | · | **ffcl** (1.00×, 0.063957 ms) |
| radius | 1.00 (1.52 ms) | · | 1.21 | · | · | · | · | · | · | **ffcl** (1.00×, 1.52 ms) |
| dbscan | 1.00 (0.397841 ms) | · | 2.64 | · | · | · | · | 9.29 | · | **ffcl** (1.00×, 0.397841 ms) |
| mst k=2 | 1.00 (3.88 ms) | · | 0.65 | · | · | · | · | 2.20 | · | **arborx** (0.65×, 2.51 ms) |
| mst k=5 | 1.00 (4.21 ms) | · | 0.65 | · | · | · | · | 1.90 | · | **arborx** (0.65×, 2.72 ms) |
| mst k=10 | 1.00 (3.94 ms) | · | 0.75 | · | · | · | · | 2.07 | · | **arborx** (0.75×, 2.97 ms) |
| dendrogram k=2 | 1.00 (4.53 ms) | · | 0.72 | · | · | · | · | 1.80 | · | **arborx** (0.72×, 3.24 ms) |
| dendrogram k=5 | 1.00 (4.55 ms) | · | 0.76 | · | · | · | · | 1.77 | · | **arborx** (0.76×, 3.48 ms) |
| dendrogram k=10 | 1.00 (4.41 ms) | · | 0.82 | · | · | · | · | 1.82 | · | **arborx** (0.82×, 3.63 ms) |
| condensed k=2 | 1.00 (4.62 ms) | · | · | · | · | · | · | 1.93 | · | **ffcl** (1.00×, 4.62 ms) |
| condensed k=5 | 1.00 (4.63 ms) | · | · | · | · | · | · | 1.90 | · | **ffcl** (1.00×, 4.63 ms) |
| condensed k=10 | 1.00 (4.43 ms) | · | · | · | · | · | · | 1.97 | · | **ffcl** (1.00×, 4.43 ms) |
| hdbscan k=2 ‡ | 1.00 (4.64 ms) | · | · | · | · | · | · | 1.98 † | · | · |
| hdbscan k=5 ‡ | 1.00 (4.74 ms) | · | · | · | · | · | · | 1.82 † | · | · |
| hdbscan k=10 ‡ | 1.00 (4.46 ms) | · | · | · | · | · | · | 1.95 † | · | · |
| kmeans | 1.00 (0.983659 ms) | · | · | · | · | · | · | 1.75 | · | **ffcl** (1.00×, 0.983659 ms) |

## 2D

### 10 000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.745475 ms) | 0.70 | 1.00 | · | · | · | · | · | · | **pico** (0.70×, 0.519738 ms) |
| knn | 1.00 (0.343097 ms) | 0.93 | 0.99 | · | · | · | · | · | · | **pico** (0.93×, 0.320582 ms) |
| radius | 1.00 (1.09 ms) | 0.78 | 1.62 | · | · | · | · | · | · | **pico** (0.78×, 0.842460 ms) |
| dbscan | 1.00 (1.79 ms) | · | 5.09 | 4.12 | · | · | · | 4.40 | 4.53 | **ffcl** (1.00×, 1.79 ms) |
| mst k=2 | 1.00 (16.0 ms) | · | 1.13 | · | 1.34 | · | · | 2.05 | · | **ffcl** (1.00×, 16.0 ms) |
| mst k=5 | 1.00 (16.6 ms) | · | 1.17 | · | 1.81 | · | · | 1.50 | · | **ffcl** (1.00×, 16.6 ms) |
| mst k=10 | 1.00 (15.1 ms) | · | 1.62 | · | 2.79 | · | · | 1.79 | · | **ffcl** (1.00×, 15.1 ms) |
| dendrogram k=2 | 1.00 (16.5 ms) | · | 1.13 | · | 1.33 | · | · | 1.96 | · | **ffcl** (1.00×, 16.5 ms) |
| dendrogram k=5 | 1.00 (17.2 ms) | · | 1.15 | · | 1.78 | · | · | 1.40 | · | **ffcl** (1.00×, 17.2 ms) |
| dendrogram k=10 | 1.00 (15.7 ms) | · | 1.58 | · | 2.72 | · | · | 1.65 | · | **ffcl** (1.00×, 15.7 ms) |
| condensed k=2 | 1.00 (16.2 ms) | · | · | · | · | · | · | 2.06 | · | **ffcl** (1.00×, 16.2 ms) |
| condensed k=5 | 1.00 (17.2 ms) | · | · | · | · | · | · | 1.48 | · | **ffcl** (1.00×, 17.2 ms) |
| condensed k=10 | 1.00 (15.8 ms) | · | · | · | · | · | · | 1.74 | · | **ffcl** (1.00×, 15.8 ms) |
| hdbscan k=2 ‡ | 1.00 (16.3 ms) | · | · | · | · | · | · | 2.07 † | · | · |
| hdbscan k=5 ‡ | 1.00 (17.3 ms) | · | · | · | · | · | · | 1.47 † | · | · |
| hdbscan k=10 ‡ | 1.00 (16.3 ms) | · | · | · | · | · | · | 1.69 † | · | · |
| kmeans | 1.00 (2.91 ms) | · | · | · | · | 9.81 | 3.00 | 0.50 | · | **clustering** (0.50×, 1.45 ms) |

### 10 000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.745642 ms) | · | 0.50 | · | · | · | · | · | · | **arborx** (0.50×, 0.371909 ms) |
| knn | 1.00 (0.072732 ms) | · | 1.72 | · | · | · | · | · | · | **ffcl** (1.00×, 0.072732 ms) |
| radius | 1.00 (0.212125 ms) | · | 2.30 | · | · | · | · | · | · | **ffcl** (1.00×, 0.212125 ms) |
| dbscan | 1.00 (1.01 ms) | · | 2.47 | 2.49 | · | · | · | 2.29 | · | **ffcl** (1.00×, 1.01 ms) |
| mst k=2 | 1.00 (5.41 ms) | · | 0.81 | · | 1.37 | · | · | 2.25 | · | **arborx** (0.81×, 4.36 ms) |
| mst k=5 | 1.00 (5.57 ms) | · | 0.78 | · | 1.85 | · | · | 1.74 | · | **arborx** (0.78×, 4.35 ms) |
| mst k=10 | 1.00 (5.44 ms) | · | 1.01 | · | 2.38 | · | · | 1.87 | · | **ffcl** (1.00×, 5.44 ms) |
| dendrogram k=2 | 1.00 (6.12 ms) | · | 0.82 | · | 1.24 | · | · | 2.01 | · | **arborx** (0.82×, 4.99 ms) |
| dendrogram k=5 | 1.00 (6.28 ms) | · | 0.77 | · | 1.69 | · | · | 1.53 | · | **arborx** (0.77×, 4.82 ms) |
| dendrogram k=10 | 1.00 (6.17 ms) | · | 0.92 | · | 2.18 | · | · | 1.64 | · | **arborx** (0.92×, 5.65 ms) |
| condensed k=2 | 1.00 (6.17 ms) | · | · | · | · | · | · | 2.07 | · | **ffcl** (1.00×, 6.17 ms) |
| condensed k=5 | 1.00 (6.40 ms) | · | · | · | · | · | · | 1.60 | · | **ffcl** (1.00×, 6.40 ms) |
| condensed k=10 | 1.00 (6.24 ms) | · | · | · | · | · | · | 1.72 | · | **ffcl** (1.00×, 6.24 ms) |
| hdbscan k=2 ‡ | 1.00 (6.34 ms) | · | · | · | · | · | · | 2.08 † | · | · |
| hdbscan k=5 ‡ | 1.00 (6.35 ms) | · | · | · | · | · | · | 1.67 † | · | · |
| hdbscan k=10 ‡ | 1.00 (6.16 ms) | · | · | · | · | · | · | 1.72 † | · | · |
| kmeans | 1.00 (0.824907 ms) | · | · | · | · | · | · | 2.17 | · | **ffcl** (1.00×, 0.824907 ms) |

## 3D

### 10 000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.807060 ms) | 0.75 | 0.99 | · | · | · | · | · | · | **pico** (0.75×, 0.607096 ms) |
| knn | 1.00 (0.482804 ms) | 0.98 | 1.17 | · | · | · | · | · | · | **pico** (0.98×, 0.471568 ms) |
| radius | 1.00 (0.715372 ms) | 0.80 | 2.09 | · | · | · | · | · | · | **pico** (0.80×, 0.575294 ms) |
| dbscan | 1.00 (5.08 ms) | · | 2.49 | 2.45 | · | · | · | 1.21 | 1.03 | **ffcl** (1.00×, 5.08 ms) |
| mst k=2 | 1.00 (28.2 ms) | · | 1.21 | · | 1.40 | · | · | 1.72 | · | **ffcl** (1.00×, 28.2 ms) |
| mst k=5 | 1.00 (28.8 ms) | · | 1.28 | · | 2.09 | · | · | 1.15 | · | **ffcl** (1.00×, 28.8 ms) |
| mst k=10 | 1.00 (26.0 ms) | · | 1.83 | · | 3.29 | · | · | 1.47 | · | **ffcl** (1.00×, 26.0 ms) |
| dendrogram k=2 | 1.00 (29.0 ms) | · | 1.19 | · | 1.37 | · | · | 1.67 | · | **ffcl** (1.00×, 29.0 ms) |
| dendrogram k=5 | 1.00 (29.3 ms) | · | 1.28 | · | 2.09 | · | · | 1.09 | · | **ffcl** (1.00×, 29.3 ms) |
| dendrogram k=10 | 1.00 (26.6 ms) | · | 1.81 | · | 3.24 | · | · | 1.35 | · | **ffcl** (1.00×, 26.6 ms) |
| condensed k=2 | 1.00 (29.7 ms) | · | · | · | · | · | · | 1.64 | · | **ffcl** (1.00×, 29.7 ms) |
| condensed k=5 | 1.00 (29.7 ms) | · | · | · | · | · | · | 1.13 | · | **ffcl** (1.00×, 29.7 ms) |
| condensed k=10 | 1.00 (26.6 ms) | · | · | · | · | · | · | 1.43 | · | **ffcl** (1.00×, 26.6 ms) |
| hdbscan k=2 ‡ | 1.00 (29.0 ms) | · | · | · | · | · | · | 1.70 † | · | · |
| hdbscan k=5 ‡ | 1.00 (29.7 ms) | · | · | · | · | · | · | 1.13 † | · | · |
| hdbscan k=10 ‡ | 1.00 (26.7 ms) | · | · | · | · | · | · | 1.44 † | · | · |
| kmeans | 1.00 (3.91 ms) | · | · | · | · | 9.32 | 2.47 | 0.48 | · | **clustering** (0.48×, 1.87 ms) |

### 10 000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.790140 ms) | · | 0.41 | · | · | · | · | · | · | **arborx** (0.41×, 0.326511 ms) |
| knn | 1.00 (0.129452 ms) | · | 1.30 | · | · | · | · | · | · | **ffcl** (1.00×, 0.129452 ms) |
| radius | 1.00 (0.129958 ms) | · | 2.95 | · | · | · | · | · | · | **ffcl** (1.00×, 0.129958 ms) |
| dbscan | 1.00 (2.94 ms) | · | 1.22 | 1.24 | · | · | · | 0.66 | · | **clustering** (0.66×, 1.94 ms) |
| mst k=2 | 1.00 (7.89 ms) | · | 0.97 | · | 1.57 | · | · | 1.83 | · | **arborx** (0.97×, 7.68 ms) |
| mst k=5 | 1.00 (7.95 ms) | · | 0.96 | · | 2.34 | · | · | 1.33 | · | **arborx** (0.96×, 7.61 ms) |
| mst k=10 | 1.00 (7.59 ms) | · | 1.32 | · | 3.26 | · | · | 1.61 | · | **ffcl** (1.00×, 7.59 ms) |
| dendrogram k=2 | 1.00 (8.98 ms) | · | 0.89 | · | 1.43 | · | · | 1.64 | · | **arborx** (0.89×, 7.95 ms) |
| dendrogram k=5 | 1.00 (8.59 ms) | · | 0.99 | · | 2.22 | · | · | 1.25 | · | **arborx** (0.99×, 8.52 ms) |
| dendrogram k=10 | 1.00 (9.12 ms) | · | 1.14 | · | 2.76 | · | · | 1.32 | · | **ffcl** (1.00×, 9.12 ms) |
| condensed k=2 | 1.00 (8.53 ms) | · | · | · | · | · | · | 1.78 | · | **ffcl** (1.00×, 8.53 ms) |
| condensed k=5 | 1.00 (8.59 ms) | · | · | · | · | · | · | 1.30 | · | **ffcl** (1.00×, 8.59 ms) |
| condensed k=10 | 1.00 (8.68 ms) | · | · | · | · | · | · | 1.47 | · | **ffcl** (1.00×, 8.68 ms) |
| hdbscan k=2 ‡ | 1.00 (8.64 ms) | · | · | · | · | · | · | 1.77 † | · | · |
| hdbscan k=5 ‡ | 1.00 (8.95 ms) | · | · | · | · | · | · | 1.29 † | · | · |
| hdbscan k=10 ‡ | 1.00 (8.23 ms) | · | · | · | · | · | · | 1.57 † | · | · |
| kmeans | 1.00 (1.14 ms) | · | · | · | · | · | · | 2.08 | · | **ffcl** (1.00×, 1.14 ms) |

## 4D

### 10 000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.849186 ms) | 0.74 | 0.97 | · | · | · | · | · | · | **pico** (0.74×, 0.630989 ms) |
| knn | 1.00 (0.784117 ms) | 0.90 | 1.22 | · | · | · | · | · | · | **pico** (0.90×, 0.707088 ms) |
| radius | 1.00 (0.600411 ms) | 0.72 | 1.92 | · | · | · | · | · | · | **pico** (0.72×, 0.431664 ms) |
| dbscan | 1.00 (6.77 ms) | · | 1.61 | 1.76 | · | · | · | 1.03 | · | **ffcl** (1.00×, 6.77 ms) |
| mst k=2 | 1.00 (57.6 ms) | · | 1.03 | · | 1.23 | · | · | 1.04 | · | **ffcl** (1.00×, 57.6 ms) |
| mst k=5 | 1.00 (55.1 ms) | · | 1.19 | · | 1.89 | · | · | 0.72 | · | **clustering** (0.72×, 39.8 ms) |
| mst k=10 | 1.00 (49.6 ms) | · | 1.67 | · | 3.32 | · | · | 0.92 | · | **clustering** (0.92×, 45.6 ms) |
| dendrogram k=2 | 1.00 (58.4 ms) | · | 1.03 | · | 1.23 | · | · | 0.96 | · | **clustering** (0.96×, 56.3 ms) |
| dendrogram k=5 | 1.00 (55.4 ms) | · | 1.20 | · | 1.89 | · | · | 0.67 | · | **clustering** (0.67×, 37.3 ms) |
| dendrogram k=10 | 1.00 (51.0 ms) | · | 1.64 | · | 3.23 | · | · | 0.84 | · | **clustering** (0.84×, 43.0 ms) |
| condensed k=2 | 1.00 (59.4 ms) | · | · | · | · | · | · | 1.02 | · | **ffcl** (1.00×, 59.4 ms) |
| condensed k=5 | 1.00 (56.7 ms) | · | · | · | · | · | · | 0.71 | · | **clustering** (0.71×, 40.4 ms) |
| condensed k=10 | 1.00 (51.1 ms) | · | · | · | · | · | · | 0.90 | · | **clustering** (0.90×, 46.1 ms) |
| hdbscan k=2 ‡ | 1.00 (59.2 ms) | · | · | · | · | · | · | 1.03 † | · | · |
| hdbscan k=5 ‡ | 1.00 (55.9 ms) | · | · | · | · | · | · | 0.72 † | · | · |
| hdbscan k=10 ‡ | 1.00 (49.8 ms) | · | · | · | · | · | · | 0.93 † | · | · |
| kmeans | 1.00 (5.45 ms) | · | · | · | · | 8.17 | 1.89 | 0.61 | · | **clustering** (0.61×, 3.34 ms) |

### 10 000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (0.826672 ms) | · | 0.40 | · | · | · | · | · | · | **arborx** (0.40×, 0.331561 ms) |
| knn | 1.00 (0.155591 ms) | · | 1.61 | · | · | · | · | · | · | **ffcl** (1.00×, 0.155591 ms) |
| radius | 1.00 (0.108417 ms) | · | 2.80 | · | · | · | · | · | · | **ffcl** (1.00×, 0.108417 ms) |
| dbscan | 1.00 (2.92 ms) | · | 1.07 | 1.17 | · | · | · | 0.67 | · | **clustering** (0.67×, 1.97 ms) |
| mst k=2 | 1.00 (13.8 ms) | · | 0.89 | · | 1.49 | · | · | 1.21 | · | **arborx** (0.89×, 12.3 ms) |
| mst k=5 | 1.00 (13.7 ms) | · | 0.98 | · | 2.14 | · | · | 0.88 | · | **clustering** (0.88×, 12.1 ms) |
| mst k=10 | 1.00 (12.5 ms) | · | 1.35 | · | 3.51 | · | · | 1.08 | · | **ffcl** (1.00×, 12.5 ms) |
| dendrogram k=2 | 1.00 (14.2 ms) | · | 0.90 | · | 1.46 | · | · | 1.13 | · | **arborx** (0.90×, 12.9 ms) |
| dendrogram k=5 | 1.00 (14.7 ms) | · | 0.95 | · | 2.00 | · | · | 0.80 | · | **clustering** (0.80×, 11.8 ms) |
| dendrogram k=10 | 1.00 (13.5 ms) | · | 1.32 | · | 3.28 | · | · | 0.97 | · | **clustering** (0.97×, 13.1 ms) |
| condensed k=2 | 1.00 (14.3 ms) | · | · | · | · | · | · | 1.21 | · | **ffcl** (1.00×, 14.3 ms) |
| condensed k=5 | 1.00 (14.7 ms) | · | · | · | · | · | · | 0.86 | · | **clustering** (0.86×, 12.6 ms) |
| condensed k=10 | 1.00 (13.4 ms) | · | · | · | · | · | · | 1.05 | · | **ffcl** (1.00×, 13.4 ms) |
| hdbscan k=2 ‡ | 1.00 (14.5 ms) | · | · | · | · | · | · | 1.24 † | · | · |
| hdbscan k=5 ‡ | 1.00 (14.7 ms) | · | · | · | · | · | · | 0.87 † | · | · |
| hdbscan k=10 ‡ | 1.00 (13.3 ms) | · | · | · | · | · | · | 1.07 † | · | · |
| kmeans | 1.00 (1.25 ms) | · | · | · | · | · | · | 2.08 | · | **ffcl** (1.00×, 1.25 ms) |

## 10D

### 10 000 samples, 1 thread

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (1.08 ms) | 0.97 | 1.12 | · | · | · | · | · | · | **pico** (0.97×, 1.04 ms) |
| knn | 1.00 (14.7 ms) | 0.72 | 1.04 | · | · | · | · | · | · | **pico** (0.72×, 10.7 ms) |
| radius | 1.00 (0.914931 ms) | 0.67 | 1.70 | · | · | · | · | · | · | **pico** (0.67×, 0.612900 ms) |
| dbscan | 1.00 (10.1 ms) | · | · | 1.81 | · | · | · | 1.71 | · | **ffcl** (1.00×, 10.1 ms) |
| mst k=2 | 1.00 (654 ms) | · | 1.32 | · | 4.04 | · | · | 0.33 | · | **clustering** (0.33×, 213 ms) |
| mst k=5 | 1.00 (580 ms) | · | 1.56 | · | · | · | · | 0.23 | · | **clustering** (0.23×, 134 ms) |
| mst k=10 | 1.00 (491 ms) | · | 1.99 | · | · | · | · | 0.31 | · | **clustering** (0.31×, 151 ms) |
| dendrogram k=2 | 1.00 (656 ms) | · | 1.32 | · | 4.06 | · | · | 0.32 | · | **clustering** (0.32×, 208 ms) |
| dendrogram k=5 | 1.00 (580 ms) | · | 1.59 | · | · | · | · | 0.22 | · | **clustering** (0.22×, 130 ms) |
| dendrogram k=10 | 1.00 (492 ms) | · | 1.99 | · | · | · | · | 0.30 | · | **clustering** (0.30×, 147 ms) |
| condensed k=2 | 1.00 (657 ms) | · | · | · | · | · | · | 0.32 | · | **clustering** (0.32×, 213 ms) |
| condensed k=5 | 1.00 (583 ms) | · | · | · | · | · | · | 0.23 | · | **clustering** (0.23×, 134 ms) |
| condensed k=10 | 1.00 (492 ms) | · | · | · | · | · | · | 0.31 | · | **clustering** (0.31×, 152 ms) |
| hdbscan k=2 ‡ | 1.00 (655 ms) | · | · | · | · | · | · | 0.33 † | · | · |
| hdbscan k=5 ‡ | 1.00 (581 ms) | · | · | · | · | · | · | 0.23 † | · | · |
| hdbscan k=10 ‡ | 1.00 (493 ms) | · | · | · | · | · | · | 0.31 † | · | · |
| kmeans | 1.00 (12.1 ms) | · | · | · | · | 6.66 | 1.29 | 0.65 | · | **clustering** (0.65×, 7.90 ms) |

### 10 000 samples, 6 threads

| workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 1.00 (1.08 ms) | · | 0.38 | · | · | · | · | · | · | **arborx** (0.38×, 0.406054 ms) |
| knn | 1.00 (2.69 ms) | · | 1.14 | · | · | · | · | · | · | **ffcl** (1.00×, 2.69 ms) |
| radius | 1.00 (0.162452 ms) | · | 2.27 | · | · | · | · | · | · | **ffcl** (1.00×, 0.162452 ms) |
| dbscan | 1.00 (4.18 ms) | · | · | 1.12 | · | · | · | 1.05 | · | **ffcl** (1.00×, 4.18 ms) |
| mst k=2 | 1.00 (141 ms) | · | 1.24 | · | 4.44 | · | · | 0.36 | · | **clustering** (0.36×, 50.7 ms) |
| mst k=5 | 1.00 (125 ms) | · | 1.44 | · | · | · | · | 0.24 | · | **clustering** (0.24×, 30.6 ms) |
| mst k=10 | 1.00 (105 ms) | · | 1.84 | · | · | · | · | 0.32 | · | **clustering** (0.32×, 33.0 ms) |
| dendrogram k=2 | 1.00 (142 ms) | · | 1.23 | · | 4.41 | · | · | 0.35 | · | **clustering** (0.35×, 49.8 ms) |
| dendrogram k=5 | 1.00 (126 ms) | · | 1.46 | · | · | · | · | 0.23 | · | **clustering** (0.23×, 29.5 ms) |
| dendrogram k=10 | 1.00 (105 ms) | · | 1.84 | · | · | · | · | 0.31 | · | **clustering** (0.31×, 32.6 ms) |
| condensed k=2 | 1.00 (144 ms) | · | · | · | · | · | · | 0.36 | · | **clustering** (0.36×, 51.6 ms) |
| condensed k=5 | 1.00 (126 ms) | · | · | · | · | · | · | 0.24 | · | **clustering** (0.24×, 30.7 ms) |
| condensed k=10 | 1.00 (106 ms) | · | · | · | · | · | · | 0.32 | · | **clustering** (0.32×, 33.7 ms) |
| hdbscan k=2 ‡ | 1.00 (142 ms) | · | · | · | · | · | · | 0.36 † | · | · |
| hdbscan k=5 ‡ | 1.00 (126 ms) | · | · | · | · | · | · | 0.24 † | · | · |
| hdbscan k=10 ‡ | 1.00 (105 ms) | · | · | · | · | · | · | 0.32 † | · | · |
| kmeans | 1.00 (2.73 ms) | · | · | · | · | · | · | 1.47 | · | **ffcl** (1.00×, 2.73 ms) |

## KMeans settings by library

The `kmeans` rows do not run identical stopping rules across libraries, so treat those ratios as indicative alongside the exact settings below. All four libraries fit 8 centroids under the Lloyd objective:

| library | initial centroids | iteration cap | convergence test | precision |
|---|---|---|---|---|
| FFCL | KMeans++, `n_init = 1` | `max_iter = 100` | centroids unchanged (tolerance 0) | float |
| sklearn | KMeans++, `n_init = 1` | `max_iter = 100` | centroid shift ≤ `tol = 1e-4` | double |
| mlpack | random sampled points (`SampleInitialization`, the `mlpack::KMeans<>` default, not KMeans++) | `max_iterations = 1000` | centroid shift norm ≤ `1e-5` | double |
| clustering | greedy KMeans++, `n_init = 1`, seed 42 | `max_iter = 100` | centroid shift ≤ `tol = 1e-4` (relative to mean column variance) | float |

FFCL and `sklearn` share the same initialization and iteration cap, differing in stopping rule (exact centroid equality versus `1e-4`) and floating point precision. `mlpack` starts from random samples with a 10× higher iteration cap, so its ratio reflects a different search path. `clustering` pins its greedy KMeans++ seeder (its `AutoSeeder` switches to AFK MC2 above internal shape thresholds), matching FFCL and `sklearn` on initialization and cap while stopping at `1e-4`. FFCL runs Hamerly's accelerated Lloyd step while the reference adapters run standard Lloyd iterations, cutting distance evaluations per step for the same objective. Each adapter kept its own defaults for these measurements.

## Capped rows, 5 000 samples

Single tree MST scales quadratically with sample count and KMedoids builds a full pairwise distance matrix, so both run at 5 000 samples only (`mst_single` at `k = 2`). Neither has a measured reference here, so both rows carry the `‡` marker.

### 1 thread

| dim | workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | mst_single k=2 ‡ | 1.00 (37.3 ms) | · | · | · | · | · | · | · | · | · |
| 1 | kmedoids ‡ | 1.00 (222 ms) | · | · | · | · | · | · | · | · | · |
| 2 | mst_single k=2 ‡ | 1.00 (18.9 ms) | · | · | · | · | · | · | · | · | · |
| 2 | kmedoids ‡ | 1.00 (209 ms) | · | · | · | · | · | · | · | · | · |
| 3 | mst_single k=2 ‡ | 1.00 (33.2 ms) | · | · | · | · | · | · | · | · | · |
| 3 | kmedoids ‡ | 1.00 (192 ms) | · | · | · | · | · | · | · | · | · |
| 4 | mst_single k=2 ‡ | 1.00 (60.8 ms) | · | · | · | · | · | · | · | · | · |
| 4 | kmedoids ‡ | 1.00 (177 ms) | · | · | · | · | · | · | · | · | · |
| 10 | mst_single k=2 ‡ | 1.00 (281 ms) | · | · | · | · | · | · | · | · | · |
| 10 | kmedoids ‡ | 1.00 (202 ms) | · | · | · | · | · | · | · | · | · |

### 6 threads

| dim | workload | ffcl | pico | arborx | pdbscan | wangyiqiu | mlpack | sklearn | clustering | eleobert | winner |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | mst_single k=2 ‡ | 1.00 (37.2 ms) | · | · | · | · | · | · | · | · | · |
| 1 | kmedoids ‡ | 1.00 (78.6 ms) | · | · | · | · | · | · | · | · | · |
| 2 | mst_single k=2 ‡ | 1.00 (18.1 ms) | · | · | · | · | · | · | · | · | · |
| 2 | kmedoids ‡ | 1.00 (71.0 ms) | · | · | · | · | · | · | · | · | · |
| 3 | mst_single k=2 ‡ | 1.00 (31.7 ms) | · | · | · | · | · | · | · | · | · |
| 3 | kmedoids ‡ | 1.00 (69.9 ms) | · | · | · | · | · | · | · | · | · |
| 4 | mst_single k=2 ‡ | 1.00 (58.5 ms) | · | · | · | · | · | · | · | · | · |
| 4 | kmedoids ‡ | 1.00 (69.9 ms) | · | · | · | · | · | · | · | · | · |
| 10 | mst_single k=2 ‡ | 1.00 (239 ms) | · | · | · | · | · | · | · | · | · |
| 10 | kmedoids ‡ | 1.00 (67.1 ms) | · | · | · | · | · | · | · | · | · |

## Findings

FFCL is fastest in 67 of 140 comparable cells, with a median rank of 2 and a geometric mean of 1.33× off the best measured library.

The other 50 rows (‡) have no complete reference cell, so FFCL is the only entrant and the winner column shows a dot (`·`). The rankings below cover comparable cells only.

| workload | FFCL median rank | fastest measured reference |
|---|---|---|
| build | 2 | arborx (5/10) |
| knn | 2 | pico (5/10) |
| radius | 2 | pico (5/10) |
| dbscan | 1 | clustering (6/10) |
| mst | 2 | arborx (18/30) |
| dendrogram | 2 | arborx (17/30) |
| condensed | 1 | clustering (30/30) |
| kmeans | 2 | clustering (10/10) |

### By workload

| workload | against | mean ratio (library ÷ FFCL) | cells |
|---|---|---|---|
| build | pico | 0.77× | 5 |
| build | arborx | 0.65× | 10 |
| knn | pico | 0.87× | 5 |
| knn | arborx | 1.24× | 10 |
| radius | pico | 0.68× | 5 |
| radius | arborx | 1.92× | 10 |
| dbscan | arborx | 2.29× | 8 |
| dbscan | pdbscan | 1.84× | 8 |
| dbscan | eleobert | 2.16× | 2 |
| dbscan | clustering | 2.22× | 10 |
| mst | arborx | 1.16× | 30 |
| mst | wangyiqiu | 2.20× | 20 |
| mst | clustering | 1.11× | 30 |
| dendrogram | arborx | 1.16× | 30 |
| dendrogram | wangyiqiu | 2.11× | 20 |
| dendrogram | clustering | 1.03× | 30 |
| condensed | clustering | 1.08× | 30 |
| kmeans | mlpack | 9.05× | 5 |
| kmeans | sklearn | 2.15× | 5 |
| kmeans | clustering | 1.00× | 10 |

A ratio above 1 means FFCL is faster than that library on those rows, and below 1 means slower, matching the library ÷ FFCL direction of the main tables.

Cells where a measured reference is more than 1.5× faster than FFCL (ratio < 0.67):

| library | row | samples | features | threads | ratio |
|---|---|---|---|---|---|
| clustering | dendrogram k=5 | 10000 | 10 | 1 | 0.22 |
| clustering | condensed k=5 | 10000 | 10 | 1 | 0.23 |
| clustering | mst k=5 | 10000 | 10 | 1 | 0.23 |
| clustering | dendrogram k=5 | 10000 | 10 | 6 | 0.23 |
| clustering | condensed k=5 | 10000 | 10 | 6 | 0.24 |
| clustering | mst k=5 | 10000 | 10 | 6 | 0.24 |
| clustering | dendrogram k=10 | 10000 | 10 | 1 | 0.30 |
| clustering | mst k=10 | 10000 | 10 | 1 | 0.31 |
| clustering | condensed k=10 | 10000 | 10 | 1 | 0.31 |
| clustering | dendrogram k=10 | 10000 | 10 | 6 | 0.31 |
| clustering | mst k=10 | 10000 | 10 | 6 | 0.32 |
| clustering | dendrogram k=2 | 10000 | 10 | 1 | 0.32 |
| clustering | condensed k=10 | 10000 | 10 | 6 | 0.32 |
| clustering | condensed k=2 | 10000 | 10 | 1 | 0.32 |
| clustering | mst k=2 | 10000 | 10 | 1 | 0.33 |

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

The Python rows require `numpy`, `scipy`, `scikit-learn`, `hdbscan`, and `scikit-learn-extra`. The runner uses `benchmark_references/.venv/bin/python` when present, falling back to `FFCL_PYTHON`.

### Recomputing one cell

Every cell is independent and its file name is its key. Copy a key from a table and run it alone to overwrite only that cell file, then rebuild the tables. This is also how the additional reference adapters outside the main sweep are measured.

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

The key format is `<library>__<algorithm>__k<k>__d<dim>__n<samples>__t<threads>__leaf<leaf>`.

## Cells that are empty on purpose

A dot (`·`) means the library either cannot run that configuration or was intentionally omitted there.

| library | empty cells | reason |
|---|---|---|
| wangyiqiu | 1D; 10D at k = 5 and k = 10 | instantiates `hdbscan<dim>()` for dim 2 to 20; its WSPD collapses at 10 features, so only k = 2 is measured there |
| pdbscan | 1D | the grid needs two features |
| arborx | dbscan at 10D | the DBSCAN backend is grid based and refuses more than a handful of dimensions |
| arborx | hdbscan (every cell) | stops at the dendrogram, no flat labels |
| wangyiqiu | hdbscan (every cell) | stops at the dendrogram, no flat labels |
| eleobert | 1D, 4D, 10D | `point2`/`point3` point types, 2D and 3D only |
| eleobert | 6 threads | sequential, no thread knob |
| pico | 6 threads | single threaded by construction |
| mlpack | 6 threads | single threaded by construction |
| sklearn | 6 threads | single threaded by construction |
| clustering | none | covers every measured dimension and stage, at one and six threads |

## Caveats

`mlpack` builds a plain Euclidean MST without mutual reachability scaling, so its MST row carries the `†` marker and stays excluded from winners. ArborX and `wangyiqiu` both stop at the single linkage dendrogram without building a condensed tree or flat labels, so their `hdbscan` cells stay empty (`·`) and direct comparisons happen in the `dendrogram` and `condensed` rows.

`clustering` HDBSCAN has no `allow_single_cluster` option. FFCL and Python `hdbscan` can return the root as a single cluster on uniform inputs, while `clustering` splits uniform data into small clusters during EOM extraction. Its `hdbscan` row therefore carries `†` and is excluded from winners; cluster counts match on structured datasets, and the `condensed` row compares the pipeline directly without extraction.

`eleobert` is sequential and defines `point2` and `point3` types only, so it appears in the 2D and 3D single thread tables.

FFCL, the Python references, `clustering`, `eleobert`, and ArborX (`ArborX::Point<D>` and its `float` core distances) all compute tree workloads in `float`; the C++ adapters convert double dataset files once outside the timed region. Each library builds into its own executable because linking `mlpack` and Armadillo alongside `nanoflann` slowed the `nanoflann` 4D kNN loop by 26%, and `pdbscan` and `wangyiqiu` vendor clashing Parlay schedulers.

