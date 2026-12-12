import { useState } from 'react'
import { eventDate, money } from '../utils/formatters.js'

export default function AdminEventRow({ event, busy, onAddSeats, onDelete, onEdit }) {
  const [seatCount, setSeatCount] = useState('')

  async function submitSeatAddition(submitEvent) {
    submitEvent.preventDefault()
    const added = await onAddSeats(event.id, Number(seatCount))
    if (added) setSeatCount('')
  }

  return (
    <article className="admin-event-row">
      <div className={`admin-event-category category-${event.category.toLowerCase()}`} aria-hidden="true">
        {event.category.slice(0, 1).toUpperCase()}
      </div>
      <div className="admin-event-content">
        <div className="admin-event-title-row">
          <div>
            <p className="event-code">{event.event_code} <span>{event.category}</span></p>
            <h3>{event.name}</h3>
            <p className="admin-event-venue">{event.venue}</p>
          </div>
          <div className="admin-event-price">
            <strong>{money(event.ticket_price)}</strong>
            <span>per ticket</span>
          </div>
        </div>
        <div className="admin-event-meta">
          <span>{eventDate(event.date_time, { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' })}</span>
          <span>{event.seats_available} seats available</span>
        </div>
        <div className="admin-event-actions">
          <form className="admin-add-seats" onSubmit={submitSeatAddition}>
            <label className="sr-only" htmlFor={`add-seats-${event.id}`}>Seats to add to {event.name}</label>
            <input
              id={`add-seats-${event.id}`}
              min="1"
              onChange={(change) => setSeatCount(change.target.value)}
              placeholder="Seats"
              required
              step="1"
              type="number"
              value={seatCount}
            />
            <button className="secondary-admin-button" disabled={busy} type="submit">Add seats</button>
          </form>
          <div className="admin-event-buttons">
            <button className="secondary-admin-button" disabled={busy} onClick={() => onEdit(event)} type="button">Edit</button>
            <button className="danger-admin-button" disabled={busy} onClick={() => onDelete(event)} type="button">Delete</button>
          </div>
        </div>
      </div>
    </article>
  )
}
