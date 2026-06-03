# ON TRACK — Admin Backend

> Production-ready Node.js + TypeScript backend for the **ON TRACK Web Admin Dashboard**  
> Built for **HomeTown / Praxis Home Retail** workforce management

---

## 📌 Project Overview

ON TRACK Admin Backend powers the Web Admin Dashboard for HomeTown retail stores. It provides complete REST APIs for admin-only operations covering store management, staff management, attendance monitoring, learning management, ticket escalation, reports, and more.

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Runtime | Node.js |
| Framework | Express.js |
| Language | TypeScript |
| Database | MongoDB + Mongoose |
| Auth | JWT (jsonwebtoken) |
| Password | bcryptjs |
| Validation | Zod |
| API Docs | Swagger UI (swagger-jsdoc) |
| Security | Helmet, CORS, Rate Limiting |
| Architecture | Modular Monolith — Controller → Service → Repository |

---

## 📁 Folder Structure

```
ontrack-admin-backend/
├── src/
│   ├── app.ts                  # Express app setup
│   ├── server.ts               # HTTP server entry point
│   ├── config/
│   │   ├── env.ts              # Environment variables
│   │   ├── database.ts         # MongoDB connection
│   │   ├── cors.ts             # CORS configuration
│   │   └── swagger.ts          # Swagger spec
│   ├── common/
│   │   ├── constants/          # Roles, permissions, status enums
│   │   ├── middleware/         # Auth, admin, error, validate, audit, rate-limit
│   │   ├── utils/              # api-response, async-handler, pagination, jwt, password
│   │   └── types/              # Express type extensions
│   ├── modules/
│   │   ├── auth/               # Login, me, logout, change-password
│   │   ├── admin-dashboard/    # KPIs, trends, summaries
│   │   ├── stores/             # Store CRUD + health
│   │   ├── regions/            # Region CRUD + performance
│   │   ├── users/              # Users, managers, staff
│   │   ├── attendance/         # Monitoring + corrections
│   │   ├── leaves/             # Leave approval/rejection
│   │   ├── targets/            # Target management + bulk import
│   │   ├── courses/            # Course management + assign
│   │   ├── quizzes/            # Quiz management + results
│   │   ├── assignments/        # Assignment + submission review
│   │   ├── checklists/         # Checklist + submissions
│   │   ├── announcements/      # Announcements + read status
│   │   ├── tickets/            # Ticket management + comments
│   │   ├── documents/          # Document approval
│   │   ├── rewards/            # Reward management + assign
│   │   ├── certificates/       # Certificate generation
│   │   ├── reports/            # All report endpoints
│   │   ├── audit-logs/         # Audit trail
│   │   └── settings/           # App settings
│   └── seed/
│       ├── seed-admin.ts
│       ├── seed-stores.ts      # 44 HomeTown stores
│       ├── seed-users.ts       # 44 managers + 300 staff
│       ├── seed-attendance.ts
│       ├── seed-targets.ts
│       ├── seed-learning.ts    # Courses, quizzes, assignments, checklists, announcements
│       ├── seed-tickets.ts
│       ├── seed-settings.ts
│       └── seed-all.ts         # Master seed runner
├── .env.example
├── package.json
├── tsconfig.json
└── README.md
```

---

## ⚙️ Setup Instructions

### 1. Clone and install dependencies

```bash
git clone <repo-url>
cd ontrack-admin-backend
npm install
```

### 2. Environment setup

```bash
cp .env.example .env
# Edit .env with your values
```

`.env` contents:
```env
PORT=5000
NODE_ENV=development
MONGO_URI=mongodb://127.0.0.1:27017/ontrack_admin
JWT_SECRET=ontrack_admin_super_secret_key
JWT_EXPIRES_IN=7d
BCRYPT_SALT_ROUNDS=10
CORS_ORIGIN=http://localhost:3000,http://localhost:5173
APP_NAME=ON TRACK
COMPANY_NAME=HomeTown
```

### 3. MongoDB Setup

Make sure MongoDB is running locally:

