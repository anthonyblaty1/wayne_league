
"""Flask application factory and routes for Wayne Sports League."""

import os
import re
import sqlite3
import uuid
from datetime import datetime

from flask import (
    Flask,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.utils import secure_filename

from wayne_league.models import SUPPORTED_SPORTS
from wayne_league.repositories import (
    close_db,
    create_match,
    create_news,
    create_player,
    create_report,
    create_team,
    create_user,
    delete_news,
    delete_report,
    get_db,
    get_matches,
    get_news,
    get_players,
    get_reports,
    get_standings,
    get_team_by_id,
    get_teams,
    get_user_by_id,
    get_user_by_username,
    init_db,
    update_match_result,
    update_report_status,
)
from wayne_league.services import (
    admin_required,
    authenticate_user,
    edit_report_photos,
    export_reports,
    get_current_user,
    get_report_history,
    login_required,
    login_user,
    logout_user,
    redo_report_edit,
    undo_report_edit,
)

has context menu
)

ALLOWED_LOGO_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
VALID_POSITIONS = {"Goalkeeper", "Defender", "Midfielder", "Forward"}
VALID_REPORT_STATUSES = {"pending", "reviewed", "resolved"}


def allowed_logo(filename):
    """Check whether an uploaded club logo has an allowed extension."""
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_LOGO_EXTENSIONS
    )


def save_team_logo(file):
    """Save a club logo and return its static-relative path."""
    if not file or not file.filename:
        return None

    if not allowed_logo(file.filename):
        raise ValueError("Upload a PNG, JPG, JPEG, or WEBP logo.")

    original_name = secure_filename(file.filename)
    extension = original_name.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{extension}"

    upload_folder = os.path.join(
        current_app.static_folder,
        "images",
        "teams",
    )
    os.makedirs(upload_folder, exist_ok=True)

    file.save(os.path.join(upload_folder, filename))

    return f"images/teams/{filename}"


def delete_team_logo(logo_path):
    """Delete an uploaded logo without deleting unrelated static assets."""
    if not logo_path or not logo_path.startswith("images/teams/"):
        return

    filename = os.path.basename(logo_path)
    path = os.path.join(
        current_app.static_folder,
        "images",
        "teams",
        filename,
    )

    if os.path.isfile(path):
        os.remove(path)



def validate_team_form():
    """Validate and return submitted club details."""
    name = request.form.get("name", "").strip()
    city = request.form.get("city", "").strip()
    stadium = request.form.get("stadium", "").strip()
    founded_text = request.form.get("founded", "").strip()
    colour = request.form.get("colour", "#0E3B2C").strip()
    sport = request.form.get("sport", "Football").strip()

    if not all((name, city, stadium, founded_text)):
        raise ValueError("Complete all club fields.")

    founded = int(founded_text)

    if founded < 1800 or founded > datetime.now().year:
        raise ValueError("Enter a valid founding year.")

    if len(colour) != 7 or not colour.startswith("#"):
        raise ValueError("Enter a valid hexadecimal club colour.")

    if sport not in SUPPORTED_SPORTS:
        raise ValueError("Select a valid sport.")

    return name, city, stadium, founded, colour, sport


def validate_player_form():
    """Validate and return submitted player details."""
    team_id = int(request.form.get("team_id", ""))
    name = request.form.get("name", "").strip()
    position = request.form.get("position", "").strip()
    jersey_number = int(request.form.get("jersey_number", ""))
    nationality = request.form.get("nationality", "").strip()
    goals = int(request.form.get("goals", "0"))

    if not all((name, position, nationality)):
        raise ValueError("Complete all player fields.")

    if position not in VALID_POSITIONS:
        raise ValueError("Select a valid playing position.")

    if not 0 <= jersey_number <= 99:
        raise ValueError("Jersey number must be between 0 and 99.")

    if goals < 0:
        raise ValueError("Goals cannot be negative.")

    team_ids = {team["id"] for team in get_teams()}

    if team_id not in team_ids:
        raise ValueError("Select a valid club.")

    return team_id, name, position, jersey_number, nationality, goals


