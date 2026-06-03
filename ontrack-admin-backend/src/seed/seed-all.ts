import 'dotenv/config';
import mongoose from 'mongoose';
import { env } from '../config/env';

import { seedAdmin } from './seed-admin';
import { seedStores } from './seed-stores';
import { seedUsers } from './seed-users';
import { seedAttendance } from './seed-attendance';
import { seedTargets } from './seed-targets';
import { seedLearning } from './seed-learning';
import { seedTickets } from './seed-tickets';
import { seedSettings } from './seed-settings';
import { seedEmployeeMaster } from './seed-employee-master';

const runSeed = async (): Promise<void> => {
  console.log('\n🌱 ON TRACK Admin Backend — Seed Script');
  console.log('=========================================');

  try {
    console.log(`\n📡 Connecting to MongoDB: ${env.MONGO_URI}`);
    await mongoose.connect(env.MONGO_URI);
    console.log('✅ Connected to MongoDB\n');

    console.log('Step 1: Seeding Admin User...');
    await seedAdmin();

    console.log('Step 2: Seeding Stores (44)...');
    await seedStores();

    console.log('Step 3: Seeding Users (44 managers + 300 staff)...');
    await seedUsers();

    console.log('Step 4: Seeding Attendance Records...');
    await seedAttendance();

    console.log('Step 5: Seeding Targets...');
    await seedTargets();

    console.log('Step 6: Seeding Learning Content...');
    await seedLearning();

    console.log('Step 7: Seeding Tickets...');
    await seedTickets();

    console.log('Step 8: Seeding Settings...');
    await seedSettings();

    console.log('Step 9: Seeding Employee Master (HR data)...');
    await seedEmployeeMaster();

    console.log('\n=========================================');
    console.log('✅ All seed data created successfully!');
    console.log('=========================================');
    console.log('\n🔑 Default Admin Credentials:');
    console.log('   Email    : admin@hometown.com');
    console.log('   Password : admin@123');
    console.log('\n📚 Swagger Docs : http://localhost:5000/api-docs');
    console.log('🏥 Health Check : http://localhost:5000/health\n');
  } catch (error) {
    console.error('\n❌ Seed failed:', error);
    process.exit(1);
  } finally {
    await mongoose.disconnect();
    console.log('📴 MongoDB disconnected');
    process.exit(0);
  }
};

runSeed();
