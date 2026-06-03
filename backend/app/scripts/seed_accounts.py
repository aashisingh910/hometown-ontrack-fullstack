"""
Seed real HomeTown store accounts.
Run from backend/ directory:
    python -m app.scripts.seed_accounts

This script is ADDITIVE — it upserts regions, stores, and users
without deleting existing data. Safe to re-run.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

import uuid
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.core.security import hash_password
from app.modules.users.models import User
from app.modules.stores.models import Region, Store

Base.metadata.create_all(bind=engine)
db: Session = SessionLocal()


# ── Region data ────────────────────────────────────────────────────────────────

REGIONS = [
    ("reg_east",    "East India",    "EAST"),
    ("reg_west",    "West India",    "WEST"),
    ("reg_north",   "North India",   "NORTH"),
    ("reg_south",   "South India",   "SOUTH"),
    ("reg_central", "Central India", "CENTRAL"),
]

# ── Store data ─────────────────────────────────────────────────────────────────
# (id, store_code, store_name, city, state, region_id, lat, lon)

STORES = [
    ("store_6068", "6068", "HomeTown Aurangabad – Prozone Mall",         "Aurangabad",       "Maharashtra",    "reg_west",    19.8762, 75.3433),
    ("store_6036", "6036", "HomeTown Bhubaneswar – Janpath Satyanagar",  "Bhubaneswar",      "Odisha",         "reg_east",    20.2961, 85.8245),
    ("store_6098", "6098", "HomeTown Guwahati – Surekha Commercial",     "Guwahati",         "Assam",          "reg_east",    26.1445, 91.7362),
    ("store_6357", "6357", "HomeTown Kolkata – Diamond Plaza",           "Kolkata",          "West Bengal",    "reg_east",    22.5726, 88.3639),
    ("store_6352", "6352", "HomeTown Kolkata – Bhawanipore Homeland Mall","Kolkata",         "West Bengal",    "reg_east",    22.5200, 88.3450),
    ("store_6140", "6140", "HomeTown Lucknow – Gomti Nagar",             "Lucknow",          "Uttar Pradesh",  "reg_north",   26.8467, 80.9462),
    ("store_6343", "6343", "HomeTown Nagpur – Landmark Tower",           "Nagpur",           "Maharashtra",    "reg_west",    21.1458, 79.0882),
    ("store_6063", "6063", "HomeTown Nashik – City Centre Mall",         "Nashik",           "Maharashtra",    "reg_west",    19.9975, 73.7898),
    ("store_6139", "6139", "HomeTown Patna – Bhavya Iconic Tower",       "Patna",            "Bihar",          "reg_east",    25.5941, 85.1376),
    ("store_6150", "6150", "HomeTown Pune – Seasons Mall",               "Pune",             "Maharashtra",    "reg_west",    18.5204, 73.8567),
    ("store_6144", "6144", "HomeTown Raipur – City Center Mall Pandri",  "Raipur",           "Chhattisgarh",   "reg_central", 21.2514, 81.6296),
    ("store_6346", "6346", "HomeTown Siliguri – Cosmos Mall",            "Siliguri",         "West Bengal",    "reg_east",    26.7271, 88.3953),
    ("store_6095", "6095", "HomeTown Visakhapatnam – CMR Central Mall",  "Visakhapatnam",    "Andhra Pradesh", "reg_south",   17.6868, 83.2185),
]

# ── Manager data ───────────────────────────────────────────────────────────────
# (id, employee_code, full_name, email, store_id, region_id)

MANAGERS = [
    ("mgr_6068", "HT-MGR-6068", "Azam Qazi",               "azam.qazi.manager@hometown.in",               "store_6068", "reg_west"),
    ("mgr_6036", "HT-MGR-6036", "Alok Ranjan Sahoo",        "alok.ranjan.sahoo.manager@hometown.in",        "store_6036", "reg_east"),
    ("mgr_6098", "HT-MGR-6098", "Firoze Tauhid",            "firoze.tauhid.manager@hometown.in",            "store_6098", "reg_east"),
    ("mgr_6357", "HT-MGR-6357", "Niladri Sanyal",           "niladri.sanyal.manager@hometown.in",           "store_6357", "reg_east"),
    ("mgr_6352", "HT-MGR-6352", "Sarbajit Dutta Gupta",     "sarbajit.dutta.gupta.manager@hometown.in",     "store_6352", "reg_east"),
    ("mgr_6140", "HT-MGR-6140", "Ashutosh Aurora",          "ashutosh.aurora.manager@hometown.in",          "store_6140", "reg_north"),
    ("mgr_6343", "HT-MGR-6343", "Manoj Rout",               "manoj.rout.manager@hometown.in",               "store_6343", "reg_west"),
    ("mgr_6063", "HT-MGR-6063", "Sudhir Salian",            "sudhir.salian.manager@hometown.in",            "store_6063", "reg_west"),
    ("mgr_6139", "HT-MGR-6139", "Abhishek Mishra",          "abhishek.mishra.manager@hometown.in",          "store_6139", "reg_east"),
    ("mgr_6150", "HT-MGR-6150", "Sujit Trimbak Chautmahal", "sujit.trimbak.chautmahal.manager@hometown.in", "store_6150", "reg_west"),
    ("mgr_6144", "HT-MGR-6144", "Shankar Barman",           "shankar.barman.manager@hometown.in",           "store_6144", "reg_central"),
    ("mgr_6346", "HT-MGR-6346", "Himansu Sekhar Nayak",     "himansu.sekhar.nayak.manager@hometown.in",     "store_6346", "reg_east"),
    ("mgr_6095", "HT-MGR-6095", "Satyanarayana Reddy",      "satyanarayana.reddy.manager@hometown.in",      "store_6095", "reg_south"),
]

# ── Staff data ─────────────────────────────────────────────────────────────────
# (employee_code, full_name, email, store_id, region_id, gender, department, designation)

STAFF = [
    # Store 6068 — Aurangabad
    ("HT-STF-606801", "Aarav Sharma",     "aarav.sharma.staff@hometown.in",     "store_6068", "reg_west",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-606802", "Ananya Patil",     "ananya.patil.staff@hometown.in",     "store_6068", "reg_west",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-606803", "Rohan Deshmukh",   "rohan.deshmukh.staff@hometown.in",   "store_6068", "reg_west",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-606804", "Pooja Kulkarni",   "pooja.kulkarni.staff@hometown.in",   "store_6068", "reg_west",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-606805", "Nikhil Joshi",     "nikhil.joshi.staff@hometown.in",     "store_6068", "reg_west",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-606806", "Sneha Raut",       "sneha.raut.staff@hometown.in",       "store_6068", "reg_west",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-606807", "Harsh Mehta",      "harsh.mehta.staff@hometown.in",      "store_6068", "reg_west",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-606808", "Ritika Pawar",     "ritika.pawar.staff@hometown.in",     "store_6068", "reg_west",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-606809", "Amit More",        "amit.more.staff@hometown.in",        "store_6068", "reg_west",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-606810", "Kavya Shinde",     "kavya.shinde.staff@hometown.in",     "store_6068", "reg_west",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6036 — Bhubaneswar
    ("HT-STF-603601", "Aditya Sahoo",     "aditya.sahoo.staff@hometown.in",     "store_6036", "reg_east",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-603602", "Diya Das",         "diya.das.staff@hometown.in",         "store_6036", "reg_east",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-603603", "Pranav Mohanty",   "pranav.mohanty.staff@hometown.in",   "store_6036", "reg_east",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-603604", "Meera Nayak",      "meera.nayak.staff@hometown.in",      "store_6036", "reg_east",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-603605", "Rahul Behera",     "rahul.behera.staff@hometown.in",     "store_6036", "reg_east",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-603606", "Naina Mishra",     "naina.mishra.staff@hometown.in",     "store_6036", "reg_east",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-603607", "Kunal Pradhan",    "kunal.pradhan.staff@hometown.in",    "store_6036", "reg_east",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-603608", "Ishita Panda",     "ishita.panda.staff@hometown.in",     "store_6036", "reg_east",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-603609", "Dev Patra",        "dev.patra.staff@hometown.in",        "store_6036", "reg_east",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-603610", "Sakshi Rout",      "sakshi.rout.staff@hometown.in",      "store_6036", "reg_east",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6098 — Guwahati
    ("HT-STF-609801", "Vihaan Bora",      "vihaan.bora.staff@hometown.in",      "store_6098", "reg_east",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-609802", "Aditi Deka",       "aditi.deka.staff@hometown.in",       "store_6098", "reg_east",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-609803", "Arjun Kalita",     "arjun.kalita.staff@hometown.in",     "store_6098", "reg_east",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-609804", "Riya Baruah",      "riya.baruah.staff@hometown.in",      "store_6098", "reg_east",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-609805", "Yash Gogoi",       "yash.gogoi.staff@hometown.in",       "store_6098", "reg_east",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-609806", "Priya Saikia",     "priya.saikia.staff@hometown.in",     "store_6098", "reg_east",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-609807", "Saurabh Das",      "saurabh.das.staff@hometown.in",      "store_6098", "reg_east",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-609808", "Tanvi Nath",       "tanvi.nath.staff@hometown.in",       "store_6098", "reg_east",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-609809", "Ritesh Sharma",    "ritesh.sharma.staff@hometown.in",    "store_6098", "reg_east",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-609810", "Ankita Barman",    "ankita.barman.staff@hometown.in",    "store_6098", "reg_east",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6357 — Kolkata Diamond Plaza
    ("HT-STF-635701", "Kabir Chatterjee", "kabir.chatterjee.staff@hometown.in", "store_6357", "reg_east",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-635702", "Ananya Ghosh",     "ananya.ghosh.staff@hometown.in",     "store_6357", "reg_east",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-635703", "Siddharth Bose",   "siddharth.bose.staff@hometown.in",   "store_6357", "reg_east",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-635704", "Radhika Mukherjee","radhika.mukherjee.staff@hometown.in","store_6357", "reg_east",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-635705", "Aniket Dutta",     "aniket.dutta.staff@hometown.in",     "store_6357", "reg_east",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-635706", "Neha Banerjee",    "neha.banerjee.staff@hometown.in",    "store_6357", "reg_east",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-635707", "Deepak Roy",       "deepak.roy.staff@hometown.in",       "store_6357", "reg_east",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-635708", "Swati Sen",        "swati.sen.staff@hometown.in",        "store_6357", "reg_east",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-635709", "Nitin Pal",        "nitin.pal.staff@hometown.in",        "store_6357", "reg_east",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-635710", "Mansi Sarkar",     "mansi.sarkar.staff@hometown.in",     "store_6357", "reg_east",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6352 — Kolkata Bhawanipore
    ("HT-STF-635201", "Reyansh Gupta",    "reyansh.gupta.staff@hometown.in",    "store_6352", "reg_east",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-635202", "Kavya Dutta",      "kavya.dutta.staff@hometown.in",      "store_6352", "reg_east",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-635203", "Tanish Saha",      "tanish.saha.staff@hometown.in",      "store_6352", "reg_east",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-635204", "Shruti Ghosh",     "shruti.ghosh.staff@hometown.in",     "store_6352", "reg_east",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-635205", "Gaurav Basu",      "gaurav.basu.staff@hometown.in",      "store_6352", "reg_east",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-635206", "Simran Paul",      "simran.paul.staff@hometown.in",      "store_6352", "reg_east",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-635207", "Sameer Lahiri",    "sameer.lahiri.staff@hometown.in",    "store_6352", "reg_east",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-635208", "Prachi Mitra",     "prachi.mitra.staff@hometown.in",     "store_6352", "reg_east",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-635209", "Raghav Nandi",     "raghav.nandi.staff@hometown.in",     "store_6352", "reg_east",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-635210", "Nidhi Roy",        "nidhi.roy.staff@hometown.in",        "store_6352", "reg_east",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6140 — Lucknow
    ("HT-STF-614001", "Atharv Tiwari",    "atharv.tiwari.staff@hometown.in",    "store_6140", "reg_north",   "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-614002", "Myra Srivastava",  "myra.srivastava.staff@hometown.in",  "store_6140", "reg_north",   "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-614003", "Vivaan Yadav",     "vivaan.yadav.staff@hometown.in",     "store_6140", "reg_north",   "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-614004", "Ira Mishra",       "ira.mishra.staff@hometown.in",       "store_6140", "reg_north",   "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-614005", "Krishna Pandey",   "krishna.pandey.staff@hometown.in",   "store_6140", "reg_north",   "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-614006", "Saanvi Tripathi",  "saanvi.tripathi.staff@hometown.in",  "store_6140", "reg_north",   "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-614007", "Ishaan Verma",     "ishaan.verma.staff@hometown.in",     "store_6140", "reg_north",   "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-614008", "Divya Saxena",     "divya.saxena.staff@hometown.in",     "store_6140", "reg_north",   "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-614009", "Shaurya Singh",    "shaurya.singh.staff@hometown.in",    "store_6140", "reg_north",   "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-614010", "Kritika Agarwal",  "kritika.agarwal.staff@hometown.in",  "store_6140", "reg_north",   "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6343 — Nagpur
    ("HT-STF-634301", "Rohan Raut",       "rohan.raut.staff@hometown.in",       "store_6343", "reg_west",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-634302", "Aanya Deshpande",  "aanya.deshpande.staff@hometown.in",  "store_6343", "reg_west",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-634303", "Nikhil Kulkarni",  "nikhil.kulkarni.staff@hometown.in",  "store_6343", "reg_west",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-634304", "Pooja Joshi",      "pooja.joshi.staff@hometown.in",      "store_6343", "reg_west",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-634305", "Harsh Pawar",      "harsh.pawar.staff@hometown.in",      "store_6343", "reg_west",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-634306", "Sneha More",       "sneha.more.staff@hometown.in",       "store_6343", "reg_west",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-634307", "Amit Shinde",      "amit.shinde.staff@hometown.in",      "store_6343", "reg_west",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-634308", "Ritika Patil",     "ritika.patil.staff@hometown.in",     "store_6343", "reg_west",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-634309", "Saurabh Mehta",    "saurabh.mehta.staff@hometown.in",    "store_6343", "reg_west",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-634310", "Kavya Rane",       "kavya.rane.staff@hometown.in",       "store_6343", "reg_west",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6063 — Nashik
    ("HT-STF-606301", "Dev Salunkhe",     "dev.salunkhe.staff@hometown.in",     "store_6063", "reg_west",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-606302", "Neha Jadhav",      "neha.jadhav.staff@hometown.in",      "store_6063", "reg_west",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-606303", "Kunal Bhosale",    "kunal.bhosale.staff@hometown.in",    "store_6063", "reg_west",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-606304", "Tanvi Kadam",      "tanvi.kadam.staff@hometown.in",      "store_6063", "reg_west",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-606305", "Pranav Chavan",    "pranav.chavan.staff@hometown.in",    "store_6063", "reg_west",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-606306", "Priya Gaikwad",    "priya.gaikwad.staff@hometown.in",    "store_6063", "reg_west",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-606307", "Ritesh Sawant",    "ritesh.sawant.staff@hometown.in",    "store_6063", "reg_west",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-606308", "Ankita Sonawane",  "ankita.sonawane.staff@hometown.in",  "store_6063", "reg_west",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-606309", "Yash Patil",       "yash.patil.staff@hometown.in",       "store_6063", "reg_west",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-606310", "Mansi Wagh",       "mansi.wagh.staff@hometown.in",       "store_6063", "reg_west",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6139 — Patna
    ("HT-STF-613901", "Aarav Mishra",     "aarav.mishra.staff@hometown.in",     "store_6139", "reg_east",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-613902", "Diya Prasad",      "diya.prasad.staff@hometown.in",      "store_6139", "reg_east",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-613903", "Aditya Jha",       "aditya.jha.staff@hometown.in",       "store_6139", "reg_east",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-613904", "Meera Sinha",      "meera.sinha.staff@hometown.in",      "store_6139", "reg_east",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-613905", "Rahul Kumar",      "rahul.kumar.staff@hometown.in",      "store_6139", "reg_east",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-613906", "Naina Thakur",     "naina.thakur.staff@hometown.in",     "store_6139", "reg_east",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-613907", "Kabir Singh",      "kabir.singh.staff@hometown.in",      "store_6139", "reg_east",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-613908", "Ishita Verma",     "ishita.verma.staff@hometown.in",     "store_6139", "reg_east",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-613909", "Nitin Pandey",     "nitin.pandey.staff@hometown.in",     "store_6139", "reg_east",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-613910", "Sakshi Raj",       "sakshi.raj.staff@hometown.in",       "store_6139", "reg_east",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6150 — Pune
    ("HT-STF-615001", "Vihaan Chavan",    "vihaan.chavan.staff@hometown.in",    "store_6150", "reg_west",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-615002", "Aditi Kulkarni",   "aditi.kulkarni.staff@hometown.in",   "store_6150", "reg_west",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-615003", "Arjun Deshmukh",   "arjun.deshmukh.staff@hometown.in",   "store_6150", "reg_west",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-615004", "Riya Joshi",       "riya.joshi.staff@hometown.in",       "store_6150", "reg_west",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-615005", "Yash Pawar",       "yash.pawar.staff@hometown.in",       "store_6150", "reg_west",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-615006", "Priya Patil",      "priya.patil.staff@hometown.in",      "store_6150", "reg_west",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-615007", "Saurabh Shinde",   "saurabh.shinde.staff@hometown.in",   "store_6150", "reg_west",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-615008", "Tanvi More",       "tanvi.more.staff@hometown.in",       "store_6150", "reg_west",    "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-615009", "Raghav Mehta",     "raghav.mehta.staff@hometown.in",     "store_6150", "reg_west",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-615010", "Ankita Rane",      "ankita.rane.staff@hometown.in",      "store_6150", "reg_west",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6144 — Raipur
    ("HT-STF-614401", "Siddharth Barman", "siddharth.barman.staff@hometown.in", "store_6144", "reg_central", "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-614402", "Kavya Sahu",       "kavya.sahu.staff@hometown.in",       "store_6144", "reg_central", "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-614403", "Aniket Verma",     "aniket.verma.staff@hometown.in",     "store_6144", "reg_central", "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-614404", "Shruti Tiwari",    "shruti.tiwari.staff@hometown.in",    "store_6144", "reg_central", "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-614405", "Gaurav Yadav",     "gaurav.yadav.staff@hometown.in",     "store_6144", "reg_central", "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-614406", "Simran Agrawal",   "simran.agrawal.staff@hometown.in",   "store_6144", "reg_central", "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-614407", "Sameer Soni",      "sameer.soni.staff@hometown.in",      "store_6144", "reg_central", "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-614408", "Prachi Jain",      "prachi.jain.staff@hometown.in",      "store_6144", "reg_central", "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-614409", "Deepak Dewangan",  "deepak.dewangan.staff@hometown.in",  "store_6144", "reg_central", "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-614410", "Nidhi Patel",      "nidhi.patel.staff@hometown.in",      "store_6144", "reg_central", "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6346 — Siliguri
    ("HT-STF-634601", "Atharv Nayak",     "atharv.nayak.staff@hometown.in",     "store_6346", "reg_east",    "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-634602", "Myra Roy",         "myra.roy.staff@hometown.in",         "store_6346", "reg_east",    "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-634603", "Vivaan Ghosh",     "vivaan.ghosh.staff@hometown.in",     "store_6346", "reg_east",    "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-634604", "Ira Das",          "ira.das.staff@hometown.in",          "store_6346", "reg_east",    "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-634605", "Krishna Sen",      "krishna.sen.staff@hometown.in",      "store_6346", "reg_east",    "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-634606", "Saanvi Sarkar",    "saanvi.sarkar.staff@hometown.in",    "store_6346", "reg_east",    "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-634607", "Ishaan Pal",       "ishaan.pal.staff@hometown.in",       "store_6346", "reg_east",    "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-634608", "Divya Bhattacharya","divya.bhattacharya.staff@hometown.in","store_6346","reg_east",   "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-634609", "Shaurya Dey",      "shaurya.dey.staff@hometown.in",      "store_6346", "reg_east",    "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-634610", "Kritika Sanyal",   "kritika.sanyal.staff@hometown.in",   "store_6346", "reg_east",    "Female", "Home Décor Sales",    "Sales Associate"),
    # Store 6095 — Visakhapatnam
    ("HT-STF-609501", "Rohan Reddy",      "rohan.reddy.staff@hometown.in",      "store_6095", "reg_south",   "Male",   "Furniture Sales",     "Sales Associate"),
    ("HT-STF-609502", "Aanya Naidu",      "aanya.naidu.staff@hometown.in",      "store_6095", "reg_south",   "Female", "Home Décor Sales",    "Customer Advisor"),
    ("HT-STF-609503", "Nikhil Rao",       "nikhil.rao.staff@hometown.in",       "store_6095", "reg_south",   "Male",   "Modular Kitchen",     "Design Consultant"),
    ("HT-STF-609504", "Pooja Varma",      "pooja.varma.staff@hometown.in",      "store_6095", "reg_south",   "Female", "Mattresses",          "Product Advisor"),
    ("HT-STF-609505", "Harsh Kumar",      "harsh.kumar.staff@hometown.in",      "store_6095", "reg_south",   "Male",   "Customer Service",    "Store Executive"),
    ("HT-STF-609506", "Sneha Devi",       "sneha.devi.staff@hometown.in",       "store_6095", "reg_south",   "Female", "Furniture Sales",     "Senior Sales Associate"),
    ("HT-STF-609507", "Amit Prasad",      "amit.prasad.staff@hometown.in",      "store_6095", "reg_south",   "Male",   "Visual Merchandising","Floor Executive"),
    ("HT-STF-609508", "Ritika Rao",       "ritika.rao.staff@hometown.in",       "store_6095", "reg_south",   "Female", "Store Operations",    "Store Executive"),
    ("HT-STF-609509", "Saurabh Naik",     "saurabh.naik.staff@hometown.in",     "store_6095", "reg_south",   "Male",   "Furniture Sales",     "Product Advisor"),
    ("HT-STF-609510", "Kavya Reddy",      "kavya.reddy.staff@hometown.in",      "store_6095", "reg_south",   "Female", "Home Décor Sales",    "Sales Associate"),
]


def upsert_region(r_id: str, name: str, code: str):
    from sqlalchemy import or_
    existing = db.query(Region).filter(
        or_(Region.id == r_id, Region.code == code)
    ).first()
    if not existing:
        db.add(Region(id=r_id, name=name, code=code, active=True))
    else:
        existing.id = r_id
        existing.name = name
        existing.code = code


def upsert_store(s_id, code, name, city, state, region_id, lat, lon):
    from sqlalchemy import or_
    existing = db.query(Store).filter(
        or_(Store.id == s_id, Store.store_code == code)
    ).first()
    if not existing:
        db.add(Store(
            id=s_id, store_code=code, store_name=name,
            city=city, state=state, region_id=region_id,
            latitude=lat, longitude=lon,
            geofence_radius_meters=200, active=True,
        ))
    else:
        existing.id = s_id
        existing.store_name = name
        existing.city = city
        existing.region_id = region_id
        existing.latitude = lat
        existing.longitude = lon


def upsert_user(uid, emp_code, name, email, role, store_id, region_id,
                designation, department, mobile_suffix, password):
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        return
    db.add(User(
        id=uid or str(uuid.uuid4()),
        employee_code=emp_code,
        full_name=name,
        mobile=mobile_suffix,
        email=email,
        role=role,
        store_id=store_id,
        region_id=region_id,
        designation=designation,
        department=department,
        status="active",
        date_of_joining="2024-01-01",
        password_hash=hash_password(password),
    ))


def seed():
    print("Seeding regions...")
    for r_id, name, code in REGIONS:
        upsert_region(r_id, name, code)
    db.commit()

    print("Seeding stores...")
    for row in STORES:
        upsert_store(*row)
    db.commit()

    print("Seeding managers...")
    for i, (uid, emp_code, name, email, store_id, region_id) in enumerate(MANAGERS):
        upsert_user(
            uid=uid, emp_code=emp_code, name=name, email=email,
            role="STORE_MANAGER", store_id=store_id, region_id=region_id,
            designation="Store Manager", department="Store Operations",
            mobile_suffix=f"8{i:010d}",
            password="manager@123",
        )
    db.commit()

    print("Seeding staff...")
    for i, (emp_code, name, email, store_id, region_id, gender, dept, desig) in enumerate(STAFF):
        upsert_user(
            uid=None, emp_code=emp_code, name=name, email=email,
            role="STORE_STAFF", store_id=store_id, region_id=region_id,
            designation=desig, department=dept,
            mobile_suffix=f"9{i:010d}",
            password="staff@123",
        )
    db.commit()
    db.close()

    print(f"\nSeeded: {len(REGIONS)} regions, {len(STORES)} stores, {len(MANAGERS)} managers, {len(STAFF)} staff")
    print("\nManager login: email as above / password: manager@123")
    print("Staff login:   email as above / password: staff@123")


if __name__ == "__main__":
    seed()
