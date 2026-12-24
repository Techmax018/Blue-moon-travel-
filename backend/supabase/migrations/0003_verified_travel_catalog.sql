begin;

alter table public.destinations
  add column if not exists is_sample boolean not null default false;
alter table public.packages
  add column if not exists is_sample boolean not null default false;
alter table public.packages
  add column if not exists nights integer;

create temporary table verified_catalog (
  destination_slug text not null,
  destination_name text not null,
  destination_description text not null,
  country text not null,
  city text,
  location text,
  region text not null,
  category text not null,
  image_url text not null,
  package_slug text primary key,
  package_name text not null,
  duration integer not null,
  nights integer not null,
  price numeric(12, 2) not null,
  currency text not null,
  service_group text not null,
  is_featured boolean not null default false
) on commit drop;

insert into verified_catalog (
  destination_slug, destination_name, destination_description, country, city,
  location, region, category, image_url, package_slug, package_name, duration,
  nights, price, currency, service_group, is_featured
) values
  ('maasai-mara', 'Maasai Mara National Reserve', 'Explore the Mara’s open grasslands on guided game drives, with time to take in one of East Africa’s best-known wildlife landscapes.', 'Kenya', 'Maasai Mara', 'Narok County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/maasai-mara-safari.webp', 'maasai-mara-road', 'Maasai Mara by Road', 3, 2, 19950, 'KES', 'road-safari', true),
  ('maasai-mara', 'Maasai Mara National Reserve', 'Explore the Mara’s open grasslands on guided game drives, with time to take in one of East Africa’s best-known wildlife landscapes.', 'Kenya', 'Maasai Mara', 'Narok County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/maasai-mara-safari.webp', 'maasai-mara-fly-in', 'Maasai Mara Fly-In', 3, 2, 89000, 'KES', 'remote-safari', false),
  ('diani-beach', 'Diani Beach', 'Spend four days on Kenya’s south coast, with a relaxed beach stay and a selected local excursion along the Indian Ocean.', 'Kenya', 'Diani', 'Kwale County, Kenya', 'Kenya', 'Coast & Beach', '/assets/images/catalog/diani-beach-holiday.webp', 'diani-beach', 'Diani Beach Journey', 4, 3, 28500, 'KES', 'coast', true),
  ('amboseli', 'Amboseli National Park', 'Discover Amboseli’s open plains and wildlife beneath the wide skies of southern Kenya, with scheduled game drives.', 'Kenya', 'Amboseli', 'Kajiado County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/amboseli-elephant-safari.webp', 'amboseli', 'Amboseli National Park Journey', 3, 2, 18500, 'KES', 'road-safari', false),
  ('samburu', 'Samburu National Reserve', 'Travel north to Samburu’s arid landscapes and the Ewaso Ng’iro river corridor for guided drives and time in the reserve.', 'Kenya', 'Samburu', 'Samburu County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/mara-giraffe-safari.webp', 'samburu', 'Samburu National Reserve Journey', 3, 2, 32000, 'KES', 'road-safari', false),
  ('lake-nakuru', 'Lake Nakuru National Park', 'Take a short Rift Valley escape to Lake Nakuru National Park for a guided game drive among woodland and lakeshore habitats.', 'Kenya', 'Nakuru', 'Nakuru County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/lake-nakuru-safari.webp', 'lake-nakuru', 'Lake Nakuru National Park Journey', 2, 1, 16500, 'KES', 'road-safari', false),
  ('tsavo-east-west', 'Tsavo East & West', 'Explore the contrasting terrain of Tsavo East and Tsavo West on a three-day safari through Kenya’s expansive national parks.', 'Kenya', 'Tsavo', 'Taita-Taveta County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/mara-sunset-safari.webp', 'tsavo-east-west', 'Tsavo East & West Journey', 3, 2, 20000, 'KES', 'road-safari', false),
  ('lamu-island', 'Lamu Island', 'Slow down on the Lamu archipelago with island time, Swahili heritage, and a selected local excursion.', 'Kenya', 'Lamu', 'Lamu County, Kenya', 'Kenya', 'Coast & Beach', '/assets/images/catalog/kilifi-beach-escape.webp', 'lamu-island', 'Lamu Island Journey', 4, 3, 34000, 'KES', 'coast', false),
  ('watamu-marine-park', 'Watamu Marine Park', 'Pair a Watamu coastal stay with a selected marine or local highlight excursion along the north coast.', 'Kenya', 'Watamu', 'Kilifi County, Kenya', 'Kenya', 'Coast & Beach', '/assets/images/catalog/diani-beach-holiday.webp', 'watamu-marine-park', 'Watamu Marine Park Journey', 4, 3, 29500, 'KES', 'coast', false),
  ('malindi', 'Malindi', 'Enjoy a short coastal break in Malindi, with a selected local excursion and time to explore the town and shoreline.', 'Kenya', 'Malindi', 'Kilifi County, Kenya', 'Kenya', 'Coast & Beach', '/assets/images/catalog/kilifi-valley-retreat.webp', 'malindi', 'Malindi Journey', 3, 2, 22500, 'KES', 'coast', false),
  ('mount-kenya-sirimon-naro-moru', 'Mount Kenya (Sirimon / Naro Moru)', 'Begin a guided Mount Kenya trek on the Sirimon or Naro Moru route, with trailhead transport and mountain camp stays.', 'Kenya', 'Mount Kenya', 'Mount Kenya region, Kenya', 'Kenya', 'Mountains & Lakes', '/assets/images/Mt+Kenya.jpg', 'mount-kenya-sirimon-naro-moru', 'Mount Kenya (Sirimon / Naro Moru) Journey', 3, 2, 26000, 'KES', 'mountain', false),
  ('lake-naivasha-hells-gate', 'Lake Naivasha & Hell’s Gate', 'Combine the lakeside scenery of Naivasha with a guided nature excursion in the nearby Hell’s Gate area.', 'Kenya', 'Naivasha', 'Nakuru County, Kenya', 'Kenya', 'Mountains & Lakes', '/assets/images/catalog/naivasha-birdwatching.webp', 'lake-naivasha-hells-gate', 'Lake Naivasha & Hell’s Gate Journey', 2, 1, 12500, 'KES', 'road-safari', false),
  ('ol-pejeta', 'Ol Pejeta Conservancy', 'Visit Ol Pejeta’s Laikipia plains for scheduled game drives and guided nature experiences in the conservancy.', 'Kenya', 'Nanyuki', 'Laikipia County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/mara-wildlife-photography.webp', 'ol-pejeta', 'Ol Pejeta Conservancy Journey', 3, 2, 28000, 'KES', 'road-safari', false),
  ('aberdare-national-park', 'Aberdare National Park', 'Head into the Aberdare highlands for a compact park stay among forested slopes and cooler mountain scenery.', 'Kenya', 'Aberdare Range', 'Central Kenya', 'Kenya', 'Mountains & Lakes', '/assets/images/catalog/thomsons-falls-escape.webp', 'aberdare-national-park', 'Aberdare National Park Journey', 2, 1, 21500, 'KES', 'road-safari', false),
  ('lake-elementaita', 'Lake Elementaita', 'Take a short Rift Valley lakeside break at Elementaita, with time for the surrounding scenery and a guided nature outing.', 'Kenya', 'Elementaita', 'Nakuru County, Kenya', 'Kenya', 'Mountains & Lakes', '/assets/images/catalog/kenya-birdlife-escape.webp', 'lake-elementaita', 'Lake Elementaita Journey', 2, 1, 14000, 'KES', 'road-safari', false),
  ('lake-bogoria', 'Lake Bogoria', 'Explore the volcanic landscapes and lakeshore setting of Bogoria on a guided two-day Rift Valley escape.', 'Kenya', 'Lake Bogoria', 'Baringo County, Kenya', 'Kenya', 'Mountains & Lakes', '/assets/images/catalog/lake-nakuru-safari.webp', 'lake-bogoria', 'Lake Bogoria Journey', 2, 1, 15500, 'KES', 'road-safari', false),
  ('lake-turkana', 'Lake Turkana', 'Journey into Kenya’s remote north for a five-day expedition around the desert landscapes of Lake Turkana.', 'Kenya', 'Lake Turkana', 'Northern Kenya', 'Kenya', 'Desert & Adventure', '/assets/images/catalog/kenya-highlands-road-trip.webp', 'lake-turkana', 'Lake Turkana Journey', 5, 4, 58000, 'KES', 'remote-safari', false),
  ('kisumu-lake-victoria', 'Kisumu & Lake Victoria', 'Spend three days in lakeside Kisumu, pairing a relaxed stay with a selected city or Lake Victoria highlight excursion.', 'Kenya', 'Kisumu', 'Kisumu County, Kenya', 'Kenya', 'Mountains & Lakes', '/assets/images/catalog/naivasha-birdwatching.webp', 'kisumu-lake-victoria', 'Kisumu & Lake Victoria Journey', 3, 2, 24000, 'KES', 'coast', false),
  ('kilifi-creek', 'Kilifi Creek', 'Settle into a short Kilifi Creek stay, with a selected coastal highlight and time beside the sheltered waterway.', 'Kenya', 'Kilifi', 'Kilifi County, Kenya', 'Kenya', 'Coast & Beach', '/assets/images/catalog/kilifi-valley-retreat.webp', 'kilifi-creek', 'Kilifi Creek Journey', 3, 2, 23500, 'KES', 'coast', false),
  ('nyali-beach-mombasa', 'Nyali Beach (Mombasa)', 'Enjoy a short stay on Mombasa’s Nyali coast with resort accommodation and a selected local highlight excursion.', 'Kenya', 'Mombasa', 'Mombasa County, Kenya', 'Kenya', 'Coast & Beach', '/assets/images/catalog/diani-beach-holiday.webp', 'nyali-beach-mombasa', 'Nyali Beach (Mombasa) Journey', 3, 2, 21000, 'KES', 'coast', false),
  ('meru-national-park', 'Meru National Park', 'Travel east for guided game drives across Meru National Park’s river country, grasslands, and woodland.', 'Kenya', 'Meru', 'Meru County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/mara-giraffe-safari.webp', 'meru-national-park', 'Meru National Park Journey', 3, 2, 31000, 'KES', 'road-safari', false),
  ('chyulu-hills', 'Chyulu Hills', 'Explore the green volcanic ridges and open country of the Chyulu Hills on guided nature excursions.', 'Kenya', 'Chyulu Hills', 'Makueni and Kajiado counties, Kenya', 'Kenya', 'Mountains & Lakes', '/assets/images/catalog/amboseli-elephant-safari.webp', 'chyulu-hills', 'Chyulu Hills Journey', 3, 2, 29000, 'KES', 'road-safari', false),
  ('kakamega-forest-reserve', 'Kakamega Forest Reserve', 'Walk the trails of Kakamega Forest with a guide and experience one of Kenya’s distinctive tropical forest landscapes.', 'Kenya', 'Kakamega', 'Kakamega County, Kenya', 'Kenya', 'Mountains & Lakes', '/assets/images/catalog/oloolua-forest-walk.webp', 'kakamega-forest-reserve', 'Kakamega Forest Reserve Journey', 3, 2, 22000, 'KES', 'road-safari', false),
  ('chalbi-desert', 'Chalbi Desert', 'Cross the arid landscapes of northern Kenya on a guided four-day expedition through the Chalbi Desert region.', 'Kenya', 'Chalbi', 'Marsabit County, Kenya', 'Kenya', 'Desert & Adventure', '/assets/images/catalog/kenya-highlands-road-trip.webp', 'chalbi-desert', 'Chalbi Desert Journey', 4, 3, 48000, 'KES', 'remote-safari', false),
  ('taita-hills-sanctuary', 'Taita Hills Sanctuary', 'Combine a Taita Hills stay with guided game drives through sanctuary landscapes between Tsavo’s larger parks.', 'Kenya', 'Taita Hills', 'Taita-Taveta County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/mara-sunset-safari.webp', 'taita-hills-sanctuary', 'Taita Hills Sanctuary Journey', 3, 2, 27500, 'KES', 'road-safari', false),
  ('shimba-hills', 'Shimba Hills National Reserve', 'Take a coastal nature break in Shimba Hills, exploring its forested reserve and viewpoints on guided excursions.', 'Kenya', 'Shimba Hills', 'Kwale County, Kenya', 'Kenya', 'Safari', '/assets/images/catalog/oloolua-forest-walk.webp', 'shimba-hills', 'Shimba Hills National Reserve Journey', 2, 1, 17500, 'KES', 'road-safari', false),
  ('zanzibar', 'Zanzibar, Tanzania', 'Pair a Zanzibar island stay with a guided highlight excursion and time to explore its Indian Ocean coastline.', 'Tanzania', 'Zanzibar', 'Zanzibar, Tanzania', 'International', 'Luxury Island', '/assets/images/catalog/zanzibar-coast-and-culture.webp', 'zanzibar', 'Zanzibar, Tanzania Journey', 5, 4, 650, 'USD', 'international', false),
  ('serengeti-ngorongoro', 'Serengeti & Ngorongoro, Tanzania', 'Travel through Tanzania’s northern safari circuit, combining Serengeti game drives with the Ngorongoro highlands.', 'Tanzania', 'Serengeti', 'Northern Tanzania', 'International', 'Safari', '/assets/images/catalog/maasai-mara-safari.webp', 'serengeti-ngorongoro', 'Serengeti & Ngorongoro, Tanzania Journey', 5, 4, 1450, 'USD', 'international', false),
  ('cape-town', 'Cape Town, South Africa', 'Discover Cape Town’s dramatic coastal setting through a guided city highlight and time to explore at your own pace.', 'South Africa', 'Cape Town', 'Western Cape, South Africa', 'International', 'City & Culture', '/assets/images/catalog/cape-town-city-and-coast.webp', 'cape-town', 'Cape Town, South Africa Journey', 6, 5, 1290, 'USD', 'international', true),
  ('victoria-falls', 'Victoria Falls (Zimbabwe/Zambia)', 'Visit the Zambezi gorge and Victoria Falls region, with a guided signature excursion and time to take in the landscape.', 'Zimbabwe / Zambia', 'Victoria Falls', 'Zambezi River, Zimbabwe and Zambia', 'International', 'Desert & Adventure', '/assets/images/catalog/kilimanjaro-trek.webp', 'victoria-falls', 'Victoria Falls (Zimbabwe/Zambia) Journey', 4, 3, 980, 'USD', 'international', false),
  ('kigali-volcanoes', 'Kigali & Volcanoes NP, Rwanda', 'Combine time in Kigali with a journey north to the volcanic landscapes of Volcanoes National Park.', 'Rwanda', 'Kigali', 'Kigali and Volcanoes National Park, Rwanda', 'International', 'Mountains & Lakes', '/assets/images/catalog/nepal-himalayan-escape.webp', 'kigali-volcanoes', 'Kigali & Volcanoes NP, Rwanda Journey', 4, 3, 1150, 'USD', 'international', false),
  ('cairo-pyramids', 'Cairo & Pyramids of Giza, Egypt', 'Explore Cairo and the Giza plateau on a guided city and heritage tour through Egypt’s capital region.', 'Egypt', 'Cairo', 'Cairo and Giza, Egypt', 'International', 'City & Culture', '/assets/images/catalog/marrakech-medina-escape.webp', 'cairo-pyramids', 'Cairo & Pyramids of Giza, Egypt Journey', 5, 4, 890, 'USD', 'international', false),
  ('marrakech', 'Marrakech, Morocco', 'Take in Marrakech’s historic medina, architecture, and lively public spaces with a guided city highlight.', 'Morocco', 'Marrakech', 'Marrakech, Morocco', 'International', 'City & Culture', '/assets/images/catalog/marrakech-medina-escape.webp', 'marrakech', 'Marrakech, Morocco Journey', 6, 5, 1350, 'USD', 'international', false),
  ('mauritius', 'Mauritius', 'Settle into an Indian Ocean island escape with resort accommodation and a selected local highlight excursion.', 'Mauritius', 'Mauritius', 'Mauritius', 'International', 'Luxury Island', '/assets/images/catalog/seychelles-island-escape.webp', 'mauritius', 'Mauritius Journey', 6, 5, 1420, 'USD', 'international', false),
  ('seychelles', 'Seychelles', 'Enjoy an island-resort stay in Seychelles, with a guided highlight excursion and time to explore the coast.', 'Seychelles', 'Seychelles', 'Seychelles', 'International', 'Luxury Island', '/assets/images/catalog/seychelles-island-escape.webp', 'seychelles', 'Seychelles Journey', 6, 5, 1720, 'USD', 'international', false),
  ('dubai', 'Dubai, UAE', 'Experience Dubai’s modern skyline and historic districts on a city break with a guided signature tour.', 'United Arab Emirates', 'Dubai', 'Dubai, United Arab Emirates', 'International', 'City & Culture', '/assets/images/catalog/dubai-hatta-escape.webp', 'dubai', 'Dubai, UAE Journey', 5, 4, 760, 'USD', 'international', false),
  ('doha', 'Doha, Qatar', 'Explore Doha’s waterfront and cultural quarter on a short city stay with a guided highlight excursion.', 'Qatar', 'Doha', 'Doha, Qatar', 'International', 'City & Culture', '/assets/images/catalog/singapore-city-break.webp', 'doha', 'Doha, Qatar Journey', 4, 3, 690, 'USD', 'international', false),
  ('maldives', 'Maldives', 'Spend five days in the Maldives with resort accommodation and a signature island highlight selected for your itinerary.', 'Maldives', 'Maldives', 'Maldives', 'International', 'Luxury Island', '/assets/images/catalog/maldives-island-getaway.webp', 'maldives', 'Maldives Journey', 5, 4, 1890, 'USD', 'international', false),
  ('bali', 'Bali, Indonesia', 'Balance Bali’s coast, temple heritage, and island scenery with a guided highlight excursion during a seven-day stay.', 'Indonesia', 'Bali', 'Bali, Indonesia', 'International', 'Luxury Island', '/assets/images/catalog/bali-sunrise-and-coast.webp', 'bali', 'Bali, Indonesia Journey', 7, 6, 1520, 'USD', 'international', false),
  ('phuket-phi-phi', 'Phuket & Phi Phi Islands, Thailand', 'Combine a Phuket stay with a signature excursion among the islands and coastal scenery of the Andaman Sea.', 'Thailand', 'Phuket', 'Phuket and Phi Phi Islands, Thailand', 'International', 'Luxury Island', '/assets/images/catalog/phuket-coastal-retreat.webp', 'phuket-phi-phi', 'Phuket & Phi Phi Islands, Thailand Journey', 7, 6, 1480, 'USD', 'international', false),
  ('singapore', 'Singapore', 'Discover Singapore’s waterfront and neighbourhoods with a guided city highlight and time to explore independently.', 'Singapore', 'Singapore', 'Singapore', 'International', 'City & Culture', '/assets/images/catalog/singapore-city-break.webp', 'singapore', 'Singapore Journey', 5, 4, 1380, 'USD', 'international', false),
  ('tokyo-kyoto', 'Tokyo & Kyoto, Japan', 'Travel between Tokyo and Kyoto for a first look at Japan’s contemporary capital and historic cultural centre.', 'Japan', 'Tokyo and Kyoto', 'Tokyo and Kyoto, Japan', 'International', 'City & Culture', '/assets/images/catalog/kyoto-temples-and-traditions.webp', 'tokyo-kyoto', 'Tokyo & Kyoto, Japan Journey', 8, 7, 2650, 'USD', 'international', false),
  ('paris', 'Paris, France', 'Spend six days in Paris with a guided city tour and time to explore its celebrated streets, museums, and riverfront.', 'France', 'Paris', 'Paris, France', 'International', 'City & Culture', '/assets/images/catalog/paris-city-and-culture.webp', 'paris', 'Paris, France Journey', 6, 5, 1950, 'USD', 'international', true),
  ('santorini', 'Santorini, Greece', 'Take in Santorini’s volcanic island scenery and Aegean views on a six-day stay with a guided local highlight.', 'Greece', 'Santorini', 'Santorini, Greece', 'International', 'Luxury Island', '/assets/images/catalog/santorini-sunset-escape.webp', 'santorini', 'Santorini, Greece Journey', 6, 5, 2150, 'USD', 'international', false),
  ('amalfi-coast', 'Amalfi Coast, Italy', 'Follow the Amalfi Coast’s cliffside towns and Mediterranean shoreline on a six-day guided coastal escape.', 'Italy', 'Amalfi Coast', 'Campania, Italy', 'International', 'Coast & Beach', '/assets/images/catalog/sicily-coastal-journey.webp', 'amalfi-coast', 'Amalfi Coast, Italy Journey', 6, 5, 2280, 'USD', 'international', false),
  ('swiss-alps-interlaken-zermatt', 'Swiss Alps (Interlaken / Zermatt)', 'Journey through the Swiss Alps with time in Interlaken and Zermatt, framed by mountain and valley scenery.', 'Switzerland', 'Interlaken and Zermatt', 'Bernese Oberland and Valais, Switzerland', 'International', 'Mountains & Lakes', '/assets/images/catalog/swiss-alps-scenic-escape.webp', 'swiss-alps-interlaken-zermatt', 'Swiss Alps (Interlaken / Zermatt) Journey', 7, 6, 2490, 'USD', 'international', false),
  ('barcelona', 'Barcelona, Spain', 'Explore Barcelona’s architecture, neighbourhoods, and Mediterranean setting with a guided city highlight.', 'Spain', 'Barcelona', 'Catalonia, Spain', 'International', 'City & Culture', '/assets/images/catalog/barcelona-art-and-coast.webp', 'barcelona', 'Barcelona, Spain Journey', 6, 5, 1790, 'USD', 'international', false),
  ('istanbul', 'Istanbul, Turkey', 'Discover Istanbul’s historic peninsula and strait-side cityscape on a six-day cultural city break.', 'Türkiye', 'Istanbul', 'Istanbul, Türkiye', 'International', 'City & Culture', '/assets/images/catalog/istanbul-cultural-crossroads.webp', 'istanbul', 'Istanbul, Turkey Journey', 6, 5, 1410, 'USD', 'international', false),
  ('london', 'London, United Kingdom', 'Experience London’s landmarks and riverside neighbourhoods with a guided city tour and time at leisure.', 'United Kingdom', 'London', 'London, United Kingdom', 'International', 'City & Culture', '/assets/images/catalog/london-city-icons.webp', 'london', 'London, United Kingdom Journey', 6, 5, 1850, 'USD', 'international', false),
  ('new-york-city', 'New York City, USA', 'Take in New York’s signature neighbourhoods and skyline on a seven-day city stay with a guided highlight tour.', 'United States', 'New York City', 'New York, United States', 'International', 'City & Culture', '/assets/images/catalog/new-york-city-break.webp', 'new-york-city', 'New York City, USA Journey', 7, 6, 2350, 'USD', 'international', false),
  ('rio-de-janeiro', 'Rio de Janeiro, Brazil', 'Explore Rio de Janeiro’s mountain-backed coastline and city districts on a seven-day guided urban escape.', 'Brazil', 'Rio de Janeiro', 'Rio de Janeiro, Brazil', 'International', 'City & Culture', '/assets/images/catalog/costa-rica-island-adventure.webp', 'rio-de-janeiro', 'Rio de Janeiro, Brazil Journey', 7, 6, 2290, 'USD', 'international', false);

