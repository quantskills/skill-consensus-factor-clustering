# Consensus Factor Clustering

[Simplified Chinese](README.md) | English

`skill-consensus-factor-clustering` converts eight Train-only factor partitions into pairwise co-assignment frequencies, re-clusters the consensus distance with Average-linkage, and emits stable real-factor representatives with auditable diagnostics.

## Scope

- Use when a single clustering geometry is too unstable and common structure across predeclared methods is desired.
- Freeze the universe, Train interval, eight-method ensemble, K, preprocessing, parameters, and seed before fitting.
- Any base-method failure aborts the complete run; methods are never silently removed.
- Consensus stability is structural evidence, not proof of economic causality or future return.

## Pipeline

```mermaid
flowchart LR
 A[Train curves] --> B[Audit, orient, score]
 B --> C[Eight frozen base partitions]
 C --> D[Eight label vectors]
 D --> E[Pairwise co-assignment frequency]
 E --> F[Consensus distance 1 - agreement]
 F --> G[Average-linkage at frozen K]
 G --> H[Stability and real representatives]
 H --> I[Ranked set and receipts]
```

## Input contract

Long-form CSV/Parquet input requires `date`, `factor`, `ic`, and `layer_spread`. Optional `layer_N` returns contribute to quality and monotonicity. A JSON manifest may freeze candidate IDs. Invalid dates, duplicate `(date,factor)` keys, non-finite values, and incomplete Train curves fail by default; `--impute-missing` explicitly enables factor/channel Train-median imputation. Negative Train-mean IC reorients IC, spread, and optional layer order.

## Frozen base ensemble

| Method | Geometry or objective |
|---|---|
| Average-linkage | Mean cluster distance on IC/spread correlation distance |
| Complete-linkage | Maximum cluster distance on the same metric |
| Ward | Variance increment in standardized Euclidean IC/spread space |
| Spectral | RBF affinity built from correlation distance |
| BIRCH | PCA subclusters followed by Ward merging |
| Gaussian Mixture | Diagonal-covariance mixture on PCA embedding |
| Standard K-Means | Centroid clustering on PCA embedding |
| Greedy K-Medoids | Real medoids from correlation distance |

All methods receive equal weight. Their identities and resolved parameters are persisted and must not be changed after inspecting Valid/OOS.

## Consensus and final partition

For base label `z_m(i)` and `M=8`:

```text
A(i,j) = (1/M) * sum_m 1[z_m(i) = z_m(j)]
D(i,j) = 1 - A(i,j)
```

The agreement matrix must be finite, symmetric, bounded by `[0,1]`, and unit-diagonal. Average-linkage is applied to `D` and cut at the predeclared K.

## Stability and representatives

`cluster_stability` is a factor's mean agreement with other final-cluster members; singleton stability is one. `representative_stability` is the fraction of base methods that selected the factor as a representative. These are diagnostics. Final real representatives maximize:

```text
0.80 * robust Train quality + 0.20 * consensus-distance centrality
```

## Parameters and outputs

| Parameter | Meaning |
|---|---|
| `--curves` | Train curve CSV/Parquet |
| `--n-clusters` | Frozen final K; repeatable |
| `--gamma` | Spectral base-method RBF parameter |
| `--manifest` | Optional frozen universe |
| `--impute-missing` | Explicit Train-median imputation |
| `--random-state` | Shared seed for stochastic base methods |

Main artifacts are `ranked_factor_set.json`, `cluster_assignments.csv`, `consensus.npy`, `base_labels.npy`, `train_distance.npy`, `linkage.npy`, `method_metadata.json`, `audit_receipt.json`, and `factor_order.json`.

## Failure policy, complexity, and limitations

The run fails if any base method is invalid, non-converged, or does not produce K nonempty clusters; if the consensus matrix violates its invariants; if curves fail audit; or if the output path is unsafe. Pairwise storage is `O(N²)`, and total compute includes all eight methods. Equal weighting is transparent but does not imply statistical independence or equal quality. Stable co-assignment does not guarantee OOS efficacy.

See [algorithm details](references/algorithm.md).

## Research disclosure

Use only public, user-provided, or authorized data and record provenance. Persist the Train boundary, universe, K, gamma, seed, preprocessing, base parameters, assumptions, limitations, and deviations. Outputs are for quantitative research and education only, not investment advice or a return guarantee.

## Runnable implementation

```bash
python -m pip install -r requirements.txt
python scripts/run_consensus.py \
  --curves /path/to/train_curves.csv \
  --n-clusters 20 \
  --gamma 1.0 \
  --output-dir /path/to/output \
  --train-start 2020-01-01 \
  --train-end 2023-12-31 \
  --random-state 7
python -m pytest -q
```

## Entrypoints and status

- `SKILL.md`: canonical instructions and QuantSkills frontmatter.
- `references/algorithm.md`: ensemble, equations, stability, complexity.
- `references/protocol.md`: temporal, input-audit, and output contract.
- Catalog `02.factor-selection`; workflow `factor-screening`; validation `runnable`; license `GPL-3.0-only`.

