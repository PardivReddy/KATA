import { requestJson } from './client.js'

function authHeaders(token) {
  return { Authorization: `Bearer ${token}` }
}

export function listAdminEvents(token) {
  return requestJson('/api/events', { headers: authHeaders(token) })
}

export function createAdminEvent(token, event) {
  return requestJson('/api/events', {
    method: 'POST',
    headers: authHeaders(token),
    body: JSON.stringify(event),
  })
}

export function updateAdminEvent(token, eventId, event) {
  return requestJson(`/api/events/${eventId}`, {
    method: 'PUT',
    headers: authHeaders(token),
    body: JSON.stringify(event),
  })
}

export function deleteAdminEvent(token, eventId) {
  return requestJson(`/api/events/${eventId}`, {
    method: 'DELETE',
    headers: authHeaders(token),
  })
}

export function addAdminEventSeats(token, eventId, seats) {
  return requestJson(`/api/events/${eventId}/add-seats`, {
    method: 'POST',
    headers: authHeaders(token),
    body: JSON.stringify({ seats }),
  })
}
