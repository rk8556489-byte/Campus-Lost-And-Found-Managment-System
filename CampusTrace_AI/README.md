# CampusTrace AI
**Intelligent Campus Lost & Found Management System with Data Analytics Using Python**

A COMP-212 Programming for AI semester project implemented as a Python desktop application.

## Features
- Student and administrator demo login
- Lost and found item reporting with optional item-picture upload
- SQLite record storage
- Search and record management
- Explainable matching using text, category, location and date; uploaded pictures also contribute visual similarity when both reports include images
- Admin verification of potential matches
- NumPy/Pandas analytics
- Matplotlib charts
- CSV export

## Requirements
- Python 3.10 or newer recommended
- Tkinter (usually included with standard Python installations)
- Packages in `requirements.txt`

## Installation
Open a terminal in the project folder and run:

```bash
python -m pip install -r requirements.txt
python main.py
```

On some systems, use `python3` instead of `python`.

## Demo login
- Administrator: `admin` / `admin123`
- Student: `student` / `student123`

These are demonstration credentials only. Do not use these passwords for a real deployment.

## First run
1. Run `python main.py`.
2. Sign in with the administrator demo account.
3. Select **Load demo data** at the bottom of the application.
4. Open **AI Matching** and click **Run matching**.
5. Review candidates and verify a match as administrator.
6. Open **Analytics** to view category and location charts.

The database is created automatically at `data/campustrace.db`.

## Matching method
The matching engine uses a transparent weighted score:

`Text score = 0.40 × Description + 0.25 × Category + 0.25 × Location + 0.10 × Date`\n\nWhen both reports contain readable pictures, the final score is `0.85 × Text score + 0.15 × Image similarity`. Image similarity compares resized RGB pictures. If either report has no usable image, the original text/metadata score is used.

Description similarity uses Jaccard similarity over normalized keywords. Date proximity decreases with the number of days between report dates. The resulting score is a candidate-ranking aid, not proof that two reports describe the same physical object. An administrator must independently verify a match.

## Project modules
- `main.py`: application entry point
- `gui.py`: Tkinter interface and workflows
- `models.py`: OOP item models
- `database.py`: SQLite database operations
- `matching.py`: text processing and matching algorithm
- `analytics.py`: Pandas and NumPy analysis
- `sample_data.py`: demonstration records

## Course concept mapping
- Fundamentals: variables, operators, conditionals, loops, strings
- Collections: lists, dictionaries, sets
- Functions: reusable functions and parameters
- Exception handling: invalid dates, database and file errors
- OOP: classes, dataclasses, inheritance and overridden methods
- File handling: CSV export and SQLite persistence
- NumPy: numerical summaries
- Pandas: DataFrame construction, grouping and value counts
- Matplotlib: bar-chart visualizations

## Important academic note
The matching component is a rule-based intelligent algorithm, not a trained machine-learning model. Explain this honestly in your report and viva. The application is a learning prototype and should use fictional/sample contact details for demonstrations.

## Suggested group responsibilities
1. OOP, user and record/database modules
2. Text processing and matching algorithm
3. Tkinter interface, analytics and charts

All members should understand the complete application and participate in integration and testing.

## Limitations and future improvements
- Demo login uses plain-text sample credentials; production software needs password hashing and stronger access controls.
- Picture matching is a lightweight visual similarity heuristic, not a trained image-recognition model. Similar-looking objects can be different items, so all matches still require human verification.
- Notifications, QR codes, image uploads and deployment can be added as future work.


## Interface
Sidebar navigation, a luggage-tag visual theme, dashboard with latest reports, picture previews, live search and filters, side-by-side match comparison and horizontal analytics charts.
