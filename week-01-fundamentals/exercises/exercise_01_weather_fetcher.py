"""
Exercise 1: Weather Fetcher
=============================
Difficulty: Beginner | Time: 1.5 hours

Task:
Create a function that takes a city name, calls the wttr.in API,
and returns a dictionary with temperature and conditions.
Handle errors gracefully.

Instructions:
1. Complete the fetch_weather() function below
2. Handle edge cases: empty city, API timeout, invalid city
3. Test with at least 3 different cities
4. Bonus: Add wind speed and humidity to the output

Run: python exercise_01_weather_fetcher.py
"""

import requests


def fetch_weather(city: str) -> dict:
    """Fetch weather data for a given city.

    Args:
        city: Name of the city

    Returns:
        Dictionary with keys: city, temperature_c, conditions, wind_speed_kmh, humidity

    Raises:
        ValueError: If city is empty or API call fails
    """
    if not city or not city.strip():
        raise ValueError("City name cannot be empty")

    try:
        # Requesting format=j1 for JSON response
        url = f"https://wttr.in/{city}?format=j1"
        response = requests.get(url, timeout=10)
        
        if response.status_code != 200:
            raise ValueError(f"Failed to fetch weather for {city}. HTTP Status: {response.status_code}")

        data = response.json()
        
        # wttr.in JSON format parsing
        current_condition = data['current_condition'][0]
        
        result = {
            "city": city,
            "temperature_c": current_condition['temp_C'],
            "conditions": current_condition['weatherDesc'][0]['value'],
            "wind_speed_kmh": current_condition['windspeedKmph'],
            "humidity": current_condition['humidity']
        }
        
        return result

    except requests.exceptions.RequestException as e:
        raise ValueError(f"Network error while fetching weather: {e}")
    except (KeyError, IndexError) as e:
        raise ValueError(f"Unexpected response format from weather API: {e}")


# === Test your implementation ===
if __name__ == "__main__":
    # Test 1: Valid city
    print("Test 1: London")
    try:
        result = fetch_weather("London")
        print(f"Result: {result}")
    except Exception as e:
        print(f"Error: {e}")

    # Test 2: Another valid city
    print("\nTest 2: Tokyo")
    try:
        result = fetch_weather("Tokyo")
        print(f"Result: {result}")
    except Exception as e:
        print(f"Error: {e}")

    # Test 3: Error handling - empty city
    print("\nTest 3: Empty city (should raise ValueError)")
    try:
        result = fetch_weather("")
    except ValueError as e:
        print(f"Caught expected error: {e}")

    # Test 4: Invalid city
    print("\nTest 4: Non-existent city")
    try:
        # wttr.in usually returns weather for nearest location if city not found, 
        # but very random strings might cause 404 or different behavior.
        result = fetch_weather("this_city_does_not_exist_123456789")
        print(f"Result: {result}")
    except Exception as e:
        print(f"Error: {e}")
