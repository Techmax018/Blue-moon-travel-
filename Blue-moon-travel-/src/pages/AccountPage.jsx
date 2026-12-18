import { useEffect, useRef, useState } from 'react';
import { ArrowRight, LogOut, UserRound } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getDestinationById } from '../data/destinations';
import {
  clearBookingIdempotencyKey,
  createBooking,
  getBookingIdempotencyKey
} from '../api/bookings';

function errorMessage(error) {
  return error.response?.data?.detail
    || error.response?.data?.message
    || error.message
    || 'We could not complete that request. Please try again.';
}

export default function AccountPage() {
  const navigate = useNavigate();
  const { user, accessToken, ready, signIn, register, signOut } = useAuth();
  const [mode, setMode] = useState('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [working, setWorking] = useState(false);
  const [bookingPending, setBookingPending] = useState(false);
  const [hasPendingDestination, setHasPendingDestination] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const [error, setError] = useState('');
  const bookingPendingRef = useRef(false);

  useEffect(() => {
    if (!ready || !user || !accessToken || bookingPendingRef.current) return;
    let destinationId;
    try {
      destinationId = sessionStorage.getItem('pendingDestinationId');
    } catch (storageError) {
      console.error('Unable to read the pending destination.', storageError);
      setError('This browser could not restore the selected trip. Please choose it again.');
      return;
    }
    if (!destinationId) return;
    setHasPendingDestination(true);

    const destination = getDestinationById(destinationId);
    if (!destination) {
      setError('That destination is no longer available. Please choose another trip.');
      return;
    }

    let idempotencyKey;
    try {
      idempotencyKey = getBookingIdempotencyKey(destination.id);
    } catch (storageError) {
      setError(errorMessage(storageError));
      return;
    }

    let active = true;
    bookingPendingRef.current = true;
    setBookingPending(true);
    createBooking(destination, accessToken, idempotencyKey)
      .then((booking) => {
        if (!active) return;
        localStorage.setItem('pendingBookingData', JSON.stringify(booking));
        sessionStorage.removeItem('pendingDestinationId');
        clearBookingIdempotencyKey(destination.id);
        setHasPendingDestination(false);
        navigate('/payment', { replace: true });
      })
      .catch((bookingError) => {
        if (active) setError(errorMessage(bookingError));
      })
      .finally(() => {
        bookingPendingRef.current = false;
        if (active) setBookingPending(false);
      });

    return () => {
      active = false;
    };
  }, [accessToken, navigate, ready, retryCount, user?.id]);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setWorking(true);
    setError('');
    try {
      if (mode === 'register') {
        await register({ name, email, password });
      } else {
        await signIn({ email, password });
      }
    } catch (authError) {
      setError(errorMessage(authError));
    } finally {
      setWorking(false);
    }
  };

  const handleSignOut = async () => {
    setWorking(true);
    setError('');
    try {
      await signOut();
    } catch (signOutError) {
      setError(errorMessage(signOutError));
    } finally {
      setWorking(false);
    }
  };

  return (
    <main className="utility-page page-wrap account-page">
      <div className="page-title-block">
        <span className="eyebrow">BlueMoon traveller</span>
        <h1>Your travel space</h1>
        <p>Sign in to manage your details and continue booking your journey.</p>
      </div>

      {user ? (
        <section className="account-card" aria-labelledby="account-welcome">
          <div className="profile-summary">
            <div className="profile-avatar"><UserRound size={23} /></div>
            <div>
              <h2 id="account-welcome">Welcome, {user.name}</h2>
              <p>{user.email}</p>
            </div>
          </div>
          {bookingPending && <p className="account-status" role="status">Preparing your booking…</p>}
          {error && <p className="account-error" role="alert">{error}</p>}
          {error && hasPendingDestination && (
            <button type="button" className="button button-quiet" onClick={() => {
              setError('');
              setRetryCount((current) => current + 1);
            }}>
              Retry booking
            </button>
          )}
          <div className="account-actions">
            <Link to="/saved" className="button button-quiet">Saved journeys <ArrowRight size={16} /></Link>
            <button type="button" className="button button-quiet" onClick={handleSignOut} disabled={working}>
              <LogOut size={16} /> Sign out
            </button>
          </div>
        </section>
      ) : (
        <section className="account-card" aria-labelledby="account-form-title">
          {!ready ? (
            <p className="account-status" role="status">Checking your account…</p>
          ) : (
            <>
              <div className="account-tabs" role="tablist" aria-label="Account action">
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === 'login'}
                  className={mode === 'login' ? 'active' : ''}
                  onClick={() => { setMode('login'); setError(''); }}
                >
                  Sign in
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === 'register'}
                  className={mode === 'register' ? 'active' : ''}
                  onClick={() => { setMode('register'); setError(''); }}
                >
                  Create account
                </button>
              </div>
              <h2 id="account-form-title">{mode === 'register' ? 'Join BlueMoon' : 'Welcome back'}</h2>
              {mode === 'register' && (
                <p className="account-intro">Create an account to save your bookings and travel details.</p>
              )}
              <form className="account-form" onSubmit={handleSubmit}>
                {mode === 'register' && (
                  <label>
                    Full name
                    <input
                      name="name"
                      autoComplete="name"
                      value={name}
                      onChange={(event) => setName(event.target.value)}
                      minLength={2}
                      maxLength={100}
                      required
                    />
                  </label>
                )}
                <label>
                  Email address
                  <input
                    name="email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    required
                  />
                </label>
                <label>
                  Password
                  <input
                    name="password"
                    type="password"
                    autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    minLength={mode === 'register' ? 12 : 1}
                    maxLength={128}
                    required
                  />
                  {mode === 'register' && <span className="account-field-hint">Use at least 12 characters.</span>}
                </label>
                {error && <p className="account-error" role="alert">{error}</p>}
                {bookingPending && <p className="account-status" role="status">Preparing your booking…</p>}
                <button type="submit" className="button button-gold account-submit" disabled={working || bookingPending}>
                  {working ? 'Please wait…' : mode === 'register' ? 'Create account' : 'Sign in'}
                  <ArrowRight size={16} />
                </button>
              </form>
            </>
          )}
        </section>
      )}
      <p className="profile-help">Need a hand planning? <a href="mailto:hello@bluemoontravels.co.ke">Contact our travel team</a>.</p>
    </main>
  );
}
