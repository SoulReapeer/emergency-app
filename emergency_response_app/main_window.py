# main_window.py
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QMessageBox,
    QLabel, QPushButton, QFrame, QStackedWidget
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

from reporter.reporter_dashboard import ReporterDashboard
from responder.responder_dashboard import ResponderDashboard
from admin.admin_dashboard import AdminDashboard
from admin.admin_incidents import AdminIncidents
from admin.admin_users import AdminUsers
from profile import Profile
from reporter.reporter_incident_page import ReporterNewIncidentPage
from reporter.reporter_history_page import ReporterHistoryPage
from responder.responder_assignments_page import ResponderAssignmentsPage
from responder.responder_available_page import ResponderAvailablePage
from admin.admin_analytics import AdminAnalytics
from admin.user_dossier import UserDossier
from admin.case_file import CaseFile
from dispatcher.dispatcher_dashboard import DispatcherDashboard
from dispatcher.dispatcher_incidents import DispatcherIncidents
from dispatcher.dispatcher_responders import DispatcherResponders
from dispatcher.dispatcher_history import DispatcherHistory
import styles
from dialogs import ConfirmationDialog


class MainWindow(QMainWindow):
    logout_signal = pyqtSignal()

    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db

        # Views
        self.dashboard = None
        self.profile_view = None
        self.admin_incidents_view = None
        self.admin_users_view = None
        self.reporter_new_incident_view = None
        self.reporter_history_view = None
        self.responder_assignments_view = None
        self.responder_available_view = None
        self.admin_analytics_view = None
        self.user_dossier_view = None
        self.case_file_view = None
        self.dispatcher_incidents_view = None
        self.dispatcher_responders_view = None
        self.dispatcher_history_view = None

        self._nav_buttons = {}
        self.init_ui()

    def init_ui(self):
        role_label = self.user.role.title()
        self.setWindowTitle(f"ERS — {role_label} workspace")
        self.resize(1340, 860)
        self.setMinimumSize(1100, 720)
        self.setStyleSheet(f"background-color: {styles.COLOR_BG_MAIN};")

        self.central_widget = QWidget()
        self.central_widget.setStyleSheet(f"background-color: {styles.COLOR_BG_MAIN};")
        self.setCentralWidget(self.central_widget)

        main_layout = QHBoxLayout(self.central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar on the left (208px fixed width per UI kit)
        self.sidebar = self.create_sidebar()
        main_layout.addWidget(self.sidebar)

        # Main stacked content area on the right
        self.content_area = QStackedWidget()
        self.content_area.setStyleSheet(f"""
            QStackedWidget {{
                background-color: {styles.COLOR_BG_MAIN};
                border: none;
            }}
        """)
        main_layout.addWidget(self.content_area, 1)

        # Setup role-specific dashboard and pages
        self.setup_dashboard()

    def create_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setFixedWidth(208)
        sidebar.setStyleSheet(f"""
            QFrame {{
                background-color: {styles.COLOR_BG_SIDEBAR};
                border-right: 1px solid #2d2636;
            }}
        """)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 20, 12, 16)
        layout.setSpacing(6)

        # ── Top Logo & Title (Screenshots 1, 9, 14, 20) ──────────────────────
        brand_container = QWidget()
        brand_lay = QVBoxLayout(brand_container)
        brand_lay.setContentsMargins(8, 4, 8, 16)
        brand_lay.setSpacing(2)

        logo_lbl = QLabel("ERS")
        logo_lbl.setFont(QFont("Arial", 18, QFont.Bold))
        logo_lbl.setStyleSheet("color: #ffffff; border: none;")
        brand_lay.addWidget(logo_lbl)

        sub_logo = QLabel("Emergency Response System")
        sub_logo.setFont(QFont("Arial", 10))
        sub_logo.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        brand_lay.addWidget(sub_logo)

        layout.addWidget(brand_container)

        # ── Workspace Section Header ─────────────────────────────────────────
        sec_header = QLabel(f"{self.user.role.upper()} WORKSPACE")
        sec_header.setFont(QFont("Arial", 9, QFont.Bold))
        sec_header.setStyleSheet(f"color: #8b8096; letter-spacing: 0.8px; padding-left: 8px; margin-bottom: 4px; border: none;")
        layout.addWidget(sec_header)

        if self.user.role == "dispatcher":
            dept_name = getattr(self.user, "department", "") or "Unassigned"
            dept_lbl = QLabel(f"{dept_name} Department")
            dept_lbl.setFont(QFont("Arial", 10, QFont.Bold))
            dept_lbl.setStyleSheet("""
                QLabel {
                    background-color: #3b1652;
                    color: #d8b4fe;
                    border: 1px solid #6b21a8;
                    border-radius: 4px;
                    padding: 4px 8px;
                    margin: 0 6px 6px 6px;
                }
            """)
            layout.addWidget(dept_lbl)

        # ── Navigation Buttons ───────────────────────────────────────────────
        nav_items = self._get_nav_items()
        for text, view_key in nav_items:
            btn = QPushButton(text)
            btn.setFixedHeight(38)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setProperty("view", view_key)
            btn.clicked.connect(lambda _, vk=view_key: self.navigate_to(vk))
            layout.addWidget(btn)
            self._nav_buttons[view_key] = btn

        layout.addStretch(1)

        # ── Bottom Section: Profile + User Identity + Logout ─────────────────
        # Profile link
        profile_btn = QPushButton("Profile")
        profile_btn.setFixedHeight(36)
        profile_btn.setCursor(Qt.PointingHandCursor)
        profile_btn.setProperty("view", "profile")
        profile_btn.clicked.connect(lambda: self.navigate_to("profile"))
        layout.addWidget(profile_btn)
        self._nav_buttons["profile"] = profile_btn

        layout.addSpacing(10)

        # User identity block
        user_block = QWidget()
        user_block.setStyleSheet("background: transparent; border: none;")
        u_lay = QVBoxLayout(user_block)
        u_lay.setContentsMargins(8, 0, 8, 4)
        u_lay.setSpacing(2)

        name_lbl = QLabel(self.user.name)
        name_lbl.setFont(QFont("Arial", 12, QFont.Bold))
        name_lbl.setStyleSheet("color: #ffffff;")
        u_lay.addWidget(name_lbl)

        if self.user.role == "dispatcher":
            dept_name = getattr(self.user, "department", "") or "Unassigned"
            sub_info = f"{self.user.id} · Dispatcher · {dept_name}"
        else:
            sub_info = f"{self.user.id} · {self.user.role.title()}"
        id_lbl = QLabel(sub_info)
        id_lbl.setFont(QFont("Arial", 10))
        id_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        id_lbl.setWordWrap(True)
        u_lay.addWidget(id_lbl)

        # If responder, show Availability badge under user name (Screenshot 14)
        if self.user.role == "responder":
            u_lay.addSpacing(2)
            self.sidebar_avail_badge = QLabel(self.user.status.title())
            self.sidebar_avail_badge.setStyleSheet(styles.availability_badge_style(self.user.status))
            self.sidebar_avail_badge.setFixedWidth(64)
            self.sidebar_avail_badge.setAlignment(Qt.AlignCenter)
            u_lay.addWidget(self.sidebar_avail_badge)

        layout.addWidget(user_block)
        layout.addSpacing(4)

        # Log out button
        logout_btn = QPushButton("[→  Log out")
        logout_btn.setFixedHeight(36)
        logout_btn.setCursor(Qt.PointingHandCursor)
        logout_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {styles.COLOR_SECONDARY_BTN};
                color: {styles.COLOR_TEXT_MAIN};
                border: 1px solid {styles.COLOR_BORDER};
                border-radius: 6px;
                font-size: 12px;
                font-weight: 500;
                text-align: left;
                padding-left: 14px;
            }}
            QPushButton:hover {{
                background-color: {styles.COLOR_SECONDARY_HOVER};
                border-color: #6a6174;
            }}
        """)
        logout_btn.clicked.connect(self.handle_logout)
        layout.addWidget(logout_btn)

        return sidebar

    def _get_nav_items(self):
        if self.user.role == "reporter":
            return [
                ("Dashboard", "dashboard"),
                ("Report New Incident", "new_incident"),
                ("My Incident History", "history"),
            ]
        elif self.user.role == "responder":
            return [
                ("Dashboard", "dashboard"),
                ("Available Incidents", "available"),
                ("My Assignments", "assignments"),
            ]
        elif self.user.role == "dispatcher":
            return [
                ("Dashboard", "dashboard"),
                ("Incident Queue", "disp_incidents"),
                ("Available Responders", "disp_responders"),
                ("Department History", "disp_history"),
            ]
        else:  # admin
            return [
                ("Dashboard", "dashboard"),
                ("Incidents Management", "incidents"),
                ("User Management", "users"),
                ("Analytics", "analytics"),
            ]

    def _update_nav_styles(self, active_key: str):
        active_style = f"""
            QPushButton {{
                background-color: #36064d;
                color: #ffffff;
                border: none;
                border-left: 3px solid {styles.COLOR_FOCUS};
                border-radius: 6px;
                text-align: left;
                padding-left: 12px;
                font-size: 13px;
                font-weight: 600;
            }}
        """
        inactive_style = f"""
            QPushButton {{
                background-color: transparent;
                color: {styles.COLOR_TEXT_MUTED};
                border: none;
                border-left: 3px solid transparent;
                border-radius: 6px;
                text-align: left;
                padding-left: 12px;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: #26212e;
                color: {styles.COLOR_TEXT_MAIN};
            }}
        """
        for vk, btn in self._nav_buttons.items():
            if vk == active_key:
                btn.setStyleSheet(active_style)
            else:
                btn.setStyleSheet(inactive_style)

    def setup_dashboard(self):
        if self.user.role == "reporter":
            self.dashboard = ReporterDashboard(self.user, self.db)
            self.reporter_new_incident_view = ReporterNewIncidentPage(self.user, self.db)
            self.reporter_history_view = ReporterHistoryPage(self.user, self.db)

            self.content_area.addWidget(self.dashboard)
            self.content_area.addWidget(self.reporter_new_incident_view)
            self.content_area.addWidget(self.reporter_history_view)

        elif self.user.role == "responder":
            self.dashboard = ResponderDashboard(self.user, self.db)
            self.responder_available_view = ResponderAvailablePage(self.user, self.db)
            self.responder_assignments_view = ResponderAssignmentsPage(self.user, self.db)

            self.content_area.addWidget(self.dashboard)
            self.content_area.addWidget(self.responder_available_view)
            self.content_area.addWidget(self.responder_assignments_view)

        elif self.user.role == "dispatcher":
            self.dashboard = DispatcherDashboard(self.user, self.db)
            self.dispatcher_incidents_view = DispatcherIncidents(self.user, self.db)
            self.dispatcher_responders_view = DispatcherResponders(self.user, self.db)
            self.dispatcher_history_view = DispatcherHistory(self.user, self.db)

            self.dashboard.open_case.connect(self.open_case_file)
            self.dispatcher_incidents_view.open_case.connect(self.open_case_file)
            self.dispatcher_history_view.open_case.connect(self.open_case_file)

            self.content_area.addWidget(self.dashboard)
            self.content_area.addWidget(self.dispatcher_incidents_view)
            self.content_area.addWidget(self.dispatcher_responders_view)
            self.content_area.addWidget(self.dispatcher_history_view)

        else:  # admin
            self.dashboard = AdminDashboard(self.user, self.db)
            incidents = self.db.get_all_incidents()
            users = self.db.get_all_users()

            self.admin_incidents_view = AdminIncidents(incidents, users, self.db)
            self.admin_users_view = AdminUsers(self.db)
            self.admin_analytics_view = AdminAnalytics(self.db)

            self.content_area.addWidget(self.dashboard)
            self.content_area.addWidget(self.admin_incidents_view)
            self.content_area.addWidget(self.admin_users_view)
            self.content_area.addWidget(self.admin_analytics_view)

        # Profile view shared across all roles
        self.profile_view = Profile(self.user, self.db)
        self.content_area.addWidget(self.profile_view)

        # Connect navigation shortcuts
        self.navigate_to("dashboard")

    def navigate_to(self, view_key: str):
        """Unified navigation controller updating active styling and stack widget."""
        self._update_nav_styles(view_key)

        if view_key == "dashboard":
            self.content_area.setCurrentWidget(self.dashboard)
        elif view_key == "profile":
            self.content_area.setCurrentWidget(self.profile_view)
        elif view_key == "incidents" and self.admin_incidents_view:
            self.content_area.setCurrentWidget(self.admin_incidents_view)
        elif view_key == "users" and self.admin_users_view:
            self.content_area.setCurrentWidget(self.admin_users_view)
        elif view_key == "analytics" and self.admin_analytics_view:
            self.content_area.setCurrentWidget(self.admin_analytics_view)
        elif view_key == "new_incident" and self.reporter_new_incident_view:
            self.content_area.setCurrentWidget(self.reporter_new_incident_view)
        elif view_key == "history" and self.reporter_history_view:
            self.content_area.setCurrentWidget(self.reporter_history_view)
        elif view_key == "available" and self.responder_available_view:
            self.content_area.setCurrentWidget(self.responder_available_view)
        elif view_key == "assignments" and self.responder_assignments_view:
            self.content_area.setCurrentWidget(self.responder_assignments_view)
        elif view_key == "disp_incidents" and self.dispatcher_incidents_view:
            self.content_area.setCurrentWidget(self.dispatcher_incidents_view)
        elif view_key == "disp_responders" and self.dispatcher_responders_view:
            self.content_area.setCurrentWidget(self.dispatcher_responders_view)
        elif view_key == "disp_history" and self.dispatcher_history_view:
            self.content_area.setCurrentWidget(self.dispatcher_history_view)

    def handle_navigation_by_view(self, view_name: str):
        self.navigate_to(view_name)

    def open_user_dossier(self, user):
        """Open full User Dossier page for the given user."""
        if self.user_dossier_view is not None:
            self.content_area.removeWidget(self.user_dossier_view)
            self.user_dossier_view.deleteLater()

        self.user_dossier_view = UserDossier(user, self.db, parent=self)
        self.user_dossier_view.open_case.connect(self.open_case_file)
        self.content_area.addWidget(self.user_dossier_view)
        self.content_area.setCurrentWidget(self.user_dossier_view)

    def open_case_file(self, incident_id: str):
        """Open Case File view for the given incident."""
        incident = self.db.get_incident_by_id(incident_id)
        if not incident:
            return

        if self.case_file_view is not None:
            self.content_area.removeWidget(self.case_file_view)
            self.case_file_view.deleteLater()

        self.case_file_view = CaseFile(incident, self.db, parent=self)
        self.case_file_view.closed.connect(self._on_case_file_closed)
        self.content_area.addWidget(self.case_file_view)
        self.content_area.setCurrentWidget(self.case_file_view)

    def _on_case_file_closed(self):
        if self.user_dossier_view is not None:
            self.content_area.setCurrentWidget(self.user_dossier_view)
        elif self.admin_incidents_view is not None:
            self.content_area.setCurrentWidget(self.admin_incidents_view)
        else:
            self.navigate_to("dashboard")

    def handle_logout(self):
        dlg = ConfirmationDialog(
            title="Logout confirmation",
            heading="Log out of ERS?",
            body="You will leave the current workspace and return to the login screen.",
            confirm_label="Log out",
            cancel_label="Cancel",
            subtext=f"Signed in as {self.user.name} · {self.user.id}",
            confirm_primary=True,
            parent=self
        )
        if dlg.exec_() == ConfirmationDialog.Accepted:
            self.logout_signal.emit()
            self.close()
