import { ArrowRight, ArrowUpRight, Mail, MapPin, Phone, ShieldAlert } from 'lucide-react'
import { motion } from 'framer-motion'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Notice, PageIntro } from '../components/States'
import { api } from '../services/api'
import founderPhoto from '../../../public/founderphoto.jpeg'

function StoryRow({ number, eyebrow, title, image, alt, shape, reverse = false, badge, children }) {
  const [imageUnavailable, setImageUnavailable] = useState(false)

  return (
    <motion.section
      className={`about-story-row${reverse ? ' about-story-row--reverse' : ''}`}
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.25 }}
      transition={{ duration: 0.65, ease: 'easeOut' }}
    >
      <div className={`about-story-visual about-story-visual--${shape} group`}>
        <span className="about-story-glow" aria-hidden="true" />
        <div className={`about-story-frame about-story-frame--${shape}`}>
          {imageUnavailable
            ? <div className="about-story-fallback"><span>BLUEMOON TRAVELS</span></div>
            : <img src={image} alt={alt} loading="lazy" onError={() => setImageUnavailable(true)} />}
          {badge && <span className="about-founder-badge">{badge}</span>}
        </div>
      </div>
      <div className="about-story-copy">
        <span className="eyebrow">{number ? `${number} — ` : ''}{eyebrow}</span>
        <h2>{title}</h2>
        {children}
      </div>
    </motion.section>
  )
}

export function AboutPage() {
  return (
    <div className="page-wrap info-page about-page">
      <PageIntro eyebrow="OUR STORY" title={<>A little more <em>meaning.</em></>}>
        Rooted in Eldoret, Kenya, BlueMoon brings thoughtful planning and a local point of view to journeys close to home and around the world.
      </PageIntro>
      <div className="about-story-list">
        <StoryRow
          eyebrow="MEET THE FOUNDER"
          title={<>Every destination begins with a <em>story.</em></>}
          image={founderPhoto}
          alt="Max Njuguna, founder and curator of BlueMoon Travels"
          shape="founder"
          badge="Max Njuguna · Founder & Curator"
        >
          <p>I’m Max Njuguna, founder of BlueMoon Travels. I started the company with a simple belief: planning a meaningful trip should feel as considered as the journey itself.</p>
          <p>Too often, putting together a safari, a quiet stretch of coast, or an overseas escape means juggling scattered details and uncertain prices. BlueMoon brings those pieces together with clear information, seamless digital planning, and hand-picked journeys.</p>
          <p>Rooted in Kenya and curious about the wider world, we pair local perspective with carefully selected international escapes—so travellers can spend less time coordinating and more time looking forward to the moments that stay.</p>
        </StoryRow>

        <StoryRow
          number="01"
          eyebrow="THE SPARK"
          title={<>A better way to <em>begin.</em></>}
          image="/assets/images/catalog/maasai-mara-safari.webp"
          alt="Golden light over the Maasai Mara savanna"
          shape="spark"
          reverse
        >
          <p>The idea was simple: booking a dream escape across Kenya or abroad should feel as inspiring as the trip itself. We set out to make the first step clear, considered, and full of possibility.</p>
        </StoryRow>

        <StoryRow
          number="02"
          eyebrow="ROOTED IN KENYA"
          title={<>A home ground with <em>endless horizons.</em></>}
          image="/assets/images/catalog/diani-beach-holiday.webp"
          alt="Indian Ocean coastline at Diani Beach"
          shape="kenya"
        >
          <p>We began with 25 hand-picked Kenyan gems—from the Mara plains and northern frontiers to the easy rhythm of the coast. Each one is chosen to make the variety and depth of home easier to discover.</p>
        </StoryRow>

        <StoryRow
          number="03"
          eyebrow="GOING GLOBAL"
          title={<>The world, thoughtfully <em>within reach.</em></>}
          image="/assets/images/catalog/santorini-sunset-escape.webp"
          alt="Whitewashed Santorini buildings above the Aegean Sea"
          shape="global"
          reverse
        >
          <p>Our horizons now reach 25 curated international escapes, with transparent USD pricing and clear inclusions. From a city break to an island pause, the details are there before you go.</p>
        </StoryRow>

        <StoryRow
          number="04"
          eyebrow="THE BLUEMOON STANDARD"
          title={<>Thoughtful details, from first click to <em>return flight.</em></>}
          image="/assets/images/catalog/seychelles-island-escape.webp"
          alt="A quiet tropical coastline at a Seychelles island resort"
          shape="standard"
        >
          <p>Seamless booking, M-Pesa &amp; card readiness, and personal concierge support from your first click to the return flight.</p>
        </StoryRow>
      </div>

      <section className="about-location-strip" aria-label="BlueMoon Travels contact information">
        <div className="about-location-details">
          <span className="eyebrow">ROOTED IN ELDORET, KENYA</span>
          <div className="about-location-links">
            <span><MapPin size={16} /> Eldoret, Kenya</span>
            <a href="tel:+254703161031"><Phone size={16} /> +254 (703) 161-031</a>
            <a href="mailto:info@bluemoonjourneys.com"><Mail size={16} /> info@bluemoonjourneys.com</a>
          </div>
        </div>
        <Link className="button button-gold" to="/gallery">Explore 50 Curated Journeys <ArrowRight size={16} /></Link>
      </section>
    </div>
  )
}

