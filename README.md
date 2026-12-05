# Emergency Response System (ERS) - Technical & Architecture Documentation

## 1. Project Overview
The **Emergency Response System (ERS)** is a desktop-based crisis management and emergency dispatch application built with Python and PyQt5. It facilitates real-time incident reporting by citizens, specialized triage and dispatch for first responders, administrative monitoring, case file auditing, and analytics.

---

## 2. Tech Stack

| Component | Technology | Details |
|---|---|---|
| **Language** | Python 3 | Python 3.10+ (tested with Python 3.13 / 3.14 runtimes) |
| **GUI Framework** | PyQt5 | `QtWidgets`, `QtCore`, `QtGui`, `QtChart` |
| **GUI Style** | Qt Fusion | `app.setStyle('Fusion')` with custom dynamic CSS theming |
| **Database** | SQLite 3 | Embedded database stored in `emergency_response.db` |
| **Serialization** | JSON | Complex fields (`specific_questions`, `assigned_responders`, `attachments`, `backup_numbers`, `backup_addresses`, `extra_json`) |
| **Security & Auth** | `hashlib` (SHA-256) | Hashed password storage and verification |
| **Validation** | `re` (Regex) | Password complexity enforcement, email format validation, input sanitization |
| **ID Generation** | `uuid` & Sequential Counters | `UUID4` for user IDs, short hex for case tracking, sequential formatted IDs (`INC-###`, `admin###`, `resp###`, `rept###`) |

---

## 3. Architecture & Design Patterns

### 3.1 System Architecture
ERS follows a modular desktop Model-View-Controller (MVC) and event-driven architecture:

```
 emergency_response_app/
 ├── main.py                     # Application Controller (session & window state)
 ├── database.py                 # Data Access Layer (SQLite CRUD & sequences)
 ├── models.py                   # Domain Models (User, Incident)
 ├── styles.py                   # Theme Manager (Observer Pattern: Light / Dark)
 ├── auth_window.py              # Authentication, Registration & Password Recovery
 ├── main_window.py              # Main Shell (Persistent Sidebar + QStackedWidget)
 ├── profile.py                  # User Profile & Extended Information Management
 ├── incident_data/              # Domain Knowledge Engine (Taxonomy, QA, Feedback)
 │   ├── categories.py           # 15 Broad Categories & 83 Incident Sub-types
 │   ├── display_names.py        # Human-readable incident labels
 │   ├── incident_priority.py    # Rule-based Priority Matrix (P1 to P5)
 │   ├── questions.py            # Dynamic General & Type-Specific Questions
 │   ├── feedback.py             # Instant First-Aid & Emergency Advice
 │   ├── responders.py           # Recommended Responder Role Directory
 │   └── utils.py                # Text normalization, sanitization & case ID helpers
 ├── admin/                      # Administrator Views
 │   ├── admin_dashboard.py      # Admin KPIs, Incident List & Manual Dispatch
 │   ├── admin_incidents.py      # Tabbed Incident Cards & Solution Actions
 │   ├── admin_users.py          # User Directory Grid & Status Toggling
 │   ├── user_dossier.py         # In-depth User Audit, Activity & Overdue Detection
 │   ├── case_file.py            # Complete Incident Investigation & Resolution Report
 │   └── admin_analytics.py      # QtCharts BI Dashboard & Trend Analysis
 ├── reporter/                   # Citizen / Reporter Views
 │   ├── reporter_dashboard.py   # Reporter KPIs & Status Table (5s Polling)
 │   ├── reporter_incident_page.py # Dynamic Incident Intake Wizard & File Attachments
 │   └── reporter_history_page.py # Historical Submissions & Responder Tracking
 └── responder/                  # First Responder Views
     ├── responder_dashboard.py  # Workload KPIs & Specialty-filtered Intake
     ├── responder_available_page.py # Available Emergency Queue matching Category
     └── responder_assignments_page.py # Active Response Assignments & Solve Actions
```

### 3.2 Key Design Patterns
- **Application Controller**: `EmergencyResponseApp` in `main.py` manages login transitions, user sessions, and main window lifecycle.
- **Stacked Shell Navigation**: `MainWindow` in `main_window.py` utilizes a persistent sidebar driving a central `QStackedWidget` for view transitions.
- **Observer Pattern (`ThemeManager`)**: A centralized `theme` instance in `styles.py` notifies registered listeners (`theme.register(...)`) to dynamically switch between Light and Dark palettes across all open widgets.
- **Dynamic Form Generation**: Form fields are generated at runtime in response to selected incident types using domain dictionaries in `incident_data/`.
- **Reactive Polling**: Background `QTimer` instances periodically poll the SQLite database (every 5 seconds on dashboards; every 15 seconds on analytics) to keep UI state synchronized.

