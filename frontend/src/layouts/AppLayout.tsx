import { useCallback, useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, ScrollRestoration, useLocation } from 'react-router'
import { BackendStatus } from '../components/BackendStatus.tsx'
import styles from './AppLayout.module.css'

const SIDEBAR_ID = 'app-sidebar'
const MAIN_ID = 'main-content'
// Same breakpoint as AppLayout.module.css: from here up the drawer is a persistent sidebar.
const DESKTOP_QUERY = '(min-width: 48rem)'

const NAV_ITEMS = [
  { to: '/', label: 'Overview', end: true },
  // Not `end`: "Incidents" stays current on an incident's detail and edit pages too.
  { to: '/incidents', label: 'Incidents', end: false },
] as const

function Brand() {
  return (
    <p className={styles.brand}>
      <span className={styles.brandMark} aria-hidden="true">
        AI
      </span>
      <span className={styles.brandText}>
        Enterprise AI
        <span className={styles.brandSub}>Incident Assistant</span>
      </span>
    </p>
  )
}

function MenuIcon() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M4 6h16M4 12h16M4 18h16" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

function CloseIcon() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M6 6l12 12M18 6L6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

export function AppLayout() {
  // UI state, not server state: it lives here, not in TanStack Query.
  const [isDrawerOpen, setIsDrawerOpen] = useState(false)
  const menuButtonRef = useRef<HTMLButtonElement>(null)
  const closeButtonRef = useRef<HTMLButtonElement>(null)
  const mainRef = useRef<HTMLElement>(null)

  // Close the drawer on every navigation, including a click on the current page's link
  // (each navigation gets a new key). Adjusting state during render avoids an extra
  // effect pass and a frame where the drawer is still open on the new page.
  const location = useLocation()
  const [lastLocationKey, setLastLocationKey] = useState(location.key)
  if (location.key !== lastLocationKey) {
    setLastLocationKey(location.key)
    setIsDrawerOpen(false)
  }

  // On a page change, move focus to the main region, as a full page load would reset it.
  // Without this, focus stays on the link that was clicked (now gone from the page) and falls
  // back to <body>, and screen readers are not told that the page changed. Only the pathname
  // counts: a filter or pagination change keeps focus on the control the user is using.
  const lastPathname = useRef(location.pathname)
  useEffect(() => {
    if (location.pathname === lastPathname.current) return
    lastPathname.current = location.pathname
    // ScrollRestoration owns the scroll position; focus must not scroll on its own.
    mainRef.current?.focus({ preventScroll: true })
  }, [location.pathname])

  // Explicit dismissals (Escape, backdrop, close button) return focus to the menu button,
  // so keyboard users are not left on a hidden element.
  const closeDrawer = useCallback(() => {
    setIsDrawerOpen(false)
    menuButtonRef.current?.focus()
  }, [])

  useEffect(() => {
    if (!isDrawerOpen) return

    closeButtonRef.current?.focus()

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') closeDrawer()
    }
    // Widening the window past the breakpoint turns the drawer into the sidebar: close it,
    // or the page behind would stay inert with no backdrop to explain why.
    const desktop = window.matchMedia(DESKTOP_QUERY)
    function handleBreakpoint() {
      if (desktop.matches) setIsDrawerOpen(false)
    }
    document.addEventListener('keydown', handleKeyDown)
    desktop.addEventListener('change', handleBreakpoint)
    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      desktop.removeEventListener('change', handleBreakpoint)
    }
  }, [isDrawerOpen, closeDrawer])

  return (
    <div className={styles.shell}>
      {/* Top of the page on a new page, the previous position on Back and Forward. */}
      <ScrollRestoration />

      <a href={`#${MAIN_ID}`} className={styles.skipLink}>
        Skip to content
      </a>

      {/* Mobile only: hidden by CSS on wide screens. While the drawer is open, the page behind
          it is inert, so Tab stays in the drawer instead of reaching content under the backdrop. */}
      <header className={styles.topbar} inert={isDrawerOpen}>
        <button
          ref={menuButtonRef}
          type="button"
          className={styles.iconButton}
          aria-label="Main menu"
          aria-expanded={isDrawerOpen}
          aria-controls={SIDEBAR_ID}
          onClick={() => setIsDrawerOpen(true)}
        >
          <MenuIcon />
        </button>
        <Brand />
      </header>

      {isDrawerOpen && <div className={styles.backdrop} aria-hidden="true" onClick={closeDrawer} />}

      <div
        id={SIDEBAR_ID}
        className={`${styles.sidebar} ${isDrawerOpen ? styles.sidebarOpen : ''}`}
      >
        <div className={styles.sidebarHeader}>
          <Brand />
          <button
            ref={closeButtonRef}
            type="button"
            className={`${styles.iconButton} ${styles.closeButton}`}
            aria-label="Close menu"
            onClick={closeDrawer}
          >
            <CloseIcon />
          </button>
        </div>

        <nav aria-label="Main">
          <ul className={styles.navList}>
            {NAV_ITEMS.map((item) => (
              <li key={item.to}>
                {/* NavLink sets aria-current="page" on the active link; CSS styles that. */}
                <NavLink to={item.to} end={item.end} className={styles.navLink}>
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div className={styles.sidebarFooter}>
          <BackendStatus />
        </div>
      </div>

      {/* tabIndex -1 lets the skip link and page changes move focus here, not just scroll. */}
      <main
        ref={mainRef}
        id={MAIN_ID}
        tabIndex={-1}
        className={styles.main}
        inert={isDrawerOpen}
      >
        <Outlet />
      </main>
    </div>
  )
}
