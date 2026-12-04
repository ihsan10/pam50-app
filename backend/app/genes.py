"""PAM50 gene list (Parker et al., 2009) and common aliases."""

PAM50 = [
    "ACTR3B", "ANLN", "BAG1", "BCL2", "BIRC5", "BLVRA", "CCNB1", "CCNE1", "CDC20", "CDC6",
    "CDH3", "CENPF", "CEP55", "CXXC5", "EGFR", "ERBB2", "ESR1", "EXO1", "FGFR4", "FOXA1",
    "FOXC1", "GPR160", "GRB7", "KIF2C", "KRT14", "KRT17", "KRT5", "MAPT", "MDM2", "MELK",
    "MIA", "MKI67", "MLPH", "MMP11", "MYBL2", "MYC", "NAT1", "NDC80", "NUF2", "ORC6",
    "PGR", "PHGDH", "PTTG1", "RRM2", "SFRP1", "SLC39A6", "TMEM45B", "TYMS", "UBE2C", "UBE2T",
]
assert len(PAM50) == 50 and len(set(PAM50)) == 50

# Older symbols that appear in published matrices.
ALIASES = {"KNTC2": "NDC80", "ORC6L": "ORC6"}

# Biological grouping, used only for display.
GROUPS = {
    "Luminal / ER": ["ESR1", "PGR", "FOXA1", "MLPH", "BCL2", "MAPT", "NAT1", "GPR160", "SLC39A6", "BAG1", "CXXC5", "TMEM45B", "BLVRA", "MMP11", "FGFR4"],
    "Proliferation": ["MKI67", "CCNB1", "CCNE1", "CDC20", "CDC6", "CENPF", "CEP55", "EXO1", "KIF2C", "MELK", "MYBL2", "NDC80", "NUF2", "ORC6", "PTTG1", "RRM2", "TYMS", "UBE2C", "UBE2T", "ANLN", "BIRC5"],
    "HER2": ["ERBB2", "GRB7"],
    "Basal": ["KRT5", "KRT14", "KRT17", "CDH3", "FOXC1", "EGFR", "SFRP1", "MIA", "ACTR3B", "PHGDH", "MYC", "MDM2"],
}
GROUP_OF = {g: k for k, v in GROUPS.items() for g in v}
assert set(GROUP_OF) == set(PAM50), set(PAM50) ^ set(GROUP_OF)
