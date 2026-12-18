/**
 * BlueMoon Travels — booking.js  (unified single-sidebar redesign)
 * One filter sidebar controls ALL destinations (Local + International).
 * Scope selector: All | International | Kenya
 * All modal IDs and global function names preserved.
 */

const FALLBACK_IMG = 'assets/images/background.jpg';

/* ============================================================
   DATA — LOCAL KENYA TRIPS (12 destinations)
   ============================================================ */
const localTrips = [
  {
    title:    'Mount Kenya Trek',
    location: 'Central Kenya',
    desc:     'Summit Africa\'s second-highest peak across dramatic moorlands, glacial valleys and rare alpine wildlife.',
    price:    68000, currency: 'KES',
    image:    'assets/images/Mt+Kenya.jpg',
    duration: '4 Days / 3 Nights', durationDays: 4,
    rating: 4.8, reviews: 143,
    badge: null, types: ['Adventure','Solo'], scope: 'kenya',
  },
  {
    title:    'Maasai Mara Great Migration Safari',
    location: 'Maasai Mara, Kenya',
    desc:     'Witness a million wildebeest thunder across the Mara River. Morning balloon safaris, Big Five tracking and luxury tented camps.',
    price:    95000, currency: 'KES',
    image:    'assets/images/Maasai+Mara.jpg',
    duration: '4 Days / 3 Nights', durationDays: 4,
    rating: 4.9, reviews: 412,
    badge: 'Signature', types: ['Wildlife','Luxury','Family'], scope: 'kenya',
  },
  {
    title:    'Diani Beach Escape',
    location: 'Diani, Kenya',
    desc:     'Pristine white sands, coral reefs, water sports, and candlelit beach dinners on Kenya\'s most beautiful coast.',
    price:    64000, currency: 'KES',
    image:    'assets/images/Diani+Beach.jpg',
    duration: '5 Days / 4 Nights', durationDays: 5,
    rating: 4.7, reviews: 227,
    badge: 'Popular', types: ['Relaxation','Luxury','Family'], scope: 'kenya',
  },
  {
    title:    'Amboseli Elephant Safari',
    location: 'Amboseli, Kenya',
    desc:     'Iconic elephant herds silhouetted against Kilimanjaro at dawn, Maasai cultural visits, and open savannah game drives.',
    price:    58000, currency: 'KES',
    image:    'assets/images/Amboseli.jpg',
    duration: '3 Days / 2 Nights', durationDays: 3,
    rating: 4.6, reviews: 189,
    badge: null, types: ['Wildlife','Cultural'], scope: 'kenya',
  },
  {
    title:    'Lake Naivasha & Hell\'s Gate Cycling Tour',
    location: 'Naivasha, Kenya',
    desc:     'Cycle through Hell\'s Gate gorge, boat across flamingo-dotted Lake Naivasha, and spot hippos at sunset.',
    price:    28000, currency: 'KES',
    image:    'https://images.unsplash.com/photo-1504280390367-361c6d9f38f4?auto=format&fit=crop&w=900&q=80',
    duration: '2 Days / 1 Night', durationDays: 2,
    rating: 4.5, reviews: 96,
    badge: null, types: ['Adventure','Family','Solo'], scope: 'kenya',
  },
  {
    title:    'Lamu Island Cultural Retreat',
    location: 'Lamu, Kenya',
    desc:     'UNESCO World Heritage old town, dhow sailing, Swahili cuisine, and car-free island tranquillity.',
    price:    82000, currency: 'KES',
    image:    'https://images.unsplash.com/photo-1573790387438-4da905039392?auto=format&fit=crop&w=900&q=80',
    duration: '4 Days / 3 Nights', durationDays: 4,
    rating: 4.8, reviews: 134,
    badge: 'Hidden Gem', types: ['Cultural','Relaxation','Luxury'], scope: 'kenya',
  },
  {
    title:    'Samburu National Reserve Expedition',
    location: 'Samburu, Kenya',
    desc:     'Track rare northern species — reticulated giraffe, Grevy\'s zebra, gerenuk — in Kenya\'s most remote wilderness.',
    price:    76000, currency: 'KES',
    image:    'https://images.unsplash.com/photo-1516426122078-c23e76319801?auto=format&fit=crop&w=900&q=80',
    duration: '3 Days / 2 Nights', durationDays: 3,
    rating: 4.7, reviews: 88,
    badge: null, types: ['Wildlife','Cultural'], scope: 'kenya',
  },
  {
    title:    'Watamu Marine Park & Reef Dive',
    location: 'Watamu, Kenya',
    desc:     'Snorkel vibrant coral reefs, kayak through mangroves, and spot whale sharks in a UNESCO-protected marine biosphere.',
    price:    52000, currency: 'KES',
    image:    'https://images.unsplash.com/photo-1559827291-72ee739d0d9a?auto=format&fit=crop&w=900&q=80',
    duration: '4 Days / 3 Nights', durationDays: 4,
    rating: 4.6, reviews: 112,
    badge: null, types: ['Relaxation','Adventure','Family'], scope: 'kenya',
  },
  {
    title:    'Tsavo East & West Wilderness Safari',
    location: 'Tsavo, Kenya',
    desc:     'Kenya\'s largest national park — red elephants, lava flows, Lugard Falls and vast untamed bush.',
    price:    71000, currency: 'KES',
    image:    'https://images.unsplash.com/photo-1551632436-cbf8dd35adfa?auto=format&fit=crop&w=900&q=80',
    duration: '4 Days / 3 Nights', durationDays: 4,
    rating: 4.5, reviews: 76,
    badge: null, types: ['Wildlife','Adventure'], scope: 'kenya',
  },
  {
    title:    'Lake Nakuru Flamingo & Rhino Tour',
    location: 'Nakuru, Kenya',
    desc:     'Millions of flamingos turn the lake pink. Watch black and white rhinos roam freely in this Rift Valley gem.',
    price:    32000, currency: 'KES',
    image:    'https://images.unsplash.com/photo-1547471080-7cc2caa01a7e?auto=format&fit=crop&w=900&q=80',
    duration: '2 Days / 1 Night', durationDays: 2,
    rating: 4.6, reviews: 155,
    badge: null, types: ['Wildlife','Family'], scope: 'kenya',
  },
  {
    title:    'Kisumu & Lake Victoria Getaway',
    location: 'Kisumu, Kenya',
    desc:     'Explore the third-largest freshwater lake, fresh tilapia at the lakefront, Kisumu Museum and local market culture.',
    price:    24000, currency: 'KES',
    image:    'https://images.unsplash.com/photo-1509316785289-025f5b846b35?auto=format&fit=crop&w=900&q=80',
    duration: '3 Days / 2 Nights', durationDays: 3,
    rating: 4.3, reviews: 62,
    badge: null, types: ['Cultural','Relaxation'], scope: 'kenya',
  },
  {
    title:    'Nanyuki & Ol Pejeta Conservancy',
    location: 'Nanyuki, Kenya',
    desc:     'Meet the last two northern white rhinos on Earth, track chimpanzees, and stay in luxury conservancy lodges.',
    price:    88000, currency: 'KES',
    image:    'https://images.unsplash.com/photo-1534759926276-b06d12ec1a39?auto=format&fit=crop&w=900&q=80',
    duration: '3 Days / 2 Nights', durationDays: 3,
    rating: 4.9, reviews: 207,
    badge: 'Conservation', types: ['Wildlife','Luxury'], scope: 'kenya',
  },
];

