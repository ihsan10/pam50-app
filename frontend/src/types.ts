export interface ModelInfo {
  version: string; is_dev: boolean; note: string; classes: string[]; genes: string[]
  input_scale: string; uncertain_below: number
  training: { n: number; class_counts: Record<string, number>; sample_mean: number; sample_mean_sd: number }
  test: { n: number }; groups: Record<string, string[]>
}
export interface Issue { level: 'error' | 'warning'; code: string; message: string; gene: string | null }
export interface ValidationReport {
  sample_id: string; ok: boolean; issues: Issue[]; genes_present: number; genes_expected: number; z_sample_mean: number | null
}
export interface Prediction {
  sample_id: string; subtype: string | null; probabilities: Record<string, number> | null
  confidence: number | null; uncertain: boolean | null; runner_up: string | null; validation: ValidationReport
}
export type CellValue = number | string | null
export interface Sample { id: string; genes: Record<string, CellValue> }
export interface Demo { id: string; reference_label: string; genes: Record<string, number> }
export interface Contribution { gene: string; value: number; contribution: number; group: string; cohort_median: number }
export interface Explanation { sample_id: string; target: string; base_value: number; contributions: Contribution[] }
export interface Projected { sample_id: string; x: number; y: number }
export interface PerClass { label: string; precision: number; recall: number; f1: number; support: number }
export interface Reference {
  overall: Record<string, { median: number; mean: number; std: number; min: number; max: number }>
  gene_stats: Record<string, Record<string, number[]>>; quantiles: number[]
  pca: { explained: number[]; background: { x: number; y: number; label: string }[] }
  performance: {
    accuracy: number; balanced_accuracy: number; macro_f1: number; per_class: PerClass[]
    confusion: number[][]; labels: string[]
    calibration: { bin: string; mean_confidence: number; accuracy: number; n: number }[]
    uncertain_coverage: number; uncertain_accuracy: number
  }
}
