
"""SQLite database and repository operations for Wayne Sports League."""

import json
import os
import sqlite3
from pathlib import Path

from flask import current_app, g
from werkzeug.security import generate_password_hash

from .models import SUPPORTED_SPORTS

# ---------------------------------------------------------------------
# Database connection
# ---------------------------------------------------------------------

def get_db() -> sqlite3.Connection:
    """Return the current request's database connection."""
    if "db" not in g:
        database = Path(current_app.config["DATABASE"])

        if not database.is_absolute():
            database = Path(current_app.instance_path) / database

        database.parent.mkdir(parents=True, exist_ok=True)

        g.db = sqlite3.connect(database)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(_error=None) -> None:
    """Close the database connection at the end of the application context."""
    database = g.pop("db", None)

    if database is not None:
        database.close()


# ---------------------------------------------------------------------
# Database initialization and migrations
# ---------------------------------------------------------------------

def init_db() -> None:
    """Create tables, upgrade older schemas and seed the league."""
    db = get_db()

    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
                CHECK(role IN ('admin', 'user')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            city TEXT NOT NULL,
            stadium TEXT NOT NULL,
            founded INTEGER NOT NULL,
            logo TEXT DEFAULT NULL,
            colour TEXT NOT NULL DEFAULT '#0E3B2C',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            position TEXT NOT NULL,
            jersey_number INTEGER NOT NULL,
            nationality TEXT NOT NULL,
            goals INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
            UNIQUE(team_id, jersey_number)
        );

        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            home_team_id INTEGER NOT NULL,
            away_team_id INTEGER NOT NULL,
            match_date TEXT NOT NULL,
            venue TEXT NOT NULL,
            home_score INTEGER,
            away_score INTEGER,
            status TEXT NOT NULL DEFAULT 'scheduled'
                CHECK(status IN ('scheduled', 'completed', 'cancelled')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (home_team_id) REFERENCES teams(id),
            FOREIGN KEY (away_team_id) REFERENCES teams(id),
            CHECK(home_team_id != away_team_id),
            CHECK(home_score IS NULL OR home_score >= 0),
            CHECK(away_score IS NULL OR away_score >= 0)
        );

        CREATE TABLE IF NOT EXISTS match_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            details TEXT NOT NULL,
            category TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending', 'reviewed', 'escalated', 'resolved')),
            created_by INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS app_migrations (
            name TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_players_team
            ON players(team_id);

        CREATE INDEX IF NOT EXISTS idx_matches_date
            ON matches(match_date);

        CREATE INDEX IF NOT EXISTS idx_reports_status
            ON match_reports(status);

        CREATE INDEX IF NOT EXISTS idx_news_created
            ON news(created_at);
    """)

    # Upgrade databases created by earlier versions of this application.
    add_column_if_missing(
        db, "teams", "colour",
        "TEXT NOT NULL DEFAULT '#0E3B2C'"
    )
    add_column_if_missing(
        db, "players", "goals",
        "INTEGER NOT NULL DEFAULT 0"
    )
    add_column_if_missing(
        db, "teams", "sport",
        "TEXT NOT NULL DEFAULT 'Football'"
    )

    add_column_if_missing(
        db, "match_reports", "photos",
        "TEXT NOT NULL DEFAULT '[]'"
    )

    migrate_report_status(db)
    db.execute("""
        CREATE TABLE IF NOT EXISTS report_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (report_id) REFERENCES match_reports(id) ON DELETE CASCADE
        )
    """)

    seed_database(db)
    db.commit()


def migrate_report_status(db: sqlite3.Connection) -> None:
    """Expand the old status constraint without losing reports or photos."""
    schema = db.execute(
        "SELECT sql FROM sqlite_master WHERE name = 'match_reports'"
    ).fetchone()["sql"]
    if "'escalated'" in schema:
        return

    with db:
        db.execute("ALTER TABLE match_reports RENAME TO match_reports_old")
        db.execute("""
            CREATE TABLE match_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                details TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'reviewed', 'escalated', 'resolved')),
                created_by INTEGER NOT NULL REFERENCES users(id),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                photos TEXT NOT NULL DEFAULT '[]'
            )
        """)
        db.execute("""
            INSERT INTO match_reports
                (id, title, details, category, status, created_by,
                 created_at, updated_at, photos)
            SELECT id, title, details, category, status, created_by,
                   created_at, updated_at, photos
            FROM match_reports_old
        """)
        db.execute("DROP TABLE match_reports_old")
        db.execute("CREATE INDEX idx_reports_status ON match_reports(status)")


def add_column_if_missing(
    db: sqlite3.Connection,
    table: str,
    column: str,
    definition: str,
) -> None:
    """Add a database column only when it does not already exist."""
    existing = {
        row["name"]
        for row in db.execute(f"PRAGMA table_info({table})").fetchall()
    }

    if column not in existing:
        db.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )


# ---------------------------------------------------------------------
# Original Pitchside League data
# ---------------------------------------------------------------------

PITCHSIDE_TEAMS = [
    (
        "Riverside FC", "Riverside", "Weir Park", 1921,
        "images/teams/riverside-fc.png", "#1F6FEB",
    ),
    (
        "Harbor United", "Port Haven", "Dockside Arena", 1934,
        "images/teams/harbor-united.png", "#D1342F",
    ),
    (
        "Northgate Rovers", "Northgate", "Gatehouse Ground", 1934,
        "images/teams/northgate-rovers.png", "#7A3FB5",
    ),
    (
        "Summit City", "Summit", "Highline Stadium", 1952,
        "images/teams/summit-city.png", "#0E9AA7",
    ),
    (
        "Valley Athletic", "Eastvale", "The Hollow", 1910,
        "images/teams/valley-athletic.png", "#E08A00",
    ),
    (
        "Coastal Rangers", "Seaview", "Lighthouse Park", 1976,
        "images/teams/coastal-rangers.png", "#2F9E44",
    ),
]


MULTISPORT_TEAMS = [
    # Pickleball
    (
        "Grand Rapids Paddle Club", "Grand Rapids", "To be announced",
        2024, "images/teams/grand-rapids-paddle-club.png",
        "#2563EB", "Pickleball",
    ),
    (
        "Detroit Dinkers", "Detroit", "To be announced",
        2024, "images/teams/detroit-dinkers.png",
        "#DC2626", "Pickleball",
    ),
    (
        "Lansing Pickleball Collective", "Lansing", "To be announced",
        2024, "images/teams/lansing-pickleball-collective.png",
        "#7C3AED", "Pickleball",
    ),

    # Basketball
    (
        "Motor City Hoops", "Detroit", "To be announced",
        2024, "images/teams/motor-city-hoops.png",
        "#DC2626", "Basketball",
    ),
    (
        "Flint Forge Basketball", "Flint", "To be announced",
        2024, "images/teams/flint-forge-basketball.png",
        "#EA580C", "Basketball",
    ),
    (
        "Kalamazoo Comets", "Kalamazoo", "To be announced",
        2024, "images/teams/kalamazoo-comets.png",
        "#7C3AED", "Basketball",
    ),

    # Football
    (
        "Ann Arbor Athletic", "Ann Arbor", "To be announced",
        2024, "images/teams/ann-arbor-athletic.png",
        "#2563EB", "Football",
    ),
    (
        "Traverse City Rangers", "Traverse City", "To be announced",
        2024, "images/teams/traverse-city-rangers.png",
        "#15803D", "Football",
    ),
    (
        "Windsor Lake FC", "Sault Ste. Marie", "To be announced",
        2024, "images/teams/windsor-lake-fc.png",
        "#0E7490", "Football",
    ),

    # Cricket
    (
        "Lakeshore Cricket Club", "Holland", "To be announced",
        2024, "images/teams/lakeshore-cricket-club.png",
        "#15803D", "Cricket",
    ),
    (
        "Capital City Cricket XI", "Lansing", "To be announced",
        2024, "images/teams/capital-city-cricket-xi.png",
        "#1D4ED8", "Cricket",
    ),
    (
        "Great Lakes Strikers", "Muskegon", "To be announced",
        2024, "images/teams/great-lakes-strikers.png",
        "#D97706", "Cricket",
    ),

    # Volleyball
    (
        "Mackinac Volley Club", "Mackinaw City", "To be announced",
        2024, "images/teams/mackinac-volley-club.png",
        "#7C3AED", "Volleyball",
    ),
    (
        "Saginaw Spikers", "Saginaw", "To be announced",
        2024, "images/teams/saginaw-spikers.png",
        "#DC2626", "Volleyball",
    ),
    (
        "Battle Creek Storm", "Battle Creek", "To be announced",
        2024, "images/teams/battle-creek-storm.png",
        "#0E7490", "Volleyball",
    ),
]

PITCHSIDE_PLAYERS = [
    ("Riverside FC", "Daniel Okoye", "Goalkeeper", 1, "Nigeria", 0),
    ("Riverside FC", "Marcus Hale", "Defender", 4, "England", 1),
    ("Riverside FC", "Tomas Ruiz", "Midfielder", 8, "Spain", 3),
    ("Riverside FC", "Kofi Mensah", "Forward", 9, "Ghana", 6),

    ("Harbor United", "Liam Fraser", "Goalkeeper", 1, "Scotland", 0),
    ("Harbor United", "Joao Pires", "Defender", 5, "Portugal", 2),
    ("Harbor United", "Amani Njoroge", "Midfielder", 10, "Kenya", 4),
    ("Harbor United", "Viktor Lind", "Forward", 11, "Sweden", 5),

    ("Northgate Rovers", "Sami Haddad", "Goalkeeper", 13, "Morocco", 0),
    ("Northgate Rovers", "Owen Price", "Defender", 3, "Wales", 0),
    ("Northgate Rovers", "Luca Bianchi", "Midfielder", 6, "Italy", 2),
    ("Northgate Rovers", "Idris Bello", "Forward", 7, "Nigeria", 3),

    ("Summit City", "Hugo Martel", "Goalkeeper", 1, "France", 0),
    ("Summit City", "Ethan Cole", "Defender", 2, "England", 1),
    ("Summit City", "Ravi Menon", "Midfielder", 14, "India", 1),
    ("Summit City", "Pablo Vega", "Forward", 9, "Argentina", 4),

    ("Valley Athletic", "Jonas Weber", "Goalkeeper", 1, "Germany", 0),
    ("Valley Athletic", "Brian Otieno", "Defender", 4, "Kenya", 0),
    ("Valley Athletic", "Mateo Silva", "Midfielder", 8, "Brazil", 2),
    ("Valley Athletic", "Callum Reid", "Forward", 10, "Scotland", 3),

    ("Coastal Rangers", "Yusuf Demir", "Goalkeeper", 1, "Turkey", 0),
    ("Coastal Rangers", "Samuel Boateng", "Defender", 5, "Ghana", 1),
    ("Coastal Rangers", "Felix Arnaud", "Midfielder", 6, "France", 2),
    ("Coastal Rangers", "Chidi Eze", "Forward", 9, "Nigeria", 5),
]


PITCHSIDE_MATCHES = [
    ("Riverside FC", "Harbor United",
     "2026-10-03 15:00:00", "Weir Park", 2, 1),

    ("Northgate Rovers", "Summit City",
     "2026-10-03 17:30:00", "Gatehouse Ground", 0, 0),

    ("Valley Athletic", "Coastal Rangers",
     "2026-10-04 14:00:00", "The Hollow", 1, 3),

    ("Harbor United", "Northgate Rovers",
     "2026-10-10 15:00:00", "Dockside Arena", 2, 2),

    ("Summit City", "Riverside FC",
     "2026-10-11 16:00:00", "Highline Stadium", 1, 2),

    ("Coastal Rangers", "Valley Athletic",
     "2026-10-17 15:00:00", "Lighthouse Park", 2, 0),

    ("Riverside FC", "Northgate Rovers",
     "2026-11-07 15:00:00", "Weir Park", 3, 0),

    ("Harbor United", "Coastal Rangers",
     "2026-11-08 18:00:00", "Dockside Arena", 1, 0),

    ("Summit City", "Harbor United",
     "2026-12-12 15:00:00", "Highline Stadium", None, None),

    ("Valley Athletic", "Riverside FC",
     "2026-12-13 14:00:00", "The Hollow", None, None),

    ("Northgate Rovers", "Coastal Rangers",
     "2026-12-19 17:00:00", "Gatehouse Ground", None, None),
]


PITCHSIDE_NEWS = [
    (
        "Riverside extend lead with a clean win over Northgate",
        "Kofi Mensah scored twice as Riverside FC beat Northgate Rovers "
        "3-0 and moved to the top of the table.",
    ),
    (
        "Harbor United edge Coastal Rangers in a tight one",
        "A single goal from Viktor Lind was enough for Harbor United "
        "to take all three points at Dockside Arena.",
    ),
    (
        "Summit City host Harbor United next weekend",
        "Summit City are still looking for their first win of the season "
        "and welcome Harbor United to Highline Stadium on 12 December.",
    ),
]


def migrate_to_pitchside(db: sqlite3.Connection) -> None:
    """Replace the temporary demo league with the original Pitchside data.

    This migration runs once. Existing users and match reports are retained.
    """
    migration_name = "2026_12_pitchside_league_import"

    already_applied = db.execute(
        "SELECT 1 FROM app_migrations WHERE name = ?",
        (migration_name,),
    ).fetchone()

    if already_applied:
        return

    # All operations below are part of one transaction.
    db.execute("BEGIN IMMEDIATE")

    try:
        # Remove temporary records that reference the old clubs.
        db.execute("DELETE FROM matches")
        db.execute("DELETE FROM players")
        db.execute("DELETE FROM teams")

        # Insert the six original clubs.
        db.executemany(
            """
            INSERT INTO teams
                (name, city, stadium, founded, logo, colour)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            PITCHSIDE_TEAMS,
        )

        team_rows = db.execute(
            "SELECT id, name FROM teams"
        ).fetchall()

        team_ids = {
            row["name"]: row["id"]
            for row in team_rows
        }

        # Insert the 24 original players.
        db.executemany(
            """
            INSERT INTO players
                (team_id, name, position, jersey_number, nationality, goals)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    team_ids[team_name],
                    name,
                    position,
                    jersey_number,
                    nationality,
                    goals,
                )
                for (
                    team_name,
                    name,
                    position,
                    jersey_number,
                    nationality,
                    goals,
                ) in PITCHSIDE_PLAYERS
            ],
        )

        # Insert the eight results and three upcoming fixtures.
        db.executemany(
            """
            INSERT INTO matches
                (
                    home_team_id, away_team_id, match_date, venue,
                    home_score, away_score, status
                )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    team_ids[home],
                    team_ids[away],
                    match_date,
                    venue,
                    home_score,
                    away_score,
                    "completed" if home_score is not None else "scheduled",
                )
                for (
                    home,
                    away,
                    match_date,
                    venue,
                    home_score,
                    away_score,
                ) in PITCHSIDE_MATCHES
            ],
        )

        # Seed the original news only if the news table is empty.
        news_count = db.execute(
            "SELECT COUNT(*) FROM news"
        ).fetchone()[0]

        if news_count == 0:
            db.executemany(
                "INSERT INTO news (title, body) VALUES (?, ?)",
                PITCHSIDE_NEWS,
            )

        db.execute(
            "INSERT INTO app_migrations (name) VALUES (?)",
            (migration_name,),
        )

        db.commit()

    except Exception:
        db.rollback()
        raise



