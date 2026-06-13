from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session, jsonify
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime, date
import time

# Reused from CS50 Finance problem set
from helpers import apology, login_required, usd

# Configure application
app = Flask(__name__)

# Configure session to use filesystem (instead of signed cookies) - Reused from CS50 Finance problem set
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///money.db")

# Preventing caching of responses - Reused from CS50 Finance problem set
@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


# Adapted from what I wrote in CS50 Finance problem set
@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""

    if request.method == "GET":
        return render_template("register.html")

    else:
        # Taking inputs
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        error = None

        # Check for missing values
        if not username:
            error = "Must provide username."
        elif not password:
            error = "Must provide password."
        elif len(password) < 8:
            error = "Password must be at least 8 characters long."
        elif not confirmation:
            error = "Must provide confirmation."
        elif not confirmation == password:
            error = "Password and confirmation don't match."

        # Check if the user name is already taken
        else:
            rows = db.execute("SELECT * FROM users WHERE username = ?", username)
            if len(rows) != 0:
                error = "Username is already taken."

        if error:
            flash(f"Error 400: {error}")
            return redirect("/register")

        # Log to database

        # Generate the hash of the password
        hash = generate_password_hash(password)
        try:
            # Begin transaction so that if one fails, undo the previous operations - syntax learned from ddb
            db.execute("BEGIN TRANSACTION")

            # Insert the new user into the users table
            db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", username, hash)

            # Log user in
            session["user_id"] = db.execute(
                "SELECT id FROM users WHERE username = ?", username)[0]["id"]

            # Add predefined categories
            db.execute("INSERT INTO users_categories (name, type, user_id) SELECT name, type, ? FROM predefined_categories", session["user_id"])

            # Commit transaction
            db.execute("COMMIT")

            # Redirect user to login
            return redirect("/")

        except Exception as e:
            return apology(f"{e}", 500)


# Adapted from CS50 Finance problem set
@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""

    # Reset session
    session.clear()

    if request.method == "GET":
        return render_template("login.html")

    else:
        # Taking inputs
        username = request.form.get("username")
        password = request.form.get("password")

        error = None

        # Check for missing values
        if not username:
            error = "Must provide username."
        elif not password:
            error = "Must provide password."

        else:
            # Check if username exists
            try:
                rows = db.execute("SELECT * FROM users WHERE username = ?", username)
                print(username)
            except Exception as e:
                return apology(f"{e}", 500)

            if len(rows) != 1:
                error = "Username does not exist."

            # Check if password matches
            elif not check_password_hash(rows[0]["hash"], password):
                error = "Invalid password."

        if error:
            # Since session.clear() also clears the messages, I'll have to use render_template instead of redirect
            flash(error)
            return render_template("login.html")

        # Log user in & Redirect to home
        session["user_id"] = rows[0]["id"]
        return redirect("/")


# Adapted from CS50 Finance problem set
@app.route("/logout")
@login_required
def logout():
    """Log user out"""

    # Reset session
    session.clear()

    # Redirect user to login
    return redirect("/")


