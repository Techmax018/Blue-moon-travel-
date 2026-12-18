/**
 * BlueMoon Travels — scripts.js
 *
 * Modules (in order):
 *   1.  Preloader
 *   2.  Footer year
 *   3.  Header scroll state
 *   4.  Hamburger menu
 *   5.  Active nav highlighting
 *   6.  Smooth scroll with header offset
 *   7.  Scroll-to-top button
 *   8.  Scroll animations (IntersectionObserver)
 *   9.  Testimonial carousel
 *   10. Gallery — category filters
 *   11. Gallery — hover / touch-active reveals
 *   12. Gallery — lightbox (keyboard + swipe + escape)
 *   13. Newsletter form
 *   14. Hero video fallback
 */

/* ============================================================
   HELPERS
   ============================================================ */
const $ = (sel, ctx = document) => ctx.querySelector(sel);
const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));

/** Dispatch a custom event on an element */
function emit(el, name, detail = {}) {
  el.dispatchEvent(new CustomEvent(name, { bubbles: true, detail }));
}


document.addEventListener('DOMContentLoaded', () => {

  /* ============================================================
     1. PRELOADER
     Animates progress bar, then fades out when page is ready.
     Hard timeout ensures it never blocks the UI.
  ============================================================ */
  const preloader = $('#bm-preloader');
  const bar       = $('#preloader-bar');

  function hidePreloader() {
    if (!preloader) return;
    preloader.classList.add('hidden');
    // Once transition ends, remove from DOM entirely
    preloader.addEventListener('transitionend', () => {
      if (preloader.parentNode) preloader.parentNode.removeChild(preloader);
    }, { once: true });
    document.body.style.overflow = '';
  }

  if (preloader && bar) {
    // Prevent background scroll while loading
    document.body.style.overflow = 'hidden';

    // Animate progress bar in steps
    let progress = 0;
    const steps = [
      { target: 30,  delay: 80  },
      { target: 60,  delay: 220 },
      { target: 85,  delay: 420 },
      { target: 100, delay: 650 },
    ];

    steps.forEach(({ target, delay }) => {
      setTimeout(() => {
        progress = target;
        bar.style.width = progress + '%';
        if (bar.parentElement)
          bar.parentElement.setAttribute('aria-valuenow', progress);
      }, delay);
    });

    // Hide after bar completes + small pause for elegance
    const hideDelay = 650 + 300; // last step delay + visual pause
    const hideTimer = setTimeout(hidePreloader, hideDelay);

    // Hard safety timeout — never block UI for more than 3 s
    const safetyTimer = setTimeout(hidePreloader, 3000);

    // Also hide as soon as window load fires (whichever comes first)
    window.addEventListener('load', () => {
      clearTimeout(hideTimer);
      clearTimeout(safetyTimer);
      // Small pause so progress bar hits 100% visually
      setTimeout(hidePreloader, 300);
    }, { once: true });

  } else {
    // No preloader markup — ensure scroll is free
    document.body.style.overflow = '';
  }


  /* ============================================================
     2. FOOTER YEAR
  ============================================================ */
  const yearEl = $('#footer-year');
  if (yearEl) yearEl.textContent = new Date().getFullYear();


  /* ============================================================
     3. HEADER — scroll state
  ============================================================ */
  const siteHeader = $('#site-header');

  function updateHeaderState() {
    if (!siteHeader) return;
    siteHeader.classList.toggle('scrolled', window.scrollY > 60);
  }
  window.addEventListener('scroll', updateHeaderState, { passive: true });
  updateHeaderState();


  /* ============================================================
     4. HAMBURGER MENU
  ============================================================ */
  const hamburgerBtn = $('#hamburger-menu');
  const navbar       = $('#navbar');
  const navLinks     = $$('.nav-link');

  function closeMenu() {
    if (!navbar || !hamburgerBtn) return;
    navbar.classList.remove('active');
    hamburgerBtn.classList.remove('active');
    hamburgerBtn.setAttribute('aria-expanded', 'false');
  }

  if (hamburgerBtn && navbar) {
    hamburgerBtn.addEventListener('click', () => {
      const isOpen = navbar.classList.toggle('active');
      hamburgerBtn.classList.toggle('active', isOpen);
      hamburgerBtn.setAttribute('aria-expanded', String(isOpen));
    });

    // Close on nav link click
    navLinks.forEach(link => link.addEventListener('click', closeMenu));

    // Close on Escape
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && navbar.classList.contains('active')) {
        closeMenu();
        hamburgerBtn.focus();
      }
    });

    // Close on outside click
    document.addEventListener('click', e => {
      if (navbar.classList.contains('active') &&
          !navbar.contains(e.target) &&
          !hamburgerBtn.contains(e.target)) {
        closeMenu();
      }
    });
  }


  /* ============================================================
     5. ACTIVE NAV LINK — highlight section in view
  ============================================================ */
  const sections = $$('section[id]');

  function updateActiveNav() {
    const scrollY = window.scrollY + 110;
    let currentId = '';
    sections.forEach(sec => {
      if (sec.offsetTop <= scrollY) currentId = sec.id;
    });
    navLinks.forEach(link => {
      const target = link.dataset.section || '';
      link.classList.toggle('active', target !== '' && target === currentId);
    });
  }
  window.addEventListener('scroll', updateActiveNav, { passive: true });
  updateActiveNav();


  /* ============================================================
     6. SMOOTH SCROLL — anchor links with sticky header offset
  ============================================================ */
  $$('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', e => {
      const id = anchor.getAttribute('href').slice(1);
      if (!id) return;
      const target = document.getElementById(id);
      if (!target) return;
      e.preventDefault();
      const headerH = parseInt(
        getComputedStyle(document.documentElement).getPropertyValue('--header-h'),
        10
      ) || 72;
      const top = target.getBoundingClientRect().top + window.scrollY - headerH - 8;
      window.scrollTo({ top, behavior: 'smooth' });
    });
  });


  /* ============================================================
     7. SCROLL-TO-TOP BUTTON
  ============================================================ */
  const scrollTopBtn = $('#scrollToTopBtn');

  function updateScrollBtn() {
    if (!scrollTopBtn) return;
    scrollTopBtn.classList.toggle('visible', window.scrollY > 400);
  }
  if (scrollTopBtn) {
    window.addEventListener('scroll', updateScrollBtn, { passive: true });
    scrollTopBtn.addEventListener('click', () =>
      window.scrollTo({ top: 0, behavior: 'smooth' })
    );
    updateScrollBtn();
  }


  /* ============================================================
     8. SCROLL ANIMATIONS — IntersectionObserver
     Handles .fade-up (new) and .animate-on-scroll (legacy).
  ============================================================ */
  const animTargets = $$('.fade-up, .animate-on-scroll');

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver((entries, obs) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          obs.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -55px 0px', threshold: 0.07 });

    animTargets.forEach(el => {
      // Hero content animates via CSS keyframes — skip
      if (!el.closest('.hero-section')) observer.observe(el);
    });
  } else {
    // Fallback for old browsers
    animTargets.forEach(el => el.classList.add('is-visible'));
  }


  /* ============================================================
     9. TESTIMONIAL CAROUSEL
     Autoplay every 5 s. Pauses on hover. Touch swipe support.
  ============================================================ */
  const testimonialItems = $$('.testimonial-item');
  const dots             = $$('.carousel-dots .dot');
  let   currentSlide     = 0;
  let   autoSlideTimer;
  const SLIDE_INTERVAL   = 5000;

  function showSlide(index) {
    testimonialItems.forEach((item, i) => item.classList.toggle('active', i === index));
    dots.forEach((dot, i) => {
      dot.classList.toggle('active', i === index);
      dot.setAttribute('aria-selected', String(i === index));
    });
  }

  function nextSlide() {
    currentSlide = (currentSlide + 1) % testimonialItems.length;
    showSlide(currentSlide);
  }

  function startAutoSlide() {
    clearInterval(autoSlideTimer);
    autoSlideTimer = setInterval(nextSlide, SLIDE_INTERVAL);
  }

  if (testimonialItems.length && dots.length) {
    showSlide(currentSlide);
    startAutoSlide();

    const container = $('.testimonials-carousel-container');
    if (container) {
      container.addEventListener('mouseenter', () => clearInterval(autoSlideTimer));
      container.addEventListener('mouseleave', startAutoSlide);

      // Touch swipe
      let tsX = 0;
      container.addEventListener('touchstart', e => { tsX = e.changedTouches[0].screenX; }, { passive: true });
      container.addEventListener('touchend', e => {
        const delta = e.changedTouches[0].screenX - tsX;
        if (Math.abs(delta) > 40) {
          currentSlide = delta < 0
            ? (currentSlide + 1) % testimonialItems.length
            : (currentSlide - 1 + testimonialItems.length) % testimonialItems.length;
          showSlide(currentSlide);
          startAutoSlide();
        }
      }, { passive: true });
    }

    dots.forEach(dot => {
      dot.addEventListener('click', e => {
        const idx = parseInt(e.currentTarget.dataset.slide, 10);
        if (!Number.isNaN(idx)) { currentSlide = idx; showSlide(currentSlide); startAutoSlide(); }
      });
      dot.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); dot.click(); }
      });
    });
  }


  /* ============================================================
     10. GALLERY — CATEGORY FILTERS
     Toggles .is-hidden / .is-visible-filter on gallery items.
     Uses a small transition delay so CSS scale/opacity plays.
  ============================================================ */
  const filterBtns  = $$('.gallery-filter-btn');
  const galleryGrid = $('#gallery-grid');
  const noResults   = $('#gallery-no-results');
  const galleryDeckProgress = $('#gallery-deck-progress');
  const galleryDeckHint = $('#gallery-deck-hint');
  const galleryPositions = Object.create(null);
  const galleryCategories = ['all', 'staycation', 'vacation', 'baycation', 'safaris', 'marine', 'city-tours'];
  let activeGalleryCategory = 'all';
  let galleryTouchStart = null;
  let suppressGalleryClick = false;

  function renderGalleryDeck(filter) {
    if (!galleryGrid) return;
    const items = $$('.gallery-item', galleryGrid);
    const visibleItems = items.filter(item => !item.classList.contains('is-hidden'));
    items.forEach(item => item.classList.remove('deck-active'));
    if (!visibleItems.length) {
      if (galleryDeckProgress) galleryDeckProgress.textContent = '0 / 0';
      return;
    }

    const position = Math.min(galleryPositions[filter] || 0, visibleItems.length - 1);
    galleryPositions[filter] = position;
    visibleItems[position].classList.add('deck-active');
    if (galleryDeckProgress) {
      galleryDeckProgress.textContent = `${position + 1} / ${visibleItems.length}`;
      galleryDeckProgress.setAttribute('aria-label', `Photo ${position + 1} of ${visibleItems.length}`);
    }
  }

  function applyFilter(filter) {
    if (!galleryGrid) return;
    activeGalleryCategory = filter;

    const items = $$('.gallery-item', galleryGrid);
    let visibleCount = 0;

    // Brief stagger per item for a smooth rearrangement feel
    items.forEach((item, i) => {
      const cat     = item.dataset.category || '';
      const matches = filter === 'all' || cat === filter;

      // Reset classes first
      item.classList.remove('is-hidden', 'is-visible-filter');

      if (matches) {
        visibleCount++;
        // Slight stagger — 30 ms per item, max 150 ms
        const delay = Math.min(i * 30, 150);
        setTimeout(() => item.classList.add('is-visible-filter'), delay);
      } else {
        item.classList.add('is-hidden');
      }
    });

    if (noResults) {
      noResults.style.display = visibleCount === 0 ? 'block' : 'none';
    }
    renderGalleryDeck(filter);
  }

  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const filter = btn.dataset.filter || 'all';
      filterBtns.forEach(b => {
        b.classList.toggle('active', b === btn);
        b.setAttribute('aria-pressed', String(b === btn));
      });
      applyFilter(filter);
      btn.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
    });

    // Keyboard activation
    btn.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); btn.click(); }
    });
  });

  // Initialise — all items visible
  if (galleryGrid) applyFilter('all');

  if (galleryGrid) {
    galleryGrid.addEventListener('touchstart', event => {
      if (!window.matchMedia('(max-width: 767px)').matches || event.target.closest('button, a')) return;
      const touch = event.changedTouches[0];
      galleryTouchStart = { x: touch.clientX, y: touch.clientY };
    }, { passive: true });
    galleryGrid.addEventListener('touchend', event => {
      if (!galleryTouchStart) return;
      const touch = event.changedTouches[0];
      const dx = touch.clientX - galleryTouchStart.x;
      const dy = touch.clientY - galleryTouchStart.y;
      galleryTouchStart = null;
      if (Math.max(Math.abs(dx), Math.abs(dy)) < 42) return;
      suppressGalleryClick = true;

      if (Math.abs(dx) > Math.abs(dy)) {
        const categoryIndex = galleryCategories.indexOf(activeGalleryCategory);
        const nextIndex = Math.max(0, Math.min(galleryCategories.length - 1, categoryIndex + (dx < 0 ? 1 : -1)));
        const nextFilter = galleryCategories[nextIndex];
        filterBtns.find(button => button.dataset.filter === nextFilter)?.click();
      } else {
        const visibleItems = $$('.gallery-item:not(.is-hidden)', galleryGrid);
        if (visibleItems.length > 1) {
          const currentPosition = galleryPositions[activeGalleryCategory] || 0;
          galleryPositions[activeGalleryCategory] = (currentPosition + (dy < 0 ? 1 : -1) + visibleItems.length) % visibleItems.length;
          renderGalleryDeck(activeGalleryCategory);
        }
      }

      galleryDeckHint?.classList.add('is-dismissed');
      window.setTimeout(() => { suppressGalleryClick = false; }, 500);
    }, { passive: true });
    galleryGrid.addEventListener('touchcancel', () => { galleryTouchStart = null; }, { passive: true });
  }
  window.setTimeout(() => galleryDeckHint?.classList.add('is-dismissed'), 6500);


  /* ============================================================
     11. GALLERY — TOUCH / MOBILE ACTIVE STATE
     On mobile, tap toggles .touch-active so the CSS reveal
     panel shows. A second tap triggers the lightbox.
     Tapping outside clears the active state.
  ============================================================ */
  const isTouchDevice = () =>
    window.matchMedia('(hover: none)').matches || 'ontouchstart' in window;

  let activeTouchItem = null;

  function clearTouchActive() {
    if (activeTouchItem) {
      activeTouchItem.classList.remove('touch-active');
      activeTouchItem = null;
    }
  }

  if (galleryGrid) {
    $$('.gallery-item', galleryGrid).forEach(item => {

      // Desktop hover — handled entirely by CSS.
      // For the lightbox trigger button (expand icon) on desktop:
      const expandBtn = $('.gallery-lightbox-trigger', item);
      if (expandBtn) {
        expandBtn.addEventListener('click', e => {
          e.stopPropagation();
          openLightbox(item);
        });
      }

      // Mobile / touch: first tap → show info, second tap → lightbox
      item.addEventListener('click', e => {
        if (suppressGalleryClick) {
          e.preventDefault();
          e.stopPropagation();
          suppressGalleryClick = false;
          return;
        }
        if (!isTouchDevice()) {
          // On non-touch, clicking the card body opens lightbox
          // (Book Now button has its own href, stopPropagation above)
          const bookBtn = e.target.closest('.btn-gallery-book');
          if (bookBtn) return; // let the link navigate
          openLightbox(item);
          return;
        }

        // Touch path
        const bookBtn = e.target.closest('.btn-gallery-book');
        if (bookBtn) return; // navigate to booking page

        if (item === activeTouchItem) {
          // Second tap — open lightbox
          openLightbox(item);
        } else {
          clearTouchActive();
          activeTouchItem = item;
          item.classList.add('touch-active');
        }
      });

      // Keyboard: Enter/Space opens lightbox directly
      item.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          openLightbox(item);
        }
      });
    });

    // Tap outside clears touch-active
    document.addEventListener('click', e => {
      if (activeTouchItem && !activeTouchItem.contains(e.target)) {
        clearTouchActive();
      }
    });
  }


  /* ============================================================
     12. GALLERY — LIGHTBOX
     Opens fullscreen viewer with keyboard nav, swipe, Escape.
  ============================================================ */
  const lightbox      = $('#gallery-lightbox');
  const lbImg         = $('#lightbox-img');
  const lbTitle       = $('#lightbox-title');
  const lbCat         = $('#lightbox-cat');
  const lbLoc         = $('#lightbox-loc');
  const lbBook        = $('#lightbox-book');
  const lbCounter     = $('#lightbox-counter');
  const lbClose       = $('#lightbox-close');
  const lbPrev        = $('#lightbox-prev');
  const lbNext        = $('#lightbox-next');
  const lbBackdrop    = lightbox ? lightbox.querySelector('.lightbox-backdrop') : null;

  // Collect all gallery items that are currently visible (not .is-hidden)
  function getVisibleItems() {
    if (!galleryGrid) return [];
    return $$('.gallery-item:not(.is-hidden)', galleryGrid);
  }

  let lbCurrentIndex = 0;

  function openLightbox(item) {
    if (!lightbox) return;

    const visItems = getVisibleItems();
    lbCurrentIndex = visItems.indexOf(item);
    if (lbCurrentIndex === -1) lbCurrentIndex = 0;

    renderLightboxSlide(lbCurrentIndex, visItems);

    lightbox.setAttribute('aria-hidden', 'false');
    lightbox.classList.add('is-open');
    document.body.style.overflow = 'hidden';

    // Focus close button for keyboard users
    if (lbClose) lbClose.focus();
  }

  function closeLightbox() {
    if (!lightbox) return;
    lightbox.classList.remove('is-open');
    lightbox.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
  }

  function renderLightboxSlide(index, items) {
    if (!items || !items.length) return;

    // Clamp index
    lbCurrentIndex = ((index % items.length) + items.length) % items.length;
    const item = items[lbCurrentIndex];

    const img   = $('.gallery-img', item);
    const dest  = item.dataset.dest || '';
    const title = item.dataset.title || '';
    const cat   = item.dataset.categoryLabel || item.dataset.category || '';
    const loc   = item.dataset.location || '';

    if (lbImg) {
      lbImg.classList.add('loading');
      lbImg.onload = () => lbImg.classList.remove('loading');
      lbImg.onerror = () => lbImg.classList.remove('loading');
      lbImg.src  = img ? img.src  : '';
      lbImg.alt  = img ? img.alt  : title;
    }

    if (lbTitle) lbTitle.textContent = title;
    if (lbCat)   lbCat.textContent   = cat;
    if (lbLoc)   lbLoc.textContent   = loc;
    if (lbBook) {
      lbBook.href = dest ? `booking.html?dest=${dest}` : 'booking.html';
    }
    if (lbCounter) {
      lbCounter.textContent = `${lbCurrentIndex + 1} / ${items.length}`;
    }

    // Show/hide nav arrows
    if (lbPrev) lbPrev.style.display = items.length > 1 ? '' : 'none';
    if (lbNext) lbNext.style.display = items.length > 1 ? '' : 'none';
  }

  function lightboxStep(dir) {
    const items = getVisibleItems();
    renderLightboxSlide(lbCurrentIndex + dir, items);
  }

  // Controls
  if (lbClose)   lbClose.addEventListener('click',   closeLightbox);
  if (lbPrev)    lbPrev.addEventListener('click',    () => lightboxStep(-1));
  if (lbNext)    lbNext.addEventListener('click',    () => lightboxStep(1));
  if (lbBackdrop) lbBackdrop.addEventListener('click', closeLightbox);

  // Keyboard navigation
  document.addEventListener('keydown', e => {
    if (!lightbox || !lightbox.classList.contains('is-open')) return;
    if (e.key === 'Escape')      closeLightbox();
    if (e.key === 'ArrowLeft')   lightboxStep(-1);
    if (e.key === 'ArrowRight')  lightboxStep(1);
  });

  // Touch swipe in lightbox
  if (lightbox) {
    let lbTouchStartX = 0;
    lightbox.addEventListener('touchstart', e => {
      lbTouchStartX = e.changedTouches[0].screenX;
    }, { passive: true });
    lightbox.addEventListener('touchend', e => {
      const delta = e.changedTouches[0].screenX - lbTouchStartX;
      if (Math.abs(delta) > 50) lightboxStep(delta < 0 ? 1 : -1);
    }, { passive: true });
  }


  /* ============================================================
     13. NEWSLETTER FORM
     Validates email, shows loading state, then success/error.
     No actual submission — integrates with whatever backend
     the project adds; replace the setTimeout stub with a fetch().
  ============================================================ */
  const newsletterForm = $('#newsletter-form');
  const newsletterMsg  = $('#newsletter-msg');
  const submitBtn      = newsletterForm
    ? newsletterForm.querySelector('.newsletter-submit')
    : null;

  if (newsletterForm) {
    newsletterForm.addEventListener('submit', async e => {
      e.preventDefault();
      if (!newsletterMsg || !submitBtn) return;

      const emailInput = newsletterForm.querySelector('#newsletter-email');
      const email      = emailInput ? emailInput.value.trim() : '';

      // Basic validation
      if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        newsletterMsg.textContent = 'Please enter a valid email address.';
        newsletterMsg.classList.add('error');
        if (emailInput) emailInput.focus();
        return;
      }

      newsletterMsg.textContent = '';
      newsletterMsg.classList.remove('error');
      submitBtn.classList.add('loading');
      submitBtn.disabled = true;

      try {
        // ── Replace this with a real fetch() when backend is ready ──
        await new Promise(resolve => setTimeout(resolve, 1200));

        newsletterMsg.textContent = "You're subscribed! Welcome to BlueMoon Travels.";
        newsletterMsg.classList.remove('error');
        newsletterForm.reset();
      } catch {
        newsletterMsg.textContent = 'Something went wrong. Please try again.';
        newsletterMsg.classList.add('error');
      } finally {
        submitBtn.classList.remove('loading');
        submitBtn.disabled = false;
      }
    });
  }


  /* ============================================================
     14. HERO VIDEO FALLBACK
     Hides video if playback fails so the poster image shows.
  ============================================================ */
  const heroVideo = $('#myVideo');
  if (heroVideo) {
    heroVideo.addEventListener('error', () => {
      heroVideo.style.display = 'none';
    });
  }


}); // end DOMContentLoaded
