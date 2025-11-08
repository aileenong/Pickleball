import streamlit as st
import sqlite3
import random
import plotly.express as px

# --- Database Setup ---
conn = sqlite3.connect('pickleball.db')
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY,
    name TEXT,
    skill TEXT,
    wins INTEGER DEFAULT 0,
    losses INTEGER DEFAULT 0,
    points INTEGER DEFAULT 0
)''')
c.execute('''CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY,
    date TEXT,
    time TEXT,
    location TEXT,
    players TEXT,
    winner TEXT,
    score_a INTEGER,
    score_b INTEGER
)''')
conn.commit()

# --- Session State ---
if 'score' not in st.session_state:
    st.session_state.score = [0, 0]
if 'server' not in st.session_state:
    st.session_state.server = 0
if 'mode' not in st.session_state:
    st.session_state.mode = 'Singles'
if 'current_players' not in st.session_state:
    st.session_state.current_players = []

st.title("🏓 Pickleball Partner & Scoring App")

tabs = st.tabs(["Find Partner", "Schedule Game", "Scoreboard", "Update Scores", "Leaderboard"])

# --- Tab 1: Find Partner ---
with tabs[0]:
    st.header("Find a Partner")
    name = st.text_input("Enter your name")
    skill = st.selectbox("Skill Level", ["Beginner", "Intermediate", "Advanced"])
    if st.button("Register Player"):
        if name:
            c.execute("INSERT INTO players (name, skill) VALUES (?, ?)", (name, skill))
            conn.commit()
            st.success(f"Player {name} registered!")

    st.subheader("Registered Players")
    players = c.execute("SELECT name, skill FROM players").fetchall()
    for p in players:
        st.write(f"{p[0]} ({p[1]})")

    st.session_state.mode = st.radio("Game Mode", ["Singles", "Doubles"])

    if st.button("Find Partners"):
        if st.session_state.mode == "Singles" and len(players) >= 2:
            partners = random.sample(players, 2)
            st.session_state.current_players = [partners[0][0], partners[1][0]]
            st.success(f"Singles Match: {partners[0][0]} vs {partners[1][0]}")
        elif st.session_state.mode == "Doubles" and len(players) >= 4:
            partners = random.sample(players, 4)
            st.session_state.current_players = [partners[0][0], partners[1][0], partners[2][0], partners[3][0]]
            st.success(f"Doubles Match: Team A ({partners[0][0]}, {partners[1][0]}) vs Team B ({partners[2][0]}, {partners[3][0]})")
            st.write("### Selected Partners")
            st.write(f"Team A: {partners[0][0]}, {partners[1][0]}")
            st.write(f"Team B: {partners[2][0]}, {partners[3][0]}")
        else:
            st.warning("Not enough players for selected mode.")

# --- Tab 2: Schedule Game ---
with tabs[1]:
    st.header("Schedule a Game")
    date = st.date_input("Select Date")
    time = st.time_input("Select Time")
    location = st.text_input("Court Location")
    selected_players = st.multiselect("Select Players", [p[0] for p in players])
    if st.button("Schedule"):
        if selected_players:
            c.execute("INSERT INTO games (date, time, location, players) VALUES (?, ?, ?, ?)",
                      (str(date), str(time), location, ', '.join(selected_players)))
            conn.commit()
            st.success(f"Game scheduled on {date} at {time} at {location} with players: {', '.join(selected_players)}")

    st.subheader("Scheduled Games")
    games = c.execute("SELECT id, date, time, location, players, winner FROM games").fetchall()
    for g in games:
        winner_text = f" | Winner: {g[5]}" if g[5] else ""
        st.write(f"Game ID {g[0]}: {g[1]} {g[2]} at {g[3]} | Players: {g[4]}{winner_text}")

    # Edit scheduled game
    st.subheader("Edit Scheduled Game")
    game_ids = [f"{g[0]} - {g[1]} {g[2]} ({g[4]})" for g in games]
    selected_edit_game = st.selectbox("Select Game to Edit", ["None"] + game_ids)
    if selected_edit_game != "None":
        edit_game_id = int(selected_edit_game.split(" - ")[0])
        new_date = st.date_input("New Date")
        new_time = st.time_input("New Time")
        new_location = st.text_input("New Location")
        new_players = st.multiselect("New Players", [p[0] for p in players])
        if st.button("Update Game"):
            c.execute("UPDATE games SET date=?, time=?, location=?, players=? WHERE id=?",
                      (str(new_date), str(new_time), new_location, ', '.join(new_players), edit_game_id))
            conn.commit()
            st.success("Game updated successfully!")

# --- Tab 3: Scoreboard ---
with tabs[2]:
    st.header("Live Scoreboard")
    st.write(f"Current Score: Team A {st.session_state.score[0]} - Team B {st.session_state.score[1]}")
    st.write(f"Server: Team {'A' if st.session_state.server == 0 else 'B'}")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Point for Team A"):
            if st.session_state.server == 0:
                st.session_state.score[0] += 1
            else:
                st.session_state.server = 0
    with col2:
        if st.button("Point for Team B"):
            if st.session_state.server == 1:
                st.session_state.score[1] += 1
            else:
                st.session_state.server = 1

    if max(st.session_state.score) >= 11 and abs(st.session_state.score[0] - st.session_state.score[1]) >= 2:
        winner = "Team A" if st.session_state.score[0] > st.session_state.score[1] else "Team B"
        st.success(f"Game Over! Winner: {winner}")

        if st.button("Reset Game"):
            st.session_state.score = [0, 0]
            st.session_state.server = 0

# --- Tab 4: Update Scores ---
with tabs[3]:
    st.header("Update Final Scores")
    games = c.execute("SELECT id, date, time, location, players FROM games").fetchall()
    game_ids = [f"{g[0]} - {g[1]} {g[2]} ({g[4]})" for g in games]
    selected_game = st.selectbox("Select Game", game_ids)

    if selected_game:
        game_id = int(selected_game.split(" - ")[0])
        score_a = st.number_input("Enter Team A Score", min_value=0)
        score_b = st.number_input("Enter Team B Score", min_value=0)
        if st.button("Submit Final Score"):
            winner = "Team A" if score_a > score_b else "Team B"
            c.execute("UPDATE games SET score_a=?, score_b=?, winner=? WHERE id=?", (score_a, score_b, winner, game_id))
            conn.commit()
            st.success(f"Scores updated! Winner: {winner}")

            players_in_game = c.execute("SELECT players FROM games WHERE id=?", (game_id,)).fetchone()[0].split(', ')
            team_a = players_in_game[:2] if len(players_in_game) > 2 else [players_in_game[0]]
            team_b = players_in_game[2:] if len(players_in_game) > 2 else [players_in_game[1]]
            for player in team_a:
                if winner == "Team A":
                    c.execute("UPDATE players SET wins=wins+1, points=points+? WHERE name=?", (score_a, player))
                else:
                    c.execute("UPDATE players SET losses=losses+1, points=points+? WHERE name=?", (score_a, player))
            for player in team_b:
                if winner == "Team B":
                    c.execute("UPDATE players SET wins=wins+1, points=points+? WHERE name=?", (score_b, player))
                else:
                    c.execute("UPDATE players SET losses=losses+1, points=points+? WHERE name=?", (score_b, player))
            conn.commit()

# --- Tab 5: Leaderboard ---
with tabs[4]:
    st.header("Leaderboard")
    leaderboard = c.execute("SELECT name, wins, losses, points FROM players ORDER BY wins DESC, points DESC").fetchall()
    st.write("### Player Rankings")
    for rank, player in enumerate(leaderboard, start=1):
        st.write(f"{rank}. {player[0]} | Wins: {player[1]}, Losses: {player[2]}, Points: {player[3]}")

    if leaderboard:
        names = [p[0] for p in leaderboard]
        wins = [p[1] for p in leaderboard]
        points = [p[3] for p in leaderboard]

        fig_wins = px.bar(x=names, y=wins, title="Wins per Player", labels={'x':'Player','y':'Wins'}, color=wins, color_continuous_scale='Blues')
        fig_points = px.bar(x=names, y=points, title="Points per Player", labels={'x':'Player','y':'Points'}, color=points, color_continuous_scale='Greens')

        st.plotly_chart(fig_wins, width='content')
        st.plotly_chart(fig_points, width='content')