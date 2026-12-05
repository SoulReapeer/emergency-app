# Emergency Response System (ERS) - Technical & Architecture Documentation

## 1. Project Overview
The **Emergency Response System (ERS)** is a desktop-based crisis management and emergency dispatch application built with Python and PyQt5. It facilitates real-time incident reporting by citizens, automated department-based incident routing, specialized triage and responder dispatch by department Dispatchers, field operations for Responders, and system-wide administrative monitoring, case file auditing, and analytics.

---

## 2. Tech Stack

| Component | Technology | Details |
|---|---|---|
| **Language** | Python 3 | Python 3.10+ (tested with Python 3.13 / 3.14 runtimes) |
| **GUI Framework** | PyQt5 (`5.15.11`) | `QtWidgets`, `QtCore`, `QtGui` (see `requirements.txt`) |
| **GUI Style** | Qt Fusion + Custom QSS | `app.setStyle('Fusion')` with unified dark-mode palette (`#1e1b24`, `#2a163b`, `#581c87`) in `styles.py` |
| **Database** | SQLite 3 | Embedded database stored in `emergency_response.db` with automatic schema migration |
| **Serialization** | JSON | Complex fields (`specific_questions`, `assigned_responders`, `attachments`, `backup_numbers`, `backup_addresses`, `extra_json`) |
| **Security & Auth** | `hashlib` (SHA-256) | Hashed password storage, account activation (`is_active`), and backend role/department authorization |
| **Validation** | `re` (Regex) | Password complexity enforcement, email format validation, input sanitization |
| **ID Generation** | `uuid` & Sequential Counters | Short hex/UUID for registered accounts, sequential formatted IDs (`INC-###`, `admin###`, `disp###`, `resp###`, `rept###`) |

---

## 3. Architecture & Design Patterns

### 3.1 System Architecture
ERS follows a modular desktop Model-View-Controller (MVC) and event-driven architecture:

```
 emergency_response_app/
 ├── main.py                         # Application Controller (session & window state)
 ├── database.py                     # Data Access Layer (SQLite CRUD, migrations, routing & permission checks)
 ├── models.py                       # Domain Models (User, Incident)
 ├── styles.py                       # Unified Dark Theme & Component Stylesheets
 ├── dialogs.py                      # Reusable Confirmation & Feedback Alert Dialogs
 ├── auth_window.py                  # Authentication, Registration & Password Recovery
 ├── main_window.py                  # Main Shell (Persistent Sidebar + QStackedWidget)
 ├── profile.py                      # User Profile & Extended Information Management
 ├── requirements.txt                # Python package dependencies (PyQt5)
 ├── ers_users.csv                   # Reference sheet of seeded user accounts & credentials
 ├── incident_data/                  # Domain Knowledge Engine (Taxonomy, Routing, QA, Feedback)
 │   ├── __init__.py                 # Package exports
 │   ├── categories.py               # 15 Broad Categories & 85 Incident Sub-types
 │   ├── departments.py              # 4 Departments & Category/Type/Responder Routing Maps
 │   ├── display_names.py            # Human-readable incident labels
 │   ├── incident_priority.py        # Rule-based Priority Matrix (P1 to P5)
 │   ├── questions.py                # Dynamic General & Type-Specific Questions
 │   ├── feedback.py                 # Instant First-Aid & Emergency Advice
 │   ├── responders.py               # Recommended Responder Role Directory
 │   └── utils.py                    # Text normalization, sanitization & case ID helpers
 ├── admin/                          # Administrator Views
 │   ├── admin_dashboard.py          # Admin KPIs, Unmapped/Unstaffed Alerts, Recent Incidents & Manual Dispatch
 │   ├── admin_incidents.py          # Tabbed Incident Table (incl. Unmapped Review), Search/Category/Status Filters
 │   ├── admin_users.py              # User Directory Grid, Create Dispatcher, Change Department, Activate/Deactivate
 │   ├── admin_dialogs.py            # Incident Details & Manual Responder Assignment Dialogs
 │   ├── user_dossier.py             # In-depth User Audit, Activity & Overdue Detection
 │   ├── case_file.py                # Complete Incident Investigation & Resolution Report
 │   └── admin_analytics.py          # Analytics Dashboard & Trend Analysis
 ├── dispatcher/                     # Department Dispatcher Views
 │   ├── __init__.py                 # Package exports
 │   ├── dispatcher_dashboard.py     # Department KPIs, Priority Queue & Department Units Roster
 │   ├── dispatcher_incidents.py     # Department Incident Queue (All/Pending/Active/Resolved) & Search
 │   ├── dispatcher_responders.py    # Department Responder Roster, Availability & Workload Tags
 │   ├── dispatcher_history.py       # Department Archive of Resolved/Closed Operations
 │   └── dispatcher_dialogs.py       # Department-Scoped Responder Dispatch Dialog
 ├── reporter/                       # Citizen / Reporter Views
 │   ├── reporter_dashboard.py       # Reporter KPIs & Status Table (5s Polling)
 │   ├── reporter_incident_page.py   # Dynamic Incident Intake Wizard & File Attachments
 │   └── reporter_history_page.py    # Historical Submissions & Responder Tracking
 └── responder/                      # First Responder Views
     ├── responder_dashboard.py      # Workload KPIs & Specialty-filtered Intake
     ├── responder_available_page.py # Available Emergency Queue matching Category
     └── responder_assignments_page.py # Active Response Assignments & Solve Actions
```

