import { NavLink, Outlet } from 'react-router'

export function AppLayout() {
  return (
    <>
      <header>
        <p>Enterprise AI Incident Assistant</p>
        <nav aria-label="Main">
          <ul>
            <li>
              <NavLink to="/" end>
                Overview
              </NavLink>
            </li>
            <li>
              <NavLink to="/incidents" end>
                Incidents
              </NavLink>
            </li>
            <li>
              <NavLink to="/incidents/new">New incident</NavLink>
            </li>
          </ul>
        </nav>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
