import { Link, Route, Routes } from 'react-router-dom'
import Home from './pages/Home'
import Analysis from './pages/Analysis'
import Method from './pages/Method'

export default function App() {
  return (
    <>
      <nav style={{ display: 'flex', gap: 16, padding: 12 }}>
        <Link to="/">Home</Link>
        <Link to="/analysis">Analysis</Link>
        <Link to="/method">Method</Link>
      </nav>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/analysis" element={<Analysis />} />
        <Route path="/method" element={<Method />} />
      </Routes>
    </>
  )
}
