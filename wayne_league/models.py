
"""Domain models for Wayne Sports League."""

from dataclasses import dataclass

SUPPORTED_SPORTS = (
    "Pickleball",
    "Basketball",
    "Football",
    "Cricket",
    "Volleyball",
)


@dataclass(frozen=True)
class User:
    """Represents an authenticated league user."""

    id: int
    username: str
    display_name: str
    role: str


@dataclass(frozen=True)
class Team:
    """Represents a sports team."""

    id: int
    name: str
    city: str
    stadium: str
    founded: int
    sport: str = "Football"


@dataclass(frozen=True)
class Player:
    """Represents a player registered with a team."""

    id: int
    team_id: int
    name: str
    position: str
    jersey_number: int
    nationality: str


@dataclass(frozen=True)
class Match:
    """Represents a scheduled or completed league match."""

    id: int
    home_team_id: int
    away_team_id: int
    match_date: str
    venue: str
    home_score: int | None
    away_score: int | None


@dataclass(frozen=True)
class MatchReport:
    """Represents a match-day report submitted by a league member."""

    id: int
    title: str
    details: str
    category: str
    status: str
    created_by: int
    created_at: str
    updated_at: str