export function ContactPage() {
  const [sending, setSending] = useState(false)
  const [submitted, setSubmitted] = useState(false)
  const [error, setError] = useState('')

  async function sendEnquiry(event) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    setSending(true)
    setError('')
    try {
      await api.createContactMessage({
        name: form.get('name'),
        email: form.get('email'),
        message: form.get('message'),
      })
      setSubmitted(true)
      formElement.reset()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="page-wrap contact-page">
      <PageIntro eyebrow="LET’S TALK TRAVEL" title={<>Start with a <em>hello.</em></>}>
        Tell us a little about the journey you have in mind. Our team can help with destination availability, package details, and the next step.
      </PageIntro>
      <div className="contact-layout">
        <div className="contact-details">
          <span className="eyebrow">REACH BLUE MOON</span>
          <a href="mailto:info@bluemoonjourneys.com"><Mail size={18} /><span><small>Email</small>info@bluemoonjourneys.com</span></a>
          <a href="tel:+254703161031"><Phone size={18} /><span><small>Call</small>+254 (703) 161-031</span></a>
          <div><MapPin size={18} /><span><small>Find us</small>Eldoret, Kenya</span></div>
          <div className="contact-assurance"><ShieldAlert size={18} /><p>We’ll confirm package details and payment options with you. No enquiry submitted here is treated as a booking.</p></div>
        </div>
        <form className="booking-form contact-form" onSubmit={sendEnquiry}>
          <div className="form-heading"><span className="eyebrow">YOUR NOTE</span><h2>What would you love to explore?</h2></div>
          <label className="form-field"><span>Your name</span><input name="name" autoComplete="name" required /></label>
          <label className="form-field"><span>Email address</span><input name="email" type="email" autoComplete="email" required /></label>
          <label className="form-field"><span>Your message</span><textarea name="message" rows="5" minLength="10" required placeholder="A place, a date, a feeling — start anywhere." /></label>
          <button type="submit" className="button button-gold" disabled={sending}>{sending ? 'Sending…' : 'Send enquiry'} <ArrowUpRight size={16} /></button>
          {error && <Notice tone="error">{error}</Notice>}
          {submitted && <Notice tone="info">Your enquiry was received. This is not a booking confirmation.</Notice>}
          <p className="form-note">Your message is sent to BlueMoon Travels for follow-up. It is not a booking confirmation.</p>
        </form>
      </div>
    </div>
  )
}

export function BookingsPage() {
  return (
    <div className="page-wrap account-page">
      <PageIntro eyebrow="YOUR TRAVEL PLANS" title={<>Your journeys, <em>all in one place.</em></>}>
        The API supports customer accounts and user-scoped bookings. The customer sign-in interface is still being connected to this page.
      </PageIntro>
      <div className="account-notice">
        <ShieldAlert size={24} />
        <div>
          <h2>Sign-in is required to view bookings.</h2>
          <p>Your booking information is only available to your authenticated account. This page does not display unscoped booking records.</p>
          <Notice tone="info">Your booking data is not requested or displayed on this page.</Notice>
          <Link className="button button-outline" to="/contact">Contact BlueMoon Travels <ArrowUpRight size={16} /></Link>
        </div>
      </div>
    </div>
  )
}

export function ProfilePage() {
  return (
    <div className="page-wrap account-page">
      <PageIntro eyebrow="YOUR BLUE MOON" title={<>Make this space <em>yours.</em></>}>
        Secure customer account APIs are available; the profile interface is still being connected to them.
      </PageIntro>
      <div className="account-notice">
        <ShieldAlert size={24} />
        <div>
          <h2>Account sign-in isn’t available in this interface yet.</h2>
          <p>The backend supports Supabase Auth, but this page does not collect or store account credentials.</p>
          <Link className="button button-outline" to="/contact">Ask us a question <ArrowUpRight size={16} /></Link>
        </div>
      </div>
    </div>
  )
}

export function NotFoundPage() {
  return (
    <div className="page-wrap not-found-page">
      <span className="eyebrow">THE MAP ENDS HERE</span>
      <h1>This path is still <em>unwritten.</em></h1>
      <Link to="/" className="button button-gold">Back to the beginning <ArrowUpRight size={16} /></Link>
    </div>
  )
}
