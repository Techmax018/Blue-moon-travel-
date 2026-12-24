import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { ArrowLeft, ArrowRight, ArrowUpRight, MapPin, Search } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { categories } from '../data/inspiration'
import { formatMoney } from '../services/api'
import { useBookingContext } from '../context/BookingContext'
import { useDestinations } from '../hooks/useDestinations'
import { Notice, PageIntro } from '../components/States'

function matchesCategory(destination, category) {
  if (category === 'All') return true
  const search = `${destination.category} ${destination.region} ${destination.country || ''} ${destination.name}`.toLowerCase()
  if (category === 'Kenya') return search.includes('kenya')
  if (category === 'International') return !search.includes('kenya')
  return search.includes(category.toLowerCase().replace(/s$/, ''))
}

export default function GalleryPage() {
  const { destinations, loading, error, reload } = useDestinations()
  const { selectDestination } = useBookingContext()
  const [params, setParams] = useSearchParams()
  const [activeCategory, setActiveCategory] = useState(params.get('category') || 'All')
  const [query, setQuery] = useState('')
  const [activeIndex, setActiveIndex] = useState(0)
  const stageRef = useRef(null)
  const reducedMotion = useReducedMotion()

  const visible = useMemo(() => destinations.filter((item) => {
    const categoryMatch = matchesCategory(item, activeCategory)
    const queryMatch = `${item.name} ${item.region} ${item.category}`.toLowerCase().includes(query.toLowerCase())
    return categoryMatch && queryMatch
  }), [destinations, activeCategory, query])
  const active = visible[activeIndex]
  const isPublishedPackage = active && active.price !== null && active.duration

  useEffect(() => {
    const requestedId = params.get('destination')
    if (requestedId) {
      const requestedIndex = visible.findIndex((item) => item.id === requestedId)
      if (requestedIndex >= 0) setActiveIndex(requestedIndex)
    } else {
      setActiveIndex((index) => Math.min(index, Math.max(visible.length - 1, 0)))
    }
  }, [params, visible])

  useEffect(() => {
    if (!active && visible.length) setActiveIndex(0)
  }, [active, visible.length])

  useEffect(() => {
    function onKeyDown(event) {
      if (event.target instanceof HTMLElement && ['INPUT', 'TEXTAREA', 'SELECT'].includes(event.target.tagName)) return
      if (event.key === 'ArrowRight') setActiveIndex((index) => Math.min(index + 1, visible.length - 1))
      if (event.key === 'ArrowLeft') setActiveIndex((index) => Math.max(index - 1, 0))
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [visible.length])

  function chooseCategory(category) {
    setActiveCategory(category)
    setActiveIndex(0)
    setParams((current) => {
      const next = new URLSearchParams(current)
      if (category === 'All') next.delete('category')
      else next.set('category', category)
      next.delete('destination')
      return next
    })
  }

  function chooseDestination(index) {
    setActiveIndex(index)
    if (visible[index]?.id) selectDestination(visible[index].id)
  }

  function bookDestination() {
    if (isPublishedPackage) selectDestination(active.id)
  }

  return (
    <div className="page-wrap gallery-page">
      <PageIntro eyebrow="THE DESTINATION EDIT" title={<>Find your <em>somewhere.</em></>}>
        Browse destinations currently published in the catalogue. Sample listings and illustrative photographs are marked; confirm travel details and availability with BlueMoon.
      </PageIntro>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}

      <div className="explorer-toolbar">
        <div className="category-pills" role="group" aria-label="Filter destinations by category">
          {categories.map((category) => (
            <button
              type="button"
              key={category}
              className={`category-pill${activeCategory === category ? ' selected' : ''}`}
              aria-pressed={activeCategory === category}
              onClick={() => chooseCategory(category)}
            >
              {category}
            </button>
          ))}
        </div>
        <label className="search-field">
          <Search size={16} />
          <span className="sr-only">Search destinations</span>
          <input value={query} onChange={(event) => { setQuery(event.target.value); setActiveIndex(0) }} placeholder="Find a place" />
        </label>
      </div>

      {loading && <div className="loading-state" role="status">Finding the right horizon…</div>}
      {!loading && !error && !visible.length && (
        <div className="empty-panel">
          <span className="eyebrow">NOTHING HERE JUST YET</span>
          <h2>Try another view.</h2>
          <button type="button" className="button button-outline" onClick={() => { setQuery(''); chooseCategory('All') }}>Show all destinations</button>
        </div>
      )}

      {!loading && active && (
        <>
          <div className="explorer-layout">
            <section
              className="destination-stage"
              ref={stageRef}
              tabIndex={0}
              aria-label="Selected destination. Use left and right arrow keys to browse."
              onKeyDown={(event) => {
                if (event.key === 'ArrowRight') chooseDestination(Math.min(activeIndex + 1, visible.length - 1))
                if (event.key === 'ArrowLeft') chooseDestination(Math.max(activeIndex - 1, 0))
              }}
            >
              <AnimatePresence mode="wait">
                <motion.div
                  className="stage-photo"
                  key={active.id}
                  initial={{ opacity: 0, x: reducedMotion ? 0 : 24 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: reducedMotion ? 0 : -20 }}
                  transition={{ duration: reducedMotion ? 0 : 0.32 }}
                  drag="x"
                  dragConstraints={{ left: 0, right: 0 }}
                  dragElastic={0.14}
                  onDragEnd={(_, info) => {
                    if (info.offset.x < -65) chooseDestination(Math.min(activeIndex + 1, visible.length - 1))
                    if (info.offset.x > 65) chooseDestination(Math.max(activeIndex - 1, 0))
                  }}
                >
                  <img
                    src={active.image}
                    alt={active.isSample ? `Illustrative travel photo for ${active.name}` : active.name}
                  />
                  <div className="stage-shade" />
                  {active.isSample && <span className="sample-badge">SAMPLE</span>}
                  <span className="stage-count">{String(activeIndex + 1).padStart(2, '0')} <i /> {String(visible.length).padStart(2, '0')}</span>
                  <div className="stage-copy">
                    <span className="eyebrow">{active.category} {active.region ? `· ${active.region}` : ''}</span>
                    <h2>{active.name}</h2>
                  </div>
                  <span className="drag-hint">Swipe to explore</span>
                </motion.div>
              </AnimatePresence>
              <div className="stage-controls">
                <button aria-label="Previous destination" type="button" onClick={() => chooseDestination(Math.max(activeIndex - 1, 0))} disabled={activeIndex === 0}><ArrowLeft size={17} /></button>
                <div className="stage-dots" aria-label={`Destination ${activeIndex + 1} of ${visible.length}`}>
                  {visible.slice(0, 9).map((item, index) => (
                    <button
                      type="button"
                      key={item.id}
                      aria-label={`Show ${item.name}`}
                      aria-current={index === activeIndex ? 'true' : undefined}
                      className={index === activeIndex ? 'current' : ''}
                      onClick={() => chooseDestination(index)}
                    />
                  ))}
                  {visible.length > 9 && <span>+{visible.length - 9}</span>}
                </div>
                <button aria-label="Next destination" type="button" onClick={() => chooseDestination(Math.min(activeIndex + 1, visible.length - 1))} disabled={activeIndex === visible.length - 1}><ArrowRight size={17} /></button>
              </div>
            </section>

            <aside className="destination-dossier">
              <div className="dossier-topline"><span className="eyebrow">DESTINATION NOTES</span><span>{String(activeIndex + 1).padStart(2, '0')} / {String(visible.length).padStart(2, '0')}</span></div>
              <h2>{active.name}</h2>
              {active.region && <p className="destination-region"><MapPin size={15} />{active.region}</p>}
              <p className="dossier-description">
                {active.description || 'Explore details and current availability for this destination.'}
              </p>
              <div className="dossier-facts">
                {active.duration && <div><span>Duration</span><strong>{active.duration} days</strong></div>}
                {Number.isFinite(active.price) && active.currency && <div><span>From</span><strong>{formatMoney(active.price, active.currency)}</strong></div>}
                {Number.isFinite(active.price) && !active.currency && <div><span>Catalogue amount</span><strong>{active.price.toLocaleString()} · currency unspecified</strong></div>}
                {!Number.isFinite(active.price) && <div><span>Availability</span><strong>Ask us to plan</strong></div>}
              </div>
              <p className="availability-note">
                {active.isSample
                  ? 'Sample destination and illustrative photo only. Confirm current itinerary, availability, and price with the travel team.'
                  : active.price === null || !active.duration
                  ? 'A priced package has not been published for this destination. Contact us for current options.'
                  : active.currency
                    ? 'Package details and final pricing are confirmed by the travel team.'
                    : 'A catalogue amount is listed, but the API does not specify its currency. Confirm the amount with the travel team before paying.'}
              </p>
              {isPublishedPackage ? (
                <Link className="button button-gold dossier-cta" to={`/booking?destination=${encodeURIComponent(active.id)}`} onClick={bookDestination}>
                  Ask about this journey <ArrowUpRight size={16} />
                </Link>
              ) : (
                <Link className="button button-outline dossier-cta" to="/contact">Ask us about this place <ArrowUpRight size={16} /></Link>
              )}
              <p className="keyboard-hint">Use ← → keys or the filmstrip to browse</p>
            </aside>
          </div>

          <div className="filmstrip-wrap">
            <div className="filmstrip-label"><span className="eyebrow">THE COLLECTION</span><span>{visible.length} published destinations</span></div>
            <div className="filmstrip" role="list" aria-label="All visible destinations">
              {visible.map((item, index) => (
                <button
                  type="button"
                  role="listitem"
                  key={item.id}
                  className={`filmstrip-item${index === activeIndex ? ' active' : ''}`}
                  aria-current={index === activeIndex ? 'true' : undefined}
                  onClick={() => chooseDestination(index)}
                >
                  <img src={item.image} alt="" loading="lazy" />
                  <span>{item.name}</span>
                  <ArrowUpRight size={13} />
                </button>
              ))}
            </div>
          </div>
        </>
      )}
      <div className="catalog-footnote">
        <span className="eyebrow">A NOTE ON AVAILABILITY</span>
        <p>Only destinations returned by the catalogue are shown. Sample listings and their photos are illustrative; package pricing and availability must be confirmed before booking.</p>
      </div>
    </div>
  )
}
