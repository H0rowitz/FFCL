# FFCL benchmark

FFCL alone, in milliseconds. Every number is a pure function of the cell files under `benchmark/bin/results/cells/` and the committed per-machine snapshots under `benchmark/snapshots/`; `benchmark/scripts/make_tables.py` renders this document from them without hand-editing. The cross-library comparison lives in [`benchmark_references/README.md`](../benchmark_references/README.md).

## How to read this

### Machines

| machine | CPU & topology | OS | compiler & runtime | build / threading flags | date |
|---|---|---|---|---|---|
| **i5-9600KF (Linux x86-64)** | Intel(R) Core(TM) i5-9600KF CPU @ 3.70GHz, 6 physical cores, 6 hardware threads (no SMT), governor `performance` | Ubuntu 22.04 (Linux x86-64) | g++ 11.4.0 | `-Ofast -march=native` (pre-`4eceff8` snapshot), OpenMP (`libgomp`), `taskset` core pinning, `OMP_PROC_BIND=true OMP_PLACES=cores` | 2026-12-06 |
| **Apple M3 Pro (macOS arm64)** | Apple M3 Pro, 11 physical cores (5P + 6E), 11 hardware threads (no SMT), 18 GB unified memory, AC power | macOS 26.6.2 (Darwin 25.6.0, arm64) | Apple clang version 21.0.0 (clang-2100.4.1.1) + Homebrew libomp 23.1.6 | `-O3` (default Release, IEEE-safe, no `-mcpu=native`), OpenMP (`-Xclang -fopenmp`), `KMP_BLOCKTIME=200` (Darwin parity with Linux active spin; no `taskset` on macOS) | 2026-12-11 |

- **Timing**: each workload runs 3 times per dataset; a table cell is the geometric mean over the 7 datasets of the per-dataset mean, in **ms**. Only the mean is shown. A multi-thread cell is the best of 3 whole runs, ranked by median.
- **Datasets**: the 7 generated sets of `MakeClusteringDatasets.py`, 10 000 samples each, at 1, 2, 3, 4 and 10 features. `kmedoids` and the single-tree MST are capped at 5 000 samples.
- **Leaf size**: `max(16, sqrt(n)/3)` — 33 at 10 000 samples and 23 at the 5 000-sample cap.
- **Threads**: 1 and 6. On Linux, pinned with `taskset` to one hardware thread per physical core (`OMP_NUM_THREADS=N OMP_PROC_BIND=true OMP_PLACES=cores`). On macOS, userland `taskset` pinning is unavailable; `bench_env.sh` sets `KMP_BLOCKTIME=200` so Homebrew `libomp` (which defaults to `0 ms` on Darwin and otherwise puts worker threads to sleep after every parallel region) matches Linux OpenMP's active wait window.
- **Speedup column (`> 1×` means faster than baseline)**: `baseline_ms ÷ machine_ms`. Note that the original Intel i5-9600KF snapshot (`0689feb`, 2026-12-06) was captured under the former `-Ofast -march=native` default before `4eceff8` switched Release to IEEE-safe `-O3`; the Apple M3 Pro snapshot runs under the current `-O3` default (no `-ffast-math`, no `-mcpu=native`). See *What the flags cost* in the root `README.md` — `-Ofast` mostly affects KMeans (+34–53%).
- **Snapshots, not build artefacts.** The raw per-dataset cell files under `benchmark/bin/results/cells/` are gitignored; committed per-machine summaries live under `benchmark/snapshots/*.json` so this document can be regenerated deterministically and new machines can be added alongside existing ones without overwriting them.

## Cross-platform summary

### Apple M3 Pro (macOS arm64) vs i5-9600KF (Linux x86-64)

| threads | faster cells | geometric mean speedup | median speedup | min | max |
|---|---|---|---|---|---|
| 1 thread | **95 / 95** | **1.55×** | 1.45× | 1.04× (3-D `kmeans`) | 2.50× (10-D `mst k=5`) |
| 6 threads | **91 / 95** | **1.47×** | 1.37× | 0.73× (4-D `kmeans`) | 2.48× (3-D `dbscan`) |

