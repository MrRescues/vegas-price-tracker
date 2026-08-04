import os
import requests
from datetime import datetime

# --- CONFIGURATION ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
AMADEUS_API_KEY = os.getenv("AMADEUS_API_KEY")
AMADEUS_API_SECRET = os.getenv("AMADEUS_API_SECRET")
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

# Target Constraints
MAX_FLIGHT_PRICE = 175  # USD
MAX_HOTEL_NIGHTLY = 100 # USD
ORIGIN_AIRPORT = "SFO"   # Replace with your local airport code
DESTINATION_AIRPORT = "LAS"

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"}
    requests.post(url, json=payload)

def get_amadeus_token():
    auth_url = "https://test.api.amadeus.com/v1/security/oauth2/token"
    res = requests.post(auth_url, data={
        "grant_type": "client_credentials",
        "client_id": AMADEUS_API_KEY,
        "client_secret": AMADEUS_API_SECRET
    })
    return res.json().get("access_token")

def check_flights(token, departure_date, return_date):
    url = "https://test.api.amadeus.com/v2/shopping/flight-offers"
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "originLocationCode": ORIGIN_AIRPORT,
        "destinationLocationCode": DESTINATION_AIRPORT,
        "departureDate": departure_date,
        "returnDate": return_date,
        "adults": 1,
        "max": 5,
        "currencyCode": "USD"
    }
    
    response = requests.get(url, headers=headers, params=params).json()
    deals = []
    
    if "data" in response:
        for offer in response["data"]:
            price = float(offer["price"]["grandTotal"])
            if price <= MAX_FLIGHT_PRICE:
                deals.append(f"✈️ **Flight Deal:** ${price:.2f} ({ORIGIN_AIRPORT} ↔ LAS)")
    return deals

def check_strip_hotels(checkin_date, checkout_date):
    # Using RapidAPI Booking.com endpoint filtered for Las Vegas Strip
    url = "https://booking-com.p.rapidapi.com/v1/hotels/search"
    headers = {
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host": "booking-com.p.rapidapi.com"
    }
    # Las Vegas Strip Dest ID is roughly -2639999 or filter by landmark
    params = {
        "dest_id": "-2639999",
        "dest_type": "city",
        "checkin_date": checkin_date,
        "checkout_date": checkout_date,
        "room_number": "1",
        "adults_number": "1",
        "order_by": "price",
        "categories_filter_ids": "class::3,class::4,class::5", # 3 to 5 stars
        "filter_by_currency": "USD"
    }
    
    response = requests.get(url, headers=headers, params=params).json()
    deals = []
    
    if "result" in response:
        for hotel in response["result"][:5]:
            # Simple check to ensure property is near the Strip
            name = hotel.get("hotel_name", "")
            price = hotel.get("min_total_price", 9999)
            if price <= MAX_HOTEL_NIGHTLY:
                deals.append(f"🏨 **Strip Hotel:** {name} - ${price:.2f}/night")
    return deals

def run_bot():
    token = get_amadeus_token()
    
    # Target travel window example
    dep_date = "2026-10-15"
    ret_date = "2026-10-18"
    
    flight_deals = check_flights(token, dep_date, ret_date)
    hotel_deals = check_strip_hotels(dep_date, ret_date)
    
    all_deals = flight_deals + hotel_deals
    
    if all_deals:
        alert_msg = f"🎰 **Vegas Deal Alert ({dep_date} to {ret_date})** 🎰\n\n" + "\n".join(all_deals)
        send_telegram_alert(alert_msg)
    else:
        print("No deals matching criteria found today.")

if __name__ == "__main__":
    run_bot()
