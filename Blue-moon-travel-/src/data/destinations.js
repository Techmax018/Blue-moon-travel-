import destinations from '../../data/destinations.json';

export const fallbackImage = '/images/background.jpg';

export const categories = [
  { id: 'all', label: 'All', description: 'A curated mix of extraordinary escapes' },
  { id: 'staycation', label: 'Staycation', description: 'Serene escapes close to home' },
  { id: 'vacation', label: 'Vacation', description: 'Classic getaways and luxury retreats' },
  { id: 'baycation', label: 'Baycation', description: 'Coastal and island living' },
  { id: 'safaris', label: 'Safaris', description: 'Wildlife expeditions and big-five adventures' },
  { id: 'marine', label: 'Marine', description: 'Ocean excursions, reefs and cruises' },
  { id: 'city-tours', label: 'City Tours', description: 'Culture, iconic skylines and urban escapes' }
];

export { destinations };

export const getDestinationById = (id) =>
  destinations.find((destination) => destination.id === id);
