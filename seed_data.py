"""
Run this once to populate the database with sample data.
  python seed_data.py
"""

from app import app
from database import db
from models import User, Department, Employee, Attendance, LeaveRequest
from datetime import date, timedelta, time
import random

DEPARTMENTS = [
    ("Engineering",     "Software development and infrastructure"),
    ("Human Resources", "Recruitment, payroll and employee welfare"),
    ("Finance",         "Accounting, budgets and financial planning"),
    ("Marketing",       "Brand, campaigns and digital marketing"),
    ("Operations",      "Day-to-day business operations"),
    ("Sales",           "Revenue generation and client management"),
]

EMPLOYEES = [
    # (first, last, email, phone, gender, dob, doj, designation, dept_name, salary)
    ("Aarav",    "Sharma",    "aarav.sharma@ems.com",    "9876543201", "Male",   date(1990, 3, 15), date(2021, 1, 10), "Senior Software Engineer",  "Engineering",     95000),
    ("Priya",    "Nair",      "priya.nair@ems.com",      "9876543202", "Female", date(1993, 7, 22), date(2021, 3, 1),  "HR Manager",                "Human Resources", 82000),
    ("Rohan",    "Verma",     "rohan.verma@ems.com",     "9876543203", "Male",   date(1988, 11, 5), date(2020, 6, 15), "Finance Lead",              "Finance",         90000),
    ("Sneha",    "Iyer",      "sneha.iyer@ems.com",      "9876543204", "Female", date(1995, 2, 28), date(2022, 2, 14), "Marketing Executive",       "Marketing",       65000),
    ("Kiran",    "Patel",     "kiran.patel@ems.com",     "9876543205", "Male",   date(1992, 9, 10), date(2021, 9, 20), "Operations Manager",        "Operations",      87000),
    ("Meera",    "Reddy",     "meera.reddy@ems.com",     "9876543206", "Female", date(1991, 4, 18), date(2020, 11, 5), "Sales Executive",           "Sales",           70000),
    ("Arjun",    "Singh",     "arjun.singh@ems.com",     "9876543207", "Male",   date(1994, 6, 30), date(2022, 5, 1),  "Junior Developer",          "Engineering",     55000),
    ("Divya",    "Menon",     "divya.menon@ems.com",     "9876543208", "Female", date(1996, 1, 12), date(2023, 1, 16), "HR Executive",              "Human Resources", 52000),
    ("Vikram",   "Joshi",     "vikram.joshi@ems.com",    "9876543209", "Male",   date(1987, 8, 25), date(2019, 7, 8),  "Chief Financial Officer",   "Finance",        150000),
    ("Ananya",   "Das",       "ananya.das@ems.com",      "9876543210", "Female", date(1998, 5, 3),  date(2023, 6, 12), "Content Writer",            "Marketing",       45000),
    ("Suresh",   "Kumar",     "suresh.kumar@ems.com",    "9876543211", "Male",   date(1985, 12, 20),date(2018, 3, 1),  "VP Engineering",            "Engineering",    175000),
    ("Lakshmi",  "Pillai",    "lakshmi.pillai@ems.com",  "9876543212", "Female", date(1990, 10, 8), date(2021, 8, 23), "Business Analyst",          "Operations",      72000),
    ("Rahul",    "Gupta",     "rahul.gupta@ems.com",     "9876543213", "Male",   date(1993, 3, 14), date(2022, 4, 4),  "Sales Manager",             "Sales",           88000),
    ("Pooja",    "Shah",      "pooja.shah@ems.com",      "9876543214", "Female", date(1997, 7, 7),  date(2023, 9, 1),  "UI/UX Designer",            "Engineering",     60000),
    ("Nikhil",   "Tiwari",    "nikhil.tiwari@ems.com",   "9876543215", "Male",   date(1989, 2, 11), date(2020, 1, 20), "DevOps Engineer",           "Engineering",     92000),
    ("Kavitha",  "Nambiar",   "kavitha.nambiar@ems.com", "9876543216", "Female", date(1994, 11, 29),date(2022, 7, 11), "Accountant",                "Finance",         58000),
    ("Aditya",   "Rao",       "aditya.rao@ems.com",      "9876543217", "Male",   date(1996, 4, 5),  date(2023, 3, 27), "Digital Marketing Analyst", "Marketing",       50000),
    ("Swathi",   "Bhat",      "swathi.bhat@ems.com",     "9876543218", "Female", date(1991, 6, 17), date(2021, 5, 17), "Operations Executive",      "Operations",      62000),
    ("Manish",   "Chopra",    "manish.chopra@ems.com",   "9876543219", "Male",   date(1986, 9, 22), date(2017, 10, 3), "Senior Sales Manager",      "Sales",          105000),
    ("Ritu",     "Aggarwal",  "ritu.aggarwal@ems.com",   "9876543220", "Female", date(1995, 8, 14), date(2022, 11, 7), "Recruitment Specialist",    "Human Resources", 56000),
]

