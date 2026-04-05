from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "supersecretkey"
DB = "complaints.db"

# Initialize DB and default admin
def init_db():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    # Add default admin if not exists
    cursor.execute("SELECT * FROM admin WHERE username='admin'")
    if not cursor.fetchone():
        hashed = generate_password_hash("admin123", method='pbkdf2:sha256')
        cursor.execute("INSERT INTO admin (username,password) VALUES (?,?)", ('admin', hashed))
    conn.commit()
    conn.close()

init_db()

# Anonymous complaint form
@app.route('/', methods=['GET','POST'])
def add_complaint():
    if request.method == 'POST':
        category = request.form['category']
        description = request.form['description']
        conn = sqlite3.connect(DB)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO complaints (category, description) VALUES (?,?)", (category, description))
        conn.commit()
        conn.close()
        flash("Complaint submitted successfully! You are fully anonymous.", "success")
        return redirect(url_for('add_complaint'))
    return render_template('add.html')

# Admin login
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect(DB)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM admin WHERE username=?", (username,))
        admin = cursor.fetchone()
        conn.close()
        if admin and check_password_hash(admin[2], password):
            session['admin'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid credentials", "danger")
    return render_template('login.html')

# Admin dashboard
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM complaints ORDER BY date_created DESC")
    complaints = cursor.fetchall()
    conn.close()
    return render_template('admin.html', complaints=complaints)

# Update complaint status
@app.route('/admin/update/<int:id>')
def update_status(id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("UPDATE complaints SET status='Resolved' WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

# Admin logout
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('admin_login'))

if __name__ == "__main__":
    app.run(debug=True)