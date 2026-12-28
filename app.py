import os
from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector

app = Flask(__name__, template_folder=".")
app.secret_key = "agriculture_secret_key"


def get_db_connection():
    return mysql.connector.connect(
        host=os.environ["DB_HOST"],
        port=4000,
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database="agriculture_management",
        ssl_ca="/etc/ssl/certs/ca-certificates.crt",
        ssl_verify_cert=True,
        ssl_verify_identity=True
    )


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Login page
@app.route("/login")
def login():
    return render_template("login.html")


# Registration page
@app.route("/register")
def register():
    return render_template("register.html")


# Create farmer account
@app.route("/register", methods=["POST"])
def create_account():

    name = request.form["name"]
    phone = request.form["phone"]
    username = request.form["username"]
    password = request.form["password"]

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO users
            (name, phone, username, password, role)
            VALUES (%s, %s, %s, %s, 'farmer')
            """,
            (name, phone, username, password)
        )

        db.commit()

        cursor.close()
        db.close()

        return redirect(url_for("login"))

    except mysql.connector.Error:
        cursor.close()
        db.close()

        return "Username already exists. Please choose another username."

# Login
@app.route("/login", methods=["POST"])
def login_user():

    username = request.form["username"]
    password = request.form["password"]
    role = request.form["role"]

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT * FROM users
        WHERE username = %s
        AND password = %s
        AND role = %s
        """,
        (username, password, role)
    )

    user = cursor.fetchone()

    cursor.close()
    db.close()

    if user:

        session["user_id"] = user["user_id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        session["name"] = user["name"]

        if role == "admin":
            return redirect(url_for("admin_dashboard"))
        else:
            return redirect(url_for("farmer_dashboard"))

    return "Invalid username, password or role."


# Farmer dashboard
@app.route("/farmer/dashboard")
def farmer_dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "farmer":
        return redirect(url_for("login"))

    return render_template(
        "farmer_dashboard.html",
        name=session["name"]
    )

# Farmer Profile
@app.route("/farmer/profile")
def farmer_profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "farmer":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT name, phone, username, role FROM users WHERE user_id = %s",
        (session["user_id"],)
    )

    user = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template("profile.html", user=user)


# Farmer Crops
@app.route("/farmer/crops", methods=["GET", "POST"])
def farmer_crops():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "farmer":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        crop_name = request.form["crop_name"]
        season = request.form["season"]
        production = request.form["production"]

        cursor.execute(
            """
            INSERT INTO crops
            (crop_name, season, production, user_id)
            VALUES (%s, %s, %s, %s)
            """,
            (crop_name, season, production, session["user_id"])
        )

        db.commit()

    cursor.execute(
        "SELECT * FROM crops WHERE user_id = %s",
        (session["user_id"],)
    )

    crops = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("farmer_crops.html", crops=crops)

# Farmer Inventory
@app.route("/farmer/inventory", methods=["GET", "POST"])
def farmer_inventory():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "farmer":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        item_name = request.form["item_name"]
        quantity = request.form["quantity"]
        price = request.form["price"]

        cursor.execute(
            """
            INSERT INTO inventory
            (item_name, quantity, price, user_id)
            VALUES (%s, %s, %s, %s)
            """,
            (item_name, quantity, price, session["user_id"])
        )

        db.commit()

    cursor.execute(
        "SELECT * FROM inventory WHERE user_id = %s",
        (session["user_id"],)
    )

    inventory = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("farmer_inventory.html", inventory=inventory)

