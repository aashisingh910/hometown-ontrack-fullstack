from app.core.security import hash_password

passwords = [
    "admin@123",
    "manager@123",
    "staff@123",
]

for password in passwords:
    print(password, "=>", hash_password(password))