```bash
# macOS (Homebrew)
brew services start mongodb-community

# Ubuntu / Debian
sudo systemctl start mongod

# Verify connection
mongosh mongodb://127.0.0.1:27017/ontrack_admin
```

### 4. Run development server

```bash
npm run dev
```

Server starts at: **http://localhost:5000**

### 5. Seed database

```bash
npm run seed
```

This creates:
- 1 Admin user
- 44 HomeTown stores (all regions)
- 44 Managers (one per store)
- 300 Staff members
- 30 days of attendance records
- Targets, courses, quizzes, assignments
- Checklists, announcements, tickets
- Default settings

### 6. Build for production

```bash
npm run build
npm start
```

---

## 🔑 Default Admin Login

| Field | Value |
|---|---|
| **Email** | `admin@hometown.com` |
| **Password** | `admin@123` |
| **Role** | `ADMIN` |

---

## 📚 Swagger Docs

```
http://localhost:5000/api-docs
```

Authorize with `Bearer <token>` from the login response.

---

## 🔗 API Module List

| Module | Base Path |
|---|---|
| Auth | `/api/v1/auth` |
| Dashboard | `/api/v1/admin/dashboard` |
| Stores | `/api/v1/admin/stores` |
| Regions | `/api/v1/admin/regions` |
| Users | `/api/v1/admin/users` |
| Managers | `/api/v1/admin/managers` |
| Staff | `/api/v1/admin/staff` |
| Attendance | `/api/v1/admin/attendance` |
| Leaves | `/api/v1/admin/leaves` |
| Targets | `/api/v1/admin/targets` |
| Courses | `/api/v1/admin/courses` |
| Quizzes | `/api/v1/admin/quizzes` |
| Assignments | `/api/v1/admin/assignments` |
| Checklists | `/api/v1/admin/checklists` |
| Announcements | `/api/v1/admin/announcements` |
| Tickets | `/api/v1/admin/tickets` |
| Documents | `/api/v1/admin/documents` |
| Rewards | `/api/v1/admin/rewards` |
| Certificates | `/api/v1/admin/certificates` |
| Reports | `/api/v1/admin/reports` |
| Audit Logs | `/api/v1/admin/audit-logs` |
| Settings | `/api/v1/admin/settings` |

---

## 🧪 cURL Examples

### Admin Login
```bash
curl -X POST http://localhost:5000/api/v1/auth/admin/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@hometown.com","password":"admin@123"}'
```

**Response:**
```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "accessToken": "<jwt-token>",
    "user": {
      "id": "...",
      "fullName": "Super Admin",
      "email": "admin@hometown.com",
      "role": "ADMIN"
    }
  }
}
```

> Save the `accessToken` and use it as `TOKEN` in all subsequent requests:
> ```bash
> export TOKEN="<your-jwt-token>"
> ```

---

### Get Dashboard KPIs
```bash
curl http://localhost:5000/api/v1/admin/dashboard/kpis \
  -H "Authorization: Bearer $TOKEN"
```

---

### Create Store
```bash
curl -X POST http://localhost:5000/api/v1/admin/stores \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "storeCode": "HT045",
    "storeName": "HomeTown Surat Main",
    "city": "Surat",
    "state": "Gujarat",
    "region": "West",
    "zone": "Zone B",
    "address": "45 Ring Road, Surat, Gujarat",
    "geofenceRadiusMeters": 200,
    "openingTime": "09:00",
    "closingTime": "21:00"
  }'
```

---

### Create Manager
```bash
curl -X POST http://localhost:5000/api/v1/admin/managers \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "fullName": "Rajesh Sharma",
    "email": "rajesh.sharma@hometown.com",
    "mobile": "9876543210",
    "password": "Manager@123",
    "designation": "Store Manager",
    "department": "Operations",
    "storeId": "<store-id>"
  }'
```

---

### Create Staff
```bash
curl -X POST http://localhost:5000/api/v1/admin/staff \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "fullName": "Priya Nair",
    "email": "priya.nair@hometown.com",
    "mobile": "9123456789",
    "password": "Staff@123",
    "designation": "Sales Associate",
    "department": "Sales",
    "storeId": "<store-id>"
  }'
```

---