LEAVE_TYPES = ["sick", "casual", "earned", "unpaid"]
ATT_STATUSES = ["present", "present", "present", "present", "absent", "late", "half-day"]


def seed():
    with app.app_context():
        # ── Clear existing data (keep users & departments skeleton) ──
        LeaveRequest.query.delete()
        Attendance.query.delete()
        Employee.query.delete()
        Department.query.delete()
        db.session.commit()

        # ── Departments ──
        dept_map = {}
        for name, desc in DEPARTMENTS:
            d = Department(name=name, description=desc)
            db.session.add(d)
            db.session.flush()
            dept_map[name] = d.id
        db.session.commit()
        print(f"  ✓ {len(DEPARTMENTS)} departments created")

        # ── Employees ──
        emp_objects = []
        for i, (fn, ln, email, phone, gender, dob, doj, designation, dept, salary) in enumerate(EMPLOYEES, 1):
            emp = Employee(
                employee_id=f"EMP{i:04d}",
                first_name=fn,
                last_name=ln,
                email=email,
                phone=phone,
                gender=gender,
                date_of_birth=dob,
                date_of_joining=doj,
                designation=designation,
                department_id=dept_map[dept],
                salary=salary,
                address=f"{random.randint(1,999)}, Sample Street, Bangalore",
                status="active"
            )
            db.session.add(emp)
            db.session.flush()
            emp_objects.append(emp)
        db.session.commit()
        print(f"  ✓ {len(EMPLOYEES)} employees created")

        # ── Attendance – last 30 days ──
        att_count = 0
        today = date.today()
        for emp in emp_objects:
            for day_offset in range(30, 0, -1):
                att_date = today - timedelta(days=day_offset)
                if att_date.weekday() >= 5:   # skip weekends
                    continue
                status = random.choice(ATT_STATUSES)
                check_in = check_out = None
                if status in ("present", "late", "half-day"):
                    hour_in = 9 if status == "present" else (
                        10 if status == "late" else 9)
                    check_in  = time(hour_in, random.randint(0, 59))
                    check_out = time(18, random.randint(0, 59))
                db.session.add(Attendance(
                    employee_id=emp.id,
                    date=att_date,
                    status=status,
                    check_in=check_in,
                    check_out=check_out
                ))
                att_count += 1
        db.session.commit()
        print(f"  ✓ {att_count} attendance records created (last 30 working days)")

        # ── Leave Requests ──
        leave_count = 0
        statuses_pool = ["approved", "approved", "rejected", "pending"]
        for emp in emp_objects:
            num_leaves = random.randint(1, 3)
            for _ in range(num_leaves):
                start_offset = random.randint(1, 60)
                from_d = today - timedelta(days=start_offset)
                duration = random.randint(1, 5)
                to_d = from_d + timedelta(days=duration - 1)
                db.session.add(LeaveRequest(
                    employee_id=emp.id,
                    leave_type=random.choice(LEAVE_TYPES),
                    from_date=from_d,
                    to_date=to_d,
                    days=duration,
                    reason="Personal reasons",
                    status=random.choice(statuses_pool)
                ))
                leave_count += 1
        db.session.commit()
        print(f"  ✓ {leave_count} leave requests created")

        # ── Ensure admin user exists ──
        if not User.query.filter_by(username="admin").first():
            admin = User(username="admin", email="admin@ems.com", role="admin")
            admin.set_password("admin123")
            db.session.add(admin)
            db.session.commit()
            print("  ✓ Admin user created")
        else:
            print("  ✓ Admin user already exists")

        print("\n✅ Sample data seeded successfully!")
        print("   Login → http://127.0.0.1:5000  |  admin / admin123")


if __name__ == "__main__":
    seed()
