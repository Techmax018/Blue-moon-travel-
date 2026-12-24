import { useCallback, useEffect, useState } from 'react'
import { ArrowLeft, Check, CircleAlert, LoaderCircle, LockKeyhole, RefreshCw, Smartphone } from 'lucide-react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { Notice, PageIntro } from '../components/States'
import { api, formatMoney } from '../services/api'

const terminalStatuses = new Set(['successful', 'failed', 'cancelled'])

function getAttemptKey(bookingId) {
  const storageKey = `bluemoon.paymentAttempt.${bookingId}`
  let key = sessionStorage.getItem(storageKey)
  if (!key) {
    key = crypto.randomUUID()
    sessionStorage.setItem(storageKey, key)
  }
  return { key, storageKey }
}

export default function PaymentPage() {
  const [params] = useSearchParams()
  const location = useLocation()
  const bookingId = params.get('bookingId') || sessionStorage.getItem('bluemoon.bookingId') || ''
  const [booking, setBooking] = useState(null)
  const [payment, setPayment] = useState(null)
  const [phoneNumber, setPhoneNumber] = useState(location.state?.phone || '')
  const [loading, setLoading] = useState(Boolean(bookingId))
  const [initiating, setInitiating] = useState(false)
  const [checking, setChecking] = useState(false)
  const [error, setError] = useState('')

  const refreshStatus = useCallback(async (showLoader = false) => {
    if (!bookingId) return
    if (showLoader) setChecking(true)
    try {
      let [bookingResult, paymentResult] = await Promise.all([
        api.booking(bookingId),
        api.paymentForBooking(bookingId),
      ])
      if (paymentResult?.status === 'successful' && bookingResult?.payment_status !== 'successful') {
        bookingResult = await api.booking(bookingId)
      }
      setBooking(bookingResult)
      setPayment(paymentResult || null)
      setError('')
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
      setChecking(false)
    }
  }, [bookingId])

  useEffect(() => {
    refreshStatus()
  }, [refreshStatus])

  useEffect(() => {
    if (terminalStatuses.has(payment?.status)) return undefined
    if (!payment && booking?.payment_status !== 'processing') return undefined
    const interval = window.setInterval(() => refreshStatus(), 8000)
    return () => window.clearInterval(interval)
  }, [booking, payment, refreshStatus])

  async function beginPayment(event) {
    event.preventDefault()
    if (!booking?.id || initiating) return
    setInitiating(true)
    setError('')
    const { key, storageKey } = getAttemptKey(booking.id)
    try {
      const result = await api.initiatePayment({
        booking_id: booking.id,
        phone_number: phoneNumber,
        idempotencyKey: key,
      })
      setPayment(result)
      await refreshStatus()
    } catch (requestError) {
      setError(requestError.message)
      await refreshStatus()
      if (['failed', 'cancelled'].includes(payment?.status)) {
        sessionStorage.setItem(storageKey, crypto.randomUUID())
      }
    } finally {
      setInitiating(false)
    }
  }

  function retryPayment() {
    const { storageKey } = getAttemptKey(bookingId)
    sessionStorage.setItem(storageKey, crypto.randomUUID())
    setPayment(null)
    setError('')
  }

  const paymentStatus = payment?.status || booking?.payment_status
  const paid = paymentStatus === 'successful' && booking?.status === 'confirmed'
  const waiting = (payment && !terminalStatuses.has(payment.status))
    || (!payment && booking?.payment_status === 'processing')
  const canStart = (!payment && booking?.payment_status !== 'processing')
    || ['failed', 'cancelled'].includes(payment?.status)

  return (
    <div className="page-wrap payment-page">
      <PageIntro eyebrow="SECURE CHECKOUT" title={<>A considered journey, <em>confirmed.</em></>}>
        PayHero sends an M-Pesa prompt to your phone. This page checks transaction status with PayHero; the browser return itself never confirms payment.
      </PageIntro>
      <div className="checkout-layout">
        <section className="checkout-panel">
          <div className="form-heading">
            <span className="eyebrow">M-PESA CHECKOUT</span>
            <h2>{paid ? 'Payment confirmed.' : waiting ? 'Waiting for your payment.' : 'Complete your booking.'}</h2>
          </div>
          {loading && <div className="loading-state" role="status"><LoaderCircle className="spin" size={18} /> Loading secure checkout…</div>}
          {!loading && error && <Notice tone="error" onRetry={() => refreshStatus(true)}>{error}</Notice>}
          {!loading && !bookingId && (
            <Notice tone="info">No booking was selected. Start checkout from the booking page.</Notice>
          )}
          {!loading && booking && (
            <>
              <div className="checkout-summary">
                <div><span>Booking reference</span><strong>{booking.booking_reference}</strong></div>
                <div><span>Journey</span><strong>{booking.package?.name || booking.destination_name || 'BlueMoon journey'}</strong></div>
                <div><span>Travel dates</span><strong>{booking.start_date} — {booking.end_date}</strong></div>
                <div className="checkout-total"><span>Server-calculated total</span><strong>{formatMoney(booking.total_price, booking.currency)}</strong></div>
              </div>
              {paid && (
                <Notice tone="success">
                  PayHero verified the transaction and the booking is confirmed.
                </Notice>
              )}
              {!paid && waiting && (
                <div className="payment-method-card">
                  <div className="method-icon"><Smartphone size={18} /></div>
                  <div><strong>M-Pesa prompt sent</strong><span>Approve the request on your phone. This page will refresh the verified status automatically.</span></div>
                  <LoaderCircle className="spin method-check" size={17} />
                </div>
              )}
              {!paid && payment && ['failed', 'cancelled'].includes(payment.status) && (
                <Notice tone="error">The previous M-Pesa attempt was not completed. You can start a new payment request.</Notice>
              )}
              {!paid && canStart && (
                <form className="payment-form" onSubmit={beginPayment}>
                  <div className="payment-method-card">
                    <div className="method-icon"><Smartphone size={18} /></div>
                    <div><strong>M-Pesa STK Push</strong><span>We will send a secure payment prompt to your Kenyan M-Pesa line.</span></div>
                    <Check className="method-check" size={17} />
                  </div>
                  <label className="form-field" htmlFor="mpesa-phone">
                    <span>M-Pesa phone number</span>
                    <input id="mpesa-phone" type="tel" autoComplete="tel" value={phoneNumber} onChange={(event) => setPhoneNumber(event.target.value)} placeholder="07XX XXX XXX" required />
                  </label>
                  <button className="button button-gold form-submit" type="submit" disabled={initiating}>
                    {initiating ? 'Sending payment prompt…' : 'Send M-Pesa prompt'} <Smartphone size={16} />
                  </button>
                </form>
              )}
              {!paid && payment && ['failed', 'cancelled'].includes(payment.status) && (
                <button className="button button-outline" type="button" onClick={retryPayment}>
                  Try payment again <RefreshCw size={15} />
                </button>
              )}
              {!paid && (waiting || paymentStatus === 'pending') && (
                <button className="button button-quiet" type="button" onClick={() => refreshStatus(true)} disabled={checking}>
                  {checking ? 'Checking…' : 'Check payment status'} <RefreshCw size={15} />
                </button>
              )}
              {paid && <Link className="button button-gold" to={`/booking/success?bookingId=${encodeURIComponent(booking.id)}`}><Check size={16} /> View confirmed booking</Link>}
            </>
          )}
          {!loading && !booking && bookingId && !error && (
            <Notice tone="info">Booking details are not available for this account.</Notice>
          )}
          <div className="unsupported-methods"><LockKeyhole size={17} /><span>BlueMoon never asks for your M-Pesa PIN. Enter it only in the official prompt on your phone.</span></div>
          <Link className="button button-outline" to="/booking"><ArrowLeft size={16} /> Return to booking</Link>
        </section>
        <aside className="booking-aside checkout-aside">
          <span className="eyebrow">PAYMENT, WITH CARE</span>
          <h2>We verify before we celebrate.</h2>
          <p>Only PayHero’s server-verified transaction status can confirm payment. A callback or browser message alone is never treated as proof of payment.</p>
          <div className="backend-requirement"><CircleAlert size={17} /><span>If a prompt times out, check the status here before trying again to avoid duplicate payments.</span></div>
        </aside>
      </div>
    </div>
  )
}
