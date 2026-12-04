import { NavLink, Outlet } from 'react-router'
import { BackendStatus } from '../components/BackendStatus.tsx'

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
        <BackendStatus />
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