create temporary table catalog_service_details (
  service_group text primary key,
  inclusions text[] not null,
  exclusions text[] not null
) on commit drop;

insert into catalog_service_details (service_group, inclusions, exclusions) values
  ('road-safari',
   array[
     'Return transport from Nairobi in a 4x4 tour Land Cruiser or pop-up-roof safari van',
     'Full-board accommodation at a selected lodge or camp',
     'Experienced English- or Kiswahili-speaking driver-guide',
     'Scheduled game drives and guided nature excursions',
     'Bottled drinking water in the safari vehicle'
   ],
   array[
     'Park or conservancy entry fees, except where bundled in a seasonal resident promotion',
     'Optional activities such as balloon safaris, village visits, boat rides, or bicycle hire',
     'Drinks, gratuities, and personal expenses',
     'Travel and medical insurance'
   ]),
  ('remote-safari',
   array[
     'Return scheduled flights from Wilson Airport or heavy-duty 4x4 expedition transport',
     'Return airstrip transfers at the destination',
     'Full-board accommodation at a selected camp or lodge',
     'Guided game drives or desert and lake excursions',
     'Bottled drinking water during excursions'
   ],
   array[
     'Park or conservancy fees and conservation levies',
     'Optional cultural visits, boat excursions, or scenic flights',
     'Soft drinks, alcoholic beverages, gratuities, and personal expenses',
     'Travel and medical insurance'
   ]),
  ('coast',
   array[
     'Return SGR Madaraka Express, road, or flight transport as selected',
     'Return station or airport transfers to the hotel or resort',
     'Selected accommodation on half-board or all-inclusive basis',
     'One selected local highlight excursion'
   ],
   array[
     'Marine park entry, snorkeling equipment, and water sports unless specified',
     'Lunches on half-board plans, drinks, gratuities, and personal expenses',
     'Travel and medical insurance'
   ]),
  ('mountain',
   array[
     'Return road transport from Nairobi to the trailhead',
     'Mountain hut or camp accommodation and full-board trek meals',
     'Professional certified mountain guide, cook, and porters',
     'Drinking water refills along the trail'
   ],
   array[
     'KWS Mount Kenya National Park entry fees',
     'Personal hiking gear, sleeping bags, and technical clothing',
     'Tips and gratuities for guides and porters',
     'Travel and evacuation insurance'
   ]),
  ('international',
   array[
     'Return international economy flights from Nairobi JKIA with checked baggage allowance',
     'Return private or shared airport transfers at the destination',
     'Selected hotel or resort accommodation on bed-and-breakfast, half-board, or all-inclusive basis',
     'One guided signature city tour or highlight excursion',
     'Local tour coordinator and emergency assistance during travel'
   ],
   array[
     'Visa application fees and travel authorizations where required',
     'Mandatory city or tourist taxes payable at the hotel',
     'Lunches and dinners not specified in the meal plan',
     'Optional excursions, park or museum tickets, gratuities, and personal shopping',
     'Comprehensive travel and medical insurance'
   ]);

