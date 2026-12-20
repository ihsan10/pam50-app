// Sources for the "Learn more" section. Rules for this file:
//  - only published research or dataset pages that explain, never medical advice or treatment guidance
//  - a person must open every link and confirm it says what its title says
//  - `checked` is the date it was last opened and confirmed (YYYY-MM-DD); null means "not opened yet"

export interface LearnLink {
  title: string
  source: string
  url: string
  checked: string | null
}

const PARKER: LearnLink = {
  title: 'Supervised risk predictor of breast cancer based on intrinsic subtypes (the PAM50 method paper)',
  source: 'Journal of Clinical Oncology, 2009',
  url: 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2667820/',
  checked: '2026-12-20',
}

const GEO: LearnLink = {
  title: 'GSE96058: the SCAN-B breast tumour RNA-sequencing dataset the model was trained on',
  source: 'NCBI Gene Expression Omnibus',
  url: 'https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE96058',
  checked: null,
}

const BASAL_FEATURES: LearnLink = {
  title: 'Morphological and pathological features of basal-like breast cancer',
  source: 'Translational Cancer Research, 2019',
  url: 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8797286/',
  checked: '2026-12-20',
}

const TCGA: LearnLink = {
  title: 'Comprehensive molecular portraits of human breast tumors (the four main subtypes compared)',
  source: 'Nature, 2012',
  url: 'https://pmc.ncbi.nlm.nih.gov/articles/PMC3465532/',
  checked: '2026-12-20',
}

const SORLIE_2001: LearnLink = {
  title: 'Gene expression patterns of breast carcinomas distinguish tumor subclasses with clinical implications',
  source: 'PNAS, 2001',
  url: 'https://pmc.ncbi.nlm.nih.gov/articles/PMC58566/',
  checked: '2026-12-20',
}

const SORLIE_2003: LearnLink = {
  title: 'Repeated observation of breast tumor subtypes in independent gene expression data sets',
  source: 'PNAS, 2003',
  url: 'https://pmc.ncbi.nlm.nih.gov/articles/PMC166244/',
  checked: '2026-12-20',
}

const STABILITY: LearnLink = {
  title: 'Perturbation and stability of PAM50 subtyping in population-based primary invasive breast cancer',
  source: 'npj Breast Cancer, 2023',
  url: 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10587090/',
  checked: '2026-12-20',
}

const PORTRAITS: LearnLink = {
  title: 'Deconstructing the molecular portraits of breast cancer',
  source: 'Molecular Oncology, 2011',
  url: 'https://pmc.ncbi.nlm.nih.gov/articles/PMC5528267/',
  checked: '2026-12-20',
}

export const GENERAL_LINKS: LearnLink[] = [PARKER, GEO]

// Keys are the subtype names the API returns.
export const SUBTYPE_LINKS: Record<string, LearnLink[]> = {
  Basal: [BASAL_FEATURES, TCGA, SORLIE_2001],
  Her2: [SORLIE_2001, TCGA, SORLIE_2003],
  LumA: [SORLIE_2001, SORLIE_2003, TCGA],
  LumB: [SORLIE_2003, TCGA, STABILITY],
  Normal: [PORTRAITS, STABILITY, SORLIE_2001],
}
