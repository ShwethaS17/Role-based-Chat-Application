import os
import random
import pickle
import json
from datetime import datetime
from io import BytesIO
from gridfs import GridFS

import pandas as pd
from flask import (
    Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file
)
from flask_pymongo import PyMongo
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from bson.objectid import ObjectId
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# ===========================
# APP CONFIGURATION
# ===========================
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "supersecretkey")
app.config["MONGO_URI"] = os.getenv("MONGO_URI", "mongodb://localhost:27017/chatbot_db")
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # 20MB upload limit

# ===========================
# DATABASE CONNECTION
# ===========================
mongo = PyMongo(app)
fs = GridFS(mongo.db)

# ===========================
# OPTIONAL: ML/NLP MODEL
# ===========================
VECT_PATH = os.getenv("VECT_PATH", r"C:\Users\l\Documents\college\appmodel\model\vectorizer.pkl")
MODEL_PATH = os.getenv("MODEL_PATH", r"C:\Users\l\Documents\college\appmodel\model\chatbot_model.pkl")
INTENTS_PATH = os.getenv("INTENTS_PATH", "dataset/intents1.json")

vectorizer = None
best_model = None
intents = None

# Load vectorizer
try:
    if os.path.exists(VECT_PATH):
        with open(VECT_PATH, 'rb') as f:
            vectorizer = pickle.load(f)
except Exception as e:
    app.logger.warning(f"Could not load vectorizer: {e}")

# Load model
try:
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, 'rb') as f:
            best_model = pickle.load(f)
except Exception as e:
    app.logger.warning(f"Could not load model: {e}")

# Load intents
try:
    if os.path.exists(INTENTS_PATH):
        with open(INTENTS_PATH, 'r', encoding='utf-8') as f:
            intents = json.load(f)
except Exception as e:
    app.logger.warning(f"Could not load intents: {e}")

# ===========================
# CHATBOT FUNCTION
# ===========================
def chatbot_response(user_input: str) -> str:
    if not user_input:
        return "Please type something."

    try:
        if vectorizer and best_model:
            input_text = vectorizer.transform([user_input])
            predicted_intent = best_model.predict(input_text)[0]
            if intents:
                for intent in intents.get('intents', []):
                    if intent.get('tag') == predicted_intent:
                        return random.choice(intent.get('responses', ["Sorry, I don't understand."]))
            return "Sorry, I don't understand."
    except Exception as e:
        app.logger.warning(f"Chatbot model prediction failed: {e}")

    if intents:
        text = user_input.lower()
        for intent in intents.get('intents', []):
            for pattern in intent.get('patterns', []):
                if pattern.lower() in text:
                    return random.choice(intent.get('responses', ["Sorry, I don't understand."]))

    return "Sorry, I don't understand."

# ===========================
# STATIC PAGES
# ===========================
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/course")
def course():
    return render_template("course.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")

# ===========================
# SIGNUP ROUTES
# ===========================
@app.route("/signup")
def signup():
    return render_template("signup.html")