insert into public.destinations (
  slug, name, description, country, city, location, category, hero_image_url,
  gallery_images, is_published, is_sample
)
select distinct on (destination_slug)
  destination_slug, destination_name, destination_description, country, city,
  location, category, image_url, array[image_url]::text[], true, false
from verified_catalog
order by destination_slug, package_slug
on conflict (slug) do update set
  name = excluded.name,
  description = excluded.description,
  country = excluded.country,
  city = excluded.city,
  location = excluded.location,
  category = excluded.category,
  hero_image_url = excluded.hero_image_url,
  gallery_images = excluded.gallery_images,
  is_published = true,
  is_sample = false,
  updated_at = now();

insert into public.packages (
  destination_id, slug, name, description, category, duration, nights, price,
  currency, featured_image_url, gallery_images, inclusions, exclusions,
  max_travelers, is_available, is_featured, is_published, is_sample
)
select
  destination.id, catalog.package_slug, catalog.package_name,
  catalog.destination_description, catalog.category, catalog.duration,
  catalog.nights, catalog.price, catalog.currency, catalog.image_url,
  array[catalog.image_url]::text[], service.inclusions, service.exclusions,
  8, true, catalog.is_featured, true, false
from verified_catalog as catalog
join public.destinations as destination on destination.slug = catalog.destination_slug
join catalog_service_details as service on service.service_group = catalog.service_group
on conflict (slug) do update set
  destination_id = excluded.destination_id,
  name = excluded.name,
  description = excluded.description,
  category = excluded.category,
  duration = excluded.duration,
  nights = excluded.nights,
  price = excluded.price,
  currency = excluded.currency,
  featured_image_url = excluded.featured_image_url,
  gallery_images = excluded.gallery_images,
  inclusions = excluded.inclusions,
  exclusions = excluded.exclusions,
  max_travelers = excluded.max_travelers,
  is_available = true,
  is_featured = excluded.is_featured,
  is_published = true,
  is_sample = false,
  updated_at = now();

