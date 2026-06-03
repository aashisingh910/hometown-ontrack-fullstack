import { StoreModel } from '../modules/stores/store.model';

const REGIONS = ['North', 'South', 'East', 'West', 'Central'];
const ZONES = ['Zone A', 'Zone B', 'Zone C', 'Zone D', 'Zone E'];

const STORE_DATA = [
  { city: 'Delhi', state: 'Delhi', region: 'North', zone: 'Zone A' },
  { city: 'Gurgaon', state: 'Haryana', region: 'North', zone: 'Zone A' },
  { city: 'Noida', state: 'Uttar Pradesh', region: 'North', zone: 'Zone A' },
  { city: 'Faridabad', state: 'Haryana', region: 'North', zone: 'Zone A' },
  { city: 'Chandigarh', state: 'Punjab', region: 'North', zone: 'Zone A' },
  { city: 'Ludhiana', state: 'Punjab', region: 'North', zone: 'Zone A' },
  { city: 'Amritsar', state: 'Punjab', region: 'North', zone: 'Zone A' },
  { city: 'Jaipur', state: 'Rajasthan', region: 'North', zone: 'Zone A' },
  { city: 'Jodhpur', state: 'Rajasthan', region: 'North', zone: 'Zone A' },
  { city: 'Mumbai', state: 'Maharashtra', region: 'West', zone: 'Zone B' },
  { city: 'Pune', state: 'Maharashtra', region: 'West', zone: 'Zone B' },
  { city: 'Nagpur', state: 'Maharashtra', region: 'West', zone: 'Zone B' },
  { city: 'Ahmedabad', state: 'Gujarat', region: 'West', zone: 'Zone B' },
  { city: 'Surat', state: 'Gujarat', region: 'West', zone: 'Zone B' },
  { city: 'Vadodara', state: 'Gujarat', region: 'West', zone: 'Zone B' },
  { city: 'Rajkot', state: 'Gujarat', region: 'West', zone: 'Zone B' },
  { city: 'Indore', state: 'Madhya Pradesh', region: 'Central', zone: 'Zone C' },
  { city: 'Bhopal', state: 'Madhya Pradesh', region: 'Central', zone: 'Zone C' },
  { city: 'Jabalpur', state: 'Madhya Pradesh', region: 'Central', zone: 'Zone C' },
  { city: 'Raipur', state: 'Chhattisgarh', region: 'Central', zone: 'Zone C' },
  { city: 'Lucknow', state: 'Uttar Pradesh', region: 'Central', zone: 'Zone C' },
  { city: 'Kanpur', state: 'Uttar Pradesh', region: 'Central', zone: 'Zone C' },
  { city: 'Agra', state: 'Uttar Pradesh', region: 'Central', zone: 'Zone C' },
  { city: 'Varanasi', state: 'Uttar Pradesh', region: 'Central', zone: 'Zone C' },
  { city: 'Patna', state: 'Bihar', region: 'East', zone: 'Zone D' },
  { city: 'Kolkata', state: 'West Bengal', region: 'East', zone: 'Zone D' },
  { city: 'Howrah', state: 'West Bengal', region: 'East', zone: 'Zone D' },
  { city: 'Bhubaneswar', state: 'Odisha', region: 'East', zone: 'Zone D' },
  { city: 'Cuttack', state: 'Odisha', region: 'East', zone: 'Zone D' },
  { city: 'Ranchi', state: 'Jharkhand', region: 'East', zone: 'Zone D' },
  { city: 'Guwahati', state: 'Assam', region: 'East', zone: 'Zone D' },
  { city: 'Chennai', state: 'Tamil Nadu', region: 'South', zone: 'Zone E' },
  { city: 'Coimbatore', state: 'Tamil Nadu', region: 'South', zone: 'Zone E' },
  { city: 'Madurai', state: 'Tamil Nadu', region: 'South', zone: 'Zone E' },
  { city: 'Bengaluru', state: 'Karnataka', region: 'South', zone: 'Zone E' },
  { city: 'Mysuru', state: 'Karnataka', region: 'South', zone: 'Zone E' },
  { city: 'Mangaluru', state: 'Karnataka', region: 'South', zone: 'Zone E' },
  { city: 'Hyderabad', state: 'Telangana', region: 'South', zone: 'Zone E' },
  { city: 'Warangal', state: 'Telangana', region: 'South', zone: 'Zone E' },
  { city: 'Visakhapatnam', state: 'Andhra Pradesh', region: 'South', zone: 'Zone E' },
  { city: 'Vijayawada', state: 'Andhra Pradesh', region: 'South', zone: 'Zone E' },
  { city: 'Kochi', state: 'Kerala', region: 'South', zone: 'Zone E' },
  { city: 'Thiruvananthapuram', state: 'Kerala', region: 'South', zone: 'Zone E' },
  { city: 'Kozhikode', state: 'Kerala', region: 'South', zone: 'Zone E' },
];

export const seedStores = async (): Promise<void> => {
  const count = await StoreModel.countDocuments();
  if (count >= 44) { console.log('  ✓ Stores already seeded'); return; }

  const stores = STORE_DATA.map((s, i) => ({
    storeCode: `HT${String(i + 1).padStart(3, '0')}`,
    storeName: `HomeTown ${s.city}`,
    city: s.city,
    state: s.state,
    region: s.region,
    zone: s.zone,
    address: `${i + 1} Main Road, ${s.city}, ${s.state}`,
    latitude: 18 + Math.random() * 15,
    longitude: 73 + Math.random() * 20,
    geofenceRadiusMeters: 200,
    openingTime: '09:00',
    closingTime: '21:00',
    status: 'ACTIVE',
  }));

  await StoreModel.insertMany(stores);
  console.log(`  ✓ ${stores.length} stores created`);
};
