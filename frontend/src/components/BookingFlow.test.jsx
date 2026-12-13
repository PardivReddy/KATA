import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { createEventBooking } from '../api/bookings.js'
import BookingFlow from './BookingFlow.jsx'

vi.mock('../api/bookings.js', () => ({
  createEventBooking: vi.fn(),
}))

const event = {
  id: 'event-123',
  event_code: 'JAZZ-001',
  name: 'City Nights Jazz',
  venue: 'The Blue Room',
  category: 'concert',
  date_time: '2027-06-19T19:00:00Z',
  ticket_price: '38.00',
  seats_available: 3,
}

describe('booking flow', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    HTMLDialogElement.prototype.showModal = vi.fn(function showModal() {
      this.setAttribute('open', '')
    })
    HTMLDialogElement.prototype.close = vi.fn(function close() {
      this.removeAttribute('open')
    })
  })

  it('updates the total as ticket quantity changes and stops at available seats', async () => {
    const user = userEvent.setup()
    render(<BookingFlow event={event} onBooked={vi.fn()} onClose={vi.fn()} token="test-token" />)

    expect(screen.getByLabelText('Selected tickets')).toHaveTextContent('1')
    const quantityCard = screen.getByLabelText('Choose ticket quantity')
    expect(within(quantityCard).getByText('₹38.00', { selector: 'strong' })).toBeInTheDocument()

    const increase = screen.getByRole('button', { name: 'Increase ticket quantity' })
    await user.click(increase)
    await user.click(increase)
    await user.click(increase)

    expect(screen.getByLabelText('Selected tickets')).toHaveTextContent('3')
    expect(increase).toBeDisabled()
    expect(within(quantityCard).getByText('₹114.00', { selector: 'strong' })).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Decrease ticket quantity' }))
    expect(screen.getByLabelText('Selected tickets')).toHaveTextContent('2')
    expect(within(quantityCard).getByText('₹76.00', { selector: 'strong' })).toBeInTheDocument()
  })

  it('shows a review before booking and confirms the selected quantity', async () => {
    const user = userEvent.setup()
    const onBooked = vi.fn()
    createEventBooking.mockResolvedValue({ tickets: 2, total_price: '76.00' })
    render(<BookingFlow event={event} onBooked={onBooked} onClose={vi.fn()} token="test-token" />)

    await user.click(screen.getByRole('button', { name: 'Increase ticket quantity' }))
    await user.click(screen.getByRole('button', { name: /continue/i }))

    expect(screen.getByRole('heading', { name: /review your booking/i })).toBeInTheDocument()
    expect(screen.getByText('City Nights Jazz')).toBeInTheDocument()
    expect(screen.getByText('₹76.00')).toBeInTheDocument()
    expect(createEventBooking).not.toHaveBeenCalled()

    await user.click(screen.getByRole('button', { name: /confirm & book/i }))

    expect(createEventBooking).toHaveBeenCalledWith('event-123', 'test-token', 2)
    expect(await screen.findByRole('heading', { name: /booking confirmed/i })).toBeInTheDocument()
    expect(onBooked).toHaveBeenCalledWith('2 tickets booked for City Nights Jazz.')
  })

  it('keeps the review visible and displays the API error when confirmation fails', async () => {
    const user = userEvent.setup()
    createEventBooking.mockRejectedValue(new Error('Only 1 seat remains.'))
    render(<BookingFlow event={event} onBooked={vi.fn()} onClose={vi.fn()} token="test-token" />)

    await user.click(screen.getByRole('button', { name: /continue/i }))
    await user.click(screen.getByRole('button', { name: /confirm & book/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Only 1 seat remains.')
    expect(screen.getByRole('heading', { name: /review your booking/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /confirm & book/i })).toBeEnabled()
  })
})
