import cv2

cam = cv2.VideoCapture(4)


while cam.isOpened():
    ret, frame = cam.read()
    frame = cv2.resize(frame, (640, 480))
    if not ret:
        print("Failed to grab frame")
        break
    cv2.imshow("Camera", frame)

    if cv2.waitKey(1) == 27:
        break  # Exit on ESC key
    
cv2.destroyAllWindows()