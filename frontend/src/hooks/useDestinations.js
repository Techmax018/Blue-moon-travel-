import { useQuery } from '@tanstack/react-query'
import { normalizeDestination } from '../data/inspiration'
import { api } from '../services/api'

async function fetchDestinations() {
  const records = await api.destinations()
  return records
    .map(normalizeDestination)
    .filter((destination) => destination.available && destination.id)
}

export function useDestinations() {
  const query = useQuery({
    queryKey: ['published-destinations'],
    queryFn: fetchDestinations,
  })

  return {
    destinations: query.data ?? [],
    loading: query.isPending,
    source: query.isSuccess ? 'api' : 'unavailable',
    error: query.error?.message ?? '',
    reload: () => query.refetch(),
  }
}
