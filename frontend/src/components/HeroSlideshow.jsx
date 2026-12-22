import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import { inspirationDestinations } from '../data/inspiration'

const slides = [
  {
    ...inspirationDestinations.find((destination) => destination.name === 'Mount Kenya'),
    caption: 'Somewhere between the clouds and the earth.',
  },
  {
    ...inspirationDestinations.find((destination) => destination.name === 'Paris'),
    caption: 'Let the city write a new chapter.',
  },
  {
    ...inspirationDestinations.find((destination) => destination.name === 'Diani Beach'),
    caption: 'A little further from the everyday.',
  },
]

export default function HeroSlideshow({ children }) {
  const [activeIndex, setActiveIndex] = useState(0)
  const [paused, setPaused] = useState(false)
  const reducedMotion = useReducedMotion()
  const pointerStart = useRef(null)
  const resumeTimer = useRef(null)
  const hovering = useRef(false)
  const active = slides[activeIndex]

  useEffect(() => {
    slides.forEach(({ image }) => {
      const preload = new Image()
      preload.src = image
    })
  }, [])

  useEffect(() => {
    if (paused || reducedMotion) return undefined
    const timer = window.setInterval(() => {
      setActiveIndex((index) => (index + 1) % slides.length)
    }, 3000)
    return () => window.clearInterval(timer)
  }, [paused, reducedMotion])

  useEffect(() => () => window.clearTimeout(resumeTimer.current), [])

  function pauseForInteraction() {
    setPaused(true)
    window.clearTimeout(resumeTimer.current)
    resumeTimer.current = window.setTimeout(() => {
      setPaused(hovering.current)
    }, 3000)
  }

  function selectSlide(index) {
    pauseForInteraction()
    setActiveIndex(index)
  }

  function handleKeyDown(event) {
    if (event.key === 'ArrowRight') {
      event.preventDefault()
      selectSlide((activeIndex + 1) % slides.length)
    } else if (event.key === 'ArrowLeft') {
      event.preventDefault()
      selectSlide((activeIndex - 1 + slides.length) % slides.length)
    }
  }

  function handlePointerUp(event) {
    if (pointerStart.current === null) return
    const distance = event.clientX - pointerStart.current
    pointerStart.current = null
    if (Math.abs(distance) < 55) return
    selectSlide((activeIndex + (distance < 0 ? 1 : -1) + slides.length) % slides.length)
  }

  return (
    <motion.div
      className="hero-art"
      initial={{ opacity: 0, scale: reducedMotion ? 1 : 0.97 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: reducedMotion ? 0 : 0.7 }}
      role="region"
      aria-label="Featured travel destinations"
      aria-roledescription="carousel"
      tabIndex={0}
      onKeyDown={handleKeyDown}
      onPointerDown={(event) => {
        pointerStart.current = event.clientX
        pauseForInteraction()
      }}
      onPointerUp={handlePointerUp}
      onPointerCancel={() => { pointerStart.current = null }}
      onMouseEnter={() => {
        hovering.current = true
        window.clearTimeout(resumeTimer.current)
        setPaused(true)
      }}
      onMouseLeave={() => {
        hovering.current = false
        window.clearTimeout(resumeTimer.current)
        setPaused(false)
      }}
      onFocus={pauseForInteraction}
    >
      <AnimatePresence initial={false}>
        <motion.img
          key={active.id}
          src={active.image}
          alt={`${active.name}, ${active.region}`}
          loading={activeIndex === 0 ? 'eager' : 'lazy'}
          initial={{ opacity: 0, scale: reducedMotion ? 1 : 1.035 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: reducedMotion ? 0 : 0.65 }}
        />
      </AnimatePresence>
      <div className="hero-image-shade" />
      {typeof children === 'function' ? children(active) : children}
      <div className="hero-index" aria-label={`Slide ${activeIndex + 1} of ${slides.length}`}>
        <button
          type="button"
          aria-label="Previous featured destination"
          onClick={() => selectSlide((activeIndex - 1 + slides.length) % slides.length)}
        >
          <ArrowLeft size={13} />
        </button>
        <span>{String(activeIndex + 1).padStart(2, '0')}</span>
        <div className="hero-slide-dots" role="group" aria-label="Choose a featured destination">
          {slides.map((slide, index) => (
            <button
              type="button"
              key={slide.id}
              aria-label={`Show ${slide.name}`}
              aria-current={index === activeIndex ? 'true' : undefined}
              className={index === activeIndex ? 'current' : ''}
              onClick={() => selectSlide(index)}
            />
          ))}
        </div>
        <span>{String(slides.length).padStart(2, '0')}</span>
        <button
          type="button"
          aria-label="Next featured destination"
          onClick={() => selectSlide((activeIndex + 1) % slides.length)}
        >
          <ArrowRight size={13} />
        </button>
      </div>
    </motion.div>
  )
}
