import cv2
from ultralytics import YOLO

# Load trained seatbelt model
model = YOLO(r"C:\sb\runs\detect\train-3\weights\best.pt")

# Open webcam
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Could not open webcam.")
    exit()

while True:
    ret, frame = cap.read()

    if not ret:
        print("Error: Could not read webcam frame.")
        break

    # Run detection
    results = model.predict(
        source=frame,
        conf=0.85,  # Increased confidence threshold
        verbose=False
    )

    # Create a copy of frame
    annotated_frame = frame.copy()

    # Process detections
    for box in results[0].boxes:

        confidence = float(box.conf[0])

        # Ignore weak detections
        if confidence < 0.85:
            continue

        # Bounding box coordinates
        x1, y1, x2, y2 = map(int, box.xyxy[0])

        # Draw rectangle
        cv2.rectangle(
            annotated_frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        # Display confidence
        label = f"Seatbelt {confidence:.2f}"

        cv2.putText(
            annotated_frame,
            label,
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

    # Show result
    cv2.imshow("StayAwake - Seat Belt Detection", annotated_frame)

    # Quit with Q
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()