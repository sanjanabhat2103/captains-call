"""Builds the match table (one row per match) and the player table"""

import json
from pathlib import Path

import pandas as pd

from config import LEAGUES, RAW_DIR, PROCESSED_DIR


def parse_match(path: Path, league: str) -> tuple[dict, list[dict]]:
    """Reads one Cricsheet match file and returns (match row, list of player rows)"""
    data = json.loads(path.read_text())
    info = data["info"]
    match_id = path.stem    # File name without .json

    outcome = info.get("outcome", {})
    by = outcome.get("by", {})
    toss = info.get("toss", {})
    event = info.get("event", {})

    # Super Overs are stored as extra innings, separate from the real ones
    innings = data.get("innings", [])
    regular = [inn for inn in innings if not inn.get("super_over")]
    # The second innings has the chasing target
    # If its overs are less than 20, the match was shortened (usually by rain)
    target = regular[1].get("target", {}) if len(regular) > 1 else {}

    stage = event.get("stage") or event.get("group")
    team1, team2 = info["teams"]
    match = {
        "match_id": match_id,
        "league": league,
        "season": str(info.get("season")),
        "date": info["dates"][0],
        "venue": info.get("venue"),
        "city": info.get("city"),
        "team1": team1,
        "team2": team2,
        "team_type": info.get("team_type"),     # Club or International
        "gender": info.get("gender"),
        "balls_per_over": info.get("balls_per_over", 6),
        "stage": str(stage) if stage is not None else None,  # Final, for instance
        "toss_winner": toss.get("winner"),
        "toss_decision": toss.get("decision"),  # Bat or Field
        # Result: Win, Tie, No Result or Draw
        "result": "win" if "winner" in outcome else outcome.get("result", "unknown"),
        "winner": outcome.get("winner"),
        "win_by_runs": by.get("runs"),
        "win_by_wickets": by.get("wickets"),
        "method": outcome.get("method"),    # Duckworth-Lewis-Stern method in case of rain
        "super_over_winner": outcome.get("eliminator"),
        "had_super_over": len(innings) > len(regular),
        "innings_played": len(regular),
        "target_runs": target.get("runs"),
        "target_overs": target.get("overs"),
    }
    match["shortened"] = bool(match["method"]) or (
        match["target_overs"] is not None and match["target_overs"] < 20
    )

    # Cricsheet assigns every player a fixed ID that is constant across leagues
    # This is used to link a player's matches
    ids = info.get("registry", {}).get("people", {})
    players = [
        {"match_id": match_id, "team": team, "player": name, "player_id": ids.get(name)}
        for team, names in info.get("players", {}).items()
        for name in names
    ]
    return match, players


def main() -> None:
    matches, players, errors = [], [], []

    for league in LEAGUES:
        files = sorted((RAW_DIR / league).glob("*.json"))
        if not files:
            print(f"[{league}] no files found. Run src/download.py first")
            continue
        for path in files:
            try:
                match, match_players = parse_match(path, league)
                matches.append(match)
                players.extend(match_players)
            except Exception as e:
                errors.append((league, path.name, repr(e)))
        print(f"[{league}] {len(files)} files read")

    df = pd.DataFrame(matches)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["date", "match_id"]).reset_index(drop=True)
    pl = pd.DataFrame(players)

    # Sanity checks
    print("\nChecks:")
    print("  match IDs unique:          ", df["match_id"].is_unique)
    print("  all men's matches:         ", (df["gender"] == "male").all())
    print("  all 6-ball overs:          ", (df["balls_per_over"] == 6).all())
    print("  every player has an ID:    ", pl["player_id"].notna().all())
    team_sizes = pl.groupby(["match_id", "team"]).size()
    print("  team lists under 11:       ", (team_sizes < 11).sum(), "(expected for a few small-nation T20Is)")
    print("\nResults:")
    print(df["result"].value_counts().to_string())
    print(f"\nShortened matches:  {df['shortened'].sum()}")
    print(f"No balls bowled:    {(df['innings_played'] == 0).sum()}")
    print(f"Super overs:        {df['had_super_over'].sum()}")
    print(f"Date range:         {df['date'].min().date()} to {df['date'].max().date()}")
    print(f"Unique players:     {pl['player_id'].nunique()}")

    if errors:
        print(f"\n{len(errors)} files could not be read. First few:")
        for err in errors[:5]:
            print("  ", err)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED_DIR / "matches.parquet", index=False)
    pl.to_parquet(PROCESSED_DIR / "match_players.parquet", index=False)
    print(f"\nSaved {len(df)} matches and {len(pl)} player rows to {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
