import json
import random
from pathlib import Path
from datetime import datetime

random.seed(6068)

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(exist_ok=True)

USERS_FILE = STORAGE_DIR / "users.json"
STORES_FILE = STORAGE_DIR / "stores.json"

NOW = datetime.utcnow().isoformat()

MIN_STAFF_PER_STORE = 10
MAX_STAFF_PER_STORE = 15

STORES = [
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
        "manager_mobile": "8856046464",
    },
    {
        "store_code": "6036",
        "store_name": "HomeTown Bhubaneswar – Janpath Satyanagar",
        "city": "Bhubaneswar",
        "state": "Odisha",
        "region": "East India",
        "address": "Santosh Plaza, No. 5, Janpath Road, Opposite Kendriya Vidyalaya, Satya Nagar, Bhubaneswar, Odisha 751007",
        "phone": "+91-7008960212",
        "manager_name": "Alok Ranjan Sahoo",
        "manager_email": "alok.ranjan.sahoo.manager@hometown.in",
        "manager_mobile": "7008960212",
    },
    {
        "store_code": "6098",
        "store_name": "HomeTown Guwahati – Surekha Commercial",
        "city": "Guwahati",
        "state": "Assam",
        "region": "East India",
        "address": "Surekha Commercial Complex, Inest Tower, Plot No. 2B, Lachit Nagar Main Road, Ulubari, Guwahati, Assam 781007",
        "phone": "+91-9101635732",
        "manager_name": "Firoze Tauhid",
        "manager_email": "firoze.tauhid.manager@hometown.in",
        "manager_mobile": "9101635732",
    },
    {
        "store_code": "6357",
        "store_name": "HomeTown Kolkata – Diamond Plaza",
        "city": "Kolkata",
        "state": "West Bengal",
        "region": "East India",
        "address": "3rd Floor, Diamond Plaza, 68 Jessore Road, Satgachi, Near Nager Bazaar, South Dum Dum, Kolkata, West Bengal 700055",
        "phone": "+91-9007392676",
        "manager_name": "Niladri Sanyal",
        "manager_email": "niladri.sanyal.manager@hometown.in",
        "manager_mobile": "9007392676",
    },
    {
        "store_code": "6352",
        "store_name": "HomeTown Kolkata – Bhawanipore Homeland Mall",
        "city": "Kolkata",
        "state": "West Bengal",
        "region": "East India",
        "address": "2nd Floor, Merlin Homeland Mall, 18B, Ashutosh Mukherjee Road, Lala Lajpat Rai Sarani, Bhowanipore, Kolkata, West Bengal 700020",
        "phone": "+91-9836217844",
        "manager_name": "Sarbajit Dutta Gupta",
        "manager_email": "sarbajit.dutta.gupta.manager@hometown.in",
        "manager_mobile": "9836217844",
    },
    {
        "store_code": "6140",
        "store_name": "HomeTown Lucknow – Gomti Nagar",
        "city": "Lucknow",
        "state": "Uttar Pradesh",
        "region": "North India",
        "address": "Plot No. 48 BV / 384, Vibhuti Khand, Faizabad Road, Opposite Sushma Hospital / Apna Bazaar, Gomti Nagar, Lucknow, Uttar Pradesh 226010",
        "phone": "+91-9559406777",
        "manager_name": "Ashutosh Aurora",
        "manager_email": "ashutosh.aurora.manager@hometown.in",
        "manager_mobile": "9559406777",
    },
    {
        "store_code": "6343",
        "store_name": "HomeTown Nagpur – Landmark Tower",
        "city": "Nagpur",
        "state": "Maharashtra",
        "region": "West India",
        "address": "3rd Floor, Landmark Building, Plot No. 5 & 6, Wardha Road, Above Big Bazaar, Sahu Colony, Ramdaspeth, Nagpur, Maharashtra 440012",
        "phone": "+91-9752412838",
        "manager_name": "Manoj Rout",
        "manager_email": "manoj.rout.manager@hometown.in",
        "manager_mobile": "9752412838",
    },
    {
        "store_code": "6063",
        "store_name": "HomeTown Nashik – City Centre Mall",
        "city": "Nashik",
        "state": "Maharashtra",
        "region": "West India",
        "address": "2nd Floor, City Centre Mall, Untwadi Road, Lavate Nagar, Parijat Nagar, Nashik, Maharashtra 422009",
        "phone": "+91-8446886473",
        "manager_name": "Sudhir Salian",
        "manager_email": "sudhir.salian.manager@hometown.in",
        "manager_mobile": "8446886473",
    },
    {
        "store_code": "6139",
        "store_name": "HomeTown Patna – Bhavya Iconic Tower",
        "city": "Patna",
        "state": "Bihar",
        "region": "East India",
        "address": "Plot No. 87, Bhavya Iconic Tower, Gola Road Crossing, Bailey Road, Danapur, Patna, Bihar 801503",
        "phone": "+91-9709472180",
        "manager_name": "Abhishek Mishra",
        "manager_email": "abhishek.mishra.manager@hometown.in",
        "manager_mobile": "9709472180",
    },
    {
        "store_code": "6150",
        "store_name": "HomeTown Pune – Seasons Mall",
        "city": "Pune",
        "state": "Maharashtra",
        "region": "West India",
        "address": "Seasons Mall, Magarpatta Police Station Road, Magarpatta City, Hadapsar, Pune, Maharashtra 411013",
        "phone": "+91-7710066783",
        "manager_name": "Sujit Trimbak Chautmahal",
        "manager_email": "sujit.trimbak.chautmahal.manager@hometown.in",
        "manager_mobile": "7710066783",
    },
    {
        "store_code": "6144",
        "store_name": "HomeTown Raipur – City Center Mall Pandri",
        "city": "Raipur",
        "state": "Chhattisgarh",
        "region": "Central India",
        "address": "1st Floor, Chhattisgarh City Center Mall, Opposite EPF Building, Pandri Road, Devendra Nagar, Pandri, Raipur, Chhattisgarh 492001",
        "phone": "+91-9406412902",
        "manager_name": "Shankar Barman",
        "manager_email": "shankar.barman.manager@hometown.in",
        "manager_mobile": "9406412902",
    },
    {
        "store_code": "6346",
        "store_name": "HomeTown Siliguri – Cosmos Mall",
        "city": "Siliguri",
        "state": "West Bengal",
        "region": "East India",
        "address": "3rd Floor, Cosmos Mall, 2nd Mile, Sevoke Road, Dasrath Pally, Bhanu Nagar, Siliguri, West Bengal 734001",
        "phone": "+91-9832072365",
        "manager_name": "Himansu Sekhar Nayak",
        "manager_email": "himansu.sekhar.nayak.manager@hometown.in",
        "manager_mobile": "9832072365",
    },
    {
        "store_code": "6095",
        "store_name": "HomeTown Visakhapatnam – CMR Central Mall",
        "city": "Visakhapatnam",
        "state": "Andhra Pradesh",
        "region": "South India",
        "address": "2nd Floor, CMR Central Mall, Survey No. 67, 1-35 Rama Talkies Road, Opposite Swarna Bharati Indoor Stadium, New Resapuvanipalem, Maddilapalem, Visakhapatnam, Andhra Pradesh 530013",
        "phone": "+91-8008714448",
        "manager_name": "Satyanarayana Reddy",
        "manager_email": "satyanarayana.reddy.manager@hometown.in",
        "manager_mobile": "8008714448",
    },
]

