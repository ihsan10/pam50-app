# PAM50 subtype model: notes (version 1.0.0)

## What this model is, in one paragraph

It takes the expression of 50 genes from one breast tumour (RNA-seq, scale `log2(FPKM + 0.1)`) and returns a probability for each of five PAM50 subtypes: Basal, Her2, LumA, LumB, Normal. If the top probability is below **0.65**, the app should show "uncertain" instead of a subtype.

**Read this first: the labels are not independent clinical truth.** The PAM50 subtype of each sample in GSE96058 was itself produced by the PAM50 algorithm (the Parker method) from the same kind of 50-gene expression data. So this model learns to *reproduce that algorithm's answer*. Every accuracy figure below means "agreement with the PAM50 algorithm", not "correct diagnosis". It is a research tool and must not be used to make clinical decisions.

## What was trained

- **Data:** GSE96058 (SCAN-B), 3,409 samples: 3,273 patients plus 136 technical replicates (the same tumour sequenced twice). Two sequencing instruments are included: HiSeq 2000 and NextSeq 500.
- **Unit of analysis:** the patient. Each patient appears once in training and testing (their original sample). Replicates were kept out of training and used only to measure reproducibility. This stops the same tumour from sitting on both sides of a split.
- **Split:** 80/20, stratified by subtype, at patient level. 2,618 patients for development (training + tuning), 655 held out as the test set. The test set was evaluated once, after every choice was fixed.
- **Model:** XGBoost (gradient-boosted decision trees) on the 50 genes, with class weights so that small subtypes are not ignored. Settings were chosen by 5-fold cross-validation on the development set only.
- **Compared against:** logistic regression, and two nearest-centroid baselines (a simple one and a Parker-style one that is *not* the real algorithm).
- **Uncertain threshold (0.65):** chosen on development data by a rule set in advance: the lowest threshold at which answered samples are at least 95% correct while at least 80% of samples are still answered.

## How it was evaluated

- Patient-level cross-validation on the development set, then one look at the test set.
- A shuffled-label control (labels randomly mixed): macro F1 fell to 0.19, so the model is learning real signal, not an artefact of the pipeline.
- Paired bootstrap (1,000 resamples) for differences between models.
- Calibration (do stated probabilities match how often the model is right?), replicate reproducibility, results per instrument, and an applicability-domain check.

## Results on the held-out test set (655 patients)

| Model | Macro F1 | Balanced accuracy | Accuracy |
|---|---|---|---|
| **XGBoost (shipped)** | **0.897** | 0.904 | 0.922 |
| Logistic regression | 0.910 | n/a | n/a |
| Simple centroid baseline | 0.808 | n/a | n/a |
| Parker-style centroid baseline | 0.750 | n/a | n/a |

Cross-validation macro F1 on the development set was 0.902, which matches the test result closely.

Per-subtype recall (the share of true cases that were found):

| Basal | Her2 | LumA | LumB | Normal |
|---|---|---|---|---|
| 0.956 | 0.938 | 0.931 | 0.925 | **0.773** |

Test patients per subtype: Basal 68, Her2 65, LumA 332, LumB 146, Normal 44.

Confusion matrix (rows = algorithm label, columns = model prediction):

| | Basal | Her2 | LumA | LumB | Normal |
|---|---|---|---|---|---|
| Basal | 65 | 1 | 0 | 0 | 2 |
| Her2 | 0 | 61 | 1 | 2 | 1 |
| LumA | 1 | 2 | 309 | 12 | 8 |
| LumB | 0 | 3 | 7 | 135 | 1 |
| Normal | 2 | 1 | 7 | 0 | 34 |

- **Calibration:** good. Brier score 0.1106, log loss 0.1874, expected calibration error 0.020. The 0.8 to 0.9 confidence band was a little overconfident (stated 0.858, actual 0.763, 59 patients). Temperature scaling (a rescaling of probabilities) did not help, so it was not applied.
- **Uncertain rule at 0.65:** the model answers 92.5% of test patients and is right on 95.5% of those it answers. 49 of 655 (7.5%) are shown as "uncertain".
- **By instrument:** HiSeq (591 patients) accuracy 0.915, macro F1 0.889. NextSeq (64 patients) accuracy 0.984, macro F1 0.983. NextSeq is too small to conclude it is easier.
- **Replicates:** in the 28 test replicate pairs, the model gave the same prediction for both copies every time. The algorithm's own labels agreed for 96.4% of pairs. Across all 136 replicates in the dataset, the algorithm gave different labels to 7 (5.1%), mostly LumA/LumB. That shows many tumours sit near a subtype boundary.

## Limits (what this model does not tell you)

1. **It measures agreement with an algorithm, not truth.** See the top of this page.
2. **XGBoost is not better than logistic regression here.** The difference on the test set (XGBoost minus LR macro F1: -0.012, interval -0.040 to +0.014) includes zero. XGBoost is in the bundle because the app loads `model.json`. A simpler linear model would perform the same.
3. **Normal is the weakest class** (recall 0.773, 44 test patients, so the figure is also noisy). Normal-like is the subtype the algorithm separates least cleanly. Treat a "Normal" prediction, and a missed Normal, with extra caution.
4. **LumA vs LumB is the commonest confusion** (12 LumA called LumB, 7 LumB called LumA). This is also where the algorithm's own replicates disagree.
5. **The input scale is not checked.** The model needs `log2(FPKM + 0.1)`. The app can reject values below -3.32 (the floor, log2(0.1)), but data on a different scale, such as `log2(FPKM + 1)`, would mostly pass that check and produce confident but wrong results. Whoever feeds the app must convert the data to the right scale.
6. **One cohort, one lab pipeline.** All data come from SCAN-B (Swedish patients). There has been no external validation on another cohort, platform or normalisation. Performance elsewhere may be lower.
7. **The applicability flag is a warning, not an error detector.** `applicability.json` (an optional extra, not part of the agreed contract) flags inputs far from the training data: 6 of 655 test patients. It does not reliably predict which predictions are wrong.
8. **Class balance:** LumA is about half of the data. The model uses class weights, but rare classes still have fewer examples to learn from.
9. **Possible later improvement (not done):** adding five Parker-similarity features gave about +0.02 macro F1 in a development-only check. It would need 55 inputs and so changes the model file contract. It was not adopted.

## Files

`model_bundle/model.json` (XGBoost booster, saved with `save_model`, no pickle), `model_bundle/meta.json` (classes, genes in model column order, input scale, uncertain threshold, version, training data, test metrics, sizes, label note), and optionally `model_bundle/applicability.json`. `check_bundle.py` loads only `model.json` and `meta.json`, and reproduces all 655 test predictions with a largest probability difference of 8.7e-08.
