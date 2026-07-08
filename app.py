import os
import io
import pandas as pd
from datetime import datetime, date, timedelta
from flask import (Flask, render_template, redirect, url_for, flash,
                   request, jsonify, send_file)
from flask_login import (LoginManager, login_user, logout_user,
                         login_required, current_user)
from werkzeug.utils import secure_filename
from database import db, init_db
from models import User, Department, Employee, Attendance, LeaveRequest

# ──────────────────────────────────────────────
# App config
# ──────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'hr-secret-key-2024')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ems.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

init_db(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ──────────────────────────────────────────────
# Seed default admin & departments
# ──────────────────────────────────────────────
def seed_defaults():
    with app.app_context():
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@ems.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)

        default_depts = ['Engineering', 'Human Resources', 'Finance',
                         'Marketing', 'Operations', 'Sales']
        for dname in default_depts:
            if not Department.query.filter_by(name=dname).first():
                db.session.add(Department(name=dname))

        db.session.commit()


# ──────────────────────────────────────────────
# Auth routes
# ──────────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user, remember=request.form.get('remember'))
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))


# ──────────────────────────────────────────────
# Dashboard
# ──────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    total_employees = Employee.query.filter_by(status='active').count()
    total_departments = Department.query.count()
    today = date.today()
    present_today = Attendance.query.filter_by(date=today, status='present').count()
    pending_leaves = LeaveRequest.query.filter_by(status='pending').count()

    # Monthly joinings (last 6 months)
    monthly_data = []
    for i in range(5, -1, -1):
        m = today.replace(day=1) - timedelta(days=i * 30)
        count = Employee.query.filter(
            db.extract('year', Employee.date_of_joining) == m.year,
            db.extract('month', Employee.date_of_joining) == m.month
        ).count()
        monthly_data.append({'month': m.strftime('%b %Y'), 'count': count})

    # Dept-wise headcount
    dept_data = db.session.query(
        Department.name,
        db.func.count(Employee.id).label('count')
    ).outerjoin(Employee, (Employee.department_id == Department.id) & (Employee.status == 'active')
    ).group_by(Department.id).all()

    recent_employees = Employee.query.order_by(
        Employee.created_at.desc()).limit(5).all()
    recent_leaves = LeaveRequest.query.order_by(
        LeaveRequest.applied_on.desc()).limit(5).all()

    return render_template('dashboard.html',
                           total_employees=total_employees,
                           total_departments=total_departments,
                           present_today=present_today,
                           pending_leaves=pending_leaves,
                           monthly_data=monthly_data,
                           dept_data=dept_data,
                           recent_employees=recent_employees,
                           recent_leaves=recent_leaves,
                           today=today)


# ──────────────────────────────────────────────
# Employees
# ──────────────────────────────────────────────
@app.route('/employees')
@login_required
def employees():
    search = request.args.get('search', '')
    dept_filter = request.args.get('dept', '')
    status_filter = request.args.get('status', 'active')

    query = Employee.query
    if search:
        query = query.filter(
            db.or_(
                Employee.first_name.ilike(f'%{search}%'),
                Employee.last_name.ilike(f'%{search}%'),
                Employee.employee_id.ilike(f'%{search}%'),
                Employee.email.ilike(f'%{search}%'),
                Employee.designation.ilike(f'%{search}%')
            )
        )
    if dept_filter:
        query = query.filter(Employee.department_id == dept_filter)
    if status_filter:
        query = query.filter(Employee.status == status_filter)

    employees_list = query.order_by(Employee.created_at.desc()).all()
    departments = Department.query.all()
    return render_template('employees.html',
                           employees=employees_list,
                           departments=departments,
                           search=search,
                           dept_filter=dept_filter,
                           status_filter=status_filter)


