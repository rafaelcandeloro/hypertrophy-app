"""
Seeds The Alexios Split 4-day program.
Auto-runs on first launch if it doesn't already exist in the DB.
Also retires programs from earlier iterations so re-deploys converge on this split.
"""

from db import get_db, init_db

ALEXIOS = {
    "name": "The Alexios Split",
    "description": "4-day, 5-exercise hypertrophy split. Heavy weighted core work, unilateral leg work for agility.",
    "days": [
        {
            "name": "Workout 1 — Chest, Lats, Side Delts & Core",
            "exercises": [
                # (name, muscle, sets, reps_min, reps_max, rest_sec, increment, weight_note)
                ("Incline Barbell/DB Press",             "Chest",       4, 6,  10, 150, 2.5, ""),
                ("Wide-Grip Pull-Up / Lat Pulldown",      "Lats",        4, 6,  10, 150, 2.5, ""),
                ("Flat DB Press / Machine Chest Press",   "Chest",       3, 8,  12, 120, 2.5, "per dumbbell"),
                ("DB / Cable Lateral Raise",              "Side Delts",  4, 12, 15,  75, 2.5, "per dumbbell"),
                ("Weighted Cable Crunch",                 "Abs",         4, 8,  12,  90, 5.0, ""),
            ],
        },
        {
            "name": "Workout 2 — Heavy Legs & Lower Core",
            "exercises": [
                ("Hack Squat / Heavy Leg Press",          "Quads",             4, 6,  10, 180, 10.0, ""),
                ("Romanian Deadlift",                     "Hamstrings/Glutes", 4, 8,  10, 150, 5.0,  ""),
                ("Bulgarian Split Squat / Walking Lunge",  "Legs (Unilateral)", 3, 10, 12, 120, 2.5,  "per dumbbell"),
                ("Standing / Leg Press Calf Raise",       "Calves",            4, 12, 15,  60, 5.0,  ""),
                ("Hanging Leg Raise",                     "Abs",               3, 10, 15,  60, 0,    "bodyweight (add DB between feet)"),
            ],
        },
        {
            "name": "Workout 3 — Upper B (Shoulders, Back Thickness, Upper Chest)",
            "exercises": [
                ("Seated DB / Overhead Press",            "Shoulders",  4, 6,  10, 150, 2.5, "per dumbbell"),
                ("Heavy Barbell / T-Bar Row",              "Back",       4, 6,  10, 150, 5.0, ""),
                ("Incline Cable Flye",                    "Chest",      3, 12, 15,  75, 2.5, ""),
                ("Face Pull / Reverse Pec Deck",           "Rear Delts", 4, 15, 20,  60, 2.5, ""),
                ("Heavy DB Shrug",                        "Traps",      4, 8,  12,  90, 5.0, "per dumbbell"),
            ],
        },
        {
            "name": "Workout 4 — Limbs & Core (Low-Tax)",
            "exercises": [
                ("Incline DB Curl / Preacher Curl",             "Biceps",     3, 10, 12, 75, 2.5, "per dumbbell"),
                ("Skullcrusher / Overhead Cable Extension",     "Triceps",    3, 10, 12, 75, 2.5, ""),
                ("Leg Extension",                               "Quads",      3, 12, 15, 75, 2.5, ""),
                ("Seated / Lying Hamstring Curl",               "Hamstrings", 3, 12, 15, 75, 2.5, ""),
                ("Weighted Decline Sit-up / Machine Crunch",    "Abs",        3, 10, 15, 60, 2.5, ""),
            ],
        },
    ],
}

# Programs from earlier iterations — deleted on seed so re-deploys don't leave stale splits around.
RETIRED_PROGRAMS = ["Garou Physique Build"]


def _delete_program(conn, program_id):
    conn.execute("""
        DELETE FROM set_logs WHERE session_id IN (
            SELECT id FROM sessions WHERE workout_day_id IN (
                SELECT id FROM workout_days WHERE program_id = ?
            )
        )
    """, (program_id,))
    conn.execute("""
        DELETE FROM sessions WHERE workout_day_id IN (
            SELECT id FROM workout_days WHERE program_id = ?
        )
    """, (program_id,))
    conn.execute("DELETE FROM workout_days WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM programs WHERE id = ?", (program_id,))


def seed():
    init_db()
    conn = get_db()

    for row in conn.execute("SELECT id, name FROM programs").fetchall():
        if row["name"] in RETIRED_PROGRAMS:
            _delete_program(conn, row["id"])
    conn.commit()

    existing = {r["name"] for r in conn.execute("SELECT name FROM programs").fetchall()}
    if ALEXIOS["name"] in existing:
        conn.close()
        return

    cur = conn.execute(
        "INSERT INTO programs (name, description) VALUES (?, ?)",
        (ALEXIOS["name"], ALEXIOS["description"])
    )
    program_id = cur.lastrowid

    for order, day in enumerate(ALEXIOS["days"]):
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
    print("✓ Seeded The Alexios Split")


if __name__ == "__main__":
    seed()
