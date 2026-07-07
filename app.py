import re
from flask import Flask, render_template, request, redirect, url_for, jsonify
from datetime import date, datetime
from db import get_db, init_db
from overload import get_suggestion, next_workout_day
from seed import seed

_DB_KEYWORDS = re.compile(
    r'\b(dumbbell|db|lateral raise|hammer curl|fly|flye|shrug)\b', re.IGNORECASE
)

def resolve_weight_note(exercise) -> str:
    """Return weight note: prefer manual setting, else auto-detect dumbbell exercises."""
    if exercise["weight_note"]:
        return exercise["weight_note"]
    if _DB_KEYWORDS.search(exercise["name"]):
        return "per dumbbell"
    return ""

app = Flask(__name__)


_seeded = False

@app.before_request
def setup():
    global _seeded
    init_db()
    if not _seeded:
        seed()
        _seeded = True


# ── Home ──────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    conn = get_db()
    programs = conn.execute("SELECT * FROM programs ORDER BY id").fetchall()

    program_data = []
    for p in programs:
        days = conn.execute(
            "SELECT * FROM workout_days WHERE program_id = ? ORDER BY day_order", (p["id"],)
        ).fetchall()
        next_day = next_workout_day(p["id"])
        program_data.append({"program": p, "days": days, "next_day": next_day})

    # Today's open (incomplete) sessions
    today = date.today().isoformat()
    open_sessions = conn.execute("""
        SELECT s.id, s.workout_day_id, d.name as day_name, p.name as program_name
        FROM sessions s
        JOIN workout_days d ON s.workout_day_id = d.id
        JOIN programs p ON d.program_id = p.id
        WHERE s.date = ? AND s.completed = 0
        ORDER BY s.id DESC
    """, (today,)).fetchall()

    conn.close()
    return render_template("index.html", program_data=program_data, open_sessions=open_sessions,
                           today=today)


# ── Start or resume a workout ─────────────────────────────────────────────────

@app.route("/workout/<int:day_id>")
def workout(day_id):
    conn = get_db()
    day = conn.execute(
        "SELECT d.*, p.name as program_name FROM workout_days d "
        "JOIN programs p ON d.program_id = p.id WHERE d.id = ?", (day_id,)
    ).fetchone()
    if not day:
        conn.close()
        return redirect(url_for("index"))

    today = date.today().isoformat()

    # Resume today's open session if one exists
    session_row = conn.execute("""
        SELECT * FROM sessions WHERE workout_day_id = ? AND date = ? AND completed = 0
        ORDER BY id DESC LIMIT 1
    """, (day_id, today)).fetchone()

    if not session_row:
        # Create a new session
        cur = conn.execute(
            "INSERT INTO sessions (workout_day_id, date) VALUES (?, ?)", (day_id, today)
        )
        session_id = cur.lastrowid
        conn.commit()
    else:
        session_id = session_row["id"]

    exercises = conn.execute("""
        SELECT * FROM exercises WHERE workout_day_id = ? ORDER BY exercise_order
    """, (day_id,)).fetchall()

    # Build exercise cards with suggestions and already-logged sets
    exercise_cards = []
    for ex in exercises:
        suggestion = get_suggestion(ex["id"], day_id)

        logged_sets = conn.execute("""
            SELECT * FROM set_logs WHERE session_id = ? AND exercise_id = ?
            ORDER BY set_number
        """, (session_id, ex["id"])).fetchall()

        # Pre-build set slots (logged ones fill in, unlogged ones show suggestion)
        sets_data = []
        logged_map = {s["set_number"]: s for s in logged_sets}
        for n in range(1, ex["sets_target"] + 1):
            if n in logged_map:
                s = logged_map[n]
                sets_data.append({
                    "set_number": n,
                    "weight": s["weight_lbs"],
                    "reps": s["reps"],
                    "completed": bool(s["completed"]),
                    "log_id": s["id"],
                })
            else:
                sets_data.append({
                    "set_number": n,
                    "weight": suggestion["weight"],
                    "reps": suggestion["reps"],
                    "completed": False,
                    "log_id": None,
                })

        all_done = all(s["completed"] for s in sets_data)
        exercise_cards.append({
            "exercise": ex,
            "weight_note": resolve_weight_note(ex),
            "suggestion": suggestion,
            "sets": sets_data,
            "all_done": all_done,
        })

    total_sets    = sum(ex["exercise"]["sets_target"] for ex in exercise_cards)
    completed_sets = sum(1 for ec in exercise_cards for s in ec["sets"] if s["completed"])

    conn.close()
    return render_template("workout.html",
        day=day, session_id=session_id,
        exercise_cards=exercise_cards,
        total_sets=total_sets, completed_sets=completed_sets,
    )