@app.route("/")
@login_required
def home():
    """Compare income, expense, and net"""

    # OVERALL
    try:
        overalls = db.execute(""" SELECT input_type, SUM(amount) FROM history
                                WHERE user_id = ?
                                GROUP BY input_type""", session["user_id"])
    except Exception as e:
        return apology(f"{e}", 500)

    inputs = ['Income', 'Expense', 'Net']

    # If no data is available
    if not overalls:
        overalls = []
        print("hi")
        for input in inputs:
            overall = {"input_type": input, "SUM(amount)": 0, "percent": 0}
            overalls.append(overall)
    else:
        inputs.remove('Net')

        # If certain input type isn't available
        if len(overalls) > 0 and len(overalls) < len(inputs):
            for input in inputs:
                # Adapted from (December 18 2024): https://stackoverflow.com/questions/3897499/check-if-value-already-exists-within-list-of-dictionaries-in-python
                if not any(overall["input_type"] == input for overall in overalls):
                    overall = {"input_type": input, "SUM(amount)": 0}
                    overalls.append(overall)

        if len(overalls) == 2:
            # Sort the list - Syntax learned from ddb (December 18, 2024)
            overalls = sorted(overalls, key=lambda x: inputs.index(x["input_type"]))
            # Calculate total
            total = 0
            for overall in overalls:
                total += overall["SUM(amount)"]

        # Net
        net = {"input_type": 'Net',
                "SUM(amount)": overalls[0]["SUM(amount)"] - overalls[1]["SUM(amount)"]}
        overalls.append(net)

        # Percentage of income, expense, and net
        for overall in overalls:
            overall["percent"] = round((overall["SUM(amount)"]/total) * 100, 1)


    # INCOME
    # Sum amount of each category
    try:
        incomes = db.execute("""SELECT users_categories.name, SUM(amount)
                    FROM history JOIN users_categories ON users_categories.id = history.category_id
                    WHERE history.input_type = 'Income' AND history.user_id = ?
                    GROUP BY users_categories.name
                    ORDER BY CAST(SUM(amount) AS REAL) DESC""", session["user_id"])
    except Exception as e:
        return apology(f"{e}", 500)

    # Percentage of each category
    for income in incomes:
        for amount in income.values():
            if amount is None:
                amount = 0
        income["percent"] = round(income["SUM(amount)"] / overalls[0]["SUM(amount)"] * 100, 1)

    # EXPENSE

    # Categories
    # Sum amount of each category
    try:
        expenses = db.execute("""SELECT users_categories.name, SUM(amount)
                    FROM history JOIN users_categories ON users_categories.id = history.category_id
                    WHERE history.input_type = 'Expense' AND history.user_id = ?
                    GROUP BY users_categories.name
                    ORDER BY CAST(SUM(amount) AS REAL) DESC""", session["user_id"])
    except Exception as e:
        return apology(f"{e}", 500)
    # Percentage of each category
    for expense in expenses:
        for amount in expense.values():
            if amount is None:
                amount = 0
        expense["percent"] = round(expense["SUM(amount)"] / overalls[1]["SUM(amount)"] * 100, 1)

    #Expense types
    try:
        expense_types = db.execute("""SELECT expense_type, SUM(amount)
                        FROM history JOIN users_categories
                        ON users_categories.id = history.category_id
                        WHERE history.input_type = 'Expense' AND history.user_id = ?
                        GROUP BY expense_type""", session["user_id"])
    except Exception as e:
        return apology(f"{e}", 500)

    types = ['Need', 'Want', 'Savings']

    # If no data available
    if not expense_types:
        expense_types = []
        for type in types:
            expense_type = {"expense_type": type, "SUM(amount)": 0, "percent": 0}
            expense_types.append(expense_type)
    else:
        # If certain expense type isn't available
        if len(expense_types) != len(types):
            for type in types:
                if not any(expense_type["expense_type"] == type for expense_type in expense_types):
                    expense_type = {"expense_type": type, "SUM(amount)": 0}
                    expense_types.append(expense_type)

        if len(expense_types) == 3:
            # Sort the list
            expense_types = sorted(expense_types, key=lambda x: types.index(x["expense_type"]))
            # Calculate the percentages of each expense_type
            for expense_type in expense_types:
                expense_type["percent"] = round(expense_type["SUM(amount)"] / overalls[1]["SUM(amount)"] * 100, 1)


    # Format each amount to be usd
    for overall in overalls:
        overall["SUM(amount)"] = usd(overall["SUM(amount)"])
    for income in incomes:
        income["SUM(amount)"] = usd(income["SUM(amount)"])
    for expense in expenses:
        expense["SUM(amount)"] = usd(expense["SUM(amount)"])
    for expense_type in expense_types:
        expense_type["SUM(amount)"] = usd(expense_type["SUM(amount)"])

    return render_template("home.html", overalls=overalls, incomes=incomes, expenses=expenses, expense_types=expense_types)