insert into public.package_images (package_id, storage_path, alt_text, sort_order)
select
  package.id,
  package.featured_image_url,
  'Travel photograph for ' || package.name,
  0
from public.packages as package
join verified_catalog as catalog on catalog.package_slug = package.slug
on conflict (package_id, storage_path) do update set
  alt_text = excluded.alt_text;

update public.packages
set is_available = false, is_published = false, updated_at = now()
where is_sample
  and slug not in (select package_slug from verified_catalog);

update public.destinations as destination
set is_published = false, updated_at = now()
where destination.is_sample
  and not exists (
    select 1
    from public.packages as package
    where package.destination_id = destination.id
      and package.is_published
      and package.is_available
  );

update public.gallery
set is_published = false, updated_at = now()
where description ilike '%Representative sample image%'
   or description ilike 'Illustrative sample image%';

insert into public.gallery (title, description, image_url, category, destination_id, is_published)
select
  destination.name,
  'BlueMoon travel collection photograph.',
  destination.hero_image_url,
  destination.category,
  destination.id,
  true
from public.destinations as destination
where exists (
  select 1 from verified_catalog as catalog
  where catalog.destination_slug = destination.slug
)
and not exists (
  select 1 from public.gallery as existing
  where existing.destination_id = destination.id
    and existing.image_url = destination.hero_image_url
    and existing.deleted_at is null
);

commit;
