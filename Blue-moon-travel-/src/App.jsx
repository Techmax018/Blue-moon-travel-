import { useCallback, useEffect } from 'react';
import { BrowserRouter, Link, Route, Routes, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import Navbar from './components/Navbar';
import MobileDock from './components/MobileDock';
import BentoHome from './components/BentoHome';
import SwipeDeck from './components/SwipeDeck';
import BookingGrid from './components/BookingGrid';
import PaymentModal from './components/PaymentModal';
import AccountPage from './pages/AccountPage';
import { DestinationDetail, GalleryPage, SavedPage } from './pages/UtilityPages';
import {
  clearBookingIdempotencyKey,
  createBooking,
  getBookingIdempotencyKey
} from './api/bookings';
import { useAuth, AuthProvider } from './context/AuthContext';

function ScrollRestoration() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

function BookingPage({ onBook }) {
  const [searchParams] = useSearchParams();
  return (
    <>
      <SwipeDeck onBook={onBook} />
      <div className="desktop-booking">
        <BookingGrid
          query={searchParams.get('q') || ''}
          initialCategory={searchParams.get('category') || 'all'}
          initialDestination={searchParams.get('dest') || ''}
        />
      </div>
    </>
  );
}

function AppContent() {
  const navigate = useNavigate();
  const { user, accessToken } = useAuth();

  const startBooking = useCallback((destination) => {
    let idempotencyKey;
    try {
      idempotencyKey = getBookingIdempotencyKey(destination.id);
      if (!user || !accessToken) {
        sessionStorage.setItem('pendingDestinationId', destination.id);
      }
    } catch (error) {
      console.error('Unable to prepare the booking request.', error);
      window.alert(error.message);
      return;
    }

    if (!user || !accessToken) {
      navigate('/profile');
      return;
    }

    createBooking(destination, accessToken, idempotencyKey)
      .then((bookingData) => {
        localStorage.setItem('pendingBookingData', JSON.stringify(bookingData));
        clearBookingIdempotencyKey(destination.id);
        navigate('/payment');
      })
      .catch((error) => {
        console.error('Unable to create the booking.', error);
        window.alert(error.response?.data?.detail || 'We could not create your booking. Please try again.');
      });
  }, [accessToken, navigate, user]);

  return (
    <AppProvider>
      <div className="app-shell">
        <ScrollRestoration />
        <Navbar />
        <Routes>
          <Route path="/" element={<BentoHome onBook={startBooking} />} />
          <Route path="/booking" element={<BookingPage onBook={startBooking} />} />
          <Route path="/gallery" element={<GalleryPage onBook={startBooking} />} />
          <Route path="/payment" element={<PaymentModal />} />
          <Route path="/saved" element={<SavedPage />} />
          <Route path="/profile" element={<AccountPage />} />
          <Route path="/account" element={<AccountPage />} />
          <Route path="/destinations/:id" element={<DestinationDetail onBook={startBooking} />} />
          <Route path="*" element={<main className="not-found page-wrap"><h1>This page has drifted off course.</h1><Link className="button button-gold" to="/">Return to BlueMoon</Link></main>} />
        </Routes>
        <footer className="site-footer">
          <Link to="/" className="footer-brand">BlueMoon<strong>Travels</strong></Link>
          <span>Thoughtful journeys. Lasting memories.</span>
          <span>© {new Date().getFullYear()} BlueMoon Travels</span>
        </footer>
        <MobileDock />
      </div>
    </AppProvider>
  );
}

function AppRoutes() {
  return (
    <AuthProvider>
      <AppProvider>
        <AppContent />
      </AppProvider>
    </AuthProvider>
  );
}

export default function App() {
  return (
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AppRoutes />
    </BrowserRouter>
  );
}