---

## 4. Database Structure

The application operates on `emergency_response.db` with three core tables:

### 4.1 `users` Table
Stores authentication credentials, contact details, and operational availability:
- `id` (TEXT, PRIMARY KEY): Unique user identifier (e.g., `admin001`, `resp001`, `rept001`, or UUID).
- `name` (TEXT NOT NULL): Full name.
- `username` (TEXT UNIQUE NOT NULL): Login username.
- `email` (TEXT UNIQUE NOT NULL): Unique email address.
- `password` (TEXT NOT NULL): SHA-256 hashed password string.
- `role` (TEXT NOT NULL): `admin`, `responder`, or `reporter`.
- `phone` (TEXT): Primary contact number.
- `gender` (TEXT): Gender identity.
- `date_of_birth` (TEXT): Optional birthdate.
- `responder_category` (TEXT): Department specialization (e.g., `Medical`, `Fire`, `Police`).
- `status` (TEXT DEFAULT 'available'): Operational status (`available`, `busy`, `active`, `suspended`).
- `active_incidents` (INTEGER DEFAULT 0): Count of currently handled incidents.
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP): Registration timestamp.
- `updated_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP): Last profile modification.

### 4.2 `incidents` Table
Stores emergency reports, dynamic question answers, triage status, and dispatch links:
- `id` (TEXT, PRIMARY KEY): Incident tracking code (e.g., `INC-001`, `INC-002`).
- `type` (TEXT NOT NULL): Machine key for incident type (e.g., `cardiac_arrest`, `structure_fire`).
- `location` (TEXT NOT NULL): Street address or location description.
- `description` (TEXT NOT NULL): Freeform report summary.
- `priority` (TEXT NOT NULL): Priority level code (`P1`, `P2`, `P3`, `P4`, `P5`).
- `status` (TEXT DEFAULT 'pending'): Incident lifecycle (`pending`, `assigned`, `ongoing`, `solved`).
- `reporter_id` (TEXT NOT NULL, FOREIGN KEY -> `users.id`): ID of reporting citizen.
- `reporter_name` (TEXT NOT NULL): Name of reporter.
- `responder_id` (TEXT, FOREIGN KEY -> `users.id`): ID of assigned responder.
- `responder_name` (TEXT): Name of assigned responder.
- `incident_category` (TEXT): Broad classification (e.g., `medical`, `fire`, `police`).
- `specific_questions` (TEXT): JSON-encoded key-value dictionary of dynamic questionnaire answers.
- `emergency_feedback` (TEXT): First-aid guidance displayed during submission.
- `assigned_responders` (TEXT): JSON-encoded list of recommended agency roles.
- `attachments` (TEXT): JSON-encoded array of file paths.
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP): Timestamp created.
- `updated_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP): Timestamp last updated.

### 4.3 `user_profiles` Table
Stores extended contact and workplace details managed via `profile.py`:
- `user_id` (TEXT, PRIMARY KEY, FOREIGN KEY -> `users.id`): Associated user.
- `full_name` (TEXT): Profile full name.
- `address` (TEXT): Primary street address.
- `phone` (TEXT): Primary contact phone number.
- `backup_numbers` (TEXT): JSON-encoded array of secondary phone numbers.
- `email` (TEXT): Registered email.
- `backup_addresses` (TEXT): JSON-encoded array of secondary physical addresses.
- `country` (TEXT): Country of residence.
- `city` (TEXT): City of residence.
- `responder_category` (TEXT): Responder agency classification.
- `responder_role` (TEXT): Specific role within agency (e.g., `Paramedics`, `Hazmat Team`).
- `work_position` (TEXT): Job title / workplace position.
- `extra_json` (TEXT): JSON-encoded object for extensible metadata.

---

## 5. User Roles & Access Control

