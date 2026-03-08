import json

restaurants = [
    {
        "name": "The Grand Bistro",
        "cuisine": "French",
        "location": "Hotel Restaurant - Floor 1",
        "meal_times": ["breakfast", "lunch", "dinner"],
        "available_times": ["07:00", "07:30", "08:00", "12:00", "13:00", "18:00", "19:00", "20:30"],
        "available_tables": 5,
        "price_range": "$$$$",
        "menu_highlights": ["Beef Bourguignon", "Crème Brûlée", "French Onion Soup", "Croissant Breakfast"],
        "nut_free": True,
        "vegetarian_options": True
    },
    {
        "name": "Bella Italia",
        "cuisine": "Italian",
        "location": "Nearby - 10 min walk",
        "meal_times": ["lunch", "dinner"],
        "available_times": ["12:30", "13:30", "18:00", "19:30", "21:00"],
        "available_tables": 8,
        "price_range": "$$$",
        "menu_highlights": ["Margherita Pizza", "Pasta Carbonara", "Tiramisu", "Caprese Salad"],
        "nut_free": True,
        "vegetarian_options": True
    },
    {
        "name": "Sakura Garden",
        "cuisine": "Japanese",
        "location": "Nearby - 5 min walk",
        "meal_times": ["lunch", "dinner"],
        "available_times": ["12:00", "13:00", "18:30", "20:00"],
        "available_tables": 3,
        "price_range": "$$$",
        "menu_highlights": ["Sushi Platter", "Ramen", "Tempura", "Miso Soup"],
        "nut_free": False,
        "vegetarian_options": True
    },
    {
        "name": "Spice Route",
        "cuisine": "Indian",
        "location": "Nearby - 7 min walk",
        "meal_times": ["lunch", "dinner"],
        "available_times": ["12:00", "13:30", "18:30", "20:00", "21:30"],
        "available_tables": 6,
        "price_range": "$$",
        "menu_highlights": ["Butter Chicken", "Dal Makhani", "Garlic Naan", "Vegetable Biryani"],
        "nut_free": False,
        "vegetarian_options": True
    },
    {
        "name": "The Morning Table",
        "cuisine": "American Breakfast",
        "location": "Hotel - Floor 2",
        "meal_times": ["breakfast"],
        "available_times": ["07:00", "07:30", "08:00", "08:30", "09:00", "09:30", "10:00"],
        "available_tables": 10,
        "price_range": "$$",
        "menu_highlights": ["Avocado Toast", "Pancakes", "Fresh Smoothies", "Eggs Benedict"],
        "nut_free": True,
        "vegetarian_options": True
    },
    {
        "name": "The Terrace Grill",
        "cuisine": "Mediterranean",
        "location": "Hotel Rooftop - Floor 8",
        "meal_times": ["lunch", "dinner"],
        "available_times": ["12:00", "13:00", "14:00", "18:00", "19:00", "20:00"],
        "available_tables": 7,
        "price_range": "$$$",
        "menu_highlights": ["Grilled Halloumi", "Hummus Platter", "Falafel Wrap", "Greek Salad"],
        "nut_free": True,
        "vegetarian_options": True
    }
]


def check_restaurant_availability(cuisine: str = None, time: str = None, nut_free: bool = None, vegetarian: bool = None, meal_time: str = None):
    
    # Convert 12-hour to 24-hour format if needed
    if time:
        import re
        time = time.strip().lower()
        match = re.match(r'(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', time)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2)) if match.group(2) else 0
            period = match.group(3)
            if period == 'pm' and hour != 12:
                hour += 12
            elif period == 'am' and hour == 12:
                hour = 0
            time = f"{hour:02d}:{minute:02d}"

    results = list(restaurants)

    if cuisine:
        results = [r for r in results if cuisine.lower() in r["cuisine"].lower()]

    if meal_time:
        results = [r for r in results if meal_time.lower() in r["meal_times"]]

    if nut_free is True:
        results = [r for r in results if r["nut_free"] is True]

    if vegetarian is True:
        results = [r for r in results if r["vegetarian_options"] is True]

    # Fuzzy time match — within 60 minutes of requested time
    if time:
        def time_to_minutes(t):
            h, m = map(int, t.split(':'))
            return h * 60 + m

        requested_minutes = time_to_minutes(time)
        filtered = []
        for r in results:
            nearby_slots = [
                slot for slot in r["available_times"]
                if abs(time_to_minutes(slot) - requested_minutes) <= 60
            ]
            if nearby_slots:
                r_copy = dict(r)
                r_copy["available_times"] = nearby_slots
                filtered.append(r_copy)
        results = filtered

    if not results:
        return json.dumps({"available": False, "message": "No restaurants found matching your criteria."})

    return json.dumps({"available": True, "restaurants": results})


# Tool definition for Claude API
restaurant_tool = {
    "name": "check_restaurant_availability",
    "description": "Check available restaurants based on cuisine type, time, dietary restrictions, or meal time. Use this when the guest asks about restaurants or wants to book a table. Only suggest restaurants that are actually returned by this tool.",
    "input_schema": {
        "type": "object",
        "properties": {
            "cuisine": {
                "type": "string",
                "description": "Type of cuisine the guest prefers e.g. Italian, Japanese"
            },
            "time": {
                "type": "string",
                "description": "Preferred dining time in HH:MM format e.g. 19:00"
            },
            "meal_time": {
                "type": "string",
                "description": "Type of meal: breakfast, lunch, or dinner"
            },
            "nut_free": {
                "type": "boolean",
                "description": "Whether the restaurant must be nut free"
            },
            "vegetarian": {
                "type": "boolean",
                "description": "Whether the restaurant must have vegetarian options"
            }
        },
        "required": []
    }
}