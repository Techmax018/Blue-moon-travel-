import { useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { ArrowRight, Heart, SlidersHorizontal, Star } from 'lucide-react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { categories, destinations } from '../data/destinations';
import { filterDestinations } from '../data/filterDestinations';
import { formatPrice } from './DestinationCard';
import CategoryPills from './CategoryPills';
import FilterSheet from './FilterSheet';
import { useSavedDestinations } from '../context/AppContext';
import { handleImageError } from '../utils/imageFallback';

const initialFilters = { scope: 'all', minPrice: '', maxPrice: '', minDays: '', maxDays: '', sort: 'recommended' };

export default function SwipeDeck({ galleryMode = false, onBook }) {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const reduceMotion = useReducedMotion();
  const requestedCategory = searchParams.get('category');
  const requestedDestination = searchParams.get('dest');
  const initialCategory = categories.some(({ id }) => id === requestedCategory) ? requestedCategory : 'all';
  const [activeCategory, setActiveCategory] = useState(initialCategory);
  const [positions, setPositions] = useState({});
  const [filters, setFilters] = useState({ ...initialFilters, query: searchParams.get('q') || '' });
  const [filterSheetOpen, setFilterSheetOpen] = useState(false);
  const [showHint, setShowHint] = useState(() => {
    try {
      return !sessionStorage.getItem('bluemoon:gesture-hint-dismissed');
    } catch (error) {
      console.error('Unable to read gesture hint preference.', error);
      return true;
    }
  });
  const { savedIds, toggleSaved } = useSavedDestinations();
  const visibleDestinations = useMemo(
    () => filterDestinations(destinations, { ...filters, category: activeCategory }),
    [activeCategory, filters]
  );
  const position = visibleDestinations.length
    ? (positions[activeCategory] || 0) % visibleDestinations.length
    : 0;
  const destination = visibleDestinations[position];
  const category = categories.find(({ id }) => id === activeCategory);
  const categoryText = activeCategory === 'all'
    ? categories.find((item) => item.id === destination?.categories[0])?.label || category?.label
    : category?.label;

  useEffect(() => {
    if (!showHint) return undefined;
    const timer = window.setTimeout(() => {
      setShowHint(false);
      try {
        sessionStorage.setItem('bluemoon:gesture-hint-dismissed', 'true');
      } catch (error) {
        console.error('Unable to store gesture hint preference.', error);
      }
    }, 5500);
    return () => window.clearTimeout(timer);
  }, [showHint]);

  useEffect(() => {
    if (!requestedDestination) return;
    const target = destinations.find((item) => item.id === requestedDestination);
    if (!target) return;
    const targetCategory = categories.some(({ id }) => id === requestedCategory)
      ? requestedCategory
      : target.categories[0] || 'all';
    const matching = filterDestinations(destinations, { ...initialFilters, category: targetCategory });
    const targetIndex = matching.findIndex((item) => item.id === target.id);
    if (targetIndex >= 0) {
      setActiveCategory(targetCategory);
      setPositions((current) => ({ ...current, [targetCategory]: targetIndex }));
    }
  }, []);

  const dismissHint = () => {
    if (!showHint) return;
    setShowHint(false);
    try {
      sessionStorage.setItem('bluemoon:gesture-hint-dismissed', 'true');
    } catch (error) {
      console.error('Unable to store gesture hint preference.', error);
    }
  };

  const selectCategory = (categoryId) => {
    setActiveCategory(categoryId);
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set('category', categoryId);
    nextParams.delete('dest');
    setSearchParams(nextParams, { replace: true });
  };

  const moveCategory = (direction) => {
    const currentIndex = categories.findIndex(({ id }) => id === activeCategory);
    const nextIndex = (currentIndex + direction + categories.length) % categories.length;
    selectCategory(categories[nextIndex].id);
  };

  const moveDestination = (direction) => {
    if (!visibleDestinations.length) return;
    dismissHint();
    setPositions((current) => ({
      ...current,
      [activeCategory]: (position + direction + visibleDestinations.length) % visibleDestinations.length
    }));
  };

  const handleDragEnd = (_, info) => {
    dismissHint();
    const horizontal = Math.abs(info.offset.x);
    const vertical = Math.abs(info.offset.y);
    if (Math.max(horizontal, vertical) < 46) return;
    if (horizontal > vertical) moveCategory(info.offset.x < 0 ? 1 : -1);
    else moveDestination(info.offset.y < 0 ? 1 : -1);
  };

  const handleKeyboard = (event) => {
    if (event.key === 'ArrowUp') {
      event.preventDefault();
      event.currentTarget.focus();
      moveDestination(1);
    } else if (event.key === 'ArrowDown') {
      event.preventDefault();
      event.currentTarget.focus();
      moveDestination(-1);
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      event.currentTarget.focus();
      moveCategory(1);
    } else if (event.key === 'ArrowLeft') {
      event.preventDefault();
      event.currentTarget.focus();
      moveCategory(-1);
    }
  };

  return (
    <main className={`mobile-swipe-deck page-wrap${galleryMode ? ' gallery-mode' : ''}`}>
      <div className="deck-heading">
        <div>
          <span className="eyebrow">{galleryMode ? 'A visual journey' : 'Find your next escape'}</span>
          <h1>{galleryMode ? 'The lookbook' : 'Choose your horizon'}</h1>
        </div>
        <button
          type="button"
          className="button button-quiet deck-filter-button"
          onClick={() => setFilterSheetOpen(true)}
        >
          <SlidersHorizontal size={17} /> <span>Filter &amp; Sort</span>
        </button>
      </div>
      <CategoryPills activeCategory={activeCategory} onChange={selectCategory} />
      <AnimatePresence>
        {showHint && (
          <motion.div
            className="gesture-hint"
            aria-live="polite"
            initial={reduceMotion ? false : { opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            exit={reduceMotion ? undefined : { opacity: 0, y: -4 }}
            transition={{ duration: reduceMotion ? 0 : 0.2 }}
          >
            ↑ Next Trip <span aria-hidden="true">•</span> ←→ Category
          </motion.div>
        )}
      </AnimatePresence>
      {destination ? (
        <section
          className="deck-stage"
          aria-label={`${category?.label} destinations`}
          tabIndex={0}
          onKeyDown={handleKeyboard}
        >
          <motion.article
            className="deck-card"
            key={`${activeCategory}-${destination.id}`}
            drag
            dragConstraints={{ left: 0, right: 0, top: 0, bottom: 0 }}
            dragElastic={0.14}
            dragMomentum={false}
            onDragEnd={handleDragEnd}
            role="group"
            aria-roledescription="swipeable destination card"
            aria-label={`${destination.title}, ${position + 1} of ${visibleDestinations.length}. Use arrow keys to browse.`}
            initial={reduceMotion ? false : { opacity: 0, scale: 0.96, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            transition={reduceMotion ? { duration: 0 } : { type: 'spring', stiffness: 280, damping: 28 }}
          >
            <img
              className="deck-card-image"
              src={destination.image}
              alt=""
              draggable="false"
              onError={handleImageError}
            />
            <div className="deck-card-scrim" />
            <div className="deck-card-topline">
              <span className="deck-category-badge">{categoryText} <span>•</span> {destination.scope}</span>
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
            {!galleryMode && (
              <div className="deck-card-rating"><Star size={13} fill="currentColor" /> {destination.rating}</div>
            )}
            <div className={`deck-card-copy${galleryMode ? ' minimal' : ''}`}>
              {!galleryMode && <span className="deck-location">{destination.location}</span>}
              <h2>{destination.title}</h2>
              {!galleryMode && <p>{destination.duration}</p>}
              <div className="deck-card-bottom">
                {!galleryMode && (
                  <div className="deck-price">
                    <span>Starting from</span>
                    <strong>{formatPrice(destination.price, destination.currency)}</strong>
                  </div>
                )}
                <button
                  type="button"
                  className="button button-gold deck-cta"
                  onPointerDown={(event) => event.stopPropagation()}
                  onClick={(event) => {
                    event.stopPropagation();
                    if (galleryMode) navigate(`/destinations/${destination.id}`);
                    else onBook(destination);
                  }}
                >
                  {galleryMode ? 'Explore' : 'Book Now'} <ArrowRight size={16} />
                </button>
              </div>
            </div>
            <div className="deck-progress" aria-label={`Destination ${position + 1} of ${visibleDestinations.length}`}>
              <span>{position + 1} / {visibleDestinations.length}</span>
              <div className="deck-progress-track"><i style={{ height: `${((position + 1) / visibleDestinations.length) * 100}%` }} /></div>
            </div>
          </motion.article>
          <p className="deck-count" aria-live="polite">
            {position + 1} of {visibleDestinations.length} destinations in {category?.label}
          </p>
        </section>
      ) : (
        <div className="empty-state deck-empty-state">
          <h2>No destinations match your filters</h2>
          <p>Adjust your price, duration or scope filters to see more journeys.</p>
          <button type="button" className="button button-gold" onClick={() => setFilters({ ...initialFilters, query: filters.query })}>
            Reset filters
          </button>
        </div>
      )}
      <FilterSheet
        open={filterSheetOpen}
        onClose={() => setFilterSheetOpen(false)}
        filters={filters}
        onChange={setFilters}
        onReset={() => setFilters({ ...initialFilters, query: filters.query })}
      />
    </main>
  );
}
