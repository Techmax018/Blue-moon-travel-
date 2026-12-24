import { useEffect, useMemo, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, CircleHelp, ShieldAlert } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { useBookingContext } from '../context/BookingContext'
import { usePackages } from '../hooks/usePackages'
import { Notice, PageIntro } from '../components/States'
import { api } from '../services/api'

const blankTraveler = { name: '', email: '', phone: '', country: '', requests: '' }
const steps = ['Journey', 'Your details', 'Review']

function Field({ label, id, children }) {
  return <label className="form-field" htmlFor={id}><span>{label}</span>{children}</label>
}

export default function BookingPage() {
  const [params] = useSearchParams()
  const { packages, loading, error, reload } = usePackages()
  const { selectedDestinationId, selectDestination } = useBookingContext()
  const [step, setStep] = useState(0)
  const [form, setForm] = useState(blankTraveler)
  const [dates, setDates] = useState({ startDate: '', endDate: '', travelers: '1' })
  const [validation, setValidation] = useState('')
  const [sending, setSending] = useState(false)
  const [submitted, setSubmitted] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const destinationId = params.get('destination') || selectedDestinationId
  const destination = useMemo(
    () => packages.find((item) => item.id === destinationId),
    [packages, destinationId],
  )

  useEffect(() => {
    if (params.get('destination')) selectDestination(params.get('destination'))
  }, [params, selectDestination])

  const setTravelerField = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }))
  const setDateField = (event) => setDates((current) => ({ ...current, [event.target.name]: event.target.value }))

  function continueToDetails(event) {
    event.preventDefault()
    if (!destination || !destination.id?.match(/^[a-f\d-]{36}$/i)) {
      setValidation('Choose a destination published in the live catalogue before continuing.')
      return
    }
    if (!dates.startDate || !dates.endDate || new Date(dates.endDate) < new Date(dates.startDate)) {
      setValidation('Choose valid travel dates. The return date must be on or after departure.')
      return
    }
    setValidation('')
    setStep(1)
  }

  function continueToReview(event) {
    event.preventDefault()
    if (!form.name.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email) || !form.phone.trim()) {
      setValidation('Enter your name, a valid email address, and phone number.')
      return
    }
    setValidation('')
    setStep(2)
  }

  async function submitEnquiry() {
    if (sending || submitted) return
    setSending(true)
    setSubmitError('')
    try {
      await api.createContactMessage({
        name: form.name,
        email: form.email,
        phone: form.phone,
        message: [
          `Package enquiry: ${destination?.name || 'BlueMoon journey'}`,
          `Travel dates: ${dates.startDate} to ${dates.endDate}`,
          `Travellers: ${dates.travelers}`,
          `Special requests: ${form.requests || 'None'}`,
        ].join('\n'),
      })
      setSubmitted(true)
    } catch (error) {
      setSubmitError(error.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="page-wrap booking-page">
      <PageIntro eyebrow="YOUR JOURNEY STARTS HERE" title={<>A few details. Then <em>away.</em></>}>
        Tell us what you have in mind. We’ll show what we can confirm and make any missing booking requirements clear.
      </PageIntro>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      {destination?.isSample && (
        <p className="sample-notice" role="note">
          This is an illustrative sample journey with an indicative price. This form sends an enquiry only; the package cannot be booked until BlueMoon confirms the details.
        </p>
      )}
      <div className="booking-layout">
        <section className="booking-form-panel">
          {!loading && !error && packages.length === 0 && (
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
          {!loading && !error && packages.length > 0 && step === 0 && (
            <form onSubmit={continueToDetails} className="booking-form">
              <div className="form-heading"><span className="eyebrow">STEP 01</span><h2>Where will you go?</h2></div>
              <Field label="Destination" id="destination">
                <select id="destination" value={destination?.id || ''} onChange={(event) => { selectDestination(event.target.value); setValidation('') }} required>
                  <option value="">Choose a published package</option>
                  {packages.map((item) => (
                    <option value={item.id} key={item.id}>
                      {item.name}{item.region ? ` · ${item.region}` : ''}{item.isSample ? ' · SAMPLE' : ''}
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
              <button className="button button-gold form-submit" type="submit">Continue to your details <ArrowRight size={16} /></button>
            </form>
          )}
          {!loading && !error && packages.length > 0 && step === 1 && (
            <form onSubmit={continueToReview} className="booking-form">
              <div className="form-heading"><span className="eyebrow">STEP 02</span><h2>Who’s coming along?</h2></div>
              <Field label="Full name" id="name"><input id="name" name="name" autoComplete="name" value={form.name} onChange={setTravelerField} required /></Field>
              <Field label="Email address" id="email"><input id="email" name="email" type="email" autoComplete="email" value={form.email} onChange={setTravelerField} required /></Field>
              <div className="form-row">
                <Field label="Phone number" id="phone"><input id="phone" name="phone" type="tel" autoComplete="tel" value={form.phone} onChange={setTravelerField} required /></Field>
                <Field label="Country (optional)" id="country"><input id="country" name="country" autoComplete="country-name" value={form.country} onChange={setTravelerField} /></Field>
              </div>
              <Field label="Special requests (optional)" id="requests"><textarea id="requests" name="requests" rows="3" value={form.requests} onChange={setTravelerField} /></Field>
              <div className="form-actions">
                <button className="button button-quiet" type="button" onClick={() => { setStep(0); setValidation('') }}><ArrowLeft size={16} /> Back</button>
                <button className="button button-gold" type="submit">Review details <ArrowRight size={16} /></button>
              </div>
            </form>
          )}
          {!loading && !error && packages.length > 0 && step === 2 && (
            <div className="booking-form review-form">
              <div className="form-heading"><span className="eyebrow">STEP 03</span><h2>Review your request</h2></div>
              <div className="review-row"><span>Destination</span><strong>{destination?.name || 'Not selected'}</strong></div>
              <div className="review-row"><span>Travel dates</span><strong>{dates.startDate} — {dates.endDate}</strong></div>
              <div className="review-row"><span>Travellers</span><strong>{dates.travelers}</strong></div>
              <div className="review-row"><span>Lead traveller</span><strong>{form.name}</strong></div>
              <div className="review-row"><span>Contact</span><strong>{form.email} · {form.phone}</strong></div>
              {form.requests && <div className="review-row"><span>Special requests</span><strong>{form.requests}</strong></div>}
              <div className="price-disclaimer"><CircleHelp size={17} /><span>
                {destination?.isSample
                  ? 'This sample package and its indicative price are not a confirmed offer. Sending this enquiry does not create a booking or payment; our team must confirm the itinerary, availability, and final price.'
                  : 'Final package price and currency are not available until confirmed by the travel catalogue. No price has been estimated here.'}
              </span></div>
              <Notice tone="info">
                {submitted
                  ? 'Your enquiry has been received. This is not a confirmed booking; our team will contact you about availability and final pricing.'
                  : 'This submits a travel enquiry only. It does not create a confirmed booking or initiate payment.'}
              </Notice>
              {submitError && <p className="form-error" role="alert">{submitError}</p>}
              <div className="form-actions">
                <button className="button button-quiet" type="button" onClick={() => { setStep(1); setValidation('') }}><ArrowLeft size={16} /> Edit details</button>
                <button className="button button-gold" type="button" onClick={submitEnquiry} disabled={sending || submitted}>
                  {sending ? 'Sending enquiry…' : submitted ? 'Enquiry received' : 'Send an enquiry'} <ArrowRight size={16} />
                </button>
              </div>
            </div>
          )}
          {validation && <p className="form-error" role="alert">{validation}</p>}
        </section>

        <aside className="booking-aside">
          <span className="eyebrow">A LITTLE CLARITY</span>
          <h2>Good plans start with good information.</h2>
          <p>We’ll only show catalogue details returned by the travel service. Sample packages are enquiry-only; itinerary, availability, final price, and payment currency must be confirmed before booking.</p>
          {destination && <div className="booking-preview">
            <img src={destination.image} alt="" />
            <div><span className="eyebrow">YOUR SELECTION</span><strong>{destination.name}</strong><span>{destination.region || destination.category}</span></div>
          </div>}
          <div className="backend-requirement"><ShieldAlert size={18} /><span>Secure checkout is available only after the backend confirms a booking and its amount.</span></div>
          <Link className="text-link" to="/contact">Ask a travel specialist <ArrowRight size={15} /></Link>
        </aside>
      </div>
    </div>
  )
}
