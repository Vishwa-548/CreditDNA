Trained model artifacts (.joblib files) are stored here after running `ml/train.py`.
Git-ignored (binary blobs). Requires `ml/data/SBAnational.csv` to exist — see
`docs/DATASET.md`.

```
python ml/train.py   # trains LR/RF/XGBoost on the real SBA dataset, saves models + metadata
```

See `docs/ML_MODEL.md` for the feature list, metrics, and model-selection rationale.
