# Phase 3 Change Impact Analysis

## Wayne State Youth Sports League Manager

Course: CSC 4110 - Software Engineering  
Team Members: Anthony Blaty, Farwa Fatima, Nahian Omio  
Sprint: Sprint 9  
Target Release: v1.1  
Related Jira Task: SCRUM-77  

## 1. Purpose

This document evaluates the impact of the three Phase 3 change requests before implementation. It identifies affected files, design pattern roles, database changes, testing requirements, dependencies, risks, and estimated development effort.

Phase 2 established a working Flask application with SQLite storage and three behavioral design patterns: Memento, Strategy, and Observer. However, these patterns were not fully integrated into the running application. Phase 3 will address this limitation by connecting the patterns to real user workflows.

## 2. CR-1 - Escalated Status and Administrator Notifications

Jira Story: SCRUM-80  
Assigned Developer: Anthony Blaty  
Estimated Story Points: 8  

### Requested Change

Introduce an Escalated status between Under Review and Resolved for match reports. Administrators must receive a notification when a report is escalated. Only administrators may resolve an escalated report.

### Affected Files

- wayne_league/web.py
- wayne_league/models.py
- wayne_league/services.py
- wayne_league/repositories.py
- wayne_league/patterns/observer.py
- Report-related HTML templates
- tests/test_patterns.py
- Report-related route tests

### Affected Classes and Pattern Roles

- EventPublisher: Subject
- Observer: Observer interface
- AdminNotificationObserver: Concrete Observer
- ReportOriginator: Report state representation

The existing Observer pattern will be integrated into the report workflow. The application will publish an event when a report enters the Escalated status. The administrator notification observer will receive and process the event.

The report lifecycle will also enforce valid state transitions and administrator-only resolution.

### Database Impact

The match report status must support the Escalated value. Database changes must preserve existing report records. Administrator notifications should be stored persistently so they remain available after an application restart.

### Planned Tests

- Verify a report can move from Under Review to Escalated.
- Verify an administrator receives an escalation notification.
- Verify an administrator can resolve an escalated report.
- Verify a non-administrator cannot resolve an escalated report.
- Verify invalid status transitions are rejected.
- Verify report status and notifications survive an application restart.

### Risks and Mitigation

Risk: Invalid status transitions or unauthorized report resolution.

Mitigation: Centralize transition validation and enforce administrator permissions on the server.

Risk: Notifications may be duplicated or lost.

Mitigation: Publish notifications only after a successful escalation and verify notification persistence.

## 3. CR-2 - JSON Export

Jira Story: SCRUM-81  
Assigned Developer: Nahian Omio  
Estimated Story Points: 5  

### Requested Change

Allow authorized users to export match report records in JSON format alongside CSV format.

### Affected Files

- wayne_league/web.py
- wayne_league/services.py
- wayne_league/repositories.py
- wayne_league/patterns/strategy.py
- Report-related HTML templates
- tests/test_patterns.py
- Export-related route tests

### Affected Classes and Pattern Roles

- ExportStrategy: Strategy interface
- CSVExportStrategy: Concrete Strategy
- JSONExportStrategy: Concrete Strategy
- ExportContext: Context

The existing Strategy pattern already supports CSV and JSON generation. The primary change is connecting these strategies to an application export workflow.

The Reports page will provide export options. ExportContext will execute the selected strategy without requiring duplicate export logic.

### Database Impact

No major database schema changes are expected. Existing report records will be retrieved through the repository layer and passed to the selected export strategy.

### Planned Tests

- Verify JSON export returns valid JSON.
- Verify the exported file contains existing report records.
- Verify CSV export remains functional.
- Verify the correct content type is returned.
- Verify exporting an empty report list is handled correctly.
- Verify unauthorized users cannot access restricted exports.
- Verify unsupported export formats are rejected.

### Risks and Mitigation

Risk: Exported data may be incomplete or incorrectly formatted.

Mitigation: Validate exported content against known database records.

Risk: Restricted information may be exposed.

Mitigation: Enforce appropriate authorization and export only approved report fields.

## 4. CR-3 - Photo List Undo and Redo

Jira Story: SCRUM-82  
Assigned Developer: Farwa Fatima  
Estimated Story Points: 8  

### Requested Change

Allow users to attach photos to reports and restore the exact previous photo list using Undo and Redo.

### Affected Files

