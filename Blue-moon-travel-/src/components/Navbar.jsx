import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Search, UserRound } from 'lucide-react';
import { handleImageError } from '../utils/imageFallback';

const links = [
  { label: 'Explore', to: '/' },
  { label: 'Journeys', to: '/booking' },
  { label: 'Gallery', to: '/gallery' },
  { label: 'Saved', to: '/saved' }
];

export default function Navbar() {
  const navigate = useNavigate();
  const [searchOpen, setSearchOpen] = useState(false);
  const [query, setQuery] = useState('');

  const search = (event) => {
    event.preventDefault();
    const value = query.trim();
    navigate(value ? `/booking?q=${encodeURIComponent(value)}` : '/booking');
    setSearchOpen(false);
  };

  return (
    <header className="site-header">
      <div className="site-header-inner">
        <Link to="/" className="brand-lockup" aria-label="BlueMoon Travels home">
          <img src="/images/logo.png" alt="" className="brand-logo" onError={handleImageError} />
          <span>BlueMoon<strong>Travels</strong></span>
        </Link>
        <nav className="desktop-nav" aria-label="Main navigation">
          {links.map(({ label, to }) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="header-actions">
          {searchOpen && (
            <form className="header-search" onSubmit={search}>
              <input
                autoFocus
                aria-label="Search destinations"
                placeholder="Search trips"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
            </form>
          )}
          <button
            type="button"
            className="icon-button"
            aria-label={searchOpen ? 'Close search' : 'Search destinations'}
            onClick={() => setSearchOpen((open) => !open)}
          >
            <Search size={19} />
          </button>
          <Link to="/profile" className="icon-button" aria-label="Traveler profile">
            <UserRound size={19} />
          </Link>
        </div>
      </div>
    </header>
  );
}
