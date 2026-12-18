import { apiClient } from './client';

function idempotencyStorageKey(destinationId) {
  return `pendingBookingIdempotency:${destinationId}`;
}

export function getBookingIdempotencyKey(destinationId) {
  const storageKey = idempotencyStorageKey(destinationId);
  try {
    let key = sessionStorage.getItem(storageKey);
    if (!key) {
      key = crypto.randomUUID();
      sessionStorage.setItem(storageKey, key);
    }
    return key;
  } catch (error) {
    throw new Error('Unable to prepare a secure booking request in this browser session.', { cause: error });
  }
}

export function clearBookingIdempotencyKey(destinationId) {
  try {
    sessionStorage.removeItem(idempotencyStorageKey(destinationId));
  } catch (error) {
    throw new Error('The booking was created, but its retry key could not be cleared.', { cause: error });
  }
}

function dateOnly(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export async function createBooking(destination, accessToken, idempotencyKey) {
  const start = new Date();
  start.setHours(0, 0, 0, 0);
  const end = new Date(start);
  end.setDate(end.getDate() + destination.durationDays);
  const response = await apiClient.post('/api/v1/bookings', {
    destinationId: destination.id,
    startDate: dateOnly(start),
    endDate: dateOnly(end),
    numberOfTravelers: 1,
    idempotencyKey
  }, {
    headers: { Authorization: `Bearer ${accessToken}` }
  });
  return response.data.data;
}
