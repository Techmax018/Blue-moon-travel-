import { useEffect, useMemo, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, CircleHelp, LockKeyhole, ShieldAlert } from 'lucide-react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useBookingContext } from '../context/BookingContext'
import { usePackages } from '../hooks/usePackages'
import { Notice, PageIntro } from '../components/States'
import { api, formatMoney } from '../services/api'

const blankTraveler = { name: '', email: '', phone: '', requests: '' }
const steps = ['Journey', 'Account & details', 'Review']
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i

function Field({ label, id, children }) {
  return <label className="form-field" htmlFor={id}><span>{label}</span>{children}</label>
}

export default function BookingPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const { packages, loading, error, reload, usingFallback } = usePackages()
  const { selectedDestinationId, selectDestination } = useBookingContext()
  const [step, setStep] = useState(0)
  const [form, setForm] = useState(blankTraveler)
  const [guestNames, setGuestNames] = useState([])
  const [dates, setDates] = useState({ startDate: '', endDate: '', travelers: '1' })
  const [authMode, setAuthMode] = useState('register')
  const [password, setPassword] = useState('')
  const [validation, setValidation] = useState('')
  const [authInfo, setAuthInfo] = useState('')
  const [sending, setSending] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const bookingIdempotencyKey = useRef('')
  const destinationId = params.get('destination') || selectedDestinationId
  const destination = useMemo(
    () => packages.find((item) => item.id === destinationId || item.slug === destinationId),
    [packages, destinationId],
  )
  const hasLivePackage = Boolean(destination && uuidPattern.test(destination.id) && !destination.is_sample)
  const bookable = hasLivePackage && destination.currency === 'KES'

  useEffect(() => {
    if (params.get('destination')) selectDestination(params.get('destination'))
  }, [params, selectDestination])

  const setTravelerField = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }))
  const setDateField = (event) => {
    const { name, value } = event.target
    setDates((current) => ({ ...current, [name]: value }))
    if (name === 'travelers') {
      const additionalCount = Math.max(0, Math.min(19, Number(value) - 1))
      setGuestNames((current) => Array.from({ length: additionalCount }, (_, index) => current[index] || ''))
    }
  }

  function continueToDetails(event) {
    event.preventDefault()
    if (!destination) {
      setValidation('Choose a journey from the travel collection before continuing.')
      return
    }
    if (!dates.startDate || !dates.endDate || new Date(dates.endDate) < new Date(dates.startDate)) {
      setValidation('Choose valid travel dates. The return date must be on or after departure.')
      return
    }
    setValidation('')
    setStep(1)
  }

  async function continueToReview(event) {
    event.preventDefault()
    if (!form.name.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email) || !form.phone.trim()) {
      setValidation('Enter the lead traveller’s name, a valid email address, and phone number.')
      return
    }
    if (guestNames.some((name) => !name.trim())) {
      setValidation('Enter the name of every additional traveller.')
      return
    }
    setSending(true)
    setSubmitError('')
    setAuthInfo('')
    try {
      const authResult = authMode === 'register'
        ? await api.register({ full_name: form.name.trim(), email: form.email, password })
        : await api.login({ email: form.email, password })
      const token = authResult?.data?.access_token
      if (!token) {
        setAuthInfo(authResult?.message || 'Verify your email, then sign in before continuing to checkout.')
        return
      }
      await api.persistAuthSession(authResult.data)
      setValidation('')
      setStep(2)
    } catch (requestError) {
      setSubmitError(requestError.message)
    } finally {
      setSending(false)
    }
  }

  async function createBooking() {
    if (sending) return
    if (!bookable) {
      setSubmitError('This journey is not currently available in the live booking catalogue. Please contact our travel team.')
      return
    }
    setSending(true)
    setSubmitError('')
    try {
      if (!bookingIdempotencyKey.current) bookingIdempotencyKey.current = crypto.randomUUID()
      const travelers = [
        { full_name: form.name.trim(), email: form.email, phone: form.phone },
        ...guestNames.map((name) => ({ full_name: name.trim() })),
      ]
      const booking = await api.createBooking({
        package_id: destination.id,
        start_date: dates.startDate,
        end_date: dates.endDate,
        travelers,
        special_requests: form.requests.trim() || null,
      }, bookingIdempotencyKey.current)
      if (!booking?.id) throw new Error('The booking service did not return a booking ID.')
      sessionStorage.setItem('bluemoon.bookingId', booking.id)
      navigate(`/payment?bookingId=${encodeURIComponent(booking.id)}`, { state: { phone: form.phone } })
    } catch (requestError) {
      setSubmitError(requestError.message)
    } finally {
      setSending(false)
    }
  }

  const isFallbackSelection = destination && !hasLivePackage && (usingFallback || !uuidPattern.test(destination.id))
  const unsupportedCurrency = hasLivePackage && destination.currency !== 'KES'

  return (
    <div className="page-wrap booking-page">
      <PageIntro eyebrow="YOUR JOURNEY STARTS HERE" title={<>A few details. Then <em>away.</em></>}>
        Choose a live package, create or access your account, then review the server-calculated booking total before M-Pesa checkout.
      </PageIntro>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      <div className="booking-layout">
        <section className="booking-form-panel">
          {!loading && packages.length === 0 && (
            <div className="empty-panel">
              <span className="eyebrow">NO LIVE PACKAGES</span>
              <h2>Let’s find the right journey.</h2>
              <p>There are no priced packages available to book online right now. Contact our team to request current options.</p>
              <Link className="button button-outline" to="/contact">Request travel options</Link>
            </div>
          )}
          {packages.length > 0 && (
            <ol className="stepper" aria-label="Booking steps">
              {steps.map((label, index) => (
                <li className={index === step ? 'active' : index < step ? 'complete' : ''} key={label}>
                  <span>{index < step ? <Check size={14} /> : `0${index + 1}`}</span>{label}
                </li>
              ))}
            </ol>
          )}
          {loading && <div className="loading-state" role="status">Loading journeys…</div>}
          {!loading && packages.length > 0 && step === 0 && (
            <form onSubmit={continueToDetails} className="booking-form">
              <div className="form-heading"><span className="eyebrow">STEP 01</span><h2>Where will you go?</h2></div>
              {isFallbackSelection && (
                <Notice tone="info">This catalogue entry is for browsing only. Select a live package or contact the travel team to request a booking.</Notice>
              )}
              {unsupportedCurrency && (
                <Notice tone="info">PayHero checkout currently accepts KES bookings only. Contact the travel team to arrange an international package.</Notice>
              )}
              <Field label="Destination" id="destination">
                <select id="destination" value={destination?.id || ''} onChange={(event) => { selectDestination(event.target.value); setValidation('') }} required>
                  <option value="">Choose a journey</option>
                  {packages.map((item) => (
                    <option value={item.id} key={item.id}>
                      {item.packageName || item.name}{item.region ? ` · ${item.region}` : ''}
                    </option>
                  ))}
                </select>
              </Field>
              <div className="form-row">
                <Field label="Departure date" id="startDate">
                  <input id="startDate" type="date" name="startDate" value={dates.startDate} onChange={setDateField} min={new Date().toISOString().slice(0, 10)} required />
                </Field>
                <Field label="Return date" id="endDate">
                  <input id="endDate" type="date" name="endDate" value={dates.endDate} onChange={setDateField} min={dates.startDate || new Date().toISOString().slice(0, 10)} required />
                </Field>
              </div>
              <Field label="Number of travellers" id="travelers">
                <input id="travelers" type="number" name="travelers" min="1" max="20" value={dates.travelers} onChange={setDateField} required />
              </Field>
              <button className="button button-gold form-submit" type="submit">Continue to account <ArrowRight size={16} /></button>
            </form>
          )}
          {!loading && packages.length > 0 && step === 1 && (
            <form onSubmit={continueToReview} className="booking-form">
              <div className="form-heading"><span className="eyebrow">STEP 02</span><h2>{authMode === 'register' ? 'Create your account' : 'Sign in to continue'}</h2></div>
              <div className="form-row" role="group" aria-label="Account option">
                <button className={`button ${authMode === 'register' ? 'button-gold' : 'button-outline'}`} type="button" onClick={() => { setAuthMode('register'); setSubmitError(''); setAuthInfo('') }}>Create account</button>
                <button className={`button ${authMode === 'login' ? 'button-gold' : 'button-outline'}`} type="button" onClick={() => { setAuthMode('login'); setSubmitError(''); setAuthInfo('') }}>Sign in</button>
              </div>
              <Field label="Lead traveller’s full name" id="name"><input id="name" name="name" autoComplete="name" value={form.name} onChange={setTravelerField} required /></Field>
              <Field label="Email address" id="email"><input id="email" name="email" type="email" autoComplete="email" value={form.email} onChange={setTravelerField} required /></Field>
              <Field label="M-Pesa phone number" id="phone"><input id="phone" name="phone" type="tel" autoComplete="tel" value={form.phone} onChange={setTravelerField} required /></Field>
              <Field label={authMode === 'register' ? 'Password (at least 10 characters)' : 'Password'} id="password">
                <input id="password" type="password" autoComplete={authMode === 'register' ? 'new-password' : 'current-password'} value={password} onChange={(event) => setPassword(event.target.value)} minLength={authMode === 'register' ? 10 : 1} required />
              </Field>
              {guestNames.map((name, index) => (
                <Field label={`Traveller ${index + 2} full name`} id={`guest-${index}`} key={index}>
                  <input id={`guest-${index}`} value={name} onChange={(event) => setGuestNames((current) => current.map((guest, guestIndex) => guestIndex === index ? event.target.value : guest))} required />
                </Field>
              ))}
              <Field label="Special requests (optional)" id="requests"><textarea id="requests" name="requests" rows="3" value={form.requests} onChange={setTravelerField} /></Field>
              {authInfo && <Notice tone="info">{authInfo}</Notice>}
              {submitError && <p className="form-error" role="alert">{submitError}</p>}
              <div className="form-actions">
                <button className="button button-quiet" type="button" onClick={() => { setStep(0); setValidation('') }}><ArrowLeft size={16} /> Back</button>
                <button className="button button-gold" type="submit" disabled={sending}>
                  {sending ? 'Verifying account…' : authMode === 'register' ? 'Create account' : 'Sign in'} <ArrowRight size={16} />
                </button>
              </div>
            </form>
          )}
          {!loading && packages.length > 0 && step === 2 && (
            <div className="booking-form review-form">
              <div className="form-heading"><span className="eyebrow">STEP 03</span><h2>Review your booking</h2></div>
              <div className="review-row"><span>Destination</span><strong>{destination?.name || 'Not selected'}</strong></div>
              <div className="review-row"><span>Travel dates</span><strong>{dates.startDate} — {dates.endDate}</strong></div>
              <div className="review-row"><span>Travellers</span><strong>{dates.travelers}</strong></div>
              <div className="review-row"><span>Lead traveller</span><strong>{form.name}</strong></div>
              <div className="review-row"><span>Contact</span><strong>{form.email} · {form.phone}</strong></div>
              {form.requests && <div className="review-row"><span>Special requests</span><strong>{form.requests}</strong></div>}
              <div className="price-disclaimer"><CircleHelp size={17} /><span>
                {destination && `${formatMoney(destination.price * Number(dates.travelers), destination.currency)} estimated total. `}
                The backend will calculate and confirm the final total from the live package price.
              </span></div>
              {isFallbackSelection && <Notice tone="info">Online booking is available only for packages published in the live catalogue. Please select a live package or contact the travel team.</Notice>}
              {unsupportedCurrency && <Notice tone="info">M-Pesa checkout is available for KES packages only. Contact the travel team to arrange this international journey.</Notice>}
              {submitError && <p className="form-error" role="alert">{submitError}</p>}
              <div className="form-actions">
                <button className="button button-quiet" type="button" onClick={() => { setStep(1); setValidation(''); setSubmitError('') }}><ArrowLeft size={16} /> Edit details</button>
                <button className="button button-gold" type="button" onClick={createBooking} disabled={sending || !bookable}>
                  {sending ? 'Creating booking…' : 'Create booking & pay'} <ArrowRight size={16} />
                </button>
              </div>
            </div>
          )}
          {validation && <p className="form-error" role="alert">{validation}</p>}
        </section>

        <aside className="booking-aside">
          <span className="eyebrow">SECURE BOOKING</span>
          <h2>Good plans start with good information.</h2>
          <p>Your booking is priced by the live catalogue. M-Pesa checkout uses the saved booking total, not an amount entered in your browser.</p>
          {destination && <div className="booking-preview">
            <img src={destination.image} alt="" />
            <div><span className="eyebrow">YOUR SELECTION</span><strong>{destination.name}</strong><span>{destination.region || destination.category}</span></div>
          </div>}
          <div className="backend-requirement"><LockKeyhole size={18} /><span>Account sign-in is required to create a booking and view its payment status.</span></div>
          <div className="backend-requirement"><ShieldAlert size={18} /><span>Never share your M-Pesa PIN or banking password with anyone.</span></div>
          <Link className="text-link" to="/contact">Ask a travel specialist <ArrowRight size={15} /></Link>
        </aside>
      </div>
    </div>
  )
}
