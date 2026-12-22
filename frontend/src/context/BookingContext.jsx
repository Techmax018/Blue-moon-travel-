import { createContext, useCallback, useContext, useMemo, useState } from 'react'

const BookingContext = createContext(null)
const DESTINATION_KEY = 'bluemoon.destinationId'

export function BookingProvider({ children }) {
  const [selectedDestinationId, setSelectedDestinationId] = useState(
    () => sessionStorage.getItem(DESTINATION_KEY),
  )
  const selectDestination = useCallback((id) => {
    setSelectedDestinationId(id)
    if (id) sessionStorage.setItem(DESTINATION_KEY, id)
    else sessionStorage.removeItem(DESTINATION_KEY)
  }, [])

  const value = useMemo(
    () => ({ selectedDestinationId, selectDestination }),
    [selectedDestinationId, selectDestination],
  )

  return <BookingContext.Provider value={value}>{children}</BookingContext.Provider>
}

export function useBookingContext() {
  const context = useContext(BookingContext)
  if (!context) throw new Error('useBookingContext must be used inside BookingProvider')
  return context
}