- **Single-threaded**: faster in every cell (95/95), scaling from `1.11–1.46×` on 1-D/2-D/3-D tree/HDBSCAN up to `1.81–2.01×` on DBSCAN and `2.31–2.50×` on 10-D MST/HDBSCAN.
- **6-threaded**: faster in 91/95 cells, peaking at `2.48×` on 3-D DBSCAN (`1.19 ms` vs `2.94 ms`) and `2.33×` on 2-D DBSCAN (`0.43 ms` vs `1.01 ms`). The only 4 slower cells are 2-D/3-D/4-D/10-D `kmeans` (`0.73–0.96×`), where the baseline ran `-Ofast -march=native` (+34–53% on KMeans) and M3 Pro's asymmetric `5P + 6E` core layout places the 6th OpenMP worker on an Efficiency core at Hamerly's frequent per-iteration barriers.
- **macOS OpenMP runtime note**: Homebrew `libomp` defaults to `KMP_BLOCKTIME=0ms` on macOS, putting worker threads to sleep after every parallel region and slowing 2-D 6-thread KMeans by `2.67×` (`2.32 ms` vs `0.87 ms`); `bench_env.sh` sets `KMP_BLOCKTIME=200` on Darwin for parity with Linux OpenMP.

## What each row times

Every row is cumulative: it is timed **from the raw dataset to the algorithm's result**, not from an intermediate stage. The two exceptions are the query rows, which measure operations on an already-built tree and therefore exclude the build.

| row | what the timed region includes |
|---|---|
| `build` | KD-tree construction |
| `knn`, `radius` | query only, 1 000 queries against a pre-built tree (the stated exception) |
| `dbscan` | index build + clustering |
| `mst k` | index build + core distances + Borůvka (dual tree) |
| `mst_single k` | index build + core distances + Borůvka (single tree) |
| `dendrogram k` | build + core distances + Borůvka + single-linkage tree |
| `condensed k` | all of the above + condensed tree |
| `hdbscan k` | all of the above + flat cluster extraction |
| `kmeans`, `kmedoids` | from the raw samples, no tree |

