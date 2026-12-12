import { money } from '../utils/formatters.js'

export default function TicketQuantitySelector({
  quantity,
  maxQuantity,
  unitPrice,
  disabled = false,
  onChange,
}) {
  const total = Number(unitPrice) * quantity

  return (
    <section className="ticket-selection-card" aria-label="Choose ticket quantity">
      <div className="ticket-selection-heading">
        <div>
          <h3>Tickets</h3>
          <p>Choose how many you need</p>
        </div>
        <span>Up to {maxQuantity}</span>
      </div>
      <div className="ticket-quantity-control">
        <button
          aria-label="Decrease ticket quantity"
          className="quantity-step-button"
          disabled={disabled || quantity <= 1}
          onClick={() => onChange(Math.max(1, quantity - 1))}
          type="button"
        >
          −
        </button>
        <output aria-label="Selected tickets" aria-live="polite" className="ticket-quantity-value">
          {quantity}
        </output>
        <button
          aria-label="Increase ticket quantity"
          className="quantity-step-button"
          disabled={disabled || quantity >= maxQuantity}
          onClick={() => onChange(Math.min(maxQuantity, quantity + 1))}
          type="button"
        >
          +
        </button>
      </div>
      <div className="ticket-selection-total">
        <span>{money(unitPrice)} × {quantity} {quantity === 1 ? 'ticket' : 'tickets'}</span>
        <strong>{money(total)}</strong>
      </div>
    </section>
  )
}
