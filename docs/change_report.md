# Phase 3 Change Report

**Wayne State Youth Sports League Manager · CSC 4110 · Sprint 9 · Release v1.1 · Jira task SCRUM-87**

## 1. Purpose

This report answers one question with evidence: did our design patterns make the three Phase 3 change requests easy to deliver? Each change request (CR) is measured with the metrics from RFP Section 11.5. File, churn, commit and timing numbers come from the git history of each CR pull request on main. Story points and velocity come from Jira. Actual effort is reported by each developer.

## 2. Change Requests Delivered

| CR | Jira story | Developer | Pull request | Pattern tested |
|---|---|---|---|---|
| CR-1: Escalated status and admin notifications | SCRUM-80 | Anthony Blaty | #19 | Observer (and State, which we did not build) |
| CR-2: JSON export | SCRUM-81 | Nahian Omio | #11 | Strategy |
| CR-3: Photo list Undo and Redo | SCRUM-82 | Farwa Fatima | #12 | Memento |

## 3. Metrics by Change Request

| Metric | CR-1 (SCRUM-80) | CR-2 (SCRUM-81) | CR-3 (SCRUM-82) |
|---|---|---|---|
| Estimate (story points) | 8 | 5 | 8 |
| Actual effort | 4 hr | 4 hr | 4 hr |
| Files changed | 6 | 4 | 7 |
| Pattern file changed? | No (`observer.py` unchanged) | No (`strategy.py` unchanged) | Yes (`memento.py`: +107 / −24) |
| Code churn (added + deleted) | 291 (+269 / −22) | 130 (+126 / −4) | 678 (+644 / −34) |
| Commits on CR branch | 6 | 6 | 18 |
| First commit on branch | Dec 17, 12:14 AM | Dec 15, 11:56 PM | Dec 16, 10:28 PM |
| Merged into main | Dec 17, 12:35 AM | Dec 16, 12:38 AM | Dec 16, 11:55 PM |
| Lead time for changes | 21 min | 42 min | 1 hr 27 min |
| Automated tests added | 5 | 5 | 8 |
| Merge broke a check or needed a follow-up fix? | No | No | No |

Actual effort is each developer's own count of the hours spent on their CR, including work done locally before the first commit. Lead time comes from GitHub and only counts the time from the first commit on the branch to the merge, so it is much shorter than the actual effort.

### Files and classes touched

- **CR-1:** `repositories.py` (`migrate_report_status`, `update_report_status`, `get_report_notifications`), `services.py` (`change_report_status`, which uses `EventPublisher` and `AdminNotificationObserver`), `web.py`, `templates/reports.html`, `static/css/style.css`, `tests/test_report_escalation.py`.

- **CR-2:** `services.py` (`export_reports`, which uses `ExportContext`, `CSVExportStrategy` and `JSONExportStrategy`), `web.py` (`report_export` route), `templates/reports.html`, `tests/test_news_reports.py`.

- **CR-3:** `patterns/memento.py` (`ReportMemento`, `ReportOriginator`), `repositories.py` (`get_report_by_id`, `get_report_photos`, `update_report_photos`), `services.py` (`get_report_history`, `edit_report_photos`, `undo_report_edit`, `redo_report_edit`), `web.py` (`report_photos`, `report_undo`, `report_redo` routes), `templates/reports.html`, `tests/test_news_reports.py`, `tests/test_patterns.py`.

### Change failure rate

Sprint 9 had seven merges into main: #9 (impact analysis), #10 (CI pipeline), #11 (CR-2), #12 (CR-3), #19 (CR-1), #20 (User Guide) and this change report. #9 was merged before the CI pipeline existed. Every merge from #10 onward passed the required `test` check, and no merge into main needed a follow-up fix or a revert.

**Change failure rate: 0 of 7 = 0%.**

CI also caught problems before they reached main. One commit on the CR-1 branch failed CI (run #57) and was fixed before the merge. CR-3 was built through six smaller pull requests (#13–#18) into the CR-3 branch, which merged with failing checks. Those were fixed in later commits on that branch, and the final CR-3 pull request (#12) passed CI before it merged into main.

### Velocity and commitment reliability

| Sprint | Points planned (commitment) | Points completed | Commitment reliability |
|---|---|---|---|
| Sprint 5 | 0 recorded | 18 | N/A |
| Sprint 6 | 0 recorded | 15 | N/A |
| Sprint 7 | 0 recorded | 23 | N/A |
| Sprint 8 | 0 recorded | 103 | N/A |
| Sprint 9 | 49 | 49 | 100% |

Jira's velocity report recorded a commitment of 0 for Sprints 5–8 because story points were added after those sprints started, so commitment reliability cannot be calculated for them. Sprints 5–8 completed an average of about 40 points per sprint (18, 15, 23 and 103, with Sprint 8 holding most of the Phase 2 implementation). Sprint 9 is the first sprint we estimated in full before it started, and the team completed all 49 committed points, close to our earlier average and with 100% commitment reliability.

## 4. Pattern Analysis

**Strategy (CR-2).** CR-2 was the smallest change: 4 files, 130 lines of churn and 42 minutes from first commit to merge. `strategy.py` did not change at all. The new `export_reports` service picks a strategy by format and hands the records to `ExportContext`, so JSON export only needed a route, two buttons and tests.

**Observer and State (CR-1).** `observer.py` did not change. `EventPublisher` and `AdminNotificationObserver` were reused as they were. But `AdminNotificationObserver` keeps notifications in memory, and the CR required them to survive a restart, so CR-1 added a `report_notifications` table and saves the published message to SQLite in the same transaction as the status change. We did not build the State pattern in Phase 2, so the report life cycle is a hand-written transition table in `change_report_status`, and the `match_reports` table had to be rebuilt to allow the new status. Most of CR-1's 291 lines of churn are this work, not the Observer itself.

**Memento (CR-3).** CR-3 was the largest change: 7 files, 678 lines of churn, 18 commits and 1 hr 27 min of lead time. It was the only CR that changed its pattern file. The Memento had to be extended with a photo list, stored as a tuple so old snapshots cannot change, and the app needed a place to keep each report's `EditHistory` between requests. The Caretaker still never reads a snapshot, and the undo/redo logic in `EditHistory` stayed the same (only its formatting changed).

## 5. Conclusion

Our patterns made a change easy when the pattern already covered what the CR asked for. Strategy is the clearest case: CR-2 was delivered without touching the pattern, with the fewest files and the least churn of the three CRs. Observer helped in the same way for the notification itself, since `observer.py` did not change, but CR-1 still needed more code because notifications had to be persistent and because we had no State pattern for the report life cycle.

Memento helped less. Because our Phase 2 snapshot did not include a list, CR-3 had to change the pattern's classes and connect them to the app, which made it the largest CR (678 lines of churn, 18 commits). Each CR took about 4 hours of actual effort, even though their estimates differed: 8 story points for CR-1, 5 for CR-2 and 8 for CR-3. This suggests that the three changes required similar reported development time despite differences in code churn and implementation complexity. The patterns showed their value mainly in how much code each change needed rather than in how long it took. The lesson for our team is that a pattern pays off only when it is already connected to the application and stores the data the change needs.