@app.route("/input", methods=["GET", "POST"])
@login_required
def input():
    """ Add input """
    # Invariables of Input types and Expense types
    inputs = ['Income', 'Expense']
    expense_types = ['Need', 'Want', 'Savings']


    if request.method == "GET":
        return render_template("input.html", inputs=inputs, expense_types=expense_types, time=date.today())
    else:
        # Taking inputs
        input = request.form.get("input")
        if input == 'Expense': # Take the value of expense type only if input type is 'Expense'
            expense_type = request.form.get("expense_type")
        else:
            expense_type = None
        category = request.form.get("category")
        amount = request.form.get("amount")
        time = request.form.get("time")

        error = None

        # Check for missing values
        if not input:
            error = "Must provide input type."
        elif input == 'Expense' and not expense_type:
            error = "Must provide expense type."
        elif not category:
            error = "Must provide category."
        elif not amount:
            error = "Must provide amount."
        elif not time:
            error = "Must provide time."

        # Check for invalid input type and/or expense type
        elif input not in inputs:
            error = "Invalid input type."
        elif (input == 'Expense') and (expense_type not in expense_types):
            error = "Invalid expense type."

        # Check for invalid category depending on input type
        else:
            categories = db.execute("SELECT * FROM users_categories WHERE type = ? AND user_id = ?", input, session["user_id"])
            if category not in [category["name"] for category in categories]:
                error = "Invalid category."

        if error:
            flash(f"Error 400: {error}")
            return redirect("/input")

        # Check if amount is valid
        try:
            amount = float(amount)
            if amount < 0:
                raise ValueError("Amount must be positive.")
        except ValueError as e:
            flash(f"Error 400: {e}")
            return redirect("/input")

        # Check for the format of time
        try:
            time = datetime.strptime(time, "%Y-%m-%d")
            ftime = time.strftime("%Y-%m-%d")
        except ValueError:
            error = "Invalid date/Wrong format of date."
            flash(f"Error 400: {error}")
            return redirect("/input")


        #Log to database
        try:
            category_id = db.execute("SELECT * FROM users_categories WHERE name = ? AND user_id = ?", category, session["user_id"])[0]["id"]
            db.execute("INSERT INTO history (user_id, category_id, input_type, expense_type, time, amount) VALUES (?, ?, ?, ?, ?, ?)",
                   session["user_id"], category_id, input, expense_type, ftime, amount)
            flash('Input added successfully.')
        except Exception as e:
            return apology(f"{e}", 500)

        return redirect("/input")



@app.route("/history")
@login_required
def history():
    """Show history"""
    try:
        rows = db.execute("""SELECT history.*, history.id AS history_id, users_categories.*
                        FROM history JOIN users_categories
                        ON users_categories.id = history.category_id
                        WHERE history.user_id = ?
                        ORDER BY history.id DESC""", session["user_id"])
    except Exception as e:
        return apology(f"{e}", 500)

    return render_template("history.html", rows=rows)


# Adapted from what I wrote in CS50 Birthdays problem set
@app.route("/delete", methods=["POST"])
@login_required
def delete():
    """Delete individual row in history"""
    id = request.form.get("id")
    if not id:
        flash(f"Error 400: Missing id")
        return redirect("/history")
    try:
        db.execute("DELETE FROM history WHERE id = ? AND user_id = ?", id, session["user_id"])
        flash(f"Row deleted successfully!")
        return redirect("/history")
    except Exception as e:
        return apology(f"{e}", 500)


@app.route("/account")
@login_required
def account():
    return render_template("account.html")



# Adapted from what I wrote in CS50 Finance problem set
@app.route("/change_password", methods=["GET", "POST"])
@login_required
def change_password():
    """ Change password """
    if request.method == "GET":
        return render_template("change_password.html")
    else:
        # Taking inputs
        old_password = request.form.get("old_password")
        new_password = request.form.get("new_password")
        confirmation = request.form.get("confirmation")

        error = None

        # Check for missing inputs
        if not old_password:
            error = "Must provide old password."
        elif not new_password:
            error = "Must provide new password."
        elif not confirmation:
            error = "Must provide confirmation of password."

        # Check if the new password meets strength requirements
        elif len(new_password) < 8:
            error = "New password must be at least 8 characters long."

        # Check if the confirmation is correct
        elif not confirmation == new_password:
            error = "New password and confirmation don't match."

        # Check if the old password is correct
        else:
            password = db.execute("SELECT * FROM users WHERE id = ?", session["user_id"])
            if not check_password_hash(password[0]["hash"], old_password):
                error = "Invalid old password."


        if error:
            flash(f"Error 400: {error}")
            return redirect("/change_password")


        # Change password
        try:
            db.execute("UPDATE users SET hash = ? WHERE id = ?",
                    generate_password_hash(new_password), session["user_id"])
        except Exception as e:
            return apology(f"{e}", 500)

        flash("Password changed successfully!")
        return redirect("/")


