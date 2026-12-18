import { useEffect, useMemo, useState } from 'react';
import { SlidersHorizontal } from 'lucide-react';
import { categories, destinations } from '../data/destinations';
import { filterDestinations } from '../data/filterDestinations';
import CategoryPills from './CategoryPills';
import FilterSheet from './FilterSheet';
import { DestinationCard } from './DestinationCard';

const initialFilters = { category: 'all', scope: 'all', sort: 'recommended', minPrice: '', maxPrice: '', minDays: '', maxDays: '' };

export default function BookingGrid({ query = '', initialCategory = 'all', initialDestination = '' }) {
  const [filters, setFilters] = useState({ ...initialFilters, category: initialCategory, query });
  const [filterSheetOpen, setFilterSheetOpen] = useState(false);
  const visibleDestinations = useMemo(() => filterDestinations(destinations, filters), [filters]);
  const activeCategory = categories.find(({ id }) => id === filters.category)?.label || 'All';

  useEffect(() => {
    setFilters((current) => ({ ...current, category: initialCategory, query }));
  }, [initialCategory, query]);

  useEffect(() => {
    if (!initialDestination) return undefined;
    const timer = window.setTimeout(() => {
      document.getElementById(`destination-${initialDestination}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 100);
    return () => window.clearTimeout(timer);
  }, [initialDestination, visibleDestinations]);

  const updateFilters = (next) => setFilters((current) => ({ ...current, ...next }));

  return (
    <main className="booking-layout page-wrap">
      <aside className="booking-sidebar">
        <span className="eyebrow">Curated escapes</span>
        <h1>Find your next<br /><em>blue horizon.</em></h1>
        <p className="muted-copy">Thoughtfully selected stays and journeys, close to home and across the world.</p>
        <div className="sidebar-filter-group">
          <h2>Categories</h2>
          {categories.map((category) => (
            <button
              type="button"
              key={category.id}
              className={`sidebar-category${filters.category === category.id ? ' active' : ''}`}
              onClick={() => updateFilters({ category: category.id })}
            >
              <span>{category.label}</span>
              {filters.category === category.id && <span className="category-marker" />}
            </button>
          ))}
        </div>
        <div className="sidebar-filter-group">
          <h2>Destination</h2>
          <label className="filter-label">
            Scope
            <select value={filters.scope} onChange={(event) => updateFilters({ scope: event.target.value })}>
              <option value="all">All destinations</option>
              <option value="Kenya">Local (Kenya)</option>
              <option value="International">International</option>
            </select>
          </label>
          <label className="filter-label">
            Maximum budget · KES approx.
            <input type="number" min="0" placeholder="Any budget" value={filters.maxPrice} onChange={(event) => updateFilters({ maxPrice: event.target.value })} />
          </label>
          <label className="filter-label">
            Maximum duration
            <select value={filters.maxDays} onChange={(event) => updateFilters({ maxDays: event.target.value })}>
              <option value="">Any duration</option>
              <option value="3">Up to 3 days</option>
              <option value="5">Up to 5 days</option>
              <option value="7">Up to 7 days</option>
            </select>
          </label>
          <label className="filter-label">
            Sort by
            <select value={filters.sort} onChange={(event) => updateFilters({ sort: event.target.value })}>
              <option value="recommended">Recommended</option>
              <option value="price-low">Price: low to high</option>
              <option value="price-high">Price: high to low</option>
              <option value="duration">Duration</option>
              <option value="rating">Guest rating</option>
            </select>
          </label>
        </div>
      </aside>
      <section className="booking-results" aria-labelledby="booking-results-title">
        <div className="booking-mobile-categories">
          <CategoryPills activeCategory={filters.category} onChange={(category) => updateFilters({ category })} />
        </div>
        <div className="results-heading">
          <div>
            <span className="eyebrow">{activeCategory} collection</span>
            <h2 id="booking-results-title">Journeys made memorable</h2>
            <p>{visibleDestinations.length} thoughtfully curated destinations</p>
          </div>
          <button type="button" className="button button-quiet mobile-filter-trigger" onClick={() => setFilterSheetOpen(true)}>
            <SlidersHorizontal size={17} /> Filter &amp; Sort
          </button>
        </div>
        {visibleDestinations.length > 0 ? (
          <div className="destination-grid">
            {visibleDestinations.map((destination) => <DestinationCard key={destination.id} destination={destination} />)}
          </div>
        ) : (
          <div className="empty-state"><h3>No trips match these filters</h3><p>Try a wider price range, fewer days or another category.</p></div>
        )}
      </section>
      <FilterSheet
        open={filterSheetOpen}
        onClose={() => setFilterSheetOpen(false)}
        filters={filters}
        onChange={updateFilters}
        onReset={() => setFilters({ ...initialFilters, query })}
      />
    </main>
  );
}
