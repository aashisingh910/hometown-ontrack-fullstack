from app.core.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    # Check all users in DB with admin-like email
    result = conn.execute(text("SELECT id, email, role, status, password_hash IS NOT NULL as has_hash FROM users WHERE email LIKE '%admin%' OR email LIKE '%hometown.in%'"))
    rows = result.fetchall()
    if rows:
        for row in rows:
            print("DB row:", dict(row._mapping))
    else:
        print("No admin-email users in PostgreSQL DB")

    # Also show total user count
    count = conn.execute(text("SELECT COUNT(*) FROM users")).scalar()
    print("Total users in DB:", count)
