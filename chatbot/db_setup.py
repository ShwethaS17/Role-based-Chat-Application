from pymongo import MongoClient
from faker import Faker
import random

# ------------------
# DB CONNECTION
# ------------------
MONGO_URI = "mongodb://localhost:27017/"
client = MongoClient(MONGO_URI)
db = client["chatbot_db"]

print(f"✅ Connected to MongoDB: {db.name}")

# ------------------
# CREATE COLLECTIONS
# ------------------
collections = [
    "users",
    "pre_students",
    "pre_teachers",
    "assignments",
    "marksheets",
    "messages",
    "teacher_assignments"
]

for col in collections:
    if col not in db.list_collection_names():
        db.create_collection(col)
        print(f"Collection created: {col}")
    else:
        print(f"Collection already exists: {col}")

# ------------------
# FAKE DATA GENERATOR
# ------------------
faker = Faker()

# Program and Branch Mapping (for both students and teachers)
program_branches = {
    "Bachelor": ["BCA", "B.Sc", "B.Com"],
    "Master": ["MCA", "MBA", "M.Sc"],
    "Engineering": ["CSE", "EEE", "ECE", "Mechanical", "IT", "Civil"],
}

# ------------------
# GENERATE STUDENTS
# ------------------
students = []
for i in range(100):
    program = random.choice(list(program_branches.keys()))
    branch = random.choice(program_branches[program])

    student = {
        "usn": f"S{10000 + i}",  # Unique USN
        "email": faker.unique.email(),
        "name": faker.first_name(),
        "program": program,
        "branch": branch,
        "admission_year": random.choice([2023, 2024, 2025])
    }
    students.append(student)

# Clear old data & insert
db.pre_students.delete_many({})
db.pre_students.insert_many(students)
print("✅ 100 fake student records inserted!")

# ------------------
# GENERATE TEACHERS
# ------------------
teachers = []
for i in range(30):
    program = random.choice(list(program_branches.keys()))
    branch = random.choice(program_branches[program])

    teacher = {
        "employee_id": f"T{100 + i}",
        "email": faker.unique.email(),
        "name": f"Prof. {faker.last_name()}",
        "program": program,   # ✅ Same structure as students
        "branch": branch      # ✅ Teacher teaches under this branch
    }
    teachers.append(teacher)

# Clear old data & insert
db.pre_teachers.delete_many({})
db.pre_teachers.insert_many(teachers)
print("✅ 30 fake teacher records inserted!")

print("\n🎉 Database setup complete with program-branch mapping for students and teachers!")
