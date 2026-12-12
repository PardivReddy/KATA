import { useState } from 'react'

function localDateTime(value) {
  if (!value) return ''
  const date = new Date(value)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
    .toISOString()
    .slice(0, 16)
}

function initialForm(event) {
  return {
    event_code: event?.event_code || '',
    name: event?.name || '',
    venue: event?.venue || '',
    category: event?.category || 'concert',
    date_time: localDateTime(event?.date_time),
    ticket_price: event?.ticket_price ?? '',
    seats_available: event?.seats_available ?? 0,
  }
}

export default function AdminEventForm({ event, busy, error, onCancel, onSubmit }) {
  const [form, setForm] = useState(() => initialForm(event))

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  function submitForm(submitEvent) {
    submitEvent.preventDefault()
    onSubmit({
      ...form,
      date_time: new Date(form.date_time).toISOString(),
      ticket_price: Number(form.ticket_price),
      seats_available: Number(form.seats_available),
    })
  }

  return (
    <form className="admin-event-form" id="admin-event-form" onSubmit={submitForm}>
      <div className="admin-form-heading">
        <div>
          <p className="eyebrow">{event ? 'EVENT DETAILS' : 'PUBLISH AN EVENT'}</p>
          <h2>{event ? 'Edit event' : 'Create event'}</h2>
        </div>
        {event && <button className="text-button" onClick={onCancel} type="button">Cancel edit</button>}
      </div>

      <div className="admin-form-fields">
        <label className="admin-form-field">
          <span>Event code</span>
          <input maxLength="50" onChange={(change) => updateField('event_code', change.target.value)} required value={form.event_code} />
        </label>
        <label className="admin-form-field">
          <span>Event name</span>
          <input maxLength="255" onChange={(change) => updateField('name', change.target.value)} required value={form.name} />
        </label>
        <label className="admin-form-field">
          <span>Venue</span>
          <input maxLength="255" onChange={(change) => updateField('venue', change.target.value)} required value={form.venue} />
        </label>
        <label className="admin-form-field">
          <span>Category</span>
          <select onChange={(change) => updateField('category', change.target.value)} value={form.category}>
            <option value="concert">Concert</option>
            <option value="conference">Conference</option>
            <option value="sports">Sports</option>
            <option value="theatre">Theatre</option>
          </select>
        </label>
        <label className="admin-form-field">
          <span>Date and time</span>
          <input onChange={(change) => updateField('date_time', change.target.value)} required type="datetime-local" value={form.date_time} />
        </label>
        <div className="admin-form-row">
          <label className="admin-form-field">
            <span>Ticket price (₹)</span>
            <input min="0" onChange={(change) => updateField('ticket_price', change.target.value)} required step="0.01" type="number" value={form.ticket_price} />
          </label>
          <label className="admin-form-field">
            <span>Available seats</span>
            <input min="0" onChange={(change) => updateField('seats_available', change.target.value)} required step="1" type="number" value={form.seats_available} />
          </label>
        </div>
      </div>

      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="primary-button admin-save-button" disabled={busy} type="submit">
        {busy ? 'Saving…' : event ? 'Save event changes' : 'Publish event'}
      </button>
    </form>
  )
}
