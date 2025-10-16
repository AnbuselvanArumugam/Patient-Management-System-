# flask_patient_app/web_app.py

from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user

app = Flask(__name__)
app.config['SECRET_KEY'] = 'a-very-secret-key-that-you-should-change' # Change this!

# --- DATABASE CONFIGURATION ---
db_config = {
    "host": "localhost",
    "user": "dbms",
    "password": "0307",
    "database": "Project"
}

def get_db_connection():
    return mysql.connector.connect(**db_config)

# --- USER AUTHENTICATION SETUP ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' # Redirect to login page if user is not authenticated

class User(UserMixin):
    def __init__(self, id, username, password_hash):
        self.id = id
        self.username = username
        self.password_hash = password_hash

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
    user_data = cursor.fetchone()
    cursor.close()
    conn.close()
    if user_data:
        return User(id=user_data['id'], username=user_data['username'], password_hash=user_data['password_hash'])
    return None

# --- AUTHENTICATION ROUTES ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()

        if user_data and check_password_hash(user_data['password_hash'], password):
            user = User(id=user_data['id'], username=user_data['username'], password_hash=user_data['password_hash'])
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (username, hashed_password))
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.Error as err:
            if err.errno == 1062: # Duplicate entry
                flash('Username already exists.', 'danger')
            else:
                flash('An error occurred. Please try again.', 'danger')
        finally:
            if 'cursor' in locals(): cursor.close()
            if 'conn' in locals() and conn.is_connected(): conn.close()
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

# --- MAIN APPLICATION ROUTES ---

@app.route('/')
@login_required
def index():
    search_query = request.args.get('search', '')
    patients = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        if search_query:
            sql = "SELECT * FROM patients WHERE name LIKE %s OR patient_id LIKE %s ORDER BY patient_id"
            search_term = f"%{search_query}%"
            cursor.execute(sql, (search_term, search_term))
        else:
            cursor.execute("SELECT * FROM patients ORDER BY patient_id")
        patients = cursor.fetchall()
    except mysql.connector.Error as err:
        flash(f'Database Error: {err}', 'danger')
    finally:
        if 'cursor' in locals(): cursor.close()
        if 'conn' in locals() and conn.is_connected(): conn.close()
    return render_template('view_patients.html', patients=patients, search_query=search_query)

@app.route('/patient/<int:patient_id>')
@login_required
def patient_detail(patient_id):
    patient = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM patients WHERE patient_id = %s", (patient_id,))
        patient = cursor.fetchone()
    except mysql.connector.Error as err:
        flash(f'Database Error: {err}', 'danger')
    finally:
        if 'cursor' in locals(): cursor.close()
        if 'conn' in locals() and conn.is_connected(): conn.close()
    
    if not patient:
        flash('Patient not found.', 'danger')
        return redirect(url_for('index'))
    return render_template('patient_detail.html', patient=patient)

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_patient():
    if request.method == 'POST':
        # ... (add patient logic is the same)
        patient_id = request.form['patient_id']
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        diagnosis = request.form['diagnosis']
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = "INSERT INTO patients (patient_id, name, age, gender, diagnosis) VALUES (%s, %s, %s, %s, %s)"
            cursor.execute(sql, (patient_id, name, age, gender, diagnosis))
            conn.commit()
            flash(f'Patient "{name}" added successfully!', 'success')
        except mysql.connector.Error as err:
            flash(f'Database Error: {err}', 'danger')
        finally:
            if 'cursor' in locals(): cursor.close()
            if 'conn' in locals() and conn.is_connected(): conn.close()
        return redirect(url_for('index'))

    return render_template('add_patient.html')

@app.route('/update', methods=['POST'])
@login_required
def update():
    # ... (update logic is the same)
    original_id = request.form['original_id']
    name = request.form['name']
    age = request.form['age']
    gender = request.form['gender']
    diagnosis = request.form['diagnosis']

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        sql = "UPDATE patients SET name=%s, age=%s, gender=%s, diagnosis=%s WHERE patient_id=%s"
        cursor.execute(sql, (name, age, gender, diagnosis, original_id))
        conn.commit()
        flash(f'Patient "{name}" updated successfully!', 'success')
    except mysql.connector.Error as err:
        flash(f'Database Error: {err}', 'danger')
    finally:
        if 'cursor' in locals(): cursor.close()
        if 'conn' in locals() and conn.is_connected(): conn.close()
    return redirect(url_for('index'))

@app.route('/delete/<int:patient_id>')
@login_required
def delete(patient_id):
    # ... (delete logic is the same)
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM patients WHERE patient_id = %s", (patient_id,))
        conn.commit()
        flash('Patient deleted successfully!', 'success')
    except mysql.connector.Error as err:
        flash(f'Database Error: {err}', 'danger')
    finally:
        if 'cursor' in locals(): cursor.close()
        if 'conn' in locals() and conn.is_connected(): conn.close()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
