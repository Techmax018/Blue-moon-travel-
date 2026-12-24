const imageBase = '/assets/images/'

const inspiration = [
  ['Mount Kenya', 'Mt+Kenya.jpg', 'Adventure', 'Kenya'],
  ['Maasai Mara', 'Maasai+Mara.jpg', 'Wildlife', 'Kenya'],
  ['Amboseli', 'Amboseli.jpg', 'Wildlife', 'Kenya'],
  ['Lake Nakuru', 'Lake+Nakuru.jpg', 'Wildlife', 'Kenya'],
  ['Nairobi', 'Nairobi+City.jpg', 'City', 'Kenya'],
  ['Diani Beach', 'Diani+Beach.jpg', 'Beaches', 'Kenya'],
  ['Mountain Trails', 'Mountain+Trek.jpg', 'Adventure', 'Kenya'],
  ['Adventure Trails', 'Adventure Trails.jpg', 'Adventure', 'Kenya'],
  ['Paris', 'Paris+Trip.jpg', 'International', 'France'],
  ['Rome', 'Historical+Rome.jpg', 'International', 'Italy'],
  ['The Great Wall', "China's Great Wall.jpg", 'International', 'China'],
  ['Cultural Heritage', 'Cultural Heritage.jpg', 'Culture', 'International'],
  ['Historic Landmarks', 'Historical Landmarks.jpg', 'Culture', 'International'],
  ['Serene Beaches', 'Serene Beaches.jpg', 'Beaches', 'International'],
  ['Beach Escapes', 'Beach+Relaxation.jpg', 'Beaches', 'International'],
  ['Cruise Journeys', 'Luxury+Cruise.jpg', 'Luxury', 'International'],
  ['Vibrant Cities', 'Vibrant Cities.jpg', 'City', 'International'],
  ['Safari in Kenya', 'Kenya+Safari+Intl.jpg', 'Wildlife', 'Kenya'],
  ['Mountain Landscapes', 'Majestic Mountains.jpg', 'Adventure', 'International'],
]

export const inspirationDestinations = inspiration.map(
  ([name, image, category, region], index) => ({
    id: `inspiration-${index + 1}`,
    name,
    image: `${imageBase}${encodeURIComponent(image).replaceAll('%2B', '+')}`,
    category,
    region,
    available: false,
    isInspiration: true,
  }),
)

export const categories = [
  'All',
  'Beaches',
  'Wildlife',
  'Adventure',
  'Culture',
  'City',
  'Luxury',
  'International',
  'Kenya',
]

export function normalizeDestination(record) {
  const rawImage = record.image || record.image_url || record.hero_image_url || record.featured_image_url || record.featuredImage || ''
  const parsedPrice = record.price == null || record.price === '' ? null : Number(record.price)
  const image = rawImage.startsWith('http')
    ? rawImage
    : rawImage.startsWith('/')
      ? rawImage
      : `${imageBase}${encodeURIComponent(rawImage).replaceAll('%2B', '+')}`
  return {
    ...record,
    id: record.id || record._id,
    name: record.name || 'Destination',
    image: image || `${imageBase}background.jpg`,
    region: [
      record.city || record.destination?.city,
      record.country || record.destination?.country,
    ].filter(Boolean).join(', '),
    category: record.category || record.type || record.destination?.category || 'Destination',
    duration: Number(record.duration) || null,
    price: Number.isFinite(parsedPrice) ? parsedPrice : null,
    currency: typeof record.currency === 'string' ? record.currency : null,
    available: record.is_available !== false && record.isAvailable !== false,
    isSample: record.is_sample === true || record.isSample === true,
    isInspiration: false,
  }
}
