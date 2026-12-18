import { useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { ArrowRight, Heart, MapPin, Star } from 'lucide-react';
import { Link } from 'react-router-dom';
import { formatPrice } from './DestinationCard';
import { useSavedDestinations } from '../context/AppContext';
import { handleImageError } from '../utils/imageFallback';

export default function FeaturedDestinationCarousel({ destinations, onBook }) {
  const [activeIndex, setActiveIndex] = useState(0);
  const reduceMotion = useReducedMotion();
  const { savedIds, toggleSaved } = useSavedDestinations();
  if (!destinations.length) return <p className="empty-state">No destinations in this collection yet.</p>;

  const index = activeIndex % destinations.length;
  const activeDestination = destinations[index];
  const previous = destinations[(index - 1 + destinations.length) % destinations.length];
  const next = destinations[(index + 1) % destinations.length];
  const step = (direction) => setActiveIndex((current) => (current + direction + destinations.length) % destinations.length);

  const card = (destination, position) => (
    <article
      className={`featured-card featured-card-${position}`}
      key={`${position}-${destination.id}`}
      aria-hidden={position !== 'active'}
    >
      <img
        src={destination.image}
        alt={position === 'active' ? `${destination.title}, ${destination.location}` : ''}
        draggable="false"
        loading={position === 'active' ? 'eager' : 'lazy'}
        onError={handleImageError}
      />
      <div className="featured-card-shade" />
      {position === 'active' && (
        <>
          <div className="featured-card-top">
            <span className="featured-tag"><Star size={13} fill="currentColor" /> Editor’s pick</span>
            <button
              type="button"
              className={`deck-save-button${savedIds.includes(destination.id) ? ' is-saved' : ''}`}
              aria-label={`${savedIds.includes(destination.id) ? 'Remove' : 'Save'} ${destination.title}`}
              aria-pressed={savedIds.includes(destination.id)}
              onPointerDown={(event) => event.stopPropagation()}
              onClick={(event) => {
                event.stopPropagation();
                toggleSaved(destination.id);
              }}
            >
              <Heart size={20} fill={savedIds.includes(destination.id) ? 'currentColor' : 'none'} />
            </button>
          </div>
          <div className="featured-card-copy">
            <span className="featured-location"><MapPin size={14} /> {destination.location}</span>
            <Link to={`/destinations/${destination.id}`} className="featured-title">{destination.title}</Link>
            <p>{destination.description}</p>
            <div className="featured-card-meta">
              <span>{destination.duration}</span>
              <span>From {formatPrice(destination.price, destination.currency)}</span>
            </div>
            <button
              type="button"
              className="button button-gold featured-book-button"
              onPointerDown={(event) => event.stopPropagation()}
              onClick={(event) => {
                event.stopPropagation();
                onBook(destination);
              }}
            >
              Book this journey <ArrowRight size={16} />
            </button>
          </div>
        </>
      )}
    </article>
  );

  return (
    <section className="featured-gallery" aria-label="Featured destination carousel">
      <div
        className="featured-carousel-stage"
        aria-roledescription="carousel"
        aria-label="Featured destinations"
        tabIndex={0}
        onKeyDown={(event) => {
          if (event.key === 'ArrowLeft') {
            event.preventDefault();
            step(-1);
          } else if (event.key === 'ArrowRight') {
            event.preventDefault();
            step(1);
          }
        }}
      >
        {card(previous, 'previous')}
        <motion.article
          className="featured-card featured-card-active"
          key={`active-${activeDestination.id}`}
          drag="x"
          dragConstraints={{ left: 0, right: 0 }}
          dragElastic={0.16}
          dragMomentum={false}
          onDragEnd={(_, info) => {
            if (Math.abs(info.offset.x) > 48) step(info.offset.x < 0 ? 1 : -1);
          }}
          initial={reduceMotion ? false : { opacity: 0.75, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={reduceMotion ? { duration: 0 } : { type: 'spring', stiffness: 280, damping: 27 }}
        >
          <img
            src={activeDestination.image}
            alt={`${activeDestination.title}, ${activeDestination.location}`}
            draggable="false"
            loading="eager"
            onError={handleImageError}
          />
          <div className="featured-card-shade" />
          <div className="featured-card-top">
            <span className="featured-tag"><Star size={13} fill="currentColor" /> Editor’s pick</span>
            <button
              type="button"
              className={`deck-save-button${savedIds.includes(activeDestination.id) ? ' is-saved' : ''}`}
              aria-label={`${savedIds.includes(activeDestination.id) ? 'Remove' : 'Save'} ${activeDestination.title}`}
              aria-pressed={savedIds.includes(activeDestination.id)}
              onPointerDown={(event) => event.stopPropagation()}
              onClick={(event) => {
                event.stopPropagation();
                toggleSaved(activeDestination.id);
              }}
            >
              <Heart size={20} fill={savedIds.includes(activeDestination.id) ? 'currentColor' : 'none'} />
            </button>
          </div>
          <div className="featured-card-copy">
            <span className="featured-location"><MapPin size={14} /> {activeDestination.location}</span>
            <Link to={`/destinations/${activeDestination.id}`} className="featured-title">{activeDestination.title}</Link>
            <p>{activeDestination.description}</p>
            <div className="featured-card-meta">
              <span>{activeDestination.duration}</span>
              <span>From {formatPrice(activeDestination.price, activeDestination.currency)}</span>
            </div>
            <button
              type="button"
              className="button button-gold featured-book-button"
              onPointerDown={(event) => event.stopPropagation()}
              onClick={(event) => {
                event.stopPropagation();
                onBook(activeDestination);
              }}
            >
              Book this journey <ArrowRight size={16} />
            </button>
          </div>
        </motion.article>
        {card(next, 'next')}
      </div>
      <div className="carousel-pagination" role="group" aria-label="Choose featured destination">
        {destinations.map((destination, itemIndex) => (
          <button
            key={destination.id}
            type="button"
            className={`carousel-dot${itemIndex === index ? ' active' : ''}`}
            aria-label={`Show ${destination.title}`}
            aria-current={itemIndex === index ? 'true' : undefined}
            onClick={() => setActiveIndex(itemIndex)}
          />
        ))}
      </div>
      <p className="sr-only" aria-live="polite">
        {activeDestination.title}, {index + 1} of {destinations.length}
      </p>
    </section>
  );
}
