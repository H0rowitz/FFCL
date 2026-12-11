# Robotics scale 3D point cloud benchmark on Apple M3 Pro

This suite compares FFCL against `clustering`, ArborX (`Kokkos::OpenMP` and `Serial`), `pdbscan` (Parlay), `wangyiqiu` HDBSCAN MST (Parlay), and `pico_tree` (`1t` baseline) across 779 serialized cells (0 errors or timeouts, 453.6 s total wall time) on Apple M3 Pro (5P + 6E, 11 cores, 18 GB unified memory; snapshot: `benchmark_references/snapshots/apple-m3-pro-robotics-scale.json`).

Related benchmark reports are in [`benchmark_references/apple_m3_pro_macos.md`](apple_m3_pro_macos.md) (10k multi dimension matrix on Apple M3 Pro), [`benchmark_references/README.md`](README.md) (Linux x86 64 matrix), and [`benchmark/README.md`](../benchmark/README.md) (FFCL cross platform summary).

Every `vs FFCL` ratio divides competitor `p50` by FFCL `p50`: values above `1.00×` mean FFCL is faster, and values below `1.00×` mean the competitor is faster. Frame budgets of 20 Hz (`p95 ≤ 50.0 ms`) and 10 Hz (`p95 ≤ 100.0 ms`) are checked strictly on `p95`.

## Headline summary

| area | measured result |
|---|---|
| Run integrity | 779/779 cells `ok` (`lidar` 501, `synthetic` 192, `synthetic_const_r` 16, `threads` 70); 0 errors or timeouts |
| Output parity | DBSCAN ARI 1.000000 (all 4 libraries on `synth_3d_10k`) and 0.999949 to 1.000000 (`kitti_000000_voxel15`); HDBSCAN ARI 0.998634 and 0.998947; MST total weight diff ≤ `7.64e-10` across all 11 datasets |
| LiDAR DBSCAN (`6t`) | FFCL wins 7/7 scenes (1.17× to 1.97× vs `pdbscan`, up to 50.84× vs `clustering`); 7/7 pass 20 Hz (max `p95` = 7.07 ms) |
| LiDAR full HDBSCAN (`6t`) | FFCL wins 7/7 scenes (1.75× to 3.42× vs `clustering`); 5/7 pass 20 Hz and 7/7 pass 10 Hz (vs `clustering` 4/7 at 20 Hz and 4/7 at 10 Hz) |
| LiDAR MST (`6t`) | FFCL wins 5/7 scenes (`wangyiqiu` wins 2 scenes with `n > 80k` at 0.79× and 0.91×, using 6.8× to 7.8× more RAM); FFCL passes 7/7 at 10 Hz |
| LiDAR `knn` and `radius` (`6t`) | FFCL wins 7/7 `knn` (1.90× to 3.35× vs `arborx`) and 7/7 `radius` (2.47× to 3.63× vs `arborx`); 7/7 pass 20 Hz on both; `pico_tree` wins 7/7 at `1t` |
| Synthetic 250k scaling (`6t`) | Constant density DBSCAN `α`: FFCL 1.266 vs `pdbscan` 1.006 (`pdbscan` wins at 250k: 79.79 vs 98.47 ms); fixed radius (`eps = 0.50 m`) DBSCAN `α`: FFCL 0.802 (26.52 ms, fastest overall) vs `clustering` 1.544 |
| M3 Pro `5P + 6E` peak threads | FFCL peaks at 5t (`dbscan`, `hdbscan`) and 6t (`mst`), then slows by 19.6% (`dbscan`) and 36.9% (`hdbscan`) at `10t`; `pdbscan` scales monotonically to 10t (4.03×) |

## Hardware and protocol

| parameter | specification |
|---|---|
| Machine / SoC | Apple M3 Pro (5P + 6E, 11 cores, 18 GB unified memory) |
| Operating system | macOS 26.6.2 (arm64) |
| Compiler and OpenMP runtime | AppleClang 21 + Homebrew libomp 23.1.6 |
| Threading environment | `OMP_PROC_BIND=true`, `OMP_PLACES=cores`, `KMP_BLOCKTIME=200`, `OMP_NUM_THREADS=<threads>`, `PARLAY_NUM_THREADS=<threads>` |
| Execution isolation | AC power; strictly serialized single process execution (one benchmark cell at a time) |
| Total measured cells | 779/779 `status=ok` (0 timeouts or errors; 453.6 s cumulative wall time) |
| Suite breakdown | `lidar`: 501, `synthetic`: 192, `synthetic_const_r`: 16, `threads`: 70 |
| Warmup and repetitions | `warmup = 1` across all cells; `lidar`: 7 (`n` from 82 656 to 115 384) and 10 (`n` from 10 585 to 64 598); `synthetic` and `synthetic_const_r`: 5 (`n` from 100 000 to 250 000) and 7 (`n` from 10 000 to 50 000); `threads`: 10 |
| Shared workload parameters | `min_pts = 5` (DBSCAN), `k = 5` (MST and HDBSCAN core distance), `min_cluster_size = 20` (condensed and HDBSCAN), `n_queries = 10 000` with `k = 10` (`knn`) and dataset `eps` (`radius`), `n_clusters = 8` and `max_iter = 100` (`kmeans`) |
| Frame budgets | 20 Hz (`p95 ≤ 50.0 ms`) and 10 Hz (`p95 ≤ 100.0 ms`), evaluated strictly on `p95` |

`kitti_000000_noground` appears in both `suite = "lidar"` (Track 2, threads `1`, `5`, and `6`) and `suite = "threads"` (Track 3, threads `1`, `2`, `4`, `5`, `6`, `8`, and `10`). Each track filters strictly by `suite` so both passes stay independent.

## Dataset inventory

All 11 datasets are stored as flat little endian `float32` `[x, y, z]` arrays (12 bytes per point, strictly finite). Neighbor statistics are sampled over 2 000 query points (`seed = 42`, `min_pts = 5`).

| track | dataset | `n` | `eps` (m) | `nbr_mean` | `nbr_p95` | clusters / noise | description |
|---|---|---:|---:|---:|---:|---:|---|
| synthetic | `synth_3d_10k` | 10 000 | 0.6000 (const r: 0.50) | 27.1 (const r: 16.8) | 69.0 (const r: 43.0) | 22 / 1 274 | Synthetic 3D outdoor robotics scene (n=10000, 60x60x4 m ROI): 20 anisotropic Gaussian objects (6 cars, 3 trucks, 6 pedestrians, 5 pillars; std 0.30 to 1.80 m) + 10% uniform background clutter, seed=42. |
| synthetic | `synth_3d_50k` | 50 000 | 0.3509 (const r: 0.50) | 29.9 (const r: 79.5) | 87.0 (const r: 223.1) | 51 / 6 985 | Synthetic 3D outdoor robotics scene (n=50000, 60x60x4 m ROI): 20 anisotropic Gaussian objects (6 cars, 3 trucks, 6 pedestrians, 5 pillars; std 0.30 to 1.80 m) + 10% uniform background clutter, seed=42. |
| synthetic | `synth_3d_100k` | 100 000 | 0.2785 (const r: 0.50) | 30.2 (const r: 157.6) | 84.0 (const r: 419.1) | 103 / 14 319 | Synthetic 3D outdoor robotics scene (n=100000, 60x60x4 m ROI): 20 anisotropic Gaussian objects (6 cars, 3 trucks, 6 pedestrians, 5 pillars; std 0.30 to 1.80 m) + 10% uniform background clutter, seed=42. |
| synthetic | `synth_3d_250k` | 250 000 | 0.2052 (const r: 0.50) | 31.9 (const r: 406.1) | 93.0 (const r: 1101.0) | 337 / 36 758 | Synthetic 3D outdoor robotics scene (n=250000, 60x60x4 m ROI): 20 anisotropic Gaussian objects (6 cars, 3 trucks, 6 pedestrians, 5 pillars; std 0.30 to 1.80 m) + 10% uniform background clutter, seed=42. |
| lidar | `kitti_000000_voxel15` | 19 401 | 0.50 | 35.6 | 76.0 | 160 / 889 | KITTI 000000 cloud with ground removed, voxel downsampled at 0.15 m (centroid per occupied voxel; 10 to 20 Hz ROS 2 perception density). |
| lidar | `kitti_000000_noground` | 64 598 | 0.50 | 316.1 | 800.0 | 180 / 828 | KITTI 000000 sweep with deterministic RANSAC ground plane removed (`z < -0.5 m` candidates, ±0.20 m band, retaining points above ground). |
| lidar | `kitti_000000_raw` | 115 384 | 0.50 | 276.0 | 735.1 | 244 / 1 031 | Full raw KITTI Velodyne HDL 64E sweep 000000 including ground plane (4x float32 xyzi to xyz). |
| lidar | `kitti_000002_noground` | 82 656 | 0.50 | 840.6 | 1850.0 | 100 / 631 | KITTI 000002 sweep (dense near field wall/foliage frame) with deterministic RANSAC ground plane removed (`z < -0.5 m` candidates, ±0.20 m band). |
| lidar | `nuscenes_n015_noground` | 10 585 | 0.50 | 15.8 | 64.0 | 219 / 3 448 | nuScenes 32 beam LiDAR sweep n015 (5x float32 xyzir to xyz) with ego roof/sensor self returns masked (`r_xy < 2.0 m`, 8526 pts incl. 3469 exact duplicates) and deterministic RANSAC ground plane removed (±0.20 m band). |
| lidar | `scene_05_crosswalk_dense` | 11 692 | 0.50 | 54.7 | 116.0 | 13 / 990 | PointProof `scene_05_urban_crosswalk_dense` (4x float32 xyzi, 24k raw pts with tilted ground plane) after deterministic RANSAC ground removal (±0.20 m band); recovers exact 13 GT foreground objects at `eps = 0.50 m`. |
| lidar | `scene_09_port_yard` | 14 737 | 0.50 | 28.7 | 62.1 | 11 / 1 306 | PointProof `scene_09_port_container_yard` (4x float32 xyzi, 30k raw pts with tilted ground plane) after deterministic RANSAC ground removal (±0.20 m band); recovers exact 11 GT foreground objects at `eps = 0.50 m`. |

## Cross library output parity

Full output labels and mutual reachability MST checksums were verified at `threads = 4` (`sklearn` ARI) on `kitti_000000_voxel15` (`n = 19 401`, `eps = 0.50 m`) and `synth_3d_10k` (`n = 10 000`, `eps = 0.60 m`).

### DBSCAN cluster and pairwise ARI parity

| dataset | library | clusters | noise (`%`) | ARI vs `ffcl` | ARI vs `clustering` | ARI vs `arborx` | ARI vs `pdbscan` |
|---|---|---:|---:|---:|---:|---:|---:|
| `kitti_000000_voxel15` | `ffcl` | 160 | 889 (4.58%) | 1.000000 | 1.000000 | 0.9999996 | 0.999949 |
|  | `clustering` | 160 | 889 (4.58%) | 1.000000 | 1.000000 | 0.9999996 | 0.999949 |
|  | `arborx` | 160 | 889 (4.58%) | 0.9999996 | 0.9999996 | 1.000000 | 0.999950 |
|  | `pdbscan` | 160 | 891 (4.59%) | 0.999949 | 0.999949 | 0.999950 | 1.000000 |
| `synth_3d_10k` | `ffcl` | 22 | 1 274 (12.74%) | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
|  | `clustering` | 22 | 1 274 (12.74%) | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
|  | `arborx` | 22 | 1 274 (12.74%) | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
|  | `pdbscan` | 22 | 1 274 (12.74%) | 1.000000 | 1.000000 | 1.000000 | 1.000000 |

`ffcl` and `clustering` match at ARI 1.000000 on both parity datasets, `arborx` matches at 1.000000 on `synth_3d_10k` and 0.9999996 on `kitti_000000_voxel15` (identical counts with one border point tie), and `pdbscan` matches at 1.000000 on `synth_3d_10k` and 0.999949 on `kitti_000000_voxel15` (891 vs 889 noise points from `float32` grid boundary rounding). Across all 15 DBSCAN runs at `6t` (11 datasets plus 4 fixed radius runs), `ffcl`, `clustering`, and `arborx` produce identical `(n_clusters, n_noise)` counts on 15/15 runs while `pdbscan` differs by at most 12 noise points (0.0048% of 250k).

### Full HDBSCAN output parity

| dataset | library | clusters | noise (`%`) | pairwise ARI (`ffcl` vs `clustering`) |
|---|---|---:|---:|---:|
| `kitti_000000_voxel15` | `ffcl` | 99 | 941 (4.85%) | **0.998634** |
|  | `clustering` | 100 | 958 (4.94%) |  |
| `synth_3d_10k` | `ffcl` | 22 | 640 (6.40%) | **0.998947** |
|  | `clustering` | 22 | 636 (6.36%) |  |

The 1 cluster and 0.04 to 0.09 percentage point noise differences come from equal weight MST merge tie breaking during EOM extraction; both datasets exceed ARI 0.9986.

### Mutual reachability MST total weight parity (`k = 5`)

| dataset | library | total Euclidean MRD weight | ratio vs `ffcl` | rel diff vs `ffcl` |
|---|---|---:|---:|---:|
| `kitti_000000_voxel15` | `ffcl` | 5453.451808 | 1.0000000000 | `0.00e+00` |
|  | `clustering` | 5453.451807 | 0.9999999998 | `1.83e-10` |
|  | `arborx` | 5453.451808 | 1.0000000000 | `0.00e+00` |
|  | `wangyiqiu` | 5453.451804 | 0.9999999993 | `7.33e-10` |
| `synth_3d_10k` | `ffcl` | 5611.533359 | 1.0000000000 | `0.00e+00` |
|  | `clustering` | 5611.533362 | 1.0000000005 | `5.35e-10` |
|  | `arborx` | 5611.533359 | 1.0000000000 | `0.00e+00` |
|  | `wangyiqiu` | 5611.533360 | 1.0000000002 | `1.78e-10` |