# ── AJAX: log a single set ────────────────────────────────────────────────────

@app.route("/api/log_set", methods=["POST"])
def log_set():
    data        = request.json
    session_id  = data["session_id"]
    exercise_id = data["exercise_id"]
    set_number  = data["set_number"]
    weight_lbs  = float(data["weight_lbs"])
    reps        = int(data["reps"])

    conn = get_db()

    existing = conn.execute("""
        SELECT id FROM set_logs WHERE session_id=? AND exercise_id=? AND set_number=?
    """, (session_id, exercise_id, set_number)).fetchone()

    if existing:
        conn.execute("""
            UPDATE set_logs SET weight_lbs=?, reps=?, completed=1 WHERE id=?
        """, (weight_lbs, reps, existing["id"]))
    else:
        conn.execute("""
            INSERT INTO set_logs (session_id, exercise_id, set_number, weight_lbs, reps, completed)
            VALUES (?, ?, ?, ?, ?, 1)
        """, (session_id, exercise_id, set_number, weight_lbs, reps))

    conn.commit()

    # Check if all sets for this exercise are now done
    ex      = conn.execute("SELECT sets_target FROM exercises WHERE id=?", (exercise_id,)).fetchone()
    done_ct = conn.execute("""
        SELECT COUNT(*) FROM set_logs
        WHERE session_id=? AND exercise_id=? AND completed=1
    """, (session_id, exercise_id)).fetchone()[0]

    # Count overall session progress
    total_target = conn.execute("""
        SELECT SUM(sets_target) FROM exercises e
        JOIN workout_days d ON e.workout_day_id = d.id
        JOIN sessions s ON s.workout_day_id = d.id
        WHERE s.id = ?
    """, (session_id,)).fetchone()[0] or 0

    total_done = conn.execute("""
        SELECT COUNT(*) FROM set_logs WHERE session_id=? AND completed=1
    """, (session_id,)).fetchone()[0]

    conn.close()
    return jsonify({
        "ok": True,
        "exercise_done": done_ct >= ex["sets_target"],
        "total_done": total_done,
        "total_target": total_target,
    })


# ── AJAX: finish workout ───────────────────────────────────────────────────────

