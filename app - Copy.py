
import streamlit as st
import sqlite3
import pandas as pd
import subprocess
import sys
import hashlib
import re
from datetime import datetime


# =========================================================
# PAGE SETTINGS
# =========================================================

st.set_page_config(
    page_title="StayAwake | Driver Monitoring",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>
.main {
    background-color: #f6f8fb;
}

.block-container {
    padding-top: 1rem;
    padding-bottom: 2rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.login-title {
    text-align: center;
    font-size: 38px;
    font-weight: 800;
    color: #111827;
}

.login-subtitle {
    text-align: center;
    color: #6b7280;
    font-size: 16px;
    margin-bottom: 25px;
}

.login-logo {
    text-align: center;
    font-size: 55px;
    margin-bottom: 5px;
}

.hero {
    background: linear-gradient(135deg, #111827, #1f2937);
    padding: 35px;
    border-radius: 18px;
    margin-bottom: 25px;
    color: white;
}

.hero h1 {
    font-size: 42px;
    margin-bottom: 5px;
}

.hero p {
    font-size: 18px;
    color: #d1d5db;
}

.section-title {
    font-size: 25px;
    font-weight: 700;
    margin-top: 20px;
    margin-bottom: 10px;
}

.feature-card {
    background-color: white;
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #e5e7eb;
    margin-bottom: 15px;
}

.status-safe {
    background-color: #dcfce7;
    padding: 20px;
    border-radius: 15px;
    text-align: center;
    font-size: 25px;
    font-weight: bold;
}

.status-warning {
    background-color: #fef3c7;
    padding: 20px;
    border-radius: 15px;
    text-align: center;
    font-size: 25px;
    font-weight: bold;
}

.status-danger {
    background-color: #fee2e2;
    padding: 20px;
    border-radius: 15px;
    text-align: center;
    font-size: 25px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# SESSION STATE
# =========================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "auth_page" not in st.session_state:
    st.session_state.auth_page = "Login"

if "account_created_message" not in st.session_state:
    st.session_state.account_created_message = False

if "login_success_message" not in st.session_state:
    st.session_state.login_success_message = False


# =========================================================
# USER AUTHENTICATION DATABASE
# =========================================================

def create_users_table():
    conn = sqlite3.connect("stayawake_users.db")

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


create_users_table()


# =========================================================
# PASSWORD HASHING
# =========================================================

def hash_password(password):
    return hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()


# =========================================================
# EMAIL VALIDATION
# =========================================================

def valid_email(email):
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(pattern, email) is not None


# =========================================================
# SIGNUP FUNCTION
# =========================================================

def register_user(full_name, username, email, password):
    conn = sqlite3.connect("stayawake_users.db")

    try:
        conn.execute("""
            INSERT INTO users
            (full_name, username, email, password)
            VALUES (?, ?, ?, ?)
        """, (
            full_name,
            username,
            email,
            hash_password(password)
        ))

        conn.commit()
        return True, "Account created successfully!"

    except sqlite3.IntegrityError:
        return False, "Username or email already exists."

    finally:
        conn.close()


# =========================================================
# LOGIN FUNCTION
# =========================================================

def login_user(username, password):
    conn = sqlite3.connect("stayawake_users.db")

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, full_name, username, email
            FROM users
            WHERE username = ?
            AND password = ?
        """, (
            username,
            hash_password(password)
        ))

        return cursor.fetchone()

    finally:
        conn.close()


# =========================================================
# LOGIN / SIGNUP PAGE
# =========================================================

if not st.session_state.logged_in:

    st.markdown(
        '<div class="login-logo">🚗</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="login-title">STAYAWAKE</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="login-subtitle">'
        'AI-Based Driver Monitoring System'
        '</div>',
        unsafe_allow_html=True
    )

    # -----------------------------------------------------
    # LOGIN PAGE
    # -----------------------------------------------------

    if st.session_state.auth_page == "Login":

        if st.session_state.account_created_message:
            st.success("Account created successfully!")
            st.info("You can now login with your account.")

            st.session_state.account_created_message = False

        st.subheader("🔐 Login")

        username = st.text_input(
            "Username",
            placeholder="Enter your username",
            key="login_username"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
            key="login_password"
        )

        if st.button("🔓 Login", use_container_width=True):

            if not username.strip() or not password:
                st.error("Please enter username and password.")

            else:
                user = login_user(username.strip(), password)

                if user:
                    st.session_state.logged_in = True
                    st.session_state.user_id = user[0]
                    st.session_state.full_name = user[1]
                    st.session_state.username = user[2]
                    st.session_state.email = user[3]

                    st.session_state.login_success_message = True
                    st.rerun()

                else:
                    st.error("Invalid username or password.")

        st.write("")
        st.info("Don't have an account?")

        if st.button(
            "📝 Create New Account",
            use_container_width=True
        ):
            st.session_state.auth_page = "Sign Up"
            st.rerun()

    # -----------------------------------------------------
    # SIGNUP PAGE
    # -----------------------------------------------------

    else:

        st.subheader("📝 Create Account")

        full_name = st.text_input(
            "Full Name",
            placeholder="Enter your full name",
            key="signup_full_name"
        )

        username = st.text_input(
            "Username",
            placeholder="Choose a username",
            key="signup_username"
        )

        email = st.text_input(
            "Email",
            placeholder="Enter your email",
            key="signup_email"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Create a password",
            key="signup_password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Re-enter your password",
            key="signup_confirm_password"
        )

        if st.button(
            "🚀 Create Account",
            use_container_width=True
        ):

            if not all([
                full_name.strip(),
                username.strip(),
                email.strip(),
                password,
                confirm_password
            ]):
                st.error("Please fill in all fields.")

            elif not valid_email(email.strip()):
                st.error("Please enter a valid email address.")

            elif len(password) < 6:
                st.error("Password must contain at least 6 characters.")

            elif password != confirm_password:
                st.error("Passwords do not match.")

            else:
                success, message = register_user(
                    full_name.strip(),
                    username.strip(),
                    email.strip(),
                    password
                )

                if success:
                    st.session_state.account_created_message = True
                    st.session_state.auth_page = "Login"
                    st.rerun()

                else:
                    st.error(message)

        st.write("")

        if st.button(
            "⬅ Back to Login",
            use_container_width=True
        ):
            st.session_state.auth_page = "Login"
            st.rerun()

    st.stop()


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🚗 STAYAWAKE")
st.sidebar.caption("AI-Based Driver Monitoring System")
st.sidebar.divider()

st.sidebar.markdown(
    f"👤 **Welcome, {st.session_state.full_name}**"
)

st.sidebar.caption(
    f"@{st.session_state.username}"
)


# =========================================================
# LOGOUT
# =========================================================

if st.sidebar.button("🚪 Logout", use_container_width=True):

    for key in [
        "logged_in",
        "user_id",
        "full_name",
        "username",
        "email"
    ]:
        st.session_state.pop(key, None)

    st.session_state.logged_in = False
    st.session_state.auth_page = "Login"
    st.session_state.account_created_message = False
    st.session_state.login_success_message = False

    st.rerun()

st.sidebar.divider()


# =========================================================
# ALERT DATABASE FUNCTIONS
# =========================================================

def get_alerts():
    conn = None

    try:
        conn = sqlite3.connect("driver_safety.db")

        df = pd.read_sql_query("""
            SELECT *
            FROM alerts
            ORDER BY id DESC
        """, conn)

        return df

    except (sqlite3.Error, pd.errors.DatabaseError):
        return pd.DataFrame()

    finally:
        if conn is not None:
            conn.close()


def clear_alerts():
    conn = None

    try:
        conn = sqlite3.connect("driver_safety.db")
        conn.execute("DELETE FROM alerts")
        conn.commit()
        return True

    except sqlite3.Error:
        return False

    finally:
        if conn is not None:
            conn.close()


# =========================================================
# SAFETY STATUS
# =========================================================

def get_safety_status(alerts_df):

    if alerts_df.empty or "event_type" not in alerts_df.columns:
        return "SAFE"

    latest_alert = str(
        alerts_df.iloc[0]["event_type"]
    ).upper()

    danger_alerts = [
        "DROWSINESS DETECTED",
        "DISTRACTION DETECTED",
        "MOBILE PHONE DETECTED",
        "YAWNING DETECTED"
    ]

    warning_alerts = [
        "SEAT BELT NOT DETECTED"
    ]

    if latest_alert in danger_alerts:
        return "DANGER"

    if latest_alert in warning_alerts:
        return "WARNING"

    return "SAFE"


# =========================================================
# CSV DATE FORMATTING
# =========================================================

def format_date_for_excel(series):
    """
    Format common date strings and Unix timestamp values
    for CSV export. Keep unrecognized values unchanged.
    """

    original = series.copy()
    result = pd.Series(
        original.astype(str).to_numpy(),
        index=original.index,
        dtype="object"
    )

    # Handle Unix timestamps stored as numbers.
    numeric_values = pd.to_numeric(original, errors="coerce")
    numeric_mask = numeric_values.notna()

    if numeric_mask.any():
        numbers = numeric_values[numeric_mask]

        # Determine seconds vs milliseconds by magnitude.
        milliseconds_mask = numbers.abs() >= 100_000_000_000

        if milliseconds_mask.any():
            idx = numbers.index[milliseconds_mask]
            parsed_ms = pd.to_datetime(
                numbers.loc[idx],
                unit="ms",
                errors="coerce"
            )
            valid = parsed_ms.notna()
            result.loc[parsed_ms.index[valid]] = (
                parsed_ms.loc[valid].dt.strftime("%d-%m-%Y")
            )

        seconds_mask = ~milliseconds_mask

        if seconds_mask.any():
            idx = numbers.index[seconds_mask]
            parsed_sec = pd.to_datetime(
                numbers.loc[idx],
                unit="s",
                errors="coerce"
            )
            valid = parsed_sec.notna()
            result.loc[parsed_sec.index[valid]] = (
                parsed_sec.loc[valid].dt.strftime("%d-%m-%Y")
            )

    # Parse ordinary date strings for remaining values.
    for idx in original.index:
        if numeric_mask.loc[idx]:
            continue

        value = original.loc[idx]

        if pd.isna(value) or str(value).strip() == "":
            result.loc[idx] = ""
            continue

        parsed = pd.to_datetime(
            str(value),
            errors="coerce",
            dayfirst=True
        )

        if not pd.isna(parsed):
            result.loc[idx] = parsed.strftime("%d-%m-%Y")

    return result


def format_timestamp_for_excel(series):
    """Format timestamp strings and Unix timestamps."""

    original = series.copy()
    result = pd.Series(
        original.astype(str).to_numpy(),
        index=original.index,
        dtype="object"
    )

    numeric_values = pd.to_numeric(original, errors="coerce")
    numeric_mask = numeric_values.notna()

    if numeric_mask.any():
        numbers = numeric_values[numeric_mask]
        milliseconds_mask = numbers.abs() >= 100_000_000_000

        if milliseconds_mask.any():
            idx = numbers.index[milliseconds_mask]
            parsed = pd.to_datetime(
                numbers.loc[idx],
                unit="ms",
                errors="coerce"
            )
            valid = parsed.notna()
            result.loc[parsed.index[valid]] = (
                parsed.loc[valid].dt.strftime("%d-%m-%Y %H:%M:%S")
            )

        seconds_mask = ~milliseconds_mask

        if seconds_mask.any():
            idx = numbers.index[seconds_mask]
            parsed = pd.to_datetime(
                numbers.loc[idx],
                unit="s",
                errors="coerce"
            )
            valid = parsed.notna()
            result.loc[parsed.index[valid]] = (
                parsed.loc[valid].dt.strftime("%d-%m-%Y %H:%M:%S")
            )

    for idx in original.index:
        if numeric_mask.loc[idx]:
            continue

        value = original.loc[idx]

        if pd.isna(value) or str(value).strip() == "":
            result.loc[idx] = ""
            continue

        parsed = pd.to_datetime(
            str(value),
            errors="coerce",
            dayfirst=True
        )

        if not pd.isna(parsed):
            result.loc[idx] = parsed.strftime("%d-%m-%Y %H:%M:%S")

    return result


def prepare_alert_csv(alerts_dataframe):
    export_df = alerts_dataframe.copy()

    for column in export_df.columns:
        column_lower = str(column).strip().lower()

        if column_lower == "date" or column_lower.endswith("_date"):
            export_df[column] = format_date_for_excel(
                export_df[column]
            )

        elif (
            "timestamp" in column_lower
            or column_lower in ["datetime", "date_time", "created_at"]
        ):
            export_df[column] = format_timestamp_for_excel(
                export_df[column]
            )

    return export_df.to_csv(index=False).encode("utf-8-sig")


# =========================================================
# NAVIGATION
# =========================================================

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "🏠 Dashboard",
        "📊 Alert History",
        "ℹ️ About"
    ]
)

st.sidebar.divider()
st.sidebar.caption("© 2026 StayAwake")


# =========================================================
# DASHBOARD
# =========================================================

if page == "🏠 Dashboard":

    if st.session_state.get("login_success_message", False):
        st.success(
            f"✅ Login Successful! Welcome to StayAwake, "
            f"{st.session_state.full_name}!"
        )
        st.session_state.login_success_message = False

    st.markdown("""
    <div class="hero">
        <h1>🚗 STAYAWAKE</h1>
        <p>
        AI-Based Driver Monitoring System for detecting
        unsafe driving behaviour in real time.
        </p>
    </div>
    """, unsafe_allow_html=True)

    alerts_df = get_alerts()
    safety_status = get_safety_status(alerts_df)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("🎥 Monitoring")

        if st.button("▶ Start Monitoring", use_container_width=True):
            try:
                subprocess.Popen([
                    sys.executable,
                    "actualprogram.py"
                ])

                st.success("Monitoring system started!")

            except Exception as e:
                st.error(f"Could not start monitoring: {e}")

    with col2:
        st.subheader("🚦 Current Status")

        if safety_status == "SAFE":
            st.markdown(
                '<div class="status-safe">🟢 SAFE</div>',
                unsafe_allow_html=True
            )

        elif safety_status == "WARNING":
            st.markdown(
                '<div class="status-warning">🟡 WARNING</div>',
                unsafe_allow_html=True
            )

        else:
            st.markdown(
                '<div class="status-danger">🔴 DANGER</div>',
                unsafe_allow_html=True
            )

    with col3:
        st.subheader("📊 Recorded Alerts")
        st.metric("Total Events", len(alerts_df))

    st.divider()

    st.markdown(
        '<div class="section-title">'
        '🚦 Current Driver Information'
        '</div>',
        unsafe_allow_html=True
    )

    info_col1, info_col2 = st.columns(2)

    with info_col1:
        st.metric("Safety Status", safety_status)

    with info_col2:
        if (
            not alerts_df.empty
            and "event_type" in alerts_df.columns
        ):
            latest_event = alerts_df.iloc[0]["event_type"]
        else:
            latest_event = "NO ALERTS"

        st.metric("Latest Event", latest_event)

    st.divider()

    st.markdown(
        '<div class="section-title">'
        '📊 Alert Statistics'
        '</div>',
        unsafe_allow_html=True
    )

    if (
        not alerts_df.empty
        and "event_type" in alerts_df.columns
    ):
        chart_col, recent_col = st.columns(2)

        with chart_col:
            st.write("#### Alerts by Type")
            alert_counts = alerts_df["event_type"].value_counts()
            st.bar_chart(alert_counts)

        with recent_col:
            st.write("#### Recent Alerts")
            st.dataframe(
                alerts_df.head(5),
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info("No alert data available yet.")

    st.divider()

    st.markdown(
        '<div class="section-title">'
        '🛡️ System Features'
        '</div>',
        unsafe_allow_html=True
    )

    feature_col1, feature_col2, feature_col3 = st.columns(3)

    with feature_col1:
        st.markdown("""
        <div class="feature-card">
            <h3>👁️ Drowsiness Detection</h3>
            <p>Monitors driver eye behaviour using Eye Aspect Ratio.</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="feature-card">
            <h3>😮 Yawning Detection</h3>
            <p>Detects prolonged yawning using facial landmarks.</p>
        </div>
        """, unsafe_allow_html=True)

    with feature_col2:
        st.markdown("""
        <div class="feature-card">
            <h3>🧭 Head Pose Detection</h3>
            <p>Detects possible distraction when the driver looks away.</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="feature-card">
            <h3>📱 Phone Detection</h3>
            <p>Uses YOLO to identify mobile phones.</p>
        </div>
        """, unsafe_allow_html=True)

    with feature_col3:
        st.markdown("""
        <div class="feature-card">
            <h3>🔒 Seatbelt Detection</h3>
            <p>Uses a trained YOLO model to monitor seat-belt detection.</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="feature-card">
            <h3>🗄️ Alert Database</h3>
            <p>Stores detected safety events for review.</p>
        </div>
        """, unsafe_allow_html=True)


# =========================================================
# ALERT HISTORY
# =========================================================

elif page == "📊 Alert History":

    st.title("📊 Alert History")

    st.caption(
        "View, filter and download recorded driver safety events."
    )

    st.divider()

    alerts_df = get_alerts()

    if not alerts_df.empty:

        filtered_df = alerts_df.copy()

        filter_col1, filter_col2 = st.columns(2)

        with filter_col1:
            if "event_type" in alerts_df.columns:
                event_types = (
                    ["All"]
                    + sorted(
                        alerts_df["event_type"]
                        .dropna()
                        .astype(str)
                        .unique()
                        .tolist()
                    )
                )

                selected_event = st.selectbox(
                    "🔍 Filter by Alert Type",
                    event_types
                )
            else:
                selected_event = "All"

        if (
            selected_event != "All"
            and "event_type" in filtered_df.columns
        ):
            filtered_df = filtered_df[
                filtered_df["event_type"].astype(str)
                == selected_event
            ]

        with filter_col2:
            if "date" in alerts_df.columns:
                date_options = (
                    ["All"]
                    + sorted(
                        alerts_df["date"]
                        .dropna()
                        .astype(str)
                        .unique()
                        .tolist(),
                        reverse=True
                    )
                )

                selected_date = st.selectbox(
                    "📅 Filter by Date",
                    date_options
                )
            else:
                selected_date = "All"

        if (
            selected_date != "All"
            and "date" in filtered_df.columns
        ):
            filtered_df = filtered_df[
                filtered_df["date"].astype(str)
                == selected_date
            ]

        st.divider()

        st.metric(
            "Total Alerts Shown",
            len(filtered_df)
        )

        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True
        )

        # NEW: Excel-friendly CSV export
        csv_data = prepare_alert_csv(filtered_df)

        st.download_button(
            label="📥 Download Alert History as CSV",
            data=csv_data,
            file_name="stayawake_alert_history.csv",
            mime="text/csv",
            use_container_width=True
        )

        st.divider()

        st.subheader("🗑️ Clear Alert History")

        st.warning(
            "This action permanently deletes all alert records."
        )

        confirm_delete = st.checkbox(
            "I understand that all alert records will be deleted."
        )

        if st.button(
            "🗑 Clear All Alerts",
            use_container_width=True,
            disabled=not confirm_delete
        ):
            if clear_alerts():
                st.success("All alert history has been cleared.")
                st.rerun()
            else:
                st.error("Could not clear alert history.")

    else:
        st.info("No alerts recorded yet.")


# =========================================================
# ABOUT PAGE
# =========================================================

elif page == "ℹ️ About":

    st.title("ℹ️ About STAYAWAKE")

    st.markdown("""
    ### AI-Based Driver Monitoring System

    **STAYAWAKE** is designed to monitor driver behaviour
    and identify potentially unsafe driving situations using
    Artificial Intelligence and Computer Vision.
    """)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("💻 Technologies Used")

        st.write("""
        - Python
        - OpenCV
        - MediaPipe Face Mesh
        - YOLO
        - SQLite Database
        - Streamlit
        """)

    with col2:
        st.subheader("🛡️ Main Features")

        st.write("""
        - Drowsiness Detection
        - Yawning Detection
        - Head Pose Detection
        - Mobile Phone Detection
        - Seatbelt Detection
        - Real-Time Alerts
        - Alert Database
        - Alert Statistics
        - CSV Report Download
        - User Authentication
        """)

    st.divider()

    st.success(
        "🚗 STAYAWAKE — Making driving safer using Artificial Intelligence."
    )
