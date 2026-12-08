# PAM50 subtype model: notes (version 2.0.0, logistic regression)

## What this model is, in one paragraph

It takes the expression of 50 genes from one breast tumour (RNA-seq, scale `log2(FPKM + 0.1)`) and returns a probability for each of five PAM50 subtypes: Basal, Her2, LumA, LumB, Normal. If the top probability is below **0.70** (`uncertain_below` in `meta.json`), the app should show "uncertain" instead of a subtype.

**Read this first: the labels are not independent clinical truth.** The PAM50 subtype of each sample in GSE96058 was itself produced by the PAM50 algorithm (the Parker method) from the same kind of 50-gene expression data. So this model learns to *reproduce that algorithm's answer*. Every accuracy figure below means "agreement with the PAM50 algorithm", not "correct diagnosis". It is a research tool and must not be used to make clinical decisions.

## Decision: why logistic regression is the shipped model

We trained two serious candidates, XGBoost (many small decision trees) and logistic regression (one weighted sum per subtype), and compared them with the same patient-level splits and the same tuning effort. They performed the same within noise. In cross-validation on the development patients both reached macro F1 0.902. On the held-out test set logistic regression scored 0.910 against 0.897 for XGBoost, and the 95% interval for XGBoost minus logistic regression (-0.040 to +0.014) includes zero. When two models are equally accurate, the simpler one is the better choice: logistic regression is just 5 x 50 weights, so anyone can read which genes push toward which subtype, it can be exported as plain numbers in JSON, and the app can run it with a few lines of arithmetic and no machine-learning library.

**What this decision does and does not rest on.** It rests on the tie in development cross-validation and on simplicity, not on logistic regression having scored higher on the test set. The test set had already been used once, in the first final report, where both models were scored, before this decision was made. It was looked at again only to report this model's numbers (the refit reproduced the first-look macro F1 exactly, 0.9098); the regularisation strength (C = 1), the "uncertain" threshold and every other setting were fixed using development patients only, and nothing was retuned on the test set. The test numbers for the shipped model are therefore honest, but they are not a fresh, untouched estimate, and the model was chosen after the test set had been seen. A truly untouched check would need new patients (see Limits).

## What was trained

- **Data:** GSE96058 (SCAN-B), 3,409 samples: 3,273 patients plus 136 technical replicates (the same tumour sequenced twice). Two sequencing instruments are included: HiSeq 2000 (2,969 patients) and NextSeq 500 (304 patients).
- **Unit of analysis:** the patient. Each patient appears once in training and testing (their original sample). Replicates were kept out of training and used only to measure reproducibility. This stops the same tumour from sitting on both sides of a split.
- **Split:** 80/20, stratified by subtype, at patient level. 2,618 patients for development (training + tuning), 655 held out as the test set.
- **Model:** logistic regression with balanced class weights (small subtypes count as much as LumA) on the 50 genes. Each gene is first standardised (subtract its mean, divide by its standard deviation, both taken from the development patients and stored in `model.json`). The regularisation strength C = 1 was chosen by 5-fold cross-validation on the development set only.
- **Prediction rule (this is all the app does):** `z = (x - mean) / scale`, `logits = coef @ z + intercept`, `probabilities = softmax(logits)`.
- **Compared against:** XGBoost, and two nearest-centroid baselines (a simple one and a Parker-style one that is *not* the real algorithm).
- **Uncertain threshold (0.70):** chosen on development cross-validation predictions by a rule set in advance: the lowest threshold at which answered samples are at least 95% correct while at least 80% of samples are still answered.

## How it was evaluated

- Patient-level cross-validation on the development set, then the held-out test set (already used once; see the decision paragraph).
- A shuffled-label control (labels randomly mixed) on the pipeline: macro F1 fell to 0.19, so the pipeline learns real signal, not an artefact.
- Paired bootstrap (1,000 resamples) for differences between models.
- Calibration (do stated probabilities match how often the model is right?), replicate reproducibility, results per instrument, and an applicability-domain check.
- The exported file is verified by `check_bundle.py`, which uses only numpy and `model.json`/`meta.json`. On all 655 test patients it reproduces scikit-learn's probabilities (largest difference 3.3e-16) and gives the same class every time.

