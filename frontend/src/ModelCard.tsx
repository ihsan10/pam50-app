import type { ModelInfo } from './types'

const NOTES_URL = 'https://github.com/ihsan10/pam50-app/blob/main/docs/model-notes.md'

// Every number on this page comes from the model data (/api/model). None is typed here.
function ModelCard({ model }: { model: ModelInfo }) {
  const { metrics } = model

  return (
    <div className="method">
      <h3>The model</h3>
      <p>
        Version {model.version}: {model.model_type.replace(/_/g, ' ')}. For each of the{' '}
        {model.classes.length} subtypes ({model.classes.join(', ')}) it adds up a weighted score
        from the levels of {model.genes.length} genes, then turns the scores into probabilities
        that add up to one. Because it is a plain weighted sum, the Evidence section can show
        which genes pushed a call.
      </p>

      <h3>Data and split</h3>
      <p>Trained on {model.trained_on}.</p>
      <p>
        {model.n_train.toLocaleString('en-US')} patients were used to build the model and{' '}
        {model.n_test.toLocaleString('en-US')} different patients were held back to test it. Each
        patient is on one side only.
      </p>

      <h3>How well it agrees with the PAM50 algorithm</h3>
      <p>Measured on the held-out patients.</p>
      <ul>
        <li>
          <strong>Macro F1: {metrics.macro_f1.toFixed(3)}.</strong> Agreement averaged over the
          subtypes, so a small subtype counts as much as a large one.
        </li>
        <li>
          <strong>Balanced accuracy: {metrics.balanced_accuracy.toFixed(3)}.</strong> The share of
          each subtype that was found, averaged over the subtypes.
        </li>
      </ul>
      <h4>Recall per subtype</h4>
      <p>The share of patients of each subtype that the model found.</p>
      <table>
        <thead>
          <tr>
            <th scope="col">Subtype</th>
            <th scope="col">Recall</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(metrics.per_subtype_recall).map(([name, recall]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              <td>{recall.toFixed(3)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Input scale</h3>
      <p>
        Values must be on the {model.input_scale} scale. Data on another scale can give confident
        answers that are wrong, and the app cannot detect every case. Convert your data before you
        upload it.
      </p>

      <h3>What the labels are</h3>
      <p>{model.label_note}</p>

      <h3>When it does not answer</h3>
      <p>
        If the highest probability is below {model.uncertain_below.toFixed(2)}, the app reports
        &quot;Uncertain&quot; and names no subtype.
      </p>

      <h3>Limits</h3>
      <ul>
        <li>
          <strong>Agreement, not truth.</strong> The labels come from the PAM50 algorithm, so every
          figure above measures agreement with it, not whether a tumour was classified correctly.
        </li>
        <li>
          <strong>One cohort.</strong> The model was trained and tested on one public cohort
          (SCAN-B). It has not been checked on another cohort, lab or platform.
        </li>
        <li>
          <strong>Normal is the weakest call.</strong> It is the subtype the model finds least
          reliably, and some tumours it calls Normal are not.
        </li>
        <li>
          <strong>Mid-range probabilities are over-confident.</strong> A probability in the middle
          range looks more certain than it deserves. Treat it with care and never read it as a
          percentage chance.
        </li>
        <li>
          <strong>The input scale cannot be fully checked.</strong> The app rejects impossible
          values but cannot tell every wrong scale apart.
        </li>
        <li>
          <strong>Research use only.</strong> A result is not a diagnosis and must not guide
          medical decisions.
        </li>
      </ul>

      <p>
        Full details, results and limits:{' '}
        <a href={NOTES_URL} target="_blank" rel="noreferrer">
          docs/model-notes.md on GitHub
        </a>
        .
      </p>
    </div>
  )
}

export default ModelCard
