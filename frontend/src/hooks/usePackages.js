import { useQuery } from '@tanstack/react-query'
import { normalizeDestination } from '../data/inspiration'
import { api } from '../services/api'

export function usePackages() {
  const query = useQuery({
    queryKey: ['published-packages'],
    queryFn: async () => (await api.packages())
      .map(normalizeDestination)
      .filter((item) => item.available && item.id),
  })

  return {
    packages: query.data ?? [],
    loading: query.isPending,
    source: query.isSuccess ? 'api' : 'unavailable',
    error: query.error?.message ?? '',
    reload: () => query.refetch(),
  }
}
