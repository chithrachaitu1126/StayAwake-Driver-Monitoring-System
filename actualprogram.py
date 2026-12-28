import cv2
import mediapipe as mp
import numpy as np
import time
import winsound
from scipy.spatial import distance
from ultralytics import YOLO

from alertsystem import AlertSystem
from database import save_alert


# -------------------------------------------------
# ALERT SOUND
# -------------------------------------------------

def play_alert_sound():
    winsound.Beep(1000, 500)


# -------------------------------------------------
# THRESHOLDS
# -------------------------------------------------

EAR_THRESHOLD = 0.23
MAR_THRESHOLD = 0.60

# YOUR TRAINED SEAT BELT MODEL
SEATBELT_MODEL_PATH = r"C:\sb\runs\detect\train-7\weights\best.pt"

# YOLO phone model
PHONE_MODEL_PATH = "yolov8n.pt"


# -------------------------------------------------
# LOAD MEDIAPIPE FACE MESH
# -------------------------------------------------

mp_face_mesh = mp.solutions.face_mesh

face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode=False,
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)


# -------------------------------------------------
# LOAD YOLO MODELS
# -------------------------------------------------

print("Loading models...")

print("Loading seat belt model...")
seatbelt_model = YOLO(SEATBELT_MODEL_PATH)

print("Loading phone model...")
phone_model = YOLO(PHONE_MODEL_PATH)

print("Models loaded successfully!")


# -------------------------------------------------
# FACE LANDMARK POINTS
# -------------------------------------------------

LEFT_EYE = [33, 160, 158, 133, 153, 144]

RIGHT_EYE = [362, 385, 387, 263, 373, 380]

MOUTH = [61, 13, 291, 308, 14, 78]

HEAD_POSE_IDS = [33, 263, 1, 61, 291, 199]


# -------------------------------------------------
# EYE ASPECT RATIO
# -------------------------------------------------

def eye_aspect_ratio(eye):

    A = distance.euclidean(
        eye[1],
        eye[5]
    )

    B = distance.euclidean(
        eye[2],
        eye[4]
    )

    C = distance.euclidean(
        eye[0],
        eye[3]
    )

    if C == 0:
        return 0.0

    return (A + B) / (2.0 * C)


# -------------------------------------------------
# MOUTH ASPECT RATIO
# -------------------------------------------------

def mouth_aspect_ratio(mouth):

    A = distance.euclidean(
        mouth[1],
        mouth[5]
    )

    B = distance.euclidean(
        mouth[2],
        mouth[4]
    )

    C = distance.euclidean(
        mouth[0],
        mouth[3]
    )

    if C == 0:
        return 0.0

    return (A + B) / (2.0 * C)


# -------------------------------------------------
# ALERT SYSTEM
# -------------------------------------------------

alert_system = AlertSystem()

previous_alerts = []

previous_seatbelt_status = None


# -------------------------------------------------
# OPEN WEBCAM
# -------------------------------------------------

cap = cv2.VideoCapture(0)

if not cap.isOpened():

    print("Error: Could not open webcam.")

    exit()


print("StayAwake monitoring started.")
print("Press Q to exit.")


# -------------------------------------------------
# MAIN LOOP
# -------------------------------------------------

