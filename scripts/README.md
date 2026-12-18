# Scripts

Install dependencies with `python -m pip install -r requirements.txt`. Run `run_consensus.py` from the repository root:

```bash
python scripts/run_consensus.py \
  --curves /path/to/train_curves.csv \
  --n-clusters 20 \
  --output-dir /path/to/output \
  --train-start 2020-01-01 \
  --train-end 2023-12-31
```

The command writes a registered ranked factor set, assignments, method metadata and receipts. `consensus.npy`, `base_labels.npy`, `linkage.npy`, and `train_distance.npy` preserve the equal-weight ensemble evidence. Outputs belong outside the repository or under an ignored output directory.
