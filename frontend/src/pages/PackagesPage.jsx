import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowDownWideNarrow,
  ArrowUpRight,
  Check,
  ChevronDown,
  Clock3,
  RotateCcw,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { destinations as destinationDirectory, packageCategories } from '../data/destinations'
import { useBookingContext } from '../context/BookingContext'
import { usePackages } from '../hooks/usePackages'

const durationOptions = [
  { label: '1–2 Days', min: 1, max: 2 },
  { label: '3–4 Days', min: 3, max: 4 },
  { label: '5–7 Days', min: 5, max: 7 },
  { label: '8+ Days', min: 8, max: Infinity },
]

const priceOptions = {
  KES: [
    { id: 'under-25k', label: 'Under KES 25k', min: 0, max: 24999 },
    { id: '25k-50k', label: 'KES 25k–50k', min: 25000, max: 50000 },
    { id: 'over-50k', label: 'Over KES 50k', min: 50001, max: Infinity },
  ],
  USD: [
    { id: 'under-1k', label: 'Under $1,000', min: 0, max: 999 },
    { id: '1k-1.8k', label: '$1,000–1,800', min: 1000, max: 1800 },
    { id: 'over-1.8k', label: 'Over $1,800', min: 1801, max: Infinity },
  ],
}

function formatPrice(amount, currency) {
  if (currency === 'USD') {
    return `$${new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(amount)}`
  }
  return `KES ${new Intl.NumberFormat('en-KE', { maximumFractionDigits: 0 }).format(amount)}`
}

function getStartingPackage(destination) {
  return [...destination.packages].sort((first, second) => first.price - second.price)[0]
}

function getPriceLabel(destination) {
  const startingPackage = getStartingPackage(destination)
  return destination.packages.length > 1
    ? `From ${formatPrice(startingPackage.price, startingPackage.currency)}`
    : formatPrice(startingPackage.price, startingPackage.currency)
}

function groupPackages(packages) {
  const grouped = new Map()
  packages.forEach((item) => {
    const key = item.destinationKey || item.slug
    if (!grouped.has(key)) {
      grouped.set(key, {
        ...item,
        name: item.destinationName || item.name,
        key,
        packages: [],
      })
    }
    const destination = grouped.get(key)
    destination.packages.push(item)
    destination.is_featured ||= item.is_featured
  })
  return [...grouped.values()].map((destination) => ({
    ...destination,
    packages: destination.packages.sort((first, second) => first.price - second.price),
  }))
}