Across all 11 datasets at `6t` (up to 250k points), all four MST engines agree on total mutual reachability Euclidean weight within a maximum relative difference of `7.64e-10`.

## Real LiDAR and robotics scenes (6t, 5t, and 1t)

![Real LiDAR frame latency against 20 Hz and 10 Hz budgets on Apple M3 Pro](../docs/figures/fig_04_lidar_frame_budgets.svg)

Track 2 spans 7 perception point clouds at `eps = 0.50 m`: `kitti_000000_voxel15` (19 401 points, 0.15 m voxelized ROS 2 density), `kitti_000000_noground` (64 598 points, 316.1 mean neighbors), `kitti_000000_raw` (115 384 points, full unsegmented sweep including ground plane, run at `6t` and `1t`), `kitti_000002_noground` (82 656 points, dense near field wall and foliage frame with 840.6 mean and 1 850 p95 neighbors), `nuscenes_n015_noground` (10 585 points, 32 beam sweep), `scene_05_crosswalk_dense` (11 692 points, 13 foreground objects), and `scene_09_port_yard` (14 737 points, 11 foreground objects).

### Win counts and frame budget scorecard

| threads | workload | library | `p50` wins | 20 Hz (`p95 ≤ 50 ms`) | 10 Hz (`p95 ≤ 100 ms`) | worst `p95` (ms) | `vs FFCL` geomean (range) |
|---:|---|---|---:|---:|---:|---:|---|
| `6t` | `dbscan` | **ffcl** | 7/7 | 7/7 | 7/7 | 7.07 | 1.00× (ref) |
|  |  | pdbscan | 0/7 | 7/7 | 7/7 | 8.58 | 1.41× (1.17× to 1.97×) |
|  |  | arborx | 0/7 | 7/7 | 7/7 | 29.15 | 4.02× (2.03× to 5.53×) |
|  |  | clustering | 0/7 | 4/7 | 5/7 | 191.84 | 6.50× (1.29× to 50.84×) |
| `6t` | `mst` | **ffcl** | 5/7 | 4/7 | 7/7 | 88.87 | 1.00× (ref) |
|  |  | wangyiqiu | 2/7 | 5/7 | 7/7 | 65.80 | 1.17× (0.79× to 1.66×) |
|  |  | arborx | 0/7 | 4/7 | 5/7 | 141.25 | 2.17× (1.68× to 3.22×) |
|  |  | clustering | 0/7 | 4/7 | 4/7 | 163.62 | 2.69× (1.95× to 3.41×) |
| `6t` | `hdbscan` | **ffcl** | 7/7 | 5/7 | 7/7 | 97.46 | 1.00× (ref) |
|  |  | clustering | 0/7 | 4/7 | 4/7 | 182.50 | 2.45× (1.75× to 3.42×) |
| `6t` | `build` | ffcl | 0/7 | 7/7 | 7/7 | 5.26 | 1.00× (ref) |
|  |  | **arborx** | 7/7 | 7/7 | 7/7 | 2.72 | 0.59× (0.51× to 0.67×) |
| `6t` | `knn` | **ffcl** | 7/7 | 7/7 | 7/7 | 2.18 | 1.00× (ref) |
|  |  | arborx | 0/7 | 7/7 | 7/7 | 7.63 | 2.50× (1.90× to 3.35×) |
| `6t` | `radius` | **ffcl** | 7/7 | 7/7 | 7/7 | 20.30 | 1.00× (ref) |
|  |  | arborx | 0/7 | 5/7 | 7/7 | 59.86 | 2.86× (2.47× to 3.63×) |
| `6t` | `kmeans` | **ffcl** | 5/7 | 7/7 | 7/7 | 13.81 | 1.00× (ref) |
|  |  | clustering | 2/7 | 7/7 | 7/7 | 16.56 | 1.54× (0.86× to 3.11×) |
| `5t` | `dbscan` | **ffcl** | 6/6 | 6/6 | 6/6 | 4.18 | 1.00× (ref) |
|  |  | pdbscan | 0/6 | 6/6 | 6/6 | 5.36 | 1.57× (1.23× to 2.02×) |
|  |  | arborx | 0/6 | 6/6 | 6/6 | 15.92 | 3.64× (2.65× to 4.28×) |
|  |  | clustering | 0/6 | 4/6 | 5/6 | 212.10 | 6.16× (1.54× to 52.82×) |
| `5t` | `mst` | **ffcl** | 5/6 | 5/6 | 6/6 | 66.24 | 1.00× (ref) |
|  |  | wangyiqiu | 1/6 | 5/6 | 6/6 | 58.64 | 1.31× (0.94× to 1.78×) |
|  |  | arborx | 0/6 | 4/6 | 5/6 | 132.90 | 2.09× (1.55× to 2.96×) |
|  |  | clustering | 0/6 | 4/6 | 4/6 | 175.17 | 2.98× (2.32× to 4.33×) |
| `5t` | `hdbscan` | **ffcl** | 6/6 | 5/6 | 5/6 | 273.58 | 1.00× (ref) |
|  |  | clustering | 0/6 | 4/6 | 4/6 | 168.15 | 2.44× (1.10× to 3.88×) |
| `5t` | `build` | ffcl | 0/6 | 6/6 | 6/6 | 3.98 | 1.00× (ref) |
|  |  | **arborx** | 6/6 | 6/6 | 6/6 | 1.15 | 0.43× (0.30× to 0.83×) |
| `5t` | `knn` | **ffcl** | 6/6 | 6/6 | 6/6 | 2.45 | 1.00× (ref) |
|  |  | arborx | 0/6 | 6/6 | 6/6 | 6.61 | 1.99× (1.77× to 2.65×) |
| `5t` | `radius` | **ffcl** | 6/6 | 6/6 | 6/6 | 21.08 | 1.00× (ref) |
|  |  | arborx | 0/6 | 5/6 | 6/6 | 62.30 | 2.39× (1.65× to 3.47×) |
| `5t` | `kmeans` | **ffcl** | 6/6 | 6/6 | 6/6 | 5.01 | 1.00× (ref) |
|  |  | clustering | 0/6 | 6/6 | 6/6 | 6.22 | 1.57× (1.14× to 2.02×) |
| `1t` | `dbscan` | **ffcl** | 7/7 | 7/7 | 7/7 | 13.53 | 1.00× (ref) |
|  |  | pdbscan | 0/7 | 7/7 | 7/7 | 32.35 | 2.72× (2.31× to 3.23×) |
|  |  | arborx | 0/7 | 4/7 | 7/7 | 91.96 | 6.84× (4.51× to 11.00×) |
|  |  | clustering | 0/7 | 4/7 | 4/7 | 886.26 | 14.92× (3.10× to 145.64×) |
| `1t` | `mst` | **ffcl** | 6/7 | 4/7 | 4/7 | 283.60 | 1.00× (ref) |
|  |  | wangyiqiu | 1/7 | 4/7 | 4/7 | 250.81 | 1.24× (0.87× to 1.60×) |
|  |  | arborx | 0/7 | 2/7 | 4/7 | 490.96 | 2.19× (1.68× to 3.08×) |
|  |  | clustering | 0/7 | 1/7 | 4/7 | 555.70 | 2.89× (1.88× to 3.99×) |
| `1t` | `hdbscan` | **ffcl** | 7/7 | 4/7 | 4/7 | 304.63 | 1.00× (ref) |
|  |  | clustering | 0/7 | 1/7 | 4/7 | 620.59 | 2.72× (1.89× to 3.55×) |
| `1t` | `build` | ffcl | 1/7 | 7/7 | 7/7 | 5.25 | 1.00× (ref) |
|  |  | arborx | 2/7 | 7/7 | 7/7 | 5.53 | 0.86× (0.58× to 1.10×) |
|  |  | **pico_tree** | 4/7 | 7/7 | 7/7 | 4.40 | 0.75× (0.55× to 1.10×) |
| `1t` | `knn` | ffcl | 0/7 | 7/7 | 7/7 | 18.31 | 1.00× (ref) |
|  |  | arborx | 0/7 | 7/7 | 7/7 | 20.97 | 1.76× (1.39× to 2.38×) |
|  |  | **pico_tree** | 7/7 | 7/7 | 7/7 | 8.58 | 0.79× (0.65× to 0.91×) |
| `1t` | `radius` | ffcl | 0/7 | 6/7 | 7/7 | 92.15 | 1.00× (ref) |
|  |  | arborx | 0/7 | 4/7 | 4/7 | 267.70 | 2.34× (1.92× to 2.90×) |
|  |  | **pico_tree** | 7/7 | 6/7 | 7/7 | 58.37 | 0.63× (0.56× to 0.71×) |
| `1t` | `kmeans` | **ffcl** | 7/7 | 7/7 | 7/7 | 28.83 | 1.00× (ref) |
|  |  | clustering | 0/7 | 7/7 | 7/7 | 40.35 | 1.89× (1.43× to 2.51×) |

### Six threads across all 7 scenes

#### DBSCAN (`6t`, `eps = 0.50 m`, `min_pts = 5`)

| dataset | `n` | library | `p50` (ms) | `p95` (ms) | `max` (ms) | RSS (MB) | vs FFCL (`p50`) | RT budget (`p95`) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| `kitti_000000_voxel15` | 19 401 | **ffcl** | **2.35** | 2.71 | 2.83 | 15.4 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 3.23 | 3.52 | 3.63 | 14.8 | 1.37× | PASS 20Hz |
|  |  | arborx | 9.70 | 10.29 | 10.34 | 7.4 | 4.12× | PASS 20Hz |
|  |  | clustering | 6.37 | 6.75 | 6.76 | 9.0 | 2.71× | PASS 20Hz |
| `kitti_000000_noground` | 64 598 | **ffcl** | **4.10** | 5.09 | 5.32 | 21.1 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 4.81 | 5.09 | 5.09 | 35.5 | 1.17× | PASS 20Hz |
|  |  | arborx | 17.40 | 19.70 | 20.85 | 10.2 | 4.25× | PASS 20Hz |
|  |  | clustering | 54.18 | 55.85 | 56.55 | 104.3 | 13.22× | PASS 10Hz |
| `kitti_000000_raw` | 115 384 | **ffcl** | **6.81** | 7.07 | 7.14 | 28.2 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 8.05 | 8.58 | 8.64 | 61.3 | 1.18× | PASS 20Hz |
|  |  | arborx | 27.28 | 29.15 | 29.73 | 16.2 | 4.01× | PASS 20Hz |
|  |  | clustering | 102.47 | 114.37 | 116.61 | 174.7 | 15.05× | MISS |
| `kitti_000002_noground` | 82 656 | **ffcl** | **3.66** | 3.77 | 3.80 | 15.3 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 4.36 | 4.77 | 4.81 | 43.6 | 1.19× | PASS 20Hz |
|  |  | arborx | 20.25 | 20.97 | 21.11 | 13.6 | 5.53× | PASS 20Hz |
|  |  | clustering | 186.12 | 191.84 | 192.16 | 356.1 | 50.84× | MISS |
| `nuscenes_n015_noground` | 10 585 | **ffcl** | **1.98** | 2.47 | 2.50 | 15.8 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 2.83 | 3.27 | 3.30 | 10.2 | 1.43× | PASS 20Hz |
|  |  | arborx | 4.02 | 4.16 | 4.16 | 6.0 | 2.03× | PASS 20Hz |
|  |  | clustering | 2.56 | 3.01 | 3.12 | 5.5 | 1.29× | PASS 20Hz |
| `scene_05_crosswalk_dense` | 11 692 | **ffcl** | **1.01** | 1.11 | 1.11 | 9.2 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 1.99 | 2.20 | 2.21 | 9.6 | 1.97× | PASS 20Hz |
|  |  | arborx | 4.82 | 5.20 | 5.28 | 5.6 | 4.77× | PASS 20Hz |
|  |  | clustering | 4.54 | 4.67 | 4.73 | 7.6 | 4.50× | PASS 20Hz |
| `scene_09_port_yard` | 14 737 | **ffcl** | **1.58** | 1.71 | 1.71 | 14.2 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 2.76 | 3.06 | 3.10 | 12.3 | 1.75× | PASS 20Hz |
|  |  | arborx | 7.14 | 7.70 | 7.93 | 6.6 | 4.53× | PASS 20Hz |
|  |  | clustering | 4.88 | 4.98 | 4.99 | 6.7 | 3.10× | PASS 20Hz |

FFCL wins 7/7 scenes with `p95` from 1.11 to 7.07 ms, clearing the 50 ms (20 Hz) budget with 7.1× headroom on full unsegmented `kitti_000000_raw`. On the dense near field frame `kitti_000002_noground` (840.6 mean neighbors), FFCL finishes in 3.66 ms (15.3 MB RSS) against `clustering` at 186.12 ms (356.1 MB RSS), a 50.84× speedup at 23.3× lower peak memory.

#### Mutual reachability MST (`6t`, `k = 5`)

