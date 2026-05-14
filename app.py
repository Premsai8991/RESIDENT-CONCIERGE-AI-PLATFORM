from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "resident_secret_key"

DB_PATH = "data/concierge.db"


def init_db():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS service_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resident_name TEXT NOT NULL,
            apartment TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT DEFAULT 'Open',
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resident_name TEXT NOT NULL,
            service_name TEXT NOT NULL,
            service_type TEXT NOT NULL,
            preferred_date TEXT NOT NULL,
            status TEXT DEFAULT 'Requested',
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def index():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM service_requests")
    total_requests = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM service_requests WHERE status='Open'")
    open_requests = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM bookings")
    total_bookings = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total_requests=total_requests,
        open_requests=open_requests,
        total_bookings=total_bookings
    )

@app.route("/request-service", methods=["GET", "POST"])
def request_service():
    if request.method == "POST":
        resident_name = request.form["resident_name"]
        apartment = request.form["apartment"]
        category = request.form["category"]
        description = request.form["description"]
        priority = request.form["priority"]

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO service_requests 
            (resident_name, apartment, category, description, priority, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (resident_name, apartment, category, description, priority, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        conn.close()

        return redirect(url_for("dashboard"))

    return render_template("request_service.html")


@app.route("/local-services", methods=["GET", "POST"])
def local_services():
    services = [
        {"name": "Airport Ride Support", "type": "Travel"},
        {"name": "Apartment Cleaning", "type": "Home Service"},
        {"name": "Local Tour Experience", "type": "Tourism"},
        {"name": "Grocery Delivery Help", "type": "Resident Service"},
        {"name": "Move-in Assistance", "type": "Housing Support"}
    ]

    if request.method == "POST":
        resident_name = request.form["resident_name"]
        service_name = request.form["service_name"]
        service_type = request.form["service_type"]
        preferred_date = request.form["preferred_date"]

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO bookings
            (resident_name, service_name, service_type, preferred_date, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (resident_name, service_name, service_type, preferred_date, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        conn.close()

        return redirect(url_for("dashboard"))

    return render_template("local_services.html", services=services)


@app.route("/ai-assistant")
def ai_assistant():
    return render_template("ai_assistant.html")


@app.route("/api/assistant", methods=["POST"])
def assistant_reply():
    user_message = request.json.get("message", "").lower()

    response = {
        "intent": "General Support",
        "priority": "Low",
        "recommended_action": "Ask a follow-up question or guide the resident to the correct service.",
        "reply": "I’m your Resident Concierge AI. I can help with maintenance, cleaning, travel support, local services, move-in help, and resident questions."
    }

    if any(word in user_message for word in ["ac", "air conditioner", "leak", "broken", "repair", "maintenance", "plumbing", "electric"]):
        response = {
            "intent": "Maintenance Request",
            "priority": "High" if any(word in user_message for word in ["leak", "broken", "urgent", "flood", "electric"]) else "Medium",
            "recommended_action": "Create a maintenance service request and notify property operations.",
            "reply": "This sounds like a maintenance issue. I recommend submitting a service request with your apartment number, issue details, and urgency level."
        }

    elif any(word in user_message for word in ["airport", "ride", "travel", "flight", "pickup", "dropoff"]):
        response = {
            "intent": "Travel Assistance",
            "priority": "Medium",
            "recommended_action": "Route the resident to Local Services for airport ride or travel support booking.",
            "reply": "I can help with travel support. Please use Local Services to request airport ride support or travel assistance."
        }

    elif any(word in user_message for word in ["cleaning", "clean", "housekeeping"]):
        response = {
            "intent": "Cleaning Service",
            "priority": "Low",
            "recommended_action": "Route the resident to Local Services for apartment cleaning booking.",
            "reply": "Apartment cleaning can be booked from Local Services. Choose your preferred date and submit the request."
        }

    elif any(word in user_message for word in ["tour", "tourism", "local", "event", "experience", "visit"]):
        response = {
            "intent": "Tourism / Local Experience",
            "priority": "Low",
            "recommended_action": "Recommend local experience booking through the tourism services module.",
            "reply": "You can explore local tours and resident experiences through Local Services. This supports the housing and tourism super app workflow."
        }

    elif any(word in user_message for word in ["move", "move-in", "moving", "lease", "new resident"]):
        response = {
            "intent": "Move-In Support",
            "priority": "Medium",
            "recommended_action": "Create a move-in assistance request for property operations.",
            "reply": "For move-in support, I recommend submitting a service request so the housing team can coordinate assistance."
        }

    return jsonify(response)


@app.route("/admin")
def admin():
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM service_requests ORDER BY id DESC")
    requests_data = cursor.fetchall()

    cursor.execute("SELECT * FROM bookings ORDER BY id DESC")
    bookings_data = cursor.fetchall()

    conn.close()

    return render_template(
        "admin.html",
        requests_data=requests_data,
        bookings_data=bookings_data
    )

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        # Demo accounts
        if username == "admin" and password == "admin123":
            session["user"] = "admin"
            session["role"] = "admin"
            return redirect(url_for("admin"))

        elif username == "resident" and password == "resident123":
            session["user"] = "resident"
            session["role"] = "resident"
            return redirect(url_for("dashboard"))

        else:
            return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")

@app.route("/resolve_request/<int:request_id>")
def resolve_request(request_id):
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE service_requests SET status = 'Resolved' WHERE id = ?", (request_id,))
    conn.commit()
    conn.close()

    return redirect(url_for("admin"))


@app.route("/delete_request/<int:request_id>")
def delete_request(request_id):
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM service_requests WHERE id = ?", (request_id,))
    conn.commit()
    conn.close()

    return redirect(url_for("admin"))

@app.route("/complete_booking/<int:booking_id>")
def complete_booking(booking_id):
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE bookings
        SET status = 'Completed'
        WHERE id = ?
    """, (booking_id,))

    conn.commit()
    conn.close()

    return redirect(url_for("admin"))


@app.route("/delete_booking/<int:booking_id>")
def delete_booking(booking_id):
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM bookings
        WHERE id = ?
    """, (booking_id,))

    conn.commit()
    conn.close()

    return redirect(url_for("admin"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)