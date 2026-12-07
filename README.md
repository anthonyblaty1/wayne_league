# Wayne Sports League Management System

## 1. Project Overview

**Wayne Sports League** is a web-based football league management system developed using Python and Flask. It provides a centralized platform for managing football clubs, players, fixtures, match results, league standings, news and match reports.

The application is designed with two types of access:

- **Public visitors:** Can browse league information without creating an account or logging in.
- **Administrator:** Can securely log in to manage clubs, players, matches, news and match reports.

The system uses an SQLite database for persistent data storage and follows a modular application structure to separate web routes, business logic, database operations and design patterns.

## 2. Main Objectives

The main objectives of the project are to:

1. Provide an accessible online platform for displaying football league information.
2. Maintain records of participating football clubs and their players.
3. Manage match fixtures, venues, schedules and results.
4. Automatically calculate league standings from completed matches.
5. Allow administrators to publish and manage league news.
6. Provide a reporting facility for recording and tracking match-related reports.
7. Protect administrative functions through authentication and authorization.
8. Apply appropriate software engineering principles and object-oriented design patterns.
9. Provide automated tests to verify application functionality and reliability.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.15.2 | Main programming language |
| Flask 3.x | Web application framework |
| SQLite | Relational database |
| HTML5 | Page structure |
| CSS3 | Website styling |
| Jinja2 | Server-side HTML templating |
| pytest | Automated testing |
| pytest-cov | Test coverage measurement |
| Ruff | Python code quality and linting |
| Werkzeug | Password hashing and security utilities |

## 4. System Features

### 4.1 Public Website

Visitors can access the website without logging in.

Public functionality includes:

- Homepage displaying league information and highlights.
- Club directory.
- Individual club details.
- Player directory.
- Individual player profiles.
- Match fixtures and results.
- League standings.
- Published league news.
- Health-check endpoint.

### 4.2 Club Management

Administrators can:

- Register new football clubs.
- Edit existing club information.
- Delete clubs.
- Upload club logos.
- Maintain club information, including:
  - Club name.
  - City.
  - Home stadium.
  - Year founded.
  - Club colour.
  - Club logo.

The application uses the fictional clubs and prepared logo images from the Pitchside database.

### 4.3 Player Management

Administrators can:

- Register players.
- Assign players to clubs.
- Edit player details.
- Delete player records.
- Record player positions.
- Maintain jersey numbers.
- Record nationality.
- Update player goal statistics.

Players do not require individual profile images.

### 4.4 Match Management

Administrators can:

- Schedule new matches.
- Select home and away clubs.
- Specify match dates and times.
- Enter match venues.
- Edit match information.
- Record match results.
- Delete matches.

The system prevents a club from being scheduled to play against itself and validates match information.

### 4.5 League Standings

The standings page calculates club performance using completed match results.

The league table includes:

- Position.
- Club.
- Matches played.
- Wins.
- Draws.
- Losses.
- Goals scored.
- Goals conceded.
- Goal difference.
- Points.

The standings are calculated using the standard football scoring system:

- Win: 3 points.
- Draw: 1 point.
- Loss: 0 points.

### 4.6 News Management

Administrators can:

- Publish league news.
- View published articles.
- Delete news articles.

Visitors can read published news without logging in.

### 4.7 Match Reports

The reporting functionality allows administrators to:

- Submit match-related reports.
- View submitted reports.
- Categorize reports.
- Update report statuses.
- Delete reports.

Available report statuses:

- Pending.
- Reviewed.
- Resolved.

Reports are restricted to administrators and are not exposed as a public reporting facility.

### 4.8 Authentication and Access Control

The application provides administrator authentication.

Security features include:

- Username and password authentication.
- Password hashing.
- Session-based authentication.
- Protected administrative routes.
- Role-based access control.
- Logout functionality.

Public visitors do not need an account.

Only administrators can access management functionality.

## 5. Design Patterns

The application implements three software design patterns.

### 5.1 Memento Pattern

**Implementation:** `wayne_league/patterns/memento.py`

The Memento pattern supports saving and restoring previous report states.

The implementation contains:

- `ReportMemento`: Stores an immutable report snapshot.
- `ReportOriginator`: Maintains report state and creates or restores snapshots.
- `EditHistory`: Maintains bounded undo and redo histories.

The pattern supports:

- Saving report snapshots.
- Restoring previous report states.
- Undo operations.
- Redo operations.
- Limiting the number of stored snapshots.
- Clearing redo history when a new checkpoint is created.

### 5.2 Observer Pattern

**Implementation:** `wayne_league/patterns/observer.py`

The Observer pattern provides an event notification mechanism.

The implementation contains:

- `Observer`: Defines the notification interface.
- `EventPublisher`: Manages subscribers and publishes events.
- `AdminNotificationObserver`: Receives and stores notifications.

The pattern supports:

- Observer subscription.
- Observer unsubscription.
- Prevention of duplicate subscriptions.
- Publishing events to multiple observers.
- Storing received notifications.

### 5.3 Strategy Pattern

