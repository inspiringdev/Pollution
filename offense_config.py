"""
offense_config.py — the list of self-tracked categories and their point/fine values.

Edit this file to add, remove, or reweight categories. Nothing here is
enforced on anyone but you — you're the one who presses "confirm" when
the semi-auto detector flags something.
"""

OFFENSE_CATEGORIES = {
    "littering": {
        "description": "Dropped trash instead of using a bin",
        "demerit_points": 2,
    },
    "improper_waste_disposal": {
        "description": "Put waste in the wrong bin (e.g. recyclable in general waste)",
        "demerit_points": 1,
    },
    "food_waste": {
        "description": "Threw away edible food unnecessarily",
        "demerit_points": 1,
    },
    "water_waste": {
        "description": "Left water running / wasted water",
        "demerit_points": 1,
    },
    "energy_waste": {
        "description": "Left lights/electronics on unnecessarily",
        "demerit_points": 1,
    },
    "noise": {
        "description": "Unnecessary noise (music, honking, etc.)",
        "demerit_points": 1,
    },
    "other": {
        "description": "Anything else you want to self-track",
        "demerit_points": 1,
    },
}

# Points at which a fine is triggered, and the fine amount (in your currency of choice)
PENALTY_THRESHOLD_POINTS = 10
FINE_AMOUNT = 100

# Object classes (from the YOLO COCO label set) that the semi-auto detector
# will flag as "possible trash in hand / on the ground" for you to confirm.
# This is just a prompt to pay attention — YOU decide whether it's a real violation.
FLAGGED_OBJECT_CLASSES = {
    "bottle",
    "cup",
    "wine glass",
    "fork",
    "knife",
    "spoon",
    "bowl",
    "banana",
    "apple",
    "sandwich",
    "orange",
    "cell phone",
    "book",
}
