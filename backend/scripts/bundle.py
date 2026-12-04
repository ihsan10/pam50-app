"""Shared bundle writer: model.json + meta.json + reference.json."""
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, balanced_accuracy_score


def build_bundle(model, genes, classes, Xtr, ytr, Xte, yte, out: Path, *, version, is_dev, note="",
                 input_scale="log2(FPKM+0.1)", uncertain_below=0.6, n_background=700, seed=0):
    out.mkdir(parents=True, exist_ok=True)
    model.get_booster().save_model(str(out / "model.json"))
    k = len(classes)
    Xtr, Xte = np.asarray(Xtr, float), np.asarray(Xte, float)
    ytr, yte = np.asarray(ytr), np.asarray(yte)

    # --- PCA (standardised) for the live sample map
    mean, std = Xtr.mean(0), Xtr.std(0) + 1e-9
    Z = (Xtr - mean) / std
    _, s, vt = np.linalg.svd(Z, full_matrices=False)
    comps = vt[:2]
    expl = (s ** 2 / (s ** 2).sum())[:2]
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(Z), size=min(n_background, len(Z)), replace=False)
    bg = Z[idx] @ comps.T

    # --- held-out performance
    proba = model.predict_proba(Xte)
    pred = proba.argmax(1)
    cm = confusion_matrix(yte, pred, labels=range(k))
    p, r, f, sup = precision_recall_fscore_support(yte, pred, labels=range(k), zero_division=0)
    per_class = [dict(label=classes[i], precision=float(p[i]), recall=float(r[i]), f1=float(f[i]), support=int(sup[i])) for i in range(k)]
    conf = proba.max(1)
    cal = []
    for lo in np.arange(0.2, 1.0, 0.1):
        m = (conf >= lo) & (conf < lo + 0.1 + (1e-9 if lo > 0.85 else 0))
        if m.sum() >= 5:
            cal.append(dict(bin=f"{lo:.1f}-{lo+0.1:.1f}", mean_confidence=float(conf[m].mean()),
                            accuracy=float((pred[m] == yte[m]).mean()), n=int(m.sum())))
    ucov = float((conf >= uncertain_below).mean())
    uacc = float((pred[conf >= uncertain_below] == yte[conf >= uncertain_below]).mean())

    # --- per-class gene summaries for profile plots (quantiles)
    qs = [5, 25, 50, 75, 95]
    gene_stats = {g: {classes[c]: [float(v) for v in np.percentile(Xtr[ytr == c, j], qs)] for c in range(k)}
                  for j, g in enumerate(genes)}
    overall = {g: dict(median=float(np.median(Xtr[:, j])), mean=float(mean[j]), std=float(std[j] if std[j] > 1e-6 else 0), min=float(Xtr[:, j].min()), max=float(Xtr[:, j].max())) for j, g in enumerate(genes)}
    sample_means = Xtr.mean(1)

    meta = dict(version=version, is_dev=is_dev, note=note, classes=list(classes), genes=list(genes),
                input_scale=input_scale, uncertain_below=uncertain_below,
                training=dict(n=int(len(Xtr)), class_counts={classes[c]: int((ytr == c).sum()) for c in range(k)},
                              sample_mean=float(sample_means.mean()), sample_mean_sd=float(sample_means.std())),
                test=dict(n=int(len(Xte))))
    ref = dict(
        overall=overall, gene_stats=gene_stats, quantiles=qs,
        pca=dict(mean=mean.tolist(), std=std.tolist(), components=comps.tolist(), explained=expl.tolist(),
                 background=[dict(x=float(bg[i, 0]), y=float(bg[i, 1]), label=classes[int(ytr[j])]) for i, j in enumerate(idx)]),
        performance=dict(accuracy=float((pred == yte).mean()), balanced_accuracy=float(balanced_accuracy_score(yte, pred)),
                         macro_f1=float(f.mean()), per_class=per_class, confusion=cm.tolist(), labels=list(classes),
                         calibration=cal, uncertain_coverage=ucov, uncertain_accuracy=uacc),
    )
    # demo samples: a few held-out rows per class
    demos = []
    for c in range(k):
        rows = np.where(yte == c)[0][:2]
        for n, i in enumerate(rows):
            demos.append(dict(id=f"demo-{classes[c]}-{n+1}", reference_label=classes[int(yte[i])],
                              genes={g: round(float(Xte[i, j]), 3) for j, g in enumerate(genes)}))
    ref["demos"] = demos
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    (out / "reference.json").write_text(json.dumps(ref))
