---
slug: lungcancer-xray
title: Chest X-ray classification with transfer learning
repo: https://github.com/omarelnabawi/LungCancer_XRay
status: Experiments completed, single-model pipeline
last_push: 2026-08
stack: [Python, PyTorch, torchvision, scikit-learn, TensorBoard, Streamlit, OpenCV, Pandas]
---
## What it is
A chest X-ray classification pipeline that compares transfer-learning models, built from the NIH ChestX-ray data and a Kaggle pneumonia dataset, with a Streamlit front end.

## What is built (verified in the repository)
- **Data pipeline**: loaders for the two datasets, preprocessing, train/validation/test splitting, transforms and data loaders, plus an EDA script.
- **Models**: pretrained ResNet18 and EfficientNet-B0 with frozen feature extractors and a new classifier head (dropout + linear layer).
- **Training details**: class-weighted cross-entropy (`compute_class_weight`) to handle imbalance, Adam on the classifier, `ReduceLROnPlateau` scheduling, per-epoch checkpoints, and TensorBoard tracking of loss and accuracy for each run.
- **Evaluation script** and a Streamlit app (`app.py`).
- **Results as recorded in checkpoint names** (the README gives no metrics): ResNet18 best checkpoints show test accuracy about 0.72-0.74; EfficientNet-B0 checkpoints show validation accuracy about 0.73-0.74. Accuracy is therefore around 74%, i.e. a baseline rather than a clinical-grade model.

## Notes
Datasets are not committed. Saved model weights and TensorBoard logs are committed. This is an educational experiment, not a diagnostic tool.
