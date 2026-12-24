import { lazy, Suspense } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { Route, Routes, useLocation } from 'react-router-dom'
import { SpeedInsights } from '@vercel/speed-insights/react'
import SiteLayout from './components/SiteLayout'
import { LoadingState } from './components/States'

const HomePage = lazy(() => import('./pages/HomePage'))
const GalleryPage = lazy(() => import('./pages/GalleryPage'))
const PackagesPage = lazy(() => import('./pages/PackagesPage'))
const BookingPage = lazy(() => import('./pages/BookingPage'))
const PaymentPage = lazy(() => import('./pages/PaymentPage'))
const ConfirmationPage = lazy(() => import('./pages/ConfirmationPage'))
const AboutPage = lazy(() => import('./pages/InformationPages').then((module) => ({ default: module.AboutPage })))
const ContactPage = lazy(() => import('./pages/InformationPages').then((module) => ({ default: module.ContactPage })))
const BookingsPage = lazy(() => import('./pages/InformationPages').then((module) => ({ default: module.BookingsPage })))
const ProfilePage = lazy(() => import('./pages/InformationPages').then((module) => ({ default: module.ProfilePage })))
const NotFoundPage = lazy(() => import('./pages/InformationPages').then((module) => ({ default: module.NotFoundPage })))

function PageMotion({ children }) {
  const reducedMotion = useReducedMotion()
  return (
    <motion.div
      className="route-page"
      initial={{ opacity: 0, y: reducedMotion ? 0 : 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: reducedMotion ? 0 : -6 }}
      transition={{ duration: reducedMotion ? 0 : 0.2 }}
    >
      {children}
    </motion.div>
  )
}

export default function App() {
  const location = useLocation()
  return (
    <>
      <AnimatePresence mode="wait" initial={false}>
        <Routes location={location} key={location.pathname}>
          <Route element={<SiteLayout />}>
            <Route index element={<PageMotion><Suspense fallback={<LoadingState />}><HomePage /></Suspense></PageMotion>} />
            <Route path="gallery" element={<PageMotion><Suspense fallback={<LoadingState />}><GalleryPage /></Suspense></PageMotion>} />
            <Route path="packages" element={<PageMotion><Suspense fallback={<LoadingState />}><PackagesPage /></Suspense></PageMotion>} />
            <Route path="booking" element={<PageMotion><Suspense fallback={<LoadingState />}><BookingPage /></Suspense></PageMotion>} />
            <Route path="payment" element={<PageMotion><Suspense fallback={<LoadingState />}><PaymentPage /></Suspense></PageMotion>} />
            <Route path="booking/success" element={<PageMotion><Suspense fallback={<LoadingState />}><ConfirmationPage /></Suspense></PageMotion>} />
            <Route path="about" element={<PageMotion><Suspense fallback={<LoadingState />}><AboutPage /></Suspense></PageMotion>} />
            <Route path="contact" element={<PageMotion><Suspense fallback={<LoadingState />}><ContactPage /></Suspense></PageMotion>} />
            <Route path="bookings" element={<PageMotion><Suspense fallback={<LoadingState />}><BookingsPage /></Suspense></PageMotion>} />
            <Route path="profile" element={<PageMotion><Suspense fallback={<LoadingState />}><ProfilePage /></Suspense></PageMotion>} />
            <Route path="*" element={<PageMotion><Suspense fallback={<LoadingState />}><NotFoundPage /></Suspense></PageMotion>} />
          </Route>
        </Routes>
      </AnimatePresence>
      <SpeedInsights />
    </>
  )
}