| Role | Access Scope & Responsibilities |
|---|---|
| **System Admin** (`admin`) | Full administrative oversight. Monitors system KPIs; reviews, filters, and manually dispatches incidents; manages user accounts and availability; reviews detailed user dossiers with activity histories and overdue warnings; conducts case investigations via Case Files; analyzes operational metrics with interactive charts. |
| **First Responder** (`responder`) | Emergency intake & field operations. Views available emergency incidents matched to their specialization category; accepts assignments (automatically setting user status to `busy`); tracks ongoing tasks; marks resolved emergencies as `solved` (reverting status to `available` when active incident count reaches 0). |
| **Citizen / Reporter** (`reporter`) | Emergency reporting & tracking. Submits incident reports through dynamic category/type wizards; uploads supporting file attachments; receives instantaneous safety instructions; tracks status of personal submissions in real time. |

---

## 6. Current Features & Implemented Components

### 6.1 Authentication & Security (`auth_window.py`)
- **Credential Verification**: SHA-256 password hashing.
- **Visibility Toggle**: Interactive eye icon toggle for password masking/unmasking.
- **Account Registration**: Form validation for email format, numeric phone validation, duplicate username/email prevention, role selection, and responder category input.
- **Password Complexity Rules**: Minimum 8 characters with required uppercase, lowercase, and special character.
- **Identity Verification Recovery**: Matches email and phone records to verify user identity.

### 6.2 Application Shell & Theming (`main_window.py`, `styles.py`)
- **Adaptive Sidebar**: Role-aware button generation with active tab indicators and user details.
- **Theme Engine (`ThemeManager`)**: Full Light and Dark theme switching with synchronized color adjustments across frames, tables, cards, and buttons.
- **Logout Flow**: Confirmation dialog that cleanly closes the session and returns to login.

### 6.3 Reporter Module (`reporter/`)
- **Reporter Dashboard**: Summary stat cards (Total, Pending, Ongoing, Solved) and real-time recent incidents table with 5-second polling.
- **Incident Intake Wizard**: 
  - Dynamic cascading dropdowns (Category -> Incident Type).
  - Automated priority determination (P1–P5).
  - Dynamic questionnaire generator (renders text boxes or Yes/No dropdowns according to incident requirements).
  - File attachments support (multi-file selection with UI badge chips and removal options).
  - Instant first-aid instructions box populated upon incident type selection.
- **My Incident History**: Table view of all submissions with color-coded priority and status badges, assigned responder names, and timestamps.

### 6.4 Responder Module (`responder/`)
- **Workload Dashboard**: Metrics for assigned cases, active tasks, and available emergencies.
- **Specialty Filtered Queue**: Automatically filters available emergencies by `responder_category` (general responders see all).
- **Incident Acceptance**: One-click "Accept" updates status to `ongoing`, links responder credentials, increments `active_incidents`, and marks responder status as `busy`.
- **Assignment Resolution**: Dedicated assignments page with "Mark Solved" action that sets status to `solved`, decrements active incidents, and resets status to `available` once active cases reach zero.

### 6.5 Admin Module (`admin/`)
- **Admin Dashboard**: System-wide totals, incident grid, details popup dialog, and manual responder assignment dialog.
- **Incidents Management (`admin_incidents.py`)**: Tabbed status views (`All Incidents`, `Pending`, `Ongoing`, `Solved`), detailed incident cards with priority badges, and quick-dispatch options.
- **User Management (`admin_users.py`)**: Two-column responsive user card grid, search by name/email/username, role filter dropdown, and direct toggle button for availability status (`available` vs. `busy`).
- **User Dossier (`user_dossier.py`)**:
  - Personal identity card with avatar initials and metadata.
  - Performance summaries: success rate, completion count, accuracy metrics.
  - Interactive activity history table with double-click opening of case files.
  - Activity audit timeline tracing account creation and incident events.
  - Overdue warning alerts for ongoing incidents exceeding 2 hours.
- **Case File (`case_file.py`)**:
  - Detailed case header with timestamps and status badges.
  - Reporter and responder contact cards with direct phone/email data.
  - Complete chronological case timeline (Created -> Assigned -> Dispatched -> Resolved).
  - Actions taken checklist and internal notes (submitted questionnaire answers).
  - Final resolution summary for solved cases (Outcome, Casualties, Duration).
- **Analytics & BI Dashboard (`admin_analytics.py`)**:
  - Live QtCharts: Bar and Pie views for category distribution, Bar chart for priority distribution, and Line chart for timeline trends.
  - Dynamic trend intervals: Daily, Weekly, Monthly, and Yearly aggregation.
  - Automated natural language analytical insight banner highlighting top categories and resolution rates.
  - Responder workload table: tracks handled incident categories, priorities, ongoing, and completed counts with filtering.
  - Reporter contribution table: aggregates total reports, categories, and assigns activity levels (`High`, `Medium`, `Low`).

