import { useCallback, useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'
import { BackendStatus } from '../components/BackendStatus.tsx'
import styles from './AppLayout.module.css'

const SIDEBAR_ID = 'app-sidebar'
const MAIN_ID = 'main-content'

const NAV_ITEMS = [
  { to: '/', label: 'Overview', end: true },
  { to: '/incidents', label: 'Incidents', end: true },
  { to: '/incidents/new', label: 'New incident', end: false },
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

  // Close the drawer on every navigation, including a click on the current page's link
  // (each navigation gets a new key). Adjusting state during render avoids an extra
  // effect pass and a frame where the drawer is still open on the new page.
  const location = useLocation()
  const [lastLocationKey, setLastLocationKey] = useState(location.key)
  if (location.key !== lastLocationKey) {
    setLastLocationKey(location.key)
    setIsDrawerOpen(false)
  }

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
    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [isDrawerOpen, closeDrawer])

  return (
    <div className={styles.shell}>
      <a href={`#${MAIN_ID}`} className={styles.skipLink}>
        Skip to content
      </a>

      {/* Mobile only: hidden by CSS on wide screens. */}
      <header className={styles.topbar}>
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

      {/* tabIndex -1 lets the skip link move focus here, not just scroll. */}
      <main id={MAIN_ID} tabIndex={-1} className={styles.main}>
        <Outlet />
      </main>
    </div>
  )
}