@app.route("/add_categories", methods=["GET", "POST"])
@login_required
def add_categories():
    """ Add categories """
    inputs = ['Income', 'Expense']

    if request.method == "GET":
        return render_template("add_categories.html", inputs=inputs)
    else:
        # Taking inputs
        input = request.form.get("input")
        name = request.form.get("name")

        error = None

        # Checking for missing variables
        if not input:
            error = "Must provide cateogry's input type"
        elif not name:
            error = "Must provide category's name."
        else:
            # Check for duplication in category
            try:
                categories = db.execute("SELECT * FROM users_categories WHERE type = ? AND user_id = ? AND status = 'active'", input, session["user_id"])
            except Exception as e:
                return apology(f"{e}", 500)
            if name in [category["name"] for category in categories]:
                error = "Category already exists."

        if error:
            flash(f"{error}")
            return redirect("/add_categories")

        # Log new category to database
        try:
            db.execute("INSERT INTO users_categories (name, type, user_id) VALUES (?, ?, ?)", name, input, session["user_id"])
            flash("Category added successfuly!")
            return redirect("/add_categories")
        except Exception as e:
            return apology(f"Error 400: {e}", 500)


@app.route("/delete_categories", methods=["GET", "POST"])
@login_required
def delete_categories():
    """ Delete categories """
    inputs = ['Income', 'Expense']

    if request.method == "GET":
        return render_template("delete_categories.html", inputs=inputs)
    else:
        # Taking inputs
        input = request.form.get("input")
        category = request.form.get("category")

        error = None

        # Checking for missing values
        if not input:
            error = "Must provide cateogry's input type"
        elif not category:
            error = "Must provide category's name."

        # Check for invalid category depending on input type
        else:
            categories = db.execute("SELECT * FROM users_categories WHERE type = ? AND user_id = ? AND status = 'active'", input, session["user_id"])
            if category not in [category["name"] for category in categories]:
                error = "Invalid category"

        if error:
            flash(f"Error 400: {error}")
            return redirect("/delete_categories")

        # Log to database
        try:
            # Begin transaction so that if one fails, undo the previous operations - syntax learned from ddb
            db.execute("BEGIN TRANSACTION")

            category_id = db.execute("SELECT * FROM users_categories WHERE name = ? AND user_id = ?", category, session["user_id"])[0]["id"]

            # If also delete history records of this category
            if request.form.get("delete_all_history"):
                # Delete all history of the category
                db.execute("DELETE FROM history WHERE category_id = ? AND user_id = ?", category_id, session["user_id"])
                # Delete from table categories
                db.execute("DELETE FROM users_categories WHERE name = ? AND id = ? AND user_id = ?", category, category_id, session["user_id"])
            else:
                # Change the status of the category to 'inactive'
                db.execute("UPDATE users_categories SET status = 'inactive' WHERE name = ? AND id = ? AND user_id = ?", category, category_id, session["user_id"])

            # Commit transaction
            db.execute("COMMIT")
            flash(f"Category deleted successfully!")
            return redirect("/delete_categories")
        except Exception as e:
            return apology(f"{e}", 500)


@app.route("/change_categories", methods=["GET", "POST"])
@login_required
def change_categories():
    """ Change categories' names """
    inputs = ['Income', 'Expense']
    if request.method == "GET":
        return render_template("change_categories.html", inputs = inputs)
    else:
        # Taking inputs
        input = request.form.get("input")
        old_category = request.form.get("category")
        new_category = request.form.get("new_category")

        error = None

        # Checking for missing values
        if not input:
            error = "Must provide cateogry's input type."
        elif not old_category:
            error = "Must provide category's original name."
        elif not new_category:
            error = "Must provide category's new name."

        else:
            try:
                categories = db.execute("SELECT * FROM users_categories WHERE type = ? AND user_id = ?", input, session["user_id"])
            except Exception as e:
                return apology(f"{e}", 500)
            # Check for invalid category depending on input type
            if old_category not in [category["name"] for category in categories]:
                error = "Invalid original category."
            # Check for duplication in category
            elif new_category in [category["name"] for category in categories]:
                error = "New name for category is already taken."

        if error:
            flash(f"Error 400: {error}")
            return redirect("/change_categories")

        # Log to database
        try:
            db.execute("UPDATE users_categories SET name = ? WHERE name = ? AND user_id = ?", new_category, old_category, session["user_id"])
            flash(f"Category's name updated successfully!")
            return redirect("/change_categories")
        except Exception as e:
            return apology(f"{e}", 500)


