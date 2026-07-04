import cv2

# Turn on the webcam (Camera 0 is your default computer camera)
camera = cv2.VideoCapture(0)

while True:
    # Read what the camera is seeing
    success, frame = camera.read()
    
    # Show it in a window named "My First Project"
    cv2.imshow("My First Project", frame)
    
    # Wait for the 'q' key to be pressed to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()