# Base 10 staff per store (guaranteed)
BASE_STAFF_BY_STORE = {
    "6068": [
        ("Aarav Sharma", "Furniture Sales", "Sales Associate"),
        ("Ananya Patil", "Home Décor Sales", "Customer Advisor"),
        ("Rohan Deshmukh", "Modular Kitchen", "Design Consultant"),
        ("Pooja Kulkarni", "Mattresses", "Product Advisor"),
        ("Nikhil Joshi", "Customer Service", "Store Executive"),
        ("Sneha Raut", "Furniture Sales", "Senior Sales Associate"),
        ("Harsh Mehta", "Visual Merchandising", "Floor Executive"),
        ("Ritika Pawar", "Store Operations", "Store Executive"),
        ("Amit More", "Furniture Sales", "Product Advisor"),
        ("Kavya Shinde", "Home Décor Sales", "Sales Associate"),
    ],
    "6036": [
        ("Aditya Sahoo", "Furniture Sales", "Sales Associate"),
        ("Diya Das", "Home Décor Sales", "Customer Advisor"),
        ("Pranav Mohanty", "Modular Kitchen", "Design Consultant"),
        ("Meera Nayak", "Mattresses", "Product Advisor"),
        ("Rahul Behera", "Customer Service", "Store Executive"),
        ("Naina Mishra", "Furniture Sales", "Senior Sales Associate"),
        ("Kunal Pradhan", "Visual Merchandising", "Floor Executive"),
        ("Ishita Panda", "Store Operations", "Store Executive"),
        ("Dev Patra", "Furniture Sales", "Product Advisor"),
        ("Sakshi Rout", "Home Décor Sales", "Sales Associate"),
    ],
    "6098": [
        ("Vihaan Bora", "Furniture Sales", "Sales Associate"),
        ("Aditi Deka", "Home Décor Sales", "Customer Advisor"),
        ("Arjun Kalita", "Modular Kitchen", "Design Consultant"),
        ("Riya Baruah", "Mattresses", "Product Advisor"),
        ("Yash Gogoi", "Customer Service", "Store Executive"),
        ("Priya Saikia", "Furniture Sales", "Senior Sales Associate"),
        ("Saurabh Das", "Visual Merchandising", "Floor Executive"),
        ("Tanvi Nath", "Store Operations", "Store Executive"),
        ("Ritesh Sharma", "Furniture Sales", "Product Advisor"),
        ("Ankita Barman", "Home Décor Sales", "Sales Associate"),
    ],
    "6357": [
        ("Kabir Chatterjee", "Furniture Sales", "Sales Associate"),
        ("Ananya Ghosh", "Home Décor Sales", "Customer Advisor"),
        ("Siddharth Bose", "Modular Kitchen", "Design Consultant"),
        ("Radhika Mukherjee", "Mattresses", "Product Advisor"),
        ("Aniket Dutta", "Customer Service", "Store Executive"),
        ("Neha Banerjee", "Furniture Sales", "Senior Sales Associate"),
        ("Deepak Roy", "Visual Merchandising", "Floor Executive"),
        ("Swati Sen", "Store Operations", "Store Executive"),
        ("Nitin Pal", "Furniture Sales", "Product Advisor"),
        ("Mansi Sarkar", "Home Décor Sales", "Sales Associate"),
    ],
    "6352": [
        ("Reyansh Gupta", "Furniture Sales", "Sales Associate"),
        ("Kavya Dutta", "Home Décor Sales", "Customer Advisor"),
        ("Tanish Saha", "Modular Kitchen", "Design Consultant"),
        ("Shruti Ghosh", "Mattresses", "Product Advisor"),
        ("Gaurav Basu", "Customer Service", "Store Executive"),
        ("Simran Paul", "Furniture Sales", "Senior Sales Associate"),
        ("Sameer Lahiri", "Visual Merchandising", "Floor Executive"),
        ("Prachi Mitra", "Store Operations", "Store Executive"),
        ("Raghav Nandi", "Furniture Sales", "Product Advisor"),
        ("Nidhi Roy", "Home Décor Sales", "Sales Associate"),
    ],
    "6140": [
        ("Atharv Tiwari", "Furniture Sales", "Sales Associate"),
        ("Myra Srivastava", "Home Décor Sales", "Customer Advisor"),
        ("Vivaan Yadav", "Modular Kitchen", "Design Consultant"),
        ("Ira Mishra", "Mattresses", "Product Advisor"),
        ("Krishna Pandey", "Customer Service", "Store Executive"),
        ("Saanvi Tripathi", "Furniture Sales", "Senior Sales Associate"),
        ("Ishaan Verma", "Visual Merchandising", "Floor Executive"),
        ("Divya Saxena", "Store Operations", "Store Executive"),
        ("Shaurya Singh", "Furniture Sales", "Product Advisor"),
        ("Kritika Agarwal", "Home Décor Sales", "Sales Associate"),
    ],
    "6343": [
        ("Rohan Raut", "Furniture Sales", "Sales Associate"),
        ("Aanya Deshpande", "Home Décor Sales", "Customer Advisor"),
        ("Nikhil Kulkarni", "Modular Kitchen", "Design Consultant"),
        ("Pooja Joshi", "Mattresses", "Product Advisor"),
        ("Harsh Pawar", "Customer Service", "Store Executive"),
        ("Sneha More", "Furniture Sales", "Senior Sales Associate"),
        ("Amit Shinde", "Visual Merchandising", "Floor Executive"),
        ("Ritika Patil", "Store Operations", "Store Executive"),
        ("Saurabh Mehta", "Furniture Sales", "Product Advisor"),
        ("Kavya Rane", "Home Décor Sales", "Sales Associate"),
    ],
    "6063": [
        ("Dev Salunkhe", "Furniture Sales", "Sales Associate"),
        ("Neha Jadhav", "Home Décor Sales", "Customer Advisor"),
        ("Kunal Bhosale", "Modular Kitchen", "Design Consultant"),
        ("Tanvi Kadam", "Mattresses", "Product Advisor"),
        ("Pranav Chavan", "Customer Service", "Store Executive"),
        ("Priya Gaikwad", "Furniture Sales", "Senior Sales Associate"),
        ("Ritesh Sawant", "Visual Merchandising", "Floor Executive"),
        ("Ankita Sonawane", "Store Operations", "Store Executive"),
        ("Yash Patil", "Furniture Sales", "Product Advisor"),
        ("Mansi Wagh", "Home Décor Sales", "Sales Associate"),
    ],
    "6139": [
        ("Aarav Mishra", "Furniture Sales", "Sales Associate"),
        ("Diya Prasad", "Home Décor Sales", "Customer Advisor"),
        ("Aditya Jha", "Modular Kitchen", "Design Consultant"),
        ("Meera Sinha", "Mattresses", "Product Advisor"),
        ("Rahul Kumar", "Customer Service", "Store Executive"),
        ("Naina Thakur", "Furniture Sales", "Senior Sales Associate"),
        ("Kabir Singh", "Visual Merchandising", "Floor Executive"),
        ("Ishita Verma", "Store Operations", "Store Executive"),
        ("Nitin Pandey", "Furniture Sales", "Product Advisor"),
        ("Sakshi Raj", "Home Décor Sales", "Sales Associate"),
    ],
    "6150": [
        ("Vihaan Chavan", "Furniture Sales", "Sales Associate"),
        ("Aditi Kulkarni", "Home Décor Sales", "Customer Advisor"),
        ("Arjun Deshmukh", "Modular Kitchen", "Design Consultant"),
        ("Riya Joshi", "Mattresses", "Product Advisor"),
        ("Yash Pawar", "Customer Service", "Store Executive"),
        ("Priya Patil", "Furniture Sales", "Senior Sales Associate"),
        ("Saurabh Shinde", "Visual Merchandising", "Floor Executive"),
        ("Tanvi More", "Store Operations", "Store Executive"),
        ("Raghav Mehta", "Furniture Sales", "Product Advisor"),
        ("Ankita Rane", "Home Décor Sales", "Sales Associate"),
    ],
    "6144": [
        ("Siddharth Barman", "Furniture Sales", "Sales Associate"),
        ("Kavya Sahu", "Home Décor Sales", "Customer Advisor"),
        ("Aniket Verma", "Modular Kitchen", "Design Consultant"),
        ("Shruti Tiwari", "Mattresses", "Product Advisor"),
        ("Gaurav Yadav", "Customer Service", "Store Executive"),
        ("Simran Agrawal", "Furniture Sales", "Senior Sales Associate"),
        ("Sameer Soni", "Visual Merchandising", "Floor Executive"),
        ("Prachi Jain", "Store Operations", "Store Executive"),
        ("Deepak Dewangan", "Furniture Sales", "Product Advisor"),
        ("Nidhi Patel", "Home Décor Sales", "Sales Associate"),
    ],
    "6346": [
        ("Atharv Nayak", "Furniture Sales", "Sales Associate"),
        ("Myra Roy", "Home Décor Sales", "Customer Advisor"),
        ("Vivaan Ghosh", "Modular Kitchen", "Design Consultant"),
        ("Ira Das", "Mattresses", "Product Advisor"),
        ("Krishna Sen", "Customer Service", "Store Executive"),
        ("Saanvi Sarkar", "Furniture Sales", "Senior Sales Associate"),
        ("Ishaan Pal", "Visual Merchandising", "Floor Executive"),
        ("Divya Bhattacharya", "Store Operations", "Store Executive"),
        ("Shaurya Dey", "Furniture Sales", "Product Advisor"),
        ("Kritika Sanyal", "Home Décor Sales", "Sales Associate"),
    ],
    "6095": [
        ("Rohan Reddy", "Furniture Sales", "Sales Associate"),
        ("Aanya Naidu", "Home Décor Sales", "Customer Advisor"),
        ("Nikhil Rao", "Modular Kitchen", "Design Consultant"),
        ("Pooja Varma", "Mattresses", "Product Advisor"),
        ("Harsh Kumar", "Customer Service", "Store Executive"),
        ("Sneha Devi", "Furniture Sales", "Senior Sales Associate"),
        ("Amit Prasad", "Visual Merchandising", "Floor Executive"),
        ("Ritika Rao", "Store Operations", "Store Executive"),
        ("Saurabh Naik", "Furniture Sales", "Product Advisor"),
        ("Kavya Reddy", "Home Décor Sales", "Sales Associate"),
    ],
}

