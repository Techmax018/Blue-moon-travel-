import { useQuery } from '@tanstack/react-query'
import { LOCAL_DESTINATIONS } from '../data/destinations'
import { api } from '../services/api'

function mergeLivePackages(records) {
  const livePackages = new Map(
    records
      .filter((record) => record?.slug && record.is_sample !== true)
      .map((record) => [record.slug, record]),
  )

  return LOCAL_DESTINATIONS.map((destination) => {
    const live = livePackages.get(destination.slug)
    if (!live) return destination

    return {
      ...destination,
      id: live.id,
      destination_id: live.destination_id,
      price: Number(live.price),
      currency: live.currency || destination.currency,
      duration: Number(live.duration) || destination.duration,
      nights: Number(live.nights) || destination.nights,
      is_featured: live.is_featured === true || destination.is_featured,
    }
  })
}

export function usePackages() {
  const query = useQuery({
    queryKey: ['published-packages'],
    queryFn: async () => {
      const records = await api.packages()
      const packages = mergeLivePackages(records)
      if (!records.length) throw new Error('The published travel catalogue is empty.')
      return packages
    },
    retry: false,
  })

  const packages = query.data ?? LOCAL_DESTINATIONS
  const hasCompleteLiveCatalog = query.isSuccess && packages.every((item) => (
    LOCAL_DESTINATIONS.some((local) => local.slug === item.slug)
      && !LOCAL_DESTINATIONS.some((local) => local.slug === item.slug && item.id === local.id)
  ))

  return {
    packages,
    loading: query.isPending,
    source: hasCompleteLiveCatalog ? 'api' : 'fallback',
    usingFallback: !hasCompleteLiveCatalog,
    error: '',
    retrying: query.isFetching,
    reload: () => query.refetch(),
  }
}
