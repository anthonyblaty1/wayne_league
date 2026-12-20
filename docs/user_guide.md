# Wayne Sports League – User Guide

Version 1.1 · CSC 4110 · Wayne State Youth Sports League Manager

This guide explains how to use the Wayne Sports League web application as a visitor, a member, and an administrator. Section 6 covers the features added in version 1.1.

## 1. Getting Started

1. Open Command Prompt in the project folder.
2. Activate the virtual environment: `.venv\Scripts\activate`
3. Start the app: `python run.py`
4. Open http://127.0.0.1:5000 in browser.

The database (`instance\wayne_league.sqlite3`) is created automatically the first time the app runs. Data stays saved after the app is restarted.

## 2. User Roles

| Role | How to get access | What you can do |
|---|---|---|
| Visitor | No account needed | Browse clubs, players, matches, standings and news |
| Member | Register at **/register**, log in at **/member/login** | Everything a visitor can do, while logged in |
| Administrator | Log in at **/login** with the administrator account | Manage clubs, players, matches, news and match reports |

## 3. Browsing the League (Everyone)

Use the top menu:

- **Home** – league overview and highlights.
- **Clubs** – list of clubs. Click a club to see its details and players.
- **Players** – list of players. Click a player to see their profile.
- **Matches** – fixtures and results.
- **Standings** – league table calculated from completed matches (win = 3 points, draw = 1, loss = 0).
- **News** – published league articles.

## 4. Member Accounts

### Register
1. Go to **/register**.
2. Enter your name, email, password, and confirm the password.
3. Click to create the account. You will see "Your account has been created successfully."

Rules: all fields are required, the name can be up to 80 characters, the email must be valid and not already used, and the password must be 8–128 characters.

### Log in and out
- Log in at **/member/login** with your email and password.
- Click **Logout** in the top right to log out.

Members cannot open administrator pages. Trying to open one, such as **/reports**, shows a **403 Forbidden** page.

## 5. Administrator Features

Log in at **/login**. The menu then shows **Administration** and **Reports**, and **Admin Logout** in the top right.

### 5.1 Administration dashboard
Shows totals for teams, players, matches and submitted reports, with quick links to each management page.

### 5.2 Clubs
- **Add:** enter name, city, home stadium, year founded, colour and an optional logo.
- **Edit** or **Delete** a club from its page.

### 5.3 Players
- **Add** a player and assign them to a club, with position, jersey number, nationality and goals.
- **Edit** or **Delete** player records.

### 5.4 Matches
- **Schedule** a match by choosing the home club, away club, date and venue. A club cannot play itself.
- **Edit** match details, **record the result** (non-negative scores), or **delete** a match.
- Recorded results update the **Standings** automatically.

### 5.5 News
- **Publish** an article with a title and body.
- **Delete** articles you no longer need.

### 5.6 Match reports
1. Open **Reports**.
2. Fill in **Report Title**, **Report Category** (Match Incident, Player Conduct, Referee Concern, Safety Concern, Equipment Issue, Other) and **Report Details**.
3. Click **Submit Report**. You will see "Report submitted successfully."

Submitted reports appear in the **Submitted Reports** table, where you can change their status, export them, and manage photos (see Section 6).

## 6. New in Version 1.1

### 6.1 Escalated status and administrator notifications (CR-1)

Each report has a status in the **Review** column. Choose a status and click **Update**.

| Current status | Can move to |
|---|---|
| Pending | Under Review, Resolved |
| Under Review | Escalated, Resolved |
| Escalated | Resolved |
| Resolved | (final, no further changes) |

- To escalate a serious incident, first move it to **Under Review**, then to **Escalated**.
- When a report is escalated, a notification appears under **Administrator Notifications** at the top of the Reports page, for example: *Report escalated: Match Safety Incident — 2026-12-17 05:51:30*.
- Notifications are saved in the database and stay after the app restarts.
- Only administrators can resolve an escalated report. Members are refused with a 403 Forbidden error.

![Escalated report](images/escalated.png)

![Administrator notification](images/notification.png)

### 6.2 Exporting reports as JSON or CSV (CR-2)

Above the **Submitted Reports** table:

- Click **Export JSON** to download `reports.json`.
- Click **Export CSV** to download `reports.csv`, which opens in Excel.

Each export contains every stored report: id, title, details, category, status, created by, created and updated dates, photos and submitter name.

![JSON export](images/json_export.png)

### 6.3 Report photos with Undo and Redo (CR-3)

In the **Photos** column of a report:

1. Click **Choose Files** and select one or more images (PNG, JPG, JPEG or WEBP, each under 5 MB).
2. Click **Add Photos**. You will see "Report photos updated." The file names appear under **Saved photos**.
3. Click **Undo** to restore the previous photo list ("Report edit undone").
4. Click **Redo** to bring the change back ("Report edit restored").

The restored photo list is saved in the database, so it is still there after a restart.

| Step | Screenshot |
|---|---|
| Before the edit | ![Before](images/photos_before.png) |
| After adding a photo | ![After edit](images/photos_edit.png) |
| After Undo | ![After undo](images/photos_undo.png) |

## 7. Troubleshooting

| Problem | What to do |
|---|---|
| **403 Forbidden** when opening Reports or Administration | These pages are for administrators. Log out and log in at **/login** as an administrator. |
| "Invalid report status transition." | Follow the order in Section 6.1. For example, move a report to Under Review before Escalated. A Resolved report cannot be changed. |
| "Select a valid report status." | Choose a status from the list before clicking Update. |
| "Complete all report fields." | Title, category and details are all required. |
| "Select a valid image file." | Only PNG, JPG, JPEG and WEBP files can be added. |
| "Each photo must be under 5 MB." | Use a smaller image. |
| "Nothing to undo." / "Nothing to redo." | There is no earlier or later photo list to switch to. |
| Undo does nothing after restarting the app | Undo/Redo history resets when the app restarts. The saved photo list itself is kept. |
| "An account with this email address already exists." | Log in at **/member/login** instead, or register with a different email. |
| The page does not load | Make sure `python run.py` is still running and open http://127.0.0.1:5000. |

## 8. Known Limitations (v1.1)

- Undo/Redo history is kept in memory and resets when the app restarts.
- The Reports page is for administrators only; members cannot view or escalate reports.
- The photo list shows file names, not image previews.