| dataset | `n` | library | `p50` (ms) | `p95` (ms) | `max` (ms) | RSS (MB) | vs FFCL (`p50`) | RT budget (`p95`) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| `kitti_000000_voxel15` | 19 401 | **ffcl** | **8.99** | 11.27 | 11.74 | 19.7 | 1.00× | PASS 20Hz |
|  |  | wangyiqiu | 14.90 | 15.34 | 15.36 | 160.8 | 1.66× | PASS 20Hz |
|  |  | arborx | 28.94 | 30.04 | 30.33 | 7.3 | 3.22× | PASS 20Hz |
|  |  | clustering | 27.20 | 28.31 | 28.98 | 6.6 | 3.02× | PASS 20Hz |
| `kitti_000000_noground` | 64 598 | **ffcl** | **41.45** | 71.03 | 88.54 | 46.3 | 1.00× | PASS 10Hz |
|  |  | wangyiqiu | 42.26 | 47.25 | 50.37 | 341.3 | 1.02× | PASS 20Hz |
|  |  | arborx | 92.43 | 94.46 | 94.90 | 19.8 | 2.23× | PASS 10Hz |
|  |  | clustering | 141.51 | 149.02 | 149.29 | 16.2 | 3.41× | MISS |
| `kitti_000000_raw` | 115 384 | ffcl | 82.39 | 88.87 | 90.18 | 61.3 | 1.00× | PASS 10Hz |
|  |  | **wangyiqiu** | **65.38** | 65.80 | 65.84 | 415.8 | 0.79× | PASS 10Hz |
|  |  | arborx | 138.28 | 141.25 | 141.92 | 27.4 | 1.68× | MISS |
|  |  | clustering | 161.00 | 163.62 | 163.93 | 26.2 | 1.95× | MISS |
| `kitti_000002_noground` | 82 656 | ffcl | 61.17 | 66.28 | 66.56 | 46.1 | 1.00× | PASS 10Hz |
|  |  | **wangyiqiu** | **55.95** | 57.21 | 57.30 | 359.0 | 0.91× | PASS 10Hz |
|  |  | arborx | 131.97 | 135.46 | 135.49 | 17.6 | 2.16× | MISS |
|  |  | clustering | 141.35 | 145.36 | 146.14 | 19.7 | 2.31× | MISS |
| `nuscenes_n015_noground` | 10 585 | **ffcl** | **5.85** | 6.81 | 6.97 | 10.9 | 1.00× | PASS 20Hz |
|  |  | wangyiqiu | 7.91 | 8.19 | 8.25 | 114.6 | 1.35× | PASS 20Hz |
|  |  | arborx | 10.86 | 11.33 | 11.52 | 6.0 | 1.86× | PASS 20Hz |
|  |  | clustering | 16.68 | 16.94 | 16.95 | 4.8 | 2.85× | PASS 20Hz |
| `scene_05_crosswalk_dense` | 11 692 | **ffcl** | **6.79** | 7.83 | 8.42 | 12.8 | 1.00× | PASS 20Hz |
|  |  | wangyiqiu | 9.20 | 9.39 | 9.39 | 122.2 | 1.36× | PASS 20Hz |
|  |  | arborx | 14.12 | 14.47 | 14.60 | 6.3 | 2.08× | PASS 20Hz |
|  |  | clustering | 17.85 | 19.34 | 20.17 | 5.0 | 2.63× | PASS 20Hz |
| `scene_09_port_yard` | 14 737 | **ffcl** | **8.27** | 9.25 | 9.90 | 14.7 | 1.00× | PASS 20Hz |
|  |  | wangyiqiu | 10.87 | 11.07 | 11.10 | 133.1 | 1.32× | PASS 20Hz |
|  |  | arborx | 18.82 | 19.31 | 19.41 | 6.0 | 2.28× | PASS 20Hz |
|  |  | clustering | 24.07 | 39.34 | 51.64 | 7.0 | 2.91× | PASS 20Hz |

FFCL wins 5/7 scenes and clears 10 Hz on 7/7 (4/7 at 20 Hz). On `kitti_000000_noground`, FFCL `p50` is 41.45 ms, while one run spiked to 88.54 ms and pulled `p95` to 71.03 ms (compare Track 3 at `6t` with `p95 = 42.07 ms`, and `5t` below with `p95 = 39.34 ms`). On the two largest clouds (`n > 80k`), `wangyiqiu` is faster in median latency, taking 65.38 vs 82.39 ms (0.79×) on `kitti_000000_raw` and 55.95 vs 61.17 ms (0.91×) on `kitti_000002_noground`, while using 6.79× to 7.79× more RAM (415.8 MB and 359.0 MB) and producing no condensed tree or flat labels.

#### Full HDBSCAN (`6t`, `k = 5`, `min_cluster_size = 20`)

| dataset | `n` | FFCL `p50` / `p95` / `max` (ms) | FFCL RSS (MB) | FFCL RT (`p95`) | `clustering` `p50` / `p95` / `max` (ms) | `clustering` RSS (MB) | `clustering` RT (`p95`) | `clustering` / FFCL |
|---|---:|---|---:|---|---|---:|---|---:|
| `kitti_000000_voxel15` | 19 401 | **10.23 / 11.46 / 11.94** | 18.6 | PASS 20Hz | 28.03 / 29.02 / 29.51 | 8.0 | PASS 20Hz | 2.74× |
| `kitti_000000_noground` | 64 598 | **43.10 / 49.59 / 52.40** | 52.2 | PASS 20Hz | 147.37 / 158.60 / 165.94 | 16.9 | MISS | 3.42× |
| `kitti_000000_raw` | 115 384 | **93.58 / 97.46 / 97.66** | 66.0 | PASS 10Hz | 163.78 / 182.50 / 190.19 | 36.8 | MISS | 1.75× |
| `kitti_000002_noground` | 82 656 | **71.72 / 79.67 / 80.62** | 65.8 | PASS 10Hz | 148.79 / 159.94 / 161.95 | 20.5 | MISS | 2.07× |
| `nuscenes_n015_noground` | 10 585 | **6.24 / 7.32 / 7.85** | 14.6 | PASS 20Hz | 16.45 / 16.77 / 16.92 | 5.9 | PASS 20Hz | 2.63× |
| `scene_05_crosswalk_dense` | 11 692 | **7.81 / 8.78 / 8.84** | 16.7 | PASS 20Hz | 18.31 / 18.78 / 18.81 | 6.0 | PASS 20Hz | 2.34× |
| `scene_09_port_yard` | 14 737 | **9.69 / 11.67 / 12.44** | 15.5 | PASS 20Hz | 24.40 / 25.13 / 25.28 | 6.8 | PASS 20Hz | 2.52× |

FFCL sweeps 7/7 scenes (1.75× to 3.42×, geomean 2.45×), passing 20 Hz on 5/7 scenes (including `kitti_000000_noground`, 64 598 points, at `p95 = 49.59 ms`) and 10 Hz on 7/7 scenes (including `kitti_000000_raw`, 115 384 points, at `p95 = 97.46 ms`). `clustering` misses the 10 Hz budget on all three large KITTI scenes (`p95` from 158.60 to 182.50 ms).

#### HDBSCAN cumulative stage breakdown (`6t`)

| dataset | FFCL `mst` / `dend` / `cond` / `hdbscan` `p50` (ms) | `clustering` `mst` / `dend` / `cond` / `hdbscan` `p50` (ms) | `wangyiqiu` `mst` / `dend` `p50` (ms) | `arborx` `mst` / `dend` `p50` (ms) |
|---|---|---|---|---|
| `kitti_000000_voxel15` | 8.99 / 10.08 / 10.18 / 10.23 | 27.20 / 27.47 / 28.00 / 28.03 | 14.90 / 15.75 | 28.94 / 30.24 |
| `kitti_000000_noground` | 41.45 / 44.26 / 48.23 / 43.10 | 141.51 / 157.63 / 160.90 / 147.37 | 42.26 / 50.47 | 92.43 / 102.44 |
| `kitti_000000_raw` | 82.39 / 97.03 / 94.18 / 93.58 | 161.00 / 164.89 / 177.08 / 163.78 | 65.38 / 70.75 | 138.28 / 146.80 |
| `kitti_000002_noground` | 61.17 / 66.80 / 98.78 / 71.72 | 141.35 / 140.12 / 148.64 / 148.79 | 55.95 / 59.23 | 131.97 / 140.07 |
| `nuscenes_n015_noground` | 5.85 / 5.98 / 5.97 / 6.24 | 16.68 / 15.94 / 16.13 / 16.45 | 7.91 / 8.24 | 10.86 / 11.49 |
| `scene_05_crosswalk_dense` | 6.79 / 7.39 / 7.39 / 7.81 | 17.85 / 17.93 / 18.21 / 18.31 | 9.20 / 9.60 | 14.12 / 14.74 |
| `scene_09_port_yard` | 8.27 / 9.16 / 12.28 / 9.69 | 24.07 / 24.10 / 34.01 / 24.40 | 10.87 / 11.65 | 18.82 / 19.42 |

#### Spatial index primitives and KMeans (`6t`)

Index `build` (`6t`):

| dataset | `n` | FFCL `p50` / `p95` / `max` (ms) | FFCL RSS (MB) | FFCL RT (`p95`) | `arborx` `p50` / `p95` / `max` (ms) | `arborx` RSS (MB) | `arborx` RT (`p95`) | `arborx` / FFCL |
|---|---:|---|---:|---|---|---:|---|---:|
| `kitti_000000_voxel15` | 19 401 | 0.83 / 0.91 / 0.96 | 2.5 | PASS 20Hz | **0.53 / 0.68 / 0.76** | 6.4 | PASS 20Hz | 0.64× |
| `kitti_000000_noground` | 64 598 | 2.76 / 2.93 / 2.97 | 3.5 | PASS 20Hz | **1.51 / 1.56 / 1.57** | 9.3 | PASS 20Hz | 0.55× |
| `kitti_000000_raw` | 115 384 | 5.06 / 5.26 / 5.28 | 4.6 | PASS 20Hz | **2.58 / 2.72 / 2.75** | 14.5 | PASS 20Hz | 0.51× |
| `kitti_000002_noground` | 82 656 | 3.59 / 3.82 / 3.90 | 3.8 | PASS 20Hz | **2.10 / 2.28 / 2.30** | 15.0 | PASS 20Hz | 0.59× |
| `nuscenes_n015_noground` | 10 585 | 0.66 / 0.97 / 1.04 | 2.5 | PASS 20Hz | **0.44 / 0.50 / 0.51** | 4.0 | PASS 20Hz | 0.67× |
| `scene_05_crosswalk_dense` | 11 692 | 0.66 / 0.82 / 0.85 | 2.3 | PASS 20Hz | **0.44 / 0.45 / 0.46** | 4.0 | PASS 20Hz | 0.67× |
| `scene_09_port_yard` | 14 737 | 0.95 / 1.06 / 1.09 | 2.4 | PASS 20Hz | **0.52 / 0.53 / 0.53** | 4.4 | PASS 20Hz | 0.55× |

Batch `knn` (`6t`, 10 000 queries, `k = 10`, from built tree):

| dataset | `n` | FFCL `p50` / `p95` / `max` (ms) | FFCL RSS (MB) | FFCL RT (`p95`) | `arborx` `p50` / `p95` / `max` (ms) | `arborx` RSS (MB) | `arborx` RT (`p95`) | `arborx` / FFCL |
|---|---:|---|---:|---|---|---:|---|---:|
| `kitti_000000_voxel15` | 19 401 | **1.46 / 1.56 / 1.59** | 3.0 | PASS 20Hz | 4.33 / 4.60 / 4.62 | 7.6 | PASS 20Hz | 2.96× |
| `kitti_000000_noground` | 64 598 | **1.88 / 1.94 / 1.94** | 4.4 | PASS 20Hz | 4.49 / 4.72 / 4.77 | 11.2 | PASS 20Hz | 2.39× |
| `kitti_000000_raw` | 115 384 | **2.13 / 2.17 / 2.18** | 5.8 | PASS 20Hz | 4.04 / 4.12 / 4.13 | 16.1 | PASS 20Hz | 1.90× |
| `kitti_000002_noground` | 82 656 | **2.14 / 2.18 / 2.19** | 4.8 | PASS 20Hz | 4.95 / 5.09 / 5.13 | 12.8 | PASS 20Hz | 2.31× |
| `nuscenes_n015_noground` | 10 585 | **1.30 / 1.41 / 1.41** | 2.7 | PASS 20Hz | 4.37 / 7.63 / 9.29 | 6.9 | PASS 20Hz | 3.35× |
| `scene_05_crosswalk_dense` | 11 692 | **1.60 / 1.66 / 1.68** | 2.7 | PASS 20Hz | 3.84 / 4.21 / 4.31 | 7.0 | PASS 20Hz | 2.40× |
| `scene_09_port_yard` | 14 737 | **1.56 / 1.64 / 1.65** | 2.8 | PASS 20Hz | 3.81 / 3.85 / 3.85 | 5.9 | PASS 20Hz | 2.44× |

Batch `radius` (`6t`, 10 000 queries, `eps = 0.50 m`, from built tree):

| dataset | `n` | FFCL `p50` / `p95` / `max` (ms) | FFCL RSS (MB) | FFCL RT (`p95`) | `arborx` `p50` / `p95` / `max` (ms) | `arborx` RSS (MB) | `arborx` RT (`p95`) | `arborx` / FFCL |
|---|---:|---|---:|---|---|---:|---|---:|
| `kitti_000000_voxel15` | 19 401 | **2.38 / 2.57 / 2.64** | 3.5 | PASS 20Hz | 8.65 / 9.48 / 9.52 | 8.0 | PASS 20Hz | 3.63× |
| `kitti_000000_noground` | 64 598 | **8.73 / 10.16 / 10.80** | 5.1 | PASS 20Hz | 25.56 / 52.28 / 56.76 | 21.9 | PASS 10Hz | 2.93× |
| `kitti_000000_raw` | 115 384 | **8.36 / 8.92 / 9.03** | 6.5 | PASS 20Hz | 21.02 / 22.97 / 23.21 | 25.8 | PASS 20Hz | 2.52× |
| `kitti_000002_noground` | 82 656 | **19.52 / 20.30 / 20.34** | 5.6 | PASS 20Hz | 57.59 / 59.86 / 60.04 | 43.8 | PASS 10Hz | 2.95× |
| `nuscenes_n015_noground` | 10 585 | **1.19 / 1.43 / 1.51** | 3.0 | PASS 20Hz | 3.18 / 3.43 / 3.55 | 5.7 | PASS 20Hz | 2.66× |
| `scene_05_crosswalk_dense` | 11 692 | **3.30 / 3.44 / 3.46** | 3.3 | PASS 20Hz | 8.14 / 8.95 / 9.40 | 6.9 | PASS 20Hz | 2.47× |
| `scene_09_port_yard` | 14 737 | **2.10 / 2.24 / 2.26** | 3.3 | PASS 20Hz | 6.34 / 6.98 / 7.00 | 7.1 | PASS 20Hz | 3.02× |