/* ============================================================
   DATA — INTERNATIONAL TRIPS (12 destinations)
   ============================================================ */
const internationalTrips = [
  {
    title:    'Paris Escape',
    location: 'Paris, France',
    desc:     'Five nights of art, cuisine and romance — Eiffel Tower, the Louvre, Montmartre and a candlelit Seine dinner cruise.',
    price:    2299, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1499856871958-5b9627545d1a?auto=format&fit=crop&w=900&q=80',
    duration: '5 Days / 4 Nights', durationDays: 5,
    rating: 4.9, reviews: 238,
    badge: 'Bestseller', types: ['Cultural','Luxury','Solo'], scope: 'international',
  },
  {
    title:    'Santorini Sunset Retreat',
    location: 'Santorini, Greece',
    desc:     'Whitewashed cliffside villas, volcanic black-sand beaches, caldera sunsets and Aegean wine tasting.',
    price:    2799, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?auto=format&fit=crop&w=900&q=80',
    duration: '6 Days / 5 Nights', durationDays: 6,
    rating: 4.8, reviews: 174,
    badge: 'Luxury', types: ['Relaxation','Luxury'], scope: 'international',
  },
  {
    title:    'Dubai Luxury & Desert Safari',
    location: 'Dubai, UAE',
    desc:     'Burj Khalifa at the top, gold souk, desert dune bashing by sunset, and a traditional dhow dinner on the Creek.',
    price:    3199, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1512453979798-5ea266f8880c?auto=format&fit=crop&w=900&q=80',
    duration: '5 Days / 4 Nights', durationDays: 5,
    rating: 4.7, reviews: 312,
    badge: 'Popular', types: ['Luxury','Adventure','Family'], scope: 'international',
  },
  {
    title:    'Bali Tropical Sanctuary',
    location: 'Bali, Indonesia',
    desc:     'Lush rice terraces, ancient temples, world-class surf breaks, Ubud wellness retreats and Balinese cooking classes.',
    price:    1899, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=900&q=80',
    duration: '7 Days / 6 Nights', durationDays: 7,
    rating: 4.8, reviews: 421,
    badge: 'Fan Favourite', types: ['Relaxation','Cultural','Solo'], scope: 'international',
  },
  {
    title:    'Maldives Overwater Villas',
    location: 'Maldives',
    desc:     'Arrive by seaplane to your private overwater bungalow — coral reefs, bioluminescent lagoons and pure seclusion.',
    price:    4499, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1573843981267-be1999ff37cd?auto=format&fit=crop&w=900&q=80',
    duration: '5 Days / 4 Nights', durationDays: 5,
    rating: 5.0, reviews: 98,
    badge: 'Ultra Luxury', types: ['Luxury','Relaxation'], scope: 'international',
  },
  {
    title:    'Swiss Alps Scenic Express',
    location: 'Switzerland',
    desc:     'Ride the Glacier Express through snow peaks, ski Zermatt slopes and wake to the Matterhorn at sunrise.',
    price:    3599, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?auto=format&fit=crop&w=900&q=80',
    duration: '6 Days / 5 Nights', durationDays: 6,
    rating: 4.9, reviews: 156,
    badge: 'Scenic', types: ['Adventure','Luxury','Cultural'], scope: 'international',
  },
  {
    title:    'Kyoto Cultural Discovery',
    location: 'Kyoto, Japan',
    desc:     'Bamboo groves, moss-covered temples, geisha districts and an intimate matcha ceremony in ancient Gion.',
    price:    2599, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=900&q=80',
    duration: '7 Days / 6 Nights', durationDays: 7,
    rating: 4.9, reviews: 203,
    badge: null, types: ['Cultural','Solo'], scope: 'international',
  },
  {
    title:    'Cape Town Coastal Explorer',
    location: 'Cape Town, South Africa',
    desc:     'Table Mountain cable car, Cape Point drive, penguin beach at Boulders, and world-class Stellenbosch wines.',
    price:    2199, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1580060839134-75a5edca2e99?auto=format&fit=crop&w=900&q=80',
    duration: '5 Days / 4 Nights', durationDays: 5,
    rating: 4.7, reviews: 189,
    badge: null, types: ['Adventure','Cultural','Family'], scope: 'international',
  },
  {
    title:    'Zanzibar Spice & Beach Getaway',
    location: 'Zanzibar, Tanzania',
    desc:     'Stone Town\'s UNESCO medina, spice farm tours, dhow snorkelling in turquoise shallows and powder-white beaches.',
    price:    1699, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1504002328853-d8e7bef85fe9?auto=format&fit=crop&w=900&q=80',
    duration: '5 Days / 4 Nights', durationDays: 5,
    rating: 4.8, reviews: 267,
    badge: null, types: ['Relaxation','Cultural'], scope: 'international',
  },
  {
    title:    'Victoria Falls & Chobe Safari',
    location: 'Zimbabwe / Botswana',
    desc:     'Stand at the edge of the world\'s largest waterfall, then boat-safari through Chobe\'s elephant-packed floodplains.',
    price:    3299, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1500534314209-a25ddb2bd429?auto=format&fit=crop&w=900&q=80',
    duration: '4 Days / 3 Nights', durationDays: 4,
    rating: 4.9, reviews: 144,
    badge: 'Epic', types: ['Wildlife','Adventure'], scope: 'international',
  },
  {
    title:    'Istanbul & Cappadocia Hot Air Balloons',
    location: 'Turkey',
    desc:     'Grand Bazaar, Hagia Sophia, Bosphorus cruise, then drift over fairy chimneys in a golden sunrise balloon.',
    price:    2399, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1541432901042-2d8bd64b4a9b?auto=format&fit=crop&w=900&q=80',
    duration: '6 Days / 5 Nights', durationDays: 6,
    rating: 4.8, reviews: 318,
    badge: 'Unique', types: ['Cultural','Adventure'], scope: 'international',
  },
  {
    title:    'Cairo Pyramids & Nile Cruise',
    location: 'Cairo, Egypt',
    desc:     'Giza Pyramids, the Sphinx, Egyptian Museum, then a traditional felucca down the timeless Nile to Luxor.',
    price:    1999, currency: 'USD',
    image:    'https://images.unsplash.com/photo-1539650116574-75c0c6d73f6e?auto=format&fit=crop&w=900&q=80',
    duration: '5 Days / 4 Nights', durationDays: 5,
    rating: 4.7, reviews: 281,
    badge: null, types: ['Cultural','Family'], scope: 'international',
  },
];