## Results on the held-out test set (655 patients)

| Model | Macro F1 | Balanced accuracy | Accuracy |
|---|---|---|---|
| **Logistic regression (shipped)** | **0.910** | **0.926** | **0.930** |
| XGBoost (comparison) | 0.897 | 0.904 | 0.922 |
| Simple centroid baseline | 0.808 | n/a | n/a |
| Parker-style centroid baseline | 0.750 | n/a | n/a |

Development cross-validation macro F1 of the shipped model: 0.902 (balanced accuracy 0.926, accuracy 0.923).

Per-subtype performance of the shipped model (recall = share of true cases found; precision = share of the model's calls that were right):

| | Basal | Her2 | LumA | LumB | Normal |
|---|---|---|---|---|---|
| Recall | 0.971 | 0.938 | 0.931 | 0.925 | 0.864 |
| Precision | 0.957 | 0.910 | 0.966 | 0.918 | 0.731 |
| Test patients | 68 | 65 | 332 | 146 | 44 |

XGBoost recall for comparison: Basal 0.956, Her2 0.938, LumA 0.931, LumB 0.925, Normal 0.773. The only visible difference is Normal, and it comes with a cost: logistic regression calls more LumA tumours "Normal" (10, against 8 for XGBoost), so its Normal precision is only 0.731.

Confusion matrix of the shipped model (rows = algorithm label, columns = model prediction):

| | Basal | Her2 | LumA | LumB | Normal |
|---|---|---|---|---|---|
| Basal | 66 | 0 | 0 | 0 | 2 |
| Her2 | 1 | 61 | 1 | 0 | 2 |
| LumA | 0 | 1 | 309 | 12 | 10 |
| LumB | 0 | 4 | 7 | 135 | 0 |
| Normal | 2 | 1 | 3 | 0 | 38 |

- **Calibration:** Brier score 0.1031, log loss 0.1848, expected calibration error (ECE) 0.024 on the test set (0.020 in development cross-validation). The very confident predictions (above 0.9, about 83% of patients) are well calibrated: stated 0.992, actual 0.984. The middle range is over-confident: in the 0.8 to 0.9 band the model stated 0.86 but was right 68% of the time on the test set (74% in development; 40 patients on test), and the 0.6 to 0.7 band showed the same pattern in development (stated 0.65, right 52%). So treat mid-range probabilities as less reliable than they look. A temperature rescaling fitted on development data (T = 1.25) would improve ECE in development from 0.020 to 0.006; it is **not applied**, and the app uses the raw probabilities.
- **Uncertain rule at 0.70:** in development it answered 92.8% of patients with 95.5% right. On the test set it answers 92.7% of patients and is right 95.7% of the time when it answers; 48 of 655 (7.3%) are shown as "uncertain".
- **By instrument:** HiSeq (591 patients) accuracy 0.929, macro F1 0.908. NextSeq (64 patients) accuracy 0.938, macro F1 0.916. NextSeq is too small to conclude anything, and the two instruments look similar for this model.
- **Replicates:** in the 28 test replicate pairs the model gave the same prediction for both copies in 27 (96.4%). The algorithm's own labels agreed for the same share (96.4%). XGBoost agreed in all 28; with this few pairs that is one pair of difference, not a finding. Across all 136 replicates in the dataset the algorithm gave different labels to 7 (5.1%), mostly LumA/LumB, which shows that many tumours sit near a subtype boundary.
- **Applicability flag:** 6 of 655 test patients (0.9%) flagged as unusual. The flag depends only on the genes, so it is the same for both models.

## What the weights say

Because each gene is standardised, the weights in `model.json` are comparable across genes: a positive weight means higher expression of that gene pushes toward that subtype, a negative weight pushes away. The largest weights per subtype, from the export report (full table in outputs/lr_coefficients.csv, not committed):

- **Basal:** FOXC1 (+), CDH3 (+), KRT17 (+); FOXA1 (-), PGR (-), CXXC5 (-)
- **Her2:** ERBB2 (+); ESR1 (-), SLC39A6 (-), KRT14 (-), SFRP1 (-), FOXC1 (-)
- **LumA:** FOXA1 (+), PGR (+), NAT1 (+), SLC39A6 (+), MAPT (+); CDH3 (-)
- **LumB:** ESR1 (+), BIRC5 (+); CDH3 (-), SFRP1 (-), FOXC1 (-), KRT17 (-)
- **Normal:** MIA (+), KRT14 (+), SFRP1 (+); ANLN (-), NAT1 (-), MMP11 (-)

Much of this reads sensibly against known PAM50 biology (basal-like genes push toward Basal, ERBB2 toward Her2, hormone-receptor genes toward the luminal subtypes, a proliferation gene toward LumB). It still needs a review by someone with biological expertise before anyone calls it biologically meaningful. These weights describe how this model separates the PAM50 labels; they are associations, and because many of the 50 genes are strongly correlated, an individual weight should not be read as that gene's independent effect.

## Limits (what this model does not tell you)

1. **It measures agreement with an algorithm, not truth.** See the top of this page.
2. **The test numbers are not a fresh estimate.** The model was selected after the test set had been used once. An external or newly collected set of patients is the only clean check.
3. **Logistic regression is not better than XGBoost here, just as good and simpler.** If a future cohort shows a gap, revisit the choice.
4. **Normal is the weakest class** (44 test patients, so its numbers are noisy). Precision is 0.731: of the patients the model calls Normal, about one in four is not, mostly LumA.
5. **LumA vs LumB is the commonest confusion** (12 LumA called LumB, 7 LumB called LumA) and is also where the algorithm's own replicates disagree.
6. **Mid-range probabilities are over-confident** (see Calibration). Only the "uncertain" cut-off at 0.70 is validated; do not present 0.8 to the user as "80% sure".
7. **The input scale is not checked.** The model needs `log2(FPKM + 0.1)`. The app can reject values below -3.32 (the floor, log2(0.1)), but data on a different scale, such as `log2(FPKM + 1)`, would mostly pass that check and give confident but wrong answers. Whoever feeds the app must convert to the right scale.
8. **The standardisation numbers belong to the model.** The app must apply `mean` and `scale` from `model.json` exactly as stored and must never re-standardise using the user's own sample or batch.
9. **One cohort, one lab pipeline.** All data come from SCAN-B (Swedish patients). There has been no external validation on another cohort, platform or normalisation.
10. **The applicability flag is a warning, not an error detector.** `applicability.json` (an optional extra, not part of the agreed contract) flags inputs far from the training data; it does not reliably predict which predictions are wrong.
11. **Class balance:** LumA is about half of the data. Class weights compensate, but rare classes still have fewer examples.
12. **Possible later improvement (not done):** adding five Parker-similarity features gave about +0.02 macro F1 in a development-only check on XGBoost. It would need 55 inputs and so changes the file contract.

## Files

`model_bundle/model.json` (logistic regression as plain numbers: `coef` 5 x 50, `intercept` 5, `mean` 50, `scale` 50, plus `classes`, `genes` and `model_type`; no pickle), `model_bundle/meta.json` (the agreed keys: classes, genes in model column order, input scale, uncertain threshold, version, training data, test metrics, sizes, label note, **plus** `model_type: "logistic_regression"`), and optionally `model_bundle/applicability.json`. The XGBoost comparison model (version 1.0.0) is meant to be kept in `model_bundle_xgboost/` and is not used by the app. Because the file format changed, the shipped version is **2.0.0**. The app must read `model_type` and use the logistic-regression prediction rule above; an app that still loads `model.json` with the xgboost library will not work with this bundle.