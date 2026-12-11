import { Link } from 'react-router'

function Home() {
  return (
    <section>
      <h2>What this tool does</h2>
      <p>
        This tool predicts the PAM50 breast cancer subtype (Basal, Her2, LumA, LumB or Normal) of
        one tumour sample from the expression of 50 genes. It uses a logistic regression model
        trained on a public cohort. It also shows how confident the model is, and says so when it
        is not confident enough to name a subtype.
      </p>

      <h2>What you need</h2>
      <ul>
        <li>One CSV file with one sample.</li>
        <li>The 50 PAM50 genes.</li>
        <li>Values on the log2(FPKM+0.1) scale.</li>
        <li>No file at hand? Demo samples are available.</li>
      </ul>

      <h2>What it cannot do</h2>
      <ul>
        <li>
          It measures agreement with the PAM50 algorithm, not the truth about the tumour.
        </li>
        <li>It was trained and tested on one cohort only.</li>
        <li>Normal is the weakest call.</li>
        <li>Research use only. It is not a diagnosis.</li>
      </ul>

      <p className="actions">
        <Link className="button" to="/analysis">
          Run analysis
        </Link>
        <Link className="button" to="/analysis?demo=luma">
          Try demo data
        </Link>
      </p>
    </section>
  )
}

export default Home
