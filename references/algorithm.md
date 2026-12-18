# Consensus factor-clustering algorithm

## 1. Frozen Train-only ensemble

The candidate universe, Train interval, preprocessing, cluster count, spectral gamma, and seed are frozen before fitting. The protocol runs exactly eight equal-weight base partitions:

1. Average-linkage on IC/spread correlation distance;
2. Complete-linkage on the same distance;
3. Ward on standardized Euclidean IC/spread curves;
4. Spectral clustering on an RBF affinity;
5. BIRCH subclustering followed by Ward merging;
6. diagonal-covariance Gaussian Mixture;
7. standard K-Means;
8. greedy BUILD K-Medoids.

Every base method must produce exactly K nonempty clusters. A parameter, convergence, numerical, or cluster-count failure aborts the complete consensus run; methods are never silently omitted.

## 2. Co-assignment consensus

Let `z_m(i)` be the cluster label for factor `i` under base method `m`, with `M=8`:

```text
A(i,j) = (1/M) sum_m 1[z_m(i) = z_m(j)]
D(i,j) = 1 - A(i,j)
```

`A` must be finite, symmetric, bounded by `[0,1]`, and have a unit diagonal. The final partition applies Average-linkage to `D` and cuts the hierarchy at the predeclared K.

## 3. Stability diagnostics

For a final cluster `C`, factor-level cluster stability is the mean agreement with other cluster members:

```text
cluster_stability(i) = mean A(i,j), j in C and j != i
```

A singleton receives stability one. Representative stability is the fraction of base methods in which the factor was selected as that method's real representative:

```text
representative_stability(i) = representative votes(i) / M
```

These are diagnostics. The final representative remains the real factor maximizing 80% robust Train quality plus 20% consensus-distance centrality.

## 4. Audit, complexity, and limitations

Outputs preserve the eight label vectors, consensus matrix, final distance, linkage tree, base parameters, both stability fields, assignments, factor order, and hashes. Pairwise storage is `O(N²)`; total cost also includes every base method. Equal weighting treats all base partitions as equally informative, even when their geometry differs.

## 5. Implementation map

| File | Responsibility |
|---|---|
| `scripts/run_consensus.py` | CLI entrypoint |
| `scripts/hierarchical_methods.py` | Base methods, agreement matrix, stability, final linkage |
| `scripts/curve_runtime.py` | Train audit, direction, quality, representatives, outputs |
| `scripts/ranked_factor_output.py` | QuantSkills `ranked-factor-set` envelope |
| `tests/test_smoke.py` | Determinism, matrix invariants, fields, failure policy |
