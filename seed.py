"""
Seeds the Garou Physique Build 6-day program.
Auto-runs on first launch if no programs exist in the DB.
"""

from db import get_db, init_db

GAROU = {
    "name": "Garou Physique Build",
    "description": "6-day PPL hypertrophy split. No belt, no weighted dips. Shoulder & lat emphasis.",
    "days": [
        {
            "name": "Day 1 — Push A (Chest + Delts + Abs)",
            "exercises": [
                # (name, muscle, sets, reps_min, reps_max, rest_sec, increment, weight_note)
                ("Barbell Bench Press",            "Chest",     5, 5,  8,  180, 2.5, ""),
                ("Incline DB Press",               "Chest",     5, 8,  10, 120, 2.5, "per dumbbell"),
                ("Cable Lateral Raise",            "Delts",     4, 12, 15,  90, 2.5, ""),
                ("DB Lateral Raise",               "Delts",     3, 15, 20,  60, 2.5, "per dumbbell"),
                ("Overhead Rope Triceps Extension","Triceps",   3, 10, 12,  90, 2.5, ""),
                ("Hanging Leg Raise",              "Abs",       3, 10, 15,  60, 0,   "bodyweight"),
            ],
        },
        {
            "name": "Day 2 — Pull A (Lat Width + Biceps)",
            "exercises": [
                ("Pull-Ups",                 "Lats",    5, 5,  8,  180, 0,   "bodyweight"),
                ("Lat Pulldown (Wide Grip)", "Lats",    4, 8,  12, 120, 2.5, ""),
                ("Straight-Arm Pulldown",    "Lats",    3, 12, 15,  90, 2.5, ""),
                ("Barbell Curl",             "Biceps",  3, 8,  10,  90, 2.5, ""),
                ("Incline Seated DB Curl",   "Biceps",  3, 10, 12,  90, 2.5, "per dumbbell"),
            ],
        },
        {
            "name": "Day 3 — Legs A (Quad Priority + Delts + Abs)",
            "exercises": [
                ("Hack Squat / Leg Press",  "Quads",   4, 6,  10, 180, 5.0, ""),
                ("Leg Press",               "Quads",   4, 10, 12, 120, 10.0,""),
                ("Leg Extension",           "Quads",   4, 12, 15,  90, 2.5, ""),
                ("Standing Calf Raise",     "Calves",  4, 12, 15,  60, 5.0, ""),
                ("Cable Lateral Raise",     "Delts",   3, 12, 15,  90, 2.5, ""),
                ("DB Lateral Raise",        "Delts",   3, 15, 20,  60, 2.5, "per dumbbell"),
                ("Cable Crunch",            "Abs",     2, 15, 20,  60, 2.5, ""),
            ],
        },
        {
            "name": "Day 4 — Shoulders & Arms",
            "exercises": [
                ("Seated DB Shoulder Press",        "Shoulders", 4, 6,  10, 150, 2.5, "per dumbbell"),
                ("Cable Lateral Raise",             "Delts",     4, 12, 15,  90, 2.5, ""),
                ("Reverse Pec Deck",                "Rear Delts",4, 12, 15,  90, 2.5, ""),
                ("Barbell Curl (superset →)",       "Biceps",    4, 8,  10,   0, 2.5, ""),
                ("Close-Grip Bench Press (← super)","Triceps",   4, 8,  10,  90, 2.5, ""),
            ],
        },
        {
            "name": "Day 5 — Pull B (Back Thickness + Rear Delts)",
            "exercises": [
                ("Barbell Row",              "Back",       4, 6,  10, 180, 2.5, ""),
                ("Seated Cable Row",         "Back",       4, 10, 12, 120, 2.5, ""),
                ("Chest-Supported DB Row",   "Back",       3, 10, 12,  90, 2.5, "per dumbbell"),
                ("Face Pull",               "Rear Delts", 4, 15, 20,  90, 2.5, ""),
                ("Rear Delt Fly",           "Rear Delts", 3, 12, 15,  90, 2.5, "per dumbbell"),
            ],
        },
        {
            "name": "Day 6 — Legs B (Hamstring Maintenance + Delts)",
            "exercises": [
                ("Leg Press (High Foot)",    "Glutes/Hams", 4, 10, 12, 150, 10.0, ""),
                ("Romanian Deadlift",        "Hamstrings",  3, 8,  10, 150, 5.0,  ""),
                ("Seated Leg Curl",          "Hamstrings",  2, 10, 12,  90, 2.5,  ""),
                ("Seated Calf Raise",        "Calves",      4, 15, 20,  60, 5.0,  ""),
                ("DB Lateral Raise",         "Delts",       4, 15, 20,  60, 2.5,  "per dumbbell"),
            ],
        },
    ],
}


def seed():
    init_db()
    conn = get_db()
    existing = {r["name"] for r in conn.execute("SELECT name FROM programs").fetchall()}

    if GAROU["name"] in existing:
        conn.close()
        return

    cur = conn.execute(
        "INSERT INTO programs (name, description) VALUES (?, ?)",
        (GAROU["name"], GAROU["description"])
    )
    program_id = cur.lastrowid

    for order, day in enumerate(GAROU["days"]):
        cur2 = conn.execute(
            "INSERT INTO workout_days (program_id, name, day_order) VALUES (?, ?, ?)",
            (program_id, day["name"], order)
        )
        day_id = cur2.lastrowid

        for ex_order, ex in enumerate(day["exercises"]):
            name, muscle, sets, rmin, rmax, rest, inc, note = ex
            conn.execute("""
                INSERT INTO exercises
                (workout_day_id, name, muscle_group, sets_target, reps_min, reps_max,
                 rest_sec, weight_increment, weight_note, exercise_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (day_id, name, muscle, sets, rmin, rmax, rest, inc, note, ex_order))

    conn.commit()
    conn.close()
    print("✓ Seeded Garou Physique Build")


if __name__ == "__main__":
    seed()
