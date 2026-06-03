"""
import-from-notepad.py

Parses the complete ON TRACK MongoDB seed file (Notepad format) and imports
all collections directly into MongoDB Atlas using pymongo.

Run from the backend directory:
    python src/scripts/import-from-notepad.py

Dependencies: pip install pymongo bcrypt python-dotenv
"""

import os, re, json, sys
from datetime import datetime, timezone

try:
    import pymongo
    from pymongo import MongoClient, UpdateOne
    import bcrypt
    from dotenv import load_dotenv
except ImportError:
    print("Installing required packages...")
    os.system("pip install pymongo bcrypt python-dotenv")
    import pymongo
    from pymongo import MongoClient, UpdateOne
    import bcrypt
    from dotenv import load_dotenv

# ── Config ─────────────────────────────────────────────────────────────────────

load_dotenv(os.path.join(os.path.dirname(__file__), '../../.env'))

MONGO_URI   = os.environ.get('MONGO_URI', 'mongodb+srv://aashisingh910_db_user:O4GAHhMlElQcykTb@bigolens.koobmnh.mongodb.net/ontrack_admin')
SEED_FILE   = r'C:\Users\admin\Downloads\ONTRACK_MongoDB_Complete_Data_Notepad.txt'
DEFAULT_PWD = 'Staff@123'
MGR_PWD     = 'Manager@123'
ADMIN_PWD   = 'admin@123'
MONTH       = '2026-05'

# ── Parse the Notepad file ─────────────────────────────────────────────────────

def parse_file(path):
    with open(path, encoding='utf-8') as f:
        content = f.read()
    parts = re.split(r'={80}\nCOLLECTION / SECTION: (\w+)\n={80}\n', content)
    result = {}
    for i in range(1, len(parts), 2):
        name     = parts[i]
        data_str = parts[i+1].strip() if i+1 < len(parts) else ''
        try:
            result[name] = json.loads(data_str)
        except Exception as e:
            print(f'  WARNING: could not parse {name}: {e}')
    return result

# ── ID:ObjectId map ──────────────────────────────────────────────────────────

id_map = {}  # string_id -> pymongo ObjectId

def resolve(sid):
    if not sid:
        return None
    return id_map.get(str(sid))

def hash_pwd(pwd):
    return bcrypt.hashpw(pwd.encode(), bcrypt.gensalt(10)).decode()

# ── Main import ────────────────────────────────────────────────────────────────