### 3.2 Key Design Patterns
- **Application Controller**: `EmergencyResponseApp` in `main.py` manages login transitions, user sessions, and main window lifecycle.
- **Stacked Shell Navigation**: `MainWindow` in `main_window.py` utilizes a persistent 208px sidebar driving a central `QStackedWidget` for role-specific view transitions (`admin`, `dispatcher`, `responder`, `reporter`).
- **Centralized Dark Design System (`styles.py`)**: Defines consistent color tokens (`COLOR_BG_MAIN`, `COLOR_BG_SIDEBAR`, `COLOR_BG_CARD`, `COLOR_PURPLE_PRIMARY`), button styles, table styles, and dynamic priority/status/availability badge generators.
- **Automated Department Routing (`incident_data/departments.py`)**: Maps all 15 incident categories and 85 incident types to 4 operational departments (`Medical`, `Fire & Rescue`, `Police`, `Disaster Management`) without requiring manual forwarding by Admin.
- **Dynamic Form Generation**: Form fields are generated at runtime in response to selected incident types using domain dictionaries in `incident_data/`.
- **Reactive Polling**: Background `QTimer` instances periodically poll the SQLite database (every 5–8 seconds on dashboards/queues) to keep UI state synchronized.

---

## 4. Database Structure

The application operates on `emergency_response.db` with three core tables and automatic column migration on startup:

### 4.1 `users` Table
Stores authentication credentials, contact details, department assignment, and operational availability:
- `id` (TEXT, PRIMARY KEY): Unique user identifier (e.g., `admin001`, `disp001`, `resp001`, `rept001`).
- `name` (TEXT NOT NULL): Full name.
- `username` (TEXT UNIQUE NOT NULL): Login username.
- `email` (TEXT UNIQUE NOT NULL): Unique email address.
- `password` (TEXT NOT NULL): SHA-256 hashed password string.
- `role` (TEXT NOT NULL): `admin`, `dispatcher`, `responder`, or `reporter`.
- `phone` (TEXT): Primary contact number.
- `gender` (TEXT): Gender identity.
- `date_of_birth` (TEXT): Optional birthdate.
- `responder_category` (TEXT): Responder specialization (e.g., `Medical`, `Fire`, `Police`, `Disaster Management`).
- `department` (TEXT): Operational department (`Medical`, `Fire & Rescue`, `Police`, `Disaster Management`).
- `is_active` (INTEGER DEFAULT 1): Account activation flag (`1` = active, `0` = deactivated).
- `status` (TEXT DEFAULT 'available'): Operational status (`available`, `busy`, `active`, `deactivated`).
- `active_incidents` (INTEGER DEFAULT 0): Count of currently handled incidents.
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP): Registration timestamp.
- `updated_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP): Last profile modification.

### 4.2 `incidents` Table
Stores emergency reports, dynamic question answers, department routing, triage status, and dispatch links:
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
- `department` (TEXT): Automatically resolved responsible department (or `NULL` if unmapped).
- `dispatcher_id` (TEXT): ID of the Dispatcher who assigned the responder.
- `dispatcher_name` (TEXT): Name of the Dispatcher who assigned the responder.
- `specific_questions` (TEXT): JSON-encoded key-value dictionary of dynamic questionnaire answers.
- `emergency_feedback` (TEXT): First-aid guidance displayed during submission.
- `assigned_responders` (TEXT): JSON-encoded list of recommended agency roles.
- `attachments` (TEXT): JSON-encoded array of file paths.
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP): Timestamp created.
- `updated_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP): Timestamp last updated.

### 4.3 `user_profiles` Table
Stores extended contact and workplace details managed via `profile.py`:
- `user_id` (TEXT, PRIMARY KEY, FOREIGN KEY -> `users.id`): Associated user.
- `full_name`, `address`, `phone`, `backup_numbers` (JSON), `email`, `backup_addresses` (JSON), `country`, `city`, `responder_category`, `responder_role`, `work_position`, `extra_json` (JSON).

