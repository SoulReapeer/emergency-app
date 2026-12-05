# database.py
import hashlib
import sqlite3
import json
from datetime import datetime
from models import User, Incident
from incident_data.departments import (
    DEPARTMENT_MEDICAL,
    DEPARTMENT_FIRE,
    DEPARTMENT_POLICE,
    DEPARTMENT_DISASTER,
    ALL_DEPARTMENTS,
    get_department_for_category,
    get_department_for_incident_type,
    get_department_for_responder,
)


class Database:
    def __init__(self, db_name="emergency_response.db"):
        self.db_name = db_name
        self.init_database()

    def get_connection(self):
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL,
                phone TEXT,
                gender TEXT,
                date_of_birth TEXT,
                responder_category TEXT,
                status TEXT DEFAULT 'available',
                active_incidents INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Incidents table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS incidents (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                reporter_id TEXT NOT NULL,
                reporter_name TEXT NOT NULL,
                responder_id TEXT,
                responder_name TEXT,
                incident_category TEXT,
                specific_questions TEXT,
                emergency_feedback TEXT,
                assigned_responders TEXT,
                attachments TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (reporter_id) REFERENCES users (id),
                FOREIGN KEY (responder_id) REFERENCES users (id)
            )
        ''')

        # Migrations: Add new columns if not already present
        # users: department, is_active
        cursor.execute("PRAGMA table_info(users)")
        user_cols = [r["name"] for r in cursor.fetchall()]

        if "department" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN department TEXT")
        if "is_active" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1")

        # incidents: attachments, department, dispatcher_id, dispatcher_name
        cursor.execute("PRAGMA table_info(incidents)")
        inc_cols = [r["name"] for r in cursor.fetchall()]

        if "attachments" not in inc_cols:
            cursor.execute("ALTER TABLE incidents ADD COLUMN attachments TEXT")
        if "department" not in inc_cols:
            cursor.execute("ALTER TABLE incidents ADD COLUMN department TEXT")
        if "dispatcher_id" not in inc_cols:
            cursor.execute("ALTER TABLE incidents ADD COLUMN dispatcher_id TEXT")
        if "dispatcher_name" not in inc_cols:
            cursor.execute("ALTER TABLE incidents ADD COLUMN dispatcher_name TEXT")

        conn.commit()

        # Seed default admin user
        cursor.execute('''
            INSERT OR IGNORE INTO users (id, name, username, email, password, role, status, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('admin001', 'System Admin', 'Admin', 'admin@ers.com',
              hashlib.sha256("Admin@123".encode()).hexdigest(), 'admin', 'available', 1))

        # Seed sample responders across departments
        responders_seed = [
            ('resp001', 'John Responder', 'john_responder', 'responder@ers.com',
             hashlib.sha256("Resp@123".encode()).hexdigest(), 'responder', 'available', 'Fire', DEPARTMENT_FIRE, 1),
            ('resp002', 'Sarah Medic', 'sarah_medic', 'medic@ers.com',
             hashlib.sha256("Medic@123".encode()).hexdigest(), 'responder', 'available', 'Medical', DEPARTMENT_MEDICAL, 1),
            ('resp003', 'Officer Owen Brooks', 'owen_brooks', 'police@ers.com',
             hashlib.sha256("Resp@123".encode()).hexdigest(), 'responder', 'available', 'Police', DEPARTMENT_POLICE, 1),
            ('resp004', 'Elena Ruiz', 'elena_ruiz', 'disaster@ers.com',
             hashlib.sha256("Resp@123".encode()).hexdigest(), 'responder', 'available', 'Disaster Management', DEPARTMENT_DISASTER, 1),
        ]
        for r_data in responders_seed:
            cursor.execute('''
                INSERT OR IGNORE INTO users (id, name, username, email, password, role, status, responder_category, department, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', r_data)
            # Update department if it was NULL
            cursor.execute("UPDATE users SET department = ? WHERE id = ? AND (department IS NULL OR department = '')",
                           (r_data[8], r_data[0]))

        # Seed default Dispatchers for each of the 4 departments
        dispatchers_seed = [
            ('disp001', 'Dr. Alan Grant', 'disp_medical', 'dispatcher.medical@ers.com',
             hashlib.sha256("Disp@123".encode()).hexdigest(), 'dispatcher', 'available', '', DEPARTMENT_MEDICAL, 1),
            ('disp002', 'Chief Marcus Vance', 'disp_fire', 'dispatcher.fire@ers.com',
             hashlib.sha256("Disp@123".encode()).hexdigest(), 'dispatcher', 'available', '', DEPARTMENT_FIRE, 1),
            ('disp003', 'Lt. James Gordon', 'disp_police', 'dispatcher.police@ers.com',
             hashlib.sha256("Disp@123".encode()).hexdigest(), 'dispatcher', 'available', '', DEPARTMENT_POLICE, 1),
            ('disp004', 'Director Sarah Connor', 'disp_disaster', 'dispatcher.disaster@ers.com',
             hashlib.sha256("Disp@123".encode()).hexdigest(), 'dispatcher', 'available', '', DEPARTMENT_DISASTER, 1),
        ]
        for d_data in dispatchers_seed:
            cursor.execute('''
                INSERT OR IGNORE INTO users (id, name, username, email, password, role, status, responder_category, department, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', d_data)

        # Seed sample reporters
        cursor.execute('''
            INSERT OR IGNORE INTO users 
            (id, name, username, email, password, role, status, phone, gender, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('rept001', 'Alex Reporter', 'alex_reporter', 'alex@ers.com',
              hashlib.sha256("Report@123".encode()).hexdigest(), 'reporter', 'active', '01710000001', 'Male', 1))

        cursor.execute('''
            INSERT OR IGNORE INTO users 
            (id, name, username, email, password, role, status, phone, gender, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('rept002', 'Maya Citizen', 'maya_citizen', 'maya@ers.com',
              hashlib.sha256("Citizen@123".encode()).hexdigest(), 'reporter', 'active', '01710000002', 'Female', 1))

        # Backfill departments on existing incidents that have none
        cursor.execute("SELECT id, type, incident_category FROM incidents WHERE department IS NULL OR department = ''")
        unmapped_incidents = cursor.fetchall()
        for inc_row in unmapped_incidents:
            dept = get_department_for_category(inc_row["incident_category"]) or get_department_for_incident_type(inc_row["type"])
            if dept:
                cursor.execute("UPDATE incidents SET department = ? WHERE id = ?", (dept, inc_row["id"]))

        conn.commit()
        conn.close()

    # ── User Operations ──────────────────────────────────────────────────────

    def create_user(self, user):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO users (id, name, username, email, password, role, phone, gender, date_of_birth, responder_category, status, department, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user.id, user.name, getattr(user, 'username', ''), user.email, user.password, user.role,
              getattr(user, 'phone', ''), getattr(user, 'gender', ''), getattr(user, 'date_of_birth', ''),
              getattr(user, 'responder_category', ''), getattr(user, 'status', 'available'),
              getattr(user, 'department', ''), getattr(user, 'is_active', 1)))
        conn.commit()
        conn.close()

    def get_user_by_username(self, username):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? COLLATE NOCASE', (username,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_user(row)
        return None

    def get_user_by_email(self, email):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ? COLLATE NOCASE', (email,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_user(row)
        return None

    def get_user_by_id(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_user(row)
        return None

    def get_user_by_email_and_phone(self, email, phone):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ? COLLATE NOCASE AND phone = ?', (email, phone))
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_user(row)
        return None

    def get_all_users(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_user(row) for row in rows]

    def get_responders(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE role = "responder" AND is_active = 1')
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_user(row) for row in rows]

    def get_dispatchers(self, department: str = None):
        """Returns all dispatchers, optionally filtered by department."""
        conn = self.get_connection()
        cursor = conn.cursor()
        if department:
            cursor.execute('SELECT * FROM users WHERE role = "dispatcher" AND department = ? ORDER BY created_at DESC', (department,))
        else:
            cursor.execute('SELECT * FROM users WHERE role = "dispatcher" ORDER BY created_at DESC')
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_user(row) for row in rows]

    def get_responders_by_department(self, department: str, only_available: bool = False):
        """
        Returns eligible responders belonging to a specific department.
        Considers both explicit user.department and mapped responder_category.
        """
        all_resps = self.get_responders()
        eligible = []
        for r in all_resps:
            r_dept = get_department_for_responder(r)
            if r_dept == department:
                if only_available:
                    if (r.status or "").lower() in ("available", "active") and getattr(r, 'active_incidents', 0) == 0:
                        eligible.append(r)
                else:
                    eligible.append(r)
        return eligible

    def update_user(self, user):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE users SET 
            name=?, username=?, email=?, password=?, role=?, phone=?, gender=?,
            date_of_birth=?, responder_category=?, status=?, active_incidents=?,
            department=?, is_active=?, updated_at=?
            WHERE id=?
        ''', (user.name, user.username, user.email, user.password, user.role, 
              user.phone, user.gender, user.date_of_birth, user.responder_category,
              user.status, user.active_incidents, getattr(user, 'department', ''),
              getattr(user, 'is_active', 1), datetime.now().isoformat(), user.id))
        conn.commit()
        conn.close()

    def update_user_status(self, user_id, new_status):
        """Update user availability status (e.g. available, busy)."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users
            SET status = ?, updated_at = ?
            WHERE id = ?
        """, (new_status, datetime.now().isoformat(), user_id))
        conn.commit()
        conn.close()

    def update_user_active_status(self, user_id: str, is_active: int):
        """Activate (1) or Deactivate (0) a user account."""
        is_active_int = 1 if is_active else 0
        conn = self.get_connection()
        cursor = conn.cursor()
        # Also sync status string for backward compatibility
        status_str = "available" if is_active_int == 1 else "deactivated"
        cursor.execute("""
            UPDATE users
            SET is_active = ?, status = ?, updated_at = ?
            WHERE id = ?
        """, (is_active_int, status_str, datetime.now().isoformat(), user_id))
        conn.commit()
        conn.close()

    def update_user_department(self, user_id: str, department: str):
        """Update a Dispatcher's or Responder's department."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users
            SET department = ?, updated_at = ?
            WHERE id = ?
        """, (department, datetime.now().isoformat(), user_id))
        conn.commit()
        conn.close()

    def update_user_active_incidents(self, user_id: str, count: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        status_val = "available" if count == 0 else "busy"
        cursor.execute("""
            UPDATE users
            SET active_incidents = ?, status = ?, updated_at = ?
            WHERE id = ?
        """, (count, status_val, datetime.now().isoformat(), user_id))
        conn.commit()
        conn.close()

    def get_next_user_id(self, role: str):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users WHERE role = ?', (role,))
        count = cursor.fetchone()[0]
        conn.close()
        prefix = "admin" if role == "admin" else "resp" if role == "responder" else "disp" if role == "dispatcher" else "rept"
        return f"{prefix}{count + 1:03d}"

    def _row_to_user(self, row):
        keys = row.keys() if hasattr(row, 'keys') else []
        return User(
            id=row["id"] if "id" in keys else row[0],
            name=row["name"] if "name" in keys else row[1],
            username=row["username"] if "username" in keys else row[2],
            email=row["email"] if "email" in keys else row[3],
            password=row["password"] if "password" in keys else row[4],
            role=row["role"] if "role" in keys else row[5],
            phone=row["phone"] or "" if "phone" in keys else (row[6] or ""),
            gender=row["gender"] or "" if "gender" in keys else (row[7] or ""),
            date_of_birth=row["date_of_birth"] or "" if "date_of_birth" in keys else (row[8] or ""),
            responder_category=row["responder_category"] or "" if "responder_category" in keys else (row[9] or ""),
            status=row["status"] or "available" if "status" in keys else (row[10] or "available"),
            active_incidents=row["active_incidents"] if ("active_incidents" in keys and row["active_incidents"] is not None) else (row[11] if len(row) > 11 and row[11] is not None else 0),
            created_at=datetime.fromisoformat(row["created_at"]) if ("created_at" in keys and isinstance(row["created_at"], str)) else (datetime.fromisoformat(row[12]) if len(row) > 12 and isinstance(row[12], str) else datetime.now()),
            department=row["department"] if ("department" in keys and row["department"]) else (row[14] if len(row) > 14 and row[14] else ""),
            is_active=row["is_active"] if ("is_active" in keys and row["is_active"] is not None) else (row[15] if len(row) > 15 and row[15] is not None else 1),
        )

    # ── Incident Operations ──────────────────────────────────────────────────

    def create_incident(self, incident):
        # Automatically resolve department if not provided
        if not getattr(incident, 'department', None):
            incident.department = get_department_for_category(incident.incident_category) or get_department_for_incident_type(incident.type)

        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO incidents 
            (id, type, location, description, priority, status, reporter_id, reporter_name, 
            incident_category, specific_questions, emergency_feedback, assigned_responders,
            attachments, department, dispatcher_id, dispatcher_name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            incident.id, incident.type, incident.location, incident.description, 
            incident.priority, incident.status, incident.reporter_id, 
            incident.reporter_name, incident.incident_category,
            json.dumps(incident.specific_questions), incident.emergency_feedback,
            json.dumps(incident.assigned_responders),
            json.dumps(getattr(incident, 'attachments', [])),
            getattr(incident, 'department', None),
            getattr(incident, 'dispatcher_id', None),
            getattr(incident, 'dispatcher_name', None),
            incident.created_at, incident.updated_at
        ))
        conn.commit()
        conn.close()

    def get_incident_by_id(self, incident_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM incidents WHERE id = ?', (incident_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_incident(row)
        return None

    def get_all_incidents(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM incidents ORDER BY created_at DESC')
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_incident(row) for row in rows]

    def get_incidents_by_department(self, department: str):
        """Returns all incidents routed to a specific department."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM incidents WHERE department = ? ORDER BY created_at DESC', (department,))
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_incident(row) for row in rows]

    def get_unmapped_incidents(self):
        """Returns all incidents that do not map to any recognized department (needs Admin review)."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM incidents 
            WHERE department IS NULL OR department = '' OR department = 'Unassigned'
            ORDER BY created_at DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_incident(row) for row in rows]

    def get_incidents_by_reporter(self, reporter_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM incidents WHERE reporter_id = ? ORDER BY created_at DESC', (reporter_id,))
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_incident(row) for row in rows]

    def get_incidents_by_responder(self, responder_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM incidents WHERE responder_id = ? ORDER BY created_at DESC', (responder_id,))
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_incident(row) for row in rows]

    def update_incident(self, incident):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE incidents SET 
            type=?, location=?, description=?, priority=?, status=?, 
            reporter_id=?, reporter_name=?, responder_id=?, responder_name=?, 
            incident_category=?, specific_questions=?, emergency_feedback=?,
            assigned_responders=?, department=?, dispatcher_id=?, dispatcher_name=?, updated_at=?
            WHERE id=?
        ''', (
            incident.type, incident.location, incident.description, incident.priority,
            incident.status, incident.reporter_id, incident.reporter_name,
            incident.responder_id, incident.responder_name, incident.incident_category,
            json.dumps(incident.specific_questions), incident.emergency_feedback,
            json.dumps(incident.assigned_responders), getattr(incident, 'department', None),
            getattr(incident, 'dispatcher_id', None), getattr(incident, 'dispatcher_name', None),
            datetime.now().isoformat(), incident.id
        ))
        conn.commit()
        conn.close()

    def update_incident_status(self, incident_id: str, status: str):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE incidents
            SET status = ?, updated_at = ?
            WHERE id = ?
        """, (status, datetime.now().isoformat(), incident_id))
        conn.commit()
        conn.close()

    def assign_incident(self, incident_id: str, responder_id: str, responder_name: str,
                        dispatcher_id: str = None, dispatcher_name: str = None,
                        allow_reassign: bool = False):
        """
        Assign an incident to a responder.
        Enforces backend department-level authorization when dispatched by a Dispatcher,
        and prevents accidental duplicate assignments unless allow_reassign=True.
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        # Check existing incident status & department
        cursor.execute("SELECT status, responder_id, department, incident_category FROM incidents WHERE id = ?", (incident_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            raise ValueError(f"Incident {incident_id} not found.")

        curr_status = (row["status"] or "").lower() if hasattr(row, "keys") else (row[0] or "").lower()
        curr_resp = row["responder_id"] if hasattr(row, "keys") else row[1]
        inc_dept = row["department"] if hasattr(row, "keys") else row[2]
        inc_cat = row["incident_category"] if hasattr(row, "keys") else row[3]
        if not inc_dept:
            inc_dept = get_department_for_category(inc_cat)

        if curr_resp and curr_status in ("assigned", "ongoing") and not allow_reassign:
            conn.close()
            raise ValueError(f"Incident {incident_id} is already assigned to {curr_resp}.")

        # Backend permission & department checks for Dispatcher
        if dispatcher_id:
            cursor.execute("SELECT role, department, is_active, status FROM users WHERE id = ?", (dispatcher_id,))
            disp_row = cursor.fetchone()
            if not disp_row:
                conn.close()
                raise PermissionError(f"Dispatcher {dispatcher_id} not found.")
            disp_role = (disp_row["role"] or "").lower() if hasattr(disp_row, "keys") else (disp_row[0] or "").lower()
            disp_dept = disp_row["department"] if hasattr(disp_row, "keys") else disp_row[1]
            disp_active = disp_row["is_active"] if hasattr(disp_row, "keys") else disp_row[2]
            disp_status = (disp_row["status"] or "").lower() if hasattr(disp_row, "keys") else (disp_row[3] or "").lower()

            if disp_role != "dispatcher" or disp_active == 0 or disp_status == "deactivated":
                conn.close()
                raise PermissionError("Account is not an active Dispatcher.")
            if not disp_dept or inc_dept != disp_dept:
                conn.close()
                raise PermissionError(f"Dispatcher ({disp_dept}) cannot assign incident belonging to '{inc_dept}'.")

            # Verify responder belongs to the same department and is active
            cursor.execute("SELECT * FROM users WHERE id = ?", (responder_id,))
            resp_row = cursor.fetchone()
            if not resp_row:
                conn.close()
                raise ValueError(f"Responder {responder_id} not found.")
            resp_user = self._row_to_user(resp_row)
            if getattr(resp_user, "is_active", 1) == 0 or (resp_user.status or "").lower() == "deactivated":
                conn.close()
                raise PermissionError(f"Responder {responder_id} is deactivated.")
            resp_dept = get_department_for_responder(resp_user)
            if resp_dept != disp_dept:
                conn.close()
                raise PermissionError(
                    f"Dispatcher ({disp_dept}) cannot assign responder {responder_id} from '{resp_dept}'."
                )

        # Update assignment
        if dispatcher_id:
            cursor.execute("""
                UPDATE incidents
                SET responder_id = ?, responder_name = ?, status = 'assigned',
                    dispatcher_id = ?, dispatcher_name = ?, updated_at = ?
                WHERE id = ?
            """, (responder_id, responder_name, dispatcher_id, dispatcher_name,
                  datetime.now().isoformat(), incident_id))
        else:
            cursor.execute("""
                UPDATE incidents
                SET responder_id = ?, responder_name = ?, status = 'assigned', updated_at = ?
                WHERE id = ?
            """, (responder_id, responder_name, datetime.now().isoformat(), incident_id))

        conn.commit()
        conn.close()

    def assign_responder(self, incident_id, responder_id, responder_name):
        """Backward-compatible alias for assign_incident."""
        return self.assign_incident(incident_id, responder_id, responder_name)

    def _row_to_incident(self, row):
        keys = row.keys() if hasattr(row, 'keys') else []
        return Incident(
            id=row["id"] if "id" in keys else row[0],
            type=row["type"] if "type" in keys else row[1],
            location=row["location"] if "location" in keys else row[2],
            description=row["description"] if "description" in keys else row[3],
            priority=row["priority"] if "priority" in keys else row[4],
            status=row["status"] if "status" in keys else row[5],
            reporter_id=row["reporter_id"] if "reporter_id" in keys else row[6],
            reporter_name=row["reporter_name"] if "reporter_name" in keys else row[7],
            responder_id=row["responder_id"] if "responder_id" in keys else row[8],
            responder_name=row["responder_name"] if "responder_name" in keys else row[9],
            incident_category=row["incident_category"] if "incident_category" in keys else row[10],
            specific_questions=json.loads(row["specific_questions"]) if ("specific_questions" in keys and row["specific_questions"]) else (json.loads(row[11]) if len(row) > 11 and row[11] else {}),
            emergency_feedback=row["emergency_feedback"] if "emergency_feedback" in keys else (row[12] if len(row) > 12 else ""),
            assigned_responders=json.loads(row["assigned_responders"]) if ("assigned_responders" in keys and row["assigned_responders"]) else (json.loads(row[13]) if len(row) > 13 and row[13] else []),
            attachments=json.loads(row["attachments"]) if ("attachments" in keys and row["attachments"]) else (json.loads(row[14]) if len(row) > 14 and row[14] else []),
            created_at=datetime.fromisoformat(row["created_at"]) if ("created_at" in keys and isinstance(row["created_at"], str)) else (datetime.fromisoformat(row[15]) if len(row) > 15 and isinstance(row[15], str) else datetime.now()),
            updated_at=datetime.fromisoformat(row["updated_at"]) if ("updated_at" in keys and isinstance(row["updated_at"], str)) else (datetime.fromisoformat(row[16]) if len(row) > 16 and isinstance(row[16], str) else datetime.now()),
            department=row["department"] if ("department" in keys and row["department"]) else (get_department_for_category(row["incident_category"] if "incident_category" in keys else row[10])),
            dispatcher_id=row["dispatcher_id"] if "dispatcher_id" in keys else (row[18] if len(row) > 18 else None),
            dispatcher_name=row["dispatcher_name"] if "dispatcher_name" in keys else (row[19] if len(row) > 19 else None),
        )