### Get Attendance Summary
```bash
curl "http://localhost:5000/api/v1/admin/attendance/summary?dateFrom=2024-01-01&dateTo=2024-01-31" \
  -H "Authorization: Bearer $TOKEN"
```

---

### Create Course
```bash
curl -X POST http://localhost:5000/api/v1/admin/courses \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Furniture Care & Maintenance",
    "description": "Learn how to advise customers on caring for HomeTown furniture",
    "category": "Product Training",
    "assignedRole": "STAFF",
    "status": "ACTIVE",
    "contentSections": [
      { "title": "Wood Furniture Care", "paragraph": "Always use a dry cloth to clean wooden furniture.", "order": 1 },
      { "title": "Fabric Sofa Care", "paragraph": "Use fabric cleaner spray for fabric sofas.", "order": 2 }
    ]
  }'
```

---

### Create Assignment
```bash
curl -X POST http://localhost:5000/api/v1/admin/assignments \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Weekly Customer Feedback Report",
    "description": "Collect and submit 5 customer feedback forms from your store this week.",
    "assignedRole": "STAFF",
    "status": "ACTIVE",
    "dueDate": "2024-12-31"
  }'
```

---

### Create Checklist
```bash
curl -X POST http://localhost:5000/api/v1/admin/checklists \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Daily Store Opening Checklist",
    "checklistType": "STORE_OPENING",
    "assignedRole": "MANAGER",
    "status": "ACTIVE",
    "items": [
      { "title": "All lights operational", "required": true },
      { "title": "POS systems checked", "required": true },
      { "title": "Staff attendance marked", "required": true }
    ]
  }'
```

---

### Create Announcement
```bash
curl -X POST http://localhost:5000/api/v1/admin/announcements \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Republic Day Mega Sale Guidelines",
    "description": "All stores must display Republic Day offer banners from 20th January. Staff briefing is mandatory.",
    "type": "FESTIVE_CAMPAIGN",
    "priority": "HIGH",
    "targetRole": "STAFF"
  }'
```

---

### Get Attendance Report
```bash
curl "http://localhost:5000/api/v1/admin/reports/attendance?dateFrom=2024-01-01&dateTo=2024-01-31&storeId=<store-id>" \
  -H "Authorization: Bearer $TOKEN"
```

---

### Get Store Performance Report
```bash
curl "http://localhost:5000/api/v1/admin/reports/store-performance?region=South" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 📋 Response Format

### Success
```json
{
  "success": true,
  "message": "Data fetched successfully",
  "data": { ... }
}
```

### Paginated List
```json
{
  "success": true,
  "message": "Stores fetched successfully",
  "data": {
    "data": [ ... ],
    "pagination": {
      "total": 44,
      "page": 1,
      "limit": 20,
      "totalPages": 3,
      "hasNext": true,
      "hasPrev": false
    }
  }
}
```

### Error
```json
{
  "success": false,
  "message": "Something went wrong",
  "error": "Error details"
}
```

---

## 🔒 Authentication

All `/api/v1/admin/*` routes require:
```
Authorization: Bearer <jwt-token>
```

Token is obtained from `POST /api/v1/auth/admin/login`.  
Only users with `role: ADMIN` can access admin endpoints.

---

## 📊 List API Query Params

All list endpoints support:

| Param | Description |
|---|---|
| `page` | Page number (default: 1) |
| `limit` | Items per page (default: 20, max: 100) |
| `search` | Search keyword |
| `status` | Filter by status |
| `storeId` | Filter by store |
| `region` | Filter by region |
| `dateFrom` | Start date filter |
| `dateTo` | End date filter |

---

## 🔍 Audit Logs

The following actions are automatically logged:
- Admin login
- Create/Update/Delete user
- Create/Update store
- Approve/Reject leave
- Approve/Reject document
- Create course / assignment / checklist
- Update ticket status
- Update settings

---

## 🚀 Scripts

| Command | Description |
|---|---|
| `npm run dev` | Start development server with hot reload |
| `npm run build` | Compile TypeScript to JavaScript |
| `npm start` | Run compiled production build |
| `npm run seed` | Seed all data into MongoDB |