`kmeans` (`6t`, `n_clusters = 8`, `max_iter = 100`):

| dataset | `n` | FFCL `p50` / `p95` / `max` (ms) | FFCL RSS (MB) | FFCL RT (`p95`) | `clustering` `p50` / `p95` / `max` (ms) | `clustering` RSS (MB) | `clustering` RT (`p95`) | `clustering` / FFCL |
|---|---:|---|---:|---|---|---:|---|---:|
| `kitti_000000_voxel15` | 19 401 | **1.24 / 1.66 / 1.71** | 2.9 | PASS 20Hz | 2.10 / 2.22 / 2.26 | 4.9 | PASS 20Hz | 1.69× |
| `kitti_000000_noground` | 64 598 | 4.19 / 7.07 / 7.35 | 5.1 | PASS 20Hz | **3.61 / 3.72 / 3.76** | 8.5 | PASS 20Hz | 0.86× |
| `kitti_000000_raw` | 115 384 | **9.57 / 13.81 / 14.67** | 7.2 | PASS 20Hz | 16.38 / 16.56 / 16.60 | 12.7 | PASS 20Hz | 1.71× |
| `kitti_000002_noground` | 82 656 | 7.23 / 9.41 / 9.87 | 5.9 | PASS 20Hz | **7.08 / 7.11 / 7.11** | 10.0 | PASS 20Hz | 0.98× |
| `nuscenes_n015_noground` | 10 585 | **0.88 / 1.05 / 1.11** | 2.6 | PASS 20Hz | 2.14 / 2.39 / 2.44 | 4.1 | PASS 20Hz | 2.44× |
| `scene_05_crosswalk_dense` | 11 692 | **0.59 / 0.65 / 0.67** | 2.6 | PASS 20Hz | 1.83 / 1.97 / 2.01 | 4.2 | PASS 20Hz | 3.11× |
| `scene_09_port_yard` | 14 737 | **1.01 / 1.31 / 1.32** | 3.0 | PASS 20Hz | 1.12 / 1.19 / 1.22 | 4.5 | PASS 20Hz | 1.10× |

ArborX's parallel BVH wins 7/7 on `build` (0.51× to 0.67× of FFCL's single threaded KDTree build), while FFCL wins 7/7 on `knn` (1.90× to 3.35×) and 7/7 on `radius` (2.47× to 3.63×) with up to 7.8× lower peak RSS on dense radius batches. On `kmeans` at `6t`, FFCL wins 5/7 scenes while `clustering` edges FFCL on `kitti_000000_noground` (0.86×) and `kitti_000002_noground` (0.98×) because M3 Pro's 6th OpenMP worker lands on an Efficiency core.

### Five threads on Apple M3 Pro P cores (6 scenes excluding raw KITTI)

Pinning to the 5 Performance cores (`5t`, excluding Efficiency cores) isolates OpenMP barrier sensitivity on Apple Silicon:

| workload | dataset | FFCL `5t` `p50` / `p95` / `max` (ms) | FFCL `5t` RSS | `5t` vs `6t` (`p50`) | FFCL `5t` RT | best competitor at `5t` (`p50` / `p95` / `max` ms, RSS, `vs FFCL`, RT) |
|---|---|---:|---:|---:|---|---|
| `dbscan` | `kitti_000000_voxel15` | 2.30 / 2.58 / 2.66 | 14.4 MB | 2.4% faster | PASS 20Hz | `pdbscan` (3.27 / 3.65 / 3.77, 14.8 MB, 1.43×, PASS 20Hz) |
|  | `kitti_000000_noground` | 4.01 / 4.18 / 4.24 | 17.5 MB | 2.2% faster | PASS 20Hz | `pdbscan` (4.93 / 5.36 / 5.58, 35.3 MB, 1.23×, PASS 20Hz) |
|  | `kitti_000002_noground` | 3.63 / 3.78 / 3.82 | 15.3 MB | 0.9% faster | PASS 20Hz | `pdbscan` (4.60 / 5.29 / 5.45, 43.1 MB, 1.27×, PASS 20Hz) |
|  | `nuscenes_n015_noground` | 1.71 / 2.26 / 2.39 | 9.6 MB | 13.7% faster | PASS 20Hz | `clustering` (2.63 / 3.02 / 3.06, 5.0 MB, 1.54×, PASS 20Hz) |
|  | `scene_05_crosswalk_dense` | 0.96 / 1.06 / 1.11 | 9.3 MB | 5.0% faster | PASS 20Hz | `pdbscan` (1.83 / 2.08 / 2.10, 9.1 MB, 1.91×, PASS 20Hz) |
|  | `scene_09_port_yard` | 1.41 / 1.51 / 1.52 | 9.3 MB | 10.6% faster | PASS 20Hz | `pdbscan` (2.85 / 3.03 / 3.11, 11.8 MB, 2.02×, PASS 20Hz) |
| `mst` | `kitti_000000_voxel15` | 8.92 / 9.03 / 9.07 | 14.4 MB | 0.8% faster | PASS 20Hz | `wangyiqiu` (15.84 / 16.84 / 16.95, 148.5 MB, 1.78×, PASS 20Hz) |
|  | `kitti_000000_noground` | 37.03 / 39.34 / 40.36 | 26.8 MB | 10.6% faster | PASS 20Hz | `wangyiqiu` (45.46 / 47.79 / 48.48, 327.1 MB, 1.23×, PASS 20Hz) |
|  | `kitti_000002_noground` | 60.74 / 66.24 / 67.81 | 52.6 MB | 0.7% faster | PASS 10Hz | `wangyiqiu` (56.92 / 58.64 / 59.04, 339.9 MB, 0.94×, PASS 10Hz) |
|  | `nuscenes_n015_noground` | 5.92 / 6.57 / 6.75 | 8.8 MB | 1.3% slower | PASS 20Hz | `wangyiqiu` (7.63 / 8.06 / 8.14, 102.6 MB, 1.29×, PASS 20Hz) |
|  | `scene_05_crosswalk_dense` | 6.82 / 6.85 / 6.85 | 7.6 MB | 0.5% slower | PASS 20Hz | `wangyiqiu` (9.28 / 9.71 / 9.81, 110.3 MB, 1.36×, PASS 20Hz) |
|  | `scene_09_port_yard` | 8.17 / 8.18 / 8.18 | 8.6 MB | 1.2% faster | PASS 20Hz | `wangyiqiu` (11.33 / 11.64 / 11.67, 120.9 MB, 1.39×, PASS 20Hz) |
| `hdbscan` | `kitti_000000_voxel15` | 10.49 / 10.88 / 10.89 | 16.0 MB | 2.5% slower | PASS 20Hz | `clustering` (29.09 / 29.32 / 29.38, 7.7 MB, 2.77×, PASS 20Hz) |
|  | `kitti_000000_noground` | 40.88 / 43.04 / 43.19 | 33.1 MB | 5.1% faster | PASS 20Hz | `clustering` (158.60 / 159.55 / 159.80, 15.9 MB, 3.88×, MISS) |
|  | `kitti_000002_noground` | 135.86 / 273.58 / 284.32 | 65.7 MB | 89.4% slower | MISS | `clustering` (149.98 / 168.15 / 169.73, 26.4 MB, 1.10×, MISS) |
|  | `nuscenes_n015_noground` | 6.60 / 6.63 / 6.64 | 8.5 MB | 5.7% slower | PASS 20Hz | `clustering` (17.31 / 18.60 / 18.75, 5.7 MB, 2.62×, PASS 20Hz) |
|  | `scene_05_crosswalk_dense` | 7.69 / 7.73 / 7.74 | 8.6 MB | 1.5% faster | PASS 20Hz | `clustering` (18.77 / 21.29 / 21.69, 5.9 MB, 2.44×, PASS 20Hz) |
|  | `scene_09_port_yard` | 10.14 / 12.79 / 13.42 | 14.5 MB | 4.6% slower | PASS 20Hz | `clustering` (28.01 / 35.15 / 35.78, 6.9 MB, 2.76×, PASS 20Hz) |
| `build` | `kitti_000000_voxel15` | 0.80 / 0.91 / 0.96 | 2.5 MB | 3.0% faster | PASS 20Hz | `arborx` (0.35 / 0.42 / 0.44, 4.8 MB, 0.44×, PASS 20Hz) |
|  | `kitti_000000_noground` | 2.80 / 3.01 / 3.10 | 3.5 MB | 1.5% slower | PASS 20Hz | `arborx` (0.91 / 0.94 / 0.95, 9.3 MB, 0.33×, PASS 20Hz) |
|  | `kitti_000002_noground` | 3.78 / 3.98 / 3.99 | 3.9 MB | 5.3% slower | PASS 20Hz | `arborx` (1.13 / 1.15 / 1.16, 11.1 MB, 0.30×, PASS 20Hz) |
|  | `nuscenes_n015_noground` | 0.59 / 0.68 / 0.70 | 2.2 MB | 10.5% faster | PASS 20Hz | `arborx` (0.49 / 0.57 / 0.61, 4.7 MB, 0.83×, PASS 20Hz) |
|  | `scene_05_crosswalk_dense` | 0.68 / 0.81 / 0.85 | 2.3 MB | 2.7% slower | PASS 20Hz | `arborx` (0.32 / 0.32 / 0.32, 4.0 MB, 0.46×, PASS 20Hz) |
|  | `scene_09_port_yard` | 0.94 / 1.04 / 1.05 | 2.4 MB | 0.8% faster | PASS 20Hz | `arborx` (0.34 / 0.36 / 0.36, 4.3 MB, 0.37×, PASS 20Hz) |
| `knn` | `kitti_000000_voxel15` | 1.65 / 1.80 / 1.88 | 2.9 MB | 12.4% slower | PASS 20Hz | `arborx` (4.37 / 4.46 / 4.47, 6.3 MB, 2.65×, PASS 20Hz) |
|  | `kitti_000000_noground` | 2.12 / 2.22 / 2.22 | 4.3 MB | 12.9% slower | PASS 20Hz | `arborx` (4.05 / 4.21 / 4.31, 9.9 MB, 1.91×, PASS 20Hz) |
|  | `kitti_000002_noground` | 2.41 / 2.45 / 2.47 | 4.8 MB | 12.8% slower | PASS 20Hz | `arborx` (4.61 / 6.61 / 7.10, 11.5 MB, 1.91×, PASS 20Hz) |
|  | `nuscenes_n015_noground` | 1.52 / 1.73 / 1.81 | 2.6 MB | 17.0% slower | PASS 20Hz | `arborx` (2.70 / 3.04 / 3.18, 6.4 MB, 1.77×, PASS 20Hz) |
|  | `scene_05_crosswalk_dense` | 1.83 / 1.90 / 1.92 | 2.7 MB | 14.6% slower | PASS 20Hz | `arborx` (3.53 / 3.65 / 3.69, 5.7 MB, 1.92×, PASS 20Hz) |
|  | `scene_09_port_yard` | 1.76 / 1.83 / 1.85 | 2.8 MB | 12.8% slower | PASS 20Hz | `arborx` (3.32 / 3.48 / 3.54, 5.8 MB, 1.89×, PASS 20Hz) |
| `radius` | `kitti_000000_voxel15` | 2.55 / 2.78 / 2.82 | 3.3 MB | 7.0% slower | PASS 20Hz | `arborx` (8.86 / 9.36 / 9.39, 7.8 MB, 3.47×, PASS 20Hz) |
|  | `kitti_000000_noground` | 9.59 / 9.88 / 9.92 | 4.9 MB | 9.9% slower | PASS 20Hz | `arborx` (23.17 / 23.93 / 24.36, 21.6 MB, 2.42×, PASS 20Hz) |
|  | `kitti_000002_noground` | 20.46 / 21.08 / 21.13 | 5.5 MB | 4.8% slower | PASS 20Hz | `arborx` (61.75 / 62.30 / 62.45, 43.8 MB, 3.02×, PASS 10Hz) |
|  | `nuscenes_n015_noground` | 1.70 / 2.03 / 2.09 | 3.0 MB | 42.0% slower | PASS 20Hz | `arborx` (2.80 / 3.47 / 3.70, 5.6 MB, 1.65×, PASS 20Hz) |
|  | `scene_05_crosswalk_dense` | 3.65 / 3.88 / 3.97 | 3.1 MB | 10.6% slower | PASS 20Hz | `arborx` (7.29 / 7.32 / 7.33, 6.6 MB, 2.00×, PASS 20Hz) |
|  | `scene_09_port_yard` | 2.33 / 2.91 / 3.00 | 3.3 MB | 11.0% slower | PASS 20Hz | `arborx` (5.27 / 5.30 / 5.31, 5.8 MB, 2.26×, PASS 20Hz) |
| `kmeans` | `kitti_000000_voxel15` | 0.93 / 1.32 / 1.34 | 2.9 MB | 25.1% faster | PASS 20Hz | `clustering` (1.48 / 1.76 / 1.96, 4.8 MB, 1.58×, PASS 20Hz) |
|  | `kitti_000000_noground` | 2.59 / 3.68 / 3.88 | 4.1 MB | 38.2% faster | PASS 20Hz | `clustering` (2.96 / 3.10 / 3.13, 8.4 MB, 1.14×, PASS 20Hz) |
|  | `kitti_000002_noground` | 3.46 / 5.01 / 5.06 | 4.5 MB | 52.1% faster | PASS 20Hz | `clustering` (5.82 / 6.22 / 6.24, 9.9 MB, 1.68×, PASS 20Hz) |
|  | `nuscenes_n015_noground` | 0.72 / 0.99 / 1.10 | 2.6 MB | 18.2% faster | PASS 20Hz | `clustering` (1.21 / 1.49 / 1.65, 4.0 MB, 1.69×, PASS 20Hz) |
|  | `scene_05_crosswalk_dense` | 0.44 / 0.53 / 0.54 | 2.6 MB | 25.5% faster | PASS 20Hz | `clustering` (0.89 / 0.95 / 0.95, 4.1 MB, 2.02×, PASS 20Hz) |
|  | `scene_09_port_yard` | 0.62 / 0.90 / 0.96 | 2.7 MB | 39.1% faster | PASS 20Hz | `clustering` (0.88 / 1.12 / 1.15, 4.4 MB, 1.42×, PASS 20Hz) |

