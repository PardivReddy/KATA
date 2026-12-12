import { useEffect, useState } from 'react'
import {
  addAdminEventSeats,
  createAdminEvent,
  deleteAdminEvent,
  listAdminEvents,
  updateAdminEvent,
} from '../api/adminEvents.js'
import AdminEventForm from './AdminEventForm.jsx'
import AdminEventRow from './AdminEventRow.jsx'

export default function AdminEventsPage({ token }) {
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [editingEvent, setEditingEvent] = useState(null)
  const [pageError, setPageError] = useState('')
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let isCurrent = true
    listAdminEvents(token)
      .then((results) => {
        if (isCurrent) setEvents(results)
      })
      .catch((error) => {
        if (isCurrent) setPageError(error.message)
      })
      .finally(() => {
        if (isCurrent) setLoading(false)
      })

    return () => {
      isCurrent = false
    }
  }, [reloadKey, token])

  async function saveEvent(eventData) {
    setBusy(true)
    setFormError('')
    setPageError('')
    setNotice('')
    try {
      if (editingEvent) {
        await updateAdminEvent(token, editingEvent.id, eventData)
        setNotice('Event details updated.')
      } else {
        await createAdminEvent(token, eventData)
        setNotice('Event published.')
      }
      setEditingEvent(null)
      setReloadKey((current) => current + 1)
    } catch (error) {
      setFormError(error.message)
    } finally {
      setBusy(false)
    }
  }

  async function removeEvent(event) {
    if (!window.confirm(`Delete “${event.name}”?`)) return
    setBusy(true)
    setPageError('')
    setNotice('')
    try {
      await deleteAdminEvent(token, event.id)
      if (editingEvent?.id === event.id) setEditingEvent(null)
      setNotice(`${event.name} was deleted.`)
      setReloadKey((current) => current + 1)
    } catch (error) {
      setPageError(error.message)
    } finally {
      setBusy(false)
    }
  }

  async function addSeats(eventId, seats) {
    setBusy(true)
    setPageError('')
    setNotice('')
    try {
      await addAdminEventSeats(token, eventId, seats)
      setNotice('Available seats updated.')
      setReloadKey((current) => current + 1)
      return true
    } catch (error) {
      setPageError(error.message)
      return false
    } finally {
      setBusy(false)
    }
  }

  function beginEditing(event) {
    setEditingEvent(event)
    setFormError('')
    document.getElementById('admin-event-form')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <main className="admin-page">
      <section className="admin-page-heading">
        <div>
          <p className="eyebrow">TICKETTA ORGANIZER STUDIO</p>
          <h1>Manage events</h1>
          <p>Create listings, adjust event details, and keep seat inventory up to date.</p>
        </div>
        <div className="admin-page-count"><strong>{events.length}</strong><span>upcoming<br />events</span></div>
      </section>

      {notice && <p className="success-banner" role="status">{notice}</p>}
      {pageError && <p className="error-banner" role="alert">{pageError}</p>}

      <div className="admin-workspace">
        <AdminEventForm
          busy={busy}
          error={formError}
          event={editingEvent}
          key={editingEvent?.id || 'create'}
          onCancel={() => {
            setEditingEvent(null)
            setFormError('')
          }}
          onSubmit={saveEvent}
        />

        <section className="admin-event-panel" aria-labelledby="admin-event-list-title">
          <div className="admin-list-heading">
            <div>
              <p className="eyebrow">YOUR CURRENT LINEUP</p>
              <h2 id="admin-event-list-title">Upcoming events</h2>
            </div>
            <span>{events.length} total</span>
          </div>
          {loading ? (
            <div className="empty-state"><span className="loading-petal">✳</span><p>Loading events…</p></div>
          ) : events.length ? (
            <div className="admin-event-list">
              {events.map((event) => (
                <AdminEventRow
                  busy={busy}
                  event={event}
                  key={event.id}
                  onAddSeats={addSeats}
                  onDelete={removeEvent}
                  onEdit={beginEditing}
                />
              ))}
            </div>
          ) : (
            <div className="admin-empty-state">
              <span aria-hidden="true">✳</span>
              <h3>No upcoming events yet</h3>
              <p>Publish an event with the form to start building your lineup.</p>
            </div>
          )}
        </section>
      </div>
    </main>
  )
}
