import { useMemo, useState } from 'react';
import { ArrowRight, ArrowUpRight, MapPin } from 'lucide-react';
import { Link } from 'react-router-dom';
import { categories, destinations } from '../data/destinations';
import { DestinationCard } from './DestinationCard';
import FeaturedDestinationCarousel from './FeaturedDestinationCarousel';
import { handleImageError } from '../utils/imageFallback';

const homepageCategories = [
  { id: 'all', label: 'All Destinations' },
  { id: 'kenya', label: 'Kenya' },
  { id: 'international', label: 'International' },
  { id: 'adventure', label: 'Adventure' },
  { id: 'luxury', label: 'Luxury' },
  { id: 'beaches', label: 'Beaches' },
  { id: 'wildlife', label: 'Wildlife' }
];

function matchesHomeCategory(destination, category) {
  if (category === 'kenya') return destination.scope === 'Kenya';
  if (category === 'international') return destination.scope === 'International';
  if (category === 'adventure') return destination.tags.includes('adventure');
  if (category === 'luxury') return destination.tags.includes('luxury');
  if (category === 'beaches') return destination.categories.includes('baycation');
  if (category === 'wildlife') return destination.tags.includes('wildlife');
  return true;
}

export default function BentoHome({ onBook }) {
  const [activeCategory, setActiveCategory] = useState('all');
  const featuredDestinations = useMemo(
    () => destinations.filter((destination) => matchesHomeCategory(destination, activeCategory)),
    [activeCategory]
  );
  const hero = destinations.find((destination) => destination.id === 'maasai-mara');
  const storyDestinations = [
    destinations.find((item) => item.id === 'maasai-mara'),
    destinations.find((item) => item.id === 'diani-beach'),
    destinations.find((item) => item.id === 'mount-kenya-lodges'),
    destinations.find((item) => item.id === 'paris-escape'),
    destinations.find((item) => item.id === 'maldives-villas'),
    destinations.find((item) => item.id === 'samburu'),
    destinations.find((item) => item.id === 'santorini'),
    destinations.find((item) => item.id === 'watamu-marine-park')
  ].filter(Boolean);
  const popularDestinations = useMemo(
    () => [...destinations].sort((a, b) => b.rating - a.rating || b.reviews - a.reviews).slice(0, 6),
    []
  );
  const editorialTiles = [
    { destination: destinations.find((item) => item.id === 'diani-beach'), label: 'Coastal calm', size: 'tile-wide' },
    { destination: destinations.find((item) => item.id === 'paris-escape'), label: 'City lights', size: '' },
    { destination: destinations.find((item) => item.id === 'lake-naivasha'), label: 'Closer escapes', size: '' }
  ];
  const storyCategory = (destination) => categories.find((item) => destination.categories.includes(item.id))?.id || 'all';

  return (
    <main className="home-page">
      <section className="home-hero page-wrap" aria-labelledby="home-title">
        <div className="home-intro">
          <span className="eyebrow">Travel, thoughtfully curated</span>
          <h1 id="home-title">Find your place<br />in the <em>wide blue.</em></h1>
          <p>Exceptional stays and considered journeys, shaped around the way you want to feel.</p>
          <Link to="/booking" className="button button-gold">
            Explore all journeys <ArrowRight size={17} />
          </Link>
        </div>
        <Link to={`/destinations/${hero.id}`} className="home-hero-feature">
          <img src={hero.image} alt={`${hero.title}, ${hero.location}`} onError={handleImageError} />
          <span className="hero-feature-label"><MapPin size={14} /> Signature safari · Kenya</span>
          <div className="hero-feature-copy">
            <span className="eyebrow">The BlueMoon selection</span>
            <h2>{hero.title}</h2>
            <p>{hero.description}</p>
            <span className="hero-feature-link">Discover the journey <ArrowUpRight size={16} /></span>
          </div>
        </Link>
      </section>

      <section className="editorial-bento page-wrap" aria-label="Explore the collection">
        <div className="editorial-bento-heading">
          <div><span className="eyebrow">Inspiration for every kind of away</span><h2>Consider this your <em>invitation.</em></h2></div>
          <Link to="/booking" className="text-link">Explore all <ArrowRight size={15} /></Link>
        </div>
        <div className="bento-grid">
          {editorialTiles.map(({ destination, label, size }) => (
            <Link key={destination.id} to={`/destinations/${destination.id}`} className={`bento-tile ${size}`}>
              <img src={destination.image} alt="" loading="lazy" onError={handleImageError} />
              <span>{label}</span>
              <div><h3>{destination.title}</h3><ArrowUpRight size={18} /></div>
            </Link>
          ))}
        </div>
      </section>

      <section className="stories-section page-wrap" aria-labelledby="stories-title">
        <div className="section-heading">
          <div><span className="eyebrow">A little inspiration</span><h2 id="stories-title">Destination stories</h2></div>
          <Link to="/booking" className="text-link">Browse journeys <ArrowRight size={15} /></Link>
        </div>
        <div className="story-strip">
          {storyDestinations.map((destination) => {
            const category = storyCategory(destination);
            return (
              <Link
                key={destination.id}
                to={`/booking?category=${category}&dest=${destination.id}`}
                className="destination-story"
              >
                <span className="story-image-wrap"><img src={destination.image} alt="" loading="lazy" onError={handleImageError} /></span>
                <span>{destination.title.split(' ').slice(0, 2).join(' ')}</span>
              </Link>
            );
          })}
        </div>
      </section>

      <section className="home-featured-section page-wrap" aria-labelledby="featured-title">
        <div className="section-heading featured-section-heading">
          <div><span className="eyebrow">The world, your way</span><h2 id="featured-title">Explore the collection</h2></div>
          <Link to="/gallery" className="text-link">Open the lookbook <ArrowRight size={15} /></Link>
        </div>
        <div className="home-category-filters" role="group" aria-label="Filter featured destinations">
          {homepageCategories.map((item) => (
            <button
              type="button"
              key={item.id}
              className={`category-pill${activeCategory === item.id ? ' active' : ''}`}
              aria-pressed={activeCategory === item.id}
              onClick={() => setActiveCategory(item.id)}
            >
              {item.label}
            </button>
          ))}
        </div>
        <FeaturedDestinationCarousel destinations={featuredDestinations} onBook={onBook} />
      </section>

      <section className="popular-section page-wrap" aria-labelledby="popular-title">
        <div className="section-heading">
          <div><span className="eyebrow">Loved by our travellers</span><h2 id="popular-title">Popular destinations</h2></div>
          <Link to="/booking" className="text-link">View all <ArrowRight size={15} /></Link>
        </div>
        <div className="popular-grid">
          {popularDestinations.map((destination) => (
            <DestinationCard key={destination.id} destination={destination} compact />
          ))}
        </div>
      </section>
    </main>
  );
}