`k` is the mutual-reachability k (FFCL's `k_nearest_neighbors`); the kNN and radius rows stay at k = 2. DBSCAN uses radius 0.5 and `min_samples` = 4, which matches the references' `min_pts` = 5 because FFCL's core test is strictly `size() > min_samples` and its buffer includes the query sample. HDBSCAN uses `min_cluster_size` = 20.

## 1-D

### 1 thread

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 0.621801 | 0.562177 | 1.11× |
| knn | 0.275684 | 0.189930 | 1.45× |
| radius | 6.61 | 3.14 | 2.11× |
| dbscan | 0.321172 | 0.161772 | 1.99× |
| mst k=2 | 7.97 | 6.64 | 1.20× |
| mst k=5 | 9.07 | 7.73 | 1.17× |
| mst k=10 | 8.75 | 7.56 | 1.16× |
| dendrogram k=2 | 8.63 | 7.07 | 1.22× |
| dendrogram k=5 | 9.74 | 8.37 | 1.16× |
| dendrogram k=10 | 9.31 | 8.14 | 1.14× |
| condensed k=2 | 8.69 | 7.42 | 1.17× |
| condensed k=5 | 9.74 | 8.33 | 1.17× |
| condensed k=10 | 9.41 | 8.18 | 1.15× |
| hdbscan k=2 | 8.79 | 7.31 | 1.20× |
| hdbscan k=5 | 9.92 | 8.57 | 1.16× |
| hdbscan k=10 | 9.46 | 8.37 | 1.13× |
| kmeans | 2.62 | 1.44 | 1.82× |

### 6 threads

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 0.612198 | 0.585794 | 1.05× |
| knn | 0.063957 | 0.043957 | 1.45× |
| radius | 1.52 | 0.820607 | 1.85× |
| dbscan | 0.397841 | 0.179802 | 2.21× |
| mst k=2 | 3.88 | 3.20 | 1.21× |
| mst k=5 | 4.21 | 3.13 | 1.35× |
| mst k=10 | 3.94 | 2.93 | 1.35× |
| dendrogram k=2 | 4.53 | 3.52 | 1.29× |
| dendrogram k=5 | 4.55 | 4.38 | 1.04× |
| dendrogram k=10 | 4.41 | 3.59 | 1.23× |
| condensed k=2 | 4.62 | 3.58 | 1.29× |
| condensed k=5 | 4.63 | 3.87 | 1.20× |
| condensed k=10 | 4.43 | 3.72 | 1.19× |
| hdbscan k=2 | 4.64 | 3.70 | 1.25× |
| hdbscan k=5 | 4.74 | 4.41 | 1.07× |
| hdbscan k=10 | 4.46 | 3.64 | 1.22× |
| kmeans | 0.983659 | 0.752928 | 1.31× |

## 2-D

### 1 thread

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 0.745475 | 0.642111 | 1.16× |
| knn | 0.343097 | 0.259596 | 1.32× |
| radius | 1.09 | 0.652884 | 1.67× |
| dbscan | 1.79 | 0.985380 | 1.82× |
| mst k=2 | 16.0 | 11.5 | 1.39× |
| mst k=5 | 16.6 | 13.1 | 1.27× |
| mst k=10 | 15.1 | 11.6 | 1.30× |
| dendrogram k=2 | 16.5 | 11.6 | 1.42× |
| dendrogram k=5 | 17.2 | 12.8 | 1.34× |
| dendrogram k=10 | 15.7 | 12.2 | 1.29× |
| condensed k=2 | 16.2 | 13.1 | 1.24× |
| condensed k=5 | 17.2 | 13.8 | 1.25× |
| condensed k=10 | 15.8 | 12.3 | 1.29× |
| hdbscan k=2 | 16.3 | 11.6 | 1.40× |
| hdbscan k=5 | 17.3 | 14.2 | 1.22× |
| hdbscan k=10 | 16.3 | 13.2 | 1.24× |
| kmeans | 2.91 | 2.27 | 1.28× |

### 6 threads

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 0.745642 | 0.611627 | 1.22× |
| knn | 0.072732 | 0.055277 | 1.32× |
| radius | 0.212125 | 0.163475 | 1.30× |
| dbscan | 1.01 | 0.432884 | 2.33× |
| mst k=2 | 5.41 | 3.94 | 1.37× |
| mst k=5 | 5.57 | 4.15 | 1.34× |
| mst k=10 | 5.44 | 3.85 | 1.41× |
| dendrogram k=2 | 6.12 | 4.55 | 1.35× |
| dendrogram k=5 | 6.28 | 4.96 | 1.27× |
| dendrogram k=10 | 6.17 | 4.41 | 1.40× |
| condensed k=2 | 6.17 | 4.62 | 1.33× |
| condensed k=5 | 6.40 | 4.81 | 1.33× |
| condensed k=10 | 6.24 | 4.48 | 1.39× |
| hdbscan k=2 | 6.34 | 4.66 | 1.36× |
| hdbscan k=5 | 6.35 | 4.86 | 1.31× |
| hdbscan k=10 | 6.16 | 4.65 | 1.33× |
| kmeans | 0.824907 | 0.879447 | 0.94× |

## 3-D

### 1 thread

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 0.807060 | 0.660008 | 1.22× |
| knn | 0.482804 | 0.363389 | 1.33× |
| radius | 0.715372 | 0.394550 | 1.81× |
| dbscan | 5.08 | 3.23 | 1.57× |
| mst k=2 | 28.2 | 20.3 | 1.39× |
| mst k=5 | 28.8 | 19.9 | 1.45× |
| mst k=10 | 26.0 | 17.9 | 1.45× |
| dendrogram k=2 | 29.0 | 19.5 | 1.49× |
| dendrogram k=5 | 29.3 | 20.3 | 1.44× |
| dendrogram k=10 | 26.6 | 19.2 | 1.39× |
| condensed k=2 | 29.7 | 21.6 | 1.37× |
| condensed k=5 | 29.7 | 20.3 | 1.46× |
| condensed k=10 | 26.6 | 18.8 | 1.41× |
| hdbscan k=2 | 29.0 | 19.8 | 1.46× |
| hdbscan k=5 | 29.7 | 20.2 | 1.47× |
| hdbscan k=10 | 26.7 | 18.8 | 1.42× |
| kmeans | 3.91 | 3.76 | 1.04× |

### 6 threads

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 0.790140 | 0.648397 | 1.22× |
| knn | 0.129452 | 0.076155 | 1.70× |
| radius | 0.129958 | 0.082515 | 1.57× |
| dbscan | 2.94 | 1.19 | 2.48× |
| mst k=2 | 7.89 | 5.75 | 1.37× |
| mst k=5 | 7.95 | 5.77 | 1.38× |
| mst k=10 | 7.59 | 5.34 | 1.42× |
| dendrogram k=2 | 8.98 | 6.26 | 1.44× |
| dendrogram k=5 | 8.59 | 6.29 | 1.37× |
| dendrogram k=10 | 9.12 | 5.69 | 1.60× |
| condensed k=2 | 8.53 | 6.40 | 1.33× |
| condensed k=5 | 8.59 | 6.46 | 1.33× |
| condensed k=10 | 8.68 | 5.75 | 1.51× |
| hdbscan k=2 | 8.64 | 6.45 | 1.34× |
| hdbscan k=5 | 8.95 | 6.54 | 1.37× |
| hdbscan k=10 | 8.23 | 5.87 | 1.40× |
| kmeans | 1.14 | 1.18 | 0.96× |

## 4-D

### 1 thread

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 0.849186 | 0.675652 | 1.26× |
| knn | 0.784117 | 0.547619 | 1.43× |
| radius | 0.600411 | 0.289512 | 2.07× |
| dbscan | 6.77 | 3.74 | 1.81× |
| mst k=2 | 57.6 | 32.1 | 1.79× |
| mst k=5 | 55.1 | 30.7 | 1.80× |
| mst k=10 | 49.6 | 28.3 | 1.75× |
| dendrogram k=2 | 58.4 | 32.8 | 1.78× |
| dendrogram k=5 | 55.4 | 31.3 | 1.77× |
| dendrogram k=10 | 51.0 | 28.8 | 1.77× |
| condensed k=2 | 59.4 | 32.7 | 1.81× |
| condensed k=5 | 56.7 | 31.4 | 1.81× |
| condensed k=10 | 51.1 | 29.4 | 1.74× |
| hdbscan k=2 | 59.2 | 33.1 | 1.79× |
| hdbscan k=5 | 55.9 | 31.3 | 1.78× |
| hdbscan k=10 | 49.8 | 28.8 | 1.73× |
| kmeans | 5.45 | 3.98 | 1.37× |

### 6 threads

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 0.826672 | 0.670531 | 1.23× |
| knn | 0.155591 | 0.121873 | 1.28× |
| radius | 0.108417 | 0.060758 | 1.78× |
| dbscan | 2.92 | 2.24 | 1.31× |
| mst k=2 | 13.8 | 8.80 | 1.57× |
| mst k=5 | 13.7 | 8.64 | 1.59× |
| mst k=10 | 12.5 | 7.84 | 1.60× |
| dendrogram k=2 | 14.2 | 12.1 | 1.18× |
| dendrogram k=5 | 14.7 | 10.6 | 1.39× |
| dendrogram k=10 | 13.5 | 8.78 | 1.54× |
| condensed k=2 | 14.3 | 10.3 | 1.38× |
| condensed k=5 | 14.7 | 9.38 | 1.57× |
| condensed k=10 | 13.4 | 8.47 | 1.58× |
| hdbscan k=2 | 14.5 | 10.6 | 1.37× |
| hdbscan k=5 | 14.7 | 9.39 | 1.57× |
| hdbscan k=10 | 13.3 | 8.64 | 1.54× |
| kmeans | 1.25 | 1.71 | 0.73× |

## 10-D

### 1 thread

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 1.08 | 0.802311 | 1.35× |
| knn | 14.7 | 6.26 | 2.35× |
| radius | 0.914931 | 0.414340 | 2.21× |
| dbscan | 10.1 | 5.02 | 2.01× |
| mst k=2 | 654 | 283 | 2.31× |
| mst k=5 | 580 | 232 | 2.50× |
| mst k=10 | 491 | 199 | 2.47× |
| dendrogram k=2 | 656 | 283 | 2.32× |
| dendrogram k=5 | 580 | 232 | 2.50× |
| dendrogram k=10 | 492 | 207 | 2.37× |
| condensed k=2 | 657 | 299 | 2.20× |
| condensed k=5 | 583 | 235 | 2.48× |
| condensed k=10 | 492 | 203 | 2.42× |
| hdbscan k=2 | 655 | 284 | 2.31× |
| hdbscan k=5 | 581 | 237 | 2.45× |
| hdbscan k=10 | 493 | 202 | 2.44× |
| kmeans | 12.1 | 10.3 | 1.18× |

### 6 threads

| workload | i5-9600KF (Linux x86-64) (ms) | Apple M3 Pro (macOS arm64) (ms) | M3 Pro vs i5-9600KF |
|---|---|---|---|
| build | 1.08 | 0.810928 | 1.33× |
| knn | 2.69 | 1.30 | 2.07× |
| radius | 0.162452 | 0.091838 | 1.77× |
| dbscan | 4.18 | 3.17 | 1.32× |
| mst k=2 | 141 | 77.9 | 1.81× |
| mst k=5 | 125 | 59.3 | 2.11× |
| mst k=10 | 105 | 48.6 | 2.16× |
| dendrogram k=2 | 142 | 72.2 | 1.97× |
| dendrogram k=5 | 126 | 58.0 | 2.17× |
| dendrogram k=10 | 105 | 49.6 | 2.12× |
| condensed k=2 | 144 | 72.1 | 2.00× |
| condensed k=5 | 126 | 57.9 | 2.18× |
| condensed k=10 | 106 | 49.0 | 2.16× |
| hdbscan k=2 | 142 | 71.4 | 1.99× |
| hdbscan k=5 | 126 | 59.5 | 2.12× |
| hdbscan k=10 | 105 | 49.4 | 2.12× |
| kmeans | 2.73 | 3.28 | 0.83× |

## Capped rows, 5 000 samples

The single-tree MST is quadratic in the sample count and KMedoids builds a full distance matrix, so both are measured at 5 000 samples only. The single-tree MST is at k = 2.

### 1 thread

| dim | mst_single k=2 — i5-9600KF (ms) | mst_single k=2 — M3 Pro (ms) | mst_single k=2 M3 Pro vs i5-9600KF | kmedoids — i5-9600KF (ms) | kmedoids — M3 Pro (ms) | kmedoids M3 Pro vs i5-9600KF |
|---|---|---|---|---|---|---|
| 1 | 37.3 | 26.2 | 1.43× | 222 | 93.8 | 2.37× |
| 2 | 18.9 | 17.0 | 1.11× | 209 | 122 | 1.71× |
| 3 | 33.2 | 27.3 | 1.22× | 192 | 132 | 1.45× |
| 4 | 60.8 | 46.4 | 1.31× | 177 | 122 | 1.45× |
| 10 | 281 | 154 | 1.83× | 202 | 114 | 1.77× |

### 6 threads

| dim | mst_single k=2 — i5-9600KF (ms) | mst_single k=2 — M3 Pro (ms) | mst_single k=2 M3 Pro vs i5-9600KF | kmedoids — i5-9600KF (ms) | kmedoids — M3 Pro (ms) | kmedoids M3 Pro vs i5-9600KF |
|---|---|---|---|---|---|---|
| 1 | 37.2 | 29.4 | 1.27× | 78.6 | 42.0 | 1.87× |
| 2 | 18.1 | 17.2 | 1.05× | 71.0 | 35.8 | 1.98× |
| 3 | 31.7 | 28.2 | 1.12× | 69.9 | 36.9 | 1.89× |
| 4 | 58.5 | 45.8 | 1.28× | 69.9 | 34.4 | 2.03× |
| 10 | 239 | 156 | 1.54× | 67.1 | 31.7 | 2.12× |

## What this replaced

The old `ffcl_benchmark all` mode and the `BoruvkasRunner` ad-hoc driver were removed. `all` re-ran every workload in one process and wrote a single `ffcl.json`, so one slow row could not be re-measured without redoing the rest; `BoruvkasRunner` only existed to feed a comparison script that is gone. The per-cell CLI replaces both: one key, one file.

## Reproducing

```sh
# datasets, one directory per (samples, features) cell
for n in 10000 5000; do
  for d in 1 2 3 4 10; do
    FFCL_MAKE_MNIST=0 FFCL_N_SAMPLES=$n FFCL_N_FEATURES=$d \
      FFCL_DATASETS_ROOT=benchmark/bin/datasets_n${n}_${d}d \
      python3 benchmark/scripts/MakeClusteringDatasets.py
  done
done

# on macOS, install OpenMP once: brew install libomp
cmake -B benchmark/build -DMODE=benchmark -DTHREADS_ENABLED=true . && cmake --build benchmark/build -j
./benchmark/scripts/run_cells.sh benchmark/build          # -> benchmark/bin/results/cells/
python3 benchmark/scripts/make_tables.py --save-snapshot <machine-id>
```

### Recomputing one cell

Every cell is independent. Copy its key from a table (the file name is the key) and run it alone; only that cell file is overwritten.

```sh
# Linux
OMP_NUM_THREADS=1 OMP_PROC_BIND=true OMP_PLACES=cores \
  taskset -c 0 ./benchmark/build/ffcl_benchmark cell ffcl__hdbscan__k2__d2__n10000__t1__leaf33
# macOS (6 threads: include KMP_BLOCKTIME=200 for Homebrew libomp)
OMP_NUM_THREADS=6 KMP_BLOCKTIME=200 \
  ./benchmark/build/ffcl_benchmark cell ffcl__hdbscan__k2__d2__n10000__t6__leaf33
python3 benchmark/scripts/make_tables.py
```

The key is `<library>__<algorithm>__k<k>__d<dim>__n<samples>__t<threads>__leaf<leaf>`. The file it writes is `benchmark/bin/results/cells/<key>.json`.
