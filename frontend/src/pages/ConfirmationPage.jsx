import { useEffect, useState } from 'react'
import { ArrowUpRight, Check, CircleAlert, LoaderCircle, Printer } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { Notice } from '../components/States'
import { api } from '../services/api'

export default function ConfirmationPage() {
  const [params] = useSearchParams()
  const bookingId = params.get('bookingId') || sessionStorage.getItem('bluemoon.bookingId') || ''
  const [booking, setBooking] = useState(null)
  const [loading, setLoading] = useState(Boolean(bookingId))
  const [error, setError] = useState('')

  useEffect(() => {
    if (!bookingId) return
    let active = true
    api.booking(bookingId)
      .then((result) => { if (active) setBooking(result) })
      .catch((requestError) => { if (active) setError(requestError.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [bookingId])

  const paymentStatus = booking?.payment_status || booking?.paymentStatus
  const bookingStatus = booking?.status
  const verified = paymentStatus === 'successful' && bookingStatus === 'confirmed'

  return (
    <div className="page-wrap confirmation-page">
      {loading && <div className="loading-state" role="status"><LoaderCircle className="spin" size={18} /> Verifying your booking with the travel service…</div>}
      {error && <Notice tone="error">{error}</Notice>}
      {!loading && verified && (
        <section className="confirmation-card">
          <div className="confirmation-check"><Check size={26} /></div>
          <span className="eyebrow">YOUR JOURNEY IS CONFIRMED</span>
          <h1>It’s happening.<br /><em>Let the dreaming begin.</em></h1>
          <p>Your booking and payment are confirmed by the travel service. Keep this reference for your records.</p>
          <div className="confirmation-reference"><span>BOOKING REFERENCE</span><strong>{booking.booking_reference || booking._id || bookingId}</strong></div>
          <div className="confirmation-details">
            <div><span>Journey</span><strong>{booking.package?.name || booking.destinationId?.name || 'BlueMoon journey'}</strong></div>
            <div><span>Dates</span><strong>{booking.start_date ? new Date(booking.start_date).toLocaleDateString() : '—'} — {booking.end_date ? new Date(booking.end_date).toLocaleDateString() : '—'}</strong></div>
            <div><span>Travellers</span><strong>{booking.number_of_travelers ?? booking.numberOfTravelers ?? '—'}</strong></div>
            <div><span>Booking status</span><strong>{booking.status}</strong></div>
            <div><span>Payment status</span><strong>{paymentStatus}</strong></div>
            {booking.currency && <div><span>Total</span><strong>{booking.currency} {Number(booking.total_price).toLocaleString()}</strong></div>}
          </div>
          <div className="confirmation-actions">
            <button type="button" className="button button-outline" onClick={() => window.print()}><Printer size={16} /> Print confirmation</button>
            <Link className="button button-gold" to="/">Return home <ArrowUpRight size={16} /></Link>
          </div>
        </section>
      )}
      {!loading && !verified && (
        <section className="confirmation-card confirmation-pending">
          <div className="confirmation-check pending"><CircleAlert size={25} /></div>
          <span className="eyebrow">BOOKING STATUS</span>
          <h1>We’re still <em>checking.</em></h1>
          <p>A confirmation page is shown only after the backend marks both the booking confirmed and payment paid.</p>
          {!bookingId
            ? <Notice tone="info">No booking reference was provided. Open checkout from a confirmed booking.</Notice>
            : booking
              ? <div className="review-row"><span>Current status</span><strong>{booking.status || 'unknown'} · {paymentStatus || 'unknown'}</strong></div>
              : null}
          <div className="confirmation-actions">
            {bookingId && <Link className="button button-outline" to={`/payment?bookingId=${encodeURIComponent(bookingId)}`}>Return to checkout</Link>}
            <Link className="button button-gold" to="/">Return home <ArrowUpRight size={16} /></Link>
          </div>
        </section>
      )}
    </div>
  )
}
