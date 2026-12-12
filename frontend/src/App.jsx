import { useEffect, useMemo, useState } from 'react'
import { GoogleLogin } from '@react-oauth/google'
import { requestJson } from './api/client.js'
import AdminEventsPage from './components/AdminEventsPage.jsx'
import EventCard from './components/EventCard.jsx'
import { eventDate, money } from './utils/formatters.js'
import './App.css'

function AuthPanel({ onAuthenticated, googleSignInEnabled }) {
  const [mode, setMode] = useState('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const isRegistering = mode === 'register'

  async function handleGoogleSuccess(response) {
    if (!response.credential) {
      setError('Google did not return an identity token. Please try again.')
      return
    }

    setError('')
    setIsSubmitting(true)
    try {
      const session = await requestJson('/api/auth/google', {
        method: 'POST',
        body: JSON.stringify({ credential: response.credential }),
      })
      onAuthenticated({
        token: session.access_token,
        email: session.email,
        name: session.name,
      })
    } catch (submitError) {
      setError(submitError.message)
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)

    try {
      if (isRegistering) {
        await requestJson('/api/auth/register', {
          method: 'POST',
          body: JSON.stringify({ name, email, password }),
        })
        setMode('login')
        setName('')
        setPassword('')
        setError('')
        setSuccess('Your account is ready. Please sign in to continue.')
        return
      }

      const session = await requestJson('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      })
      onAuthenticated({ token: session.access_token, email, name })
    } catch (submitError) {
      setError(submitError.message)
    } finally {
      setIsSubmitting(false)
    }
  }

  function changeMode(nextMode) {
    setMode(nextMode)
    setError('')
    setSuccess('')
  }

  return (
    <main className="auth-layout">
      <section className="auth-story" aria-label="Ticketta introduction">
        <div className="story-topline">
          <span className="brand-mark" aria-hidden="true">✳</span>
          <span>TICKETTA</span>
        </div>
        <div className="story-copy">
          <p className="eyebrow eyebrow-light">MAKE ROOM FOR A GOOD NIGHT</p>
          <h1>Find the moments you&apos;ll talk about.</h1>
          <p className="story-description">
            Live music, bright ideas, last-minute plans. Your next favorite
            memory starts with a ticket.
          </p>
        </div>
        <div className="story-art" aria-hidden="true">
          <div className="art-orbit orbit-one" />
          <div className="art-orbit orbit-two" />
          <div className="art-disc"><span>TONIGHT<br />IS YOURS</span></div>
          <span className="art-spark spark-one">✳</span>
          <span className="art-spark spark-two">✦</span>
        </div>
        <p className="story-footer">Good plans. Great stories. All in one place.</p>
      </section>

      <section className="auth-content">
        <div className="auth-mobile-brand">
          <span className="brand-mark" aria-hidden="true">✳</span>
          <span>TICKETTA</span>
        </div>
        <div className="auth-card">
          <p className="eyebrow">YOUR NEXT OUTING STARTS HERE</p>
          <h2>{isRegistering ? 'Create your account' : 'Welcome back'}</h2>
          <p className="auth-intro">
            {isRegistering
              ? 'Make an account to find and book the good stuff.'
              : 'Sign in to pick up where the fun begins.'}
          </p>

          <div className="auth-tabs" role="tablist" aria-label="Account access">
            <button
              className={!isRegistering ? 'auth-tab active' : 'auth-tab'}
              onClick={() => changeMode('login')}
              role="tab"
              aria-selected={!isRegistering}
              type="button"
            >
              Sign in
            </button>
            <button
              className={isRegistering ? 'auth-tab active' : 'auth-tab'}
              onClick={() => changeMode('register')}
              role="tab"
              aria-selected={isRegistering}
              type="button"
            >
              Create account
            </button>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            {isRegistering && (
              <label className="field-label">
                Your name
                <input
                  autoComplete="name"
                  onChange={(event) => setName(event.target.value)}
                  placeholder="How should we call you?"
                  required
                  value={name}
                />
              </label>
            )}
            <label className="field-label">
              Email address
              <input
                autoComplete="email"
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
                required
                type="email"
                value={email}
              />
            </label>
            <div className="field-label">
              <label htmlFor="account-password">Password</label>
              <span className="password-input-wrap">
                <input
                  id="account-password"
                  autoComplete={isRegistering ? 'new-password' : 'current-password'}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  required
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                />
                <button
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  aria-pressed={showPassword}
                  className="password-visibility"
                  onClick={() => setShowPassword((visible) => !visible)}
                  type="button"
                >
                  {showPassword ? (
                    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
                      <path d="M3 3l18 18M10.6 10.6a2 2 0 002.8 2.8" />
                      <path d="M9.9 5.2A10.8 10.8 0 0112 5c5.2 0 8.8 4.7 9.8 6.2a1.4 1.4 0 010 1.6 15 15 0 01-3.2 3.4M6.2 6.2a16 16 0 00-4 5 1.4 1.4 0 000 1.6C3.2 14.3 6.8 19 12 19c1 0 2-.2 2.9-.5" />
                    </svg>
                  ) : (
                    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
                      <path d="M2.2 12s3.6-6.2 9.8-6.2 9.8 6.2 9.8 6.2-3.6 6.2-9.8 6.2S2.2 12 2.2 12z" />
                      <circle cx="12" cy="12" r="2.6" />
                    </svg>
                  )}
                </button>
              </span>
            </div>

            {error && <p className="form-error" role="alert">{error}</p>}
            {success && <p className="form-success" role="status">{success}</p>}
            <button className="primary-button auth-submit" disabled={isSubmitting} type="submit">
              {isSubmitting ? 'Please wait…' : isRegistering ? 'Create account' : 'Sign in'}
              <span aria-hidden="true">↗</span>
            </button>
          </form>
          <div className="google-auth-section">
            <div className="auth-divider"><span>or continue with</span></div>
            {googleSignInEnabled ? (
              <div className="google-login-button">
                <GoogleLogin
                  onError={() => setError('Google sign-in failed. Please try again.')}
                  onSuccess={handleGoogleSuccess}
                  shape="rectangular"
                  size="large"
                  text="continue_with"
                  theme="outline"
                  width="400"
                />
              </div>
            ) : (
              <p className="google-auth-setup" role="note">
                Google sign-in needs a Google OAuth client ID to be configured.
              </p>
            )}
          </div>
          <p className="auth-switch">
            {isRegistering ? 'Already have an account?' : 'New to Ticketta?'}{' '}
            <button
              onClick={() => changeMode(isRegistering ? 'login' : 'register')}
              type="button"
            >
              {isRegistering ? 'Sign in' : 'Create account'}
            </button>
          </p>
          <p className="auth-note">By continuing, you agree to keep the good times going.</p>
        </div>
      </section>
    </main>
  )
}

function App({ googleSignInEnabled = false }) {
  const [session, setSession] = useState(() => {
    const token = window.localStorage.getItem('ticketta_token')
    if (!token) return null
    return {
      token,
      email: window.localStorage.getItem('ticketta_email') || '',
      name: window.localStorage.getItem('ticketta_name') || '',
    }
  })
  const [roleSession, setRoleSession] = useState({ token: null, role: null })

  const [view, setView] = useState('events')
  const [events, setEvents] = useState([])
  const [bookings, setBookings] = useState([])
  const [upcomingEvents, setUpcomingEvents] = useState([])
  const [isLoading, setIsLoading] = useState(() => Boolean(window.localStorage.getItem('ticketta_token')))
  const [loadError, setLoadError] = useState('')
  const [notice, setNotice] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [eventsAsOf, setEventsAsOf] = useState(0)
  const [filters, setFilters] = useState({
    name: '',
    venue: '',
    category: '',
    date_from: '',
    date_to: '',
    min_price: '',
    max_price: '',
  })

  function handleAuthenticated(nextSession) {
    window.localStorage.setItem('ticketta_token', nextSession.token)
    window.localStorage.setItem('ticketta_email', nextSession.email)
    window.localStorage.setItem('ticketta_name', nextSession.name || '')
    setIsLoading(true)
    setSession(nextSession)
  }

  function handleSignOut() {
    window.localStorage.removeItem('ticketta_token')
    window.localStorage.removeItem('ticketta_email')
    window.localStorage.removeItem('ticketta_name')
    setSession(null)
  }

  useEffect(() => {
    if (!session?.token || view === 'admin') return undefined
    let isCurrent = true

    const headers = { Authorization: `Bearer ${session.token}` }
    const load = view === 'events'
      ? requestJson('/api/events', { headers }).then((results) => {
          if (isCurrent) {
            setEvents(results)
            setEventsAsOf(Date.now())
          }
        })
      : Promise.all([
          requestJson('/api/bookings/me', { headers }),
          requestJson('/api/events', { headers }),
        ]).then(([myBookings, allUpcomingEvents]) => {
          if (isCurrent) {
            setBookings(myBookings)
            setUpcomingEvents(allUpcomingEvents)
          }
        })

    load
      .catch((error) => {
        if (isCurrent) setLoadError(error.message)
      })
      .finally(() => {
        if (!isCurrent) return
        setIsLoading(false)
        requestJson('/api/auth/me', { headers })
          .then(({ role }) => {
            if (isCurrent) setRoleSession({ token: session.token, role })
          })
          .catch(() => {
            if (isCurrent) setRoleSession({ token: session.token, role: null })
          })
      })

    return () => {
      isCurrent = false
    }
  }, [session?.token, view, reloadKey])

  function showView(nextView) {
    setView(nextView)
    setIsLoading(nextView !== 'admin')
    setLoadError('')
    setNotice('')
  }

  async function searchEvents(eventSubmit) {
    eventSubmit.preventDefault()
    setIsLoading(true)
    setLoadError('')
    setNotice('')

    const query = new URLSearchParams()
    for (const [key, value] of Object.entries(filters)) {
      if (!value) continue
      if (key === 'date_from') query.set(key, `${value}T00:00:00Z`)
      else if (key === 'date_to') query.set(key, `${value}T23:59:59Z`)
      else query.set(key, value)
    }

    try {
      const path = query.size ? `/api/events/search?${query}` : '/api/events'
      const results = await requestJson(path, {
        headers: { Authorization: `Bearer ${session.token}` },
      })
      setEvents(results)
      setEventsAsOf(Date.now())
    } catch (error) {
      setLoadError(error.message)
    } finally {
      setIsLoading(false)
    }
  }

  function clearSearch() {
    setFilters({ name: '', venue: '', category: '', date_from: '', date_to: '', min_price: '', max_price: '' })
    setIsLoading(true)
    setLoadError('')
    setReloadKey((value) => value + 1)
  }

  async function cancelBooking(bookingId) {
    setLoadError('')
    setNotice('')
    try {
      await requestJson(`/api/bookings/${bookingId}/cancel`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${session.token}` },
      })
      setNotice('Booking cancelled. Your seats have been returned.')
      setIsLoading(true)
      setReloadKey((value) => value + 1)
    } catch (error) {
      setLoadError(error.message)
    }
  }

  const upcomingEventById = useMemo(
    () => new Map(upcomingEvents.map((event) => [event.id, event])),
    [upcomingEvents],
  )
  const userRole = roleSession.token === session?.token ? roleSession.role : null

  function updateFilter(key, value) {
    setFilters((current) => ({ ...current, [key]: value }))
  }

  if (!session) {
    return (
      <AuthPanel
        googleSignInEnabled={googleSignInEnabled}
        onAuthenticated={handleAuthenticated}
      />
    )
  }

  return (
    <div className="app-shell min-h-screen">
      <header className="app-header">
        <a className="app-brand" href="#top" onClick={() => showView('events')}>
          <span className="brand-mark" aria-hidden="true">✳</span>
          <span>TICKETTA</span>
        </a>
        <nav className="app-nav" aria-label="Main navigation">
          <button className={view === 'events' ? 'nav-link active' : 'nav-link'} onClick={() => showView('events')} type="button">Discover</button>
          <button className={view === 'bookings' ? 'nav-link active' : 'nav-link'} onClick={() => showView('bookings')} type="button">My bookings</button>
          {userRole === 'admin' && <button className={view === 'admin' ? 'nav-link active' : 'nav-link'} onClick={() => showView('admin')} type="button">Manage events</button>}
        </nav>
        <div className="account-menu">
          <span className="account-avatar" aria-hidden="true">{(session.name || session.email).slice(0, 1).toUpperCase()}</span>
          <span className="account-name">{session.name || session.email}</span>
          <button className="signout-button" onClick={handleSignOut} type="button">Sign out</button>
        </div>
      </header>

      {view === 'events' ? (
        <main id="top" className="discover-page">
          <section className="discover-hero">
            <div className="hero-copy">
              <p className="eyebrow eyebrow-light">YOUR CITY, YOUR NEXT STORY</p>
              <h1>Make a night<br />of <em>something.</em></h1>
              <p>Find the live shows, bright ideas, and little adventures worth leaving home for.</p>
              <div className="hero-proof"><span>✳</span> Good plans start here</div>
            </div>
            <div className="hero-sculpture" aria-hidden="true">
              <span className="sculpture-glow" />
              <span className="sculpture-disc"><i>LIVE<br />A LITTLE</i></span>
              <span className="sculpture-orbit" />
              <span className="sculpture-spark">✳</span>
            </div>
            <div className="hero-counter"><strong>01</strong><span>DISCOVER<br />WHAT&apos;S ON</span></div>
          </section>

          {notice && <p className="success-banner" role="status">{notice}</p>}
          {loadError && <p className="error-banner" role="alert">{loadError}</p>}

          <section className="event-section" aria-labelledby="event-section-title">
            <div className="section-heading">
              <div>
                <p className="eyebrow">CURATED FOR YOUR CALENDAR</p>
                <h2 id="event-section-title">Find your next favorite</h2>
              </div>
              <span className="results-count">{events.length} {events.length === 1 ? 'event' : 'events'}</span>
            </div>

            <form className="search-panel" onSubmit={searchEvents}>
              <label className="search-field search-name">
                <span>Event name</span>
                <input onChange={(change) => updateFilter('name', change.target.value)} placeholder="Try ‘live music’" value={filters.name} />
              </label>
              <label className="search-field">
                <span>Venue</span>
                <input onChange={(change) => updateFilter('venue', change.target.value)} placeholder="Any venue" value={filters.venue} />
              </label>
              <label className="search-field">
                <span>Category</span>
                <select onChange={(change) => updateFilter('category', change.target.value)} value={filters.category}>
                  <option value="">All events</option>
                  <option value="concert">Concert</option>
                  <option value="conference">Conference</option>
                  <option value="sports">Sports</option>
                  <option value="theatre">Theatre</option>
                </select>
              </label>
              <div className="search-field">
                <span>Date range</span>
                <div className="date-inputs">
                  <input aria-label="Date from" onChange={(change) => updateFilter('date_from', change.target.value)} type="date" value={filters.date_from} />
                  <input aria-label="Date to" onChange={(change) => updateFilter('date_to', change.target.value)} type="date" value={filters.date_to} />
                </div>
              </div>
              <div className="search-field price-filter">
                <span>Price range (₹)</span>
                <div className="date-inputs">
                  <input aria-label="Minimum price" min="0" onChange={(change) => updateFilter('min_price', change.target.value)} placeholder="Min" type="number" value={filters.min_price} />
                  <input aria-label="Maximum price" min="0" onChange={(change) => updateFilter('max_price', change.target.value)} placeholder="Max" type="number" value={filters.max_price} />
                </div>
              </div>
              <div className="search-actions">
                <button className="search-button" type="submit">Search <span aria-hidden="true">⌕</span></button>
                <button className="clear-button" onClick={clearSearch} type="button">Clear</button>
              </div>
            </form>

            {isLoading ? (
              <div className="empty-state"><span className="loading-petal">✳</span><p>Looking for good plans…</p></div>
            ) : events.length ? (
              <div className="event-grid">
                {events.map((event) => (
                  <EventCard
                    event={event}
                    key={event.id}
                    currentTime={eventsAsOf}
                    onBooked={(message) => {
                      setNotice(message)
                      setIsLoading(true)
                      setReloadKey((value) => value + 1)
                    }}
                    token={session.token}
                  />
                ))}
              </div>
            ) : (
              <div className="empty-state">
                <span className="empty-star" aria-hidden="true">✳</span>
                <h3>No events found</h3>
                <p>Try different filters or come back soon for new plans.</p>
              </div>
            )}
          </section>
          <footer className="app-footer"><span>TICKETTA</span><span>Find a little more wonder.</span></footer>
        </main>
      ) : view === 'bookings' ? (
        <main className="bookings-page">
          <section className="bookings-heading">
            <p className="eyebrow">YOUR PLANS, ALL TOGETHER</p>
            <h1>My bookings</h1>
            <p>Everything you&apos;re looking forward to, in one place.</p>
          </section>
          {notice && <p className="success-banner" role="status">{notice}</p>}
          {loadError && <p className="error-banner" role="alert">{loadError}</p>}
          {isLoading ? (
            <div className="empty-state"><span className="loading-petal">✳</span><p>Loading your plans…</p></div>
          ) : bookings.length ? (
            <div className="booking-list">
              {bookings.map((booking) => {
                const event = upcomingEventById.get(booking.event_id)
                const canCancel = booking.status === 'confirmed' && Boolean(event)
                return (
                  <article className="booking-row" key={booking.id}>
                    <div className="booking-date">
                      {event ? <><strong>{eventDate(event.date_time, { day: '2-digit' })}</strong><span>{eventDate(event.date_time, { month: 'short' }).toUpperCase()}</span></> : <span>PAST</span>}
                    </div>
                    <div className="booking-details">
                      <p className="event-code">{booking.status}</p>
                      <h2>{event?.name || 'Past event'}</h2>
                      <p>{booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'} · {money(booking.total_price)}</p>
                    </div>
                    <span className={`booking-status status-${booking.status}`}>{booking.status}</span>
                    {canCancel && <button className="cancel-button" onClick={() => cancelBooking(booking.id)} type="button">Cancel booking</button>}
                  </article>
                )
              })}
            </div>
          ) : (
            <div className="empty-state">
              <span className="empty-star" aria-hidden="true">✳</span>
              <h2>No bookings yet</h2>
              <p>Your next favorite night is only a few clicks away.</p>
              <button className="search-button" onClick={() => showView('events')} type="button">Explore events <span aria-hidden="true">↗</span></button>
            </div>
          )}
        </main>
      ) : (
        <AdminEventsPage token={session.token} />
      )}
    </div>
  )
}

export default App
