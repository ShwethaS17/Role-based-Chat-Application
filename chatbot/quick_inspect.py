# patch_existing.py
from pymongo import MongoClient
from werkzeug.security import generate_password_hash

client = MongoClient("mongodb://localhost:27017/")
db = client["college_portal"]

# Update one student
db.users.update_one(
    {"usn": "S001"},
    {"$set": {
        "email": "student1@example.com",
        "password": generate_password_hash("shwe"),  # hash the old password
        "role": "student"
    }}
)

print("Updated student S001 with email + hashed password")