function FilterControls({
  idPrefix,
  region,
  setRegion,
  search,
  setSearch,
  selectedCategories,
  toggleCategory,
  selectedPrice,
  setSelectedPrice,
  durations,
  toggleDuration,
  sort,
  setSort,
  onReset,
  onClose,
}) {
  const regionCounts = {
    All: destinationDirectory.length,
    Kenya: destinationDirectory.filter((item) => item.region === 'Kenya').length,
    International: destinationDirectory.filter((item) => item.region === 'International').length,
  }
  const selectedPriceOption = selectedPrice
    ? priceOptions[selectedPrice.currency].find((option) => option.id === selectedPrice.id)
    : null
  const categories = packageCategories.map((category) => ({
    name: category,
    count: destinationDirectory.filter((item) => item.category === category).length,
  }))

  function chooseRegion(nextRegion) {
    setRegion(nextRegion)
    setSelectedPrice(null)
  }

  function choosePrice(currency, id) {
    setRegion(currency === 'KES' ? 'Kenya' : 'International')
    setSelectedPrice({ currency, id })
  }

  return (
    <div className="filter-rail-content">
      <label className="filter-search" htmlFor={`${idPrefix}-search`}>
        <Search size={16} aria-hidden="true" />
        <input
          id={`${idPrefix}-search`}
          type="search"
          placeholder="Search destinations"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
      </label>

      <section className="filter-section">
        <h3>Region</h3>
        <div className="region-segments">
          {Object.entries(regionCounts).map(([name, count]) => (
            <button
              className={region === name ? 'selected' : ''}
              type="button"
              key={name}
              aria-pressed={region === name}
              onClick={() => chooseRegion(name)}
            >
              <span>{name}</span><small>{count}</small>
            </button>
          ))}
        </div>
      </section>

      <section className="filter-section">
        <h3>Category</h3>
        <div className="category-checklist">
          {categories.map(({ name, count }) => (
            <label key={name} className="filter-check">
              <input
                type="checkbox"
                checked={selectedCategories.includes(name)}
                onChange={() => toggleCategory(name)}
              />
              <span className="custom-check"><Check size={12} /></span>
              <span>{name}</span>
              <small>{count}</small>
            </label>
          ))}
        </div>
      </section>

      <section className="filter-section">
        <h3>Price range</h3>
        <div className="price-tier-groups">
          {region !== 'International' && (
            <div>
              <span className="filter-subheading">KENYA · KES</span>
              {priceOptions.KES.map((option) => (
                <button
                  type="button"
                  className={`price-tier${selectedPrice?.currency === 'KES' && selectedPrice.id === option.id ? ' selected' : ''}`}
                  key={option.id}
                  aria-pressed={selectedPrice?.currency === 'KES' && selectedPrice.id === option.id}
                  onClick={() => choosePrice('KES', option.id)}
                >
                  {option.label}
                </button>
              ))}
            </div>
          )}
          {region !== 'Kenya' && (
            <div>
              <span className="filter-subheading">INTERNATIONAL · USD</span>
              {priceOptions.USD.map((option) => (
                <button
                  type="button"
                  className={`price-tier${selectedPrice?.currency === 'USD' && selectedPrice.id === option.id ? ' selected' : ''}`}
                  key={option.id}
                  aria-pressed={selectedPrice?.currency === 'USD' && selectedPrice.id === option.id}
                  onClick={() => choosePrice('USD', option.id)}
                >
                  {option.label}
                </button>
              ))}
            </div>
          )}
        </div>
        {selectedPriceOption && (
          <button className="clear-price" type="button" onClick={() => setSelectedPrice(null)}>
            Clear {selectedPriceOption.label}
          </button>
        )}
      </section>

      <section className="filter-section">
        <h3>Duration</h3>
        <div className="duration-chips">
          {durationOptions.map((option) => (
            <button
              type="button"
              className={durations.includes(option.label) ? 'selected' : ''}
              aria-pressed={durations.includes(option.label)}
              key={option.label}
              onClick={() => toggleDuration(option.label)}
            >
              {option.label}
            </button>
          ))}
        </div>
      </section>

      <section className="filter-section">
        <label className="filter-select-label" htmlFor={`${idPrefix}-sort`}>Sort by</label>
        <div className="filter-select-wrap">
          <ArrowDownWideNarrow size={15} aria-hidden="true" />
          <select id={`${idPrefix}-sort`} value={sort} onChange={(event) => setSort(event.target.value)}>
            <option value="featured">Featured</option>
            <option value="price-asc">Price: Low to High</option>
            <option value="price-desc">Price: High to Low</option>
            <option value="duration">Duration</option>
          </select>
          <ChevronDown size={14} aria-hidden="true" />
        </div>
      </section>

      <button className="reset-filters" type="button" onClick={onReset}>
        <RotateCcw size={14} /> Reset filters
      </button>
      {onClose && <button className="apply-filters" type="button" onClick={onClose}>Show journeys</button>}
    </div>
  )
}

function SkeletonCards() {
  return (
    <div className="editorial-grid" aria-label="Loading destination packages">
      {Array.from({ length: 6 }, (_, index) => (
        <div className="destination-skeleton" key={index} aria-hidden="true">
          <div />
        </div>
      ))}
    </div>
  )
}

function DestinationCard({ destination, onOpen }) {
  return (
    <motion.button
      className="editorial-card"
      type="button"
      onClick={() => onOpen(destination)}
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -4 }}
      transition={{ duration: 0.22 }}
      aria-label={`Explore ${destination.name}, ${getPriceLabel(destination)} per person sharing`}
    >
      <img src={destination.image} alt="" loading="lazy" />
      <span className="editorial-card-scrim" />
      <span className="editorial-card-copy">
        <span className="editorial-location">{destination.location}</span>
        <span className="editorial-title">{destination.name}</span>
        <span className="editorial-card-meta">
          <span>{destination.duration} days</span><i />{getPriceLabel(destination)}<small>per person sharing</small>
        </span>
      </span>
      <span className="editorial-card-arrow"><ArrowUpRight size={18} /></span>
    </motion.button>
  )
}