def migrate_multisport_clubs(db: sqlite3.Connection) -> None:
    """Add the 15 additional clubs without changing existing league data."""
    migration_name = "2026_12_multisport_clubs"

    already_applied = db.execute(
        "SELECT 1 FROM app_migrations WHERE name = ?",
        (migration_name,),
    ).fetchone()

    if already_applied:
        return

    db.execute("BEGIN IMMEDIATE")

    try:
        db.executemany(
            """
            INSERT OR IGNORE INTO teams
                (name, city, stadium, founded, logo, colour, sport)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            MULTISPORT_TEAMS,
        )

        db.execute(
            "INSERT INTO app_migrations (name) VALUES (?)",
            (migration_name,),
        )

        db.commit()

    except Exception:
        db.rollback()
        raise


def seed_database(db: sqlite3.Connection) -> None:
    """Create the initial administrator and run the league migration."""
    admin_username = os.getenv("WAYNE_ADMIN_USERNAME", "admin")
    admin_password = os.getenv("WAYNE_ADMIN_PASSWORD", "Admin123!")

    db.execute(
        """
        INSERT OR IGNORE INTO users
            (username, display_name, password_hash, role)
        VALUES (?, ?, ?, 'admin')
        """,
        (
            admin_username,
            "League Administrator",
            generate_password_hash(admin_password),
        ),
    )

    # Commit the administrator insert before starting the migration.
    db.commit()

    migrate_to_pitchside(db)
    migrate_multisport_clubs(db)


# ---------------------------------------------------------------------
# User repository
# ---------------------------------------------------------------------

def get_user_by_username(username: str):
    """Find a user by username."""
    return get_db().execute(
        "SELECT * FROM users WHERE username = ?",
        (username,),
    ).fetchone()


def get_user_by_id(user_id: int):
    """Find a user by ID."""
    return get_db().execute(
        "SELECT id, username, display_name, role FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()


def create_user(
    username: str,
    display_name: str,
    password: str,
    role: str = "user",
) -> int:
    """Create a user account with a securely hashed password."""
    if role not in {"admin", "user"}:
        raise ValueError("Invalid user role.")

    cursor = get_db().execute(
        """
        INSERT INTO users (username, display_name, password_hash, role)
        VALUES (?, ?, ?, ?)
        """,
        (
            username,
            display_name,
            generate_password_hash(password),
            role,
        ),
    )

    get_db().commit()
    return cursor.lastrowid


# ---------------------------------------------------------------------
# Team repository
# ---------------------------------------------------------------------

def get_teams():
    """Return all clubs, including their logos and colours."""
    return get_db().execute(
        "SELECT * FROM teams ORDER BY name"
    ).fetchall()


def get_team_by_id(team_id: int):
    """Return one club by ID."""
    return get_db().execute(
        "SELECT * FROM teams WHERE id = ?",
        (team_id,),
    ).fetchone()


def create_team(
    name: str,
    city: str,
    stadium: str,
    founded: int,
    logo: str | None = None,
    colour: str = "#0E3B2C",
    sport: str = "Football",
) -> int:
    """Register a new club in a supported sport."""
    if sport not in SUPPORTED_SPORTS:
        raise ValueError("Invalid sport selected.")

    cursor = get_db().execute(
        """
        INSERT INTO teams
            (name, city, stadium, founded, logo, colour, sport)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name, city, stadium, founded, logo, colour, sport),
    )

    get_db().commit()
    return cursor.lastrowid