# Extra staff pool — drawn randomly to reach 10-15 per store
EXTRA_STAFF_POOL = [
    ("Aryan Kapoor", "Furniture Sales", "Sales Associate"),
    ("Bhavna Jain", "Home Décor Sales", "Customer Advisor"),
    ("Chirag Patel", "Modular Kitchen", "Design Consultant"),
    ("Deepika Nair", "Mattresses", "Product Advisor"),
    ("Eshan Malhotra", "Customer Service", "Store Executive"),
    ("Falak Shaikh", "Furniture Sales", "Sales Associate"),
    ("Gaurav Tiwari", "Store Operations", "Floor Executive"),
    ("Hina Qureshi", "Furniture Sales", "Sales Associate"),
    ("Ishan Mehta", "Home Décor Sales", "Customer Advisor"),
    ("Jaya Soni", "Visual Merchandising", "Floor Executive"),
    ("Karan Agarwal", "Furniture Sales", "Senior Sales Associate"),
    ("Lavanya Pillai", "Home Décor Sales", "Sales Associate"),
    ("Mohit Sharma", "Modular Kitchen", "Design Consultant"),
    ("Neelam Gupta", "Mattresses", "Product Advisor"),
    ("Om Prakash Singh", "Furniture Sales", "Sales Associate"),
    ("Pankaj Yadav", "Customer Service", "Store Executive"),
    ("Qureshi Ansari", "Furniture Sales", "Product Advisor"),
    ("Roshni Dubey", "Store Operations", "Store Executive"),
    ("Sunny Pandey", "Furniture Sales", "Sales Associate"),
    ("Tulsi Desai", "Home Décor Sales", "Customer Advisor"),
    ("Uday Shankar", "Visual Merchandising", "Floor Executive"),
    ("Varsha Kumari", "Furniture Sales", "Sales Associate"),
    ("Wasim Akram", "Customer Service", "Store Executive"),
    ("Xenia D'Souza", "Home Décor Sales", "Sales Associate"),
    ("Yogesh Patil", "Furniture Sales", "Product Advisor"),
    ("Zara Khan", "Store Operations", "Store Executive"),
    ("Akash Rajput", "Furniture Sales", "Sales Associate"),
    ("Bhumi Patel", "Home Décor Sales", "Customer Advisor"),
    ("Chetan Solanki", "Modular Kitchen", "Design Consultant"),
    ("Dimple Chauhan", "Mattresses", "Product Advisor"),
    ("Ekta Verma", "Furniture Sales", "Senior Sales Associate"),
    ("Farhan Sheikh", "Customer Service", "Store Executive"),
    ("Geeta Negi", "Visual Merchandising", "Floor Executive"),
    ("Hemant Rawat", "Furniture Sales", "Product Advisor"),
    ("Isha Tripathi", "Store Operations", "Store Executive"),
    ("Jay Panchal", "Furniture Sales", "Sales Associate"),
    ("Komal Rathore", "Home Décor Sales", "Customer Advisor"),
    ("Lokesh Sharma", "Modular Kitchen", "Design Consultant"),
    ("Megha Bisht", "Furniture Sales", "Sales Associate"),
    ("Naveen Kumar", "Customer Service", "Store Executive"),
]


