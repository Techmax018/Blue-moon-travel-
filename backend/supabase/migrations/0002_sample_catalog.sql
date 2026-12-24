begin;

alter table public.destinations
  add column if not exists is_sample boolean not null default false;
alter table public.packages
  add column if not exists is_sample boolean not null default false;

with seed_rows (
  destination_slug, destination_name, destination_description, country, category,
  city, location, image_path, package_slug, package_name, package_description,
  package_category, duration, price, is_featured, photo_alt
) as (
  values
    ('maasai-mara-safari', 'Maasai Mara', 'Sample destination listing for a wildlife journey in the Maasai Mara. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Wildlife', 'Maasai Mara', 'Narok County, Kenya', '/assets/images/catalog/maasai-mara-safari.webp', 'maasai-mara-safari', 'Maasai Mara Wildlife Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Wildlife', 4, 135000, true, 'Illustrative photo for Maasai Mara Wildlife Escape.'),
    ('lake-nakuru-safari', 'Lake Nakuru National Park', 'Sample destination listing for a wildlife visit to Lake Nakuru National Park. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Wildlife', 'Nakuru', 'Nakuru County, Kenya', '/assets/images/catalog/lake-nakuru-safari.webp', 'lake-nakuru-safari', 'Lake Nakuru Wildlife Safari', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Wildlife', 2, 72000, false, 'Illustrative photo for Lake Nakuru Wildlife Safari.'),
    ('mara-balloon-safari', 'Maasai Mara Balloon Safari', 'Sample destination listing for a sunrise balloon experience over the Maasai Mara. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Adventure', 'Maasai Mara', 'Narok County, Kenya', '/assets/images/catalog/mara-balloon-safari.webp', 'mara-balloon-safari', 'Maasai Mara Balloon Safari', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 3, 155000, false, 'Illustrative photo for Maasai Mara Balloon Safari.'),
    ('oloolua-forest-walk', 'Oloolua Forest', 'Sample destination listing for a guided nature walk in Oloolua Forest. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Adventure', 'Nairobi', 'Nairobi, Kenya', '/assets/images/catalog/oloolua-forest-walk.webp', 'oloolua-forest-walk', 'Oloolua Forest Nature Walk', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 1, 16000, false, 'Illustrative photo for Oloolua Forest Nature Walk.'),
    ('mara-wildlife-photography', 'Maasai Mara Photography Safari', 'Sample destination listing for a wildlife photography journey in the Maasai Mara. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Wildlife', 'Maasai Mara', 'Narok County, Kenya', '/assets/images/catalog/mara-wildlife-photography.webp', 'mara-wildlife-photography', 'Maasai Mara Photography Safari', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Wildlife', 3, 98000, false, 'Illustrative photo for Maasai Mara Photography Safari.'),
    ('mara-sunset-safari', 'Maasai Mara Sunset Safari', 'Sample destination listing for an evening wildlife drive in the Maasai Mara. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Wildlife', 'Maasai Mara', 'Narok County, Kenya', '/assets/images/catalog/mara-sunset-safari.webp', 'mara-sunset-safari', 'Maasai Mara Sunset Safari', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Wildlife', 3, 92000, false, 'Illustrative photo for Maasai Mara Sunset Safari.'),
    ('mara-giraffe-safari', 'Maasai Mara Giraffe Experience', 'Sample destination listing for a wildlife-focused stay in the Maasai Mara. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Wildlife', 'Maasai Mara', 'Narok County, Kenya', '/assets/images/catalog/mara-giraffe-safari.webp', 'mara-giraffe-safari', 'Maasai Mara Giraffe Experience', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Wildlife', 3, 85000, false, 'Illustrative photo for Maasai Mara Giraffe Experience.'),
    ('kilifi-beach-escape', 'Kilifi Beach', 'Sample destination listing for a coastal break in Kilifi. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Beaches', 'Kilifi', 'Kilifi County, Kenya', '/assets/images/catalog/kilifi-beach-escape.webp', 'kilifi-beach-escape', 'Kilifi Beach Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 3, 54000, false, 'Illustrative photo for Kilifi Beach Escape.'),
    ('kilifi-valley-retreat', 'Kilifi Valley Retreat', 'Sample destination listing for a quiet countryside stay near Kilifi. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Adventure', 'Kilifi', 'Kilifi County, Kenya', '/assets/images/catalog/kilifi-valley-retreat.webp', 'kilifi-valley-retreat', 'Kilifi Valley Retreat', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 2, 52000, false, 'Illustrative photo for Kilifi Valley Retreat.'),
    ('rural-kenya-farmstay', 'Rural Kenya Farmstay', 'Sample destination listing for a rural farm and countryside experience in Kenya. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Culture', 'Rural Kenya', 'Kenya', '/assets/images/catalog/rural-kenya-farmstay.webp', 'rural-kenya-farmstay', 'Rural Kenya Farmstay', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 2, 36000, false, 'Illustrative photo for Rural Kenya Farmstay.'),
    ('rural-kenya-countryside', 'Rural Kenya Countryside', 'Sample destination listing for a countryside visit and local farm experience in Kenya. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Culture', 'Rural Kenya', 'Kenya', '/assets/images/catalog/rural-kenya-countryside.webp', 'rural-kenya-countryside', 'Rural Kenya Countryside Weekend', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 2, 32000, false, 'Illustrative photo for Rural Kenya Countryside Weekend.'),
    ('muguga-road-trip', 'Muguga Road Trip', 'Sample destination listing for a scenic drive through the Muguga area. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Adventure', 'Muguga', 'Kiambu County, Kenya', '/assets/images/catalog/muguga-road-trip.webp', 'muguga-road-trip', 'Muguga Scenic Road Trip', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 1, 22000, false, 'Illustrative photo for Muguga Scenic Road Trip.'),
    ('kenya-highlands-road-trip', 'Kenya Highlands Road Trip', 'Sample destination listing for a road journey through Kenya’s green highlands. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Adventure', 'Kenya Highlands', 'Kenya', '/assets/images/catalog/kenya-highlands-road-trip.webp', 'kenya-highlands-road-trip', 'Kenya Highlands Road Trip', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 2, 44000, false, 'Illustrative photo for Kenya Highlands Road Trip.'),
    ('mombasa-heritage', 'Mombasa Heritage', 'Sample destination listing for a heritage visit to Fort Jesus and Mombasa’s old town. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Culture', 'Mombasa', 'Mombasa County, Kenya', '/assets/images/catalog/mombasa-heritage.webp', 'mombasa-heritage', 'Mombasa Heritage Weekend', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 2, 35000, false, 'Illustrative photo for Mombasa Heritage Weekend.'),
    ('thomsons-falls-escape', 'Thomson''s Falls', 'Sample destination listing for a highlands and waterfall visit near Nyahururu. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Adventure', 'Nyahururu', 'Laikipia County, Kenya', '/assets/images/catalog/thomsons-falls-escape.webp', 'thomsons-falls-escape', 'Thomson''s Falls Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 2, 43000, false, 'Illustrative photo for Thomson''s Falls Escape.'),
    ('naivasha-birdwatching', 'Lake Naivasha Birdwatching', 'Sample destination listing for a birdwatching break at Lake Naivasha. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Wildlife', 'Naivasha', 'Nakuru County, Kenya', '/assets/images/catalog/naivasha-birdwatching.webp', 'naivasha-birdwatching', 'Lake Naivasha Birdwatching', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Wildlife', 2, 48000, false, 'Illustrative photo for Lake Naivasha Birdwatching.'),
    ('kenya-birdlife-escape', 'Kenya Birdlife Escape', 'Sample destination listing for a nature and birdlife experience in Kenya. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Wildlife', 'Kenya', 'Kenya', '/assets/images/catalog/kenya-birdlife-escape.webp', 'kenya-birdlife-escape', 'Kenya Birdlife Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Wildlife', 2, 29000, false, 'Illustrative photo for Kenya Birdlife Escape.'),
    ('kenya-heritage-discovery', 'Kenya Heritage Discovery', 'Sample destination listing for a cultural and heritage journey in Kenya. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Culture', 'Kenya', 'Kenya', '/assets/images/catalog/kenya-heritage-discovery.webp', 'kenya-heritage-discovery', 'Kenya Heritage Discovery', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 2, 21000, false, 'Illustrative photo for Kenya Heritage Discovery.'),
    ('nairobi-food-trail', 'Nairobi Food Trail', 'Sample destination listing for a local food experience in Nairobi. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Culture', 'Nairobi', 'Nairobi, Kenya', '/assets/images/catalog/nairobi-food-trail.webp', 'nairobi-food-trail', 'Nairobi Food Trail', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 1, 18000, false, 'Illustrative photo for Nairobi Food Trail.'),
    ('kenyan-cuisine-weekend', 'Kenyan Cuisine Weekend', 'Sample destination listing for a Kenyan food and culture weekend. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Culture', 'Kenya', 'Kenya', '/assets/images/catalog/kenyan-cuisine-weekend.webp', 'kenyan-cuisine-weekend', 'Kenyan Cuisine Weekend', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 2, 26000, false, 'Illustrative photo for Kenyan Cuisine Weekend.'),
    ('chapati-cooking-experience', 'Chapati Cooking Experience', 'Sample destination listing for a Kenyan home-cooking and food experience. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Culture', 'Kenya', 'Kenya', '/assets/images/catalog/chapati-cooking-experience.webp', 'chapati-cooking-experience', 'Chapati Cooking Experience', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 1, 25000, false, 'Illustrative photo for Chapati Cooking Experience.'),
    ('kenyan-culture-cuisine', 'Kenyan Culture and Cuisine', 'Sample destination listing for a food and culture experience in Kenya. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Culture', 'Kenya', 'Kenya', '/assets/images/catalog/kenyan-culture-cuisine.webp', 'kenyan-culture-cuisine', 'Kenyan Culture and Cuisine', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 2, 28000, false, 'Illustrative photo for Kenyan Culture and Cuisine.'),
    ('nairobi-city-break', 'Nairobi City Break', 'Sample destination listing for a short city stay in Nairobi. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'City', 'Nairobi', 'Nairobi, Kenya', '/assets/images/catalog/nairobi-city-break.webp', 'nairobi-city-break', 'Nairobi City Break', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'City', 2, 19000, false, 'Illustrative photo for Nairobi City Break.'),
    ('diani-beach-holiday', 'Diani Beach', 'Sample destination listing for a coastal stay at Diani Beach. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Beaches', 'Diani', 'Kwale County, Kenya', '/assets/images/catalog/diani-beach-holiday.webp', 'diani-beach-holiday', 'Diani Beach Holiday', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 4, 48000, true, 'Illustrative photo for Diani Beach Holiday.'),
    ('amboseli-elephant-safari', 'Amboseli Elephant Safari', 'Sample destination listing for a wildlife journey in Amboseli with views toward Kilimanjaro. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Kenya', 'Wildlife', 'Amboseli', 'Kajiado County, Kenya', '/assets/images/catalog/amboseli-elephant-safari.webp', 'amboseli-elephant-safari', 'Amboseli Elephant Safari', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Wildlife', 3, 125000, false, 'Illustrative photo for Amboseli Elephant Safari.'),
    ('zanzibar-coast-and-culture', 'Zanzibar', 'Sample destination listing for a coastal and cultural stay in Zanzibar. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Tanzania', 'Beaches', 'Zanzibar', 'Zanzibar, Tanzania', '/assets/images/catalog/zanzibar-coast-and-culture.webp', 'zanzibar-coast-and-culture', 'Zanzibar Coast and Culture', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 5, 185000, false, 'Illustrative photo for Zanzibar Coast and Culture.'),
    ('dubai-hatta-escape', 'Dubai and Hatta', 'Sample destination listing for a city and mountain escape in Dubai. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'United Arab Emirates', 'Adventure', 'Dubai', 'Dubai, United Arab Emirates', '/assets/images/catalog/dubai-hatta-escape.webp', 'dubai-hatta-escape', 'Dubai and Hatta Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 4, 210000, false, 'Illustrative photo for Dubai and Hatta Escape.'),
    ('maldives-island-getaway', 'Maldives', 'Sample destination listing for an island stay in the Maldives. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Maldives', 'Beaches', 'Maldives', 'Maldives', '/assets/images/catalog/maldives-island-getaway.webp', 'maldives-island-getaway', 'Maldives Island Getaway', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 5, 390000, false, 'Illustrative photo for Maldives Island Getaway.'),
    ('seychelles-island-escape', 'Seychelles', 'Sample destination listing for an island escape in Seychelles. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Seychelles', 'Beaches', 'Seychelles', 'Seychelles', '/assets/images/catalog/seychelles-island-escape.webp', 'seychelles-island-escape', 'Seychelles Island Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 5, 360000, false, 'Illustrative photo for Seychelles Island Escape.'),
    ('paris-city-and-culture', 'Paris', 'Sample destination listing for a city and culture visit to Paris. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'France', 'Culture', 'Paris', 'Paris, France', '/assets/images/catalog/paris-city-and-culture.webp', 'paris-city-and-culture', 'Paris City and Culture', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 5, 340000, true, 'Illustrative photo for Paris City and Culture.'),
    ('rome-ancient-landmarks', 'Rome', 'Sample destination listing for a history and heritage visit to Rome. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Italy', 'Culture', 'Rome', 'Rome, Italy', '/assets/images/catalog/rome-ancient-landmarks.webp', 'rome-ancient-landmarks', 'Rome Ancient Landmarks', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 5, 325000, false, 'Illustrative photo for Rome Ancient Landmarks.'),
    ('santorini-sunset-escape', 'Santorini', 'Sample destination listing for a coastal and sunset stay in Santorini. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Greece', 'Beaches', 'Santorini', 'Santorini, Greece', '/assets/images/catalog/santorini-sunset-escape.webp', 'santorini-sunset-escape', 'Santorini Sunset Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 5, 340000, false, 'Illustrative photo for Santorini Sunset Escape.'),
    ('phuket-coastal-retreat', 'Phuket', 'Sample destination listing for a coastal retreat in Phuket. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Thailand', 'Beaches', 'Phuket', 'Phuket, Thailand', '/assets/images/catalog/phuket-coastal-retreat.webp', 'phuket-coastal-retreat', 'Phuket Coastal Retreat', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 6, 290000, false, 'Illustrative photo for Phuket Coastal Retreat.'),
    ('kyoto-temples-and-traditions', 'Kyoto', 'Sample destination listing for a culture and heritage journey in Kyoto. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Japan', 'Culture', 'Kyoto', 'Kyoto, Japan', '/assets/images/catalog/kyoto-temples-and-traditions.webp', 'kyoto-temples-and-traditions', 'Kyoto Temples and Traditions', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 6, 420000, false, 'Illustrative photo for Kyoto Temples and Traditions.'),
    ('london-city-icons', 'London', 'Sample destination listing for a city and heritage visit to London. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'United Kingdom', 'City', 'London', 'London, United Kingdom', '/assets/images/catalog/london-city-icons.webp', 'london-city-icons', 'London City Icons', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'City', 5, 380000, false, 'Illustrative photo for London City Icons.'),
    ('swiss-alps-scenic-escape', 'Swiss Alps', 'Sample destination listing for a mountain escape in the Swiss Alps. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Switzerland', 'Adventure', 'Swiss Alps', 'Switzerland', '/assets/images/catalog/swiss-alps-scenic-escape.webp', 'swiss-alps-scenic-escape', 'Swiss Alps Scenic Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 6, 450000, false, 'Illustrative photo for Swiss Alps Scenic Escape.'),
    ('istanbul-cultural-crossroads', 'Istanbul', 'Sample destination listing for a city and culture journey in Istanbul. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Turkey', 'Culture', 'Istanbul', 'Istanbul, Turkey', '/assets/images/catalog/istanbul-cultural-crossroads.webp', 'istanbul-cultural-crossroads', 'Istanbul Cultural Crossroads', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 5, 280000, false, 'Illustrative photo for Istanbul Cultural Crossroads.'),
    ('barcelona-art-and-coast', 'Barcelona', 'Sample destination listing for an art, city, and coast visit to Barcelona. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Spain', 'City', 'Barcelona', 'Barcelona, Spain', '/assets/images/catalog/barcelona-art-and-coast.webp', 'barcelona-art-and-coast', 'Barcelona Art and Coast', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'City', 5, 350000, false, 'Illustrative photo for Barcelona Art and Coast.'),
    ('bali-sunrise-and-coast', 'Bali', 'Sample destination listing for a coastal and culture stay in Bali. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Indonesia', 'Beaches', 'Bali', 'Bali, Indonesia', '/assets/images/catalog/bali-sunrise-and-coast.webp', 'bali-sunrise-and-coast', 'Bali Sunrise and Coast', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 6, 310000, false, 'Illustrative photo for Bali Sunrise and Coast.'),
    ('singapore-city-break', 'Singapore', 'Sample destination listing for a city break in Singapore. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Singapore', 'City', 'Singapore', 'Singapore', '/assets/images/catalog/singapore-city-break.webp', 'singapore-city-break', 'Singapore City Break', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'City', 4, 260000, false, 'Illustrative photo for Singapore City Break.'),
    ('sydney-harbour-discovery', 'Sydney', 'Sample destination listing for a harbour and city visit to Sydney. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Australia', 'City', 'Sydney', 'Sydney, Australia', '/assets/images/catalog/sydney-harbour-discovery.webp', 'sydney-harbour-discovery', 'Sydney Harbour Discovery', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'City', 7, 460000, false, 'Illustrative photo for Sydney Harbour Discovery.'),
    ('marrakech-medina-escape', 'Marrakech', 'Sample destination listing for a culture and heritage visit to Marrakech. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Morocco', 'Culture', 'Marrakech', 'Marrakech, Morocco', '/assets/images/catalog/marrakech-medina-escape.webp', 'marrakech-medina-escape', 'Marrakech Medina Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 5, 275000, false, 'Illustrative photo for Marrakech Medina Escape.'),
    ('new-york-city-break', 'New York City', 'Sample destination listing for a city break in New York. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'United States', 'City', 'New York', 'New York, United States', '/assets/images/catalog/new-york-city-break.webp', 'new-york-city-break', 'New York City Break', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'City', 7, 520000, false, 'Illustrative photo for New York City Break.'),
    ('costa-rica-island-adventure', 'Costa Rica', 'Sample destination listing for a tropical coast and nature journey in Costa Rica. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Costa Rica', 'Adventure', 'Costa Rica', 'Costa Rica', '/assets/images/catalog/costa-rica-island-adventure.webp', 'costa-rica-island-adventure', 'Costa Rica Island Adventure', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 6, 250000, false, 'Illustrative photo for Costa Rica Island Adventure.'),
    ('sicily-coastal-journey', 'Sicily', 'Sample destination listing for a Mediterranean coast journey in Sicily. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Italy', 'Beaches', 'Sicily', 'Sicily, Italy', '/assets/images/catalog/sicily-coastal-journey.webp', 'sicily-coastal-journey', 'Sicily Coastal Journey', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Beaches', 6, 340000, false, 'Illustrative photo for Sicily Coastal Journey.'),
    ('prague-heritage-weekend', 'Prague', 'Sample destination listing for a historic city visit to Prague. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Czechia', 'Culture', 'Prague', 'Prague, Czechia', '/assets/images/catalog/prague-heritage-weekend.webp', 'prague-heritage-weekend', 'Prague Heritage Weekend', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 5, 320000, false, 'Illustrative photo for Prague Heritage Weekend.'),
    ('nepal-himalayan-escape', 'Nepal Himalayas', 'Sample destination listing for a mountain journey in Nepal. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Nepal', 'Adventure', 'Nepal', 'Nepal', '/assets/images/catalog/nepal-himalayan-escape.webp', 'nepal-himalayan-escape', 'Nepal Himalayan Escape', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 7, 475000, false, 'Illustrative photo for Nepal Himalayan Escape.'),
    ('kilimanjaro-trek', 'Mount Kilimanjaro', 'Sample destination listing for a mountain journey to Mount Kilimanjaro. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Tanzania', 'Adventure', 'Kilimanjaro', 'Kilimanjaro, Tanzania', '/assets/images/catalog/kilimanjaro-trek.webp', 'kilimanjaro-trek', 'Kilimanjaro Trek', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Adventure', 7, 425000, false, 'Illustrative photo for Kilimanjaro Trek.'),
    ('cape-town-city-and-coast', 'Cape Town', 'Sample destination listing for a city and coast visit to Cape Town. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'South Africa', 'City', 'Cape Town', 'Cape Town, South Africa', '/assets/images/catalog/cape-town-city-and-coast.webp', 'cape-town-city-and-coast', 'Cape Town City and Coast', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'City', 6, 320000, false, 'Illustrative photo for Cape Town City and Coast.'),
    ('petra-desert-and-history', 'Petra', 'Sample destination listing for a desert and heritage visit to Petra. This photo is illustrative; itinerary, availability, and pricing require confirmation.', 'Jordan', 'Culture', 'Petra', 'Petra, Jordan', '/assets/images/catalog/petra-desert-and-history.webp', 'petra-desert-and-history', 'Petra Desert and History', 'Indicative sample price per traveller. Confirm the itinerary, inclusions, availability, and final price with BlueMoon before making plans.', 'Culture', 5, 380000, false, 'Illustrative photo for Petra Desert and History.')
),
upserted_destinations as (
  insert into public.destinations as current_destination (
    slug, name, description, country, category, city, location, hero_image_url,
    gallery_images, is_published, is_sample
  )
  select
    destination_slug, destination_name, destination_description, country, category,
    city, location, image_path, array[image_path]::text[], true, true
  from seed_rows
  on conflict (slug) do update set
    name = excluded.name,
    description = excluded.description,
    country = excluded.country,
    category = excluded.category,
    city = excluded.city,
    location = excluded.location,
    hero_image_url = excluded.hero_image_url,
    gallery_images = excluded.gallery_images,
    is_published = excluded.is_published,
    is_sample = excluded.is_sample,
    updated_at = now()
  where current_destination.is_sample
  returning id, slug, name, hero_image_url, category
),
upserted_packages as (
  insert into public.packages as current_package (
    destination_id, slug, name, description, category, duration, price, currency,
    featured_image_url, gallery_images, max_travelers, is_available, is_featured,
    is_published, is_sample
  )
  select
    destination.id, seed.package_slug, seed.package_name, seed.package_description,
    seed.package_category, seed.duration, seed.price, 'KES', seed.image_path,
    array[seed.image_path]::text[], 8, true, seed.is_featured, true, true
  from seed_rows as seed
  join upserted_destinations as destination on destination.slug = seed.destination_slug
  on conflict (slug) do update set
    destination_id = excluded.destination_id,
    name = excluded.name,
    description = excluded.description,
    category = excluded.category,
    duration = excluded.duration,
    price = excluded.price,
    currency = excluded.currency,
    featured_image_url = excluded.featured_image_url,
    gallery_images = excluded.gallery_images,
    max_travelers = excluded.max_travelers,
    is_available = excluded.is_available,
    is_featured = excluded.is_featured,
    is_published = excluded.is_published,
    is_sample = excluded.is_sample,
    updated_at = now()
  where current_package.is_sample
  returning id, slug, name, featured_image_url
),
inserted_package_images as (
  insert into public.package_images (package_id, storage_path, alt_text, sort_order)
  select
    package.id,
    package.featured_image_url,
    seed.photo_alt || ' Representative sample image; source and license are listed in photo-sources.json.',
    0
  from upserted_packages as package
  join seed_rows as seed on seed.package_slug = package.slug
  on conflict (package_id, storage_path) do update set
    alt_text = excluded.alt_text
  returning package_id
)
insert into public.gallery (title, description, image_url, category, destination_id, is_published)
select
  destination.name,
  'Illustrative sample image. Photo source and CC0 license details are listed in /assets/images/catalog/photo-sources.json.',
  destination.hero_image_url,
  destination.category,
  destination.id,
  true
from upserted_destinations as destination
where not exists (
  select 1
  from public.gallery as existing
  where existing.destination_id = destination.id
    and existing.image_url = destination.hero_image_url
    and existing.deleted_at is null
);

create or replace function public.create_travel_booking(
  p_user_id uuid,
  p_package_id uuid,
  p_start_date date,
  p_end_date date,
  p_travelers jsonb,
  p_special_requests text,
  p_idempotency_key text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  selected_package public.packages%rowtype;
  selected_destination public.destinations%rowtype;
  created_booking public.bookings%rowtype;
  traveler_count integer;
  booking_reference_value text := 'BM-' || upper(replace(gen_random_uuid()::text, '-', ''));
begin
  if p_user_id is null or jsonb_typeof(p_travelers) <> 'array' then
    raise exception 'Invalid booking details';
  end if;
  traveler_count := jsonb_array_length(p_travelers);
  if traveler_count < 1 or traveler_count > 20 or p_end_date < p_start_date then
    raise exception 'Invalid travel dates or traveler count';
  end if;

  select * into selected_package
  from public.packages
  where id = p_package_id and is_published and is_available and deleted_at is null
  for update;
  if not found then
    raise exception 'Package is not available';
  end if;
  if selected_package.is_sample then
    raise exception 'Sample packages cannot be booked. Contact the travel team for a current quote.';
  end if;
  if traveler_count > selected_package.max_travelers then
    raise exception 'Traveler count exceeds package limit';
  end if;

  select * into selected_destination
  from public.destinations
  where id = selected_package.destination_id;
  if not found then
    raise exception 'Package destination is missing';
  end if;

  insert into public.bookings (
    booking_reference, reference, user_id, package_id, destination_id, destination_name,
    destination_location, start_date, end_date, number_of_travelers, total_price,
    total_amount_minor, currency, special_requests, idempotency_key, status, payment_status
  )
  values (
    booking_reference_value, booking_reference_value, p_user_id, p_package_id,
    selected_package.destination_id::text, selected_destination.name,
    coalesce(selected_destination.location, selected_destination.city, selected_destination.country),
    p_start_date, p_end_date, traveler_count, selected_package.price * traveler_count,
    round(selected_package.price * traveler_count * 100)::bigint, selected_package.currency,
    p_special_requests, p_idempotency_key, 'pending', 'pending'
  )
  on conflict (user_id, idempotency_key) do update
    set idempotency_key = excluded.idempotency_key
  returning * into created_booking;

  if not exists (
    select 1 from public.booking_travelers
    where booking_id = created_booking.id
  ) then
    insert into public.booking_travelers (booking_id, full_name, email, phone)
    select created_booking.id, traveler.full_name, traveler.email, traveler.phone
    from jsonb_to_recordset(p_travelers) as traveler(full_name text, email text, phone text);
  end if;

  return jsonb_build_object(
    'id', created_booking.id,
    'booking_reference', created_booking.booking_reference,
    'package_id', created_booking.package_id,
    'start_date', created_booking.start_date,
    'end_date', created_booking.end_date,
    'number_of_travelers', created_booking.number_of_travelers,
    'total_price', created_booking.total_price,
    'currency', created_booking.currency,
    'status', created_booking.status,
    'payment_status', created_booking.payment_status
  );
end;
$$;

commit;
