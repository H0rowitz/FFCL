# FFCL

FFCL is a header only C++17 clustering library tuned for the 2D and 3D data produced by point clouds, laser scans, and localization pipelines. It stays fast and exact at 4D and higher dimensions.

Every algorithm accepts random access iterators over a contiguous 2D buffer, so you can pass a `std::vector`, a raw `float*` from a sensor or point cloud library, or an `Eigen::Matrix` data pointer directly. You supply `begin`, `end`, and the feature count; FFCL copies no samples and needs no conversion step. Any arithmetic value type works, including integers, `float`, and `double`, with no link dependency beyond a C++17 compiler and optional OpenMP.

The library covers the full path from spatial indexing to flat labels: a KDTree with pluggable axis selection and splitting policies, kNN and radius search with CRTP pruning buffers, DBSCAN, HDBSCAN, KMeans, KMedoids, a Borůvka minimum spanning tree over mutual reachability, and the silhouette heuristic.

## Where things are

```
include/ src/                the library (header only; src/ holds one translation unit)
test/                        fast functional unit tests, mirroring include/ffcl
fuzz/                        opt in libFuzzer target and hand written seeds
docs/figures/                SVG architecture and benchmark charts
benchmark/                   FFCL standalone measurements and benchmark/README.md
benchmark_references/        cross library clones, adapters, scripts, and reports:
                             benchmark_references/README.md (Linux x86 64)
                             benchmark_references/apple_m3_pro_macos.md (Apple M3 Pro arm64)
                             benchmark_references/apple_m3_pro_robotics_scale.md (robotics scale and LiDAR)
```

`benchmark/` measures FFCL alone and reports FFCL numbers only. `benchmark_references/` holds every comparison against external libraries.

## What it provides

| Component | Summary |
| --- | --- |
| KDTree | `datastruct::KDTree` indexes positions only and never copies the sample buffer. Axis selection policies are `HighestVarianceBuild` (default), `MaximumSpreadBuild`, and `CycleThroughAxesBuild`; split policies are `QuickselectMedianRange` (default) and `MidpointRange`. Both policy families are replaceable, and an optional feature mask restricts the axes the tree considers. |
| Search | `search::Searcher` runs kNN, radius, and dual tree edge queries over an indexer. CRTP query buffers (`Unsorted`, `WithMemory`, `WithUnionFind`) and the flat `EdgesBuffer` hold the distance bound and pruning rule. |
| DBSCAN | Grid accelerated up to 3 features and tree traversal above 3 features, dispatched automatically. |
| HDBSCAN | Borůvka MST over mutual reachability, then single linkage tree, condensed tree, and flat cluster labels. |
| KMeans | `Lloyd`, `Hamerly` (default), and KMeans++ initialization. |
| KMedoids | `FasterPAM` (default), `FasterMSC`, and `pam::build` initialization. |
| MST | `BoruvkasAlgorithm::make_tree` (single tree) and `make_tree_2` (dual tree) over mutual reachability. |
| Silhouette | Per sample scores and their mean for choosing `k`. |
| Containers and bounds | `UnionFind`, `ConcurrentUnionFind`, `FeaturesVector`, `FeaturesMask`, `PairwiseDistanceMatrix`, `SmallVector`, `SparseGrid`; `AABB`, `AABBWithCentroid`, `Ball`, `UnboundedBall`. |

## Benchmarks

Which clustering library runs fastest depends on data distribution, dimension, density, duplicate points, cluster shape, and whether the task is an index build, a query batch, or full clustering. Four generated reports record the exact machines, compiler flags, and dataset parameters from committed snapshots under `benchmark/snapshots/` and `benchmark_references/snapshots/` (and from the Linux x86 64 cell store for `benchmark_references/README.md`):

| Report | Scope |
| --- | --- |
| [`benchmark/README.md`](benchmark/README.md) | FFCL standalone across 1D to 10D on Linux x86 64 (Intel Core i5 9600KF) and macOS arm64 (Apple M3 Pro), 1 and 6 threads. |
| [`benchmark_references/README.md`](benchmark_references/README.md) | Linux x86 64 head to head matrix against eight reference libraries at 10 000 samples (1 and 6 threads). |
| [`benchmark_references/apple_m3_pro_macos.md`](benchmark_references/apple_m3_pro_macos.md) | Apple M3 Pro arm64 head to head matrix against the same eight libraries (103 of 140 wins, median rank 1, 26 of 28 in 3D). |
| [`benchmark_references/apple_m3_pro_robotics_scale.md`](benchmark_references/apple_m3_pro_robotics_scale.md) | Apple M3 Pro robotics scale suite across 7 real KITTI, nuScenes, and robotics perception scenes, 10k to 250k synthetic 3D scaling, and a 5P + 6E thread sweep. |

In standalone runs across 7 dataset shapes from 1D to 10D, Apple M3 Pro under default IEEE safe `-O3` is faster than the older Intel Core i5 9600KF `-Ofast -march=native` snapshot in 95 of 95 single threaded cells (geometric mean 1.55×, range 1.04× to 2.50×) and 91 of 95 six thread cells (geometric mean 1.47×, peaking at 2.48× on 3D `dbscan` at 1.19 ms vs 2.94 ms). The 4 slower six thread cells are 2D, 3D, 4D, and 10D `kmeans` (0.73× to 0.96×), where the x86 64 baseline used `-Ofast -march=native` and the 6th M3 Pro thread spills onto an Efficiency core.

![FFCL cross platform speedup on Apple M3 Pro versus Intel Core i5 9600KF](docs/figures/fig_02_cross_platform_speedup.svg)

