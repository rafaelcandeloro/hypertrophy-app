"""
Seeds two default programs: Push/Pull/Legs (PPL) and Upper/Lower.
Safe to run multiple times — skips if programs already exist.
"""

from db import get_db, init_db

PPL = {
    "name": "Push / Pull / Legs",
    "description": "6-day hypertrophy split. High frequency, high volume. Each muscle hit 2x/week.",
    "days": [
        {
            "name": "Push A",
            "exercises": [
                ("Barbell Bench Press",       "Chest",      4, 6,  10, 90,  2.5),
                ("Incline Dumbbell Press",     "Chest",      3, 8,  12, 90,  2.5),
                ("Overhead Press",             "Shoulders",  3, 6,  10, 90,  2.5),
                ("Lateral Raises",             "Shoulders",  4, 12, 20, 60,  2.5),
                ("Tricep Pushdown",            "Triceps",    3, 10, 15, 60,  2.5),
                ("Overhead Tricep Extension",  "Triceps",    3, 10, 15, 60,  2.5),
            ],
        },
        {
            "name": "Pull A",
            "exercises": [
                ("Deadlift",           "Back",        3, 5,  8,  120, 5.0),
                ("Lat Pulldown",       "Back",        4, 6,  12, 90,  2.5),
                ("Cable Row",          "Back",        3, 8,  12, 90,  2.5),
                ("Face Pulls",         "Rear Delts",  4, 15, 20, 60,  2.5),
                ("Barbell Curl",       "Biceps",      3, 8,  12, 60,  2.5),
                ("Hammer Curl",        "Biceps",      3, 10, 15, 60,  2.5),
            ],
        },
        {
            "name": "Legs A",
            "exercises": [
                ("Barbell Squat",      "Quads",       4, 6,  10, 120, 5.0),
                ("Romanian Deadlift",  "Hamstrings",  3, 8,  12, 90,  5.0),
                ("Leg Press",          "Quads",       3, 10, 15, 90,  10.0),
                ("Leg Curl",           "Hamstrings",  3, 10, 15, 60,  2.5),
                ("Leg Extension",      "Quads",       3, 12, 15, 60,  2.5),
                ("Calf Raise",         "Calves",      4, 12, 20, 60,  5.0),
            ],
        },
        {
            "name": "Push B",
            "exercises": [
                ("Incline Barbell Bench",      "Chest",      4, 6,  10, 90,  2.5),
                ("Cable Chest Fly",            "Chest",      3, 12, 15, 60,  2.5),
                ("Arnold Press",               "Shoulders",  3, 8,  12, 90,  2.5),
                ("Lateral Raises",             "Shoulders",  4, 12, 20, 60,  2.5),
                ("Skull Crushers",             "Triceps",    3, 8,  12, 90,  2.5),
                ("Tricep Pushdown",            "Triceps",    3, 12, 15, 60,  2.5),
            ],
        },
        {
            "name": "Pull B",
            "exercises": [
                ("Barbell Row",         "Back",        4, 6,  10, 90,  2.5),
                ("Lat Pulldown",        "Back",        4, 8,  12, 90,  2.5),
                ("Seated Cable Row",    "Back",        3, 10, 15, 90,  2.5),
                ("Rear Delt Fly",       "Rear Delts",  3, 15, 20, 60,  2.5),
                ("Incline DB Curl",     "Biceps",      3, 8,  12, 60,  2.5),
                ("Reverse Curl",        "Forearms",    3, 12, 15, 60,  2.5),
            ],
        },
        {
            "name": "Legs B",
            "exercises": [
                ("Hack Squat",          "Quads",       4, 8,  12, 120, 5.0),
                ("Romanian Deadlift",   "Hamstrings",  3, 10, 15, 90,  5.0),
                ("Bulgarian Split Squat","Quads",      3, 8,  12, 90,  2.5),
                ("Leg Curl",            "Hamstrings",  4, 10, 15, 60,  2.5),
                ("Hip Thrust",          "Glutes",      3, 10, 15, 90,  5.0),
                ("Calf Raise",          "Calves",      4, 15, 20, 60,  5.0),
            ],
        },
    ],
}

