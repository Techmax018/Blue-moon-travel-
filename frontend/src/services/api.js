import { getAccessToken, persistAuthSession } from '../lib/supabase'

const API_BASE_URL = (
  import.meta.env.VITE_API_URL || 'https://blue-moon-travel-1.onrender.com'
).replace(/\/+$/, '')
const REQUEST_TIMEOUT_MS = 15000

async function request(path, options = {}, timeoutMs = REQUEST_TIMEOUT_MS) {
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs)

  try {
    const token = await getAccessToken()
    const response = await fetch(`${API_BASE_URL}/api${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
    })
    const result = await response.json().catch(() => null)

    if (!response.ok) {
      throw new Error(
      result?.detail || result?.message || result?.error || `Request failed (${response.status})`,
      )
    }
    return result
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new Error('The request timed out. Check your connection and try again.')
    }
    if (error instanceof TypeError) {
      throw new Error('Unable to reach the travel service. Please try again later.')
    }
    throw error
  } finally {
    window.clearTimeout(timeout)
  }
}

export const api = {
  destinations: async () => {
    const result = await request('/v1/destinations')
    if (!Array.isArray(result?.data)) {
      throw new Error('The travel catalogue returned an invalid response.')
    }
    return result.data
  },
  destination: async (id) => {
    const result = await request(`/v1/destinations/${encodeURIComponent(id)}`)
    return result?.data
  },
  packages: async () => {
    const result = await request('/v1/packages', {}, 10000)
    if (!Array.isArray(result?.data)) {
      throw new Error('The travel packages returned an invalid response.')
    }
    return result.data
  },
  package: async (id) => {
    const result = await request(`/v1/packages/${encodeURIComponent(id)}`)
    return result?.data
  },
  testimonials: async () => {
    const result = await request('/v1/testimonials')
    if (!Array.isArray(result?.data)) {
      throw new Error('The testimonials returned an invalid response.')
    }
    return result.data
  },
  createContactMessage: async (details) => {
    const result = await request('/v1/contact', {
      method: 'POST',
      body: JSON.stringify(details),
    })
    return result?.data
  },
  register: async (details) => request('/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify(details),
  }),
  login: async (details) => request('/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify(details),
  }),
  persistAuthSession,
  me: async () => {
    const result = await request('/v1/auth/me')
    return result?.data
  },
  createBooking: async (details, idempotencyKey) => {
    const result = await request('/v1/bookings', {
      method: 'POST',
      body: JSON.stringify(details),
      headers: { 'Idempotency-Key': idempotencyKey },
    })
    return result?.data
  },
  booking: async (id) => {
    const result = await request(`/v1/bookings/${encodeURIComponent(id)}`)
    return result?.data
  },
  initiatePayment: async (details) => {
    const { idempotencyKey, ...payload } = details
    const result = await request('/v1/payments/initiate', {
      method: 'POST',
      body: JSON.stringify(payload),
      headers: { 'Idempotency-Key': idempotencyKey },
    })
    return result?.data
  },
  paymentForBooking: async (bookingId) => {
    const result = await request(`/v1/payments/booking/${encodeURIComponent(bookingId)}`)
    return result?.data
  },
}

export function formatMoney(amount, currency = 'KES') {
  if (!Number.isFinite(Number(amount))) return 'Price on request'
  return new Intl.NumberFormat(currency === 'USD' ? 'en-US' : 'en-KE', {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
  }).format(Number(amount))
}
