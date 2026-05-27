import os
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, session
from flask_sqlalchemy import SQLAlchemy
import qrcode

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_principal_portal'

# ඩේටාබේස් එක hostel.db නමින් සේව් වීම
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'hostel.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ==========================================
# DATABASE MODEL
# ==========================================
class AttendanceLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.String(10), nullable=False)
    staff_name = db.Column(db.String(100), nullable=False) # සර්ගේ නම සේව් වන තීරුව
    duty_name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.String(10), default=datetime.now().strftime('%Y-%m-%d'))
    in_time = db.Column(db.String(20), nullable=True)
    out_time = db.Column(db.String(20), nullable=True)

# ==========================================
# ROUTES
# ==========================================

@app.route('/')
def home():
    return "<h3>Hostel Duty System Online!</h3><p>ප්‍රින්සිපල් පෝටල් එකට යන්න: <a href='/login'>ලොග් වෙන්න</a></p>"

@app.route('/scan')
def scan_qr():
    duty = request.args.get('duty', 'Unknown Duty')
    duty_translations = {
        "Food_Serving": "කෑම බෙදීම (Food Serving)",
        "Wastage_Control": "කෑම විසි කරනවාද බැලීම (Wastage Control)",
        "Water_Management": "වතුර වැසීම (Water Management)",
        "Night_Lights_Off": "රෑට ලයිට් නිවීම (Night Lights Off)"
    }
    display_duty = duty_translations.get(duty, duty)
    return render_template('scan.html', duty=display_duty)

@app.route('/submit_attendance', methods=['POST'])
def submit_attendance():
    data = request.get_json()
    staff_id = data.get('staff_id')
    staff_name = data.get('staff_name') # නම ගන්නවා
    duty_name = data.get('duty')
    
    current_time = datetime.now().strftime('%I:%M %p')
    current_date = datetime.now().strftime('%Y-%m-%d')
    
    # සර් දැනටමත් In-Time දාලද බලනවා
    existing_log = AttendanceLog.query.filter_by(
        staff_id=staff_id, 
        duty_name=duty_name, 
        date=current_date, 
        out_time=None
    ).first()
    
    if existing_log:
        existing_log.out_time = current_time
        db.session.commit()
        return jsonify({
            "success": True, 
            "message": f"සර්, ඔබගේ {duty_name} රාජකාරි නිම වූ වෙලාව (Out-Time) සටහන් විය!",
            "time": current_time
        })
    else:
        new_log = AttendanceLog(
            staff_id=staff_id,
            staff_name=staff_name,
            duty_name=duty_name,
            date=current_date,
            in_time=current_time
        )
        db.session.add(new_log)
        db.session.commit()
        return jsonify({
            "success": True, 
            "message": f"සර්, ඔබගේ {duty_name} රාජකාරි ආරම්භක වෙලාව (In-Time) සටහන් විය!",
            "time": current_time
        })

@app.route('/login')
def login_page():
    return render_template('login.html', error=None)

@app.route('/login_submit', methods=['POST'])
def login_submit():
    username = request.form.get('username')
    password = request.form.get('password')
    
    if username == 'admin' and password == 'principal123':
        session['logged_in'] = True
        return redirect('/principal')
    else:
        return render_template('login.html', error="❌ වැරදි Username හෝ Password!")

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect('/login')

@app.route('/principal')
def principal_dashboard():
    if not session.get('logged_in'):
        return redirect('/login')
    return render_template('dashboard.html')

@app.route('/api/logs')
def get_live_logs():
    if not session.get('logged_in'):
        return jsonify({"error": "Unauthorized"}), 401
        
    current_date = datetime.now().strftime('%Y-%m-%d')
    logs = AttendanceLog.query.filter_by(date=current_date).order_by(AttendanceLog.id.desc()).all()
    
    output = []
    for log in logs:
        status = "On Duty" if log.out_time is None else "Completed"
        output.append({
            "staff_id": log.staff_id,
            "staff_name": log.staff_name,
            "duty_name": log.duty_name,
            "in_time": log.in_time,
            "out_time": log.out_time if log.out_time else "--:--",
            "status": status
        })
    return jsonify(output)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    # Local වලදී විතරක් generate_duty_qrs() රන් කරන්න පුළුවන් නිසා මෙතනින් අයින් කළා
    app.run(debug=True)