@app.route('/employees/add', methods=['GET', 'POST'])
@login_required
def add_employee():
    departments = Department.query.all()

    if request.method == 'POST':
        # Generate employee ID
        last_emp = Employee.query.order_by(Employee.id.desc()).first()
        next_id = (last_emp.id + 1) if last_emp else 1
        emp_id = f'EMP{next_id:04d}'

        # Check duplicate email
        if Employee.query.filter_by(email=request.form['email']).first():
            flash('Email already exists.', 'danger')
            return render_template('add_employee.html', departments=departments)

        try:
            emp = Employee(
                employee_id=emp_id,
                first_name=request.form['first_name'].strip(),
                last_name=request.form['last_name'].strip(),
                email=request.form['email'].strip().lower(),
                phone=request.form.get('phone', ''),
                gender=request.form.get('gender', ''),
                date_of_birth=datetime.strptime(
                    request.form['date_of_birth'], '%Y-%m-%d').date()
                if request.form.get('date_of_birth') else None,
                date_of_joining=datetime.strptime(
                    request.form['date_of_joining'], '%Y-%m-%d').date(),
                designation=request.form.get('designation', ''),
                department_id=request.form.get('department_id') or None,
                salary=float(request.form.get('salary', 0)),
                address=request.form.get('address', ''),
                status='active'
            )
            db.session.add(emp)
            db.session.commit()
            flash(f'Employee {emp.full_name} added successfully!', 'success')
            return redirect(url_for('employees'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding employee: {str(e)}', 'danger')

    return render_template('add_employee.html', departments=departments)


@app.route('/employees/edit/<int:emp_id>', methods=['GET', 'POST'])
@login_required
def edit_employee(emp_id):
    emp = Employee.query.get_or_404(emp_id)
    departments = Department.query.all()

    if request.method == 'POST':
        # Check email duplication (exclude self)
        existing = Employee.query.filter_by(
            email=request.form['email']).first()
        if existing and existing.id != emp.id:
            flash('Email already used by another employee.', 'danger')
            return render_template('edit_employee.html',
                                   emp=emp, departments=departments)

        try:
            emp.first_name = request.form['first_name'].strip()
            emp.last_name = request.form['last_name'].strip()
            emp.email = request.form['email'].strip().lower()
            emp.phone = request.form.get('phone', '')
            emp.gender = request.form.get('gender', '')
            if request.form.get('date_of_birth'):
                emp.date_of_birth = datetime.strptime(
                    request.form['date_of_birth'], '%Y-%m-%d').date()
            emp.date_of_joining = datetime.strptime(
                request.form['date_of_joining'], '%Y-%m-%d').date()
            emp.designation = request.form.get('designation', '')
            emp.department_id = request.form.get('department_id') or None
            emp.salary = float(request.form.get('salary', 0))
            emp.address = request.form.get('address', '')
            emp.status = request.form.get('status', 'active')
            emp.updated_at = datetime.utcnow()
            db.session.commit()
            flash('Employee updated successfully!', 'success')
            return redirect(url_for('employees'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating employee: {str(e)}', 'danger')

    return render_template('edit_employee.html', emp=emp, departments=departments)


@app.route('/employees/delete/<int:emp_id>', methods=['POST'])
@login_required
def delete_employee(emp_id):
    emp = Employee.query.get_or_404(emp_id)
    try:
        emp.status = 'inactive'
        db.session.commit()
        flash(f'Employee {emp.full_name} deactivated.', 'info')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('employees'))


# ──────────────────────────────────────────────
# Excel Import with duplicate detection
# ──────────────────────────────────────────────
@app.route('/employees/import', methods=['GET', 'POST'])
@login_required
def import_employees():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected.', 'danger')
            return redirect(request.url)

        file = request.files['file']
        if file.filename == '':
            flash('No file selected.', 'danger')
            return redirect(request.url)

        allowed = {'xlsx', 'xls', 'csv'}
        ext = file.filename.rsplit('.', 1)[-1].lower()
        if ext not in allowed:
            flash('Only Excel (.xlsx, .xls) and CSV files are allowed.', 'danger')
            return redirect(request.url)

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        try:
            if ext == 'csv':
                df = pd.read_csv(filepath)
            else:
                df = pd.read_excel(filepath)

            df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]

            required_cols = {'first_name', 'last_name', 'email', 'date_of_joining'}
            missing = required_cols - set(df.columns)
            if missing:
                flash(f'Missing columns: {", ".join(missing)}', 'danger')
                return redirect(url_for('import_employees'))

            added, skipped_dup, skipped_err = 0, 0, 0
            duplicates = []
            errors = []

            # Intra-file duplicate check (same email appearing twice in the sheet)
            seen_emails = {}
            for idx, row in df.iterrows():
                email = str(row.get('email', '')).strip().lower()
                if email in seen_emails:
                    duplicates.append({
                        'row': idx + 2,
                        'name': f"{row.get('first_name','')} {row.get('last_name','')}",
                        'email': email,
                        'reason': 'Duplicate within the uploaded file'
                    })
                    skipped_dup += 1
                    continue
                seen_emails[email] = idx

                # DB duplicate check
                if Employee.query.filter_by(email=email).first():
                    duplicates.append({
                        'row': idx + 2,
                        'name': f"{row.get('first_name','')} {row.get('last_name','')}",
                        'email': email,
                        'reason': 'Email already exists in database'
                    })
                    skipped_dup += 1
                    continue

                # Parse and insert
                try:
                    last_emp = Employee.query.order_by(Employee.id.desc()).first()
                    next_id = (last_emp.id + 1) if last_emp else 1
                    emp_id_str = row.get('employee_id', f'EMP{next_id:04d}')

                    # Resolve department
                    dept_id = None
                    dept_name = str(row.get('department', '')).strip()
                    if dept_name:
                        dept = Department.query.filter(
                            Department.name.ilike(dept_name)).first()
                        if not dept:
                            dept = Department(name=dept_name)
                            db.session.add(dept)
                            db.session.flush()
                        dept_id = dept.id

                    doj = pd.to_datetime(
                        row.get('date_of_joining')).date()
                    dob = None
                    if pd.notna(row.get('date_of_birth', None)):
                        dob = pd.to_datetime(row['date_of_birth']).date()

                    emp = Employee(
                        employee_id=str(emp_id_str),
                        first_name=str(row['first_name']).strip(),
                        last_name=str(row['last_name']).strip(),
                        email=email,
                        phone=str(row.get('phone', '')),
                        gender=str(row.get('gender', '')),
                        date_of_birth=dob,
                        date_of_joining=doj,
                        designation=str(row.get('designation', '')),
                        department_id=dept_id,
                        salary=float(row.get('salary', 0) or 0),
                        address=str(row.get('address', '')),
                        status='active'
                    )
                    db.session.add(emp)
                    db.session.flush()
                    added += 1
                except Exception as row_err:
                    db.session.rollback()
                    errors.append({'row': idx + 2, 'error': str(row_err)})
                    skipped_err += 1

            db.session.commit()
            os.remove(filepath)

            flash(f'Import complete: {added} added, {skipped_dup} duplicates skipped, '
                  f'{skipped_err} errors.', 'success' if added else 'warning')

            return render_template('import_result.html',
                                   added=added,
                                   duplicates=duplicates,
                                   errors=errors,
                                   skipped_dup=skipped_dup,
                                   skipped_err=skipped_err)

        except Exception as e:
            db.session.rollback()
            flash(f'Failed to process file: {str(e)}', 'danger')
            return redirect(url_for('import_employees'))

    return render_template('import_employees.html')


@app.route('/employees/download-template')
@login_required
def download_template():
    df = pd.DataFrame(columns=[
        'first_name', 'last_name', 'email', 'phone', 'gender',
        'date_of_birth', 'date_of_joining', 'designation',
        'department', 'salary', 'address'
    ])
    # Sample row
    df.loc[0] = ['John', 'Doe', 'john.doe@example.com', '9876543210',
                 'Male', '1990-01-15', '2024-01-01',
                 'Software Engineer', 'Engineering', 75000, '123 Main St']

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Employees')
    output.seek(0)

    return send_file(output,
                     download_name='employee_import_template.xlsx',
                     as_attachment=True,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


# ──────────────────────────────────────────────
# Attendance
# ──────────────────────────────────────────────
@app.route('/attendance', methods=['GET', 'POST'])
@login_required
def attendance():
    today = date.today()
    sel_date = request.args.get('date', today.strftime('%Y-%m-%d'))
    try:
        sel_date_obj = datetime.strptime(sel_date, '%Y-%m-%d').date()
    except ValueError:
        sel_date_obj = today

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'mark':
            emp_id = request.form.get('employee_id')
            att_date = request.form.get('date')
            status = request.form.get('status', 'present')
            check_in = request.form.get('check_in') or None
            check_out = request.form.get('check_out') or None
            remarks = request.form.get('remarks', '')

            existing = Attendance.query.filter_by(
                employee_id=emp_id, date=att_date).first()
            if existing:
                existing.status = status
                existing.check_in = check_in
                existing.check_out = check_out
                existing.remarks = remarks
            else:
                att = Attendance(
                    employee_id=emp_id,
                    date=att_date,
                    status=status,
                    check_in=check_in,
                    check_out=check_out,
                    remarks=remarks
                )
                db.session.add(att)
            db.session.commit()
            flash('Attendance marked.', 'success')

        elif action == 'bulk':
            records = request.form.getlist('emp_ids')
            statuses = request.form.getlist('statuses')
            att_date = request.form.get('bulk_date', today.strftime('%Y-%m-%d'))
            for emp_id, status in zip(records, statuses):
                existing = Attendance.query.filter_by(
                    employee_id=emp_id, date=att_date).first()
                if existing:
                    existing.status = status
                else:
                    db.session.add(Attendance(
                        employee_id=emp_id,
                        date=att_date,
                        status=status
                    ))
            db.session.commit()
            flash('Bulk attendance saved.', 'success')

        return redirect(url_for('attendance', date=sel_date))

    active_employees = Employee.query.filter_by(status='active').all()
    attendance_map = {
        a.employee_id: a
        for a in Attendance.query.filter_by(date=sel_date_obj).all()
    }
    summary = {
        'present': sum(1 for a in attendance_map.values() if a.status == 'present'),
        'absent': sum(1 for a in attendance_map.values() if a.status == 'absent'),
        'late': sum(1 for a in attendance_map.values() if a.status == 'late'),
        'half_day': sum(1 for a in attendance_map.values() if a.status == 'half-day'),
    }
    return render_template('attendance.html',
                           employees=active_employees,
                           attendance_map=attendance_map,
                           sel_date=sel_date,
                           sel_date_obj=sel_date_obj,
                           summary=summary,
                           today=today)


# ──────────────────────────────────────────────
# Leave Management
# ──────────────────────────────────────────────
@app.route('/leave', methods=['GET', 'POST'])
@login_required
def leave():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'apply':
            from_date = datetime.strptime(
                request.form['from_date'], '%Y-%m-%d').date()
            to_date = datetime.strptime(
                request.form['to_date'], '%Y-%m-%d').date()
            days = (to_date - from_date).days + 1
            lr = LeaveRequest(
                employee_id=request.form['employee_id'],
                leave_type=request.form['leave_type'],
                from_date=from_date,
                to_date=to_date,
                days=days,
                reason=request.form.get('reason', ''),
                status='pending'
            )
            db.session.add(lr)
            db.session.commit()
            flash('Leave request submitted.', 'success')

        elif action == 'approve':
            lr = LeaveRequest.query.get_or_404(request.form['leave_id'])
            lr.status = 'approved'
            lr.reviewed_by = current_user.username
            lr.reviewed_on = datetime.utcnow()
            db.session.commit()
            flash('Leave approved.', 'success')

        elif action == 'reject':
            lr = LeaveRequest.query.get_or_404(request.form['leave_id'])
            lr.status = 'rejected'
            lr.reviewed_by = current_user.username
            lr.reviewed_on = datetime.utcnow()
            db.session.commit()
            flash('Leave rejected.', 'info')

        return redirect(url_for('leave'))

    status_filter = request.args.get('status', '')
    query = LeaveRequest.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    leaves = query.order_by(LeaveRequest.applied_on.desc()).all()
    employees = Employee.query.filter_by(status='active').all()

    return render_template('leave.html',
                           leaves=leaves,
                           employees=employees,
                           status_filter=status_filter)


# ──────────────────────────────────────────────
# Departments
# ──────────────────────────────────────────────
@app.route('/departments', methods=['GET', 'POST'])
@login_required
def departments():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add':
            name = request.form['name'].strip()
            if Department.query.filter_by(name=name).first():
                flash('Department already exists.', 'danger')
            else:
                db.session.add(Department(
                    name=name,
                    description=request.form.get('description', '')
                ))
                db.session.commit()
                flash('Department added.', 'success')

        elif action == 'edit':
            dept = Department.query.get_or_404(request.form['dept_id'])
            dept.name = request.form['name'].strip()
            dept.description = request.form.get('description', '')
            db.session.commit()
            flash('Department updated.', 'success')

        elif action == 'delete':
            dept = Department.query.get_or_404(request.form['dept_id'])
            if dept.employees:
                flash('Cannot delete department with employees.', 'danger')
            else:
                db.session.delete(dept)
                db.session.commit()
                flash('Department deleted.', 'info')

        return redirect(url_for('departments'))

    depts = Department.query.all()
    dept_counts = {d.id: Employee.query.filter_by(
        department_id=d.id, status='active').count() for d in depts}
    return render_template('departments.html', depts=depts, dept_counts=dept_counts)


# ──────────────────────────────────────────────
# Reports / Export
# ──────────────────────────────────────────────
@app.route('/reports/export-employees')
@login_required
def export_employees():
    employees_list = Employee.query.all()
    data = []
    for e in employees_list:
        data.append({
            'Employee ID': e.employee_id,
            'First Name': e.first_name,
            'Last Name': e.last_name,
            'Email': e.email,
            'Phone': e.phone,
            'Gender': e.gender,
            'Date of Birth': e.date_of_birth,
            'Date of Joining': e.date_of_joining,
            'Designation': e.designation,
            'Department': e.department.name if e.department else '',
            'Salary': e.salary,
            'Status': e.status,
            'Address': e.address
        })
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Employees')
    output.seek(0)
    return send_file(output,
                     download_name=f'employees_{date.today()}.xlsx',
                     as_attachment=True,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


# ──────────────────────────────────────────────
# API helpers (JSON)
# ──────────────────────────────────────────────
@app.route('/api/employee/<int:emp_id>')
@login_required
def api_employee(emp_id):
    emp = Employee.query.get_or_404(emp_id)
    return jsonify({
        'id': emp.id,
        'employee_id': emp.employee_id,
        'full_name': emp.full_name,
        'email': emp.email,
        'department': emp.department.name if emp.department else '',
        'designation': emp.designation,
        'status': emp.status
    })


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_defaults()
    app.run(debug=True, port=5000)