/* Combined catalog — used by unified filter */
const allDestinations = [...localTrips, ...internationalTrips];

const travelCategories = [
  { id: 'all', label: 'All' },
  { id: 'staycation', label: 'Staycation' },
  { id: 'vacation', label: 'Vacation' },
  { id: 'baycation', label: 'Baycation' },
  { id: 'safaris', label: 'Safaris' },
  { id: 'marine', label: 'Marine' },
  { id: 'city-tours', label: 'City Tours' },
];

const destinationCategories = {
  'Mount Kenya Trek': ['staycation'],
  'Maasai Mara Great Migration Safari': ['safaris'],
  'Diani Beach Escape': ['baycation'],
  'Amboseli Elephant Safari': ['safaris'],
  "Lake Naivasha & Hell's Gate Cycling Tour": ['staycation'],
  'Lamu Island Cultural Retreat': ['baycation', 'vacation'],
  'Samburu National Reserve Expedition': ['safaris'],
  'Watamu Marine Park & Reef Dive': ['baycation', 'marine'],
  'Tsavo East & West Wilderness Safari': ['safaris'],
  'Lake Nakuru Flamingo & Rhino Tour': ['safaris', 'staycation'],
  'Kisumu & Lake Victoria Getaway': ['staycation'],
  'Nanyuki & Ol Pejeta Conservancy': ['staycation', 'safaris'],
  'Paris Escape': ['vacation', 'city-tours'],
  'Santorini Sunset Retreat': ['vacation', 'baycation'],
  'Dubai Luxury & Desert Safari': ['vacation', 'city-tours', 'safaris'],
  'Bali Tropical Sanctuary': ['vacation', 'baycation'],
  'Maldives Overwater Villas': ['baycation', 'marine', 'vacation'],
  'Swiss Alps Scenic Express': ['vacation'],
  'Kyoto Cultural Discovery': ['vacation', 'city-tours'],
  'Cape Town Coastal Explorer': ['vacation', 'city-tours'],
  'Zanzibar Spice & Beach Getaway': ['baycation', 'marine', 'vacation'],
  'Victoria Falls & Chobe Safari': ['safaris', 'vacation'],
  'Istanbul & Cappadocia Hot Air Balloons': ['vacation', 'city-tours'],
  'Cairo Pyramids & Nile Cruise': ['vacation', 'city-tours', 'marine'],
};

function getDestinationCategories(trip) {
  return destinationCategories[trip.title] || [];
}

function getCategoryLabel(categoryId) {
  return travelCategories.find(category => category.id === categoryId)?.label || categoryId;
}


/* ============================================================
   RENDER — builds unified modern card HTML
   ============================================================ */