- wayne_league/web.py
- wayne_league/models.py
- wayne_league/services.py
- wayne_league/repositories.py
- wayne_league/patterns/memento.py
- Report-related HTML templates
- tests/test_patterns.py
- Photo and report-related route tests

### Affected Classes and Pattern Roles

- ReportOriginator: Originator
- ReportMemento: Memento
- EditHistory: Caretaker

The existing Memento pattern stores snapshots of report information. It will be extended to include photo filenames and integrated into the Reports page.

Before a report is edited, the Originator will create an independent snapshot containing the current photo list. Undo and Redo will restore the appropriate snapshot.

The Caretaker will manage snapshots without accessing their internal contents.

### Database Impact

The SQLite database will be extended to store photo filenames associated with individual reports. Photo list changes and restored report states must be saved persistently.

Existing report records must remain accessible after the database update.

### Planned Tests

- Verify photos can be attached to a report.
- Verify photo filenames are saved persistently.
- Verify Undo restores the exact original photo list.
- Verify Redo restores the edited photo list.
- Verify snapshots do not share mutable photo lists.
- Verify photo order is preserved.
- Verify a new edit clears the Redo history.
- Verify the Caretaker does not inspect snapshot contents.
- Verify the restored photo list survives an application restart.

### Risks and Mitigation

Risk: Mutable photo lists may cause previous snapshots to change unexpectedly.

Mitigation: Store independent, immutable photo list snapshots.

Risk: Undo and Redo may restore incorrect report information.

Mitigation: Test complete report snapshots and verify that restored values are saved to SQLite.

Risk: Unsafe or invalid photo uploads.

Mitigation: Validate file types, filenames, and file sizes before accepting uploads.

## 5. Estimated Development Effort

| Change Request | Jira Story | Developer | Story Points |
| --- | --- | --- | ---: |
| CR-1: Escalated Status | SCRUM-80 | Anthony Blaty | 8 |
| CR-2: JSON Export | SCRUM-81 | Nahian Omio | 5 |
| CR-3: Photo Undo and Redo | SCRUM-82 | Farwa Fatima | 8 |
| Total | | | 21 |

The three change requests account for 21 of the 49 story points currently assigned to Sprint 9.

CR-2 is expected to require less development effort because both export strategies already exist. CR-1 and CR-3 are estimated to require more effort because they involve database changes, application integration, validation, and additional testing.

## 6. Dependencies

- Complete and commit the impact analysis before merging any change request code.
- Configure GitHub Actions before merging change request pull requests.
- Enable branch protection on main.
- Preserve compatibility with existing SQLite records.
- Coordinate changes to shared report routes, services, repositories, and templates.
- Complete automated tests before releasing version 1.1.

## 7. Version Control and Code Review

Each change request will be developed on a separate feature branch containing its Jira key.

Planned branches:

- SCRUM-80-escalated-status
- SCRUM-81-json-export
- SCRUM-82-photo-undo-redo

Each developer will commit their own implementation changes. Commit messages and pull request titles will include the associated Jira key.

A teammate will review each pull request before merging. Automated linting, testing, and coverage checks must pass before changes are merged into main.

Pull request links will be recorded in the corresponding Jira work items.

## 8. Quality Assurance

The existing automated test suite will be maintained and expanded to cover all three change requests.

Quality requirements:

- All automated tests must pass.
- Code coverage must remain at or above 80%.
- Ruff linting checks must pass.
- Existing application workflows must remain functional.
- Design patterns must be demonstrated through actual application routes.
- Database records must remain persistent.
- Unauthorized actions must be rejected.

Critical defects identified during Phase 2 will also be reviewed and addressed where sprint capacity permits.

## 9. Expected Design Pattern Benefits

Observer is expected to reduce coupling between report status changes and administrator notifications.

Strategy is expected to reduce development effort by reusing existing CSV and JSON export implementations.

Memento is expected to simplify Undo and Redo by extending the existing snapshot mechanism to support photo lists.

Because the patterns were not integrated into the application during Phase 2, additional integration work will be necessary. Their actual effectiveness will be evaluated using development metrics in the Phase 3 change report.

## 10. Conclusion

The three change requests are expected to require modifications to the user interface, application routes, service layer, data-access layer, design patterns, and automated tests.

The existing design pattern implementations provide a foundation for these changes. Phase 3 will demonstrate their practical value by connecting them to working application features.

Actual development effort, files and classes modified, code churn, lead time, change failure rate, and sprint performance will be documented in the final change report for version 1.1.
