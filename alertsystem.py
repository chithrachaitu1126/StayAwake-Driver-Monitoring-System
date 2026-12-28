import time


class AlertSystem:

    def __init__(self):

        # ============================================
        # THRESHOLDS
        # ============================================

        self.EAR_THRESHOLD = 0.23

        self.DROWSINESS_TIME = 2.0
        self.DISTRACTION_TIME = 2.0
        self.PHONE_TIME = 0.8
        self.SEATBELT_TIME = 2.0
        self.YAWNING_TIME = 0.8

        # Small grace period for unstable YOLO detection
        self.SEATBELT_GRACE_TIME = 1.0


        # ============================================
        # TIMERS
        # ============================================

        self.eyes_closed_start = None
        self.head_away_start = None
        self.phone_start = None
        self.seatbelt_missing_start = None
        self.yawning_start = None

        # Last time the seatbelt was successfully detected
        self.last_seatbelt_detected_time = None


        # ============================================
        # CURRENT STATUS
        # ============================================

        self.status = "SAFE"

        self.current_alerts = []


    # =================================================
    # CHECK ALERTS
    # =================================================

    def check_alerts(
        self,
        ear,
        yawning,
        head_pose,
        phone_detected,
        seatbelt_detected
    ):

        now = time.time()

        alerts = []


        # =================================================
        # 1. DROWSINESS
        # =================================================

        if ear < self.EAR_THRESHOLD:

            if self.eyes_closed_start is None:

                self.eyes_closed_start = now

            elif now - self.eyes_closed_start >= self.DROWSINESS_TIME:

                alerts.append("DROWSINESS DETECTED")

        else:

            self.eyes_closed_start = None


        # =================================================
        # 2. HEAD POSE / DISTRACTION
        # =================================================

        if head_pose in ["LEFT", "RIGHT", "UP", "DOWN"]:

            if self.head_away_start is None:

                self.head_away_start = now

            elif now - self.head_away_start >= self.DISTRACTION_TIME:

                alerts.append("DISTRACTION DETECTED")

        else:

            self.head_away_start = None


        # =================================================
        # 3. MOBILE PHONE
        # =================================================

        if phone_detected:

            if self.phone_start is None:

                self.phone_start = now

            elif now - self.phone_start >= self.PHONE_TIME:

                alerts.append("MOBILE PHONE DETECTED")

        else:

            self.phone_start = None


        # =================================================
        # 4. SEATBELT
        # =================================================

        # If seatbelt is detected, remember the time
        if seatbelt_detected:

            self.last_seatbelt_detected_time = now
            self.seatbelt_missing_start = None

        else:

            # Only start considering it missing after
            # the grace period has passed
            if (
                self.last_seatbelt_detected_time is not None
                and now - self.last_seatbelt_detected_time
                <= self.SEATBELT_GRACE_TIME
            ):

                # Ignore temporary missed frames
                self.seatbelt_missing_start = None

            else:

                if self.seatbelt_missing_start is None:

                    self.seatbelt_missing_start = now

                elif (
                    now - self.seatbelt_missing_start
                    >= self.SEATBELT_TIME
                ):

                    alerts.append("SEAT BELT NOT DETECTED")


        # =================================================
        # 5. YAWNING
        # =================================================

        if yawning:

            if self.yawning_start is None:

                self.yawning_start = now

            elif now - self.yawning_start >= self.YAWNING_TIME:

                alerts.append("YAWNING DETECTED")

        else:

            self.yawning_start = None


        # =================================================
        # REMOVE DUPLICATES
        # =================================================

        alerts = list(dict.fromkeys(alerts))


        # =================================================
        # SYSTEM STATUS
        # =================================================

        if len(alerts) == 0:

            self.status = "SAFE"

        elif (
            "DROWSINESS DETECTED" in alerts
            or "DISTRACTION DETECTED" in alerts
            or "MOBILE PHONE DETECTED" in alerts
        ):

            self.status = "DANGER"

        else:

            self.status = "WARNING"


        self.current_alerts = alerts

        return alerts


    # =================================================
    # GET STATUS
    # =================================================

    def get_status(self):

        return self.status
