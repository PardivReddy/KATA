import { useEffect, useRef, useState } from 'react'
import { createEventBooking } from '../api/bookings.js'
import { eventDate, money } from '../utils/formatters.js'
import TicketQuantitySelector from './TicketQuantitySelector.jsx'

export default function BookingFlow({ event, token, onBooked, onClose }) {
  const [step, setStep] = useState('quantity')
  const [quantity, setQuantity] = useState(1)
  const [booking, setBooking] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const dialogRef = useRef(null)
  const categoryClass = event.category.toLowerCase().replace(/[^a-z0-9-]/g, '-')
  const total = Number(event.ticket_price) * quantity

  useEffect(() => {
    if (dialogRef.current && !dialogRef.current.open) {
      dialogRef.current.showModal()
    }
  }, [])

  async function confirmBooking() {
    setError('')
    setBusy(true)
    try {
      const confirmation = await createEventBooking(event.id, token, quantity)
      setBooking(confirmation)
      setStep('confirmed')
      onBooked(`${confirmation.tickets} ${confirmation.tickets === 1 ? 'ticket' : 'tickets'} booked for ${event.name}.`)
    } catch (bookingError) {
      setError(bookingError.message)
    } finally {
      setBusy(false)
    }
  }

  function closeDialog() {
    dialogRef.current?.close()
  }

  return (
    <dialog
      aria-labelledby={`booking-dialog-title-${event.id}`}
      className="booking-dialog"
      onClose={onClose}
      onClick={(click) => {
        if (click.target === dialogRef.current && !busy) closeDialog()
      }}
      ref={dialogRef}
    >
      <div className="booking-dialog-content">
        <div className="booking-dialog-header">
          <div className={step === 'confirmed' ? 'booking-confirmed-mark' : 'booking-review-mark'} aria-hidden="true">
            {step === 'confirmed' ? '✓' : '✳'}
          </div>
          <button
            aria-label="Close booking details"
            className="booking-dialog-close"
            disabled={busy}
            onClick={closeDialog}
            type="button"
          >
            ×
          </button>
        </div>

        <p className="eyebrow">
          {step === 'quantity' ? 'YOUR NIGHT, YOUR WAY' : step === 'confirmed' ? 'YOU’RE ALL SET' : 'ONE LAST LOOK'}
        </p>
        <h2 id={`booking-dialog-title-${event.id}`}>
          {step === 'quantity' ? 'How many tickets?' : step === 'confirmed' ? 'Booking confirmed' : 'Review your booking'}
        </h2>
        <p className="booking-dialog-intro">
          {step === 'quantity'
            ? 'Select your ticket count. The total updates as you choose.'
            : step === 'confirmed'
              ? 'Your place is reserved. We’ll see you there.'
              : 'Check the event and total before confirming.'}
        </p>

        <div className="booking-review-event">
          <span className={`booking-review-art art-${categoryClass}`} aria-hidden="true">{event.category.slice(0, 1).toUpperCase()}</span>
          <div>
            <p className="event-code">{event.event_code}</p>
            <h3>{event.name}</h3>
            <p>{eventDate(event.date_time, { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' })}</p>
            <p>{event.venue}</p>
          </div>
        </div>

        {step === 'quantity' ? (
          <TicketQuantitySelector
            disabled={busy}
            maxQuantity={event.seats_available}
            onChange={setQuantity}
            quantity={quantity}
            unitPrice={event.ticket_price}
          />
        ) : (
          <div className="booking-price-breakdown">
            <div><span>Tickets</span><strong>{booking?.tickets ?? quantity}</strong></div>
            <div><span>Price per ticket</span><strong>{money(event.ticket_price)}</strong></div>
            <div className="booking-total">
              <span>Total</span>
              <strong>{money(booking?.total_price ?? total)}</strong>
            </div>
          </div>
        )}

        {step === 'quantity' && (
          <button autoFocus className="primary-button booking-confirm-button" onClick={() => setStep('review')} type="button">
            Continue <span aria-hidden="true">→</span>
          </button>
        )}
        {step === 'review' && (
          <div className="booking-dialog-actions">
            <button className="booking-back-button" disabled={busy} onClick={() => setStep('quantity')} type="button">Change tickets</button>
            <button autoFocus className="primary-button booking-confirm-button" disabled={busy} onClick={confirmBooking} type="button">
              {busy ? 'Confirming…' : 'Confirm & book'}
              {!busy && <span aria-hidden="true">↗</span>}
            </button>
          </div>
        )}
        {step === 'confirmed' && (
          <button autoFocus className="primary-button booking-confirm-button" onClick={closeDialog} type="button">
            Done <span aria-hidden="true">✓</span>
          </button>
        )}

        <p className="booking-dialog-note">No payment is collected in this demo. Confirming reserves your tickets.</p>
        {error && <p className="inline-error booking-dialog-error" role="alert">{error}</p>}
      </div>
    </dialog>
  )
}
