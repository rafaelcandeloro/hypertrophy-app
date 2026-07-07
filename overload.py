"""
Double progression algorithm — the most evidence-based approach for hypertrophy.

Rule:
  Work within a rep range (e.g. 8–12).
  If your WORST set last session hit the TOP of the range → increase weight, reset reps to bottom.
  Otherwise → keep weight, suggest +1 rep toward the top.

Why worst set? Because your last set is the hardest (fatigue). If even that hit the ceiling,
you're ready for more weight.
"""

from db import get_db


def get_suggestion(exercise_id: int, workout_day_id: int) -> dict:
    conn = get_db()

    ex = conn.execute(
        "SELECT * FROM exercises WHERE id = ?", (exercise_id,)
    ).fetchone()

    # Last completed session for this workout day
    last_session = conn.execute("""
        SELECT id FROM sessions
        WHERE workout_day_id = ? AND completed = 1
        ORDER BY date DESC, id DESC LIMIT 1
    """, (workout_day_id,)).fetchone()

    if not last_session:
        conn.close()
        return {
            "weight": 0.0,
            "reps": ex["reps_min"],
            "last_weight": None,
            "last_reps": None,
            "progression": "first_time",
            "note": "First session — enter your starting weight",
        }

    last_sets = conn.execute("""
        SELECT weight_lbs, reps FROM set_logs
        WHERE session_id = ? AND exercise_id = ? AND completed = 1
        ORDER BY set_number ASC
    """, (last_session["id"], exercise_id)).fetchall()

    conn.close()

    if not last_sets:
        return {
            "weight": 0.0,
            "reps": ex["reps_min"],
            "last_weight": None,
            "last_reps": None,
            "progression": "first_time",
            "note": "No previous data — enter your starting weight",
        }

    last_weight = last_sets[-1]["weight_lbs"]  # weight from final set
    min_reps    = min(s["reps"] for s in last_sets)
    avg_reps    = round(sum(s["reps"] for s in last_sets) / len(last_sets), 1)

    if min_reps >= ex["reps_max"]:
        # Every set hit the top → weight increase
        new_weight = last_weight + ex["weight_increment"]
        return {
            "weight": new_weight,
            "reps": ex["reps_min"],
            "last_weight": last_weight,
            "last_reps": int(avg_reps),
            "progression": "weight_increase",
            "note": f"Hit {ex['reps_max']}+ reps — adding {ex['weight_increment']} lbs 🔥",
        }
    else:
        # Still building toward the top → same weight, add a rep
        target_reps = min(min_reps + 1, ex["reps_max"])
        return {
            "weight": last_weight,
            "reps": target_reps,
            "last_weight": last_weight,
            "last_reps": min_reps,
            "progression": "rep_increase",
            "note": f"Add 1 rep — target {target_reps} reps",
        }


def next_workout_day(program_id: int) -> dict | None:
    """Return the next workout day to do based on the last session logged."""
    conn = get_db()
    days = conn.execute("""
        SELECT * FROM workout_days WHERE program_id = ? ORDER BY day_order ASC
    """, (program_id,)).fetchall()

    if not days:
        conn.close()
        return None

    last = conn.execute("""
        SELECT s.workout_day_id FROM sessions s
        JOIN workout_days d ON s.workout_day_id = d.id
        WHERE d.program_id = ?
        ORDER BY s.date DESC, s.id DESC LIMIT 1
    """, (program_id,)).fetchone()

    conn.close()

    if not last:
        return dict(days[0])

    day_ids = [d["id"] for d in days]
    try:
        idx = day_ids.index(last["workout_day_id"])
        return dict(days[(idx + 1) % len(days)])
    except ValueError:
        return dict(days[0])
