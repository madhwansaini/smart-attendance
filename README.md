🎓 Smart Attendance System (Anti-Proxy)

A highly secure, multi-layered digital attendance pipeline built to completely eliminate proxy attendance (buddy punching, GPS spoofing, and the "WhatsApp Corridor" exploit).

This system uses a "Triangulation of Trust" requiring a student to verify three independent metrics simultaneously to be marked present.

🚀 The Triangulation of Trust (Features)

Who you are (Biometrics & Liveness): - Uses face_recognition (dlib) for 128-d deep learning facial embeddings.

Requires real-time active liveness detection (blink/mouth open via facial landmarks) to neutralize photo/video replay attacks.

Where you are (Macro-Location): - Uses the HTML5 Geolocation API and Python Haversine formula backend to ensure the device is physically within 50 meters of the classroom coordinates.

When you are there (Micro-Location): - The ultimate proxy-killer. The teacher's projector displays a Cryptographic TOTP (Time-Based One-Time Password) QR code that mathematically rotates every 10 seconds.

Taking a photo and sending it to a friend outside the classroom will result in an expired token rejection.

🛠️ Tech Stack

Backend: Python, Flask

Computer Vision: OpenCV, dlib, face_recognition

Database: MySQL

Security: pyotp (TOTP generation), Haversine geographic math

Frontend: HTML5, Tailwind CSS, html5-qrcode (Mobile-optimized)

⚙️ Installation & Setup

Clone the repository:

git clone [https://github.com/YOUR-USERNAME/smart-attendance.git](https://github.com/YOUR-USERNAME/smart-attendance.git)
cd smart-attendance


Install dependencies:

pip install Flask pyotp opencv-python face_recognition mysql-connector-python pyOpenSSL


Database Setup:
Create a MySQL database named smart_attendance and run the following schema:

CREATE TABLE attendance_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_name VARCHAR(100) NOT NULL,
    check_in_date DATE NOT NULL,
    check_in_time TIME NOT NULL,
    verification_method VARCHAR(50),
    distance_meters INT
);


Run the Server:

python server.py


Note: Ensure your device and smartphone are on the same local network. Access the dashboard at http://localhost:5000 and the student scanner at https://<YOUR_IP>:5000/student.