import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import App from './App'

describe('account access', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it('lets a visitor switch from sign in to account creation', async () => {
    const user = userEvent.setup()
    render(<App />)

    expect(screen.getByRole('heading', { name: /welcome back/i })).toBeInTheDocument()
    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument()
    expect(screen.queryByLabelText(/your name/i)).not.toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: /create account/i }))

    expect(screen.getByLabelText(/your name/i)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /create your account/i })).toBeInTheDocument()
  })

  it('reveals and hides the password on request', async () => {
    const user = userEvent.setup()
    render(<App />)

    const passwordInput = screen.getByLabelText(/^Password$/i)
    expect(passwordInput).toHaveAttribute('type', 'password')

    await user.click(screen.getByRole('button', { name: /show password/i }))
    expect(passwordInput).toHaveAttribute('type', 'text')

    await user.click(screen.getByRole('button', { name: /hide password/i }))
    expect(passwordInput).toHaveAttribute('type', 'password')
  })

  it('asks a newly registered user to sign in instead of signing them in automatically', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 201,
      json: async () => ({ id: 'new-user', name: 'New User', email: 'new@example.com' }),
    })
    vi.stubGlobal('fetch', fetchMock)
    render(<App />)

    await user.click(screen.getByRole('tab', { name: /create account/i }))
    await user.type(screen.getByLabelText(/your name/i), 'New User')
    await user.type(screen.getByLabelText(/email address/i), 'new@example.com')
    await user.type(screen.getByLabelText(/^Password$/i), 'StrongPassword123!')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    expect(await screen.findByRole('status')).toHaveTextContent(/please sign in/i)
    expect(screen.getByRole('heading', { name: /welcome back/i })).toBeInTheDocument()
    expect(window.localStorage.getItem('ticketta_token')).toBeNull()
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/auth/register',
      expect.objectContaining({ method: 'POST' }),
    )
  })

  it('loads upcoming events after successful sign in', async () => {
    const user = userEvent.setup()
    const event = {
      id: 'e312e54d-931d-48c5-8ccd-07363d38eb40',
      event_code: 'JAZZ-001',
      name: 'City Nights Jazz',
      venue: 'The Blue Room',
      category: 'concert',
      date_time: '2027-06-19T19:00:00Z',
      ticket_price: '38.00',
      seats_available: 120,
    }
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ access_token: 'test-access-token', token_type: 'bearer' }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => [event],
      })
    vi.stubGlobal('fetch', fetchMock)
    render(<App />)

    await user.type(screen.getByLabelText(/email address/i), 'listener@example.com')
    await user.type(screen.getByLabelText(/^Password$/i), 'password123')
    await user.click(screen.getByRole('button', { name: /^sign in$/i }))

    expect(await screen.findByRole('heading', { name: /city nights jazz/i })).toBeInTheDocument()
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      '/api/auth/login',
      expect.objectContaining({ method: 'POST' }),
    )
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      '/api/events',
      expect.objectContaining({
        headers: { Authorization: 'Bearer test-access-token' },
      }),
    )
  })
})
