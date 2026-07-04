import cv2
import face_recognition
import os
import datetime
import math
import random

# --- NEW: Function to calculate Eye Aspect Ratio (EAR) ---
def get_ear(eye_points):
    """Calculates the distance between eyelids to detect a blink."""
    # Distance between vertical eye landmarks
    A = math.dist(eye_points[1], eye_points[5])
    B = math.dist(eye_points[2], eye_points[4])
    # Distance between horizontal eye landmarks
    C = math.dist(eye_points[0], eye_points[3])
    
    if C == 0:
        return 0
    return (A + B) / (2.0 * C)

# --- NEW: Function to calculate Mouth Aspect Ratio (MAR) ---
def get_mar(top_lip, bottom_lip):
    """Calculates the distance between lips to detect an open mouth."""
    # Top lip center is top_lip[3], bottom lip center is bottom_lip[3]
    A = math.dist(top_lip[3], bottom_lip[3])
    # Mouth corners are top_lip[0] and top_lip[6]
    B = math.dist(top_lip[0], top_lip[6])
    
    if B == 0:
        return 0
    return A / B

# --- Teach the AI to recognize YOU ---
print("Loading known faces from the dataset...")

known_image_path = "dataset/Madhwan.jpg" 

try:
    student_image = face_recognition.load_image_file(known_image_path)
    student_face_encoding = face_recognition.face_encodings(student_image)[0]
    
    known_face_encodings = [student_face_encoding]
    known_face_names = ["Madhwan"]
    print("Successfully learned Madhwan's face!")
    
except Exception as e:
    print(f"ERROR loading image: {e}")
    known_face_encodings = []
    known_face_names = []


# 1. Turn on the camera
camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
print("Camera is on! Look at the lens...")

# Setup CSV file and Tracking Variables
if not os.path.isfile('attendance.csv'):
    with open('attendance.csv', 'w') as f:
        f.write("Name,Date,Time\n")

already_logged_names = set() 
verified_live_names = set() 
user_challenges = {} # NEW: Remembers which challenge was randomly assigned to who!

EAR_THRESHOLD = 0.22 # If the eye distance drops below this, it's a blink!
MAR_THRESHOLD = 0.40 # If the mouth distance goes above this, it's open!

face_locations = []
face_encodings = []
face_names = []
face_landmarks_list = []
frame_counter = 0
process_interval = 5 

while True:
    success, frame = camera.read()
    if not success:
        break
    
    # Resize frame to 1/5 size (20%) for extreme speed!
    small_frame = cv2.resize(frame, (0, 0), fx=0.2, fy=0.2)
    rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
    
    frame_counter += 1
    if frame_counter % process_interval == 0:
        face_locations = face_recognition.face_locations(rgb_small_frame)
        # Find the eye and mouth landmarks!
        face_landmarks_list = face_recognition.face_landmarks(rgb_small_frame, face_locations)
        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
        
        face_names = []
        for face_encoding, face_landmarks in zip(face_encodings, face_landmarks_list):
            matches = face_recognition.compare_faces(known_face_encodings, face_encoding)
            name = "Unknown"

            if True in matches:
                first_match_index = matches.index(True)
                name = known_face_names[first_match_index]
            
            face_names.append(name)

            # --- BLINK & MOUTH DETECTION LOGIC ---
            if name != "Unknown":
                left_eye = face_landmarks['left_eye']
                right_eye = face_landmarks['right_eye']
                top_lip = face_landmarks['top_lip']
                bottom_lip = face_landmarks['bottom_lip']
                
                left_ear = get_ear(left_eye)
                right_ear = get_ear(right_eye)
                avg_ear = (left_ear + right_ear) / 2.0
                mar = get_mar(top_lip, bottom_lip)
                
                # Assign a random challenge if they don't have one yet!
                if name not in verified_live_names and name not in user_challenges:
                    user_challenges[name] = random.choice(["Blink", "Open Mouth"])
                
                active_challenge = user_challenges.get(name)

                # Check if they successfully completed their specific challenge
                if active_challenge == "Blink" and avg_ear < EAR_THRESHOLD:
                    if name not in verified_live_names:
                        print(f"\n👁️ BLINK DETECTED! {name} is verified as a real person.")
                        verified_live_names.add(name)
                        
                elif active_challenge == "Open Mouth" and mar > MAR_THRESHOLD:
                    if name not in verified_live_names:
                        print(f"\n👄 OPEN MOUTH DETECTED! {name} is verified as a real person.")
                        verified_live_names.add(name)
            
    # Display the results
    for (top, right, bottom, left), name in zip(face_locations, face_names):
        top *= 5
        right *= 5
        bottom *= 5
        left *= 5

        # Choose the box color and text based on Active Liveness Security
        if name == "Unknown":
            color = (0, 0, 255) # Red
            display_text = "Unknown"
        elif name not in verified_live_names:
            color = (0, 165, 255) # Orange
            active_challenge = user_challenges.get(name, "Detecting...")
            display_text = f"Action: {active_challenge}!"
        else:
            color = (0, 255, 0) # Green
            display_text = f"Verified: {name}"

            # Only log attendance IF they passed the random test!
            if name not in already_logged_names:
                now = datetime.datetime.now()
                date_str = now.strftime("%Y-%m-%d")
                time_str = now.strftime("%H:%M:%S")
                
                with open('attendance.csv', 'a') as f:
                    f.write(f"{name},{date_str},{time_str}\n")
                
                already_logged_names.add(name)
                print(f"✅ ATTENDANCE LOGGED: {name} at {time_str}")

        # Draw a box around the face
        cv2.rectangle(frame, (left, top), (right, bottom), color, 3)
        cv2.putText(frame, display_text, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    
    cv2.imshow("Smart Attendance - Face Recognition", frame)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()