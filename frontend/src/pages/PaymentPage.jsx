import { ArrowLeft, LockKeyhole, ShieldAlert } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { Notice, PageIntro } from '../components/States'

export default function PaymentPage() {
  const [params] = useSearchParams()
  const bookingReference = params.get('bookingId')

  return (
    <div className="page-wrap payment-page">
      <PageIntro eyebrow="SECURE CHECKOUT" title={<>Payment, <em>when everything is ready.</em></>}>
        BlueMoon will only accept payment after a booking is verified and the payment provider confirms the transaction.
      </PageIntro>
      <div className="checkout-layout">
        <section className="checkout-panel">
          <div className="form-heading"><span className="eyebrow">PAYMENT STATUS</span><h2>Checkout is not enabled yet.</h2></div>
          {bookingReference && <div className="review-row"><span>Booking reference</span><strong>{bookingReference}</strong></div>}
          <Notice tone="info">
            PayHero credentials and its verified callback contract have not been configured. No payment has been initiated or recorded.
          </Notice>
          <div className="unsupported-methods"><LockKeyhole size={17} /><span>Card, bank, and mobile-money payments remain unavailable until PayHero is configured on the backend.</span></div>
          <Link className="button button-outline" to="/booking"><ArrowLeft size={16} /> Return to travel enquiry</Link>
        </section>
        <aside className="booking-aside checkout-aside">
          <span className="eyebrow">PAYMENT, WITH CARE</span>
          <h2>We verify before we celebrate.</h2>
          <p>A payment redirect or browser message is never treated as proof of payment. Only a verified provider callback can confirm a transaction.</p>
          <div className="backend-requirement"><ShieldAlert size={17} /><span>Never share your card PIN or banking password with anyone.</span></div>
        </aside>
      </div>
    </div>
  )
}