@app.route("/signup/student", methods=["GET", "POST"])
def signup_student():
    if request.method == "POST":
        data = request.form
        name = data.get("name", "").strip()
        usn = data.get("usn", "").strip()
        email = data.get("email", "").strip().lower()
        password = data.get("password")
        confirm_password = data.get("confirm_password")

        if not (name and usn and email and password and confirm_password):
            flash("Please fill all required fields.", "danger")
            return redirect(url_for("signup_student"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("signup_student"))

        hashed_password = generate_password_hash(password)

        pre_student = mongo.db.pre_students.find_one({"usn": usn, "email": email})
        if not pre_student:
            flash("USN or Email not pre-approved. Contact admin.", "danger")
            return redirect(url_for("signup_student"))

        if mongo.db.users.find_one({"usn": usn}) or mongo.db.users.find_one({"email": email}):
            flash("You have already signed up. Please login.", "warning")
            return redirect(url_for("login"))

        mongo.db.users.insert_one({
            "role": "student",
            "name": name,
            "usn": usn,
            "dob": data.get("dob"),
            "father": data.get("father"),
            "mother": data.get("mother"),
            "student_phone": data.get("student_phone"),
            "parent_phone": data.get("parent_phone"),
            "address": data.get("address"),
            "program": data.get("program"),
            "branch": data.get("branch"),
            "admission_year": data.get("admission_year"),
            "email": email,
            "password": hashed_password
        })

        flash("Signup successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("signup_student.html")

@app.route("/signup/teacher", methods=["GET", "POST"])
def signup_teacher():
    if request.method == "POST":
        data = request.form
        name = data.get("name", "").strip()
        employee_id = data.get("employee_id", "").strip()
        email = data.get("email", "").strip().lower()
        password = data.get("password")
        confirm_password = data.get("confirm_password")

        if not (name and employee_id and email and password and confirm_password):
            flash("Please fill all required fields.", "danger")
            return redirect(url_for("signup_teacher"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("signup_teacher"))

        hashed_password = generate_password_hash(password)

        pre_teacher = mongo.db.pre_teachers.find_one({"employee_id": employee_id, "email": email})
        if not pre_teacher:
            flash("Employee ID or Email not pre-approved. Contact admin.", "danger")
            return redirect(url_for("signup_teacher"))

        if mongo.db.users.find_one({"employee_id": employee_id}) or mongo.db.users.find_one({"email": email}):
            flash("You have already signed up. Please login.", "warning")
            return redirect(url_for("login"))

        mongo.db.users.insert_one({
            "role": "teacher",
            "name": name,
            "employee_id": employee_id,
            "joining_date": data.get("joining_date"),
            "department": data.get("department"),
            "dob": data.get("dob"),
            "address": data.get("address"),
            "phone": data.get("phone"),
            "email": email,
            "password": hashed_password
        })

        flash("Signup successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("signup_teacher.html")

# ===========================
# LOGIN & LOGOUT
# ===========================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role", "").strip().lower()
        email = request.form.get("email", "").strip().lower()
        user_id = request.form.get("usn", "").strip()
        password = request.form.get("password", "")

        user = mongo.db.users.find_one({"email": email, "role": role})
        if not user:
            return render_template("login.html", error="User not found")

        if role == "student" and user.get("usn") != user_id:
            return render_template("login.html", error="Invalid USN for this email")
        if role == "teacher" and user.get("employee_id") != user_id:
            return render_template("login.html", error="Invalid Employee ID for this email")
        if not check_password_hash(user["password"], password):
            return render_template("login.html", error="Incorrect password")

        session["user_id"] = str(user["_id"])
        session["role"] = role
        session["name"] = user.get("name")
        session["usn"] = user.get("usn")  # may be None for teachers

        flash(f"Welcome {user.get('name','')}", "success")
        return redirect(url_for("chatbot_interface"))

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))

# ===========================
# CHATBOT PAGE
# ===========================
@app.route("/chatbot")
def chatbot_interface():
    if not session.get("user_id"):
        flash("Please login first.", "warning")
        return redirect(url_for("login"))
    return render_template("chatbot.html", user=session.get("name"))

# ===========================
# GET RESPONSE
# ===========================
@app.route("/get_response", methods=["POST"])
def get_response():
    if not session.get("user_id"):
        return jsonify({"response": "Please login first."})

    msg = (request.get_json(silent=True) or {}).get("msg", "").strip()
    if not msg:
        return jsonify({"response": ""})

    bot_reply = ""

    # ✅ Only students get chatbot response
    if session.get("role") == "student":
        bot_reply = chatbot_response(msg)
    else:
        bot_reply = ""  # Teachers: no bot reply

    try:
        # Save the message; teacher messages will be visible to students via role field
        mongo.db.messages.insert_one({
            "from_user": ObjectId(session["user_id"]),
            "role": session.get("role"),
            "message": msg,
            "response": bot_reply,
            "ts": datetime.utcnow()
        })
    except Exception as e:
        app.logger.warning(f"Failed to save message: {e}")

    return jsonify({"response": bot_reply})

# ===========================
# GET CHAT HISTORY
# ===========================
@app.route("/get_chat_history")
def get_chat_history():
    if not session.get("user_id"):
        return jsonify({"success": False, "messages": [], "error": "Not logged in"})

    try:
        user_id_obj = ObjectId(session["user_id"])
        role = session.get("role")
        messages = []

        # ---------------------------
        # Fetch base chat messages
        # ---------------------------
        chat_filter = []
        if role == "student":
            # Student sees: their own messages + teacher messages (excluding teacher assignment duplicates)
            chat_filter = {
                "$or": [
                    {"from_user": user_id_obj},
                    {"role": "teacher"}
                ]
            }
        else:  # teacher
            # Teacher sees: their own messages + student assignment uploads
            chat_filter = {
                "$or": [
                    {"from_user": user_id_obj},
                    {"$and": [
                        {"role": "student"},
                        {"message": {"$regex": "Assignment uploaded"}}
                    ]}
                ]
            }

        chat_msgs = list(mongo.db.messages.find(chat_filter))

        # ---------------------------
        # Teacher assignments
        # ---------------------------
        teacher_assignments = list(mongo.db.teacher_assignments.find({}))
        teacher_file_ids = {str(a['file_id']) for a in teacher_assignments}

        if role == "student":
            seen_assignment_ids = set()
            for a in teacher_assignments:
                fid_str = str(a['file_id'])
                if fid_str in seen_assignment_ids:
                    continue
                seen_assignment_ids.add(fid_str)

                messages.append({
                    "id": fid_str,
                    "role": "teacher",
                    "message": f"📘 Assignment available: "
                               f"<a href='{url_for('download_assignment_file', file_id=fid_str)}' target='_blank'>{a['filename']}</a>",
                    "response": "",
                    "ts": a.get("uploaded_at") or datetime.utcnow(),
                    "from_user": str(a.get("uploaded_by")) if a.get("uploaded_by") else None
                })

        # ---------------------------
        # Marksheets
        # ---------------------------
        if role == "student":
            all_marksheets = list(mongo.db.marksheets.find({"usn": session.get("usn")}))
            for ms in all_marksheets:
                messages.append({
                    "id": str(ms["_id"]),
                    "role": "system",
                    "message": f"📄 Your marksheet is ready: "
                               f"<a href='{url_for('download_marksheet_file', file_id=str(ms['file_id']))}' target='_blank'>{ms.get('filename')}</a>",
                    "response": "",
                    "ts": ms.get("uploaded_at") or datetime.utcnow()
                })
        else:
            teacher_marksheets = list(mongo.db.marksheets.find({"uploaded_by": user_id_obj}))
            for ms in teacher_marksheets:
                messages.append({
                    "id": str(ms["_id"]),
                    "role": "teacher",
                    "message": f"📄 Marksheet uploaded: "
                               f"<a href='{url_for('download_marksheet_file', file_id=str(ms['file_id']))}' target='_blank'>{ms.get('filename')}</a>",
                    "response": "",
                    "ts": ms.get("uploaded_at") or datetime.utcnow()
                })

        # ---------------------------
        # Filter out teacher assignment duplicates from chat_msgs
        # ---------------------------
        filtered_chat_msgs = []
        for msg in chat_msgs:
            # skip teacher messages that are assignment links already included
            if role == "student" and msg.get("role") == "teacher":
                if any(fid in msg.get("message", "") for fid in teacher_file_ids):
                    continue
            filtered_chat_msgs.append(msg)

        # ---------------------------
        # Append remaining chat messages
        # ---------------------------
        for msg in filtered_chat_msgs:
            messages.append({
                "id": str(msg.get("_id")),
                "role": msg.get("role", "user"),
                "message": msg.get("message", ""),
                "response": msg.get("response", ""),
                "ts": msg.get("ts") or msg.get("created_at") or datetime.utcnow(),
                "from_user": str(msg.get("from_user")) if msg.get("from_user") else ""
            })

        # ---------------------------
        # Sort all messages by timestamp
        # ---------------------------
        messages.sort(key=lambda x: x["ts"])

        # Convert datetime to ISO string for frontend
        for m in messages:
            if isinstance(m["ts"], datetime):
                m["ts"] = m["ts"].isoformat()

        return jsonify({"success": True, "messages": messages})

    except Exception as e:
        app.logger.exception("Error fetching chat history")
        return jsonify({"success": False, "messages": [], "error": str(e)})


# ===========================
# DELETE MESSAGE
# ===========================
@app.route("/delete_message/<msg_id>", methods=["DELETE"])
def delete_message(msg_id):
    if not session.get("user_id"):
        return jsonify({"success": False, "error": "Not logged in"}), 403

    try:
        msg = mongo.db.messages.find_one({"_id": ObjectId(msg_id)})
        if not msg:
            return jsonify({"success": False, "error": "Message not found"}), 404

        owner_id = str(msg.get("from_user")) if msg.get("from_user") else ""
        role = session.get("role")

        # Only message owner OR teacher can delete
        if owner_id != session["user_id"] and role != "teacher":
            return jsonify({"success": False, "error": "Not allowed"}), 403

        import re

        # ---------------------------
        # Teacher deleting marksheet
        # ---------------------------
        if role == "teacher" and "marksheet" in msg.get("message", "").lower():
            match = re.search(r"file_id=([a-f0-9]{24})", msg["message"])
            if match:
                file_id = ObjectId(match.group(1))
                mongo.db.marksheets.delete_one({"file_id": file_id})
                try:
                    fs.delete(file_id)
                except Exception:
                    app.logger.warning(f"File {file_id} not found in GridFS")

        # ---------------------------
        # Teacher deleting their own uploaded assignment
        # ---------------------------
        if role == "teacher" and "assignment uploaded" in msg.get("message", "").lower():
            match = re.search(r"file_id=([a-f0-9]{24})", msg["message"])
            if match:
                file_id = ObjectId(match.group(1))
                mongo.db.teacher_assignments.delete_one({"file_id": file_id})
                try:
                    fs.delete(file_id)
                except Exception:
                    app.logger.warning(f"File {file_id} not found in GridFS")

        # ---------------------------
        # Student deleting their own uploaded assignment
        # ---------------------------
        if role == "student" and "assignment uploaded" in msg.get("message", "").lower():
            match = re.search(r"file_id=([a-f0-9]{24})", msg["message"])
            if match:
                file_id = ObjectId(match.group(1))
                mongo.db.assignments.delete_one({"file_id": file_id, "student_usn": session.get("usn")})
                try:
                    fs.delete(file_id)
                except Exception:
                    app.logger.warning(f"File {file_id} not found in GridFS")

        # ---------------------------
        # Delete the message itself
        # ---------------------------
        mongo.db.messages.delete_one({"_id": ObjectId(msg_id)})

        return jsonify({"success": True})

    except Exception as e:
        app.logger.exception("Delete message failed")
        return jsonify({"success": False, "error": str(e)}), 500

# ===========================
# ASSIGNMENTS
# ===========================
@app.route("/upload_assignment", methods=["POST"])
def upload_assignment():
    if session.get("role") != "student":
        flash("Only students can upload assignments.", "danger")
        return redirect(url_for("chatbot_interface"))

    file = request.files.get("file")
    if not file or file.filename == "":
        flash("No file selected.", "danger")
        return redirect(url_for("chatbot_interface"))

    allowed = (".pdf", ".docx", ".doc", ".zip", ".rar", ".py", ".txt")
    if not file.filename.lower().endswith(allowed):
        flash("File type not allowed.", "danger")
        return redirect(url_for("chatbot_interface"))

    try:
        file_bytes = file.read()
        file_id = fs.put(file_bytes, filename=secure_filename(file.filename), content_type=file.content_type)

        student = mongo.db.users.find_one({"_id": ObjectId(session["user_id"])})
        mongo.db.assignments.insert_one({
            "student_usn": student.get("usn"),
            "filename": secure_filename(file.filename),
            "file_id": file_id,
            "submitted_at": datetime.utcnow(),
            "status": "submitted",
            "teacher_comments": None
        })

        # Add a chat message visible to both student and teacher
        mongo.db.messages.insert_one({
            "from_user": ObjectId(session["user_id"]),
            "role": "student",
            "message": f"📤 Assignment uploaded: <a href='{url_for('download_assignment_file', file_id=str(file_id))}' target='_blank'>{file.filename}</a>",
            "response": "",
            "ts": datetime.utcnow()
        })

        flash(f"Assignment '{file.filename}' uploaded successfully.", "success")
    except Exception as e:
        app.logger.exception("Failed to upload assignment")
        flash("Failed to upload assignment.", "danger")

    return redirect(url_for("chatbot_interface"))
#--------------------teacher--------------------
@app.route("/upload_assignment_teacher", methods=["POST"])
def upload_assignment_teacher():
    if session.get("role") != "teacher":
        flash("Only teachers can upload assignments.", "danger")
        return redirect(url_for("chatbot_interface"))

    file = request.files.get("file")
    if not file or file.filename == "":
        flash("No file selected.", "danger")
        return redirect(url_for("chatbot_interface"))

    allowed = (".pdf", ".docx", ".doc", ".zip", ".rar", ".py", ".txt")
    if not file.filename.lower().endswith(allowed):
        flash("File type not allowed.", "danger")
        return redirect(url_for("chatbot_interface"))

    try:
        file_bytes = file.read()
        file_id = fs.put(file_bytes, filename=secure_filename(file.filename), content_type=file.content_type)

        mongo.db.teacher_assignments.insert_one({
            "filename": secure_filename(file.filename),
            "file_id": file_id,
            "uploaded_by": ObjectId(session["user_id"]),
            "uploaded_at": datetime.utcnow(),
            "for_students": True  # marker so students can see it
        })

        # Add chat message visible to all
        mongo.db.messages.insert_one({
            "from_user": ObjectId(session["user_id"]),
            "role": "teacher",
            "message": f"📘 Assignment available: <a href='{url_for('download_assignment_file', file_id=str(file_id))}' target='_blank'>{file.filename}</a>",
            "response": "",
            "ts": datetime.utcnow()
        })

        flash(f"Assignment '{file.filename}' uploaded successfully.", "success")

    except Exception as e:
        app.logger.exception("Failed to upload teacher assignment")
        flash("Failed to upload assignment.", "danger")

    return redirect(url_for("chatbot_interface"))

#================================
# MARKSHEETS
# ===========================
def create_pdf_from_row(row: dict) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    text = c.beginText(40, 750)
    text.setFont("Helvetica", 12)

    for col, val in row.items():
        text.textLine(f"{col}: {val}")

    c.drawText(text)
    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()

@app.route("/upload_marksheet_chatbot", methods=["POST"])
def upload_marksheet_chatbot():
    if session.get("role") != "teacher":
        flash("Only teachers can upload marksheets.", "danger")
        return redirect(url_for("chatbot_interface"))

    file = request.files.get("file")
    if not file or not file.filename.lower().endswith((".xls", ".xlsx")):
        flash("Please upload a valid Excel file (.xls/.xlsx)", "danger")
        return redirect(url_for("chatbot_interface"))

    try:
        df = pd.read_excel(file)
        if "USN" not in df.columns:
            flash("Excel must contain 'USN' column.", "danger")
            return redirect(url_for("chatbot_interface"))

        saved_count = 0
        for _, row in df.iterrows():
            pdf_bytes = create_pdf_from_row(row.to_dict())
            filename = f"{row.get('Name','Student')}_marksheet.pdf"
            file_id = fs.put(pdf_bytes, filename=filename, content_type="application/pdf")

            mongo.db.marksheets.insert_one({
                "usn": row["USN"],
                "filename": filename,
                "file_id": file_id,
                "uploaded_at": datetime.utcnow(),
                "uploaded_by": session.get("user_id"),
            })
            saved_count += 1

        # Add a teacher chat message announcing marksheet upload (students will also see per-student system links)
        mongo.db.messages.insert_one({
            "from_user": ObjectId(session["user_id"]),
            "role": "teacher",
            "message": f"📄 Marksheets uploaded by teacher {session.get('name','')}. Students, please check your marksheets.",
            "response": "",
            "ts": datetime.utcnow()
        })

        flash(f"{saved_count} marksheets uploaded successfully!", "success")
    except Exception as e:
        app.logger.exception(f"Error processing Excel: {e}")
        flash("Error while processing file", "danger")

    return redirect(url_for("chatbot_interface"))

@app.route("/download_marksheet")
def download_marksheet():
    if session.get("role") != "student":
        flash("Only students can download marksheets.", "danger")
        return redirect(url_for("chatbot_interface"))

    student = mongo.db.users.find_one({"_id": ObjectId(session["user_id"])})
    usn = student.get("usn")
    if not usn:
        flash("USN not found for your account.", "danger")
        return redirect(url_for("chatbot_interface"))

    file_doc = mongo.db.marksheets.find_one({
        "$or": [{"usn": usn}, {"student_usn": usn}]
    })
    if not file_doc:
        flash("No marksheet found for your USN.", "warning")
        return redirect(url_for("chatbot_interface"))

    file_obj = fs.get(ObjectId(file_doc["file_id"]))
    return send_file(
        BytesIO(file_obj.read()),
        download_name=file_doc["filename"],
        as_attachment=True,
        mimetype="application/pdf"
    )

@app.route("/get_marksheet_link")
def get_marksheet_link():
    if session.get("role") != "student":
        return jsonify({"success": False, "message": "Only students can access this."}), 403

    student = mongo.db.users.find_one({"_id": ObjectId(session["user_id"])})
    usn = student.get("usn")
    if not usn:
        return jsonify({"success": False, "message": "USN not found"}), 404

    file_doc = mongo.db.marksheets.find_one({
        "$or": [{"usn": usn}, {"student_usn": usn}]
    })
    if not file_doc:
        return jsonify({"success": False, "message": "No marksheet found"}), 404

    link = url_for("download_marksheet_file", file_id=str(file_doc["file_id"]))
    return jsonify({"success": True, "link": link})

@app.route("/marksheet/<file_id>/download")
def download_marksheet_file(file_id):
    file_obj = fs.get(ObjectId(file_id))
    return send_file(
        BytesIO(file_obj.read()),
        download_name=file_obj.filename,
        as_attachment=True,
        mimetype="application/pdf"
    )

@app.route("/view_marksheets")
def view_marksheets():
    if session.get("role") != "student":
        flash("Only students can view marksheets.", "danger")
        return redirect(url_for("chatbot_interface"))

    student = mongo.db.users.find_one({"_id": ObjectId(session["user_id"])})
    student_usn = student.get("usn") if student else None

    if not student_usn:
        flash("USN not found for your account.", "danger")
        return redirect(url_for("chatbot_interface"))

    marksheets = list(mongo.db.marksheets.find({
        "$or": [
            {"usn": student_usn},
            {"student_usn": student_usn}
        ]
    }))

    return render_template("view_marksheets.html", marksheets=marksheets)

@app.route("/view_assignments")
def view_assignments():
    if session.get("role") != "teacher":
        flash("Only teachers can view assignments.", "danger")
        return redirect(url_for("chatbot_interface"))

    assignments = list(mongo.db.assignments.find())
    return render_template("view_assignments.html", assignments=assignments)

# ===========================
# CLEAR CHAT HISTORY
# ===========================
@app.route("/clear_chat_history", methods=["POST"])
def clear_chat_history():
    if not session.get("user_id"):
        return jsonify({"success": False, "error": "Not logged in"})

    try:
        user_id = ObjectId(session["user_id"])

        if session.get("role") == "teacher":
            # Delete chat messages sent by this teacher
            mongo.db.messages.delete_many({"from_user": user_id})

            # Delete assignments uploaded by teacher
            assignments = mongo.db.teacher_assignments.find({"uploaded_by": user_id})
            for a in assignments:
                try:
                    fs.delete(a["file_id"])
                except Exception:
                    pass
            mongo.db.teacher_assignments.delete_many({"uploaded_by": user_id})

            # Delete marksheets uploaded by teacher
            marksheets = mongo.db.marksheets.find({"uploaded_by": session["user_id"]})
            for m in marksheets:
                try:
                    fs.delete(m["file_id"])
                except Exception:
                    pass
            mongo.db.marksheets.delete_many({"uploaded_by": session["user_id"]})

            return jsonify({"success": True, "message": "All chat, assignments & marksheets cleared"})

        else:
            # Student clears only their own messages
            mongo.db.messages.delete_many({"from_user": user_id})
            return jsonify({"success": True, "message": "Your chat history cleared"})

    except Exception as e:
        app.logger.exception("Failed to clear chat")
        return jsonify({"success": False, "error": str(e)}), 500



@app.route("/assignment/<file_id>/download")
def download_assignment_file(file_id):
    try:
        file_obj = fs.get(ObjectId(file_id))
        return send_file(
            BytesIO(file_obj.read()),
            download_name=file_obj.filename,
            as_attachment=True,
            mimetype=file_obj.content_type
        )
    except Exception as e:
        flash("File not found or cannot be downloaded.", "danger")
        return redirect(url_for("chatbot_interface"))

# ===========================
# RUN APP
# ===========================
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)  

