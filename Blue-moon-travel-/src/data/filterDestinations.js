export function filterDestinations(destinations, filters = {}) {
  const query = filters.query?.trim().toLowerCase();
  const minPrice = filters.minPrice === '' || filters.minPrice == null ? null : Number(filters.minPrice);
  const maxPrice = filters.maxPrice === '' || filters.maxPrice == null ? null : Number(filters.maxPrice);
  const minDays = filters.minDays === '' || filters.minDays == null ? null : Number(filters.minDays);
  const maxDays = filters.maxDays === '' || filters.maxDays == null ? null : Number(filters.maxDays);

  const filtered = destinations.filter((destination) => {
    const comparablePrice = destination.price * (destination.currency === 'USD' ? 130 : 1);
    if (filters.category && filters.category !== 'all' && !destination.categories.includes(filters.category)) return false;
    if (filters.scope && filters.scope !== 'all' && destination.scope.toLowerCase() !== filters.scope.toLowerCase()) return false;
    if (minPrice !== null && comparablePrice < minPrice) return false;
    if (maxPrice !== null && comparablePrice > maxPrice) return false;
    if (minDays !== null && destination.durationDays < minDays) return false;
    if (maxDays !== null && destination.durationDays > maxDays) return false;
    if (query && !`${destination.title} ${destination.location} ${destination.description}`.toLowerCase().includes(query)) return false;
    return true;
  });

  if (filters.sort === 'price-low') {
    return filtered.sort((a, b) => a.price * (a.currency === 'USD' ? 130 : 1) - b.price * (b.currency === 'USD' ? 130 : 1));
  }
  if (filters.sort === 'price-high') {
    return filtered.sort((a, b) => b.price * (b.currency === 'USD' ? 130 : 1) - a.price * (a.currency === 'USD' ? 130 : 1));
  }
  if (filters.sort === 'duration') {
    return filtered.sort((a, b) => a.durationDays - b.durationDays);
  }
  if (filters.sort === 'rating') {
    return filtered.sort((a, b) => b.rating - a.rating);
  }
  return filtered;
}