function renderTrips(trips, gridEl, noResultsEl) {
  if (!gridEl) return;
  gridEl.innerHTML = '';

  if (trips.length === 0) {
    if (noResultsEl) noResultsEl.style.display = 'grid';
    return;
  }
  if (noResultsEl) noResultsEl.style.display = 'none';

  trips.forEach(trip => {
    const isKes   = trip.currency === 'KES';
    const price   = isKes
      ? `KES ${Number(trip.price).toLocaleString()}`
      : `$${Number(trip.price).toLocaleString()}`;
    const stars   = renderStars(trip.rating || 4.5);
    const scopeBadgeClass = trip.scope === 'kenya' ? 'scope-badge--kenya' : 'scope-badge--intl';
    const scopeLabel      = trip.scope === 'kenya' ? 'Kenya' : 'International';
    const typeTags        = (trip.types || []).slice(0, 2)
      .map(t => `<span class="type-tag">${escHtml(t)}</span>`).join('');

    const card = document.createElement('article');
    card.className = 'trip-card';
    card.setAttribute('role', 'listitem');
    card.setAttribute('data-scope', trip.scope);
    card.setAttribute('data-types', getDestinationCategories(trip).join(','));

    card.innerHTML = `
      <div class="trip-card-img-wrap">
        <img src="${escHtml(trip.image)}"
             alt="${escHtml(trip.title)} — ${escHtml(trip.location)}"
             loading="lazy"
             onerror="this.onerror=null;this.src='${FALLBACK_IMG}';">
        <span class="scope-badge ${scopeBadgeClass}">${scopeLabel}</span>
        ${trip.badge ? `<span class="trip-card-badge">${escHtml(trip.badge)}</span>` : ''}
      </div>
      <div class="trip-card-content">
        <div class="trip-card-top-row">
          <span class="trip-card-location">
            <i class="fa-solid fa-location-dot" aria-hidden="true"></i>
            ${escHtml(trip.location)}
          </span>
          <span class="trip-card-duration">
            <i class="fa-regular fa-clock" aria-hidden="true"></i>
            ${escHtml(trip.duration)}
          </span>
        </div>
        <h3>${escHtml(trip.title)}</h3>
        <div class="trip-type-tags">${typeTags}</div>
        <p class="description">${escHtml(trip.desc)}</p>
        <div class="trip-card-stars" aria-label="${trip.rating} out of 5 stars">
          ${stars}
          <span class="rating-num">${trip.rating.toFixed(1)}</span>
          <span class="rating-reviews">(${trip.reviews || 0} reviews)</span>
        </div>
        <div class="trip-card-footer">
          <div class="trip-card-price-block">
            <span class="price-from">From</span>
            <span class="price">${price}</span>
            <span class="price-per">/ person</span>
          </div>
          <button class="btn btn-book" aria-label="Book ${escHtml(trip.title)}">
            <i class="fa-solid fa-calendar-check" aria-hidden="true"></i> Book Now
          </button>
        </div>
      </div>`;

    gridEl.appendChild(card);
    card.querySelector('.btn-book').addEventListener('click', () => {
      openBookingConfirmationModal(createBookingDataFromTrip(trip));
    });
  });
}

function renderStars(rating) {
  const full  = Math.floor(rating);
  const half  = rating % 1 >= 0.5;
  const empty = 5 - full - (half ? 1 : 0);
  let h = '';
  for (let i = 0; i < full;  i++) h += '<i class="fa-solid fa-star" aria-hidden="true"></i>';
  if (half)                        h += '<i class="fa-solid fa-star-half-stroke" aria-hidden="true"></i>';
  for (let i = 0; i < empty; i++) h += '<i class="fa-regular fa-star" aria-hidden="true"></i>';
  return h;
}

function escHtml(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}


/* ============================================================
   UNIFIED FILTER ENGINE
   ============================================================ */
function getFilterState() {
  const scope      = document.getElementById('scope-select')?.value ?? 'all';
  const types      = [...document.querySelectorAll('.filter-type:checked')].map(c => c.value.toLowerCase());
  const sortBy     = document.getElementById('sort-by')?.value ?? 'popularity';
  const maxPriceEl = document.getElementById('price-range');
  const maxPrice   = maxPriceEl ? Number(maxPriceEl.value) : Infinity;
  const minDays    = Number(document.getElementById('duration-min')?.value) || 0;
  const maxDays    = Number(document.getElementById('duration-max')?.value) || 999;
  return { scope, types, sortBy, maxPrice, minDays, maxDays };
}

function normalisePrice(trip) {
  /* Convert KES to USD at ~130 for unified range slider */
  return trip.currency === 'KES' ? trip.price / 130 : trip.price;
}

