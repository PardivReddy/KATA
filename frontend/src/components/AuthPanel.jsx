import { useState } from 'react'
import { GoogleLogin } from '@react-oauth/google'
import { requestJson } from '../api/client.js'

/** Keep account-access state separate from the authenticated application. */
export default function AuthPanel({ onAuthenticated, googleSignInEnabled }) {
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
