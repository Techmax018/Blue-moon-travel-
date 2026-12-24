import { ArrowUpRight, Clock3, MapPin } from 'lucide-react'
import { Link } from 'react-router-dom'
import { usePackages } from '../hooks/usePackages'
import { Notice, PageIntro } from '../components/States'
import { formatMoney } from '../services/api'

export default function PackagesPage() {
  const { packages, loading, source, error, reload } = usePackages()

  return (
    <div className="page-wrap">
      <PageIntro eyebrow="JOURNEYS, NOT CHECKLISTS" title={<>A good place to <em>begin.</em></>}>
        Browse the journeys currently published in our travel catalogue. Sample listings, indicative prices, and illustrative photos are clearly marked and must be confirmed with BlueMoon.
      </PageIntro>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      {!loading && packages.some((item) => item.isSample) && (
        <p className="sample-notice" role="note">
          Sample itineraries and prices are for illustration only. These listings are enquiry-only, not confirmed offers or bookings; confirm availability and final pricing with our team.
        </p>
      )}
      {loading && <div className="loading-state" role="status">Gathering journey details…</div>}
      {!loading && source === 'api' && packages.length === 0 && (
        <div className="empty-panel">
          <span className="eyebrow">CATALOGUE UPDATE</span>
          <h2>No priced packages are published yet.</h2>
          <p>Our team can help you explore options while the online catalogue is being updated.</p>
          <a className="button button-outline" href="mailto:info@bluemoonjourneys.com?subject=Travel%20package%20enquiry">Ask our team</a>
        </div>
      )}
      {!loading && source !== 'api' && (
        <div className="empty-panel">
          <span className="eyebrow">CATALOGUE UNAVAILABLE</span>
          <h2>Let’s plan this together.</h2>
          <p>We can’t display package prices without current catalogue data. Contact our team for an up-to-date quote.</p>
          <a className="button button-outline" href="mailto:info@bluemoonjourneys.com?subject=Travel%20package%20enquiry">Ask our team</a>
        </div>
      )}
      {!loading && packages.length > 0 && (
        <div className="package-grid">
          {packages.map((item) => (
            <article className="package-card" key={item.id}>
              <Link className="package-image" to={`/booking?destination=${encodeURIComponent(item.id)}`}>
                <img
                  src={item.image}
                  alt={item.isSample ? `Illustrative travel photo for ${item.name}` : item.name}
                  loading="lazy"
                />
                <span className="package-category">{item.category}</span>
                {item.isSample && <span className="sample-badge">SAMPLE</span>}
              </Link>
              <div className="package-body">
                <span className="package-region"><MapPin size={14} />{item.region || 'BlueMoon collection'}</span>
                <h2>{item.name}</h2>
                <p>{item.description || 'A journey from the current BlueMoon destination catalogue.'}</p>
                <div className="package-meta">
                  <span><Clock3 size={14} />{item.duration} days</span>
                  <strong>
                    {item.isSample
                      ? `Indicative ${formatMoney(item.price, item.currency)}`
                      : item.currency
                      ? formatMoney(item.price, item.currency)
                      : <>{item.price.toLocaleString()} <small>catalogue amount · currency not specified</small></>}
                  </strong>
                </div>
                <Link className="text-link" to={`/booking?destination=${encodeURIComponent(item.id)}`}>Enquire about this journey <ArrowUpRight size={15} /></Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