function applyFilters() {
  const { scope, types, sortBy, maxPrice, minDays, maxDays } = getFilterState();

  /* Choose source pool */
  let pool = scope === 'kenya'
    ? localTrips
    : scope === 'international'
      ? internationalTrips
      : allDestinations;

  /* Filter */
  let result = pool.filter(t => {
    if (types.length) {
      const tripTypes = getDestinationCategories(t);
      if (!types.some(ft => tripTypes.includes(ft))) return false;
    }
    if (normalisePrice(t) > maxPrice) return false;
    if (minDays && t.durationDays < minDays) return false;
    if (maxDays < 999 && t.durationDays > maxDays) return false;
    return true;
  });

  /* Sort */
  if (sortBy === 'price-asc')     result.sort((a,b) => a.price - b.price);
  if (sortBy === 'price-desc')    result.sort((a,b) => b.price - a.price);
  if (sortBy === 'duration-asc')  result.sort((a,b) => a.durationDays - b.durationDays);
  if (sortBy === 'rating-desc')   result.sort((a,b) => b.rating - a.rating);

  /* Render */
  const grid     = document.getElementById('unified-trip-grid');
  const noResult = document.getElementById('no-results-msg');
  currentFilteredTrips = result;
  renderTrips(result, grid, noResult);
  renderMobileDeck(result);

  /* Count label */
  const scopeLabel = scope === 'kenya' ? 'Kenya' : scope === 'international' ? 'International' : 'All';
  const countEl    = document.getElementById('results-count');
  if (countEl) countEl.textContent = `${result.length} destination${result.length !== 1 ? 's' : ''}`;
  const scopeEl = document.getElementById('results-scope');
  if (scopeEl) scopeEl.textContent = scopeLabel;

  /* Active filter chips */
  renderFilterChips({ scope, types, sortBy, maxPrice, minDays, maxDays });

  /* Active-filter badge count */
  const activeCount = types.length
    + (maxPrice < getMaxPriceLimit() ? 1 : 0)
    + (minDays ? 1 : 0)
    + (maxDays < 999 ? 1 : 0);
  const badge = document.getElementById('filter-badge');
  if (badge) {
    badge.textContent = activeCount || '';
    badge.classList.toggle('has-filters', activeCount > 0);
  }
}

function getMaxPriceLimit() {
  return Number(document.getElementById('price-range')?.max ?? 6000);
}

/* ── Active filter chips ── */
function renderFilterChips({ types, sortBy, maxPrice, minDays, maxDays }) {
  const container = document.getElementById('active-chips');
  if (!container) return;
  container.innerHTML = '';

  const addChip = (label, onRemove) => {
    const chip = document.createElement('span');
    chip.className = 'filter-chip';
    chip.innerHTML = `${escHtml(label)}<button aria-label="Remove filter ${escHtml(label)}" class="chip-remove">&times;</button>`;
    chip.querySelector('.chip-remove').addEventListener('click', onRemove);
    container.appendChild(chip);
  };

  types.forEach(t => {
    addChip(getCategoryLabel(t), () => {
      const cb = [...document.querySelectorAll('.filter-type')].find(c => c.value.toLowerCase() === t);
      if (cb) {
        cb.checked = false;
        const selected = [...document.querySelectorAll('.filter-type:checked')];
        activeDeckCategory = selected.length === 1 ? selected[0].value : 'all';
        document.querySelectorAll('.deck-category-pill').forEach(pill => {
          const active = selected.length ? selected.length === 1 && selected[0].value === pill.dataset.category : pill.dataset.category === 'all';
          pill.classList.toggle('is-active', active);
          pill.setAttribute('aria-pressed', String(active));
        });
        applyFilters();
      }
    });
  });

  if (maxPrice < getMaxPriceLimit()) {
    addChip(`≤ $${maxPrice.toLocaleString()}`, () => {
      const el = document.getElementById('price-range');
      if (el) { el.value = el.max; updatePriceDisplay(); applyFilters(); }
    });
  }
  if (minDays) {
    addChip(`Min ${minDays}d`, () => {
      const el = document.getElementById('duration-min'); if (el) el.value = ''; applyFilters();
    });
  }
  if (maxDays < 999) {
    addChip(`Max ${maxDays}d`, () => {
      const el = document.getElementById('duration-max'); if (el) el.value = ''; applyFilters();
    });
  }
}

/* ── Price display ── */
function updatePriceDisplay() {
  const el  = document.getElementById('price-range');
  const val = document.getElementById('price-range-value');
  if (el && val) val.textContent = `Up to $${Number(el.value).toLocaleString()} USD`;
}

/* ============================================================
   MOBILE DESTINATION DECK
   ============================================================ */
let activeDeckCategory = 'all';
const deckPositions = Object.create(null);
let initialDeckTrip = null;
let currentFilteredTrips = [];

function renderMobileDeck(trips) {
  const card = document.getElementById('mobile-trip-card');
  const progress = document.getElementById('booking-deck-progress');
  if (!card || !progress) return;

  const categoryKey = activeDeckCategory;
  if (initialDeckTrip && trips.includes(initialDeckTrip)) {
    deckPositions[categoryKey] = trips.indexOf(initialDeckTrip);
    initialDeckTrip = null;
  }
  const position = Math.min(deckPositions[categoryKey] || 0, Math.max(0, trips.length - 1));
  deckPositions[categoryKey] = position;

  if (!trips.length) {
    card.style.backgroundImage = 'linear-gradient(145deg,#071B33,#174F83)';
    card.innerHTML = '<div class="deck-card-copy"><h3>No trips found</h3><span class="deck-card-location">Adjust your filters to explore more destinations.</span></div>';
    progress.textContent = '0 / 0';
    return;
  }

  const trip = trips[position];
  const category = getDestinationCategories(trip)[0] || categoryKey;
  const categoryText = categoryKey === 'all' ? getCategoryLabel(category) : getCategoryLabel(categoryKey);
  const scopeText = trip.scope === 'kenya' ? 'Kenya' : 'International';
  const priceKes = trip.currency === 'KES' ? trip.price : Math.round(trip.price * 130);
  const duration = `${trip.durationDays} ${trip.durationDays === 1 ? 'Day' : 'Days'}`;
  const tripIndex = allDestinations.indexOf(trip);

  card.style.backgroundImage = `url("${trip.image}")`;
  card.innerHTML = `
    <div class="deck-card-top">
      <span class="deck-category-badge">${escHtml(categoryText)} • ${scopeText}</span>
    </div>
    <button class="deck-save-button" type="button" aria-label="Save ${escHtml(trip.title)}" aria-pressed="false">
      <i class="fa-regular fa-heart" aria-hidden="true"></i>
    </button>
    <div class="deck-card-copy">
      <span class="deck-card-scope">${escHtml(trip.location)}</span>
      <h3>${escHtml(trip.title)}</h3>
      <div class="deck-card-bottom">
        <div>
          <span class="deck-card-duration">${duration}</span>
          <span class="deck-card-price">Ksh ${priceKes.toLocaleString()}</span>
        </div>
        <button class="deck-book-button" type="button">Book Now <span aria-hidden="true">→</span></button>
      </div>
    </div>`;

  card.querySelector('.deck-save-button').addEventListener('click', event => {
    const button = event.currentTarget;
    const saved = button.classList.toggle('is-saved');
    button.setAttribute('aria-pressed', String(saved));
    button.setAttribute('aria-label', `${saved ? 'Remove' : 'Save'} ${trip.title}`);
    button.querySelector('i').className = saved ? 'fa-solid fa-heart' : 'fa-regular fa-heart';
  });
  card.querySelector('.deck-book-button').addEventListener('click', () => {
    openBookingConfirmationModal(createBookingDataFromTrip(trip));
  });
  card.dataset.tripIndex = String(tripIndex);
  progress.textContent = `${position + 1} / ${trips.length}`;
  progress.setAttribute('aria-label', `Destination ${position + 1} of ${trips.length}`);
}


