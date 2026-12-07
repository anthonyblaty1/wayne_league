
"""Development entry point for Wayne Sports League."""

from wayne_league.web import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
