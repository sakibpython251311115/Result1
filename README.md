# Student Management System
## Setup (Windows)
1. Install Python 3.10+ and select **Add Python to PATH**.
2. Extract this ZIP and open its folder in Command Prompt.
3. Run:
   ```cmd
   py -m venv venv
   venv\Scripts\activate
   py -m pip install -r requirements.txt
   py app.py
   ```
4. Open http://127.0.0.1:5000 in your browser.

## Features
Dashboard, student add/search/delete, teacher list, daily attendance, exam setup, subject-wise marks, result calculation, fees and summary reports. SQLite database is created automatically as `students.db`.

## Result grading
The sample percentage-to-GPA scale is inside `app.py` in `gpa()`. Adjust it to your institution's grading policy.

## Important
This is a local educational demo, not production-ready. Add secure login, role permissions, backups, CSRF protection, and proper validation before using real student data.
