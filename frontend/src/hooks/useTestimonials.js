import { useQuery } from '@tanstack/react-query'
import { api } from '../services/api'

export function useTestimonials() {
  const query = useQuery({
    queryKey: ['published-testimonials'],
    queryFn: api.testimonials,
  })

  return {
    testimonials: query.data ?? [],
    loading: query.isPending,
    error: query.error?.message ?? '',
    reload: () => query.refetch(),
  }
}
