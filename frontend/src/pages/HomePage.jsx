import { motion } from 'framer-motion'
import { ArrowDown, ArrowRight, ArrowUpRight, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import HeroSlideshow from '../components/HeroSlideshow'
import { Notice } from '../components/States'
import { usePackages } from '../hooks/usePackages'
import { useTestimonials } from '../hooks/useTestimonials'
import { formatMoney } from '../services/api'

const collections = [
  { title: 'Wild at heart', category: 'Wildlife', image: '/assets/images/Maasai+Mara.jpg', number: '01' },
  { title: 'Find your altitude', category: 'Adventure', image: '/assets/images/Mt+Kenya.jpg', number: '02' },
  { title: 'A slower kind of escape', category: 'Beaches', image: '/assets/images/Diani+Beach.jpg', number: '03' },
]

export default function HomePage() {
  const { packages, loading, usingFallback, retrying, reload } = usePackages()
  const { testimonials, loading: testimonialsLoading, error: testimonialsError, reload: reloadTestimonials } = useTestimonials()
  const selectedPackages = packages.filter((item) => item.is_featured)
  const featured = (selectedPackages.length ? selectedPackages : packages).slice(0, 3)

  return (
    <div className="home-page">
      <section className="hero-section">
        <HeroSlideshow>
          {(activeSlide) => (
            <div className="hero-copy">
              <motion.span className="eyebrow hero-eyebrow" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
                <span className="eyebrow-dot" /> INDEPENDENT TRAVEL, THOUGHTFULLY MADE
              </motion.span>
              <motion.h1 initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.08 }}>
                The world is wide.<br />
                <em>Make it yours.</em>
              </motion.h1>
              <motion.p
                key={activeSlide.id}
                className="hero-slide-caption"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                aria-live="polite"
              >
                {activeSlide.caption}
              </motion.p>
              <motion.div className="hero-actions" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.28 }}>
                <Link className="button button-gold" to="/gallery">Explore destinations <ArrowUpRight size={16} /></Link>
                <Link className="text-link" to="/booking">Plan your journey <ArrowRight size={16} /></Link>
              </motion.div>
              <div className="hero-note">
                <span className="note-line" />
                <span>Curated with care in Kenya, for everywhere.</span>
              </div>
            </div>
          )}
        </HeroSlideshow>
        <a className="scroll-cue" href="#discover"><ArrowDown size={15} /> Scroll to discover</a>
      </section>

      <section className="section-block featured-section" id="discover">
        <div className="section-heading">
          <div>
            <span className="eyebrow">FEATURED TRAVEL IDEAS</span>
            <h2>Journeys that stay<br /><em>with you.</em></h2>
          </div>
          <Link className="text-link" to="/packages">See all journeys <ArrowRight size={16} /></Link>
        </div>
        {usingFallback && !loading && (
          <button className="catalog-retry-pill" type="button" onClick={reload} disabled={retrying}>
            {retrying ? 'Checking live prices…' : 'Retry live catalogue'}
          </button>
        )}
        {loading && <div className="loading-state" role="status">Loading published journeys…</div>}
        {!loading && featured.length === 0 && (
          <div className="empty-panel">
            <span className="eyebrow">CATALOGUE UPDATE</span>
            <h2>No published journeys yet.</h2>
            <p>Our team can help you explore options while the online catalogue is being updated.</p>
            <Link className="button button-outline" to="/contact">Talk to our team</Link>
          </div>
        )}
        {!loading && featured.length > 0 && (
          <>
          {featured.some((item) => item.isSample) && (
            <p className="sample-notice" role="note">
              These are sample journeys with indicative prices and illustrative photos. Confirm details and availability with BlueMoon; sample listings cannot be booked online.
            </p>
          )}
          <div className={`featured-grid featured-grid-count-${featured.length}`}>
            {featured.map((destination, index) => (
              <Link
                className={`featured-card featured-card-${index + 1}`}
                to={`/booking?destination=${encodeURIComponent(destination.id)}`}
                key={destination.id}
              >
                <img
                  src={destination.image}
                  alt={destination.isSample ? `Illustrative travel photo for ${destination.name}` : destination.name}
                  loading="lazy"
                />
                {destination.isSample && <span className="sample-badge">SAMPLE</span>}
                <span className="featured-number">{String(index + 1).padStart(2, '0')}</span>
                <div className="featured-card-caption">
                  <span>{destination.region || destination.category}</span>
                  <h3>{destination.name}</h3>
                  <span className="featured-price">
                    {destination.price === null
                      ? 'Price on request'
                      : destination.isSample
                        ? `Indicative ${formatMoney(destination.price, destination.currency)}`
                      : destination.currency
                        ? `From ${formatMoney(destination.price, destination.currency)}`
                        : `${destination.price.toLocaleString()} · currency not specified`}
                  </span>
                  <span className="featured-arrow"><ArrowUpRight size={17} /></span>
                </div>
              </Link>
            ))}
            {featured.length === 3 && (
              <div className="featured-standard">
                <span className="featured-standard-divider" />
                <span className="featured-standard-label">THE BLUEMOON STANDARD</span>
                <p className="featured-standard-quote">
                  “The finest journeys aren't rushed through checklists. They are shaped around quiet mornings, unhurried coastlines, and the stories you carry home.”
                </p>
                <p className="featured-standard-detail">
                  Every itinerary is curated with hand-picked stays, seamless transfers, and transparent pricing across 25 Kenyan and 25 international destinations.
                </p>
              </div>
            )}
          </div>
          </>
        )}
      </section>

      <section className="manifesto-section">
        <div className="manifesto-mark"><Sparkles size={20} /></div>
        <span className="eyebrow">THE ART OF GOING WELL</span>
        <h2>Not just a place to go.<br /><em>A feeling to come back to.</em></h2>
        <p>We believe the best journeys leave room for wonder. Tell us what moves you; we’ll help you find your way there.</p>
        <Link className="button button-outline" to="/about">Meet BlueMoon <ArrowRight size={16} /></Link>
      </section>

      <section className="section-block collection-section">
        <div className="section-heading">
          <div><span className="eyebrow">FIND YOUR KIND OF ELSEWHERE</span><h2>Travel by <em>feeling.</em></h2></div>
          <p>Every traveller has a different horizon. Start with the one that calls to you.</p>
        </div>
        <div className="collection-grid">
          {collections.map((collection) => (
            <Link className="collection-card" to={`/gallery?category=${collection.category}`} key={collection.number}>
              <img src={collection.image} alt="" loading="lazy" />
              <span className="collection-number">{collection.number}</span>
              <div><span className="eyebrow">{collection.category.toUpperCase()}</span><h3>{collection.title}</h3></div>
              <ArrowUpRight className="collection-arrow" size={18} />
            </Link>
          ))}
        </div>
      </section>

      <section className="values-section">
        <div className="values-intro">
          <span className="eyebrow">A BETTER WAY TO GET THERE</span>
          <h2>Thoughtful from<br /><em>the first hello.</em></h2>
          <Link className="text-link" to="/contact">Talk to our team <ArrowRight size={16} /></Link>
        </div>
        <div className="value-list">
          {[
            ['01', 'Made around you', 'Personal planning starts with what you love, not a pre-set itinerary.'],
            ['02', 'Rooted in place', 'Local perspective helps bring each destination to life.'],
            ['03', 'Here when you need us', 'A real team to help you plan, prepare, and ask questions.'],
          ].map(([number, title, text]) => (
            <article className="value-item" key={number}>
              <span>{number}</span><div><h3>{title}</h3><p>{text}</p></div>
            </article>
          ))}
        </div>
      </section>

      <section className="testimonial-section">
        <div className="section-heading">
          <div><span className="eyebrow">NOTES FROM THE ROAD</span><h2>Better told <em>by you.</em></h2></div>
          <span className="testimonial-source">Stories shared by our travellers</span>
        </div>
        {testimonialsError && <Notice tone="error" onRetry={reloadTestimonials}>{testimonialsError}</Notice>}
        {testimonialsLoading
          ? <div className="loading-state" role="status">Loading traveller stories…</div>
          : testimonials.length
            ? <div className="testimonial-grid">
                {testimonials.map((item) => (
                  <blockquote key={item.id}>
                    <span className="quote-mark">“</span>
                    <p>{item.quote}</p>
                    <footer><strong>{item.customer_name}</strong><span>{item.location || ''}</span></footer>
                  </blockquote>
                ))}
              </div>
            : <p className="testimonial-source">No traveller stories have been published yet.</p>}
      </section>

      <section className="closing-cta">
        <div><span className="eyebrow">YOUR NEXT CHAPTER IS OUT THERE</span><h2>Shall we find <em>your way?</em></h2></div>
        <Link className="button button-gold" to="/contact">Start a conversation <ArrowUpRight size={16} /></Link>
      </section>
    </div>
  )
}