def run():
    print('\nON TRACK - Complete Notepad Import')
    print('=========================================')

    print(f'Parsing: {SEED_FILE}')
    data = parse_file(SEED_FILE)

    print(f'Connecting to MongoDB...')
    client = MongoClient(MONGO_URI)
    db = client.get_default_database()
    print(f'Connected: {db.name}\n')

    users_col      = db['users']
    stores_col     = db['stores']
    mgr_store_col  = db['managerstoremappings']
    emp_store_col  = db['employeestoremappings']
    sms_col        = db['staffmanagerstoremappings']
    emp_prof_col   = db['employeeprofiles']
    job_prof_col   = db['jobprofiles']
    mt_col         = db['monthlytargets']
    ds_col         = db['dailysales']

    now = datetime.now(timezone.utc)

    # ── Step 1: Stores ─────────────────────────────────────────────────────────
    stores = data.get('stores', [])
    stores_col.delete_many({})
    for s in stores:
        doc = {
            'storeCode':            s['storeCode'],
            'storeName':            s['storeName'],
            'city':                 s.get('city', ''),
            'state':                s.get('state', ''),
            'region':               s.get('region', ''),
            'zone':                 s.get('zone', ''),
            'address':              s.get('address', ''),
            'pincode':              s.get('pincode', ''),
            'mapUrl':               s.get('mapUrl', ''),
            'latitude':             s.get('latitude', 0),
            'longitude':            s.get('longitude', 0),
            'geofenceRadiusMeters': s.get('geofenceRadiusMeters', 200),
            'openingTime':          '10:00',
            'closingTime':          '22:00',
            'status':               s.get('status', 'ACTIVE'),
            'createdAt':            now,
            'updatedAt':            now,
        }
        result = stores_col.insert_one(doc)
        id_map[s['_id']] = result.inserted_id
    print(f'Step 1: Stores:{len(stores)} inserted')

    # ── Step 2: Users ──────────────────────────────────────────────────────────
    users = data.get('users', [])
    # Don't delete admin — just upsert everything
    inserted_u = 0; updated_u = 0
    for u in users:
        role = u.get('role', 'STAFF')
        pwd  = ADMIN_PWD if role == 'ADMIN' else (MGR_PWD if role == 'MANAGER' else DEFAULT_PWD)
        source = u.get('source', {})
        doc = {
            'fullName':    u.get('fullName', ''),
            'email':       u.get('email') or f"emp.{u.get('employeeCode','?').lower()}@hometown.internal",
            'mobile':      u.get('mobile') or '',
            'role':        role,
            'designation': u.get('designation', ''),
            'department':  u.get('department', ''),
            'employeeCode':u.get('employeeCode', ''),
            'storeId':     resolve(u.get('storeId')),
            'managerId':   resolve(u.get('managerId')),
            'status':      u.get('status', 'ACTIVE'),
            'storeCode':   source.get('siteCode') or u.get('storeId', '').replace('store_', '') if u.get('storeId') else '',
            'zone':        source.get('employeeZone', ''),
            'city':        source.get('city', ''),
            'state':       source.get('state', ''),
            'updatedAt':   now,
        }
        email_to_check = u.get('email') or f"emp.{u.get('employeeCode','').lower()}@hometown.internal"
        existing = users_col.find_one({'$or': [
            {'employeeCode': u['employeeCode']},
            {'email': email_to_check.lower()},
        ]})
        if existing:
            users_col.update_one({'_id': existing['_id']}, {'$set': {
                'storeId':   doc['storeId']   or existing.get('storeId'),
                'managerId': doc['managerId'] or existing.get('managerId'),
                'storeCode': doc['storeCode'] or existing.get('storeCode'),
                'zone':      doc['zone']      or existing.get('zone', ''),
                'city':      doc['city']      or existing.get('city', ''),
                'state':     doc['state']     or existing.get('state', ''),
                'designation':doc['designation'] or existing.get('designation',''),
                'department':doc['department'] or existing.get('department',''),
                'updatedAt': now,
            }})
            id_map[u['_id']] = existing['_id']
            updated_u += 1
        else:
            doc['password']  = hash_pwd(pwd)
            doc['createdAt'] = now
            doc['permissions'] = []
            result = users_col.insert_one(doc)
            id_map[u['_id']] = result.inserted_id
            inserted_u += 1

    print(f'Step 2: Users:{inserted_u} inserted, {updated_u} updated  (total: {len(users)})')

    # ── Step 3: Update stores.managerId from id_map ────────────────────────────
    for s in stores:
        mgr_oid = resolve(s.get('managerId'))
        if mgr_oid and id_map.get(s['_id']):
            stores_col.update_one({'_id': id_map[s['_id']]}, {'$set': {'managerId': mgr_oid}})
    print('Step 3: Store.managerId linked done')

    # ── Step 4: Manager-store mappings ─────────────────────────────────────────
    msm_raw = data.get('manager_store_mappings', [])
    mgr_store_col.delete_many({})
    for m in msm_raw:
        mgr_oid   = resolve(m.get('managerId'))
        store_oid = resolve(m.get('storeId'))
        if not mgr_oid or not store_oid:
            continue
        doc = {
            'managerId':   mgr_oid,
            'storeId':     store_oid,
            'assignedFrom':datetime.fromisoformat(m.get('assignedFrom','2026-01-01')).replace(tzinfo=timezone.utc),
            'status':      m.get('status', 'ACTIVE'),
            'createdAt':   now, 'updatedAt': now,
        }
        result = mgr_store_col.insert_one(doc)
        id_map[m['_id']] = result.inserted_id
        # also push managerId onto store
        stores_col.update_one({'_id': store_oid}, {'$set': {'managerId': mgr_oid}})
    print(f'Step 4: Manager-Store Mappings:{len(msm_raw)} inserted')

    # ── Step 5: Employee-store mappings ────────────────────────────────────────
    esm_raw = data.get('employee_store_mappings', [])
    emp_store_col.delete_many({})
    ops = []
    for e in esm_raw:
        emp_oid   = resolve(e.get('employeeId'))
        store_oid = resolve(e.get('storeId'))
        if not emp_oid or not store_oid:
            continue
        ops.append({'employeeId': emp_oid, 'storeId': store_oid,
                    'assignedFrom': datetime.fromisoformat(e.get('assignedFrom','2026-01-01')).replace(tzinfo=timezone.utc),
                    'status': e.get('status','ACTIVE'), 'createdAt': now, 'updatedAt': now})
    if ops:
        emp_store_col.insert_many(ops)
    print(f'Step 5: Employee-Store Mappings:{len(ops)} inserted')

    # ── Step 6: Staff-manager-store mappings ───────────────────────────────────
    sms_raw = data.get('staff_manager_store_mappings', [])
    sms_col.delete_many({})
    ops = []
    for s in sms_raw:
        staff_oid = resolve(s.get('staffId'))
        mgr_oid   = resolve(s.get('managerId'))
        store_oid = resolve(s.get('storeId'))
        if not staff_oid or not mgr_oid or not store_oid:
            continue
        ops.append({'staffId': staff_oid, 'managerId': mgr_oid, 'storeId': store_oid,
                    'assignedFrom': datetime.fromisoformat(s.get('assignedFrom','2026-01-01')).replace(tzinfo=timezone.utc),
                    'status': s.get('status','ACTIVE'), 'createdAt': now, 'updatedAt': now})
        # Update user's managerId and storeId
        users_col.update_one({'_id': staff_oid}, {'$set': {'managerId': mgr_oid, 'storeId': store_oid}})
    if ops:
        sms_col.insert_many(ops)
    print(f'Step 6: Staff-Manager-Store Mappings:{len(ops)} inserted')

    # ── Step 7: Employee profiles ──────────────────────────────────────────────
    ep_raw = data.get('employee_profiles', [])
    emp_prof_col.delete_many({})
    ops = []
    for p in ep_raw:
        user_oid = resolve(p.get('userId'))
        if not user_oid:
            continue
        ops.append({
            'userId':    user_oid,
            'band':      p.get('band', ''),
            'functions': p.get('functions', ''),
            'subFunction':p.get('subFunction', ''),
            'siteCode':  p.get('siteCode', ''),
            'costCenterNo': p.get('costCenterNo', ''),
            'profitCentre': p.get('profitCentre', ''),
            'sourceLocation': p.get('sourceLocation', ''),
            'documentsStatus': p.get('documentsStatus', 'PENDING'),
            'profileCompletionPercentage': p.get('profileCompletionPercentage', 10),
            'skills': p.get('skills', []),
            'experienceYears': p.get('experienceYears', 0),
            'createdAt': now, 'updatedAt': now,
        })
    if ops:
        emp_prof_col.insert_many(ops)
    print(f'Step 7: Employee Profiles:{len(ops)} inserted')

    # ── Step 8: Job profiles ───────────────────────────────────────────────────
    jp_raw = data.get('job_profiles', [])
    job_prof_col.delete_many({})
    ops = []
    for j in jp_raw:
        ops.append({
            'profileCode': j.get('profileCode',''),
            'profileName': j.get('profileName',''),
            'department':  j.get('department',''),
            'role':        j.get('role','STAFF'),
            'functions':   j.get('functions',''),
            'subFunction': j.get('subFunction',''),
            'status':      j.get('status','ACTIVE'),
            'createdAt':   now, 'updatedAt': now,
        })
    if ops:
        job_prof_col.insert_many(ops)
    print(f'Step 8: Job Profiles:{len(ops)} inserted')

    # ── Step 9: Monthly targets ────────────────────────────────────────────────
    mt_raw = data.get('monthly_targets', [])
    mt_col.delete_many({})
    ops = []
    for t in mt_raw:
        user_oid  = resolve(t.get('userId'))
        store_oid = resolve(t.get('storeId'))
        mgr_oid   = resolve(t.get('managerId'))
        ops.append({
            'employeeCode':  t.get('employeeCode',''),
            'userId':        user_oid,
            'storeId':       store_oid,
            'managerId':     mgr_oid,
            'location':      t.get('location',''),
            'department':    t.get('department',''),
            'month':         t.get('month', MONTH),
            'targetValue':   t.get('targetValue'),
            'achievedValue': t.get('achievedValue'),
            'percentage':    t.get('percentage'),
            'status':        t.get('status','ACTIVE'),
            'createdAt':     now, 'updatedAt': now,
        })
    if ops:
        mt_col.insert_many(ops)
    print(f'Step 9: Monthly Targets:{len(ops)} inserted')

    # ── Step 10: Daily sales ───────────────────────────────────────────────────
    ds_raw = data.get('daily_sales', [])
    ds_col.delete_many({})
    ops = []
    seen_keys = set()
    for d in ds_raw:
        emp_code  = d.get('employeeCode','')
        date_str  = d.get('date','')
        key       = f"{emp_code}_{date_str}"
        if key in seen_keys:
            continue
        seen_keys.add(key)

        raw = str(d.get('rawValue', '') or '').strip().upper()
        if 'W/OFF' in raw or 'WEEK' in raw:
            status = 'WEEK_OFF'
        elif raw == 'LEAVE':
            status = 'LEAVE'
        elif raw in ('-', ''):
            status = 'ABSENT'
        else:
            status = d.get('status', 'WORKING')

        user_oid  = resolve(d.get('userId'))
        store_oid = resolve(d.get('storeId'))
        mgr_oid   = resolve(d.get('managerId'))
        try:
            date_obj = datetime.fromisoformat(date_str).replace(tzinfo=timezone.utc) if date_str else None
        except:
            date_obj = None
        if not date_obj:
            continue
        ops.append({
            'employeeCode':     emp_code,
            'userId':           user_oid,
            'storeId':          store_oid,
            'managerId':        mgr_oid,
            'date':             date_obj,
            'department':       d.get('department',''),
            'status':           status,
            'achievementValue': d.get('achievementValue'),
            'rawValue':         d.get('rawValue',''),
            'createdAt':        now, 'updatedAt': now,
        })
    if ops:
        # Insert in batches of 500 for large inserts
        batch = 500
        for i in range(0, len(ops), batch):
            ds_col.insert_many(ops[i:i+batch])
    print(f'Step 10: Daily Sales:{len(ops)} inserted')

    # ── Summary ────────────────────────────────────────────────────────────────
    print('\n=========================================')
    print('Final counts in MongoDB:')
    print(f'  stores:                      {stores_col.count_documents({})}')
    print(f'  users:                       {users_col.count_documents({})}')
    print(f'  manager_store_mappings:      {mgr_store_col.count_documents({})}')
    print(f'  employee_store_mappings:     {emp_store_col.count_documents({})}')
    print(f'  staff_manager_store_mappings:{sms_col.count_documents({})}')
    print(f'  employee_profiles:           {emp_prof_col.count_documents({})}')
    print(f'  job_profiles:                {job_prof_col.count_documents({})}')
    print(f'  monthly_targets:             {mt_col.count_documents({})}')
    print(f'  daily_sales:                 {ds_col.count_documents({})}')
    print('\n✅ Complete import done!\n')

    print('Admin login:   admin@hometown.com / admin@123')
    print('Manager login: azam.qazi@praxisretail.in / Manager@123')

    client.close()

if __name__ == '__main__':
    run()
