import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { X } from 'lucide-react';

export default function FilterSheet({ open, onClose, filters, onChange, onReset }) {
  const reduceMotion = useReducedMotion();
  const update = (key) => (event) => onChange({ ...filters, [key]: event.target.value });

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="sheet-backdrop"
          role="presentation"
          initial={reduceMotion ? false : { opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onMouseDown={(event) => event.target === event.currentTarget && onClose()}
        >
          <motion.section
            className="filter-sheet"
            role="dialog"
            aria-modal="true"
            aria-labelledby="filter-sheet-title"
            initial={reduceMotion ? false : { y: '100%' }}
            animate={{ y: 0 }}
            exit={{ y: '100%' }}
            transition={{ type: 'spring', damping: 28, stiffness: 280 }}
          >
            <div className="sheet-heading">
              <div>
                <span className="eyebrow">Refine your journey</span>
                <h2 id="filter-sheet-title">Filter &amp; Sort</h2>
              </div>
              <button type="button" className="icon-button" aria-label="Close filters" onClick={onClose}>
                <X size={19} />
              </button>
            </div>
            <div className="sheet-fields">
              <label>
                Destination scope
                <select value={filters.scope || 'all'} onChange={update('scope')}>
                  <option value="all">Kenya &amp; International</option>
                  <option value="Kenya">Local (Kenya)</option>
                  <option value="International">International</option>
                </select>
              </label>
              <fieldset>
                <legend>Price range (approx. KES)</legend>
                <div className="filter-input-pair">
                  <label>
                    <span className="sr-only">Minimum price in Kenyan shillings</span>
                    <input type="number" min="0" placeholder="Min" value={filters.minPrice || ''} onChange={update('minPrice')} />
                  </label>
                  <label>
                    <span className="sr-only">Maximum price in Kenyan shillings</span>
                    <input type="number" min="0" placeholder="Max" value={filters.maxPrice || ''} onChange={update('maxPrice')} />
                  </label>
                </div>
              </fieldset>
              <fieldset>
                <legend>Duration (days)</legend>
                <div className="filter-input-pair">
                  <label>
                    <span className="sr-only">Minimum duration in days</span>
                    <input type="number" min="1" placeholder="Min days" value={filters.minDays || ''} onChange={update('minDays')} />
                  </label>
                  <label>
                    <span className="sr-only">Maximum duration in days</span>
                    <input type="number" min="1" placeholder="Max days" value={filters.maxDays || ''} onChange={update('maxDays')} />
                  </label>
                </div>
              </fieldset>
              <label>
                Sort by
                <select value={filters.sort || 'recommended'} onChange={update('sort')}>
                  <option value="recommended">Recommended</option>
                  <option value="price-low">Price: low to high</option>
                  <option value="price-high">Price: high to low</option>
                  <option value="duration">Duration</option>
                  <option value="rating">Guest rating</option>
                </select>
              </label>
            </div>
            <div className="sheet-actions">
              <button type="button" className="button button-quiet" onClick={onReset}>Reset</button>
              <button type="button" className="button button-gold" onClick={onClose}>Show trips</button>
            </div>
          </motion.section>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