while True:

    success, frame = cap.read()

    if not success:

        print("Could not read webcam frame.")

        break


    # -------------------------------------------------
    # FLIP WEBCAM
    # -------------------------------------------------

    frame = cv2.flip(frame, 1)

    h, w, _ = frame.shape


    # -------------------------------------------------
    # DEFAULT VALUES
    # -------------------------------------------------

    ear = 0.30
    mar = 0.0

    yawning = False

    head_pose = "CENTER"

    phone_detected = False

    seatbelt_detected = False

    face_detected = False


    # =================================================
    # FACE MESH
    # =================================================

    rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    results = face_mesh.process(rgb)


    if results.multi_face_landmarks:

        face_detected = True

        face_landmarks = results.multi_face_landmarks[0]


        # -------------------------------------------------
        # LEFT EYE
        # -------------------------------------------------

        left_eye = []

        for idx in LEFT_EYE:

            x = int(
                face_landmarks.landmark[idx].x * w
            )

            y = int(
                face_landmarks.landmark[idx].y * h
            )

            left_eye.append(
                (x, y)
            )

            cv2.circle(
                frame,
                (x, y),
                2,
                (0, 255, 0),
                -1
            )


        # -------------------------------------------------
        # RIGHT EYE
        # -------------------------------------------------

        right_eye = []

        for idx in RIGHT_EYE:

            x = int(
                face_landmarks.landmark[idx].x * w
            )

            y = int(
                face_landmarks.landmark[idx].y * h
            )

            right_eye.append(
                (x, y)
            )

            cv2.circle(
                frame,
                (x, y),
                2,
                (0, 255, 0),
                -1
            )


        # -------------------------------------------------
        # EAR
        # -------------------------------------------------

        if len(left_eye) == 6 and len(right_eye) == 6:

            left_ear = eye_aspect_ratio(
                left_eye
            )

            right_ear = eye_aspect_ratio(
                right_eye
            )

            ear = (
                left_ear +
                right_ear
            ) / 2.0


        # -------------------------------------------------
        # MOUTH / YAWNING
        # -------------------------------------------------

        mouth = []

        for idx in MOUTH:

            x = int(
                face_landmarks.landmark[idx].x * w
            )

            y = int(
                face_landmarks.landmark[idx].y * h
            )

            mouth.append(
                (x, y)
            )

            cv2.circle(
                frame,
                (x, y),
                3,
                (0, 255, 255),
                -1
            )


        if len(mouth) == 6:

            mar = mouth_aspect_ratio(
                mouth
            )

            if mar > MAR_THRESHOLD:

                yawning = True


        # -------------------------------------------------
        # HEAD POSE
        # -------------------------------------------------

        face_2d = []

        face_3d = []

        for idx in HEAD_POSE_IDS:

            lm = face_landmarks.landmark[idx]

            x = int(lm.x * w)

            y = int(lm.y * h)

            face_2d.append(
                [x, y]
            )

            face_3d.append(
                [x, y, lm.z]
            )


        face_2d = np.array(
            face_2d,
            dtype=np.float64
        )

        face_3d = np.array(
            face_3d,
            dtype=np.float64
        )


        focal_length = w


        cam_matrix = np.array([
            [focal_length, 0, w / 2],
            [0, focal_length, h / 2],
            [0, 0, 1]
        ])


        dist_matrix = np.zeros(
            (4, 1),
            dtype=np.float64
        )


        try:

            success_pnp, rot_vec, trans_vec = cv2.solvePnP(
                face_3d,
                face_2d,
                cam_matrix,
                dist_matrix
            )


            if success_pnp:

                rmat, jac = cv2.Rodrigues(
                    rot_vec
                )

                angles, _, _, _, _, _ = cv2.RQDecomp3x3(
                    rmat
                )

                x_angle = angles[0] * 360

                y_angle = angles[1] * 360


                if y_angle < -10:

                    head_pose = "LEFT"

                elif y_angle > 10:

                    head_pose = "RIGHT"

                elif x_angle < -10:

                    head_pose = "DOWN"

                elif x_angle > 10:

                    head_pose = "UP"

                else:

                    head_pose = "CENTER"


        except Exception:

            head_pose = "CENTER"


    # =================================================
    # SEAT BELT DETECTION
    # =================================================

    seatbelt_results = seatbelt_model.predict(
        source=frame,
        conf=0.70,
        verbose=False
    )


    seatbelt_detected = False


    for result in seatbelt_results:

        if result.boxes is None:
            continue


        for box in result.boxes:

            class_id = int(
                box.cls[0]
            )

            class_name = seatbelt_model.names[class_id]


            # YOUR TRAINED CLASS
            if class_name.lower() == "seat_belt":

                seatbelt_detected = True


    # -------------------------------------------------
    # DRAW SEAT BELT DETECTION
    # -------------------------------------------------

    if len(seatbelt_results) > 0:

        frame = seatbelt_results[0].plot(
            img=frame
        )


    # =================================================
    # PHONE DETECTION
    # =================================================

    phone_results = phone_model(
        frame,
        conf=0.50,
        verbose=False
    )


    for result in phone_results:

        if result.boxes is None:
            continue


        for box in result.boxes:

            class_id = int(
                box.cls[0]
            )

            class_name = phone_model.names[class_id]


            if class_name == "cell phone":

                phone_detected = True


    # -------------------------------------------------
    # DRAW PHONE DETECTION
    # -------------------------------------------------

    if len(phone_results) > 0:

        frame = phone_results[0].plot(
            img=frame
        )


    # =================================================
    # CHECK ALERTS
    # =================================================

    alerts = alert_system.check_alerts(

        ear=ear,

        yawning=yawning,

        head_pose=head_pose,

        phone_detected=phone_detected,

        seatbelt_detected=seatbelt_detected
    )


    # =================================================
    # SAVE SEAT BELT STATUS
    # =================================================

    if previous_seatbelt_status is None:

        if seatbelt_detected:

            save_alert(
                "SEAT BELT DETECTED"
            )

        else:

            save_alert(
                "SEAT BELT NOT DETECTED"
            )


        previous_seatbelt_status = seatbelt_detected


    elif seatbelt_detected != previous_seatbelt_status:

        if seatbelt_detected:

            save_alert(
                "SEAT BELT DETECTED"
            )

        else:

            save_alert(
                "SEAT BELT NOT DETECTED"
            )


        previous_seatbelt_status = seatbelt_detected


    # =================================================
    # SAVE OTHER ALERTS
    # =================================================

    if alerts:

        for alert in alerts:

            if alert not in previous_alerts:

                play_alert_sound()

                save_alert(alert)


        previous_alerts = alerts.copy()


    else:

        previous_alerts = []


    # =================================================
    # SYSTEM STATUS
    # =================================================

    status = alert_system.get_status()


    # =================================================
    # CAMERA
    # =================================================

    camera_width = 900

    camera_height = 600


    camera = cv2.resize(
        frame,
        (
            camera_width,
            camera_height
        )
    )


    # =================================================
    # RIGHT PANEL
    # =================================================

    panel_width = 400


    panel = np.zeros(
        (
            camera_height,
            panel_width,
            3
        ),
        dtype=np.uint8
    )


    panel[:] = (
        25,
        25,
        25
    )


    # =================================================
    # TITLE
    # =================================================

    cv2.putText(
        panel,
        "STAYAWAKE",
        (35, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.2,
        (255, 255, 255),
        3
    )


    cv2.putText(
        panel,
        "DRIVER MONITORING SYSTEM",
        (35, 82),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (180, 180, 180),
        1
    )


    # =================================================
    # STATUS FUNCTION
    # =================================================

    def draw_status(
        label,
        value,
        y,
        good
    ):

        if good:

            symbol = "OK"

            color = (
                0,
                220,
                0
            )

        else:

            symbol = "!"

            color = (
                0,
                0,
                255
            )


        cv2.putText(
            panel,
            label,
            (35, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.60,
            (210, 210, 210),
            2
        )


        cv2.putText(
            panel,
            f"{symbol} {value}",
            (190, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2
        )


    # =================================================
    # DISPLAY INFORMATION
    # =================================================

    draw_status(
        "Face",
        "DETECTED" if face_detected else "NOT DETECTED",
        140,
        face_detected
    )


    draw_status(
        "Eyes",
        "NORMAL" if ear >= EAR_THRESHOLD else "CLOSED",
        185,
        ear >= EAR_THRESHOLD
    )


    draw_status(
        "Yawning",
        "YES" if yawning else "NO",
        230,
        not yawning
    )


    draw_status(
        "Head",
        head_pose,
        275,
        head_pose == "CENTER"
    )


    draw_status(
        "Phone",
        "DETECTED" if phone_detected else "NOT DETECTED",
        320,
        not phone_detected
    )


    draw_status(
        "Seatbelt",
        "DETECTED" if seatbelt_detected else "NOT DETECTED",
        365,
        seatbelt_detected
    )


    # =================================================
    # EAR AND MAR
    # =================================================

    cv2.putText(
        panel,
        f"EAR : {ear:.2f}",
        (35, 415),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (180, 180, 180),
        1
    )


    cv2.putText(
        panel,
        f"MAR : {mar:.2f}",
        (180, 415),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (180, 180, 180),
        1
    )


    # =================================================
    # STATUS COLOR
    # =================================================

    if status == "SAFE":

        status_color = (
            0,
            200,
            0
        )

    elif status == "WARNING":

        status_color = (
            0,
            200,
            255
        )

    else:

        status_color = (
            0,
            0,
            255
        )


    # =================================================
    # SYSTEM STATUS
    # =================================================

    cv2.putText(
        panel,
        "SYSTEM STATUS",
        (35, 465),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (180, 180, 180),
        1
    )


    cv2.putText(
        panel,
        status,
        (35, 515),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.3,
        status_color,
        3
    )


    cv2.putText(
        panel,
        f"ACTIVE ALERTS: {len(alerts)}",
        (35, 560),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (220, 220, 220),
        1
    )


    # =================================================
    # COMBINE CAMERA + PANEL
    # =================================================

    dashboard = np.hstack(
        (
            camera,
            panel
        )
    )


    # =================================================
    # DISPLAY
    # =================================================

    cv2.imshow(
        "STAYAWAKE - Driver Monitoring",
        dashboard
    )


    # =================================================
    # PRESS Q TO EXIT
    # =================================================

    if cv2.waitKey(1) & 0xFF == ord("q"):

        break


# =================================================
# CLEANUP
# =================================================

cap.release()

cv2.destroyAllWindows()

face_mesh.close()

print("StayAwake stopped.")