def create_app(test_config=None):
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="../templates",
        static_folder="../static",
    )

    app.config.from_mapping(
        SECRET_KEY=os.environ.get(
            "WAYNE_SECRET_KEY",
            "development-only-change-this-secret",
        ),
        DATABASE="wayne_league.sqlite3",
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    )

    if test_config is not None:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    @app.context_processor
    def inject_global_template_data():
        """Make shared template variables available to all pages."""
        return {
            "current_user": get_current_user(),
            "current_year": datetime.now().year,
        }

    # ---------------------------------------------------------
    # PUBLIC WEBSITE
    # ---------------------------------------------------------

    @app.route("/")
    def index():
        """Display the public league homepage."""
        teams = get_teams()

        sport_counts = {
            sport: sum(
                1 for team in teams
                if team["sport"] == sport
            )
            for sport in SUPPORTED_SPORTS
        }

        return render_template(
            "home.html",
            standings=get_standings(),
            matches=get_matches(),
            teams=teams,
            news=get_news(limit=3),
            sports=SUPPORTED_SPORTS,
            sport_counts=sport_counts,
        )

    
    @app.route("/teams")
    def teams():
        """Display clubs with an optional sport filter."""
        selected_sport = request.args.get("sport", "All")

        if selected_sport not in (*SUPPORTED_SPORTS, "All"):
            selected_sport = "All"

        all_teams = get_teams()

        if selected_sport == "All":
            filtered_teams = all_teams
        else:
            filtered_teams = [
                team for team in all_teams
                if team["sport"] == selected_sport
            ]

        return render_template(
            "teams.html",
            teams=filtered_teams,
            sports=SUPPORTED_SPORTS,
            selected_sport=selected_sport,
        )


    @app.route("/teams/<int:team_id>")
    def team_detail(team_id):
        """Display a club and its players."""
        team = get_team_by_id(team_id)

        if team is None:
            abort(404)

        players = [
            player
            for player in get_players()
            if player["team_id"] == team_id
        ]

        return render_template(
            "team_detail.html",
            team=team,
            players=players,
        )

    @app.route("/players")
    def players():
        """Display players with an optional sport filter."""
        selected_sport = request.args.get("sport", "All")

        if selected_sport not in (*SUPPORTED_SPORTS, "All"):
            selected_sport = "All"

        all_players = get_players()

        if selected_sport == "All":
            filtered_players = all_players
        else:
            filtered_players = [
                player for player in all_players
                if player["sport"] == selected_sport
            ]

        return render_template(
            "players.html",
            players=filtered_players,
            teams=get_teams(),
            sports=SUPPORTED_SPORTS,
            selected_sport=selected_sport,
        )

    @app.route("/players/<int:player_id>")
    def player_detail(player_id):
        """Display an individual player's information."""
        db = get_db()
        player = db.execute(
            """
            SELECT players.*, teams.name AS team_name,
                   teams.logo AS team_logo
            FROM players
            JOIN teams ON teams.id = players.team_id
            WHERE players.id = ?
            """,
            (player_id,),
        ).fetchone()

        if player is None:
            abort(404)

        return render_template("player_detail.html", player=player)

    
    @app.route("/matches")
    def matches():
        """Display matches with an optional sport filter."""
        selected_sport = request.args.get("sport", "All")

        if selected_sport not in (*SUPPORTED_SPORTS, "All"):
            selected_sport = "All"

        all_matches = get_matches()

        if selected_sport == "All":
            filtered_matches = all_matches
        else:
            filtered_matches = [
                match for match in all_matches
                if match["sport"] == selected_sport
            ]

        return render_template(
            "matches.html",
            matches=filtered_matches,
            sports=SUPPORTED_SPORTS,
            selected_sport=selected_sport,
        )


    @app.route("/standings")
    def standings():
        """Display the calculated league table for a selected sport."""
        selected_sport = request.args.get("sport", "Football")

        if selected_sport not in SUPPORTED_SPORTS:
            selected_sport = "Football"

        return render_template(
            "standings.html",
            standings=get_standings(selected_sport),
            sports=SUPPORTED_SPORTS,
            selected_sport=selected_sport,
        )

    @app.route("/news")
    def news():
        """Display published league news."""
        return render_template("news.html", news=get_news())

    @app.route("/health")
    def health():
        """Return application health information."""
        return {
            "status": "healthy",
            "application": "Wayne Sports League",
        }

    # ---------------------------------------------------------
    # MEMBER REGISTRATION AND AUTHENTICATION
    # ---------------------------------------------------------

    @app.route("/register", methods=["GET", "POST"])
    def register():
        """Allow visitors to create ordinary member accounts."""
        if request.method == "POST":
            display_name = request.form.get(
                "display_name", ""
            ).strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get(
                "confirm_password", ""
            )

            if not display_name or not email:
                flash("Complete all required fields.", "danger")

            elif len(display_name) > 80:
                flash("Your name must not exceed 80 characters.", "danger")

            elif (
                len(email) > 254
                or not re.fullmatch(
                    r"[^@\s]+@[^@\s]+\.[^@\s]+",
                    email,
                )
            ):
                flash("Enter a valid email address.", "danger")

            elif len(password) < 8 or len(password) > 128:
                flash(
                    "Password must contain between 8 and 128 characters.",
                    "danger",
                )

            elif password != confirm_password:
                flash("Your passwords do not match.", "danger")

            elif get_user_by_username(email):
                flash(
                    "An account with this email address already exists.",
                    "danger",
                )

            else:
                try:
                    user_id = create_user(
                        email,
                        display_name,
                        password,
                    )
                    user = get_user_by_id(user_id)
                    login_user(user)

                    flash(
                        "Your account has been created successfully.",
                        "success",
                    )
                    return redirect(url_for("index"))

                except sqlite3.IntegrityError:
                    flash(
                        "An account with this email address already exists.",
                        "danger",
                    )

        return render_template("register.html")

    @app.route("/member/login", methods=["GET", "POST"])
    def member_login():
        """Authenticate ordinary league members."""
        current_user = get_current_user()

        if current_user:
            if current_user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("index"))

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            user = authenticate_user(email, password)

            if user is None or user["role"] != "user":
                flash(
                    "Invalid member email address or password.",
                    "danger",
                )
            else:
                login_user(user)
                flash("Welcome back!", "success")
                return redirect(url_for("index"))

        return render_template("member_login.html")

    @app.route("/member/logout", methods=["POST"])
    @login_required
    def member_logout():
        """Log out an ordinary league member."""
        user = get_current_user()

        if user["role"] != "user":
            abort(403)

        logout_user()
        flash("You have been logged out.", "success")
        return redirect(url_for("index"))

    # ---------------------------------------------------------
    # ADMINISTRATOR AUTHENTICATION
    # ---------------------------------------------------------

    @app.route("/login", methods=["GET", "POST"])
    def login():
        """Authenticate administrators only."""
        current_user = get_current_user()

        if current_user:
            if current_user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("index"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = authenticate_user(username, password)

            if user is None or user["role"] != "admin":
                flash(
                    "Invalid administrator username or password.",
                    "danger",
                )
            else:
                login_user(user)
                flash("Welcome back, administrator!", "success")
                return redirect(url_for("admin_dashboard"))

        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    @admin_required
    def logout():
        """Log out the administrator."""
        logout_user()
        flash("You have been logged out.", "success")
        return redirect(url_for("index"))

    @app.route("/dashboard")
    @admin_required
    def dashboard():
        """Redirect administrators to the administration dashboard."""
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin")
    @admin_required
    def admin_dashboard():
        """Display the administration overview."""
        return render_template(
            "admin_dashboard.html",
            teams=get_teams(),
            players=get_players(),
            matches=get_matches(),
            reports=get_reports(),
            news=get_news(),
        )

    # ---------------------------------------------------------
    # CLUB MANAGEMENT
    # ---------------------------------------------------------

    @app.route("/teams/new", methods=["GET", "POST"])
    @admin_required
    def team_new():
        """Allow administrators to register clubs."""
        if request.method == "POST":
            logo_path = None

            try:
                name, city, stadium, founded, colour, sport = validate_team_form()
                logo_path = save_team_logo(request.files.get("logo"))

                create_team(
                    name,
                    city,
                    stadium,
                    founded,
                    logo=logo_path,
                    colour=colour,
                    sport=sport,
                )

                flash("Club registered successfully.", "success")
                return redirect(url_for("teams"))

            except ValueError as error:
                if logo_path:
                    delete_team_logo(logo_path)
                flash(str(error), "danger")

            except sqlite3.IntegrityError:
                if logo_path:
                    delete_team_logo(logo_path)
                flash("A club with that name already exists.", "danger")

        return render_template(
            "team_form.html",
            team=None,
            sports=SUPPORTED_SPORTS,
        )

    @app.route("/teams/<int:team_id>/edit", methods=["GET", "POST"])
    @admin_required
    def team_edit(team_id):
        """Allow administrators to edit a club."""
        team = get_team_by_id(team_id)

        if team is None:
            abort(404)

        if request.method == "POST":
            new_logo = None

            try:
                name, city, stadium, founded, colour, sport = validate_team_form()

                if sport != team["sport"]:
                    existing_match = get_db().execute(
                        """
                        SELECT id FROM matches
                        WHERE home_team_id = ? OR away_team_id = ?
                        LIMIT 1
                        """,
                        (team_id, team_id),
                    ).fetchone()

                    if existing_match:
                        raise ValueError(
                            "You cannot change a club's sport after it has scheduled matches."
                        )

                uploaded_file = request.files.get("logo")

                if uploaded_file and uploaded_file.filename:
                    new_logo = save_team_logo(uploaded_file)

                logo = new_logo or team["logo"]

                db = get_db()
                db.execute(
                    """
                    UPDATE teams
                    SET name = ?, city = ?, stadium = ?,
                        founded = ?, logo = ?, colour = ?, sport = ?
                    WHERE id = ?
                    """,
                    (
                        name,
                        city,
                        stadium,
                        founded,
                        logo,
                        colour,
                        sport,
                        team_id,
                    ),
                )
                db.commit()

                if new_logo:
                    delete_team_logo(team["logo"])

                flash("Club details updated.", "success")
                return redirect(url_for("team_detail", team_id=team_id))

            except ValueError as error:
                if new_logo:
                    delete_team_logo(new_logo)
                flash(str(error), "danger")

            except sqlite3.IntegrityError:
                if new_logo:
                    delete_team_logo(new_logo)
                flash("A club with that name already exists.", "danger")

        return render_template(
    "team_form.html",
    team=team,
    sports=SUPPORTED_SPORTS,
)

    @app.route("/teams/<int:team_id>/delete", methods=["POST"])
    @admin_required
    def team_delete(team_id):
        """Allow administrators to delete a club."""
        team = get_team_by_id(team_id)

        if team is None:
            abort(404)

        db = get_db()
        db.execute("DELETE FROM teams WHERE id = ?", (team_id,))
        db.commit()

        delete_team_logo(team["logo"])

        flash("Club deleted successfully.", "success")
        return redirect(url_for("teams"))

    # ---------------------------------------------------------
    # PLAYER MANAGEMENT
    # ---------------------------------------------------------

    @app.route("/players/new", methods=["GET", "POST"])
    @admin_required
    def player_new():
        """Allow administrators to register players."""
        team_list = get_teams()

        if request.method == "POST":
            try:
                (
                    team_id,
                    name,
                    position,
                    jersey_number,
                    nationality,
                    goals,
                ) = validate_player_form()

                create_player(
                    team_id,
                    name,
                    position,
                    jersey_number,
                    nationality,
                    goals=goals,
                )

                flash("Player registered successfully.", "success")
                return redirect(url_for("players"))

            except ValueError as error:
                flash(str(error) or "Enter valid player details.", "danger")

            except sqlite3.IntegrityError:
                flash(
                    "That jersey number is already assigned in the selected club.",
                    "danger",
                )

        return render_template("player_form.html", teams=team_list, player=None)

    @app.route("/players/<int:player_id>/edit", methods=["GET", "POST"])
    @admin_required
    def player_edit(player_id):
        """Allow administrators to edit a player."""
        db = get_db()
        player = db.execute(
            "SELECT * FROM players WHERE id = ?",
            (player_id,),
        ).fetchone()

        if player is None:
            abort(404)

        if request.method == "POST":
            try:
                (
                    team_id,
                    name,
                    position,
                    jersey_number,
                    nationality,
                    goals,
                ) = validate_player_form()

                db.execute(
                    """
                    UPDATE players
                    SET team_id = ?, name = ?, position = ?,
                        jersey_number = ?, nationality = ?, goals = ?
                    WHERE id = ?
                    """,
                    (
                        team_id,
                        name,
                        position,
                        jersey_number,
                        nationality,
                        goals,
                        player_id,
                    ),
                )
                db.commit()

                flash("Player details updated.", "success")
                return redirect(url_for("player_detail", player_id=player_id))

            except ValueError as error:
                flash(str(error), "danger")

            except sqlite3.IntegrityError:
                flash(
                    "That jersey number is already assigned in the selected club.",
                    "danger",
                )

        return render_template(
            "player_form.html",
            teams=get_teams(),
            player=player,
        )

    @app.route("/players/<int:player_id>/delete", methods=["POST"])
    @admin_required
    def player_delete(player_id):
        """Allow administrators to remove a player."""
        db = get_db()
        cursor = db.execute(
            "DELETE FROM players WHERE id = ?",
            (player_id,),
        )
        db.commit()

        if cursor.rowcount == 0:
            abort(404)

        flash("Player deleted successfully.", "success")
        return redirect(url_for("players"))

    # ---------------------------------------------------------
    # MATCH MANAGEMENT
    # ---------------------------------------------------------

    @app.route("/matches/new", methods=["GET", "POST"])
    @admin_required
    def match_new():
        """Allow administrators to schedule matches."""
        team_list = get_teams()

        if len(team_list) < 2:
            flash(
                "Register at least two clubs before scheduling a match.",
                "warning",
            )
            return redirect(url_for("teams"))

        if request.method == "POST":
            try:
                home_team_id = int(request.form.get("home_team_id", ""))
                away_team_id = int(request.form.get("away_team_id", ""))
                match_date = request.form.get("match_date", "").strip()
                venue = request.form.get("venue", "").strip()

                valid_ids = {team["id"] for team in team_list}

                if home_team_id == away_team_id:
                    raise ValueError("A club cannot play against itself.")

                if home_team_id not in valid_ids or away_team_id not in valid_ids:
                    raise ValueError("Select two valid clubs.")

                selected_teams = {
                    team["id"]: team
                    for team in team_list
                }

                if (
                    selected_teams[home_team_id]["sport"]
                    != selected_teams[away_team_id]["sport"]
                ):
                    raise ValueError("Both clubs must belong to the same sport.")

                if not match_date or not venue:
                    raise ValueError("Complete all match fields.")

                datetime.strptime(match_date, "%Y-%m-%dT%H:%M")

                create_match(
                    home_team_id,
                    away_team_id,
                    match_date,
                    venue,
                )

                flash("Match scheduled successfully.", "success")
                return redirect(url_for("matches"))

            except ValueError as error:
                if str(error) == "Both clubs must belong to the same sport.":
                    flash(str(error), "danger")
                else:
                    flash(
                        "Enter a valid date, venue, and two different clubs.",
                        "danger",
                    )

            except sqlite3.IntegrityError:
                flash("The match could not be saved.", "danger")

        return render_template("match_form.html", teams=team_list, match=None)

    @app.route("/matches/<int:match_id>/edit", methods=["GET", "POST"])
    @admin_required
    def match_edit(match_id):
        """Allow administrators to edit a scheduled match."""
        db = get_db()
        match = db.execute(
            "SELECT * FROM matches WHERE id = ?",
            (match_id,),
        ).fetchone()

        if match is None:
            abort(404)

        team_list = get_teams()

        if request.method == "POST":
            try:
                home_team_id = int(request.form.get("home_team_id", ""))
                away_team_id = int(request.form.get("away_team_id", ""))
                match_date = request.form.get("match_date", "").strip()
                venue = request.form.get("venue", "").strip()

                valid_ids = {team["id"] for team in team_list}

                if home_team_id == away_team_id:
                    raise ValueError("A club cannot play against itself.")

                if home_team_id not in valid_ids or away_team_id not in valid_ids:
                    raise ValueError("Select two valid clubs.")

                selected_teams = {
                    team["id"]: team
                    for team in team_list
                }

                if (
                    selected_teams[home_team_id]["sport"]
                    != selected_teams[away_team_id]["sport"]
                ):
                    raise ValueError("Both clubs must belong to the same sport.")

                if not match_date or not venue:
                    raise ValueError("Complete all match fields.")

                datetime.strptime(match_date, "%Y-%m-%dT%H:%M")

                db.execute(
                    """
                    UPDATE matches
                    SET home_team_id = ?, away_team_id = ?,
                        match_date = ?, venue = ?
                    WHERE id = ?
                    """,
                    (
                        home_team_id,
                        away_team_id,
                        match_date,
                        venue,
                        match_id,
                    ),
                )
                db.commit()

                flash("Match details updated.", "success")
                return redirect(url_for("matches"))

            except ValueError as error:
                if str(error) == "Both clubs must belong to the same sport.":
                    flash(str(error), "danger")
                else:
                    flash("Enter valid match details.", "danger")

            except sqlite3.IntegrityError:
                flash("The match could not be updated.", "danger")

        return render_template(
            "match_form.html",
            teams=team_list,
            match=match,
        )

    @app.route("/matches/<int:match_id>/result", methods=["POST"])
    @admin_required
    def match_result(match_id):
        """Record or update a match result."""
        try:
            home_score = int(request.form.get("home_score", ""))
            away_score = int(request.form.get("away_score", ""))

            if home_score < 0 or away_score < 0:
                raise ValueError("Scores cannot be negative.")

            update_match_result(match_id, home_score, away_score)

            flash("Match result recorded successfully.", "success")

        except ValueError as error:
            flash(str(error) or "Enter valid non-negative scores.", "danger")

        return redirect(url_for("matches"))

    @app.route("/matches/<int:match_id>/delete", methods=["POST"])
    @admin_required
    def match_delete(match_id):
        """Allow administrators to delete a match."""
        db = get_db()
        cursor = db.execute(
            "DELETE FROM matches WHERE id = ?",
            (match_id,),
        )
        db.commit()

        if cursor.rowcount == 0:
            abort(404)

        flash("Match deleted successfully.", "success")
        return redirect(url_for("matches"))

    # ---------------------------------------------------------
    # NEWS MANAGEMENT
    # ---------------------------------------------------------

    @app.route("/news/new", methods=["GET", "POST"])
    @admin_required
    def news_new():
        """Allow administrators to publish league news."""
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            body = request.form.get("body", "").strip()

            if not title or not body:
                flash("Enter both a news title and article.", "danger")
            else:
                create_news(title, body)
                flash("News article published successfully.", "success")
                return redirect(url_for("news"))

        return render_template("news_form.html", article=None)

    @app.route("/news/<int:news_id>/delete", methods=["POST"])
    @admin_required
    def news_delete(news_id):
        """Allow administrators to delete a news article."""
        delete_news(news_id)
        flash("News article deleted.", "success")
        return redirect(url_for("news"))

    # ---------------------------------------------------------
    # REPORT MANAGEMENT
    # ---------------------------------------------------------

    @app.route("/reports", methods=["GET", "POST"])
    @admin_required
    def reports():
        """Allow administrators to view and submit reports."""
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            details = request.form.get("details", "").strip()
            category = request.form.get("category", "").strip()

            if not title or not details or not category:
                flash("Complete all report fields.", "danger")
            else:
                create_report(
                    title,
                    details,
                    category,
                    get_current_user()["id"],
                )
                flash("Report submitted successfully.", "success")
                return redirect(url_for("reports"))

        return render_template("reports.html", reports=get_reports())

    @app.route("/reports/export/<file_format>")
    @admin_required
    def report_export(file_format):
        """Export reports using the selected Strategy."""
        if file_format not in {"csv", "json"}:
            abort(400, description="Unsupported export format.")

        content, mime_type = export_reports(file_format)

        return Response(
            content,
            mimetype=mime_type,
            headers={
                "Content-Disposition": f"attachment; filename=reports.{file_format}"
            },
        )
        @app.route("/reports/<int:report_id>/photos", methods=["POST"])
    @admin_required
    def report_photos(report_id):
        try:
            originator, _ = get_report_history(report_id)
            photos = originator.photos
 
            if request.form.get("action") == "remove":
                filename = request.form.get("filename", "")
                if filename in photos:
                    photos.remove(filename)
            else:
                files = request.files.getlist("photos")
 
                for file in files:
                    if not file or not file.filename:
                        continue
 
                    filename = secure_filename(file.filename)
 
                    if not allowed_logo(filename):
                        raise ValueError("Select a valid image file.")
 
                    if file.stream.seek(0, os.SEEK_END) > 5 * 1024 * 1024:
                        raise ValueError("Each photo must be under 5 MB.")
 
                    file.stream.seek(0)
                    filename = f"{uuid.uuid4().hex}_{filename}"
 
                    folder = os.path.join(
                        current_app.instance_path,
                        "report_photos",
                    )
                    os.makedirs(folder, exist_ok=True)
                    file.save(os.path.join(folder, filename))
                    photos.append(filename)
 
            edit_report_photos(report_id, photos)
            flash("Report photos updated.", "success")
 
        except ValueError as error:
            flash(str(error), "danger")
 
        return redirect(url_for("reports"))
 
    @app.route("/reports/<int:report_id>/undo", methods=["POST"])
    @admin_required
    def report_undo(report_id):
        try:
            if undo_report_edit(report_id):
                flash("Report edit undone.", "success")
            else:
                flash("Nothing to undo.", "warning")
        except ValueError as error:
            flash(str(error), "danger")
 
        return redirect(url_for("reports"))
 
    @app.route("/reports/<int:report_id>/redo", methods=["POST"])
    @admin_required
    def report_redo(report_id):
        try:
            if redo_report_edit(report_id):
                flash("Report edit restored.", "success")
            else:
                flash("Nothing to redo.", "warning")
        except ValueError as error:
            flash(str(error), "danger")
 
        return redirect(url_for("reports"))
 
has context menu
    @app.route("/reports/<int:report_id>/status", methods=["POST"])
    @admin_required
    def report_status(report_id):
        """Allow administrators to update a report's status."""
        status = request.form.get("status", "").strip().lower()

        if status not in VALID_REPORT_STATUSES:
            flash("Select a valid report status.", "danger")
        else:
            try:
                update_report_status(report_id, status)
                flash("Report status updated.", "success")
            except ValueError as error:
                flash(str(error), "danger")

        return redirect(url_for("reports"))

    @app.route("/reports/<int:report_id>/delete", methods=["POST"])
    @admin_required
    def report_delete(report_id):
        """Allow administrators to delete reports."""
        try:
            delete_report(report_id)
            flash("Report deleted successfully.", "success")
        except ValueError as error:
            abort(404, description=str(error))

        return redirect(url_for("reports"))

    # ---------------------------------------------------------
    # DATABASE AND APPLICATION INITIALIZATION
    # ---------------------------------------------------------

    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    return app