function PackageDrawer({ destination, onClose, onBook }) {
  const [selectedSlug, setSelectedSlug] = useState(destination.packages[0]?.slug)
  const selectedPackage = destination.packages.find((item) => item.slug === selectedSlug) || destination.packages[0]

  return (
    <>
      <motion.button
        className="dossier-backdrop"
        aria-label="Close journey details"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={onClose}
      />
      <motion.aside
        className="dossier-drawer"
        role="dialog"
        aria-modal="true"
        aria-label={`${destination.name} journey details`}
        initial={{ x: '100%' }}
        animate={{ x: 0 }}
        exit={{ x: '100%' }}
        transition={{ type: 'spring', damping: 30, stiffness: 280 }}
      >
        <div className="dossier-hero">
          <img src={destination.image} alt="" />
          <span />
          <button className="dossier-close" type="button" aria-label="Close journey details" onClick={onClose}>
            <X size={18} />
          </button>
          <div>
            <span className="eyebrow">{destination.location}</span>
            <h2>{destination.name}</h2>
          </div>
        </div>
        <div className="dossier-content">
          <div className="dossier-facts-row">
            <span><Clock3 size={15} />{selectedPackage.duration} days · {selectedPackage.nights} nights</span>
            <strong>{formatPrice(selectedPackage.price, selectedPackage.currency)} <small>per person sharing</small></strong>
          </div>
          <p className="dossier-description">{destination.description}</p>

          {destination.packages.length > 1 && (
            <section className="dossier-section">
              <h3>Choose your travel style</h3>
              <div className="variant-options">
                {destination.packages.map((item) => (
                  <button
                    type="button"
                    className={selectedSlug === item.slug ? 'selected' : ''}
                    key={item.slug}
                    aria-pressed={selectedSlug === item.slug}
                    onClick={() => setSelectedSlug(item.slug)}
                  >
                    <span>{item.label}</span>
                    <strong>{formatPrice(item.price, item.currency)}</strong>
                  </button>
                ))}
              </div>
            </section>
          )}

          <section className="dossier-section">
            <h3>What’s included</h3>
            <ul className="service-list">
              {selectedPackage.inclusions.map((item) => (
                <li key={item}><Check size={15} />{item}</li>
              ))}
            </ul>
          </section>

          <section className="dossier-section">
            <h3>What’s excluded</h3>
            <ul className="service-list exclusions">
              {selectedPackage.exclusions.map((item) => (
                <li key={item}><span />{item}</li>
              ))}
            </ul>
          </section>

          <p className="quotation-note">
            All prices are per person sharing. Exact hotels, airlines, and room categories are confirmed at quotation.
          </p>
          <Link className="button button-gold dossier-book" to={`/booking?destination=${encodeURIComponent(selectedPackage.id)}`} onClick={() => onBook(selectedPackage)}>
            Book This Journey <ArrowUpRight size={16} />
          </Link>
        </div>
      </motion.aside>
    </>
  )
}