### 6.6 Profile Management (`profile.py`)
- Extended profile storage in `user_profiles`.
- Personal contact information editing (Full name, Email, Phone, Country, City, Work Position, Address).
- Dynamic list management for backup phone numbers and backup physical addresses.
- Read-only protection for account role and responder specialization set during registration.
- Local avatar image selection and circular scaling.

---

## 7. Special & Unique Features

1. **Automated 2-Tier Diagnostic Questionnaire Engine**:
   - Instead of static forms, the app selects from **83 specific incident types** across **15 categories**.
   - Questions are dynamically assembled from general questions and incident-specific technical inquiries (e.g., stroke symptom duration, hazardous material smell/leakage, fire spreading state).
2. **Instant First-Aid & Emergency Safety Guidance**:
   - Directly informs reporters of critical safety actions (e.g., CPR guidance for cardiac arrest, evacuation rules for gas leaks, electrical fire warnings) right inside the submission screen prior to responder arrival.
3. **Automated Priority Matrix (P1 to P5)**:
   - Evaluates incident danger automatically: P1 (Immediate Life Threat), P2 (High Risk / Escalating), P3 (Controlled but Important), P4 (Low Urgency), and P5 (Minimal / Admin).
4. **Specialty-Based Dispatch Routing**:
   - Matches incidents directly to responder categories (`Medical`, `Fire`, `Police`, `Traffic`, `Hazardous Material`, etc.), ensuring only qualified responders claim specific emergencies.
5. **Investigation-Grade Case Files & Dossiers**:
   - Comprehensive audit trails with timeline reconstruction, duration calculations, overdue flags (> 2 hours), and post-resolution casualty/outcome reporting.
6. **Built-in Business Intelligence & Chart Analytics**:
   - Native integration with `PyQt5.QtChart` providing bar, pie, and multi-resolution time-series trend lines with dynamic insight summaries.

---

## 8. Planned Features & Remaining Work

*(Identified directly from source code comments, placeholder functions, un-wired UI elements, and unfinished routines)*

| Area | Status / File Reference | Description of Remaining Work |
|---|---|---|
| **Password Change Dialog** | `profile.py` (`change_password`, line 908) | Method currently triggers an informational popup: *"Password change functionality would be implemented here"*. Needs a password update dialog connected to `db.update_user`. |
| **Admin Password Reset** | `admin_users.py` (lines 278–282) | Admin user password reset button and handler are commented out as a *"Placeholder for future actions"*. |
| **Self-Service Password Recovery** | `auth_window.py` (`handle_recover`, line 495) | Password recovery verifies email/phone but only displays a message instructing the user to contact admin. Lacks automated password reset/email link functionality. |
| **Admin Incident Filtering** | `admin_incidents.py` (lines 49–78) | Status filter, category filter, and search input are rendered in the UI but explicitly flagged as *"Filters (UI only for now – you can wire them up later)"*; they do not filter the incident cards. |
| **Intelligent Responder Dispatch** | `admin_incidents.py` (`_find_available_responder`, line 410) | Currently assigns the first available responder. Comment notes: *"You can later improve this (e.g., match category/location)"*. |
| **Rich Incident Details Dialog** | `admin_incidents.py` (`view_incident_details`, line 478) | Simple text message box; code notes: *"You can replace this with a richer dialog later"* (or route directly to `CaseFile`). |
| **Profile Photo Persistence** | `profile.py` (`change_avatar`, line 916) & `user_dossier.py` (line 236) | Selecting an avatar updates the in-memory `QPixmap` label, but the file path/binary is not saved to `user_profiles.extra_json` or database, leaving the User Dossier photo as a placeholder ("No photo"). |
| **P5 Minimal Priority Taxonomy** | `incident_priority.py` (lines 120–125) | `P5_MINIMAL` list is empty, documented as *"Reserved for future non-emergency / informational events"*. |
| **Attachment File Viewing** | `case_file.py` & `admin_dashboard.py` | Incident attachments (images, videos, documents) are stored as JSON paths in `incidents.attachments`, but `CaseFile` and `IncidentDetailsDialog` lack a viewer or file launcher to inspect uploaded evidence. |
| **Networked Multi-User Concurrency** | System-wide (`database.py`) | The app relies on a local SQLite database with periodic UI timer polling (every 5s / 15s). A client-server architecture (REST/WebSocket backend) would be required for distributed multi-user operation. |
