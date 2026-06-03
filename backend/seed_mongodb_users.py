import os
from datetime import datetime
from dotenv import load_dotenv
from pymongo import MongoClient
from passlib.context import CryptContext

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "ontrack_hometown")

if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI missing in .env")

client = MongoClient(MONGODB_URI)
db = client[MONGODB_DB_NAME]

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str):
    return pwd_context.hash(password)


stores = [
    {
        "store_code": "6068",
        "store_name": "HomeTown Aurangabad – Prozone Mall",
        "city": "Aurangabad",
        "state": "Maharashtra",
        "region": "West India",
        "address": "1st Floor, Unit No. F-10, Prozone Mall, Plot P-80, API Compound, MIDC, Chikalthana, Aurangabad, Maharashtra 431210",
        "phone": "+91-8856046464",
        "manager_name": "Azam Qazi",
        "manager_email": "azam.qazi.manager@hometown.in",
        "status": "ACTIVE"
    }
]

users = [
    {
        "full_name": "Azam Qazi",
        "email": "azam.qazi.manager@hometown.in",
        "password_hash": hash_password("manager@123"),
        "role": "manager",
        "employee_code": "HT-MGR-6068",
        "mobile": "8856046464",
        "department": "Store Operations",
        "designation": "Store Manager",
        "store_code": "6068",
        "store_name": "HomeTown Aurangabad – Prozone Mall",
        "region": "West India",
        "status": "ACTIVE",
        "must_change_password": True,
        "is_active": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    },
    {
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma.staff@hometown.in",
        "password_hash": hash_password("staff@123"),
        "role": "staff",
        "employee_code": "HT-STF-6068-001",
        "mobile": "9000000001",
        "department": "Furniture Sales",
        "designation": "Sales Associate",
        "store_code": "6068",
        "store_name": "HomeTown Aurangabad – Prozone Mall",
        "region": "West India",
        "reporting_manager": "Azam Qazi",
        "reporting_manager_email": "azam.qazi.manager@hometown.in",
        "status": "ACTIVE",
        "must_change_password": True,
        "is_active": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
]


def upsert_store(store):
    db.stores.update_one(
        {"store_code": store["store_code"]},
        {"$set": store},
        upsert=True
    )


def upsert_user(user):
    db.users.update_one(
        {"email": user["email"]},
        {"$set": user},
        upsert=True
    )


for store in stores:
    upsert_store(store)

for user in users:
    upsert_user(user)


db.users.create_index("email", unique=True)
db.stores.create_index("store_code", unique=True)

print("MongoDB stores and users inserted successfully.")
print("Manager: azam.qazi.manager@hometown.in / manager@123")
print("Staff: aarav.sharma.staff@hometown.in / staff@123")
