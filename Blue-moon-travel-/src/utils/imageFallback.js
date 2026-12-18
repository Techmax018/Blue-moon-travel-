import { fallbackImage } from '../data/destinations';

export function handleImageError(event) {
  const image = event.currentTarget;
  if (image.dataset.fallbackApplied === 'true') {
    console.error(`Unable to load destination image fallback: ${fallbackImage}`);
    image.hidden = true;
    return;
  }
  image.dataset.fallbackApplied = 'true';
  image.src = fallbackImage;
}
