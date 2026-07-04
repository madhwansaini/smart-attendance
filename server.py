from flask import Flask, render_template, jsonify, request, send_file
import pyotp
import time
import datetime
import math
import os
import mysql.connector # NEW: Replaced CSV with MySQL

app = Flask(__name__)

# --- NEW: MySQL Database Configuration ---
db_config = {
    'host': 'localhost',
    'user': 'root',          # Change this to your MySQL username
    'password': 'password',  # Change this to your MySQL password
    'database': 'smart_attendance'
}

def get_db_connection():
    """Establishes a connection to the MySQL database."""
    return mysql.connector.connect(**db_config)

# This is a master secret key for the teacher's classroom.
TEACHER_SECRET = pyotp.random_base32()
print(f"Server started with Secret: {TEACHER_SECRET}")

# --- CLASSROOM GPS COORDINATES ---
# IMPORTANT: Change these to your actual latitude and longitude for testing!
CLASSROOM_LAT = 26.9124 
CLASSROOM_LNG = 75.7873
ALLOWED_RADIUS_METERS = 50

def calculate_distance(lat1, lon1, lat2, lon2):
    """Haversine formula to calculate distance between two GPS points in meters."""
    if not lat1 or not lon1: return 999999
    R = 6371000 # Earth radius in meters
    phi_1, phi_2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi_1) * math.cos(phi_2) * math.sin(delta_lambda / 2.0) ** 2
    return R * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))

@app.route('/')
def dashboard():
    """Serves the Teacher's Projector Screen (HTML)."""
    return render_template('dashboard.html')

@app.route('/student')
def student_app():
    """Serves the Student's Mobile Scanner App (HTML)."""
    return render_template('student.html')

@app.route('/admin')
def admin_dashboard():
    """Serves the Teacher's Analytics & Records Dashboard."""
    attendance_records = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Fetch all records, newest first
        cursor.execute("SELECT student_name, check_in_date, check_in_time, verification_method FROM attendance_logs ORDER BY id DESC")
        attendance_records = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Database Error: {e}")
        
    return render_template('admin.html', records=attendance_records)

@app.route('/download')
def download_csv():
    """Allows the teacher to securely download the raw CSV file."""
    if os.path.exists('attendance.csv'):
        return send_file('attendance.csv', as_attachment=True)
    return "No attendance data found!", 404

@app.route('/get_qr_token')
def get_qr_token():
    """API endpoint that the HTML page calls every second to get the latest QR token."""
    totp = pyotp.TOTP(TEACHER_SECRET, interval=10)
    current_token = totp.now()
    time_remaining = 10 - (int(time.time()) % 10)
    
    return jsonify({
        'token': current_token, 
        'time_remaining': time_remaining
    })

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    """The Validation Brain: Checks if the scanned token is valid."""
    data = request.json
    student_name = data.get("student_name")
    scanned_token = data.get("qr_token")
    student_lat = data.get("lat")
    student_lng = data.get("lng")

    # --- SECURITY LOCK 2 - Geofencing ---
    if student_lat is None or student_lng is None:
        return jsonify({"status": "error", "message": "GPS Location is required! Allow location permissions."})
        
    distance = calculate_distance(CLASSROOM_LAT, CLASSROOM_LNG, student_lat, student_lng)
    
    if distance > ALLOWED_RADIUS_METERS:
        print(f"❌ INVALID LOCATION: {student_name} is {int(distance)}m away!")
        return jsonify({"status": "error", "message": f"You are too far from class! ({int(distance)}m away)"})

    # --- SECURITY LOCK 3: Verify the QR token ---
    totp = pyotp.TOTP(TEACHER_SECRET, interval=10)
    is_valid = totp.verify(scanned_token, valid_window=1)

    if is_valid:
        # --- NEW: Log to MySQL Database instead of CSV! ---
        now = datetime.datetime.now()
        date_str = now.strftime('%Y-%m-%d')
        time_str = now.strftime('%H:%M:%S')
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = "INSERT INTO attendance_logs (student_name, check_in_date, check_in_time, verification_method, distance_meters) VALUES (%s, %s, %s, %s, %s)"
            val = (student_name, date_str, time_str, "QR_Verified", int(distance))
            cursor.execute(sql, val)
            conn.commit()
            cursor.close()
            conn.close()
            print(f"✅ VALID SCAN: {student_name} saved to MySQL! Distance: {int(distance)}m")
        except Exception as e:
            print(f"Database Save Error: {e}")
            return jsonify({"status": "error", "message": "Database Error"})

        return jsonify({"status": "success", "message": "Attendance marked."})
    else:
        print(f"❌ INVALID SCAN: {student_name} tried to use an expired QR code!")
        return jsonify({"status": "error", "message": "QR Code Expired or Invalid."})

if __name__ == '__main__':
    # NEW: host='0.0.0.0' allows other devices on your Wi-Fi to access the server!
    app.run(host='0.0.0.0', port=5000, debug=True)