Across the 140 comparable cells against eight reference libraries (`pico_tree`, `ArborX`, `pdbscan`, `wangyiqiu`, `mlpack`, `sklearn`, `clustering`, and `eleobert`), FFCL ranks near the front on x86 64 and leads across arm64:

| Platform | Comparable wins | Median rank | Geomean off best | 3D wins | `dbscan` vs `clustering` | `mst` vs `arborx` | `kmeans` vs `clustering` | `knn` vs `pico` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Intel Core i5 9600KF (Linux x86 64) | 67 / 140 (47.9%) | 2 | 1.33× | 18 / 28 | 2.22× | 1.16× | 1.00× | 0.87× |
| Apple M3 Pro (macOS arm64) | 103 / 140 (73.6%) | 1 | 1.09× | 26 / 28 | 5.04× | 2.59× | 2.13× | 1.08× |

Ratios above 1.00× mean FFCL is faster than the named library. On Apple M3 Pro, FFCL wins 26 of 28 comparable cells in 3D; its only two 3D losses are raw `build` at 1 and 6 threads against `ArborX`.

![FFCL versus eight reference libraries across x86 64 and arm64](docs/figures/fig_03_reference_head_to_head.svg)

### Robotics scale and real LiDAR

[`benchmark_references/apple_m3_pro_robotics_scale.md`](benchmark_references/apple_m3_pro_robotics_scale.md) measures 779 strictly serialized cells on Apple M3 Pro (5P + 6E cores, 18 GB unified memory, AppleClang 21, Homebrew `libomp`, `KMP_BLOCKTIME=200`) with zero errors or timeouts. Output parity was checked before timing: DBSCAN labels match with ARI `1.000000` across all four engines on `synth_3d_10k` and `0.999949` to `1.000000` on `kitti_000000_voxel15`, HDBSCAN labels match `clustering` at ARI `0.998634` and `0.998947`, and all four mutual reachability MST engines agree on total weight within `7.64e-10` across all 11 datasets up to 250k points.

Real time frame budgets (20 Hz at `p95 <= 50 ms` and 10 Hz at `p95 <= 100 ms`) are checked on `p95` latency across 7 real KITTI, nuScenes, and robotics perception scenes (10 585 to 115 384 points, `eps = 0.50 m`):

* DBSCAN (`6t`): FFCL wins 7 of 7 scenes (1.17× to 1.97× faster than `pdbscan`, 2.03× to 5.53× faster than `ArborX`, and up to 50.84× faster than `clustering` on dense near field `kitti_000002_noground` at 3.66 ms and 15.3 MB RSS vs 186.12 ms and 356.1 MB RSS). FFCL passes 20 Hz on all 7 scenes at both 6 threads (`max p95 = 7.07 ms`) and 1 thread (`max p95 = 13.53 ms`).
* Full HDBSCAN (`6t`): FFCL wins 7 of 7 scenes over `clustering` (1.75× to 3.42× faster, geometric mean 2.45×). FFCL clears 20 Hz on 5 of 7 scenes (voxelized KITTI, 19 401 points, `p50 = 10.23 ms`, `p95 = 11.46 ms`; KITTI with ground removed, 64 598 points, `p95 = 49.59 ms`) and 10 Hz on all 7 scenes (raw KITTI, 115 384 points, `p95 = 97.46 ms`), whereas `clustering` misses 10 Hz on all three large KITTI scenes (`p95 = 158.60` to `182.50 ms`).
* Mutual reachability MST (`6t`): FFCL wins 5 of 7 scenes and clears 10 Hz on all 7 scenes in 10.9 to 61.3 MB RSS.
* Batch queries (`6t`, 10 000 queries): FFCL wins 7 of 7 scenes on `knn` (1.90× to 3.35× vs `ArborX`, `max p95 = 2.18 ms`) and 7 of 7 on `radius` (2.47× to 3.63× vs `ArborX`, `max p95 = 20.30 ms`), clearing 20 Hz on every scene.

![Real LiDAR frame latency against 20 Hz and 10 Hz budgets on Apple M3 Pro](docs/figures/fig_04_lidar_frame_budgets.svg)

Synthetic 3D scaling from 10k to 250k points separates two DBSCAN regimes. At fixed radius (`eps = 0.50 m`, growing density from 16.8 to 406.1 mean neighbors like real LiDAR), active grid boxes stay bounded and FFCL scales sublinearly (power law slope `alpha = 0.802`). It finishes 250k points in 26.52 ms (`p95 = 30.52 ms`, passing 20 Hz), ahead of `pdbscan` (32.31 ms, 1.22×), `ArborX` (122.22 ms, 4.61×), and `clustering` (396.28 ms, 14.94×, `alpha = 1.544`, 553.9 MB RSS). When `eps` shrinks with `n` to hold constant density (`0.60 m` down to `0.205 m` over a fixed 60×60×4 m box), active `SparseGrid` cells grow quickly (`alpha = 1.266`, 373.1 MB RSS) and `pdbscan` passes FFCL at 250k (79.79 ms vs 98.47 ms). On 250k hierarchical workloads at 6 threads, FFCL finishes MST in 247.46 ms (111.2 MB RSS vs `wangyiqiu` 294.94 ms at 909.1 MB RSS) and full HDBSCAN in 281.80 ms (vs `clustering` 490.61 ms).

Across 1 to 10 threads on `kitti_000000_noground` (64 598 points), FFCL's OpenMP loops peak at M3 Pro's 5 Performance cores for `dbscan` (4.07 ms, 1.81×) and `hdbscan` (40.90 ms, `p95 = 43.88 ms`, 2.99×) and at 6 threads for `mst` (37.62 ms, 3.05×). Beyond 5 to 6 threads, static OpenMP barriers wait on slower Efficiency cores: at 10 threads, FFCL slows by 19.6% on `dbscan`, 11.0% on `mst`, and 36.9% on `hdbscan`, while Parlay work stealing lets `pdbscan` scale monotonically to 10 threads (4.41 ms, 4.03×).