**Implementation:** `wayne_league/patterns/strategy.py`

The Strategy pattern provides interchangeable report-export methods.

The implementation contains:

- `ExportStrategy`: Defines the export interface.
- `CSVExportStrategy`: Exports records as CSV.
- `JSONExportStrategy`: Exports records as JSON.
- `ExportContext`: Executes the selected export strategy.

The pattern supports switching between CSV and JSON export implementations without changing the export context.

## 6. Project Structure

The project follows a modular Flask application structure.

```text
wayne_league/
│
├── wayne_league/
│   ├── __init__.py
│   ├── web.py
│   ├── repositories.py
│   ├── services.py
│   ├── models.py
│   │
│   ├── patterns/
│   │   ├── __init__.py
│   │   ├── memento.py
│   │   ├── observer.py
│   │   └── strategy.py
│   │
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── teams.html
│   │   ├── team_detail.html
│   │   ├── players.html
│   │   ├── player_detail.html
│   │   ├── matches.html
│   │   ├── match_form.html
│   │   ├── standings.html
│   │   ├── news.html
│   │   ├── reports.html
│   │   ├── login.html
│   │   ├── dashboard.html
│   │   └── ...
│   │
│   └── static/
│       ├── css/
│       ├── js/
│       └── images/
│           └── teams/
│               ├── coastal-rangers.png
│               ├── harbor-united.png
│               ├── northgate-rovers.png
│               ├── riverside-fc.png
│               ├── summit-city.png
│               └── valley-athletic.png
│
├── tests/
│   ├── conftest.py
│   ├── test_management.py
│   ├── test_models.py
│   ├── test_news_reports.py
│   ├── test_patterns.py
│   ├── test_public_auth.py
│   └── test_repositories.py
│
├── instance/
│   └── wayne_league.sqlite3
│
├── requirements.txt
├── pyproject.toml
└── README.md
```

**Note:** The structure above describes the main application components. Some template, static asset and configuration filenames may differ depending on the final project version.

## 7. Installation and Setup

### 7.1 Prerequisites

Ensure the following software is installed:

- Python 3.11 or later.
- pip.
- Windows Command Prompt or PowerShell.
- A web browser.

The project was developed and tested using Python 3.15.2 on Windows.

### 7.2 Open the Project Directory

Open Command Prompt and navigate to the project directory:

```cmd
cd C:\work\wayne_league
```

### 7.3 Create a Virtual Environment

Create the Python virtual environment:

```cmd
python -m venv .venv
```

### 7.4 Activate the Virtual Environment

For Windows Command Prompt:

```cmd
.venv\Scripts\activate
```

After activation, the terminal should display:

```text
(.venv) C:\work\wayne_league>
```

### 7.5 Install Dependencies

Upgrade pip:

```cmd
python -m pip install --upgrade pip
```

Install the project dependencies:

```cmd
pip install -r requirements.txt
```

The main dependencies include:

```text
Flask
pytest
pytest-cov
ruff
```

### 7.6 Configure Administrator Credentials

The application supports environment variables for the initial administrator account.

For Windows Command Prompt, configure:

```cmd
set WAYNE_ADMIN_USERNAME=admin
set WAYNE_ADMIN_PASSWORD=YourSecurePassword123!
```

Replace the example password with a strong password.

These commands apply to the current Command Prompt session. Configure persistent environment variables separately if required.

The initial administrator account is created during database initialization when it does not already exist.

**Important:** Changing the environment variables does not automatically change the password of an administrator account that already exists in the database.

### 7.7 Initialize the Database

The application initializes its SQLite database through its application startup process.

The initialization process creates the necessary tables and performs the configured migrations and initial data seeding.

The database contains records for:

- Administrator accounts.
- Football clubs.
- Players.
- Matches.
- Match reports.
- News articles.
- Application migrations.

Do not delete the existing SQLite database when starting the application if you want to preserve existing league records.

## 8. Running the Application

After activating the virtual environment and installing the dependencies, start the Flask application using the project's configured entry point.

For the current project, run:

```cmd
python -m flask --app wayne_league.web run --debug
```

Open the following address in your browser:

```text
http://127.0.0.1:5000
```

To stop the development server, press:

```text
CTRL + C
```

**Development server warning:** Flask's built-in development server is intended for development and testing. Use a suitable production WSGI server and secure deployment configuration before deploying the application publicly.

## 9. Administrator Access

Navigate to:

```text
http://127.0.0.1:5000/login
```

Enter the administrator username and password configured during initial database setup.

After successful authentication, the administrator can access the management dashboard.

The dashboard provides access to the administrative functions for:

- Clubs.
- Players.
- Matches.
- News.
- Reports.

To log out, use the logout option in the administrative interface.

Public visitors can continue browsing the website without logging in.

## 10. Database Design

The application uses SQLite as its relational database management system.

The main database tables include:

| Table | Description |
|---|---|
| users | Stores administrator and user account records |
| teams | Stores football club information |
| players | Stores player information and club associations |
| matches | Stores fixtures, venues, scores and match status |
| match_reports | Stores administrative match reports |
| news | Stores league news articles |
| app_migrations | Tracks database migrations |

