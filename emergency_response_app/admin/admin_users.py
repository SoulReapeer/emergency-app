# admin/admin_users.py
import hashlib
import uuid
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QLineEdit,
    QGridLayout, QComboBox, QDialog, QMessageBox
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from dialogs import FeedbackAlert
from models import User
from incident_data.departments import (
    ALL_DEPARTMENTS,
    DEPARTMENT_MEDICAL,
    DEPARTMENT_FIRE,
    DEPARTMENT_POLICE,
    DEPARTMENT_DISASTER,
)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


class CreateDispatcherDialog(QDialog):
    """Modal dialog for Admin to create a new Dispatcher account with department assignment."""

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Create Dispatcher Account")
        self.setFixedWidth(460)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {styles.COLOR_BG_CARD};
                border: 1px solid {styles.COLOR_BORDER};
                border-radius: 10px;
            }}
        """)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        title = QLabel("Create Dispatcher")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(title)

        sub = QLabel("Assign a dedicated department to route emergency incidents.")
        sub.setFont(QFont("Arial", 11))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(sub)

        # Fields
        layout.addWidget(self._make_label("Full Name *"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g. Officer James Gordon")
        self.name_input.setStyleSheet(styles.INPUT_STYLE)
        self.name_input.setFixedHeight(36)
        layout.addWidget(self.name_input)

        layout.addWidget(self._make_label("Username *"))
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("e.g. disp_police")
        self.user_input.setStyleSheet(styles.INPUT_STYLE)
        self.user_input.setFixedHeight(36)
        layout.addWidget(self.user_input)

        layout.addWidget(self._make_label("Email Address *"))
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("e.g. jgordon@ers.gov")
        self.email_input.setStyleSheet(styles.INPUT_STYLE)
        self.email_input.setFixedHeight(36)
        layout.addWidget(self.email_input)

        layout.addWidget(self._make_label("Phone Number *"))
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("e.g. 555-0103")
        self.phone_input.setStyleSheet(styles.INPUT_STYLE)
        self.phone_input.setFixedHeight(36)
        layout.addWidget(self.phone_input)

        layout.addWidget(self._make_label("Password *"))
        self.pw_input = QLineEdit()
        self.pw_input.setPlaceholderText("Min 6 characters")
        self.pw_input.setEchoMode(QLineEdit.Password)
        self.pw_input.setStyleSheet(styles.INPUT_STYLE)
        self.pw_input.setFixedHeight(36)
        layout.addWidget(self.pw_input)

        layout.addWidget(self._make_label("Department *"))
        self.dept_combo = QComboBox()
        self.dept_combo.addItems(ALL_DEPARTMENTS)
        self.dept_combo.setStyleSheet(styles.COMBO_STYLE)
        self.dept_combo.setFixedHeight(36)
        layout.addWidget(self.dept_combo)

        layout.addSpacing(10)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(36)
        cancel_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton("Create Account")
        save_btn.setFixedHeight(36)
        save_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        save_btn.clicked.connect(self.save_dispatcher)
        btn_row.addWidget(save_btn)

        layout.addLayout(btn_row)

    def _make_label(self, text):
        lbl = QLabel(text)
        lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        return lbl

    def save_dispatcher(self):
        name = self.name_input.text().strip()
        username = self.user_input.text().strip()
        email = self.email_input.text().strip()
        phone = self.phone_input.text().strip()
        password = self.pw_input.text().strip()
        department = self.dept_combo.currentText().strip()

        if not name or not username or not email or not phone or not password:
            QMessageBox.warning(self, "Validation", "All fields marked with * are required.")
            return

        if len(password) < 6:
            QMessageBox.warning(self, "Validation", "Password must be at least 6 characters.")
            return

        if self.db.get_user_by_username(username):
            QMessageBox.warning(self, "Validation", f"Username '{username}' already exists.")
            return

        if self.db.get_user_by_email(email):
            QMessageBox.warning(self, "Validation", f"Email '{email}' is already registered.")
            return

        user_id = self.db.get_next_user_id("dispatcher")
        new_disp = User(
            id=user_id,
            name=name,
            username=username,
            email=email,
            password=hash_password(password),
            role="dispatcher",
            phone=phone,
            department=department,
            is_active=1,
            status="available"
        )
        self.db.create_user(new_disp)
        self.accept()


class ChangeDepartmentDialog(QDialog):
    """Modal dialog for Admin to change a Dispatcher's department."""

    def __init__(self, user, db, parent=None):
        super().__init__(parent)
        self.user = user
        self.db = db
        self.setWindowTitle("Change Dispatcher Department")
        self.setFixedWidth(420)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {styles.COLOR_BG_CARD};
                border: 1px solid {styles.COLOR_BORDER};
                border-radius: 10px;
            }}
        """)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Change Department")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(title)

        curr_dept = getattr(user, "department", "None") or "None"
        info = QLabel(f"Dispatcher: <b>{user.name}</b> ({user.id})<br>Current Department: <span style='color: #c084fc;'>{curr_dept}</span>")
        info.setFont(QFont("Arial", 11))
        info.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        layout.addWidget(info)

        lbl = QLabel("Select New Department:")
        lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(lbl)

        self.dept_combo = QComboBox()
        self.dept_combo.addItems(ALL_DEPARTMENTS)
        if curr_dept in DEPARTMENTS:
            self.dept_combo.setCurrentText(curr_dept)
        self.dept_combo.setStyleSheet(styles.COMBO_STYLE)
        self.dept_combo.setFixedHeight(36)
        layout.addWidget(self.dept_combo)

        layout.addSpacing(10)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(36)
        cancel_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton("Save Department")
        save_btn.setFixedHeight(36)
        save_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        save_btn.clicked.connect(self.save_department)
        btn_row.addWidget(save_btn)

        layout.addLayout(btn_row)

    def save_department(self):
        new_dept = self.dept_combo.currentText().strip()
        self.db.update_user_department(self.user.id, new_dept)
        self.user.department = new_dept
        self.accept()


class AdminUsers(QWidget):
    """
    Figma-accurate User Management directory screen (Screenshot 3 & Empty state 21).
    """

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.all_users = []
        self.filtered_users = []

        self.init_ui()
        self.load_users()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_users)
        self.timer.start(5000)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel("User Management")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel("Manage account availability and inspect user activity")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        root_layout.addLayout(title_lay)

        # ── Filters row ──────────────────────────────────────────────────────
        filters_row = QHBoxLayout()
        filters_row.setSpacing(14)

        # Search field
        s_lay = QVBoxLayout()
        s_lay.setSpacing(4)
        s_lbl = QLabel("Search name, email or username")
        s_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        s_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search users...")
        self.search_input.setFixedHeight(36)
        self.search_input.setStyleSheet(styles.INPUT_STYLE)
        self.search_input.textChanged.connect(self.apply_filters)
        s_lay.addWidget(s_lbl)
        s_lay.addWidget(self.search_input)
        filters_row.addLayout(s_lay, 3)

        # Role filter
        r_lay = QVBoxLayout()
        r_lay.setSpacing(4)
        r_lbl = QLabel("Role")
        r_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        r_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.role_filter = QComboBox()
        self.role_filter.addItems(["All roles", "Admin", "Reporter", "Responder", "Dispatcher"])
        self.role_filter.setFixedHeight(36)
        self.role_filter.setStyleSheet(styles.COMBO_STYLE)
        self.role_filter.currentTextChanged.connect(self.apply_filters)
        r_lay.addWidget(r_lbl)
        r_lay.addWidget(self.role_filter)
        filters_row.addLayout(r_lay, 1)

        # Action: Create Dispatcher button
        act_lay = QVBoxLayout()
        act_lay.setSpacing(4)
        act_lbl = QLabel("Actions")
        act_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        act_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        create_btn = QPushButton("+ Create Dispatcher")
        create_btn.setFixedHeight(36)
        create_btn.setCursor(Qt.PointingHandCursor)
        create_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        create_btn.clicked.connect(self.open_create_dispatcher)
        act_lay.addWidget(act_lbl)
        act_lay.addWidget(create_btn)
        filters_row.addLayout(act_lay, 1)

        root_layout.addLayout(filters_row)

        # Sub summary bar
        self.summary_bar = QLabel("0 users · 0 responders · 0 dispatchers · Manage account availability & departments.")
        self.summary_bar.setFont(QFont("Arial", 11))
        self.summary_bar.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        root_layout.addWidget(self.summary_bar)

        # ── Cards Container inside Scroll Area ───────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        self.cards_container = QWidget()
        self.grid_layout = QGridLayout(self.cards_container)
        self.grid_layout.setContentsMargins(0, 4, 0, 4)
        self.grid_layout.setHorizontalSpacing(16)
        self.grid_layout.setVerticalSpacing(16)

        scroll.setWidget(self.cards_container)
        root_layout.addWidget(scroll, 1)

        # ── Empty State Container (Screenshot 21) ────────────────────────────
        self.empty_box = QFrame()
        self.empty_box.setStyleSheet(styles.CARD_STYLE)
        eb_lay = QVBoxLayout(self.empty_box)
        eb_lay.setContentsMargins(24, 28, 24, 28)
        eb_lay.setSpacing(10)
        eb_lay.setAlignment(Qt.AlignCenter)

        eb_title = QLabel("No matching users")
        eb_title.setFont(QFont("Arial", 16, QFont.Bold))
        eb_title.setStyleSheet("color: #ffffff;")
        eb_lay.addWidget(eb_title)

        eb_sub = QLabel("Try a different name, email or username.")
        eb_sub.setFont(QFont("Arial", 12))
        eb_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        eb_lay.addWidget(eb_sub)

        clear_btn = QPushButton("Clear search")
        clear_btn.setFixedHeight(34)
        clear_btn.setFixedWidth(130)
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        clear_btn.clicked.connect(self.clear_search)
        eb_lay.addWidget(clear_btn)

        self.empty_box.setVisible(False)
        root_layout.addWidget(self.empty_box)

        # ── Footer ───────────────────────────────────────────────────────────
        foot_row = QHBoxLayout()
        self.foot_time = QLabel("Sample data · Local SQLite workspace")
        self.foot_time.setFont(QFont("Arial", 10))
        self.foot_time.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(self.foot_time)
        foot_row.addStretch(1)

        sqlite_lbl = QLabel("Local SQLite workspace")
        sqlite_lbl.setFont(QFont("Arial", 10))
        sqlite_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(sqlite_lbl)
        root_layout.addLayout(foot_row)

    def clear_search(self):
        self.search_input.clear()
        self.role_filter.setCurrentIndex(0)
        self.apply_filters()

    def load_users(self):
        self.all_users = self.db.get_all_users()
        total = len(self.all_users)
        resp_count = len([u for u in self.all_users if u.role == "responder"])
        disp_count = len([u for u in self.all_users if u.role == "dispatcher"])
        self.summary_bar.setText(f"{total} users · {resp_count} responders · {disp_count} dispatchers · Department & Availability management.")
        self.apply_filters()

        now_str = datetime.now().strftime("%d %b %Y, %H:%M")
        self.foot_time.setText(f"Sample data · {now_str}")

    def apply_filters(self):
        query = self.search_input.text().strip().lower()
        role_sel = self.role_filter.currentText().lower()

        filtered = []
        for u in self.all_users:
            if role_sel != "all roles" and u.role.lower() != role_sel:
                continue

            if query:
                name_m = query in (u.name or "").lower()
                email_m = query in (u.email or "").lower()
                user_m = query in (getattr(u, "username", "") or "").lower()
                id_m = query in (u.id or "").lower()
                dept_m = query in (getattr(u, "department", "") or "").lower()
                if not (name_m or email_m or user_m or id_m or dept_m):
                    continue

            filtered.append(u)

        self.filtered_users = filtered
        self._populate_grid()

    def _populate_grid(self):
        # Clear existing items in grid
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not self.filtered_users:
            self.empty_box.setVisible(True)
            self.cards_container.setVisible(False)
            return

        self.empty_box.setVisible(False)
        self.cards_container.setVisible(True)

        all_incidents = self.db.get_all_incidents()

        cols = 2
        for idx, u in enumerate(self.filtered_users):
            row = idx // cols
            col = idx % cols
            card = self._create_user_card(u, all_incidents)
            self.grid_layout.addWidget(card, row, col)

    def _create_user_card(self, user, all_incidents) -> QFrame:
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {styles.COLOR_BG_CARD};
                border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                border-radius: 8px;
            }}
        """)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(6)

        # Top row: Name bold + Department Badge + Status Badge
        top_r = QHBoxLayout()
        name_lbl = QLabel(user.name)
        name_lbl.setFont(QFont("Arial", 13, QFont.Bold))
        name_lbl.setStyleSheet("color: #ffffff; border: none;")
        top_r.addWidget(name_lbl)
        top_r.addStretch(1)

        # Department badge if applicable
        if getattr(user, "department", None):
            dept_badge = QLabel(f" {user.department} ")
            dept_badge.setFont(QFont("Arial", 10, QFont.Bold))
            dept_badge.setStyleSheet("""
                QLabel {
                    background-color: #3b1652;
                    color: #d8b4fe;
                    border: 1px solid #6b21a8;
                    border-radius: 4px;
                    padding: 2px 6px;
                }
            """)
            top_r.addWidget(dept_badge)

        # Active vs Deactivated badge
        is_active = getattr(user, 'is_active', 1) == 1 and (user.status or "").lower() != "deactivated"
        if not is_active:
            deact_badge = QLabel("Deactivated")
            deact_badge.setFont(QFont("Arial", 10, QFont.Bold))
            deact_badge.setStyleSheet("""
                QLabel {
                    background-color: #3b1111;
                    color: #fca5a5;
                    border: 1px solid #7f1d1d;
                    border-radius: 4px;
                    padding: 2px 6px;
                }
            """)
            top_r.addWidget(deact_badge)
        else:
            is_avail = (user.status or "available").lower() in ("available", "active")
            badge_txt = "Available" if is_avail else "Busy"
            status_badge = QLabel(badge_txt)
            status_badge.setStyleSheet(styles.availability_badge_style(badge_txt))
            top_r.addWidget(status_badge)

        lay.addLayout(top_r)

        # Subtitle: id · Role · @username
        uname = getattr(user, "username", "") or user.id
        sub_info = f"{user.id} · {user.role.title()} · @{uname}"
        sub_lbl = QLabel(sub_info)
        sub_lbl.setFont(QFont("Arial", 11))
        sub_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        lay.addWidget(sub_lbl)

        # Email & activity stats
        if user.role == "dispatcher":
            dept = getattr(user, 'department', '') or "Unassigned"
            dept_incidents = self.db.get_incidents_by_department(dept) if dept != "Unassigned" else []
            active_cnt = len([i for i in dept_incidents if (i.status or "").lower() in ("assigned", "ongoing")])
            pending_cnt = len([i for i in dept_incidents if (i.status or "").lower() in ("reported", "pending")])
            act_txt = f"{user.email} · {dept} Department · {pending_cnt} queued · {active_cnt} active"
        elif user.role == "responder":
            active_cnt = len([i for i in all_incidents if i.responder_id == user.id and (i.status or "").lower() in ("assigned", "ongoing")])
            spec = user.responder_category or "General"
            act_txt = f"{user.email} · {spec} · {active_cnt} active"
        elif user.role == "reporter":
            rep_cnt = len([i for i in all_incidents if i.reporter_id == user.id])
            act_txt = f"{user.email} · {rep_cnt} reports"
        else:
            act_txt = f"{user.email} · System Administrator"

        act_lbl = QLabel(act_txt)
        act_lbl.setFont(QFont("Arial", 11))
        act_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        lay.addWidget(act_lbl)

        lay.addSpacing(6)

        # Action Buttons row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        dos_btn = QPushButton("View dossier")
        dos_btn.setFixedHeight(32)
        dos_btn.setCursor(Qt.PointingHandCursor)
        dos_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        dos_btn.clicked.connect(lambda _, u=user: self.open_dossier(u))
        btn_row.addWidget(dos_btn)

        # Dispatcher specific button: Change Department
        if user.role == "dispatcher":
            dept_btn = QPushButton("Change Dept")
            dept_btn.setFixedHeight(32)
            dept_btn.setCursor(Qt.PointingHandCursor)
            dept_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            dept_btn.clicked.connect(lambda _, u=user: self.open_change_department(u))
            btn_row.addWidget(dept_btn)

        # Responder specific button: Set Busy / Available
        if user.role == "responder":
            is_avail = (user.status or "available").lower() in ("available", "active")
            toggle_txt = "Set Busy" if is_avail else "Set Available"
            tog_btn = QPushButton(toggle_txt)
            tog_btn.setFixedHeight(32)
            tog_btn.setCursor(Qt.PointingHandCursor)
            tog_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            tog_btn.clicked.connect(lambda _, u=user: self.toggle_user_status(u))
            btn_row.addWidget(tog_btn)

        # Activate / Deactivate button for all accounts except the current admin
        if user.role != "admin":
            if is_active:
                deact_btn = QPushButton("Deactivate")
                deact_btn.setFixedHeight(32)
                deact_btn.setCursor(Qt.PointingHandCursor)
                deact_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #2b1111;
                        color: #fca5a5;
                        border: 1px solid #7f1d1d;
                        border-radius: 6px;
                        font-size: 11px;
                        padding: 0 10px;
                    }
                    QPushButton:hover {
                        background-color: #451212;
                    }
                """)
                deact_btn.clicked.connect(lambda _, u=user: self.toggle_active_status(u, False))
                btn_row.addWidget(deact_btn)
            else:
                act_btn = QPushButton("Activate")
                act_btn.setFixedHeight(32)
                act_btn.setCursor(Qt.PointingHandCursor)
                act_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #0d2818;
                        color: #86efac;
                        border: 1px solid #14532d;
                        border-radius: 6px;
                        font-size: 11px;
                        padding: 0 10px;
                    }
                    QPushButton:hover {
                        background-color: #143d24;
                    }
                """)
                act_btn.clicked.connect(lambda _, u=user: self.toggle_active_status(u, True))
                btn_row.addWidget(act_btn)

        btn_row.addStretch(1)
        lay.addLayout(btn_row)

        return card

    def open_create_dispatcher(self):
        dlg = CreateDispatcherDialog(self.db, parent=self)
        if dlg.exec_() == QDialog.Accepted:
            self.load_users()

    def open_change_department(self, user):
        dlg = ChangeDepartmentDialog(user, self.db, parent=self)
        if dlg.exec_() == QDialog.Accepted:
            self.load_users()

    def toggle_active_status(self, user, activate: bool):
        self.db.update_user_active_status(user.id, activate)
        user.is_active = 1 if activate else 0
        user.status = "available" if activate else "deactivated"
        self.load_users()

    def open_dossier(self, user):
        top = self.window()
        if hasattr(top, "open_user_dossier"):
            top.open_user_dossier(user)

    def toggle_user_status(self, user):
        is_avail = (user.status or "available").lower() in ("available", "active")
        new_status = "busy" if is_avail else "available"

        conn = self.db.get_connection()
        c = conn.cursor()
        c.execute("UPDATE users SET status = ? WHERE id = ?", (new_status, user.id))
        conn.commit()
        conn.close()

        user.status = new_status
        self.load_users()
        self.load_users()