@app.route("/api/complete_session", methods=["POST"])
def complete_session():
    session_id = request.json["session_id"]
    conn       = get_db()
    conn.execute("""
        UPDATE sessions SET completed=1, completed_at=CURRENT_TIMESTAMP WHERE id=?
    """, (session_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ── History ───────────────────────────────────────────────────────────────────

@app.route("/history")
def history():
    conn = get_db()
    sessions = conn.execute("""
        SELECT s.id, s.date, s.completed, s.started_at, s.completed_at,
               d.name as day_name, p.name as program_name,
               COUNT(sl.id) as sets_logged,
               SUM(sl.weight_lbs * sl.reps) as volume_lbs
        FROM sessions s
        JOIN workout_days d ON s.workout_day_id = d.id
        JOIN programs p ON d.program_id = p.id
        LEFT JOIN set_logs sl ON sl.session_id = s.id AND sl.completed = 1
        WHERE s.completed = 1
        GROUP BY s.id
        ORDER BY s.date DESC, s.id DESC
        LIMIT 60
    """).fetchall()
    conn.close()
    return render_template("history.html", sessions=sessions)


@app.route("/session/<int:session_id>")
def view_session(session_id):
    conn = get_db()
    sess = conn.execute("""
        SELECT s.*, d.name as day_name, p.name as program_name
        FROM sessions s
        JOIN workout_days d ON s.workout_day_id = d.id
        JOIN programs p ON d.program_id = p.id
        WHERE s.id = ?
    """, (session_id,)).fetchone()

    if not sess:
        conn.close()
        return redirect(url_for("history"))

    exercises = conn.execute("""
        SELECT e.name, e.muscle_group, e.sets_target,
               GROUP_CONCAT(sl.weight_lbs || 'x' || sl.reps, ', ') as sets_summary,
               SUM(sl.weight_lbs * sl.reps) as volume
        FROM exercises e
        LEFT JOIN set_logs sl ON sl.exercise_id = e.id AND sl.session_id = ? AND sl.completed=1
        WHERE e.workout_day_id = (SELECT workout_day_id FROM sessions WHERE id = ?)
        GROUP BY e.id
        ORDER BY e.exercise_order
    """, (session_id, session_id)).fetchall()

    conn.close()
    return render_template("session.html", sess=sess, exercises=exercises)


# ── Progress for one exercise ─────────────────────────────────────────────────

@app.route("/progress/<int:exercise_id>")
def exercise_progress(exercise_id):
    conn = get_db()
    ex = conn.execute("SELECT * FROM exercises WHERE id=?", (exercise_id,)).fetchone()
    history_rows = conn.execute("""
        SELECT s.date, MAX(sl.weight_lbs) as max_weight, AVG(sl.reps) as avg_reps,
               SUM(sl.weight_lbs * sl.reps) as volume
        FROM set_logs sl
        JOIN sessions s ON sl.session_id = s.id
        WHERE sl.exercise_id = ? AND sl.completed = 1 AND s.completed = 1
        GROUP BY s.id
        ORDER BY s.date ASC
    """, (exercise_id,)).fetchall()
    conn.close()
    return render_template("progress.html", ex=ex, history=history_rows)


# ── Manage programs ───────────────────────────────────────────────────────────

@app.route("/manage")
def manage():
    conn = get_db()
    programs = conn.execute("SELECT * FROM programs ORDER BY id").fetchall()
    program_data = []
    for p in programs:
        days = conn.execute(
            "SELECT * FROM workout_days WHERE program_id=? ORDER BY day_order", (p["id"],)
        ).fetchall()
        day_data = []
        for d in days:
            exs = conn.execute(
                "SELECT * FROM exercises WHERE workout_day_id=? ORDER BY exercise_order", (d["id"],)
            ).fetchall()
            day_data.append({"day": d, "exercises": exs})
        program_data.append({"program": p, "days": day_data})
    conn.close()
    return render_template("manage.html", program_data=program_data)


@app.route("/api/exercise/add", methods=["POST"])
def add_exercise():
    d = request.json
    conn = get_db()
    conn.execute("""
        INSERT INTO exercises (workout_day_id, name, muscle_group, sets_target,
            reps_min, reps_max, rest_sec, weight_increment, weight_note, exercise_order)
        VALUES (?,?,?,?,?,?,?,?,?,
            (SELECT COALESCE(MAX(exercise_order)+1,0) FROM exercises WHERE workout_day_id=?))
    """, (d["day_id"], d["name"], d.get("muscle",""), int(d.get("sets",3)),
          int(d.get("reps_min",8)), int(d.get("reps_max",12)),
          int(d.get("rest",90)), float(d.get("increment",2.5)),
          d.get("weight_note",""), d["day_id"]))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/exercise/<int:ex_id>/delete", methods=["POST"])
def delete_exercise(ex_id):
    conn = get_db()
    conn.execute("DELETE FROM exercises WHERE id=?", (ex_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/program/add", methods=["POST"])
def add_program():
    d = request.json
    conn = get_db()
    conn.execute("INSERT INTO programs (name, description) VALUES (?,?)",
                 (d["name"], d.get("description","")))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/day/add", methods=["POST"])
def add_day():
    d = request.json
    conn = get_db()
    conn.execute("""
        INSERT INTO workout_days (program_id, name, day_order)
        VALUES (?,?, (SELECT COALESCE(MAX(day_order)+1,0) FROM workout_days WHERE program_id=?))
    """, (d["program_id"], d["name"], d["program_id"]))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5050, debug=True)