/* ============================================================
   DOM READY
   ============================================================ */
document.addEventListener('DOMContentLoaded', () => {

  /* ── M-Pesa form ── */
  const mpesaForm = document.getElementById('mpesaPaymentForm');
  if (mpesaForm && typeof mpesaPaymentHandler !== 'undefined') {
    mpesaForm.addEventListener('submit', e => mpesaPaymentHandler.handlePaymentSubmit(e));
  }

  /* ── Hamburger ── */
  const hamburgerMenu = document.getElementById('hamburger-menu');
  const navbar        = document.getElementById('navbar');
  if (hamburgerMenu && navbar) {
    hamburgerMenu.addEventListener('click', () => {
      const open = navbar.classList.toggle('active');
      hamburgerMenu.classList.toggle('active', open);
      hamburgerMenu.setAttribute('aria-expanded', String(open));
    });
    navbar.querySelectorAll('.nav-link').forEach(link => {
      link.addEventListener('click', () => {
        hamburgerMenu.classList.remove('active');
        navbar.classList.remove('active');
        hamburgerMenu.setAttribute('aria-expanded', 'false');
      });
    });
  }

  /* ── Scroll-to-top ── */
  const sttBtn = document.getElementById('scrollToTopBtn');
  if (sttBtn) {
    window.addEventListener('scroll', () => {
      sttBtn.style.display = window.scrollY > 400 ? 'flex' : 'none';
    }, { passive: true });
    sttBtn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
  }

  /* ── Hide legacy booking prompt ── */
  const bpSection = document.querySelector('.booking-prompt');
  if (bpSection) {
    bpSection.style.display = 'none';
    bpSection.querySelectorAll('input,select,textarea,button').forEach(el => el.disabled = true);
  }

  /* ── Unified filter listeners ── */
  document.getElementById('scope-select')?.addEventListener('change', applyFilters);
  document.getElementById('sort-by')?.addEventListener('change', applyFilters);
  document.querySelectorAll('.filter-type').forEach(el => el.addEventListener('change', () => {
    const selected = [...document.querySelectorAll('.filter-type:checked')];
    activeDeckCategory = selected.length === 1 ? selected[0].value : 'all';
    updateBookingCategoryPills();
    applyFilters();
  }));
  document.getElementById('price-range')?.addEventListener('input', () => { updatePriceDisplay(); applyFilters(); });
  document.getElementById('duration-min')?.addEventListener('input', applyFilters);
  document.getElementById('duration-max')?.addEventListener('input', applyFilters);

  /* ── Clear all filters ── */
  document.getElementById('clear-all-filters')?.addEventListener('click', () => {
    document.querySelectorAll('.filter-type').forEach(c => c.checked = false);
    activeDeckCategory = 'all';
    updateBookingCategoryPills();
    const scopeAll = document.getElementById('scope-all');
    const scopeSelect = document.getElementById('scope-select');
    if (scopeAll) scopeAll.checked = true;
    if (scopeSelect) scopeSelect.value = 'all';
    const pr = document.getElementById('price-range');
    if (pr) { pr.value = pr.max; updatePriceDisplay(); }
    const dm  = document.getElementById('duration-min');  if (dm)  dm.value  = '';
    const dmax= document.getElementById('duration-max');  if (dmax) dmax.value = '';
    applyFilters();
  });

  /* ── Mobile filter drawer ── */
  const drawerToggle = document.getElementById('filter-drawer-toggle');
  const drawerBody   = document.getElementById('filter-drawer-body');
  const mobileFilterTrigger = document.getElementById('mobile-filter-trigger');
  const closeFilterSheet = document.getElementById('close-filter-sheet');
  const setFilterSheetOpen = open => {
    if (!drawerBody) return;
    drawerBody.classList.toggle('is-open', open);
    document.body.classList.toggle('filter-sheet-open', open);
    [drawerToggle, mobileFilterTrigger].filter(Boolean).forEach(button => {
      button.setAttribute('aria-expanded', String(open));
      button.classList.toggle('is-open', open);
    });
  };
  if (drawerToggle && drawerBody) {
    drawerToggle.addEventListener('click', () => {
      setFilterSheetOpen(!drawerBody.classList.contains('is-open'));
    });
  }
  mobileFilterTrigger?.addEventListener('click', () => setFilterSheetOpen(true));
  closeFilterSheet?.addEventListener('click', () => setFilterSheetOpen(false));
  document.addEventListener('click', event => {
    if (document.body.classList.contains('filter-sheet-open')
      && !drawerBody?.contains(event.target)
      && !mobileFilterTrigger?.contains(event.target)
      && !drawerToggle?.contains(event.target)) setFilterSheetOpen(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && document.body.classList.contains('filter-sheet-open')) setFilterSheetOpen(false);
  });

  /* ── Category pills and two-axis deck gestures ── */
  const bookingPills = [...document.querySelectorAll('.deck-category-pill')];
  const categoryChecks = [...document.querySelectorAll('.filter-type')];
  const deckCard = document.getElementById('mobile-trip-card');
  const gestureHint = document.getElementById('booking-gesture-hint');
  let pointerStart = null;

  function updateBookingCategoryPills() {
    const checked = [...document.querySelectorAll('.filter-type:checked')].map(input => input.value);
    bookingPills.forEach(pill => {
      const active = checked.length ? checked.length === 1 && checked[0] === pill.dataset.category : pill.dataset.category === 'all';
      pill.classList.toggle('is-active', active);
      pill.setAttribute('aria-pressed', String(active));
    });
  }

  function chooseBookingCategory(categoryId) {
    activeDeckCategory = categoryId;
    categoryChecks.forEach(input => { input.checked = input.value === categoryId; });
    if (categoryId === 'all') categoryChecks.forEach(input => { input.checked = false; });
    updateBookingCategoryPills();
    const pill = bookingPills.find(button => button.dataset.category === categoryId);
    pill?.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
    applyFilters();
  }

  bookingPills.forEach(pill => pill.addEventListener('click', () => chooseBookingCategory(pill.dataset.category)));

  function moveBookingDeck(axis, direction) {
    const deck = document.getElementById('mobile-trip-card');
    if (!deck) return;
    deck.classList.add('is-transitioning');
    if (axis === 'vertical') {
      const trips = currentFilteredTrips;
      if (trips.length > 1) {
        const current = deckPositions[activeDeckCategory] || 0;
        deckPositions[activeDeckCategory] = (current + direction + trips.length) % trips.length;
      }
      renderMobileDeck(currentFilteredTrips);
    } else {
      const currentIndex = travelCategories.findIndex(category => category.id === activeDeckCategory);
      const nextIndex = Math.max(0, Math.min(travelCategories.length - 1, currentIndex + direction));
      if (nextIndex !== currentIndex) chooseBookingCategory(travelCategories[nextIndex].id);
    }
    window.setTimeout(() => deck.classList.remove('is-transitioning'), 180);
    gestureHint?.classList.add('is-dismissed');
  }

  if (deckCard) {
    deckCard.addEventListener('pointerdown', event => {
      if (event.target.closest('button, a')) return;
      pointerStart = { x: event.clientX, y: event.clientY, id: event.pointerId };
      deckCard.setPointerCapture(event.pointerId);
    });
    deckCard.addEventListener('pointerup', event => {
      if (!pointerStart || pointerStart.id !== event.pointerId) return;
      const dx = event.clientX - pointerStart.x;
      const dy = event.clientY - pointerStart.y;
      pointerStart = null;
      if (Math.max(Math.abs(dx), Math.abs(dy)) < 42) return;
      if (Math.abs(dx) > Math.abs(dy)) moveBookingDeck('horizontal', dx < 0 ? 1 : -1);
      else moveBookingDeck('vertical', dy < 0 ? 1 : -1);
    });
    deckCard.addEventListener('pointercancel', () => { pointerStart = null; });
  }

  const requestedCategory = new URLSearchParams(window.location.search).get('category')?.toLowerCase().replace(/\s+/g, '-');
  const requestedDestination = new URLSearchParams(window.location.search).get('dest')?.toLowerCase();
  if (requestedCategory && travelCategories.some(category => category.id === requestedCategory)) {
    activeDeckCategory = requestedCategory;
    const categoryInput = categoryChecks.find(input => input.value === requestedCategory);
    if (categoryInput) categoryInput.checked = true;
  }
  if (requestedDestination) {
    initialDeckTrip = allDestinations.find(trip => {
      const slug = trip.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
      return slug.startsWith(requestedDestination);
    }) || null;
    if (initialDeckTrip && !requestedCategory) {
      activeDeckCategory = getDestinationCategories(initialDeckTrip)[0] || 'all';
      const categoryInput = categoryChecks.find(input => input.value === activeDeckCategory);
      if (categoryInput) categoryInput.checked = true;
    }
  }
  updateBookingCategoryPills();
  window.setTimeout(() => gestureHint?.classList.add('is-dismissed'), 6500);

  /* ── Payment method tabs ── */
  const paymentTabs   = document.querySelectorAll('.payment-method-tab');
  const paymentPanels = document.querySelectorAll('.payment-method-panel');

  function selectPaymentMethod(method) {
    paymentTabs.forEach(tab => {
      tab.classList.toggle('active', tab.dataset.method === method);
      tab.setAttribute('aria-selected', String(tab.dataset.method === method));
    });
    paymentPanels.forEach(p => p.classList.toggle('active', p.id === `${method}Panel`));
    if (typeof mpesaPaymentHandler !== 'undefined' && typeof mpesaPaymentHandler.setPaymentMethod === 'function') {
      mpesaPaymentHandler.setPaymentMethod(method);
    }
  }

  paymentTabs.forEach(tab => tab.addEventListener('click', () => selectPaymentMethod(tab.dataset.method)));
  window.selectPaymentMethod = selectPaymentMethod;
  selectPaymentMethod('mpesa');

  /* ── Confirmation modal ── */
  document.getElementById('bookingConfirmationModal')?.addEventListener('click', e => {
    if (e.target === document.getElementById('bookingConfirmationModal')) closeBookingConfirmationModal();
  });

  /* ── Traveller count ── */
  document.getElementById('confirmTravelersInput')?.addEventListener('input', e => applyTravelerCountChange(e.target.value));

  /* ── Receipt modal backdrop ── */
  document.getElementById('receiptModal')?.addEventListener('click', e => {
    if (e.target === document.getElementById('receiptModal')) closeReceiptModal();
  });

  /* ── Confirm booking button ── */
  document.getElementById('confirmBookingButton')?.addEventListener('click', () => {
    if (!pendingBookingData) return;
    closeBookingConfirmationModal();
    try {
      localStorage.setItem('pendingBookingData', JSON.stringify(pendingBookingData));
      window.location.href = 'payment.html';
    } catch {
      if (typeof mpesaPaymentHandler !== 'undefined') mpesaPaymentHandler.openPaymentModal(pendingBookingData);
    }
  });

  /* ── Footer year ── */
  const yrEl = document.getElementById('bk-footer-year');
  if (yrEl) yrEl.textContent = new Date().getFullYear();

  /* ── Initial render ── */
  updatePriceDisplay();
  applyFilters();
});