---

## 5. User Roles & Access Control

| Role | Access Scope & Responsibilities |
|---|---|
| **System Admin** (`admin`) | Full system-wide oversight. Monitors KPIs, unmapped category alerts, and departments lacking active dispatchers; reviews, filters, and manually dispatches incidents; creates Dispatcher accounts, assigns/changes Dispatcher departments, and activates/deactivates accounts; inspects User Dossiers, Case Files, and Analytics. |
| **Department Dispatcher** (`dispatcher`) | Department-scoped triage and dispatch (`Medical`, `Fire & Rescue`, `Police`, or `Disaster Management`). Views incidents automatically routed to their department; inspects incident details, priority, and reporter info; views and assigns only eligible responders from their own department; monitors active progress and department history. Cannot view/manage other departments, assign external responders, change their own department, or access Admin tools. |
| **First Responder** (`responder`) | Emergency intake & field operations. Views available emergency incidents matched to their specialization category and receives assignments from Dispatchers or Admin; accepts assignments (`ongoing`, status `busy`); marks resolved emergencies as `solved` (reverting status to `available` when active incidents reach 0). |
| **Citizen / Reporter** (`reporter`) | Emergency reporting & tracking. Submits incident reports through dynamic category/type wizards; uploads supporting file attachments; receives instantaneous safety instructions; tracks status of personal submissions in real time. |

---

## 6. Department Routing & Edge-Case Handling

### 6.1 Category-to-Department Mapping (`incident_data/departments.py`)
All 15 incident categories (85 sub-types) map automatically at report submission and database backfill:
- **Medical**: `medical`, `public_health_incident`
- **Fire & Rescue**: `fire`, `hazardous_material`, `marine_incident`
- **Police**: `police`, `traffic`, `special_situations`, `crowd_control`, `cyber_incident`
- **Disaster Management**: `natural_disaster`, `weather_alert`, `infrastructure_failure`, `utility_emergency`, `aviation_incident`

### 6.2 Backend Validation & Edge Cases
- **Cross-Department Enforcement (`database.py`)**: `assign_incident()` enforces backend `PermissionError` checks verifying that an active Dispatcher can only assign incidents belonging to their department to active responders within that same department.
- **Duplicate Assignment Guard**: `assign_incident()` raises `ValueError` if an incident is already `assigned` or `ongoing` unless `allow_reassign=True` is explicitly confirmed.
- **Deactivated Accounts (`auth_window.py`, `database.py`)**: Accounts with `is_active = 0` or `status = 'deactivated'` are blocked from logging in and from dispatching incidents.
- **No Active Dispatcher / Unmapped Category (`admin_dashboard.py`, `admin_incidents.py`)**: Incidents with unmapped categories (`department IS NULL`) or pending incidents in a department with no active Dispatcher remain pending and trigger alert banners on the Admin Dashboard and an `Unmapped Review` tab in Admin Incidents.
- **No Available Responder (`dispatcher_dialogs.py`)**: Displays a clear empty-state notice and disables dispatch confirmation when no eligible responders exist for the department.

---

## 7. Quick Start & Seeded Accounts

1. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
2. **Run the application**:
   ```powershell
   python main.py
   ```
3. **Seeded Login Credentials**:
   All default accounts (Admin, 4 Department Dispatchers, 4 Responders, and 2 Reporters) are seeded automatically into `emergency_response.db` on startup and documented in [ers_users.csv](file:///d:/Ashik%20Time%20pass/Univercity/7th%20semester/soft/Lab/emergency_response_app/ers_users.csv).

---

## 8. Planned Features & Remaining Work

| Area | Status / File Reference | Description of Remaining Work |
|---|---|---|
| **Password Change Dialog** | `profile.py` (`change_password`) | Currently shows a placeholder message; needs a password update dialog connected to `db.update_user`. |
| **Self-Service Password Recovery** | `auth_window.py` (`handle_recovery`) | Verifies email/phone and directs users to contact Admin; lacks automated email/token reset. |
| **Profile Photo Persistence** | `profile.py` & `user_dossier.py` | Local avatar preview is not persisted to `user_profiles.extra_json`. |
| **P5 Minimal Priority Taxonomy** | `incident_data/incident_priority.py` | `P5_MINIMAL` list is reserved for future non-emergency/informational events. |
| **Attachment File Viewing** | `admin/case_file.py` & `admin/admin_dialogs.py` | Attachment paths are stored in `incidents.attachments`, but an inline file viewer/launcher can be added. |
| **Networked Multi-User Concurrency** | `database.py` | Currently uses local SQLite with UI polling; a client-server backend (REST/WebSocket) would be needed for distributed multi-user deployment. |
