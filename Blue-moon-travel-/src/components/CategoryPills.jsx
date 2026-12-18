import { useEffect, useRef } from 'react';
import { categories } from '../data/destinations';

export default function CategoryPills({ activeCategory, onChange, className = '' }) {
  const containerRef = useRef(null);

  useEffect(() => {
    const activePill = containerRef.current?.querySelector(`[data-category="${activeCategory}"]`);
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    activePill?.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'nearest', inline: 'center' });
  }, [activeCategory]);

  return (
    <div className={`category-pills ${className}`} ref={containerRef} aria-label="Travel categories">
      {categories.map((category) => (
        <button
          key={category.id}
          type="button"
          data-category={category.id}
          className={`category-pill${activeCategory === category.id ? ' active' : ''}`}
          aria-pressed={activeCategory === category.id}
          onClick={() => onChange(category.id)}
        >
          {category.label}
        </button>
      ))}
    </div>
  );
}
