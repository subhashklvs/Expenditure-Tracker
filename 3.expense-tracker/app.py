from flask import Flask, render_template, request, redirect, send_file
import sqlite3
from datetime import datetime, timedelta
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)

# ---------------- DB ----------------
def get_db():
    return sqlite3.connect("expenses.db")

def init_db():
    con = get_db()
    con.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            day TEXT,
            item TEXT,
            category TEXT,
            amount INTEGER
        )
    """)
    con.commit()
    con.close()

init_db()

# ---------------- HOME ----------------
@app.route("/", methods=["GET", "POST"])
def index():
    con = get_db()

    if request.method == "POST":
        date = request.form.get("date")
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")

        item = request.form["item"]
        category = request.form["category"]
        amount = int(request.form["amount"])
        day = datetime.strptime(date, "%Y-%m-%d").strftime("%A")

        con.execute(
            "INSERT INTO expenses (date, day, item, category, amount) VALUES (?,?,?,?,?)",
            (date, day, item, category, amount)
        )
        con.commit()

    rows = con.execute(
        "SELECT * FROM expenses ORDER BY date DESC"
    ).fetchall()
    con.close()

    grouped = {}
    grand_total = 0

    for r in rows:
        _, date, day, item, category, amount = r
        key = (date, day)

        if key not in grouped:
            grouped[key] = {"items": [], "total": 0}

        grouped[key]["items"].append(r)
        grouped[key]["total"] += amount
        grand_total += amount

    return render_template(
        "index.html",
        grouped=grouped,
        grand_total=grand_total
    )

# ---------------- DELETE ----------------
@app.route("/delete/<int:id>")
def delete(id):
    con = get_db()
    con.execute("DELETE FROM expenses WHERE id=?", (id,))
    con.commit()
    con.close()
    return redirect("/")

# ---------------- PDF ----------------
@app.route("/download")
def download():
    con = get_db()
    from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

    rows = con.execute(
        "SELECT date, day, item, category, amount FROM expenses WHERE date>=?",
        (from_date,)
    ).fetchall()
    con.close()

    file = "expense_report.pdf"
    pdf = SimpleDocTemplate(file)
    styles = getSampleStyleSheet()
    content = [Paragraph("Last 30 Days Expense Report", styles["Title"])]

    total = 0
    for d, day, item, cat, amt in rows:
        total += amt
        content.append(
            Paragraph(f"{d} ({day}) - {item} [{cat}] : ₹{amt}", styles["Normal"])
        )

    content.append(Paragraph(f"<b>Total: ₹{total}</b>", styles["Heading2"]))
    pdf.build(content)

    return send_file(file, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
