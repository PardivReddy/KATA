import { requestJson } from './client.js'

export function createEventBooking(eventId, token, tickets) {
  return requestJson(`/api/events/${eventId}/book`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify({ tickets }),
  })
}