At `5t`, FFCL DBSCAN is faster than at `6t` on all 6 scenes and reaches 52.82× over `clustering` on `kitti_000002_noground`. Removing the 6th (Efficiency core) thread cuts FFCL `kmeans` latency by 18.2% to 52.1% and flips FFCL to 6/6 wins over `clustering` (for example `kitti_000002_noground` drops from 7.23 ms at `6t` to 3.46 ms at `5t`). On `kitti_000000_noground`, FFCL `mst` drops to `p50 = 37.03 ms` and `p95 = 39.34 ms` (PASS 20Hz), and `hdbscan` finishes at `p95 = 43.04 ms` (3.88× vs `clustering`). By contrast, `kitti_000002_noground` HDBSCAN at `5t` hit a high variance spike (`p50 = 135.86 ms`, `p95 = 273.58 ms`, `max = 284.32 ms`), missing 10 Hz where `6t` passed at `p95 = 79.67 ms`.

### Single thread baseline (`1t`, all 7 scenes including `pico_tree`)

`dbscan` (`1t`):

| dataset | `n` | library | `p50` (ms) | `p95` (ms) | `max` (ms) | RSS (MB) | vs FFCL (`p50`) | RT budget (`p95`) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| `kitti_000000_voxel15` | 19 401 | **ffcl** | **4.87** | 5.12 | 5.18 | 12.0 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 12.16 | 12.29 | 12.29 | 14.1 | 2.50× | PASS 20Hz |
|  |  | arborx | 30.33 | 30.55 | 30.57 | 5.1 | 6.23× | PASS 20Hz |
|  |  | clustering | 27.37 | 27.82 | 27.88 | 8.1 | 5.63× | PASS 20Hz |
| `kitti_000000_noground` | 64 598 | **ffcl** | **7.76** | 7.91 | 7.99 | 14.5 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 17.91 | 18.33 | 18.38 | 34.3 | 2.31× | PASS 20Hz |
|  |  | arborx | 57.29 | 59.18 | 59.27 | 8.2 | 7.38× | PASS 10Hz |
|  |  | clustering | 252.54 | 255.76 | 256.83 | 100.4 | 32.53× | MISS |
| `kitti_000000_raw` | 115 384 | **ffcl** | **13.20** | 13.53 | 13.64 | 22.7 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 30.67 | 32.35 | 32.83 | 60.2 | 2.32× | PASS 20Hz |
|  |  | arborx | 89.72 | 91.96 | 92.54 | 11.8 | 6.80× | PASS 10Hz |
|  |  | clustering | 471.35 | 509.78 | 510.08 | 170.4 | 35.72× | MISS |
| `kitti_000002_noground` | 82 656 | **ffcl** | **5.95** | 6.14 | 6.16 | 12.7 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 16.47 | 17.80 | 17.97 | 42.9 | 2.77× | PASS 20Hz |
|  |  | arborx | 65.48 | 84.14 | 90.68 | 9.7 | 11.00× | PASS 10Hz |
|  |  | clustering | 866.96 | 886.26 | 887.24 | 354.2 | 145.64× | MISS |
| `nuscenes_n015_noground` | 10 585 | **ffcl** | **2.35** | 2.48 | 2.55 | 5.8 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 7.02 | 7.77 | 7.94 | 8.9 | 2.99× | PASS 20Hz |
|  |  | arborx | 10.59 | 19.77 | 22.92 | 5.3 | 4.51× | PASS 20Hz |
|  |  | clustering | 7.27 | 7.43 | 7.44 | 4.4 | 3.10× | PASS 20Hz |
| `scene_05_crosswalk_dense` | 11 692 | **ffcl** | **1.83** | 1.91 | 1.94 | 6.5 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 5.66 | 6.26 | 6.38 | 11.0 | 3.09× | PASS 20Hz |
|  |  | arborx | 12.79 | 13.07 | 13.13 | 4.2 | 6.99× | PASS 20Hz |
|  |  | clustering | 17.88 | 18.11 | 18.19 | 6.9 | 9.77× | PASS 20Hz |
| `scene_09_port_yard` | 14 737 | **ffcl** | **3.11** | 3.22 | 3.22 | 8.6 | 1.00× | PASS 20Hz |
|  |  | pdbscan | 10.07 | 10.43 | 10.54 | 11.1 | 3.23× | PASS 20Hz |
|  |  | arborx | 20.06 | 20.20 | 20.25 | 4.6 | 6.44× | PASS 20Hz |
|  |  | clustering | 17.76 | 18.19 | 18.31 | 6.0 | 5.70× | PASS 20Hz |

`mst` (`1t`):

| dataset | `n` | library | `p50` (ms) | `p95` (ms) | `max` (ms) | RSS (MB) | vs FFCL (`p50`) | RT budget (`p95`) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| `kitti_000000_voxel15` | 19 401 | **ffcl** | **28.80** | 29.26 | 29.32 | 6.3 | 1.00× | PASS 20Hz |
|  |  | wangyiqiu | 45.97 | 46.59 | 46.63 | 98.9 | 1.60× | PASS 20Hz |
|  |  | arborx | 88.85 | 95.04 | 96.02 | 5.5 | 3.08× | PASS 10Hz |
|  |  | clustering | 87.36 | 99.90 | 107.10 | 6.2 | 3.03× | PASS 10Hz |
| `kitti_000000_noground` | 64 598 | **ffcl** | **118.00** | 118.78 | 118.89 | 14.4 | 1.00× | MISS |
|  |  | wangyiqiu | 158.50 | 162.08 | 162.44 | 267.6 | 1.34× | MISS |
|  |  | arborx | 293.81 | 300.23 | 301.63 | 13.8 | 2.49× | MISS |
|  |  | clustering | 470.84 | 472.45 | 472.99 | 11.5 | 3.99× | MISS |
| `kitti_000000_raw` | 115 384 | ffcl | 280.38 | 283.60 | 283.88 | 24.1 | 1.00× | MISS |
|  |  | **wangyiqiu** | **242.84** | 250.81 | 252.28 | 335.4 | 0.87× | MISS |
|  |  | arborx | 471.07 | 490.96 | 496.67 | 22.4 | 1.68× | MISS |
|  |  | clustering | 526.14 | 555.70 | 562.78 | 19.0 | 1.88× | MISS |
| `kitti_000002_noground` | 82 656 | **ffcl** | **174.44** | 176.80 | 176.87 | 21.0 | 1.00× | MISS |
|  |  | wangyiqiu | 204.62 | 207.52 | 208.53 | 278.7 | 1.17× | MISS |
|  |  | arborx | 375.90 | 377.55 | 377.79 | 17.0 | 2.15× | MISS |
|  |  | clustering | 473.16 | 485.16 | 485.53 | 14.3 | 2.71× | MISS |
| `nuscenes_n015_noground` | 10 585 | **ffcl** | **15.15** | 15.40 | 15.50 | 4.6 | 1.00× | PASS 20Hz |
|  |  | wangyiqiu | 19.00 | 19.31 | 19.34 | 53.7 | 1.25× | PASS 20Hz |
|  |  | arborx | 31.90 | 32.99 | 33.02 | 4.3 | 2.11× | PASS 20Hz |
|  |  | clustering | 44.47 | 46.59 | 46.60 | 3.7 | 2.94× | PASS 20Hz |
| `scene_05_crosswalk_dense` | 11 692 | **ffcl** | **22.04** | 22.29 | 22.34 | 4.8 | 1.00× | PASS 20Hz |
|  |  | wangyiqiu | 27.95 | 28.11 | 28.14 | 61.6 | 1.27× | PASS 20Hz |
|  |  | arborx | 42.13 | 42.28 | 42.30 | 4.4 | 1.91× | PASS 20Hz |
|  |  | clustering | 61.95 | 62.12 | 62.18 | 3.8 | 2.81× | PASS 10Hz |
| `scene_09_port_yard` | 14 737 | **ffcl** | **26.04** | 26.27 | 26.37 | 5.3 | 1.00× | PASS 20Hz |
|  |  | wangyiqiu | 34.65 | 35.35 | 35.54 | 72.5 | 1.33× | PASS 20Hz |
|  |  | arborx | 56.15 | 59.05 | 59.84 | 4.9 | 2.16× | PASS 10Hz |
|  |  | clustering | 87.23 | 88.26 | 88.59 | 4.3 | 3.35× | PASS 10Hz |

`hdbscan` (`1t`):

| dataset | `n` | FFCL `p50` / `p95` / `max` (ms) | FFCL RSS (MB) | FFCL RT (`p95`) | `clustering` `p50` / `p95` / `max` (ms) | `clustering` RSS (MB) | `clustering` RT (`p95`) | `clustering` / FFCL |
|---|---:|---|---:|---|---|---:|---|---:|
| `kitti_000000_voxel15` | 19 401 | **29.76 / 29.99 / 30.11** | 7.1 | PASS 20Hz | 86.87 / 87.43 / 87.52 | 6.4 | PASS 10Hz | 2.92× |
| `kitti_000000_noground` | 64 598 | **134.09 / 137.92 / 137.95** | 20.9 | MISS | 475.88 / 498.87 / 505.88 | 14.4 | MISS | 3.55× |
| `kitti_000000_raw` | 115 384 | **283.35 / 304.63 / 309.74** | 34.7 | MISS | 534.53 / 535.96 / 536.22 | 20.0 | MISS | 1.89× |
| `kitti_000002_noground` | 82 656 | **188.12 / 270.17 / 273.21** | 28.5 | MISS | 490.85 / 620.59 / 671.86 | 16.1 | MISS | 2.61× |
| `nuscenes_n015_noground` | 10 585 | **15.52 / 15.63 / 15.65** | 5.6 | PASS 20Hz | 44.04 / 45.13 / 45.41 | 4.8 | PASS 20Hz | 2.84× |
| `scene_05_crosswalk_dense` | 11 692 | **22.97 / 23.52 / 23.81** | 5.8 | PASS 20Hz | 62.55 / 62.62 / 62.63 | 4.9 | PASS 10Hz | 2.72× |
| `scene_09_port_yard` | 14 737 | **32.42 / 42.25 / 42.30** | 8.2 | PASS 20Hz | 91.27 / 92.58 / 92.61 | 5.5 | PASS 10Hz | 2.82× |

`kmeans` (`1t`):

| dataset | `n` | FFCL `p50` / `p95` / `max` (ms) | FFCL RSS (MB) | FFCL RT (`p95`) | `clustering` `p50` / `p95` / `max` (ms) | `clustering` RSS (MB) | `clustering` RT (`p95`) | `clustering` / FFCL |
|---|---:|---|---:|---|---|---:|---|---:|
| `kitti_000000_voxel15` | 19 401 | **2.34 / 3.18 / 3.53** | 2.7 | PASS 20Hz | 5.86 / 5.95 / 5.96 | 3.8 | PASS 20Hz | 2.51× |
| `kitti_000000_noground` | 64 598 | **8.54 / 12.76 / 13.31** | 3.9 | PASS 20Hz | 12.92 / 13.13 / 13.14 | 7.5 | PASS 20Hz | 1.51× |
| `kitti_000000_raw` | 115 384 | **23.36 / 28.83 / 28.91** | 5.2 | PASS 20Hz | 39.88 / 40.35 / 40.47 | 11.6 | PASS 20Hz | 1.71× |
| `kitti_000002_noground` | 82 656 | **14.29 / 19.93 / 21.36** | 4.3 | PASS 20Hz | 25.68 / 25.73 / 25.73 | 9.0 | PASS 20Hz | 1.80× |
| `nuscenes_n015_noground` | 10 585 | **1.89 / 2.93 / 3.01** | 2.5 | PASS 20Hz | 4.12 / 4.20 / 4.20 | 3.1 | PASS 20Hz | 2.18× |
| `scene_05_crosswalk_dense` | 11 692 | **1.32 / 1.75 / 1.96** | 2.4 | PASS 20Hz | 3.14 / 3.24 / 3.24 | 3.2 | PASS 20Hz | 2.39× |
| `scene_09_port_yard` | 14 737 | **2.06 / 2.68 / 2.70** | 2.5 | PASS 20Hz | 2.93 / 3.12 / 3.15 | 3.4 | PASS 20Hz | 1.43× |