export default function PackagesPage() {
  const { packages, loading, usingFallback, retrying, reload } = usePackages()
  const { selectDestination } = useBookingContext()
  const [search, setSearch] = useState('')
  const [region, setRegion] = useState('All')
  const [selectedCategories, setSelectedCategories] = useState([])
  const [selectedPrice, setSelectedPrice] = useState(null)
  const [durations, setDurations] = useState([])
  const [sort, setSort] = useState('featured')
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [selectedDestination, setSelectedDestination] = useState(null)
  const [mobileSearch, setMobileSearch] = useState('')

  const groupedPackages = useMemo(() => groupPackages(packages), [packages])
  const selectedPriceOption = selectedPrice
    ? priceOptions[selectedPrice.currency].find((option) => option.id === selectedPrice.id)
    : null

  const visibleDestinations = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase()
    const matches = groupedPackages.filter((destination) => {
      const regionMatch = region === 'All' || destination.region === region
      const categoryMatch = !selectedCategories.length || selectedCategories.includes(destination.category)
      const searchMatch = !normalizedSearch || [
        destination.name,
        ...destination.packages.map((item) => item.packageName || item.name),
        destination.location,
        destination.country,
        destination.description,
      ].join(' ').toLowerCase().includes(normalizedSearch)
      const durationMatch = !durations.length || destination.packages.some((item) => (
        durations.some((label) => {
          const range = durationOptions.find((option) => option.label === label)
          return item.duration >= range.min && item.duration <= range.max
        })
      ))
      const priceMatch = !selectedPriceOption || destination.packages.some((item) => (
        item.currency === selectedPrice.currency
          && item.price >= selectedPriceOption.min
          && item.price <= selectedPriceOption.max
      ))
      return regionMatch && categoryMatch && searchMatch && durationMatch && priceMatch
    })

    return matches.sort((first, second) => {
      if (sort === 'duration') return first.duration - second.duration
      if (sort === 'price-asc' || sort === 'price-desc') {
        const currencyOrder = { KES: 0, USD: 1 }
        if (first.currency !== second.currency) return currencyOrder[first.currency] - currencyOrder[second.currency]
        return sort === 'price-asc' ? first.price - second.price : second.price - first.price
      }
      return Number(second.is_featured) - Number(first.is_featured)
    })
  }, [groupedPackages, region, selectedCategories, search, durations, selectedPrice, selectedPriceOption, sort])

  const activeFilters = [
    ...(search.trim() ? [{ id: 'search', label: `Search: ${search.trim()}` }] : []),
    ...(region !== 'All' ? [{ id: 'region', label: region }] : []),
    ...selectedCategories.map((category) => ({ id: `category:${category}`, label: category })),
    ...(selectedPriceOption ? [{ id: 'price', label: selectedPriceOption.label }] : []),
    ...durations.map((duration) => ({ id: `duration:${duration}`, label: duration })),
  ]

  const spotlight = visibleDestinations.find((destination) => destination.is_featured) || visibleDestinations[0]
  const cardDestinations = spotlight
    ? visibleDestinations.filter((destination) => destination.key !== spotlight.key)
    : []
  const totalForRegion = region === 'All'
    ? destinationDirectory.length
    : destinationDirectory.filter((destination) => destination.region === region).length

  useEffect(() => {
    setMobileSearch(search)
  }, [search])

  useEffect(() => {
    if (!filtersOpen && !selectedDestination) return undefined
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const handleEscape = (event) => {
      if (event.key === 'Escape') {
        setFiltersOpen(false)
        setSelectedDestination(null)
      }
    }
    window.addEventListener('keydown', handleEscape)
    return () => {
      document.body.style.overflow = previousOverflow
      window.removeEventListener('keydown', handleEscape)
    }
  }, [filtersOpen, selectedDestination])

  function resetFilters() {
    setSearch('')
    setMobileSearch('')
    setRegion('All')
    setSelectedCategories([])
    setSelectedPrice(null)
    setDurations([])
    setSort('featured')
  }

  function removeFilter(id) {
    if (id === 'search') setSearch('')
    else if (id === 'region') {
      setRegion('All')
      setSelectedPrice(null)
    } else if (id === 'price') setSelectedPrice(null)
    else if (id.startsWith('category:')) {
      const category = id.slice('category:'.length)
      setSelectedCategories((current) => current.filter((item) => item !== category))
    } else if (id.startsWith('duration:')) {
      const duration = id.slice('duration:'.length)
      setDurations((current) => current.filter((item) => item !== duration))
    }
  }

  function toggleCategory(category) {
    setSelectedCategories((current) => current.includes(category)
      ? current.filter((item) => item !== category)
      : [...current, category])
  }

  function toggleDuration(duration) {
    setDurations((current) => current.includes(duration)
      ? current.filter((item) => item !== duration)
      : [...current, duration])
  }

  function openDossier(destination) {
    setSelectedDestination(destination)
  }

  function prepareBooking(selectedPackage) {
    selectDestination(selectedPackage.id)
    setSelectedDestination(null)
  }

  const filterProps = {
    region,
    setRegion,
    search,
    setSearch,
    selectedCategories,
    toggleCategory,
    selectedPrice,
    setSelectedPrice,
    durations,
    toggleDuration,
    sort,
    setSort,
    onReset: resetFilters,
  }

  return (
    <div className="page-wrap packages-page">
      <header className="directory-heading">
        <div>
          <span className="eyebrow">THE BLUEMOON COLLECTION</span>
          <h1>Journeys with <em>meaning.</em></h1>
        </div>
        <p>Considered escapes across Kenya and beyond. Find the place that feels like yours.</p>
      </header>

      <div className="mobile-filter-bar">
        <label className="filter-search mobile-search" htmlFor="mobile-directory-search">
          <Search size={16} aria-hidden="true" />
          <input
            id="mobile-directory-search"
            type="search"
            placeholder="Search destinations"
            value={mobileSearch}
            onChange={(event) => {
              setMobileSearch(event.target.value)
              setSearch(event.target.value)
            }}
          />
        </label>
        <button type="button" className="mobile-filter-trigger" onClick={() => setFiltersOpen(true)}>
          <SlidersHorizontal size={16} /> Filters
          {activeFilters.length > 0 && <span>{activeFilters.length}</span>}
        </button>
      </div>

      <div className="directory-layout">
        <aside className="filter-sidebar" aria-label="Filter journeys">
          <div className="filter-rail-heading">
            <span className="eyebrow">REFINE YOUR SEARCH</span>
            <SlidersHorizontal size={16} />
          </div>
          <FilterControls idPrefix="desktop" {...filterProps} />
        </aside>

        <main className="directory-main">
          <div className="results-toolbar">
            <p>Showing <strong>{visibleDestinations.length}</strong> of <strong>{totalForRegion}</strong> destinations</p>
            {usingFallback && !loading && (
              <button className="catalog-retry-pill" type="button" onClick={reload} disabled={retrying}>
                {retrying ? 'Checking live prices…' : 'Retry live catalogue'}
              </button>
            )}
          </div>

          {activeFilters.length > 0 && (
            <div className="active-filter-tags" aria-label="Active filters">
              {activeFilters.map((filter) => (
                <button type="button" key={filter.id} onClick={() => removeFilter(filter.id)}>
                  {filter.label}<X size={12} />
                </button>
              ))}
              <button type="button" className="clear-filter-tags" onClick={resetFilters}>Clear all</button>
            </div>
          )}

          {loading ? (
            <SkeletonCards />
          ) : visibleDestinations.length === 0 ? (
            <div className="no-results">
              <span className="eyebrow">A DIFFERENT HORIZON</span>
              <h2>No destinations match your filters.</h2>
              <p>Try another search or clear your filters to browse the full collection.</p>
              <button type="button" className="button button-outline" onClick={resetFilters}>Clear all filters</button>
            </div>
          ) : (
            <>
              <motion.article
                className="spotlight-card"
                key={`spotlight-${spotlight.key}`}
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
              >
                <button className="spotlight-photo" type="button" onClick={() => openDossier(spotlight)} aria-label={`View ${spotlight.name}`}>
                  <img src={spotlight.image} alt="" />
                  <span />
                  <span className="spotlight-label">THE SIGNATURE JOURNEY</span>
                </button>
                <div className="spotlight-copy">
                  <span className="eyebrow">{spotlight.location}</span>
                  <h2>{spotlight.name}</h2>
                  <p>{spotlight.description}</p>
                  <div className="spotlight-facts">
                    <span><Clock3 size={14} />{spotlight.duration} days · {spotlight.nights} nights</span>
                    <strong>{getPriceLabel(spotlight)} <small>per person sharing</small></strong>
                  </div>
                  <button className="text-link spotlight-link" type="button" onClick={() => openDossier(spotlight)}>
                    View itinerary <ArrowUpRight size={16} />
                  </button>
                </div>
              </motion.article>

              {cardDestinations.length > 0 && (
                <div className="editorial-grid">
                  {cardDestinations.map((destination) => (
                    <DestinationCard key={destination.key} destination={destination} onOpen={openDossier} />
                  ))}
                </div>
              )}
            </>
          )}
        </main>
      </div>

      <AnimatePresence>
        {filtersOpen && (
          <>
            <motion.button
              className="filter-drawer-backdrop"
              type="button"
              aria-label="Close filters"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setFiltersOpen(false)}
            />
            <motion.aside
              className="filter-drawer"
              role="dialog"
              aria-modal="true"
              aria-label="Filter journeys"
              initial={{ x: '-100%' }}
              animate={{ x: 0 }}
              exit={{ x: '-100%' }}
              transition={{ type: 'spring', damping: 30, stiffness: 280 }}
            >
              <div className="filter-drawer-header">
                <span className="eyebrow">REFINE YOUR SEARCH</span>
                <button type="button" aria-label="Close filters" onClick={() => setFiltersOpen(false)}><X size={18} /></button>
              </div>
              <FilterControls
                idPrefix="mobile"
                {...filterProps}
                onClose={() => setFiltersOpen(false)}
              />
            </motion.aside>
          </>
        )}
        {selectedDestination && (
          <PackageDrawer
            key={selectedDestination.key}
            destination={selectedDestination}
            onClose={() => setSelectedDestination(null)}
            onBook={prepareBooking}
          />
        )}
      </AnimatePresence>
    </div>
  )
}
