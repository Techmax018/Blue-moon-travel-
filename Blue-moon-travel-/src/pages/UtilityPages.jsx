import { useMemo, useState } from 'react';
import { ArrowLeft, ArrowRight, Heart, MapPin, Star } from 'lucide-react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { categories, destinations } from '../data/destinations';
import { filterDestinations } from '../data/filterDestinations';
import { DestinationCard, formatPrice } from '../components/DestinationCard';
import CategoryPills from '../components/CategoryPills';
import SwipeDeck from '../components/SwipeDeck';
import { useSavedDestinations } from '../context/AppContext';
import { handleImageError } from '../utils/imageFallback';

export function GalleryPage({ onBook }) {
  const [activeCategory, setActiveCategory] = useState('all');
  const visible = useMemo(
    () => filterDestinations(destinations, { category: activeCategory, sort: 'rating' }),
    [activeCategory]
  );
  return (
    <>
      <SwipeDeck galleryMode onBook={onBook} />
      <main className="gallery-desktop page-wrap">
        <div className="page-title-block">
          <span className="eyebrow">A visual journey</span>
          <h1>The BlueMoon lookbook</h1>
          <p>Places worth taking the long way for.</p>
        </div>
        <CategoryPills activeCategory={activeCategory} onChange={setActiveCategory} />
        <div className="gallery-grid">
          {visible.map((destination) => <DestinationCard key={destination.id} destination={destination} />)}
        </div>
      </main>
    </>
  );
}

export function SavedPage() {
  const { savedIds } = useSavedDestinations();
  const saved = destinations.filter((destination) => savedIds.includes(destination.id));
  return (
    <main className="utility-page page-wrap">
      <div className="page-title-block">
        <span className="eyebrow">Your shortlist</span>
        <h1>Saved journeys</h1>
        <p>Keep the places you love close by.</p>
      </div>
      {saved.length ? (
        <div className="destination-grid">
          {saved.map((destination) => <DestinationCard key={destination.id} destination={destination} />)}
        </div>
      ) : (
        <div className="empty-state saved-empty">
          <Heart size={30} />
          <h2>Your saved list is waiting</h2>
          <p>Tap the heart on any destination to keep it here.</p>
          <Link to="/booking" className="button button-gold">Discover journeys</Link>
        </div>
      )}
    </main>
  );
}

export function DestinationDetail({ onBook }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const destination = destinations.find((item) => item.id === id);
  const { savedIds, toggleSaved } = useSavedDestinations();
  if (!destination) {
    return (
      <main className="utility-page page-wrap">
        <div className="empty-state"><h1>Journey not found</h1><Link to="/booking" className="button button-gold">Explore all destinations</Link></div>
      </main>
    );
  }
  const category = categories.find((item) => destination.categories.includes(item.id));
  return (
    <main className="detail-page page-wrap">
      <button type="button" className="back-link" onClick={() => navigate(-1)}><ArrowLeft size={16} /> Back</button>
      <article className="detail-layout">
        <div className="detail-image-wrap">
          <img src={destination.image} alt={`${destination.title}, ${destination.location}`} onError={handleImageError} />
          <button
            type="button"
            className={`favorite-button detail-favorite${savedIds.includes(destination.id) ? ' is-saved' : ''}`}
            aria-label={`${savedIds.includes(destination.id) ? 'Remove' : 'Save'} ${destination.title}`}
            aria-pressed={savedIds.includes(destination.id)}
            onClick={() => toggleSaved(destination.id)}
          >
            <Heart size={19} fill={savedIds.includes(destination.id) ? 'currentColor' : 'none'} />
          </button>
        </div>
        <div className="detail-copy">
          <span className="eyebrow">{category?.label} · {destination.scope}</span>
          <h1>{destination.title}</h1>
          <p className="detail-location"><MapPin size={16} /> {destination.location}</p>
          <div className="detail-rating"><Star size={15} fill="currentColor" /> {destination.rating} <span>({destination.reviews} traveller reviews)</span></div>
          <p className="detail-description">{destination.description}</p>
          <div className="detail-facts">
            <div><span>Duration</span><strong>{destination.duration}</strong></div>
            <div><span>Starting from</span><strong>{formatPrice(destination.price, destination.currency)}</strong></div>
          </div>
          <button type="button" className="button button-gold detail-book-button" onClick={() => onBook(destination)}>
            Book this journey <ArrowRight size={17} />
          </button>
        </div>
      </article>
    </main>
  );
}

export function ProfilePage() {
  const { savedIds } = useSavedDestinations();
  return (
    <main className="utility-page page-wrap profile-page">
      <div className="page-title-block">
        <span className="eyebrow">BlueMoon traveller</span>
        <h1>Your travel space</h1>
        <p>Sign-in and account services can be connected here when authentication is available.</p>
      </div>
      <div className="profile-summary">
        <div className="profile-avatar">B</div>
        <div><h2>Welcome, traveller</h2><p>{savedIds.length} saved {savedIds.length === 1 ? 'journey' : 'journeys'}</p></div>
      </div>
      <Link to="/saved" className="button button-quiet">View saved journeys <ArrowRight size={16} /></Link>
      <p className="profile-help">Need a hand planning? <a href="mailto:hello@bluemoontravels.co.ke">Contact our travel team</a>.</p>
    </main>
  );
}