`build` (`1t`):

| dataset | `n` | library | `p50` (ms) | `p95` (ms) | `max` (ms) | RSS (MB) | vs FFCL (`p50`) | RT budget (`p95`) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| `kitti_000000_voxel15` | 19 401 | ffcl | 0.81 | 0.91 | 0.95 | 2.5 | 1.00× | PASS 20Hz |
|  |  | arborx | 0.74 | 0.84 | 0.88 | 4.5 | 0.92× | PASS 20Hz |
|  |  | **pico_tree** | **0.48** | 0.58 | 0.61 | 1.8 | 0.60× | PASS 20Hz |
| `kitti_000000_noground` | 64 598 | ffcl | 2.89 | 3.18 | 3.20 | 3.5 | 1.00× | PASS 20Hz |
|  |  | arborx | 2.84 | 3.04 | 3.07 | 8.9 | 0.98× | PASS 20Hz |
|  |  | **pico_tree** | **2.26** | 2.41 | 2.43 | 2.7 | 0.78× | PASS 20Hz |
| `kitti_000000_raw` | 115 384 | ffcl | 5.12 | 5.25 | 5.26 | 4.5 | 1.00× | PASS 20Hz |
|  |  | arborx | 5.46 | 5.53 | 5.55 | 14.0 | 1.07× | PASS 20Hz |
|  |  | **pico_tree** | **4.21** | 4.40 | 4.40 | 3.6 | 0.82× | PASS 20Hz |
| `kitti_000002_noground` | 82 656 | **ffcl** | **3.54** | 4.04 | 4.09 | 3.8 | 1.00× | PASS 20Hz |
|  |  | arborx | 3.89 | 4.00 | 4.00 | 10.8 | 1.10× | PASS 20Hz |
|  |  | pico_tree | 3.91 | 4.04 | 4.08 | 3.0 | 1.10× | PASS 20Hz |
| `nuscenes_n015_noground` | 10 585 | ffcl | 0.60 | 0.79 | 0.81 | 2.5 | 1.00× | PASS 20Hz |
|  |  | arborx | 0.50 | 0.72 | 0.74 | 3.6 | 0.84× | PASS 20Hz |
|  |  | **pico_tree** | **0.33** | 0.46 | 0.48 | 1.6 | 0.55× | PASS 20Hz |
| `scene_05_crosswalk_dense` | 11 692 | ffcl | 0.67 | 0.78 | 0.81 | 2.3 | 1.00× | PASS 20Hz |
|  |  | **arborx** | **0.44** | 0.50 | 0.52 | 3.7 | 0.66× | PASS 20Hz |
|  |  | pico_tree | 0.52 | 0.66 | 0.70 | 1.6 | 0.79× | PASS 20Hz |
| `scene_09_port_yard` | 14 737 | ffcl | 0.93 | 1.05 | 1.08 | 2.4 | 1.00× | PASS 20Hz |
|  |  | **arborx** | **0.54** | 0.63 | 0.65 | 4.0 | 0.58× | PASS 20Hz |
|  |  | pico_tree | 0.69 | 0.80 | 0.83 | 1.7 | 0.74× | PASS 20Hz |

`knn` (`1t`):

| dataset | `n` | library | `p50` (ms) | `p95` (ms) | `max` (ms) | RSS (MB) | vs FFCL (`p50`) | RT budget (`p95`) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| `kitti_000000_voxel15` | 19 401 | ffcl | 7.91 | 8.67 | 9.04 | 2.7 | 1.00× | PASS 20Hz |
|  |  | arborx | 18.80 | 19.11 | 19.21 | 5.7 | 2.38× | PASS 20Hz |
|  |  | **pico_tree** | **7.23** | 7.39 | 7.41 | 1.9 | 0.91× | PASS 20Hz |
| `kitti_000000_noground` | 64 598 | ffcl | 10.00 | 10.15 | 10.16 | 4.1 | 1.00× | PASS 20Hz |
|  |  | arborx | 17.99 | 18.24 | 18.34 | 9.4 | 1.80× | PASS 20Hz |
|  |  | **pico_tree** | **7.94** | 8.19 | 8.21 | 3.2 | 0.79× | PASS 20Hz |
| `kitti_000000_raw` | 115 384 | ffcl | 11.40 | 11.54 | 11.56 | 5.5 | 1.00× | PASS 20Hz |
|  |  | arborx | 15.79 | 16.36 | 16.39 | 14.2 | 1.39× | PASS 20Hz |
|  |  | **pico_tree** | **7.41** | 7.47 | 7.49 | 4.5 | 0.65× | PASS 20Hz |
| `kitti_000002_noground` | 82 656 | ffcl | 11.31 | 11.54 | 11.56 | 4.6 | 1.00× | PASS 20Hz |
|  |  | arborx | 20.54 | 20.97 | 21.04 | 11.0 | 1.82× | PASS 20Hz |
|  |  | **pico_tree** | **8.27** | 8.58 | 8.63 | 3.6 | 0.73× | PASS 20Hz |
| `nuscenes_n015_noground` | 10 585 | ffcl | 8.01 | 18.31 | 19.72 | 2.5 | 1.00× | PASS 20Hz |
|  |  | arborx | 12.08 | 13.19 | 13.70 | 5.0 | 1.51× | PASS 20Hz |
|  |  | **pico_tree** | **6.41** | 6.77 | 6.89 | 1.7 | 0.80× | PASS 20Hz |
| `scene_05_crosswalk_dense` | 11 692 | ffcl | 8.69 | 8.87 | 8.90 | 2.5 | 1.00× | PASS 20Hz |
|  |  | arborx | 15.53 | 15.83 | 15.91 | 5.1 | 1.79× | PASS 20Hz |
|  |  | **pico_tree** | **7.24** | 7.37 | 7.41 | 1.7 | 0.83× | PASS 20Hz |
| `scene_09_port_yard` | 14 737 | ffcl | 8.54 | 8.87 | 8.92 | 2.6 | 1.00× | PASS 20Hz |
|  |  | arborx | 15.64 | 15.98 | 16.00 | 5.3 | 1.83× | PASS 20Hz |
|  |  | **pico_tree** | **7.40** | 7.51 | 7.55 | 1.8 | 0.87× | PASS 20Hz |

`radius` (`1t`):

| dataset | `n` | library | `p50` (ms) | `p95` (ms) | `max` (ms) | RSS (MB) | vs FFCL (`p50`) | RT budget (`p95`) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| `kitti_000000_voxel15` | 19 401 | ffcl | 11.52 | 11.76 | 11.81 | 2.9 | 1.00× | PASS 20Hz |
|  |  | arborx | 33.33 | 34.23 | 34.46 | 5.9 | 2.89× | PASS 20Hz |
|  |  | **pico_tree** | **8.13** | 8.22 | 8.22 | 2.0 | 0.71× | PASS 20Hz |
| `kitti_000000_noground` | 64 598 | ffcl | 41.24 | 41.79 | 41.79 | 4.4 | 1.00× | PASS 20Hz |
|  |  | arborx | 104.26 | 106.02 | 106.85 | 21.2 | 2.53× | MISS |
|  |  | **pico_tree** | **27.32** | 30.30 | 30.72 | 3.3 | 0.66× | PASS 20Hz |
| `kitti_000000_raw` | 115 384 | ffcl | 40.36 | 40.53 | 40.57 | 5.9 | 1.00× | PASS 20Hz |
|  |  | arborx | 92.50 | 100.09 | 102.80 | 25.1 | 2.29× | MISS |
|  |  | **pico_tree** | **24.38** | 24.87 | 25.01 | 4.6 | 0.60× | PASS 20Hz |
| `kitti_000002_noground` | 82 656 | ffcl | 91.12 | 92.15 | 92.40 | 5.0 | 1.00× | PASS 10Hz |
|  |  | arborx | 264.37 | 267.70 | 268.26 | 43.3 | 2.90× | MISS |
|  |  | **pico_tree** | **57.21** | 58.37 | 58.75 | 3.7 | 0.63× | PASS 10Hz |
| `nuscenes_n015_noground` | 10 585 | ffcl | 5.85 | 6.14 | 6.22 | 2.6 | 1.00× | PASS 20Hz |
|  |  | arborx | 11.21 | 11.43 | 11.48 | 4.6 | 1.92× | PASS 20Hz |
|  |  | **pico_tree** | **3.77** | 4.17 | 4.21 | 1.8 | 0.64× | PASS 20Hz |
| `scene_05_crosswalk_dense` | 11 692 | ffcl | 16.50 | 16.72 | 16.78 | 2.7 | 1.00× | PASS 20Hz |
|  |  | arborx | 31.69 | 32.02 | 32.15 | 6.2 | 1.92× | PASS 20Hz |
|  |  | **pico_tree** | **9.16** | 9.33 | 9.41 | 1.8 | 0.56× | PASS 20Hz |
| `scene_09_port_yard` | 14 737 | ffcl | 10.77 | 10.93 | 10.95 | 2.8 | 1.00× | PASS 20Hz |
|  |  | arborx | 23.46 | 24.21 | 24.31 | 5.4 | 2.18× | PASS 20Hz |
|  |  | **pico_tree** | **6.89** | 7.05 | 7.07 | 1.9 | 0.64× | PASS 20Hz |

Even on 1 core, FFCL DBSCAN passes 20 Hz on all 7 LiDAR scenes (max `p95` = 13.53 ms) and reaches 145.64× over `clustering`. `pico_tree` wins 7/7 single threaded `knn` (0.65× to 0.91× of FFCL), 7/7 single threaded `radius` (0.56× to 0.71× of FFCL), and 4/7 `build`.

## Synthetic 3D scaling (10k to 250k points)

![3D DBSCAN scaling from 10k to 250k points and Apple M3 Pro 5P plus 6E thread scaling](../docs/figures/fig_05_scaling_and_threads.svg)

Empirical power law exponents `α` are OLS slopes of `ln(p50_ms)` against `ln(n)` across the measured scales (10k, 50k, 100k, and 250k, or 10k, 50k, and 100k for single threaded hierarchical stages where 250k was omitted). `α ≈ 1.0` indicates linear `O(n)` growth, `α < 1.0` sublinear scaling, and `α > 1.0` superlinear growth.

### DBSCAN scaling: constant density versus fixed radius