![3D DBSCAN scaling from 10k to 250k points and Apple M3 Pro 5P plus 6E thread scaling](docs/figures/fig_05_scaling_and_threads.svg)

### Where FFCL loses

| Case | Measured result and cause |
| --- | --- |
| Raw KDTree build | FFCL builds its KDTree on one thread (20.41 ms at `1t` vs 20.92 ms at `6t` on 250k points). `ArborX` builds a parallel BVH in 8.05 ms at `6t` (0.38× of FFCL) and wins all 7 LiDAR scenes and all 10 matrix build cells on M3 Pro; `pico_tree` also beats FFCL on `1t` build in most scenes. |
| 10D HDBSCAN | `clustering` completes 10D MST, dendrogram, and condensed stages in 0.22× to 0.36× of FFCL time on Linux x86 64 and 0.60× to 0.86× across all 10D stages on Apple M3 Pro (0.60× to 0.79× at 6 threads for `k = 5` and `k = 10`). |
| Raw MST past 80k dense LiDAR points | `wangyiqiu` beats FFCL at `6t` on `kitti_000000_raw` (65.38 vs 82.39 ms, 0.79×) and `kitti_000002_noground` (55.95 vs 61.17 ms, 0.91×) with a flatter scaling exponent (`alpha = 1.006` vs `1.236`), while using 6.8× to 7.8× more RAM (359.0 to 415.8 MB RSS, 909.1 MB at 250k) and stopping at the dendrogram without flat HDBSCAN labels. |
| Small radius (`eps = 0.205 m`) 250k DBSCAN | Under constant density scaling down to `eps = 0.205 m`, `SparseGrid` RAM rises to 373.1 MB and `pdbscan` beats FFCL at 250k `6t` (79.79 vs 98.47 ms, 0.81×, 214.1 MB RSS). |
| Single threaded `knn` and `radius` | `pico_tree` wins 7 of 7 LiDAR scenes on `1t` `knn` (0.65× to 0.91×) and `1t` `radius` (0.56× to 0.71×), and leads synthetic sizes up to 250k on 1 core. `pico_tree` is single threaded only, so FFCL leads once two or more threads run. |
| KMeans at 250k and E core spillover | `clustering` matches FFCL at 250k `6t` (16.51 vs 16.70 ms, 0.99×) and edges FFCL on 2 of 7 LiDAR scenes at `6t`. Pinning FFCL to 5 P cores cuts LiDAR `kmeans` latency by 18.2% to 52.1% and wins all 6 scenes tested at `5t`. |
| E core tail latency on Apple Silicon | Running more than 5 OpenMP threads on M3 Pro spills work onto Efficiency cores. At `10t`, latency rises by 19.6% on `dbscan` and 36.9% on `hdbscan` while per thread RSS climbs, and dense clouds can still hit occasional multi thread tail spikes (`kitti_000002_noground` HDBSCAN `5t` `p95 = 273.58 ms`; `kitti_000000_noground` MST `6t` `p95 = 71.03 ms`). |

## Architecture

![FFCL four layer architecture and HDBSCAN pipeline](docs/figures/fig_01_architecture.svg)

| Namespace | Role |
| --- | --- |
| `ffcl::common` | Distances, statistics, sorting, sampling, silhouette scores, `Timer`, and OpenMP helpers. |
| `ffcl::datastruct` | `KDTree` and `KDNodeView`, axis selection and splitting policies, spatial bounds (`AABB`, `AABBWithCentroid`, `Ball`, `UnboundedBall`), MST helper structures, core distances, `SingleLinkageClusterTree`, `CondensedClusterTree`, and containers. |
| `ffcl::search` | `Searcher` facade, `TreeTraverser`, CRTP query buffers (`Unsorted`, `WithMemory`, `WithUnionFind`), and flat `EdgesBuffer` that decide which tree nodes a query visits. |
| `ffcl` | The clustering and spanning tree algorithms (`DBSCAN`, `HDBSCAN`, `KMeans`, `KMedoids`, `BoruvkasAlgorithm`), each a thin layer over a searcher or distance kernel. |

HDBSCAN runs the longest pipeline in the library: it builds a `KDTree` over samples and indices, computes core distances via kNN radius search, constructs a mutual reachability minimum spanning tree with dual tree Borůvka, converts the MST into a single linkage dendrogram, prunes it into a condensed tree using `min_cluster_size`, and extracts flat cluster labels.

## Building

The root `CMakeLists.txt` drives every build through `-DMODE`; only the reference suite is a separate CMake project.

```sh
# on macOS, install OpenMP once before configuring: brew install libomp
# the library -> build/libffcl.so (or .dylib on macOS)
cmake -B build . && cmake --build build -j
# the unit tests -> test/build/
cmake -B test/build -DMODE=gtest . && cmake --build test/build -j
ctest --test-dir test/build
# the FFCL benchmark, with OpenMP for the threaded rows -> benchmark/build/
cmake -B benchmark/build -DMODE=benchmark -DTHREADS_ENABLED=true . && cmake --build benchmark/build -j
# the reference suite -> benchmark_references/build/
cmake -S benchmark_references -B benchmark_references/build
cmake --build benchmark_references/build -j
# Debug, Release, RelWithDebInfo and MinSizeRel, with a flag check per type -> build-check-<type>/
./scripts/check-build-types.sh
```

