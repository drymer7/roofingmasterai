import os
import csv
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for

try:
    from twilio.rest import Client
except ImportError:
    Client = None  # Twilio is optional; the app will skip SMS if missing

app = Flask(__name__)

# Path to the CSV file where leads are stored
LEADS_FILE = os.path.join(os.path.dirname(__file__), "leads.csv")


def load_twilio_client():
    """Initialise the Twilio client if credentials are available."""
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    if Client and account_sid and auth_token:
        return Client(account_sid, auth_token)
    return None


def save_lead(data: dict) -> None:
    """Append a new lead entry to the CSV file."""
    exists = os.path.exists(LEADS_FILE)
    with open(LEADS_FILE, mode="a", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=[
                "timestamp",
                "name",
                "phone",
                "email",
                "address",
                "message",
                "photo_filename",
            ],
        )
        if not exists:
            writer.writeheader()
        writer.writerow(data)


def send_sms(to_number: str, message_body: str) -> None:
    """Send an SMS message using Twilio.  If Twilio credentials are missing, skip."""
    client = load_twilio_client()
    from_number = os.getenv("TWILIO_PHONE_NUMBER")
    if client and from_number and to_number:
        try:
            client.messages.create(
                body=message_body,
                from_=from_number,
                to=to_number,
            )
            print(f"Sent SMS to {to_number}")
        except Exception as ex:
            print(f"Failed to send SMS: {ex}")
    else:
        print("Twilio not configured — skipping SMS")


@app.route("/")
def index():
    """Render the landing page."""
    return render_template("index.html")


@app.route("/lead", methods=["POST"])
def lead():
    """Handle lead form submission."""
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()
    address = request.form.get("address", "").strip()
    message = request.form.get("message", "").strip()

    # Save uploaded photo if provided
    photo = request.files.get("photo")
    photo_filename = ""
    if photo and photo.filename:
        uploads_dir = os.path.join(app.root_path, "uploads")
        os.makedirs(uploads_dir, exist_ok=True)
        photo_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{photo.filename}"
        photo_path = os.path.join(uploads_dir, photo_filename)
        photo.save(photo_path)

    lead_data = {
        "timestamp": datetime.now().isoformat(),
        "name": name,
        "phone": phone,
        "email": email,
        "address": address,
        "message": message,
        "photo_filename": photo_filename,
    }

    save_lead(lead_data)

    # Send SMS to the lead thanking them and providing next steps
    # Change the message body below to suit your business
    customer_message = (
        f"Hello {name or 'there'}, thanks for reaching out about your tree service needs. "
        "We have received your information and will contact you soon to schedule an inspection. "
        "If you have any urgent questions please call us at the number on our website."
    )
    if phone:
        send_sms(phone, customer_message)

    # Optionally notify the owner about the new lead
    owner_number = os.getenv("OWNER_PHONE_NUMBER")
    if owner_number:
        owner_message = (
            f"New tree service lead: {name}, phone: {phone}, address: {address}."
        )
        send_sms(owner_number, owner_message)

    return redirect(url_for("thanks"))


@app.route("/thanks")
def thanks():
    """Display a thank you message after form submission."""
    return "<h2>Thank you for your submission!</h2><p>We will contact you shortly.</p>"


if __name__ == "__main__":
    # Create leads file if it does not exist
    if not os.path.exists(LEADS_FILE):
        with open(LEADS_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "timestamp",
                    "name",
                    "phone",
                    "email",
                    "address",
                    "message",
                    "photo_filename",
                ],
            )
            writer.writeheader()
    # Start the Flask development server
    app.run(debug=True)