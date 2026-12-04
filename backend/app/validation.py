"""Input checks. A sample is predictable only if it has no error-level issues."""
import math
from .genes import ALIASES
from .schemas import Issue, ValidationReport

LOW, HIGH = -5.0, 20.0  # outside this range the values are not log2(FPKM+0.1)


def normalise_keys(raw: dict) -> tuple[dict, list[Issue]]:
    """Upper-case keys, apply aliases, flag duplicates introduced by aliasing."""
    out, issues = {}, []
    for k, v in raw.items():
        key = str(k).strip().upper()
        mapped = ALIASES.get(key, key)
        if mapped != key:
            issues.append(Issue(level="warning", code="alias", gene=mapped, message=f"{key} was read as {mapped}."))
        if mapped in out:
            issues.append(Issue(level="error", code="duplicate", gene=mapped, message=f"{mapped} appears more than once."))
            continue
        out[mapped] = v
    return out, issues


def validate_sample(sample_id: str, raw: dict, genes: list[str], training: dict, scale_ok: bool, scale: str, expected_scale: str):
    issues: list[Issue] = []
    if not scale_ok:
        issues.append(Issue(level="error", code="unsupported_scale",
                            message=f"This model expects {expected_scale}. You declared {scale}."))
    data, key_issues = normalise_keys(raw)
    issues += key_issues
    values: dict[str, float] = {}
    for g in genes:
        if g not in data or data[g] in (None, ""):
            issues.append(Issue(level="error", code="missing_gene", gene=g, message=f"{g} is missing."))
            continue
        try:
            v = float(data[g])
        except (TypeError, ValueError):
            issues.append(Issue(level="error", code="not_numeric", gene=g, message=f"{g} is not a number: {data[g]!r}."))
            continue
        if not math.isfinite(v):
            issues.append(Issue(level="error", code="not_finite", gene=g, message=f"{g} is not finite."))
            continue
        if v < LOW or v > HIGH:
            issues.append(Issue(level="error", code="out_of_range", gene=g,
                                message=f"{g} = {v:g} is outside {LOW:g} to {HIGH:g}. Raw counts or TPM?"))
            continue
        values[g] = v
    z = None
    if len(values) == len(genes):
        m = sum(values.values()) / len(values)
        sd = training["sample_mean_sd"] or 1.0
        z = (m - training["sample_mean"]) / sd
        if abs(z) > 4:
            issues.append(Issue(level="warning", code="unusual_level",
                                message=f"Overall expression is {abs(z):.1f} SD from the training cohort. Check normalisation."))
    ok = not any(i.level == "error" for i in issues)
    rep = ValidationReport(sample_id=sample_id, ok=ok, issues=issues, genes_present=len(values),
                           genes_expected=len(genes), z_sample_mean=z)
    return rep, values