Build options are `-DTHREADS_ENABLED=true` to parallelize independent loops with OpenMP, `-DVERBOSE=true` to print per stage timings, `-DFFCL_NATIVE_ARCH=ON` to add `-march=native`, and `-DFFCL_SANITIZE=address,undefined` to enable sanitizers (see [Sanitizers](#sanitizers)). Benchmark datasets are generated locally, one directory per `(samples, features)` cell, and stay outside version control:

```sh
for n in 10000 5000; do
  for d in 1 2 3 4 10; do
    FFCL_MAKE_MNIST=0 FFCL_N_SAMPLES=$n FFCL_N_FEATURES=$d \
      FFCL_DATASETS_ROOT=benchmark/bin/datasets_n${n}_${d}d \
      python3 benchmark/scripts/MakeClusteringDatasets.py
  done
done
```

The reference suite uses third party libraries under `benchmark_references/` that are gitignored and absent from a fresh clone. `benchmark_references/scripts/install_references.sh` fetches and builds them; Kokkos and ArborX compile from source and take a long time. See [`benchmark_references/README.md`](benchmark_references/README.md).

## Add it to your own project

FFCL is header only: clone the repository and point the compiler at `include/`, with nothing else to build or link.

```sh
git clone <repo> ffcl
g++ -std=c++17 -O3 -Iffcl/include my_program.cpp
```

Passing `-Iffcl/include` is the whole integration. `src/ffcl.cpp` exists only to give the shared library target a translation unit and version symbol; a header consumer never compiles or links it. Add `-fopenmp -DTHREADS_ENABLED=true` to enable OpenMP loops; without those flags every helper runs sequentially.

Any contiguous random access buffer works directly, so you can pass memory you already hold without copying it into a `std::vector`:

```cpp
float*          points     = sensor_buffer;      // x0 y0 x1 y1 ... row-major
const std::size_t n_samples  = sensor_count;
const std::size_t n_features = 3;

auto indices = std::vector<std::size_t>(n_samples);
std::iota(indices.begin(), indices.end(), std::size_t{0});

float* const last = points + n_samples * n_features;

auto indexer = ffcl::datastruct::KDTree(indices.begin(), indices.end(),
                                        points, last, n_features);
```

Algorithms that take samples without an indexer follow the same convention, such as `kmeans.fit<ffcl::Lloyd>(points, last, n_features)`. Only the index array belongs to the library; your sample buffer stays in place.

Include `<ffcl.hpp>` for the entire library, or include one umbrella header for a single component: `<ffcl/kmeans.hpp>`, `<ffcl/dbscan.hpp>`, `<ffcl/hdbscan.hpp>`, `<ffcl/kmedoids.hpp>`, `<ffcl/search.hpp>`, `<ffcl/datastruct.hpp>`, or `<ffcl/common.hpp>`. Each header pulls in its own dependencies and nothing from `benchmark/` or `test/`.

Each example compiles standalone with its own umbrella header.

### KMeans

`Lloyd`, `Hamerly` (the default and faster variant), and KMeans++ initialization.

```cpp
#include <ffcl/kmeans.hpp>
#include <cstddef>
#include <iostream>
#include <vector>

int main() {
    using dType                  = float;
    const std::size_t n_features = 2;
    std::vector<dType> data      = {  // two tight blobs of four, row-major: x0 y0 x1 y1 ...
        0.0f, 0.0f, 0.1f, 0.0f, 0.0f, 0.1f, 0.1f, 0.1f,
        5.0f, 5.0f, 5.1f, 5.0f, 5.0f, 5.1f, 5.1f, 5.1f,
    };
    auto kmeans = ffcl::KMeans<dType>(2);
    kmeans.set_options(ffcl::KMeans<dType>::Options().n_init(10).max_iter(100));

    // k-means++ seeding, then Lloyd iterations
    kmeans.fit<ffcl::Lloyd>(data.begin(), data.end(), n_features);

    const auto labels = kmeans.predict(data.begin(), data.end(), n_features);
    for (std::size_t i = 0; i < labels.size(); ++i) std::cout << i << " -> " << labels[i] << '\n';
}
```

Swap `ffcl::Lloyd` for `ffcl::Hamerly` to use the variant using distance bounds: identical result with fewer distance computations per iteration.

### KMedoids

`FasterPAM` (default), `FasterMSC`, and `pam::build` for initial medoids. Each medoid is an actual input sample, so isolated outliers pull cluster centers far less than they do in KMeans, which suits noisy laser scans.

```cpp
#include <ffcl/kmedoids.hpp>
#include <cstddef>
#include <iostream>
#include <vector>

int main() {
    using dType                  = float;
    const std::size_t n_features = 2;
    std::vector<dType> data      = {
        0.0f, 0.0f, 0.1f, 0.0f, 0.0f, 0.1f, 0.1f, 0.1f,
        5.0f, 5.0f, 5.1f, 5.0f, 5.0f, 5.1f, 5.1f, 5.1f,
        9.0f, 0.0f,   // one outlier
    };
    auto kmedoids = ffcl::KMedoids<dType>(2);

    // the medoid indices, one per cluster
    const auto medoids = kmedoids.fit<ffcl::FasterPAM>(data.begin(), data.end(), n_features);
    for (const auto medoid : medoids) std::cout << "medoid " << medoid << '\n';

    const auto labels = kmedoids.predict(data.begin(), data.end(), n_features);
    for (std::size_t i = 0; i < labels.size(); ++i) std::cout << i << " -> " << labels[i] << '\n';
}
```

### Choosing the number of clusters

KMeans and KMedoids require `n_clusters` or `n_medoids` up front. When `k` is unknown, sweep candidate values and keep the one with the highest mean silhouette score. `silhouette()` returns per sample scores in `[-1, 1]`, and `get_average_silhouette()` reduces them to a single scalar.

```cpp
#include <ffcl/kmeans.hpp>
#include <ffcl/common/math/heuristics/SilhouetteMethod.hpp>
#include <cstddef>
#include <iostream>
#include <vector>

int main() {
    using dType                  = float;
    const std::size_t n_features = 2;
    std::vector<dType> data      = {
        0.0f, 0.0f, 0.1f, 0.0f, 0.0f, 0.1f, 0.1f, 0.1f,
        5.0f, 5.0f, 5.1f, 5.0f, 5.0f, 5.1f, 5.1f, 5.1f,
        9.0f, 9.0f, 9.1f, 9.0f, 9.0f, 9.1f, 9.1f, 9.1f,
    };

    std::size_t best_k     = 0;
    double      best_score = -2.0;

    for (std::size_t k = 2; k <= 6; ++k) {
        auto kmeans = ffcl::KMeans<dType>(k);
        kmeans.set_options(ffcl::KMeans<dType>::Options().n_init(10));
        kmeans.fit<ffcl::Lloyd>(data.begin(), data.end(), n_features);

        const auto labels = kmeans.predict(data.begin(), data.end(), n_features);

        const auto scores = ffcl::common::math::heuristics::silhouette(
            data.begin(), data.end(), n_features, labels.begin(), labels.end());
        const auto score =
            ffcl::common::math::heuristics::get_average_silhouette(scores.begin(), scores.end());

        std::cout << "k = " << k << "  silhouette " << score << '\n';

        if (score > best_score) {
            best_score = score;
            best_k     = k;
        }
    }
    std::cout << "best k = " << best_k << '\n';
}
```

The same loop works for `ffcl::KMedoids<dType>` with `fit<ffcl::FasterPAM>`. Two caveats apply: silhouette computes pairwise distances in O(n²), so subsample large inputs first, and it favors convex, well separated clusters like those from KMeans and KMedoids. DBSCAN and HDBSCAN derive cluster counts from density and should not be tuned with silhouette.

### DBSCAN

FFCL accelerates DBSCAN with a grid up to 3 features and switches automatically to tree traversal above 3 features. The two parameters are `radius` and `min_samples`, and `min_samples` excludes the query sample itself (the opposite of HDBSCAN's `k`).

```cpp
#include <ffcl/dbscan.hpp>
#include <ffcl/datastruct/tree/kdtree/KDTree.hpp>
#include <cstddef>
#include <iostream>
#include <numeric>
#include <vector>

int main() {
    using dType                  = float;
    const std::size_t n_features = 2;
    std::vector<dType> data      = {
        0.0f, 0.0f, 0.1f, 0.0f, 0.0f, 0.1f, 0.1f, 0.1f,
        5.0f, 5.0f, 5.1f, 5.0f, 5.0f, 5.1f, 5.1f, 5.1f,
        20.0f, 20.0f,  // isolated: noise
    };
    const std::size_t n_samples = data.size() / n_features;

    auto indices = std::vector<std::size_t>(n_samples);
    std::iota(indices.begin(), indices.end(), std::size_t{0});

    using IndexerType = ffcl::datastruct::KDTree<std::vector<std::size_t>::iterator,
                                                 std::vector<dType>::iterator>;
    auto indexer = IndexerType(indices.begin(), indices.end(), data.begin(), data.end(), n_features);

    auto dbscan = ffcl::DBSCAN<decltype(indexer)>();
    dbscan.set_options(ffcl::DBSCAN<decltype(indexer)>::Options().radius(1.0f).min_samples(2));

    const auto labels = dbscan.predict(std::move(indexer));
    for (std::size_t i = 0; i < labels.size(); ++i) std::cout << i << " -> " << labels[i] << '\n';
}
```

Label `0` is noise, and the two blobs become clusters `1` and `2`.

### HDBSCAN

HDBSCAN needs no radius parameter: it builds a density hierarchy and selects clusters by stability, controlled by `min_cluster_size` and `k_nearest_neighbors` (which sets the core distance).

```cpp
#include <ffcl/hdbscan.hpp>
#include <ffcl/datastruct/tree/kdtree/KDTree.hpp>
#include <cstddef>
#include <iostream>
#include <numeric>
#include <vector>

int main() {
    using dType                  = float;
    const std::size_t n_features = 2;
    std::vector<dType> data      = {
        0.0f, 0.0f, 0.1f, 0.0f, 0.0f, 0.1f, 0.1f, 0.1f,
        5.0f, 5.0f, 5.1f, 5.0f, 5.0f, 5.1f, 5.1f, 5.1f,
    };
    const std::size_t n_samples = data.size() / n_features;

    auto indices = std::vector<std::size_t>(n_samples);
    std::iota(indices.begin(), indices.end(), std::size_t{0});

    using IndexerType = ffcl::datastruct::KDTree<std::vector<std::size_t>::iterator,
                                                 std::vector<dType>::iterator>;
    auto indexer = IndexerType(indices.begin(), indices.end(), data.begin(), data.end(), n_features);

    auto hdbscan = ffcl::HDBSCAN<IndexerType>();
    hdbscan.set_options(typename ffcl::HDBSCAN<IndexerType>::Options()
                            .min_cluster_size(4)
                            .k_nearest_neighbors(2));

    const auto labels = hdbscan.predict(std::move(indexer));
    for (std::size_t i = 0; i < labels.size(); ++i) std::cout << i << " -> " << labels[i] << '\n';
}
```

### Minimum spanning tree

`make_tree` runs single tree Borůvka and `make_tree_2` runs dual tree Borůvka. Both compute the exact mutual reachability MST, and HDBSCAN uses `make_tree_2` because it runs several times faster.

```cpp
#include <ffcl/datastruct/graph/spanning_tree/BoruvkasAlgorithm.hpp>
#include <ffcl/datastruct/tree/kdtree/KDTree.hpp>
#include <cstddef>
#include <iostream>
#include <numeric>
#include <vector>

int main() {
    using dType                  = float;
    const std::size_t n_features = 2;
    std::vector<dType> data      = { 0.0f, 0.0f, 1.0f, 0.0f, 0.0f, 1.0f, 5.0f, 5.0f, 6.0f, 5.0f };
    const std::size_t n_samples  = data.size() / n_features;

    auto indices = std::vector<std::size_t>(n_samples);
    std::iota(indices.begin(), indices.end(), std::size_t{0});

    using IndexerType = ffcl::datastruct::KDTree<std::vector<std::size_t>::iterator,
                                                 std::vector<dType>::iterator>;
    auto indexer = IndexerType(indices.begin(), indices.end(), data.begin(), data.end(), n_features);

    auto boruvka = ffcl::BoruvkasAlgorithm<decltype(indexer)>();
    boruvka.set_options(typename ffcl::BoruvkasAlgorithm<decltype(indexer)>::Options()
                            .k_nearest_neighbors(3));

    const auto mst = boruvka.make_tree_2(std::move(indexer));
    for (const auto& [u, v, weight] : mst) std::cout << u << " - " << v << " : " << weight << '\n';
}
```

## Accuracy and precision

FFCL is templated on the value type and defaults to `float`. There is no tolerance and no precision guarantee: every comparison is exact in the instantiated type.

* Distances accumulate in the feature type. For `float` features a squared Euclidean distance is a `float` sum folded with `std::fma` for 1 to 4 features; for `double` features it is a `double` sum.
* DBSCAN tests `squared_distance < radius * radius`. The radius is squared in `double`, where a `float` radius and a `float` squared distance are both exact, so the test agrees with `distance < radius`, though a sample at `eps ± 1 ulp` can still land on either side.
* HDBSCAN takes its core distance from the kth neighbor distance of the same kernel. A point near the core distance boundary changes the mutual reachability weights of its edges and can change the resulting hierarchy.

In practice, a point at `eps ± 1 ulp` may classify as core, border, or noise depending on rounding, and the same sensitivity applies at the HDBSCAN core distance boundary. Switching between `float` and `double`, or changing compilers or optimization flags, can yield different cluster partitions because summation order is not fixed across builds. Output is not guaranteed to be bit reproducible across builds or architectures.

Use `double` when points sit close to the epsilon boundary or when `eps` comes from a flat knee on a k distance plot. When clusters are well separated relative to `eps`, `float` is sufficient and halves memory traffic.

## NaN and infinite input

Depth images, stereo disparity maps, and some LiDAR drivers emit NaN at invalid pixels and infinite coordinates at saturated pixels. Filtering NaN or infinite samples is the caller's responsibility; FFCL refuses to cluster them. Every entry point validates the input and throws `std::invalid_argument` with a message naming the contract, so invalid coordinates never crash, hang, or trigger undefined behavior:

```cpp
// a depth frame with invalid pixels: drop them first
std::vector<float> filtered;
for (std::size_t i = 0; i < points.size(); i += n_features) {
    bool finite = true;
    for (std::size_t f = 0; f < n_features; ++f) finite = finite && std::isfinite(points[i + f]);
    if (finite) filtered.insert(filtered.end(), points.begin() + i, points.begin() + i + n_features);
}
```

The validation inspects IEEE 754 exponent bits directly, so it keeps working even if a caller compiles with `-ffast-math` where `std::isfinite` may fold to a constant. It costs one linear pass over the sample buffer per call, which is negligible next to a tree build or MST. If a NaN coordinate enters the Borůvka loop, components stop merging and HDBSCAN never terminates.

## Sanitizers

`-DFFCL_SANITIZE=address,undefined` adds `-fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -g` to the library, tests, and benchmark. Without `-fno-sanitize-recover=all`, UBSan prints a message and keeps running; with it, any finding aborts the test immediately.

```sh
cmake -B test/build-asan -DMODE=gtest -DCMAKE_BUILD_TYPE=Release -DFFCL_SANITIZE=address,undefined .
cmake --build test/build-asan -j
ASAN_OPTIONS=detect_leaks=1 ctest --test-dir test/build-asan --output-on-failure
```

On 7 December 2026, a full run with g++ 11.4 and clang 19.1 under ASan, UBSan, and LeakSanitizer passed all 47 test targets plus a benchmark smoke path (every algorithm at `n = 1 000`, 2D, 1 and 6 threads) with zero suppressions. That pass uncovered and fixed two defects:

| Finding | Location | Fix |
| --- | --- | --- |
| LeakSanitizer: 10 752 bytes leaked, one block per query | `SmallVector` | The destructor called `clear()`, which only reset the size, so a vector that spilled to the heap never freed its block. The destructor and move assignment now release the heap allocation; every DBSCAN query with more than 16 neighbors leaked before this fix. |
| AddressSanitizer: `heap-buffer-overflow`, 4 byte read past a 12 byte allocation | `translate_right_range_to_origin` | The feature count came from the right range, so subtraction read past the end of the origin whenever the right range held more than one sample. The origin is now indexed modulo its own length. |

## Fuzzing

`fuzz/FuzzClustering.cpp` is an opt in, clang only libFuzzer target over the clustering entry points, so normal builds pay nothing for it:

```sh
cmake -B fuzz/build -DFFCL_FUZZ=ON -DCMAKE_CXX_COMPILER=clang++ .
cmake --build fuzz/build -j
./fuzz/build/ffcl_fuzz_clustering -max_total_time=300 fuzz/corpus fuzz/seeds
```

The harness decodes a small structured record (sample count, feature count, coordinates with reserved NaN and `±Inf` values, `eps`, `min_samples`, and `k`) to exercise degenerate inputs deliberately. It asserts invariants that must hold for every accepted input: one label per sample, every label in range, at most `n` clusters, and the DBSCAN connectivity property that two core points within `eps` carry the same label. `fuzz/seeds` stores 10 hand written seeds; `fuzz/corpus` accumulates coverage during runs and is gitignored.

A seven minute run (908 172 executions, 1 211 corpus entries, `-timeout=15`) found zero crashes, hangs, or invariant violations. Two bugs the fuzzer would have caught (an empty input `KMeans` segfault and the `HDBSCAN` NaN hang) were found earlier by degenerate input tests and fixed.

## Compiler flags and deployment

Release builds compile with `-O3` and leave `-march=native` off unless requested.

Passing `-Ofast` breaks floating point validation because it implies `-ffinite-math-only`, allowing the compiler to assume no NaN or infinite values exist. Under that assumption `std::isnan()` and `std::isfinite()` fold to constants and NaN checks silently stop firing. The regression test `DistancesTest.NaNPropagatesThroughTheSquaredEuclideanDistance` passes under `-O3` and fails under `-Ofast`.

Passing `-march=native` binds the binary to the build host CPU. A binary compiled that way on a workstation aborts with `SIGILL` at startup on an older or different processor such as a Jetson, Graviton, or field laptop. FFCL puts it behind `-DFFCL_NATIVE_ARCH=ON` (default `OFF`) so you enable it only when building on the target machine or matching the target `-march`.

### What the flags cost

Measured on the 2D, `n = 10 000` rows of [`benchmark/README.md`](benchmark/README.md), single threaded, median of three full runs, geometric mean over the 7 datasets, in milliseconds. `-O3 -march=native` isolates the `-Ofast` change, and the last column divides the `-O3` default by the old `-Ofast -march=native` build:

| Row | `-Ofast -march=native` | `-O3 -march=native` | `-O3` (default) | Default / old |
| --- | --- | --- | --- | --- |
| build | 0.739 | 0.638 | 0.684 | 0.93 |
| knn | 0.347 | 0.341 | 0.369 | 1.06 |
| radius | 0.944 | 0.957 | 1.036 | 1.10 |
| dbscan | 1.639 | 1.650 | 1.902 | 1.16 |
| mst k=2 | 15.361 | 15.874 | 16.716 | 1.09 |
| mst k=5 | 16.375 | 16.835 | 17.425 | 1.06 |
| mst k=10 | 15.343 | 15.256 | 16.053 | 1.05 |
| mst_single k=2 (n = 5 000) | 17.839 | 18.595 | 21.355 | 1.20 |
| dendrogram k=2 | 16.162 | 16.637 | 17.464 | 1.08 |
| condensed k=2 | 15.960 | 16.467 | 17.334 | 1.09 |
| hdbscan k=2 | 16.116 | 16.550 | 17.381 | 1.08 |
| hdbscan k=10 | 16.198 | 16.262 | 17.121 | 1.06 |
| kmeans | 2.906 | 3.618 | 4.438 | 1.53 |
| kmedoids (n = 5 000) | 175.901 | 177.169 | 177.390 | 1.01 |

The cost is uneven across workloads. The HDBSCAN family pays 4% to 9%, DBSCAN 16%, single tree MST 20%, radius search 10%, and kNN 6%, while tree construction is 7% faster. KMeans is the outlier at 53% slower because `-Ofast` lets the compiler reassociate and vectorize distance and centroid reductions that `-O3` must keep in IEEE rounding order; 25% of that gap comes from `-Ofast` and 23% from `-march=native`. When KMeans throughput matters more than NaN semantics, `-DFFCL_OPTIMIZATION_FLAGS=-Ofast` restores the faster build, and the caller must filter NaN or infinite samples before calling FFCL.

Six thread runs showed `±10%` scheduling noise between identical repeats; only KMeans (+34%) and single tree MST (+15%) regressed consistently, while every other workload stayed within noise. For robot deployments, build with the defaults or cross compile for the exact target `-march`, and never ship a `-march=native` binary off the machine that compiled it.

## ROS 2 and deployment

Ship with `RelWithDebInfo`, the standard colcon build type. It combines CMake's `-O2 -g` flags with this project's C++17 standard, warning flags, and `-fopenmp`. See [What the flags cost](#what-the-flags-cost) for the optimization level impact and [Compiler flags and deployment](#compiler-flags-and-deployment) for the NaN semantics behind `-O3`.

A plain CMake package in a colcon workspace needs a `package.xml` declaring `<build_type>cmake</build_type>`. Use `--packages-select` so `CMAKE_CXX_FLAGS` applies only to FFCL:

```sh
colcon build --packages-select ffcl --cmake-args \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DCMAKE_CXX_FLAGS="-D_GLIBCXX_ASSERTIONS -fstack-protector-strong -fPIE -ffp-contract=off" \
  -DCMAKE_EXE_LINKER_FLAGS="-pie -Wl,-z,relro,-z,now" \
  -DCMAKE_SHARED_LINKER_FLAGS="-Wl,-z,relro,-z,now"
```

| Flag | Purpose |
| --- | --- |
| `-D_GLIBCXX_ASSERTIONS` | Bounds and precondition checks in libstdc++ containers and views. |
| `-fstack-protector-strong` | Stack canary on every function with an array or a local variable whose address is taken. |
| `-fPIE -pie` | Position independent executable so ASLR applies to the node. |
| `-Wl,-z,relro,-z,now` | Full RELRO so the GOT is read only after relocation. |
| `-ffp-contract=off` | Disables FMA contraction so results match between x86 64 and aarch64; otherwise a last bit difference can flip a sample across `eps`. |

Target the deployment CPU explicitly when cross compiling; use `-march=native` only when building directly on the target hardware:

| Target | Flag |
| --- | --- |
| Jetson Orin (aarch64) | `-mcpu=cortex-a78ae` |
| Jetson Xavier (aarch64) | `-mcpu=carmel` |
| x86 64, target unknown | `-march=x86-64-v2` |
| x86 64, AVX2 known | `-march=x86-64-v3` |

On aarch64 the compiler flag is `-mcpu`. `x86-64-v2` covers x86 64 CPUs from the last decade, while `x86-64-v3` enables AVX2 and FMA, which vectorize the distance loops best.

Compiling with `-fno-exceptions` fails because FFCL throws `std::invalid_argument` on NaN or infinite input and when `n_medoids > n_samples`. Compiling with `-fno-rtti` works because the headers never use `typeid` or `dynamic_cast`.

Inside a ROS 2 `MultiThreadedExecutor`, OpenMP parallel regions spawn teams of `omp_get_max_threads()` threads on top of the executor's worker threads and oversubscribe the CPU. Keep `THREADS_ENABLED` at its default `OFF` when a node already runs concurrent callbacks. When OpenMP loops pay off, cap and pin the team:

```sh
OMP_NUM_THREADS=2 OMP_PROC_BIND=true OMP_PLACES=cores
```

Without `OMP_PROC_BIND` and `OMP_PLACES`, threads migrate across cores and the spin barrier at the end of each parallel region adds roughly 6 ms, matching the cost of the region itself. On Apple Silicon, cap `OMP_NUM_THREADS` at the Performance core count (for example `5` on Apple M3 Pro) to avoid Efficiency core barrier stalls, and set `KMP_BLOCKTIME=200` with Homebrew `libomp` (whose Darwin default is `0 ms`) so worker threads do not sleep between parallel regions.

`THREADS_ENABLED` uses directory scoped `add_definitions`, so it affects targets inside this project and does not propagate to downstream consumers. A downstream package that wants OpenMP loops must add the definition itself:

```cmake
target_compile_definitions(my_node PRIVATE THREADS_ENABLED=true)
```

Without that macro, the headers compile sequential helpers and create no OpenMP team regardless of `-fopenmp`.

Keep `-DFFCL_SANITIZE=address,undefined` in CI (see [Sanitizers](#sanitizers)); its runtime and memory overhead does not belong in robot deployment builds. `_GLIBCXX_ASSERTIONS` changes inline definitions in libstdc++ headers across the whole process, so every translation unit and prebuilt dependency linked into the same binary must agree on it.

## Limitations and TODO

| Area | Current limitation |
| --- | --- |
| Approximate search | Every query is exact, with no approximate kNN mode and no neighbor count cap. Dense clouds pay the full exact search cost. |
| Outlier scores and soft membership | No GLOSH outlier scores and no HDBSCAN membership probabilities. Every sample lands in a cluster or noise. |
| Temporal tracking | No incremental or streaming mode, no cluster ID persistence, no frame to frame association, and no tree reuse between frames. Every frame clusters from scratch. |
| Threading backend | OpenMP only, with no hook for an external executor or thread pool such as a ROS 2 callback group or TBB arena. Multi threaded nodes can oversubscribe cores, and static OpenMP barriers regress past the P core count on asymmetric CPUs. |
| Timing guarantees | No worst case runtime bound, time budget, or early cancellation. Dense planar surfaces such as walls or ground planes inflate DBSCAN neighbor counts and runtime; approximate nearest neighbor search would bound that cost and is unimplemented. |
| Frame memory reuse | The tree, buffers, and label vectors allocate on every call, which adds jitter to worst case tail latency more than to median latency. |
| Hardware and GPU coverage at robotics scale | Apple M3 Pro macOS arm64 is measured from 10k to 250k 3D points and across 7 real KITTI, nuScenes, and robotics scenes in [`benchmark_references/apple_m3_pro_robotics_scale.md`](benchmark_references/apple_m3_pro_robotics_scale.md). Linux x86 64 robotics scale sweeps, embedded and server aarch64 targets (Jetson, Graviton), hand tuned NEON kernels (loops currently rely on compiler auto vectorization), and GPU baselines remain open. |

## Requirements and caveats

| Topic | Requirement or behavior |
| --- | --- |
| Compiler and dependencies | C++17 compiler, with no external dependencies beyond the vendored `rapidjson` headers used for tree serialization. |
| OpenMP | The CMake target links OpenMP; the headers enable OpenMP loops only when `-DTHREADS_ENABLED=true` is defined. |
| Release flags | Release builds use `-O3` to preserve IEEE floating point semantics; `-DFFCL_NATIVE_ARCH=ON` adds `-march=native` (see [Compiler flags and deployment](#compiler-flags-and-deployment)). |
| NaN and infinite samples | NaN and infinite coordinates throw `std::invalid_argument` and are never clustered (see [NaN and infinite input](#nan-and-infinite-input)). |
| Neighbor count conventions | HDBSCAN `k` counts the sample itself: `k_nearest_neighbors(2)` is the distance to the nearest other sample, and `k = 1` gives all zero core distances. DBSCAN `min_samples` excludes the query sample because the query buffer already contains it. |
| Ranking metric | Floating point features rank by squared Euclidean distance; integral features rank by squared Manhattan distance. |
| Indexer ownership | `predict` takes the indexer by rvalue reference and consumes it. |
