import { Compass, Images, Bookmark, UserRound, BriefcaseBusiness } from 'lucide-react';
import { NavLink } from 'react-router-dom';

const tabs = [
  { label: 'Explore', to: '/', Icon: Compass, end: true },
  { label: 'Journeys', to: '/booking', Icon: BriefcaseBusiness },
  { label: 'Gallery', to: '/gallery', Icon: Images },
  { label: 'Saved', to: '/saved', Icon: Bookmark },
  { label: 'Profile', to: '/profile', Icon: UserRound }
];

export default function MobileDock() {
  return (
    <nav className="mobile-dock" aria-label="Mobile navigation">
      {tabs.map(({ label, to, Icon, end }) => (
        <NavLink key={to} to={to} end={end} className={({ isActive }) => `dock-link${isActive ? ' active' : ''}`}>
          <Icon size={19} strokeWidth={1.8} aria-hidden="true" />
          <span>{label}</span>
        </NavLink>
      ))}
    </nav>
  );
}
