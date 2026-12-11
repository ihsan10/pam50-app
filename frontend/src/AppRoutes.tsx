import { Route, Routes } from 'react-router'
import Analysis from './Analysis'
import App from './App'
import Home from './Home'
import Method from './Method'

function AppRoutes() {
  return (
    <Routes>
      <Route element={<App />}>
        <Route index element={<Home />} />
        <Route path="analysis" element={<Analysis />} />
        <Route path="method" element={<Method />} />
      </Route>
    </Routes>
  )
}

export default AppRoutes
