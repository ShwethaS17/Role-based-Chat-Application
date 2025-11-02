from werkzeug.security import generate_password_hash
from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["collegeDB"]

for user in db.users.find():
    pwd = user["password"]
    # Only hash if not hashed yet
    if not pwd.startswith("pbkdf2:"):
        hashed = generate_password_hash(pwd)
        db.users.update_one({"_id": user["_id"]}, {"$set": {"password": hashed}})
        print("Hashed password for user:", user["email"])
