import { useState } from 'react';
import { ArrowUpRight, Heart, Star } from 'lucide-react';
import { Link } from 'react-router-dom';
import { fallbackImage } from '../data/destinations';
import { useSavedDestinations } from '../context/AppContext';

export function formatPrice(price, currency = 'KES') {
  return new Intl.NumberFormat(currency === 'USD' ? 'en-US' : 'en-KE', {
    style: 'currency',
    currency,
    maximumFractionDigits: 0
  }).format(price);
}

export function DestinationCard({ destination, compact = false }) {
  const { savedIds, toggleSaved } = useSavedDestinations();
  const [image, setImage] = useState(destination.image);
  const isSaved = savedIds.includes(destination.id);

  return (
    <article id={`destination-${destination.id}`} className={`destination-card${compact ? ' compact' : ''}`}>
      <Link to={`/destinations/${destination.id}`} className="destination-card-image">
        <img
          src={image}
          alt={`${destination.title}, ${destination.location}`}
          loading="lazy"
          onError={() => image !== fallbackImage && setImage(fallbackImage)}
        />
        <span className="destination-card-scope">{destination.scope}</span>
      </Link>
      <button
        type="button"
        className={`favorite-button${isSaved ? ' is-saved' : ''}`}
        aria-label={`${isSaved ? 'Remove' : 'Save'} ${destination.title}${isSaved ? ' from' : ' to'} saved trips`}
        aria-pressed={isSaved}
        onClick={() => toggleSaved(destination.id)}
      >
        <Heart size={17} fill={isSaved ? 'currentColor' : 'none'} />
      </button>
      <div className="destination-card-body">
        <div className="destination-card-title-row">
          <div>
            <Link to={`/destinations/${destination.id}`} className="destination-card-title">
              {destination.title}
            </Link>
            <p className="destination-card-location">{destination.location}</p>
          </div>
          <span className="destination-rating"><Star size={13} fill="currentColor" />{destination.rating}</span>
        </div>
        {!compact && <p className="destination-card-description">{destination.description}</p>}
        <div className="destination-card-footer">
          <span>{destination.duration}</span>
          <span className="destination-card-price">From {formatPrice(destination.price, destination.currency)}</span>
          <Link
            to={`/destinations/${destination.id}`}
            className="card-open-link"
            aria-label={`View ${destination.title}`}
          >
            <ArrowUpRight size={17} />
          </Link>
        </div>
      </div>
    </article>
  );
}
