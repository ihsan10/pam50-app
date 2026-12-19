import { NavLink } from 'react-router'

function Nav() {
  return (
    <nav aria-label="Main">
      <NavLink to="/" end>
        Home
      </NavLink>
      <NavLink to="/analysis">Analysis</NavLink>
      <NavLink to="/method">Method</NavLink>
    </nav>
  )
}

export default Nav