/* ============================================================
   BOOKING MODAL LOGIC (global)
   ============================================================ */
let pendingBookingData = null;

function createBookingDataFromTrip(trip) {
  return {
    bookingId:         `booking_${Date.now()}`,
    destinationName:   trip.title,
    basePrice:         trip.price,
    totalPrice:        trip.price,
    currency:          trip.currency || 'KES',
    numberOfTravelers: 1,
    startDate:         new Date().toLocaleDateString(),
    endDate:           new Date(Date.now() + 3*24*60*60*1000).toLocaleDateString(),
  };
}

function updateBookingTotal(bd) {
  bd.numberOfTravelers = Math.max(1, Number(bd.numberOfTravelers) || 1);
  bd.totalPrice        = bd.basePrice * bd.numberOfTravelers;
}

function openBookingConfirmationModal(bookingData) {
  pendingBookingData = bookingData;
  updateBookingTotal(pendingBookingData);
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  set('confirmDestination', bookingData.destinationName);
  set('confirmDates',       `${bookingData.startDate} – ${bookingData.endDate}`);
  set('confirmAmount',      formatCurrency(bookingData.totalPrice, bookingData.currency));
  set('confirmPerPerson',   formatCurrency(bookingData.basePrice,  bookingData.currency));
  const inp = document.getElementById('confirmTravelersInput');
  if (inp) inp.value = bookingData.numberOfTravelers;
  const modal = document.getElementById('bookingConfirmationModal');
  if (modal) modal.style.display = 'flex';
}

