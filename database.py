import sqlite3
from datetime import datetime


# Connect to database
conn = sqlite3.connect("driver_safety.db")

# Create cursor
cursor = conn.cursor()


# Create alerts table
cursor.execute("""
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    date TEXT NOT NULL,
    time TEXT NOT NULL
)
""")


# Save changes
conn.commit()


def save_alert(event_type):
    """Save detected alert into the database"""

    now = datetime.now()

    date = now.strftime("%Y-%m-%d")
    time = now.strftime("%H:%M:%S")

    cursor.execute(
        "INSERT INTO alerts (event_type, date, time) VALUES (?, ?, ?)",
        (event_type, date, time)
    )

    conn.commit()

    print(f"Saved to database: {event_type}")


def view_alerts():
    """Display all saved alerts"""

    cursor.execute("SELECT * FROM alerts")

    records = cursor.fetchall()

    for record in records:
        print(record)


# Test the database
if __name__ == "__main__":


    print("\nSaved Alerts:")
    view_alerts()

    conn.close()
