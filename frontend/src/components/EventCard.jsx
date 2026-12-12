import { useState } from 'react'
import BookingFlow from './BookingFlow.jsx'
import { eventDate, money } from '../utils/formatters.js'

export default function EventCard({ event, token, currentTime, onBooked }) {
  const [isBooking, setIsBooking] = useState(false)
  const isSoldOut = event.seats_available < 1
  const isStarted = Date.parse(event.date_time) <= currentTime
  const categoryClass = event.category.toLowerCase().replace(/[^a-z0-9-]/g, '-')

  return (
    <article className="event-card">
      <div className={`event-art art-${categoryClass}`}>
        <span className="event-art-category">{event.category}</span>
        <div className="event-art-ring" aria-hidden="true" />
        <div className="event-date-stamp">
          <strong>{eventDate(event.date_time, { day: '2-digit' })}</strong>
          <span>{eventDate(event.date_time, { month: 'short' }).toUpperCase()}</span>
        </div>
        <span className="event-art-spark" aria-hidden="true">✳</span>
      </div>
      <div className="event-card-body">
        <div className="event-title-row">
          <div>
            <p className="event-code">{event.event_code}</p>
            <h3>{event.name}</h3>
          </div>
          <div className="event-price">
            <strong>{money(event.ticket_price)}</strong>
            <span>per ticket</span>
          </div>
        </div>
        <div className="event-meta">
          <span><span aria-hidden="true">⌖</span> {event.venue}</span>
          <span><span aria-hidden="true">◷</span> {eventDate(event.date_time, { hour: 'numeric', minute: '2-digit' })}</span>
        </div>
        <div className="event-card-footer">
          <span className={isSoldOut ? 'seat-status sold-out' : 'seat-status'}>
            {isSoldOut ? 'Sold out' : `${event.seats_available} seats left`}
          </span>
          <button
            className="book-button"
            disabled={isSoldOut || isStarted}
            onClick={() => setIsBooking(true)}
            type="button"
          >
            {isStarted ? 'Started' : isSoldOut ? 'Sold out' : 'Book'}
            {!isStarted && !isSoldOut && <span aria-hidden="true">↗</span>}
          </button>
        </div>
        {isBooking && (
          <BookingFlow
            event={event}
            onBooked={onBooked}
            onClose={() => setIsBooking(false)}
            token={token}
          />
        )}
      </div>
    </article>
  )
}
