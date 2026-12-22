import { ArrowUpRight, Mail, MapPin, Phone, ShieldAlert } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Notice, PageIntro } from '../components/States'
import { api } from '../services/api'

export function AboutPage() {
  return (
    <div className="page-wrap info-page">
      <PageIntro eyebrow="OUR STORY" title={<>A little more <em>meaning.</em></>}>
        BlueMoonJourneys is here to make it easier to discover the places, people, and moments that make a journey your own.
      </PageIntro>
      <div className="about-editorial">
        <img src="/assets/images/Adventure%20Trails.jpg" alt="A trail through a wide open landscape" />
        <div>
          <span className="eyebrow">ROOTED IN ELDORET, KENYA</span>
          <h2>Every trip should feel as <em>unique as you are.</em></h2>
          <p>Our passion is to craft personalized adventures that lead you to discover remarkable landscapes and immerse yourself in diverse cultures. We believe the best travel starts with listening—to what you love, how you like to move, and what you hope to remember.</p>
          <p>From Kenya’s open horizons to the cities and coastlines beyond, we’re here to help turn your travel dreams into a thoughtful plan.</p>
          <Link className="text-link" to="/contact">Tell us what you’re dreaming of <ArrowUpRight size={16} /></Link>
        </div>
      </div>
      <section className="about-values">
        <article><span>01</span><h3>Curiosity first</h3><p>We start with the traveller, not a template.</p></article>
        <article><span>02</span><h3>Considered details</h3><p>Good planning makes room for the unexpected.</p></article>
        <article><span>03</span><h3>Open horizons</h3><p>Local experiences and faraway places belong in the same story.</p></article>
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
