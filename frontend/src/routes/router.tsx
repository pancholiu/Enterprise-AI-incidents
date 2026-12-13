import { createBrowserRouter } from 'react-router'
import { AppLayout } from '../layouts/AppLayout.tsx'
import { IncidentDetailPage } from '../pages/IncidentDetailPage.tsx'
import { IncidentEditPage } from '../pages/IncidentEditPage.tsx'
import { IncidentListPage } from '../pages/IncidentListPage.tsx'
import { NotFoundPage } from '../pages/NotFoundPage.tsx'
import { OverviewPage } from '../pages/OverviewPage.tsx'

// Creating an incident is a dialog (NewIncidentButton), not a route.
export const router = createBrowserRouter([
  {
    path: '/',
    Component: AppLayout,
    children: [
      { index: true, Component: OverviewPage },
      { path: 'incidents', Component: IncidentListPage },
      { path: 'incidents/:id', Component: IncidentDetailPage },
      { path: 'incidents/:id/edit', Component: IncidentEditPage },
      { path: '*', Component: NotFoundPage },
    ],
  },
])