def slugify_name(name: str) -> str:
    return ".".join(name.lower().replace("-", " ").split())


def read_json(path: Path):
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def write_json(path: Path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def rand_stats():
    courses_total = random.randint(4, 8)
    courses_completed = random.randint(0, courses_total)
    return {
        "attendance_percentage": random.randint(72, 99),
        "target_percentage": random.randint(40, 95),
        "courses_completed": courses_completed,
        "courses_total": courses_total,
        "assignments_pending": random.randint(0, 4),
        "certificates_count": random.randint(1, courses_completed + 1),
    }


def build_data():
    users = []
    stores = []

    # Shuffle a copy of the extra pool so distribution is random but stable (seeded)
    extra_pool = list(EXTRA_STAFF_POOL)
    random.shuffle(extra_pool)
    extra_idx = 0

    for store in STORES:
        store_code = store["store_code"]
        manager_id = f"manager-{store_code}"
        manager_name = store["manager_name"]
        manager_email = store["manager_email"]

        base_staff = list(BASE_STAFF_BY_STORE[store_code])
        target_count = random.randint(MIN_STAFF_PER_STORE, MAX_STAFF_PER_STORE)
        extra_needed = max(0, target_count - len(base_staff))

        staff_list = list(base_staff)
        for _ in range(extra_needed):
            staff_list.append(extra_pool[extra_idx % len(extra_pool)])
            extra_idx += 1

        team_size = len(staff_list)

        store_record = {
            "id": f"store-{store_code}",
            "store_code": store_code,
            "store_name": store["store_name"],
            "city": store["city"],
            "state": store["state"],
            "region": store["region"],
            "address": store["address"],
            "phone": store["phone"],
            "manager_id": manager_id,
            "manager_name": manager_name,
            "manager_email": manager_email,
            "team_size": team_size,
            "status": "active",
            "created_at": NOW,
            "updated_at": NOW,
        }

        stores.append(store_record)

        manager_user = {
            "id": manager_id,
            "full_name": manager_name,
            "email": manager_email,
            "password": "manager@123",
            "role": "MANAGER",
            "employee_code": f"HT-MGR-{store_code}",
            "mobile": store["manager_mobile"],
            "department": "Store Operations",
            "designation": "Store Manager",
            "store_code": store_code,
            "store_id": f"store-{store_code}",
            "store_name": store["store_name"],
            "city": store["city"],
            "state": store["state"],
            "region": store["region"],
            "status": "active",
            "is_active": True,
            "must_change_password": False,
            "team_size": team_size,
            "created_at": NOW,
            "updated_at": NOW,
        }

        users.append(manager_user)

        for idx, (staff_name, department, designation) in enumerate(staff_list, start=1):
            staff_id = f"staff-{store_code}-{idx:03d}"
            staff_email = f"{slugify_name(staff_name)}.{store_code}.staff@hometown.in"
            staff_mobile = f"9{store_code[-3:]}{idx:06d}"[:10]

            staff_user = {
                "id": staff_id,
                "full_name": staff_name,
                "email": staff_email,
                "password": "staff@123",
                "role": "STAFF",
                "employee_code": f"HT-STF-{store_code}-{idx:03d}",
                "mobile": staff_mobile,
                "department": department,
                "designation": designation,
                "store_code": store_code,
                "store_id": f"store-{store_code}",
                "store_name": store["store_name"],
                "city": store["city"],
                "state": store["state"],
                "region": store["region"],
                "reporting_manager_id": manager_id,
                "reporting_manager": manager_name,
                "reporting_manager_email": manager_email,
                "status": "active",
                "is_active": True,
                "must_change_password": True,
                "joining_date": "2026-05-21",
                **rand_stats(),
                "created_at": NOW,
                "updated_at": NOW,
            }

            users.append(staff_user)

    return stores, users


if __name__ == "__main__":
    stores, users = build_data()

    write_json(STORES_FILE, stores)
    write_json(USERS_FILE, users)

    managers = [u for u in users if u["role"] == "MANAGER"]
    staff = [u for u in users if u["role"] == "STAFF"]

    print("Seed complete.")
    print(f"  Stores:   {len(stores)}")
    print(f"  Managers: {len(managers)}")
    print(f"  Staff:    {len(staff)}")
    print(f"  Total:    {len(users)}")
    print()
    print("Example manager logins:")
    print("  azam.qazi.manager@hometown.in / manager@123")
    print("  sujit.trimbak.chautmahal.manager@hometown.in / manager@123")
    print()
    print("Example staff logins (store_code in email):")
    print("  aarav.sharma.6068.staff@hometown.in / staff@123")
    print("  vihaan.chavan.6150.staff@hometown.in / staff@123")
    print()
    print("Staff counts per store:")
    for s in stores:
        print(f"  {s['store_code']} ({s['city']}): {s['team_size']} staff")
