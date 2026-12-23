export interface ModelInfo {
  version: string
  model_type: string
  classes: string[]
  genes: string[]
  input_scale: string
  uncertain_below: number
  metrics: {
    macro_f1: number
    balanced_accuracy: number
    per_subtype_recall: Record<string, number>
  }
  trained_on: string
  n_train: number
  n_test: number
  label_note: string
}

export interface PredictRequest {
  values: Record<string, number>
}

export interface PredictResponse {
  subtype: string
  probabilities: Record<string, number>
  uncertain: boolean
}

export interface GeneContribution {
  gene: string
  contribution: number
  value: number
  training_mean: number
}

export interface ExplainResponse {
  subtype: string
  genes: GeneContribution[]
}

export interface ProjectResponse {
  sample: { x: number; y: number }
  classes: string[]
  points: [number, number, number][]
  explained: [number, number]
}

export interface BatchResponse {
  results: (
    | { name: string; ok: true; result: PredictResponse }
    | { name: string; ok: false; error: string }
  )[]
}