function closeBookingConfirmationModal() {
  const modal = document.getElementById('bookingConfirmationModal');
  if (modal) modal.style.display = 'none';
}

function applyTravelerCountChange(value) {
  if (!pendingBookingData) return;
  pendingBookingData.numberOfTravelers = Math.max(1, Number(value) || 1);
  updateBookingTotal(pendingBookingData);
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  set('confirmAmount',    formatCurrency(pendingBookingData.totalPrice, pendingBookingData.currency));
  set('confirmPerPerson', formatCurrency(pendingBookingData.basePrice,  pendingBookingData.currency));
  const inp = document.getElementById('confirmTravelersInput');
  if (inp) inp.value = pendingBookingData.numberOfTravelers;
}

function openReceiptModal(data) {
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  set('receiptBookingId',     data.bookingId);
  set('receiptDestination',   data.destinationName);
  set('receiptAmount',        formatCurrency(data.totalPrice, data.currency));
  set('receiptDates',         `${data.startDate} – ${data.endDate}`);
  set('receiptTransactionId', data.transactionId || 'N/A');
  const modal = document.getElementById('receiptModal');
  if (modal) modal.style.display = 'flex';
}

function closeReceiptModal() {
  const modal = document.getElementById('receiptModal');
  if (modal) modal.style.display = 'none';
  pendingBookingData = null;
}

function formatCurrency(amount, currency) {
  if (!currency || currency.toUpperCase() === 'KES') return `KES ${Number(amount).toLocaleString()}`;
  return `$${Number(amount).toLocaleString()}`;
}

/* Global exports */
window.closeBookingConfirmationModal = closeBookingConfirmationModal;
window.closeReceiptModal             = closeReceiptModal;
window.showBookingForm               = () => document.getElementById('destinations-section')?.scrollIntoView({ behavior: 'smooth' });
window.onMpesaPaymentSuccess = function(result) {
  if (typeof mpesaPaymentHandler !== 'undefined') mpesaPaymentHandler.closePaymentModal();
  if (!pendingBookingData) return;
  openReceiptModal({ ...pendingBookingData, transactionId: result.transactionId || 'N/A' });
};

/* Legacy compat */
const internationalTripsLegacy = internationalTrips;
const localTripsLegacy         = localTrips;
window.renderTrips             = renderTrips;
