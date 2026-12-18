import { useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { ArrowLeft, Check, CreditCard, Landmark, LockKeyhole, Smartphone, Wallet, X } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { formatPrice } from './DestinationCard';
import { handleImageError } from '../utils/imageFallback';
import { apiClient } from '../api/client';

const paymentMethods = [
  { id: 'mpesa', label: 'M-Pesa', Icon: Smartphone, available: true },
  { id: 'card', label: 'Card', Icon: CreditCard, available: false },
  { id: 'paypal', label: 'PayPal', Icon: Wallet, available: false },
  { id: 'bank', label: 'Bank transfer', Icon: Landmark, available: false }
];

function readBooking() {
  try {
    const raw = localStorage.getItem('pendingBookingData');
    return raw ? JSON.parse(raw) : null;
  } catch (error) {
    console.error('Unable to read pending booking data.', error);
    return null;
  }
}

export default function PaymentModal() {
  const navigate = useNavigate();
  const reduceMotion = useReducedMotion();
  const [booking] = useState(readBooking);
  const [method, setMethod] = useState('mpesa');
  const [status, setStatus] = useState('');
  const [statusType, setStatusType] = useState('');
  const [processing, setProcessing] = useState(false);
  const [phone, setPhone] = useState('');
  const [countdown, setCountdown] = useState(120);
  const formattedAmount = useMemo(
    () => booking ? formatPrice(booking.totalPrice, booking.currency || 'KES') : '',
    [booking]
  );

  useEffect(() => {
    if (!processing || method !== 'mpesa' || !booking?.bookingId) return undefined;
    let cancelled = false;
    let timeoutId;
    const startedAt = Date.now();
    const poll = async () => {
      if (cancelled) return;
      const elapsed = Math.floor((Date.now() - startedAt) / 1000);
      const remaining = Math.max(0, 120 - elapsed);
      setCountdown(remaining);
      if (remaining === 0) {
        setProcessing(false);
        setStatusType('error');
        setStatus('Payment confirmation timed out. Please try again.');
        return;
      }

      try {
        const response = await apiClient.get(`/api/v1/payments/${encodeURIComponent(booking.bookingId)}`);
        const paymentStatus = response.data?.data?.status;
        if (paymentStatus === 'succeeded') {
          setProcessing(false);
          setStatusType('success');
          setStatus(`Payment confirmed${response.data.data.transactionId ? ` · ${response.data.data.transactionId}` : ''}.`);
          try {
            localStorage.removeItem('pendingBookingData');
          } catch (error) {
            console.error('Unable to clear pending booking after M-Pesa payment.', error);
          }
          return;
        }
        if (paymentStatus === 'failed' || paymentStatus === 'cancelled') {
          setProcessing(false);
          setStatusType('error');
          setStatus('The payment was not completed. Please try again.');
          return;
        }
        setStatus(`Waiting for M-Pesa confirmation · ${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, '0')}`);
      } catch (error) {
        console.error('Unable to check M-Pesa payment status.', error);
        setStatus('Waiting for payment confirmation. We could not refresh the status just now.');
      }

      if (!cancelled) timeoutId = window.setTimeout(poll, 3000);
    };

    timeoutId = window.setTimeout(poll, 2500);
    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [booking, method, processing]);

  const closeCheckout = () => navigate('/booking');

  const handleSubmit = async (event) => {
    event.preventDefault();
    setStatus('');
    setStatusType('');

    if (method === 'mpesa') {
      if (!/^(\+?254|0)[17]\d{8}$/.test(phone.trim())) {
        setStatusType('error');
        setStatus('Enter a valid Kenyan number, for example 0712345678.');
        return;
      }
      setProcessing(true);
      setCountdown(120);
      setStatus('Sending an M-Pesa payment request…');
      try {
        const response = await apiClient.post('/api/v1/payments/initialize', {
          phoneNumber: phone.trim(),
          bookingId: booking.bookingId
        });
        if (!response.data?.success) {
          throw new Error(response.data?.message || 'Payment initiation failed.');
        }
        setStatus(`Approve the payment request on ${phone.trim()}.`);
      } catch (error) {
        console.error('Unable to initiate M-Pesa payment.', error);
        setProcessing(false);
        setStatusType('error');
        setStatus(error.response?.data?.detail || error.response?.data?.message || error.message || 'Unable to start M-Pesa payment. Please try again.');
      }
      return;
    }

    setStatusType('error');
    setStatus('This payment method is not connected yet. No payment was taken.');
  };

  const finishCheckout = () => navigate('/booking?payment=success');

  if (!booking?.bookingId || !booking?.destinationName) {
    return (
      <main className="checkout-page page-wrap">
        <section className="checkout-empty">
          <span className="eyebrow">Secure checkout</span>
          <h1>No trip is ready to book</h1>
          <p>Choose a destination first and we’ll bring your journey details here.</p>
          <Link to="/booking" className="button button-gold">Explore journeys</Link>
        </section>
      </main>
    );
  }

  const success = statusType === 'success';
  return (
    <main className="checkout-page page-wrap">
      <motion.section
        className="checkout-card"
        initial={reduceMotion ? false : { opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={reduceMotion ? { duration: 0 } : { duration: 0.3 }}
        aria-labelledby="checkout-title"
      >
        <header className="checkout-header">
          <Link to="/booking" className="checkout-back"><ArrowLeft size={17} /> Back to journeys</Link>
          <button type="button" className="icon-button checkout-close" aria-label="Close checkout" onClick={closeCheckout}>
            <X size={18} />
          </button>
          <div className="checkout-brand">
            <img src="/images/logo.png" alt="" onError={handleImageError} />
            <div><span className="eyebrow">BlueMoon Travels</span><h1 id="checkout-title">Secure checkout</h1></div>
          </div>
        </header>

        <section className="checkout-summary" aria-label="Booking summary">
          <div className="checkout-summary-top">
            <span className="eyebrow">Your journey</span>
            <span className="secure-label"><LockKeyhole size={13} /> Secure</span>
          </div>
          <h2>{booking.destinationName}</h2>
          <div className="checkout-summary-details">
            <span>{booking.numberOfTravelers || 1} traveller{Number(booking.numberOfTravelers) === 1 ? '' : 's'}</span>
            <span>{[booking.startDate, booking.endDate].filter(Boolean).join(' – ')}</span>
          </div>
          <div className="checkout-total"><span>Total amount</span><strong>{formattedAmount}</strong></div>
        </section>

        <div className="payment-tabs" role="tablist" aria-label="Choose a payment method">
          {paymentMethods.map(({ id, label, Icon, available }) => (
            <button
              type="button"
              role="tab"
              aria-selected={method === id}
              key={id}
              className={`payment-tab${method === id ? ' active' : ''}`}
              disabled={!available}
              onClick={() => {
                if (!processing && available) {
                  setMethod(id);
                  setStatus('');
                  setStatusType('');
                }
              }}
            >
              <Icon size={16} /><span>{label}</span>
            </button>
          ))}
        </div>

        <form className="payment-form" onSubmit={handleSubmit} noValidate>
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={method}
              className="payment-panel"
              role="tabpanel"
              initial={reduceMotion ? false : { opacity: 0, y: 5 }}
              animate={{ opacity: 1, y: 0 }}
              exit={reduceMotion ? undefined : { opacity: 0, y: -4 }}
              transition={{ duration: reduceMotion ? 0 : 0.18 }}
            >
              {method === 'mpesa' ? (
                <div className="form-field">
                  <label htmlFor="mpesaPhoneNumber">M-Pesa phone number</label>
                  <input
                    id="mpesaPhoneNumber"
                    name="mpesaPhoneNumber"
                    type="tel"
                    inputMode="tel"
                    autoComplete="tel"
                    placeholder="+254 712 345 678"
                    value={phone}
                    onChange={(event) => setPhone(event.target.value)}
                    disabled={processing}
                  />
                  <p className="field-note">Payment provider setup is pending. No payment request will be sent until PayHero is configured.</p>
                </div>
              ) : (
                <p className="field-note">This payment method is unavailable until a provider is configured.</p>
              )}
            </motion.div>
          </AnimatePresence>

          <p className={`payment-status${status ? ` ${statusType}` : ''}`} role="status" aria-live="polite">
            {status && success && <Check size={16} />}
            {status || ' '}
          </p>
          {processing && method === 'mpesa' && <p className="polling-note">Time remaining: {Math.floor(countdown / 60)}:{String(countdown % 60).padStart(2, '0')}</p>}
          {success ? (
            <button type="button" className="button button-gold checkout-pay-button" onClick={finishCheckout}>
              Continue <ArrowLeft className="continue-arrow" size={17} />
            </button>
          ) : (
            <button type="submit" className="button button-gold checkout-pay-button" disabled={processing || method !== 'mpesa'}>
              {processing ? 'Processing…' : <> <LockKeyhole size={16} /> Pay {formattedAmount}</>}
            </button>
          )}
        </form>
        <p className="checkout-footnote">Your booking is prepared securely. Payment details are never stored on this device.</p>
      </motion.section>
    </main>
  );
}
