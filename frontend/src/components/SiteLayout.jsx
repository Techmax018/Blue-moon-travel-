import { useEffect } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { ArrowUpRight, Compass, Home, Map, UserRound, WalletCards } from 'lucide-react'

const primaryLinks = [
  ['Home', '/', Home],
  ['Explore', '/gallery', Compass],
  ['Journeys', '/packages', Map],
  ['About', '/about', null],
]

const mobileLinks = [
  ['Home', '/', Home],
  ['Explore', '/gallery', Compass],
  ['Journeys', '/packages', Map],
  ['Bookings', '/bookings', WalletCards],
  ['Profile', '/profile', UserRound],
]

export default function SiteLayout() {
  const { pathname } = useLocation()

  useEffect(() => {
    const pageTitle = pathname === '/' ? 'Home' : pathname.split('/').filter(Boolean).at(-1)
    document.title = `${pageTitle ? pageTitle[0].toUpperCase() + pageTitle.slice(1) : 'Home'} | BlueMoon Travels`
    window.scrollTo({ top: 0, behavior: 'auto' })
  }, [pathname])

  return (
    <div className="site-shell">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site-header">
        <Link className="brand" to="/" aria-label="BlueMoon Travels home">
          <img src="/android-chrome-192x192.png" alt="BlueMoon Travels" />
          <span><strong>BlueMoon</strong><small>TRAVELS</small></span>
        </Link>
        <nav className="desktop-nav" aria-label="Main navigation">
          {primaryLinks.map(([label, to]) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {label}
            </NavLink>
          ))}
        </nav>
        <Link className="button button-gold header-cta" to="/booking">
          Plan your journey <ArrowUpRight size={16} />
        </Link>
      </header>

      <main id="main-content"><Outlet /></main>

      <footer className="site-footer">
        <div className="footer-main">
          <div className="footer-brand">
            <Link className="brand" to="/">
              <img src="/android-chrome-192x192.png" alt="BlueMoon Travels" />
              <span><strong>BlueMoon</strong><small>TRAVELS</small></span>
            </Link>
            <p>Thoughtfully planned journeys, shaped around the way you want to see the world.</p>
          </div>
          <div className="footer-links">
            <span className="eyebrow">Explore</span>
            <Link to="/gallery">Destinations</Link>
            <Link to="/packages">Journeys</Link>
            <Link to="/about">Our story</Link>
          </div>
          <div className="footer-links">
            <span className="eyebrow">Get in touch</span>
            <a href="mailto:info@bluemoonjourneys.com">info@bluemoonjourneys.com</a>
            <a href="tel:+254703161031">+254 (703) 161-031</a>
            <span>Eldoret, Kenya</span>
          </div>
        </div>
        <div className="footer-bottom">
          <span>© {new Date().getFullYear()} BlueMoon Travels</span>
          <span>Made for journeys worth remembering.</span>
        </div>
      </footer>

      <nav className="mobile-dock" aria-label="Mobile navigation">
        {mobileLinks.map(([label, to, Icon]) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) => `dock-link${isActive ? ' is-active' : ''}`}
          >
            <Icon size={19} strokeWidth={1.8} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