# ---------------------------------------------------------------------
# Player repository
# ---------------------------------------------------------------------

def get_players(team_id=None):
    """Return players, including their club details and goal statistics."""
    if team_id is None:
        return get_db().execute(
            """
            SELECT
                players.*,
                teams.name AS team_name,
                teams.logo AS team_logo,
                teams.colour AS team_colour,
                teams.sport AS sport
            FROM players
            JOIN teams ON players.team_id = teams.id
            ORDER BY players.goals DESC, players.name
            """
        ).fetchall()

    return get_db().execute(
        """
        SELECT
            players.*,
            teams.name AS team_name,
            teams.logo AS team_logo,
            teams.colour AS team_colour
        FROM players
        JOIN teams ON players.team_id = teams.id
        WHERE players.team_id = ?
        ORDER BY players.goals DESC, players.name
        """,
        (team_id,),
    ).fetchall()


def create_player(
    team_id: int,
    name: str,
    position: str,
    jersey_number: int,
    nationality: str,
    goals: int = 0,
) -> int:
    """Register a player with a club."""
    if goals < 0:
        raise ValueError("Goals cannot be negative.")

    cursor = get_db().execute(
        """
        INSERT INTO players
            (team_id, name, position, jersey_number, nationality, goals)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (team_id, name, position, jersey_number, nationality, goals),
    )

    get_db().commit()
    return cursor.lastrowid


# ---------------------------------------------------------------------
# Match repository
# ---------------------------------------------------------------------


def get_matches():
    """Return matches with both club names, logos, colours and sport."""
    return get_db().execute(
        """
        SELECT
            matches.*,
            home.name AS home_team,
            away.name AS away_team,
            home.logo AS home_logo,
            away.logo AS away_logo,
            home.colour AS home_colour,
            away.colour AS away_colour,
            home.sport AS sport
        FROM matches
        JOIN teams AS home ON matches.home_team_id = home.id
        JOIN teams AS away ON matches.away_team_id = away.id
        ORDER BY matches.match_date
        """
    ).fetchall()



def create_match(
    home_team_id: int,
    away_team_id: int,
    match_date: str,
    venue: str,
) -> int:
    """Schedule a match between two different clubs in the same sport."""
    if home_team_id == away_team_id:
        raise ValueError("A team cannot play against itself.")

    teams = get_db().execute(
        """
        SELECT id, sport
        FROM teams
        WHERE id IN (?, ?)
        """,
        (home_team_id, away_team_id),
    ).fetchall()

    if len(teams) != 2:
        raise ValueError("Both selected clubs must exist.")

    sports_by_id = {
        team["id"]: team["sport"]
        for team in teams
    }

    if sports_by_id[home_team_id] != sports_by_id[away_team_id]:
        raise ValueError(
            "Both clubs must belong to the same sport."
        )

    cursor = get_db().execute(
        """
        INSERT INTO matches
            (home_team_id, away_team_id, match_date, venue)
        VALUES (?, ?, ?, ?)
        """,
        (home_team_id, away_team_id, match_date, venue),
    )

    get_db().commit()
    return cursor.lastrowid


def update_match_result(
    match_id: int,
    home_score: int,
    away_score: int,
) -> None:
    """Record the result of a completed match."""
    if home_score < 0 or away_score < 0:
        raise ValueError("Scores cannot be negative.")

    cursor = get_db().execute(
        """
        UPDATE matches
        SET home_score = ?, away_score = ?, status = 'completed'
        WHERE id = ?
        """,
        (home_score, away_score, match_id),
    )

    get_db().commit()

    if cursor.rowcount == 0:
        raise ValueError("Match not found.")


# ---------------------------------------------------------------------
# League standings
# ---------------------------------------------------------------------

def get_standings(sport: str = "Football"):
    """Calculate standings for completed matches in one sport."""
    if sport not in SUPPORTED_SPORTS:
        raise ValueError("Select a valid sport.")

    db = get_db()

    teams = db.execute(
        """
        SELECT id, name, logo, colour
        FROM teams
        WHERE sport = ?
        ORDER BY name
        """,
        (sport,),
    ).fetchall()

    standings = {
        team["id"]: {
            "team_id": team["id"],
            "team": team["name"],
            "logo": team["logo"],
            "colour": team["colour"],
            "played": 0,
            "won": 0,
            "drawn": 0,
            "lost": 0,
            "goals_for": 0,
            "goals_against": 0,
            "points": 0,
        }
        for team in teams
    }

    matches = db.execute(
        """
        SELECT home_team_id, away_team_id, home_score, away_score
        FROM matches
        WHERE status = 'completed'
          AND home_team_id IN (
              SELECT id FROM teams WHERE sport = ?
          )
        """,
        (sport,),
    ).fetchall()

    for match in matches:
        home = standings[match["home_team_id"]]
        away = standings[match["away_team_id"]]

        home_score = match["home_score"]
        away_score = match["away_score"]

        home["played"] += 1
        away["played"] += 1

        home["goals_for"] += home_score
        home["goals_against"] += away_score
        away["goals_for"] += away_score
        away["goals_against"] += home_score

        if home_score > away_score:
            home["won"] += 1
            home["points"] += 3
            away["lost"] += 1

        elif home_score < away_score:
            away["won"] += 1
            away["points"] += 3
            home["lost"] += 1

        else:
            home["drawn"] += 1
            away["drawn"] += 1
            home["points"] += 1
            away["points"] += 1

    results = list(standings.values())

    for team in results:
        team["goal_difference"] = (
            team["goals_for"] - team["goals_against"]
        )

    return sorted(
        results,
        key=lambda team: (
            -team["points"],
            -team["goal_difference"],
            -team["goals_for"],
            team["team"].lower(),
        ),
    )

# ---------------------------------------------------------------------
# News repository
# ---------------------------------------------------------------------

def get_news(limit: int = 50):
    """Return the latest published news stories."""
    limit = max(1, min(int(limit), 100))

    return get_db().execute(
        """
        SELECT * FROM news
        ORDER BY created_at DESC, id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()


def create_news(title: str, body: str) -> int:
    """Publish a news story."""
    cursor = get_db().execute(
        "INSERT INTO news (title, body) VALUES (?, ?)",
        (title, body),
    )

    get_db().commit()
    return cursor.lastrowid


def delete_news(news_id: int) -> None:
    """Delete a news story."""
    cursor = get_db().execute(
        "DELETE FROM news WHERE id = ?",
        (news_id,),
    )

    get_db().commit()

    if cursor.rowcount == 0:
        raise ValueError("News story not found.")


# ---------------------------------------------------------------------
# Match reports
# ---------------------------------------------------------------------

def create_report(
    title: str,
    details: str,
    category: str,
    created_by: int,
) -> int:
    """Submit a match-day report."""
    cursor = get_db().execute(
        """
        INSERT INTO match_reports
            (title, details, category, created_by)
        VALUES (?, ?, ?, ?)
        """,
        (title, details, category, created_by),
    )

    get_db().commit()
    return cursor.lastrowid


def get_reports():
    """Return reports with the submitting user's display name."""
    return get_db().execute(
        """
        SELECT match_reports.*, users.display_name
        FROM match_reports
        JOIN users ON match_reports.created_by = users.id
        ORDER BY match_reports.created_at DESC
        """
    ).fetchall()


def update_report_status(
    report_id: int,
    status: str,
    *,
    previous_status: str | None = None,
    notification: str | None = None,
) -> None:
    """Save status and its notification together in one transaction."""
    if status not in {"pending", "reviewed", "escalated", "resolved"}:
        raise ValueError("Invalid report status.")

    db = get_db()
    with db:
        cursor = db.execute(
            """
            UPDATE match_reports
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND (? IS NULL OR status = ?)
            """,
            (status, report_id, previous_status, previous_status),
        )
        if cursor.rowcount == 0:
            raise ValueError("Report not found or status changed. Refresh and try again.")
        if notification is not None:
            db.execute(
                "INSERT INTO report_notifications (report_id, message) VALUES (?, ?)",
                (report_id, notification),
            )


def get_report_notifications():
    """Return persistent administrator notifications, newest first."""
    return get_db().execute(
        "SELECT * FROM report_notifications ORDER BY id DESC"
    ).fetchall()


def delete_report(report_id: int) -> None:
    """Delete a match report."""
    cursor = get_db().execute(
        "DELETE FROM match_reports WHERE id = ?",
        (report_id,),
    )

    get_db().commit()

    if cursor.rowcount == 0:
        raise ValueError("Report not found.")


def get_report_by_id(report_id: int):
    """Return a report by its ID."""
    return get_db().execute(
        "SELECT * FROM match_reports WHERE id = ?",
        (report_id,),
    ).fetchone()


def get_report_photos(report_id: int) -> list[str]:
    """Return the saved photo filenames for a report."""
    report = get_report_by_id(report_id)
    if report is None:
        raise ValueError("Report not found.")
    return json.loads(report["photos"])


def update_report_photos(report_id: int, photos: list[str]) -> None:
    """Save the report photo list in SQLite."""
    db = get_db()
    cursor = db.execute(
        """
        UPDATE match_reports
        SET photos = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (json.dumps(photos), report_id),
    )
    if cursor.rowcount == 0:
        raise ValueError("Report not found.")
    db.commit()

 

 