# Farmer Sales
@app.route("/farmer/sales", methods=["GET", "POST"])
def farmer_sales():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "farmer":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        crop_name = request.form["crop_name"]
        quantity = request.form["quantity"]
        amount = request.form["amount"]
        sale_date = request.form["sale_date"]

        cursor.execute(
            """
            INSERT INTO sales
            (crop_name, quantity, amount, sale_date, user_id)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (crop_name, quantity, amount, sale_date, session["user_id"])
        )

        db.commit()

    cursor.execute(
        "SELECT * FROM sales WHERE user_id = %s",
        (session["user_id"],)
    )

    sales = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("farmer_sales.html", sales=sales)

# Admin dashboard
@app.route("/admin/dashboard")
def admin_dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM farmers")
    total_farmers = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM crops")
    total_crops = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM inventory")
    total_inventory = cursor.fetchone()["total"]

    cursor.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM sales")
    total_sales = cursor.fetchone()["total"]

    cursor.close()
    db.close()

    return render_template(
        "admin_dashboard.html",
        name=session["name"],
        total_farmers=total_farmers,
        total_crops=total_crops,
        total_inventory=total_inventory,
        total_sales=total_sales
    )

# Admin Farmers
@app.route("/admin/farmers")
def admin_farmers():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM farmers")
    farmers = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("farmers.html", farmers=farmers)

# Manage Crops
@app.route("/admin/crops", methods=["GET", "POST"])
def manage_crops():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        crop_name = request.form["crop_name"]
        season = request.form["season"]
        production = request.form["production"]

        cursor.execute(
            """
            INSERT INTO crops
            (crop_name, season, production)
            VALUES (%s, %s, %s)
            """,
            (crop_name, season, production)
        )

        db.commit()

    cursor.execute("SELECT * FROM crops")
    crops = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "crops.html",
        name=session["name"],
        crops=crops
    )

# Manage Fields
@app.route("/admin/fields", methods=["GET", "POST"])
def manage_fields():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        field_name = request.form["field_name"]
        location = request.form["location"]
        area = request.form["area"]

        cursor.execute(
            """
            INSERT INTO fields
            (field_name, location, area)
            VALUES (%s, %s, %s)
            """,
            (field_name, location, area)
        )

        db.commit()

    cursor.execute("SELECT * FROM fields")
    fields = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "fields.html",
        name=session["name"],
        fields=fields
    )
# Manage Irrigation
@app.route("/admin/irrigation", methods=["GET", "POST"])
def manage_irrigation():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        field_name = request.form["field_name"]
        irrigation_type = request.form["irrigation_type"]
        water_source = request.form["water_source"]

        cursor.execute(
            """
            INSERT INTO irrigation
            (field_name, irrigation_type, water_source)
            VALUES (%s, %s, %s)
            """,
            (field_name, irrigation_type, water_source)
        )

        db.commit()

    cursor.execute("SELECT * FROM irrigation")
    irrigation = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "irrigation.html",
        name=session["name"],
        irrigation=irrigation
    )
# Manage Fertilizers
@app.route("/admin/fertilizers", methods=["GET", "POST"])
def manage_fertilizers():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        fertilizer_name = request.form["fertilizer_name"]
        quantity = request.form["quantity"]
        price = request.form["price"]

        cursor.execute(
            """
            INSERT INTO fertilizers
            (fertilizer_name, quantity, price)
            VALUES (%s, %s, %s)
            """,
            (fertilizer_name, quantity, price)
        )

        db.commit()

    cursor.execute("SELECT * FROM fertilizers")
    fertilizers = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "fertilizers.html",
        name=session["name"],
        fertilizers=fertilizers
    )
# Manage Expenses
@app.route("/admin/expenses", methods=["GET", "POST"])
def manage_expenses():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        expense_name = request.form["expense_name"]
        amount = request.form["amount"]
        expense_date = request.form["expense_date"]

        cursor.execute(
            """
            INSERT INTO expenses
            (expense_name, amount, expense_date)
            VALUES (%s, %s, %s)
            """,
            (expense_name, amount, expense_date)
        )
        db.commit()

    cursor.execute("SELECT * FROM expenses")
    expenses = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "expenses.html",
        name=session["name"],
        expenses=expenses
    )
# Manage Harvest
@app.route("/admin/harvest", methods=["GET", "POST"])
def manage_harvest():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        crop_name = request.form["crop_name"]
        quantity = request.form["quantity"]
        harvest_date = request.form["harvest_date"]

        cursor.execute(
            """
            INSERT INTO harvest
            (crop_name, quantity, harvest_date)
            VALUES (%s, %s, %s)
            """,
            (crop_name, quantity, harvest_date)
        )
        db.commit()

    cursor.execute("SELECT * FROM harvest")
    harvest = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "harvest.html",
        name=session["name"],
        harvest=harvest
    )# Manage Sales
@app.route("/admin/sales", methods=["GET", "POST"])
def manage_sales():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        crop_name = request.form["crop_name"]
        quantity = request.form["quantity"]
        amount = request.form["amount"]
        sale_date = request.form["sale_date"]

        cursor.execute(
            """
            INSERT INTO sales
            (crop_name, quantity, amount, sale_date)
            VALUES (%s, %s, %s, %s)
            """,
            (crop_name, quantity, amount, sale_date)
        )
        db.commit()

    cursor.execute("SELECT * FROM sales")
    sales = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "sales.html",
        name=session["name"],
        sales=sales
    )

# Manage Inventory
@app.route("/admin/inventory", methods=["GET", "POST"])
def manage_inventory():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        item_name = request.form["item_name"]
        quantity = request.form["quantity"]
        price = request.form["price"]

        cursor.execute(
            """
            INSERT INTO inventory
            (item_name, quantity, price)
            VALUES (%s, %s, %s)
            """,
            (item_name, quantity, price)
        )
        db.commit()

    cursor.execute("SELECT * FROM inventory")
    inventory = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "inventory.html",
        name=session["name"],
        inventory=inventory
    )
# Reports
@app.route("/admin/reports")
def reports():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session["role"] != "admin":
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM farmers")
    total_farmers = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM crops")
    total_crops = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM fields")
    total_fields = cursor.fetchone()["total"]

    cursor.execute("SELECT COALESCE(SUM(price), 0) AS total FROM inventory")
    total_inventory = cursor.fetchone()["total"]

    cursor.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM expenses")
    total_expenses = cursor.fetchone()["total"]

    cursor.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM sales")
    total_sales = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM harvest")
    total_harvest = cursor.fetchone()["total"]

    cursor.close()
    db.close()

    return render_template(
        "reports.html",
        name=session["name"],
        total_farmers=total_farmers,
        total_crops=total_crops,
        total_fields=total_fields,
        total_inventory=total_inventory,
        total_expenses=total_expenses,
        total_sales=total_sales,
        total_harvest=total_harvest
    )

# Crop Profit Calculator
@app.route("/crop-profit")
def crop_profit():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("crop_profit.html")

# Government Schemes & Subsidies
@app.route("/farmer/schemes")
def schemes():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("schemes.html")

# Logout
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))

# Labour Management
@app.route("/admin/labour", methods=["GET", "POST"])
def labour_management():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form["labour_name"]
        phone = request.form["phone"]
        work_type = request.form["work_type"]
        wage = request.form["wage"]

        cursor.execute("""
            INSERT INTO labour
            (labour_name, phone, work_type, wage)
            VALUES (%s, %s, %s, %s)
        """, (name, phone, work_type, wage))

        conn.commit()

        cursor.close()
        conn.close()

        return redirect(url_for("labour_management"))

    cursor.execute("SELECT * FROM labour")
    labours = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("labour.html", labours=labours)

# Buyer Requests
@app.route("/buyer-requests")
def buyer_requests():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return redirect(url_for("login"))

    return render_template("buyer_requests.html")


if __name__ == "__main__":
    app.run(debug=True)