UPPER_LOWER = {
    "name": "Upper / Lower",
    "description": "4-day split. Great for intermediate lifters. Each muscle 2x/week, more recovery time.",
    "days": [
        {
            "name": "Upper A",
            "exercises": [
                ("Barbell Bench Press",  "Chest",      4, 6,  10, 90,  2.5),
                ("Barbell Row",          "Back",       4, 6,  10, 90,  2.5),
                ("Overhead Press",       "Shoulders",  3, 8,  12, 90,  2.5),
                ("Lat Pulldown",         "Back",       3, 8,  12, 90,  2.5),
                ("Lateral Raises",       "Shoulders",  3, 12, 20, 60,  2.5),
                ("Tricep Pushdown",      "Triceps",    3, 10, 15, 60,  2.5),
                ("Barbell Curl",         "Biceps",     3, 10, 15, 60,  2.5),
            ],
        },
        {
            "name": "Lower A",
            "exercises": [
                ("Barbell Squat",        "Quads",      4, 5,  8,  120, 5.0),
                ("Romanian Deadlift",    "Hamstrings", 3, 8,  12, 90,  5.0),
                ("Leg Press",            "Quads",      3, 10, 15, 90,  10.0),
                ("Leg Curl",             "Hamstrings", 3, 10, 15, 60,  2.5),
                ("Leg Extension",        "Quads",      3, 12, 15, 60,  2.5),
                ("Calf Raise",           "Calves",     4, 12, 20, 60,  5.0),
            ],
        },
        {
            "name": "Upper B",
            "exercises": [
                ("Incline DB Press",     "Chest",      4, 8,  12, 90,  2.5),
                ("Cable Row",            "Back",       4, 8,  12, 90,  2.5),
                ("Arnold Press",         "Shoulders",  3, 8,  12, 90,  2.5),
                ("Pull-up / Lat Pulldown","Back",      3, 6,  12, 90,  2.5),
                ("Rear Delt Fly",        "Rear Delts", 3, 15, 20, 60,  2.5),
                ("Skull Crushers",       "Triceps",    3, 8,  12, 90,  2.5),
                ("Hammer Curl",          "Biceps",     3, 10, 15, 60,  2.5),
            ],
        },
        {
            "name": "Lower B",
            "exercises": [
                ("Deadlift",             "Back/Hams",  3, 5,  8,  120, 5.0),
                ("Bulgarian Split Squat","Quads",      3, 8,  12, 90,  2.5),
                ("Hip Thrust",           "Glutes",     3, 10, 15, 90,  5.0),
                ("Leg Curl",             "Hamstrings", 4, 10, 15, 60,  2.5),
                ("Leg Extension",        "Quads",      3, 12, 15, 60,  2.5),
                ("Calf Raise",           "Calves",     4, 15, 20, 60,  5.0),
            ],
        },
    ],
}


def seed():
    init_db()
    conn = get_db()
    existing = conn.execute("SELECT name FROM programs").fetchall()
    existing_names = {r["name"] for r in existing}

    for program_data in [PPL, UPPER_LOWER]:
        if program_data["name"] in existing_names:
            print(f"  Skipping '{program_data['name']}' (already exists)")
            continue

        cur = conn.execute(
            "INSERT INTO programs (name, description) VALUES (?, ?)",
            (program_data["name"], program_data["description"])
        )
        program_id = cur.lastrowid

        for order, day in enumerate(program_data["days"]):
            cur2 = conn.execute(
                "INSERT INTO workout_days (program_id, name, day_order) VALUES (?, ?, ?)",
                (program_id, day["name"], order)
            )
            day_id = cur2.lastrowid

            for ex_order, ex in enumerate(day["exercises"]):
                name, muscle, sets, rmin, rmax, rest, inc = ex
                conn.execute("""
                    INSERT INTO exercises
                    (workout_day_id, name, muscle_group, sets_target, reps_min, reps_max,
                     rest_sec, weight_increment, exercise_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (day_id, name, muscle, sets, rmin, rmax, rest, inc, ex_order))

        conn.commit()
        print(f"  ✓ Seeded '{program_data['name']}'")

    conn.close()


if __name__ == "__main__":
    seed()
