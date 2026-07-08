# Employee Management System (EMS)

A full-featured HR operations platform built with **Flask + SQLite**.

## Features

| Module | Details |
|---|---|
| **Dashboard** | KPI cards, bar chart (monthly joinings), doughnut chart (dept-wise headcount), recent employees & leaves |
| **Employees** | Add / Edit / Deactivate, search & filter by name/ID/email/dept/status |
| **Excel Import** | Bulk upload `.xlsx`, `.xls`, or `.csv` — auto-detects duplicates within file and against DB |
| **Excel Export** | Download full employee list as Excel |
| **Attendance** | Daily bulk marking (present/absent/late/half-day), check-in/out times |
| **Leave Management** | Apply, approve, reject leave requests with leave-type selection |
| **Departments** | Add / Edit / Delete departments (with employee-count guard) |

## Quick Start

```bash
cd EmployeeManagementSystem
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000** and login with:
- Username: `admin`
- Password: `admin123`

## Excel Import Format

Download the template from the UI or use these columns:

| Column | Required |
|---|---|
| first_name | ✅ |
| last_name | ✅ |
| email | ✅ |
| date_of_joining | ✅ |
| phone | optional |
| gender | optional |
| date_of_birth | optional |
| designation | optional |
| department | optional |
| salary | optional |
| address | optional |
| employee_id | optional (auto-generated if missing) |

### Duplicate Handling

The import engine performs **two-pass duplicate detection**:
1. **Intra-file check** – rows with the same email within the uploaded file (only first occurrence is kept)
2. **Database check** – emails already existing in the database are skipped

A full report is shown after import: added count, duplicate list with row numbers, and any row-level errors.

## Project Structure

```
EmployeeManagementSystem/
├── app.py              # Flask routes & business logic
├── models.py           # SQLAlchemy models
├── database.py         # DB init helper
├── requirements.txt
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── employees.html
    ├── add_employee.html
    ├── edit_employee.html
    ├── attendance.html
    ├── leave.html
    ├── departments.html
    ├── import_employees.html
    └── import_result.html
```
