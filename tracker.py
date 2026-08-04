import os
import requests
from datetime import datetime

# ==========================================
# 1. CONFIGURATION & ENVIRONMENT VARIABLES
# ==========================================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

# Customize your target criteria here
MAX_FLIGHT_PRICE = 200    # Maximum flight price in USD
MAX_HOTEL_NIGHTLY = 100   # Maximum hotel price in USD per stay/night
ORIGIN_AIRPORT = "LAX"     # Replace with your local airport code (e.g. JFK, ORD, SFO)
DESTINATION_AIRPORT = "LAS"

# Example travel dates (YYYY-MM-DD)
DEP_DATE = "2026-10-15"
RET_DATE = "2026-10-18"


# ==========================================
# 2. TELEGRAM NOTIFIER FUNCTION
# ==========================================
def send_telegram_alert(message):
    """Sends a formatted message to your personal Telegram chat."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        print("Telegram alert sent successfully!")
    except Exception as e:
        print(f"Error sending Telegram message: {e}")


# ==========================================
# 3. SERPAPI (GOOGLE FLIGHTS) SEARCH
# ==========================================
def check_flights_serpapi(departure_date, return_date):
    """Fetches flight deals using SerpAPI Google Flights engine."""
    url = "https://serpapi.com/search.json"
    params = {
        "engine": "google_flights",
        "departure_id": ORIGIN_AIRPORT,
        "arrival_id": DESTINATION_AIRPORT,
        "outbound_date": departure_date,
        "return_date": return_date,
        "currency": "USD",
        "hl": "en",
        "api_key": SERPAPI_KEY
    }
    
    deals = []
    try:
        res = requests.get(url, params=params).json()
        
        # Combine best flights and other available flight options
        flights_list = res.get("best_flights", []) + res.get("other_flights", [])
        
        for flight_option in flights_list:
            price = flight_option.get("price")
            if price and price <= MAX_FLIGHT_PRICE:
                # Get the airline name of the first leg
                airline = flight_option["flights"][0].get("airline", "Airline")
                deals.append(f"✈️ **Flight Deal:** ${price} via {airline} ({ORIGIN_AIRPORT} ↔ LAS)")
                
    except Exception as e:
        print(f"Error fetching flight data via SerpAPI: {e}")
        
    return deals


# ==========================================
# 4. RAPIDAPI (BOOKING.COM STRIP HOTELS) SEARCH
# ==========================================
def check_strip_hotels(checkin_date, checkout_date):
    """Fetches 3-to-5 star hotel deals on the Las Vegas Strip via RapidAPI."""
    url = "https://booking-com.p.rapidapi.com/v1/hotels/search"
    headers = {
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host": "booking-com.p.rapidapi.com"
    }
    
    # Dest ID -2639999 corresponds to Las Vegas
    params = {
        "dest_id": "-2639999",
        "dest_type": "city",
        "checkin_date": checkin_date,
        "checkout_date": checkout_date,
        "room_number": "1",
        "adults_number": "1",
        "order_by": "price",
        "categories_filter_ids": "class::3,class::4,class::5", # 3, 4, or 5-star hotels
        "filter_by_currency": "USD"
    }
    
    deals = []
    try:
        res = requests.get(url, headers=headers, params=params).json()
        
        if "result" in res:
            for hotel in res["result"][:8]: # Check top 8 cheapest results
                name = hotel.get("hotel_name", "Unknown Hotel")
                price = hotel.get("min_total_price", 9999)
                
                if price <= MAX_HOTEL_NIGHTLY:
                    deals.append(f"🏨 **Strip Hotel:** {name} — ${price:.2f} total")
                    
    except Exception as e:
        print(f"Error fetching hotel data via RapidAPI: {e}")
        
    return deals


# ==========================================
# 5. MAIN BOT EXECUTION
# ==========================================
def main():
    print(f"Checking deals for {DEP_DATE} to {RET_DATE}...")
    
    flight_deals = check_flights_serpapi(DEP_DATE, RET_DATE)
    hotel_deals = check_strip_hotels(DEP_DATE, RET_DATE)
    
    all_deals = flight_deals + hotel_deals
    
    if all_deals:
        alert_msg = (
            f"🎰 **Vegas Deal Alert ({DEP_DATE} to {RET_DATE})** 🎰\n\n"
            + "\n".join(all_deals)
        )
        send_telegram_alert(alert_msg)
    else:
        print("No deals found below threshold prices today.")

if __name__ == "__main__":
    main()