| regime (`threads`) | library | `10k` `p50` (ms) | `50k` `p50` (ms) | `100k` `p50` (ms) | `250k` `p50` (`p95`) (ms) | `250k / 10k` | OLS `α` (`R²`) | `250k` vs FFCL | `250k` RSS (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Constant density (`6t`, `eps` 0.60 to 0.205 m) | `ffcl` | 1.61 | 13.81 | 28.03 | 98.47 (104.99) | 61.03× | **1.266** (0.9983) | 1.00× | 373.1 |
|  | `pdbscan` | 3.11 | 15.18 | 30.51 | 79.79 (84.30) | 25.66× | **1.006** (0.9998) | 0.81× | 214.1 |
|  | `arborx` | 7.01 | 35.51 | 68.67 | 168.78 (177.29) | 24.09× | **0.988** (0.9999) | 1.71× | 38.8 |
|  | `clustering` | 3.32 | 17.73 | 38.03 | 104.27 (105.43) | 31.42× | **1.070** (0.9997) | 1.06× | 70.2 |
| Fixed radius (`6t`, `eps = 0.50 m`) | `ffcl` | 2.28 | 8.26 | 20.54 | 26.52 (30.52) | 11.63× | **0.802** (0.9653) | 1.00× | 181.2 |
|  | `pdbscan` | 3.20 | 11.52 | 18.94 | 32.31 (34.02) | 10.10× | **0.726** (0.9948) | 1.22× | 142.6 |
|  | `arborx` | 6.44 | 33.82 | 57.31 | 122.22 (124.12) | 18.98× | **0.916** (0.9950) | 4.61× | 31.5 |
|  | `clustering` | 2.79 | 30.50 | 98.79 | 396.28 (409.94) | 141.81× | **1.544** (0.9995) | 14.94× | 553.9 |
| Constant density (`1t`, `eps` 0.60 to 0.205 m) | `ffcl` | 4.10 | 29.27 | 61.36 | 179.66 (181.28) | 43.84× | **1.172** (0.9994) | 1.00× | 279.0 |
|  | `pdbscan` | 11.40 | 68.26 | 144.00 | 381.90 (401.90) | 33.51× | **1.092** (0.9999) | 2.13× | 210.1 |
|  | `arborx` | 21.85 | 133.35 | 276.78 | 768.75 (771.96) | 35.18× | **1.104** (0.9999) | 4.28× | 37.0 |
|  | `clustering` | 12.15 | 75.55 | 164.85 | 482.07 (559.95) | 39.68× | **1.142** (0.9999) | 2.68× | 71.6 |

Under constant density scaling (`eps` shrinking from 0.600 m to 0.205 m inside the fixed 60×60×4 m ROI), active grid cells multiply rapidly at 250k (31.9 mean neighbors). FFCL's SparseGrid grows superlinearly (`α = 1.266`, `250k / 10k` = 61.03×, 373.1 MB RSS) and `pdbscan` overtakes it at 250k (79.79 vs 98.47 ms, `α = 1.006`, 214.1 MB RSS). Under a fixed radius (`eps = 0.50 m`, mean neighbors rising from 16.8 to 406.1, matching real LiDAR density growth), the grid cell count stays bounded and dense box merging collapses crowded cells in `O(1)`. FFCL scales sublinearly (`α = 0.802`, `250k / 10k` = 11.63×) and finishes 250k points in 26.52 ms (`p95 = 30.52 ms`, PASS 20Hz), ahead of `pdbscan` (1.22×), `arborx` (4.61×), and `clustering` (14.94×, `α = 1.544`, 553.9 MB RSS).

### All synthetic workloads at 6 threads (10k to 250k)

| workload | library | `10k` (ms) | `50k` (ms) | `100k` (ms) | `250k` (ms) | `250k / 10k` | OLS `α` (`R²`) | `250k` vs FFCL | `250k` RSS (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `dbscan` | `ffcl` | 1.61 | 13.81 | 28.03 | 98.47 | 61.03× | **1.266** (0.9983) | 1.00× | 373.1 |
|  | `pdbscan` | 3.11 | 15.18 | 30.51 | 79.79 | 25.66× | **1.006** (0.9998) | 0.81× | 214.1 |
|  | `arborx` | 7.01 | 35.51 | 68.67 | 168.78 | 24.09× | **0.988** (0.9999) | 1.71× | 38.8 |
|  | `clustering` | 3.32 | 17.73 | 38.03 | 104.27 | 31.42× | **1.070** (0.9997) | 1.06× | 70.2 |
| `mst` | `ffcl` | 4.64 | 31.06 | 78.52 | 247.46 | 53.29× | **1.236** (0.9994) | 1.00× | 111.2 |
|  | `wangyiqiu` | 11.28 | 51.76 | 103.81 | 294.94 | 26.14× | **1.006** (0.9978) | 1.19× | 909.1 |
|  | `arborx` | 13.71 | 79.81 | 160.98 | 391.41 | 28.56× | **1.045** (0.9990) | 1.58× | 51.4 |
|  | `clustering` | 12.38 | 98.17 | 162.61 | 466.96 | 37.72× | **1.118** (0.9926) | 1.89× | 53.5 |
| `dendrogram` | `ffcl` | 5.87 | 36.00 | 87.04 | 264.45 | 45.04× | **1.183** (0.9993) | 1.00× | 140.4 |
|  | `wangyiqiu` | 11.71 | 53.44 | 108.58 | 303.26 | 25.89× | **1.005** (0.9981) | 1.15× | 909.5 |
|  | `arborx` | 14.50 | 81.46 | 164.56 | 407.14 | 28.07× | **1.038** (0.9996) | 1.54× | 54.5 |
|  | `clustering` | 12.44 | 99.47 | 168.52 | 477.70 | 38.41× | **1.125** (0.9931) | 1.81× | 54.1 |
| `condensed` | `ffcl` | 5.72 | 35.27 | 87.35 | 275.04 | 48.07× | **1.203** (0.9989) | 1.00× | 135.4 |
|  | `clustering` | 12.71 | 98.99 | 167.37 | 485.56 | 38.19× | **1.122** (0.9938) | 1.77× | 54.7 |
| `hdbscan` | `ffcl` | 5.45 | 36.25 | 85.60 | 281.80 | 51.68× | **1.222** (0.9994) | 1.00× | 137.9 |
|  | `clustering` | 12.64 | 99.61 | 168.34 | 490.61 | 38.82× | **1.127** (0.9937) | 1.74× | 55.2 |
| `build` | `ffcl` | 0.51 | 3.75 | 7.77 | 20.92 | 41.18× | **1.157** (0.9982) | 1.00× | 7.3 |
|  | `arborx` | 0.36 | 1.48 | 2.78 | 8.05 | 22.65× | **0.957** (0.9953) | 0.38× | 27.8 |
| `knn` | `ffcl` | 1.60 | 2.16 | 2.34 | 2.80 | 1.75× | **0.172** (0.9957) | 1.00× | 9.5 |
|  | `arborx` | 5.12 | 5.87 | 6.58 | 7.25 | 1.42× | **0.109** (0.9849) | 2.59× | 28.7 |
| `radius` | `ffcl` | 2.26 | 2.85 | 3.00 | 3.55 | 1.57× | **0.136** (0.9887) | 1.00× | 10.0 |
|  | `arborx` | 8.05 | 11.80 | 12.66 | 13.12 | 1.63× | **0.157** (0.9013) | 3.70× | 29.5 |
| `kmeans` | `ffcl` | 0.72 | 2.74 | 6.31 | 16.70 | 23.24× | **0.977** (0.9930) | 1.00× | 12.0 |
|  | `clustering` | 1.29 | 3.38 | 7.55 | 16.51 | 12.76× | **0.795** (0.9811) | 0.99× | 23.5 |

### All synthetic workloads at 1 thread (10k to 250k, 10k to 100k for hierarchical)

| workload | library | `10k` (ms) | `50k` (ms) | `100k` (ms) | `250k` (ms) | span mult | OLS `α` (`R²`) | max `n` vs FFCL | max `n` RSS (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `dbscan` | `ffcl` | 4.10 | 29.27 | 61.36 | 179.66 | 43.84× (250k/10k) | **1.172** (0.9994) | 1.00× | 279.0 |
|  | `pdbscan` | 11.40 | 68.26 | 144.00 | 381.90 | 33.51× (250k/10k) | **1.092** (0.9999) | 2.13× | 210.1 |
|  | `arborx` | 21.85 | 133.35 | 276.78 | 768.75 | 35.18× (250k/10k) | **1.104** (0.9999) | 4.28× | 37.0 |
|  | `clustering` | 12.15 | 75.55 | 164.85 | 482.07 | 39.68× (250k/10k) | **1.142** (0.9999) | 2.68× | 71.6 |
| `mst` | `ffcl` | 15.34 | 101.40 | 242.43 | · | 15.80× (100k/10k) | **1.194** (0.9997) | 1.00× | 20.9 |
|  | `wangyiqiu` | 35.28 | 204.86 | 427.77 | · | 12.13× (100k/10k) | **1.085** (1.0000) | 1.76× | 334.2 |
|  | `arborx` | 40.65 | 239.62 | 498.39 | · | 12.26× (100k/10k) | **1.091** (0.9999) | 2.06× | 19.8 |
|  | `clustering` | 39.70 | 347.18 | 556.24 | · | 14.01× (100k/10k) | **1.182** (0.9833) | 2.29× | 19.1 |
| `dendrogram` | `ffcl` | 15.93 | 105.33 | 256.20 | · | 16.09× (100k/10k) | **1.201** (0.9996) | 1.00× | 29.8 |
|  | `wangyiqiu` | 37.58 | 207.70 | 446.58 | · | 11.88× (100k/10k) | **1.073** (0.9999) | 1.74× | 333.5 |
|  | `arborx` | 40.99 | 237.85 | 504.40 | · | 12.31× (100k/10k) | **1.091** (1.0000) | 1.97× | 19.9 |
|  | `clustering` | 39.95 | 343.76 | 563.78 | · | 14.11× (100k/10k) | **1.183** (0.9854) | 2.20× | 16.8 |
| `condensed` | `ffcl` | 16.06 | 107.13 | 254.38 | · | 15.84× (100k/10k) | **1.196** (0.9998) | 1.00× | 29.8 |
|  | `clustering` | 39.88 | 345.27 | 563.17 | · | 14.12× (100k/10k) | **1.184** (0.9849) | 2.21× | 17.2 |
| `hdbscan` | `ffcl` | 16.17 | 105.45 | 252.50 | · | 15.61× (100k/10k) | **1.188** (0.9997) | 1.00× | 29.9 |
|  | `clustering` | 39.94 | 343.24 | 564.26 | · | 14.13× (100k/10k) | **1.183** (0.9856) | 2.23× | 17.4 |
| `build` | `ffcl` | 0.54 | 3.70 | 7.77 | 20.41 | 37.72× (250k/10k) | **1.131** (0.9988) | 1.00× | 7.3 |
|  | `arborx` | 0.37 | 2.08 | 4.56 | 12.06 | 32.51× (250k/10k) | **1.084** (0.9999) | 0.59× | 27.4 |
|  | `pico_tree` | 0.36 | 2.84 | 5.89 | 16.61 | 46.20× (250k/10k) | **1.191** (0.9981) | 0.81× | 6.1 |
| `knn` | `ffcl` | 8.60 | 11.13 | 12.32 | 14.58 | 1.69× (250k/10k) | **0.162** (0.9985) | 1.00× | 9.3 |
|  | `arborx` | 22.58 | 26.53 | 27.47 | 29.37 | 1.30× (250k/10k) | **0.081** (0.9843) | 2.01× | 27.7 |
|  | `pico_tree` | 8.26 | 9.88 | 10.45 | 11.19 | 1.35× (250k/10k) | **0.095** (0.9889) | 0.77× | 8.0 |
| `radius` | `ffcl` | 11.12 | 14.09 | 15.02 | 17.43 | 1.57× (250k/10k) | **0.137** (0.9948) | 1.00× | 9.5 |
|  | `arborx` | 33.04 | 46.09 | 48.06 | 52.29 | 1.58× (250k/10k) | **0.144** (0.9407) | 3.00× | 27.7 |
|  | `pico_tree` | 7.52 | 10.65 | 11.40 | 12.52 | 1.67× (250k/10k) | **0.160** (0.9589) | 0.72× | 8.0 |
| `kmeans` | `ffcl` | 1.36 | 6.61 | 14.57 | 33.42 | 24.57× (250k/10k) | **1.003** (0.9990) | 1.00× | 8.8 |
|  | `clustering` | 1.92 | 13.80 | 42.47 | 80.81 | 42.16× (250k/10k) | **1.199** (0.9861) | 2.42× | 22.5 |

Across 10 000 query batches at `6t`, `knn` and `radius` scale logarithmically (`α = 0.172` and `0.136` for FFCL), reaching 2.80 ms (2.59× vs ArborX) and 3.55 ms (3.70× vs ArborX) at 250k. FFCL leads all four hierarchical stages at 250k `6t` (`mst` 247.46 ms vs `wangyiqiu` 294.94 ms, `arborx` 391.41 ms, and `clustering` 466.96 ms; `hdbscan` 281.80 ms vs `clustering` 490.61 ms), while `wangyiqiu` climbs to 909.1 MB RSS against FFCL's 111.2 MB (8.2×). FFCL `build` remains single threaded (20.41 ms at `1t` vs 20.92 ms at `6t`), behind ArborX's parallel BVH (8.05 ms, 0.38×). On `kmeans` at `6t`, `clustering`'s lower exponent (`α = 0.795` vs FFCL `0.977`) reaches parity at 250k (16.51 vs 16.70 ms, 0.99×), whereas FFCL stays 2.42× faster at `1t`.

## Apple M3 Pro `5P + 6E` thread scaling

Measured on `kitti_000000_noground` (`n = 64 598`, `eps = 0.50 m`, `runs = 10`) across threads `1, 2, 4, 5, 6, 8, 10` to compare behavior across M3 Pro's 5 Performance cores (`1t` to `5t`) and 6 Efficiency cores (`6t` to `10t`).

### Peak thread count and E core regression summary

| workload | library | runtime | `1t` `p50` (ms) | peak `t` | peak `p50` (ms) | max speedup | `5t` `p50` (ms) | `6t` `p50` (ms) | `10t` `p50` (ms) | peak to `10t` delta | RSS `1t` to `10t` (MB) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `dbscan` | `ffcl` | OpenMP | 7.39 | **5t** | **4.07** | 1.81× | 4.07 | 4.14 | 4.87 | 19.6% slower | 14.5 to 35.8 |
|  | `pdbscan` | Parlay (work stealing) | 17.78 | **10t** | **4.41** | 4.03× | 5.52 | 5.00 | 4.41 | 0.0% | 34.5 to 39.3 |
|  | `arborx` | Kokkos::OpenMP | 53.54 | **10t** | **14.75** | 3.63× | 15.68 | 18.01 | 14.75 | 0.0% | 8.0 to 12.4 |
|  | `clustering` | OpenMP | 241.65 | **10t** | **41.41** | 5.84× | 63.11 | 55.15 | 41.41 | 0.0% | 100.4 to 104.0 |
| `mst` | `ffcl` | OpenMP | 114.79 | **6t** | **37.62** | 3.05× | 41.83 | 37.62 | 41.76 | 11.0% slower | 14.4 to 66.8 |
|  | `wangyiqiu` | Parlay (work stealing) | 149.63 | **8t** | **42.74** | 3.50× | 46.26 | 43.78 | 44.65 | 4.5% slower | 267.6 to 400.4 |
|  | `arborx` | Kokkos::OpenMP | 271.60 | **8t** | **75.07** | 3.62× | 85.98 | 91.57 | 75.39 | 0.4% slower | 13.8 to 20.1 |
|  | `clustering` | OpenMP | 448.49 | **10t** | **121.13** | 3.70× | 175.92 | 148.56 | 121.13 | 0.0% | 11.5 to 18.9 |
| `hdbscan` | `ffcl` | OpenMP | 122.40 | **5t** | **40.90** | 2.99× | 40.90 | 45.35 | 55.99 | 36.9% slower | 23.1 to 75.2 |
|  | `clustering` | OpenMP | 464.22 | **10t** | **121.72** | 3.81× | 162.20 | 150.94 | 121.72 | 0.0% | 12.4 to 20.1 |

### Full thread sweep curves

#### DBSCAN thread sweep (`kitti_000000_noground`)

| library | metric | `1t` | `2t` | `4t` | `5t` (5P) | `6t` (5P+1E) | `8t` (5P+3E) | `10t` (5P+5E) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ffcl` | `p50` (ms) | 7.39 | 5.61 | 4.24 | **4.07** | 4.14 | 4.38 | 4.87 |
| | `p95` (ms) | 7.91 | 5.92 | 4.35 | 4.92 | 5.19 | 6.98 | 7.17 |
| | speedup vs `1t` | 1.00× | 1.32× | 1.74× | 1.81× | 1.79× | 1.69× | 1.52× |
| | peak RSS (MB) | 14.5 | 14.6 | 14.7 | 20.2 | 22.0 | 33.2 | 35.8 |
| `pdbscan` | `p50` (ms) | 17.78 | 9.68 | 5.75 | 5.52 | 5.00 | 4.83 | **4.41** |
| | `p95` (ms) | 18.33 | 9.94 | 6.15 | 5.77 | 5.52 | 5.36 | 4.97 |
| | speedup vs `1t` | 1.00× | 1.84× | 3.09× | 3.22× | 3.55× | 3.68× | 4.03× |
| | peak RSS (MB) | 34.5 | 34.4 | 34.7 | 35.1 | 37.8 | 39.0 | 39.3 |
| `arborx` | `p50` (ms) | 53.54 | 31.42 | 17.16 | 15.68 | 18.01 | 16.71 | **14.75** |
| | `p95` (ms) | 56.55 | 32.05 | 17.27 | 18.91 | 20.81 | 17.83 | 16.01 |
| | speedup vs `1t` | 1.00× | 1.70× | 3.12× | 3.41× | 2.97× | 3.20× | 3.63× |
| | peak RSS (MB) | 8.0 | 8.4 | 8.5 | 8.7 | 12.2 | 11.1 | 12.4 |
| `clustering` | `p50` (ms) | 241.65 | 124.88 | 69.20 | 63.11 | 55.15 | 49.78 | **41.41** |
| | `p95` (ms) | 250.59 | 128.29 | 71.63 | 67.00 | 58.86 | 51.08 | 44.06 |
| | speedup vs `1t` | 1.00× | 1.94× | 3.49× | 3.83× | 4.38× | 4.85× | 5.84× |
| | peak RSS (MB) | 100.4 | 100.8 | 101.3 | 103.5 | 103.2 | 104.6 | 104.0 |

#### Mutual reachability MST thread sweep (`kitti_000000_noground`)

| library | metric | `1t` | `2t` | `4t` | `5t` (5P) | `6t` (5P+1E) | `8t` (5P+3E) | `10t` (5P+5E) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ffcl` | `p50` (ms) | 114.79 | 66.96 | 46.26 | 41.83 | **37.62** | 41.54 | 41.76 |
| | `p95` (ms) | 118.49 | 68.85 | 46.60 | 49.12 | 42.07 | 44.57 | 51.44 |
| | speedup vs `1t` | 1.00× | 1.71× | 2.48× | 2.74× | 3.05× | 2.76× | 2.75× |
| | peak RSS (MB) | 14.4 | 17.3 | 25.8 | 39.4 | 32.8 | 62.5 | 66.8 |
| `wangyiqiu` | `p50` (ms) | 149.63 | 82.80 | 54.57 | 46.26 | 43.78 | **42.74** | 44.65 |
| | `p95` (ms) | 152.74 | 83.56 | 66.12 | 51.55 | 45.36 | 43.69 | 50.23 |
| | speedup vs `1t` | 1.00× | 1.81× | 2.74× | 3.23× | 3.42× | 3.50× | 3.35× |
| | peak RSS (MB) | 267.6 | 281.7 | 312.5 | 326.8 | 340.7 | 370.2 | 400.4 |
| `arborx` | `p50` (ms) | 271.60 | 191.61 | 104.67 | 85.98 | 91.57 | **75.07** | 75.39 |
| | `p95` (ms) | 282.14 | 194.77 | 106.29 | 90.73 | 95.47 | 77.65 | 115.46 |
| | speedup vs `1t` | 1.00× | 1.42× | 2.59× | 3.16× | 2.97× | 3.62× | 3.60× |
| | peak RSS (MB) | 13.8 | 13.9 | 13.9 | 14.0 | 19.8 | 21.0 | 20.1 |
| `clustering` | `p50` (ms) | 448.49 | 295.91 | 180.15 | 175.92 | 148.56 | 131.45 | **121.13** |
| | `p95` (ms) | 466.93 | 297.54 | 183.42 | 188.66 | 162.06 | 137.19 | 132.99 |
| | speedup vs `1t` | 1.00× | 1.52× | 2.49× | 2.55× | 3.02× | 3.41× | 3.70× |
| | peak RSS (MB) | 11.5 | 12.5 | 14.1 | 15.2 | 15.7 | 17.3 | 18.9 |

#### Full HDBSCAN thread sweep (`kitti_000000_noground`)

| library | metric | `1t` | `2t` | `4t` | `5t` (5P) | `6t` (5P+1E) | `8t` (5P+3E) | `10t` (5P+5E) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ffcl` | `p50` (ms) | 122.40 | 72.92 | 52.77 | **40.90** | 45.35 | 45.96 | 55.99 |
| | `p95` (ms) | 143.93 | 73.54 | 55.38 | 43.88 | 50.94 | 48.83 | 68.89 |
| | speedup vs `1t` | 1.00× | 1.68× | 2.32× | 2.99× | 2.70× | 2.66× | 2.19× |
| | peak RSS (MB) | 23.1 | 23.2 | 31.7 | 32.7 | 52.1 | 64.4 | 75.2 |
| `clustering` | `p50` (ms) | 464.22 | 299.32 | 188.95 | 162.20 | 150.94 | 131.50 | **121.72** |
| | `p95` (ms) | 473.22 | 303.42 | 197.80 | 165.73 | 155.21 | 133.76 | 130.82 |
| | speedup vs `1t` | 1.00× | 1.55× | 2.46× | 2.86× | 3.08× | 3.53× | 3.81× |
| | peak RSS (MB) | 12.4 | 13.4 | 15.2 | 15.9 | 16.6 | 18.3 | 20.1 |

FFCL's OpenMP static barrier loops peak at the P core boundary: 5t for `dbscan` (4.07 ms, 1.81×), 5t for `hdbscan` (40.90 ms, `p95 = 43.88 ms`, PASS 20Hz), and 6t for `mst` (37.62 ms, `p95 = 42.07 ms`, PASS 20Hz). Adding threads past 5 to 6 places workers onto slower Efficiency cores and stalls every barrier on the slowest chunk: by `10t`, FFCL slows by 19.6% on `dbscan` (`p95` from 4.92 to 7.17 ms), 11.0% on `mst` (`p95` up to 51.44 ms), and 36.9% on `hdbscan` (`p95` from 43.88 to 68.89 ms), while per thread buffers lift RSS across `1t` to `10t` (`dbscan` 14.5 to 35.8 MB, `mst` 14.4 to 66.8 MB, `hdbscan` 23.1 to 75.2 MB).

Parlay's work stealing deque (`pdbscan` and `wangyiqiu`) lets fast P cores steal tasks from E cores. `pdbscan` scales monotonically to 10t (4.41 ms, 4.03×), passing FFCL at `10t` (4.41 vs 4.87 ms) while remaining slower than FFCL's `5t` optimum (4.07 ms). `wangyiqiu` scales to 8t (42.74 ms, 3.50×) with a 4.5% uptick at `10t` at 370.2 to 400.4 MB RSS. `clustering` scales monotonically to `10t` because its heavier per point work hides barrier cost, yet its `10t` HDBSCAN (121.72 ms) remains 2.98× slower than FFCL at `5t`. ArborX shows a `6t` E core bump (`dbscan` 15.68 to 18.01 ms; `mst` 85.98 to 91.57 ms) before recovering at `8t` to `10t`, where `mst` `p95` spikes to 115.46 ms.

## Engineering verdict

### Strengths

1. Real world LiDAR DBSCAN is unbeaten across every tested thread count (7/7 at `6t`, 7/7 at `1t`, and 6/6 at `5t`). At `6t`, FFCL runs between 1.01 and 6.81 ms `p50` with a worst `p95` of 7.07 ms, clearing 20 Hz on 7/7 scenes (and even at `1t`, FFCL clears 20 Hz on 7/7 scenes). It outperforms `pdbscan` by 1.17× to 1.97×, `arborx` by 2.03× to 5.53×, and `clustering` by up to 50.84× (`6t`) and 52.82× (`5t`) on dense near field `kitti_000002_noground`.
2. Full end to end HDBSCAN wins 7/7 at `6t`, 7/7 at `1t`, and 6/6 at `5t`, running 1.75× to 3.42× faster than `clustering` at `6t` (geomean 2.45×, peak 3.88× at `5t`). FFCL clears 20 Hz on 5/7 scenes and 10 Hz on 7/7 scenes at `6t`, including raw KITTI (115 384 points), while delivering condensed tree EOM labels at verified ARI ≥ 0.9986 (where `wangyiqiu` and `arborx` stop at the dendrogram).
3. Multi threaded spatial queries (`knn` and `radius`) win 7/7 LiDAR scenes at `6t` (1.90× to 3.35× on `knn` and 2.47× to 3.63× on `radius` vs ArborX, 7/7 PASS 20Hz on both) and hold 2.59× (`knn`) and 3.70× (`radius`) leads at 250k.
4. Peak RSS stays compact on real LiDAR sweeps: FFCL DBSCAN uses 9.2 to 28.2 MB (against up to 356.1 MB for `clustering` and 61.3 MB for `pdbscan`), and FFCL MST uses 10.9 to 61.3 MB (against 114.6 to 415.8 MB for `wangyiqiu`).
5. Dense fixed radius DBSCAN scaling (`eps = 0.50 m`) to 250k points runs sublinearly (`α = 0.802`), finishing in 26.52 ms (`p95 = 30.52 ms`, PASS 20Hz) ahead of `pdbscan` (1.22×), `arborx` (4.61×), and `clustering` (14.94×).

### Concrete weaknesses and limits

1. `wangyiqiu` beats FFCL on large dense LiDAR MST (`n > 80k`). At `6t`, `wangyiqiu` is faster on `kitti_000000_raw` (65.38 vs 82.39 ms, 0.79×) and `kitti_000002_noground` (55.95 vs 61.17 ms, 0.91×), and scales with a flatter synthetic slope (`α = 1.006` vs FFCL `1.236`). The tradeoff is 6.8× to 7.8× higher RAM (415.8 MB and 359.0 MB, reaching 909.1 MB at 250k) and no condensed tree or flat HDBSCAN extraction.
2. `pdbscan` beats FFCL on sparse small `eps` 250k DBSCAN while FFCL's SparseGrid memory climbs. When `eps` shrinks to 0.205 m across a 60×60×4 m ROI (`synth_3d_250k`, 31.9 mean neighbors), `pdbscan` wins at `6t` (79.79 vs FFCL 98.47 ms, 0.81×) while FFCL reaches 373.1 MB RSS (vs 214.1 MB for `pdbscan` and 38.8 MB for `arborx`) at `α = 1.266`.
3. KDTree construction in FFCL is single threaded. `build` does not scale with threads (20.41 ms at `1t` vs 20.92 ms at `6t` on 250k), losing 7/7 LiDAR scenes and 4/4 synthetic sizes to ArborX's parallel BVH (8.05 ms at 250k `6t`, 0.38×, or 2.60× faster than FFCL). Workflows that rebuild the tree every frame for only a handful of queries feel that gap directly.
4. `pico_tree` wins single threaded (`1t`) `knn` and `radius` at every scale. On 1 core, `pico_tree` beats FFCL 7/7 on LiDAR `knn` (0.65× to 0.91×), 7/7 on LiDAR `radius` (0.56× to 0.71×), and 4/4 on synthetic `knn` and `radius` (for `n ≥ 50k`, 9.88 to 11.19 ms vs FFCL 11.13 to 14.58 ms on `knn`, and 10.65 to 12.52 ms vs FFCL 14.09 to 17.43 ms on `radius`) with slightly lower RSS. Because `pico_tree` is single threaded only, FFCL pulls ahead once two or more threads run.
5. OpenMP E core barrier stalls and isolated tail spikes appear on Apple Silicon past 5 threads. Beyond M3 Pro's 5 Performance cores, FFCL slows by 19.6% (`dbscan`), 11.0% (`mst`), and 36.9% (`hdbscan`) by `10t`, with higher RSS and wider `p95` tails, including isolated spikes on `kitti_000002_noground` HDBSCAN `5t` (`p95 = 273.58 ms`) and `kitti_000000_noground` MST `6t` (`p95 = 71.03 ms`). Dynamic scheduling, work stealing, or default thread caps matched to the P core count would remove that cliff.
6. `kmeans` reaches parity with `clustering` at 250k `6t` and drops 2/7 LiDAR scenes at `6t`. `clustering`'s fused GEMM Lloyd matches FFCL Hamerly at 250k `6t` (16.51 vs 16.70 ms, 0.99×, `α = 0.795` vs `0.977`) and edges FFCL on `kitti_000000_noground` and `kitti_000002_noground` at `6t`, where FFCL's 6th OpenMP thread adds a 109% E core penalty compared to `5t` (where FFCL sweeps 6/6).

### Deployment guidance on Apple Silicon

Set `OMP_NUM_THREADS=5` on Apple M3 Pro to match its 5 Performance cores and avoid E core barrier stalls across `dbscan`, `kmeans`, and `hdbscan`, tightening median and `p95` latency while lowering per thread RSS. For 20 Hz LiDAR obstacle segmentation, FFCL DBSCAN clears the 50 ms `p95` cap with 7.1× margin up to 115 384 raw points (and 250 000 dense synthetic points at `eps = 0.50 m`). For 20 Hz full HDBSCAN perception, voxel downsampling KITTI after ground removal to 0.15 m (`kitti_000000_voxel15`, 19 401 points) keeps FFCL HDBSCAN at `p50 = 10.23 ms` and `p95 = 11.46 ms` (`6t`), well inside 50 ms.

## Reproducing

```sh
python3 benchmark_references/scripts/make_robotics_tables.py
```