### Database Relationships

- A football club can have multiple players.
- Each player belongs to a football club.
- A match references a home club and an away club.
- A match report records the user who created it.
- User and report relationships are maintained through database foreign keys.

Database constraints help protect data integrity, including restrictions against duplicate player jersey numbers within the same club, negative scores and matches involving the same club.

## 11. Automated Testing

The project uses pytest for automated testing.

The tests cover the main application components:

| Test file | Testing responsibility |
|---|---|
| `test_management.py` | Club, player and match management |
| `test_models.py` | Application data models |
| `test_news_reports.py` | News and report management |
| `test_patterns.py` | Memento, Observer and Strategy patterns |
| `test_public_auth.py` | Public routes and authentication |
| `test_repositories.py` | Database operations and repository functions |
| `conftest.py` | Shared test fixtures and configuration |

### 11.1 Run All Tests

Execute:

```cmd
pytest -v
```

### 11.2 Generate a Coverage Report

Execute:

```cmd
pytest --cov=wayne_league --cov-report=term-missing
```

### 11.3 Check Code Quality

Execute:

```cmd
ruff check wayne_league tests
```

### 11.4 Compile Python Files

Execute:

```cmd
python -m compileall wayne_league tests
```

### 11.5 Testing Results

The latest recorded successful test execution produced the following results:

| Metric | Result |
|---|---:|
| Total tests | 99 |
| Passed tests | 99 |
| Failed tests | 0 |
| Overall code coverage | 82.40% |
| Required minimum coverage | 80% |
| Memento coverage | 100% |
| Observer coverage | 100% |
| Strategy coverage | 100% |
| Repository coverage | 96% |
| Services coverage | 83% |
| Web module coverage | 72% |

**Result:** The project achieved the configured minimum test coverage requirement of 80%.

These figures represent the latest recorded test run and may change when the application or tests are modified.

## 12. Security Considerations

The application incorporates several security measures:

1. Passwords are stored as password hashes rather than plain-text passwords.
2. Administrative routes require authentication.
3. Role-based access control restricts administrative operations.
4. Public users cannot access protected management pages.
5. Database queries use parameterized SQL statements.
6. SQLite foreign-key constraints help maintain relational integrity.
7. Session-based authentication controls access to protected functionality.

### Additional Production Recommendations

Before public deployment:

- Use a strong, randomly generated Flask secret key.
- Configure secure session cookies.
- Enable HTTPS.
- Use a production WSGI server.
- Store administrator credentials securely.
- Add CSRF protection to state-changing forms.
- Validate uploaded image files and impose upload-size limits.
- Back up the SQLite database regularly.
- Avoid committing secrets, production databases or virtual environments to public repositories.

## 13. Troubleshooting

### Problem: Python is not recognized

Check whether Python is installed:

```cmd
python --version
```

If necessary, install Python and enable the option to add it to PATH.

### Problem: Flask module not found

Activate the virtual environment:

```cmd
.venv\Scripts\activate
```

Then reinstall the dependencies:

```cmd
pip install -r requirements.txt
```

### Problem: Port 5000 is already in use

Start Flask on another port:

```cmd
python -m flask --app wayne_league.web run --debug --port 5001
```

Then visit:

```text
http://127.0.0.1:5001
```

### Problem: Administrator login fails

Check that:

- The correct username is being used.
- The correct password is being entered.
- The database has been initialized.
- The administrator account exists in the database.

Remember that changing the administrator environment variables does not change an existing account's password.

### Problem: Club logos are not displayed

Check that the logo files are in the configured team image directory:

```text
wayne_league/static/images/teams/
```

Also verify that the filenames stored in the database match the actual image filenames.

### Problem: Tests fail because of missing dependencies

Run:

```cmd
pip install -r requirements.txt
```

Then execute:

```cmd
pytest -v
```

## 14. Future Improvements

Potential future enhancements include:

- Player statistics dashboards.
- Advanced match and player search.
- CSV and JSON report downloads integrated into the administrative interface.
- Email notifications for administrators.
- Improved reporting and audit history.
- Additional league competition support.
- User-facing match notifications.
- Deployment to a production hosting environment.
- Database backup and restoration tools.

The Memento, Observer and Strategy pattern modules provide foundations for some of these future capabilities.

## 15. Conclusion

Wayne Sports League provides a centralized platform for managing football league operations.

The system combines public access to league information with secure administrative management of clubs, players, matches, news and reports.

The application demonstrates the use of Python, Flask, SQLite, automated testing and established software design patterns.

The latest recorded test execution achieved 99 passing tests and 82.40% overall code coverage, exceeding the project's configured minimum requirement of 80%.

---

**Project Name:** Wayne Sports League Management System  
**Framework:** Flask  
**Programming Language:** Python  
**Database:** SQLite  
**Testing Framework:** pytest  
**Development Environment:** Windows  
**Project Status:** Implemented and tested