@app.route("/integrate_categories", methods=["GET", "POST"])
@login_required
def integrate_categories():
    """ Integrate multiple categories into one """
    inputs = ['Income', 'Expense']
    if request.method == "GET":
        return render_template("integrate_categories.html", inputs=inputs)
    else:
        # Taking inputs
        input = request.form.get("input")
        old_categories = request.form.getlist("old_category")
        new_category = request.form.get("new_category")

        errors = []

        # Checking for missing values
        if not input:
            errors.append("Must provide cateogry's input type.")
        elif not old_categories:
            errors.append("Must select at least one category")
        elif not new_category:
            errors.append("Must provid new category's name.")

        else:
            try:
                categories = db.execute("SELECT * FROM users_categories WHERE type = ? AND user_id = ?", input, session["user_id"])
            except Exception as e:
                return apology(f"{e}", 500)

            # Check for invalid category depending on input type
            for old_category in old_categories:
                if old_category not in [category["name"] for category in categories]:
                    errors.append(f"{old_cateogofy} does not exist.")

            # Check for invalid new name
            if new_category not in old_categories and new_category in [category["name"] for category in categories]:
                errors.append("The new name must not already exist except for those chosen.")

        if errors:
            flash(errors[0])
            return redirect("/integrate_categories")

        # If the new name is one of the old categories
        if new_category in old_categories:
            new_category = f" {new_category} "

        # Log to database
        try:
            # Begin transaction so that if one fails, undo the previous operations - syntax learned from ddb
            db.execute("BEGIN TRANSACTION")

            # Create new category
            db.execute("INSERT INTO users_categories (name, type, user_id) VALUES (?, ?, ?)", new_category, input, session["user_id"])
            new_category_id = db.execute("SELECT * FROM users_categories WHERE name = ? AND user_id = ?", new_category, session["user_id"])[0]["id"]

            for old_category in old_categories:
                # Update history
                old_category_id = db.execute("SELECT * FROM users_categories WHERE name = ? AND user_id = ?", old_category, session["user_id"])[0]["id"]
                db.execute("UPDATE history SET category_id = ? WHERE category_id = ? AND user_id = ?", new_category_id, old_category_id, session["user_id"])

                # Delete all old categories
                db.execute("DELETE FROM users_categories WHERE name = ? AND id = ? AND user_id = ?", old_category, old_category_id, session["user_id"])

            # Commit transaction
            db.execute("COMMIT")

            flash(f"Categories integrated successfully!")
            return redirect("/integrate_categories")

        except Exception as e:
            return apology(f"{e}", 500)


# Adapted from source code, shows3 in CS50 lecture 9
@app.route("/categories")
def categories():
    """ Create dynamic categories based on the input type"""
    input = request.args.get("input")

    if input:
        try:
            categories = db.execute("SELECT * FROM users_categories WHERE type = ? AND user_id = ? AND status = 'active'", input, session["user_id"])
        except Exception as e:
            return apology(f"{e}", 500)
    else:
        categories = []

    return jsonify(categories)


# Adapted from source code, shows3 in CS50 lecture 9
@app.route("/categories_inclusive")
def categories_inclusive():
    """ Create dynamic categories based on the input type with both status (active, inactive)"""
    input = request.args.get("input")

    if input:
        try:
            categories = db.execute("SELECT * FROM users_categories WHERE type = ? AND user_id = ?", input, session["user_id"])
        except Exception as e:
            return apology(f"{e}", 500)
    else:
        categories = []

    return jsonify(categories)
