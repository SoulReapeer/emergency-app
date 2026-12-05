# responder/responder_dashboard.py
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name
from dialogs import ConfirmationDialog, FeedbackAlert


class ResponderDashboard(QWidget):
    """
    Figma-accurate Responder Dashboard (Screenshot 14).
    """

    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.init_ui()
        self.load_data()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_data)
        self.timer.start(5000)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(16)

        # ── Header ──────────────────────────────────────────────────────────
        header_row = QHBoxLayout()
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel("Responder Dashboard")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        spec = self.user.responder_category or "Medical"
        sub = QLabel(f"{self.user.name} · {spec} responder")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        # Top Right Availability Badge
        self.top_avail_badge = QLabel("Available")
        self.top_avail_badge.setStyleSheet(styles.availability_badge_style("available"))
        self.top_avail_badge.setFixedWidth(70)
        self.top_avail_badge.setAlignment(Qt.AlignCenter)
        header_row.addWidget(self.top_avail_badge)
        root_layout.addLayout(header_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 4, 0, 4)
        c_lay.setSpacing(16)

        # ── 3 Stat Cards Row ─────────────────────────────────────────────────
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)

        self.card_assigned = self._create_stat_card("Assigned cases", "0", "All cases linked to you")
        self.card_active = self._create_stat_card("Active tasks", "0", "Ongoing response")
        self.card_avail = self._create_stat_card("Available incidents", "0", f"{spec} category queue")

        stats_row.addWidget(self.card_assigned)
        stats_row.addWidget(self.card_active)
        stats_row.addWidget(self.card_avail)
        c_lay.addLayout(stats_row)

        # ── Middle Row: My Active Assignment | Available to Accept ───────────
        mid_row = QHBoxLayout()
        mid_row.setSpacing(14)

        # Left Column: My Active Assignment
        col1 = QVBoxLayout()
        col1.setSpacing(8)
        col1_title = QLabel("My active assignment")
        col1_title.setFont(QFont("Arial", 14, QFont.Bold))
        col1_title.setStyleSheet("color: #ffffff;")
        col1.addWidget(col1_title)

        self.active_card = QFrame()
        self.active_card.setStyleSheet(styles.CARD_STYLE)
        self.ac_lay = QVBoxLayout(self.active_card)
        self.ac_lay.setContentsMargins(18, 16, 18, 16)
        self.ac_lay.setSpacing(8)
        col1.addWidget(self.active_card)

        open_assign_btn = QPushButton("Open My Assignments")
        open_assign_btn.setFixedHeight(34)
        open_assign_btn.setFixedWidth(180)
        open_assign_btn.setCursor(Qt.PointingHandCursor)
        open_assign_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        open_assign_btn.clicked.connect(self._on_open_assignments_clicked)
        col1.addWidget(open_assign_btn)
        mid_row.addLayout(col1, 1)

        # Right Column: Available to Accept
        col2 = QVBoxLayout()
        col2.setSpacing(8)
        col2_title = QLabel("Available to accept")
        col2_title.setFont(QFont("Arial", 14, QFont.Bold))
        col2_title.setStyleSheet("color: #ffffff;")
        col2.addWidget(col2_title)

        self.avail_card = QFrame()
        self.avail_card.setStyleSheet(styles.CARD_STYLE)
        self.avc_lay = QVBoxLayout(self.avail_card)
        self.avc_lay.setContentsMargins(18, 16, 18, 16)
        self.avc_lay.setSpacing(8)
        col2.addWidget(self.avail_card)

        open_avail_btn = QPushButton("Open Available Incidents")
        open_avail_btn.setFixedHeight(34)
        open_avail_btn.setFixedWidth(180)
        open_avail_btn.setCursor(Qt.PointingHandCursor)
        open_avail_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        open_avail_btn.clicked.connect(self._on_open_available_clicked)
        col2.addWidget(open_avail_btn)
        mid_row.addLayout(col2, 1)

        c_lay.addLayout(mid_row)

        # ── Bottom Card: Availability and Workload ───────────────────────────
        self.workload_card = QFrame()
        self.workload_card.setStyleSheet(styles.CARD_STYLE)
        wc_lay = QVBoxLayout(self.workload_card)
        wc_lay.setContentsMargins(18, 16, 18, 16)
        wc_lay.setSpacing(6)

        wc_title = QLabel("Availability and workload")
        wc_title.setFont(QFont("Arial", 13, QFont.Bold))
        wc_title.setStyleSheet("color: #ffffff;")
        wc_lay.addWidget(wc_title)

        self.wc_text1 = QLabel("Loading workload status...")
        self.wc_text1.setFont(QFont("Arial", 11))
        self.wc_text1.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; line-height: 1.4;")
        self.wc_text1.setWordWrap(True)
        wc_lay.addWidget(self.wc_text1)

        self.wc_text2 = QLabel(f"Available incidents are automatically limited to your {spec} category. General responders see all categories.")
        self.wc_text2.setFont(QFont("Arial", 11))
        self.wc_text2.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; line-height: 1.4;")
        self.wc_text2.setWordWrap(True)
        wc_lay.addWidget(self.wc_text2)

        c_lay.addWidget(self.workload_card)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, 1)

        # ── Footer ───────────────────────────────────────────────────────────
        foot_row = QHBoxLayout()
        self.foot_time = QLabel("Sample data · 11 Oct 2026, 13:45")
        self.foot_time.setFont(QFont("Arial", 10))
        self.foot_time.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(self.foot_time)
        foot_row.addStretch(1)

        sqlite_lbl = QLabel("SQLite refresh · every 5s")
        sqlite_lbl.setFont(QFont("Arial", 10))
        sqlite_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(sqlite_lbl)
        root_layout.addLayout(foot_row)

    def _create_stat_card(self, title: str, value: str, sub: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet(styles.CARD_STYLE)
        card.setFixedHeight(94)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(2)

        t_lbl = QLabel(title)
        t_lbl.setFont(QFont("Arial", 11))
        t_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; border: none;")
        lay.addWidget(t_lbl)

        v_lbl = QLabel(value)
        v_lbl.setFont(QFont("Arial", 26, QFont.Bold))
        v_lbl.setStyleSheet("color: #ffffff; border: none;")
        lay.addWidget(v_lbl)
        card._v_lbl = v_lbl

        s_lbl = QLabel(sub)
        s_lbl.setFont(QFont("Arial", 10))
        s_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        lay.addWidget(s_lbl)
        return card

    def _on_open_assignments_clicked(self):
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("assignments")

    def _on_open_available_clicked(self):
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("available")

    def load_data(self):
        # Refresh current user from DB
        db_user = self.db.get_user_by_id(self.user.id)
        if db_user:
            self.user = db_user

        all_incidents = self.db.get_all_incidents()

        my_incidents = [i for i in all_incidents if i.responder_id == self.user.id]
        active_tasks = [i for i in my_incidents if (i.status or "").lower() in ("assigned", "ongoing")]
        solved_tasks = [i for i in my_incidents if (i.status or "").lower() == "solved"]

        # Category matching pending incidents
        user_cat = (self.user.responder_category or "").lower().strip()
        avail_incidents = [
            i for i in all_incidents
            if (i.status or "").lower() == "pending" and
            (not user_cat or (i.incident_category or "").lower().strip() == user_cat)
        ]

        # Update Availability
        is_avail = len(active_tasks) == 0
        status_str = "Available" if is_avail else "Busy"
        self.top_avail_badge.setText(status_str)
        self.top_avail_badge.setStyleSheet(styles.availability_badge_style(status_str))

        # Update stats
        self.card_assigned._v_lbl.setText(str(len(my_incidents)))
        self.card_active._v_lbl.setText(str(len(active_tasks)))
        self.card_avail._v_lbl.setText(str(len(avail_incidents)))

        # Update My Active Assignment card
        while self.ac_lay.count():
            item = self.ac_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if active_tasks:
            inc = active_tasks[0]
            top_r = QHBoxLayout()
            h_lbl = QLabel(f"{inc.id} · {get_incident_display_name(inc.type)}")
            h_lbl.setFont(QFont("Arial", 13, QFont.Bold))
            h_lbl.setStyleSheet("color: #ffffff;")
            top_r.addWidget(h_lbl)
            top_r.addStretch(1)

            p_lbl = QLabel((inc.priority or "P1").upper())
            p_lbl.setStyleSheet(styles.priority_badge_style(inc.priority))
            top_r.addWidget(p_lbl)

            s_lbl = QLabel((inc.status or "ongoing").title())
            s_lbl.setStyleSheet(styles.status_badge_style(inc.status))
            top_r.addWidget(s_lbl)
            self.ac_lay.addLayout(top_r)

            loc_lbl = QLabel(inc.location or "Northbridge")
            loc_lbl.setFont(QFont("Arial", 11))
            loc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
            self.ac_lay.addWidget(loc_lbl)

            cat = inc.incident_category or "Medical"
            t_str = inc.created_at.strftime('%d %b, %H:%M') if isinstance(inc.created_at, datetime) else "11 Oct, 11:10"
            rep = inc.reporter_name or "Alice Morgan"
            det_lbl = QLabel(f"{cat} · Reported {t_str} · {rep}")
            det_lbl.setFont(QFont("Arial", 11))
            det_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            self.ac_lay.addWidget(det_lbl)

            resp_lbl = QLabel(f"Responder: {self.user.name}")
            resp_lbl.setFont(QFont("Arial", 11))
            resp_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            self.ac_lay.addWidget(resp_lbl)

            self.ac_lay.addSpacing(4)
            solve_btn = QPushButton("Mark Solved")
            solve_btn.setFixedHeight(32)
            solve_btn.setFixedWidth(120)
            solve_btn.setCursor(Qt.PointingHandCursor)
            solve_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            solve_btn.clicked.connect(lambda _, i_id=inc.id: self._confirm_mark_solved(i_id))
            self.ac_lay.addWidget(solve_btn)
        else:
            empty_lbl = QLabel("No active assignments.")
            empty_lbl.setFont(QFont("Arial", 12))
            empty_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            self.ac_lay.addWidget(empty_lbl)

        # Update Available to Accept card
        while self.avc_lay.count():
            item = self.avc_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if avail_incidents:
            av_inc = avail_incidents[0]
            top_r2 = QHBoxLayout()
            h_lbl2 = QLabel(f"{av_inc.id} · {get_incident_display_name(av_inc.type)}")
            h_lbl2.setFont(QFont("Arial", 13, QFont.Bold))
            h_lbl2.setStyleSheet("color: #ffffff;")
            top_r2.addWidget(h_lbl2)
            top_r2.addStretch(1)

            p_lbl2 = QLabel((av_inc.priority or "P1").upper())
            p_lbl2.setStyleSheet(styles.priority_badge_style(av_inc.priority))
            top_r2.addWidget(p_lbl2)

            s_lbl2 = QLabel("Pending")
            s_lbl2.setStyleSheet(styles.status_badge_style("pending"))
            top_r2.addWidget(s_lbl2)
            self.avc_lay.addLayout(top_r2)

            loc_lbl2 = QLabel(av_inc.location or "Northbridge")
            loc_lbl2.setFont(QFont("Arial", 11))
            loc_lbl2.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
            self.avc_lay.addWidget(loc_lbl2)

            cat2 = av_inc.incident_category or "Medical"
            t_str2 = av_inc.created_at.strftime('%d %b, %H:%M') if isinstance(av_inc.created_at, datetime) else "11 Oct, 13:42"
            rep2 = av_inc.reporter_name or "Alice Morgan"
            det_lbl2 = QLabel(f"{cat2} · Reported {t_str2} · {rep2}")
            det_lbl2.setFont(QFont("Arial", 11))
            det_lbl2.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            self.avc_lay.addWidget(det_lbl2)

            resp_lbl2 = QLabel("Responder: Unassigned")
            resp_lbl2.setFont(QFont("Arial", 11))
            resp_lbl2.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            self.avc_lay.addWidget(resp_lbl2)

            self.avc_lay.addSpacing(4)
            accept_btn = QPushButton("Accept")
            accept_btn.setFixedHeight(32)
            accept_btn.setFixedWidth(100)
            accept_btn.setCursor(Qt.PointingHandCursor)
            accept_btn.setStyleSheet(styles.BUTTON_PRIMARY)
            accept_btn.clicked.connect(lambda _, i_id=av_inc.id: self._accept_incident(i_id))
            self.avc_lay.addWidget(accept_btn)
        else:
            empty_lbl2 = QLabel("No pending incidents available in queue.")
            empty_lbl2.setFont(QFont("Arial", 12))
            empty_lbl2.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            self.avc_lay.addWidget(empty_lbl2)

        # Bottom card text
        cnt_act = len(active_tasks)
        self.wc_text1.setText(
            f"You have {cnt_act} active incident and are {status_str}. "
            "Accepting an incident adds it to your active workload. "
            "Availability returns to Available only when no active incidents remain."
        )

        now_str = datetime.now().strftime("%d %b %Y, %H:%M")
        self.foot_time.setText(f"Sample data · {now_str}")

    def _accept_incident(self, incident_id: str):
        # Update incident to Ongoing assigned to this user
        self.db.assign_incident(incident_id, self.user.id, self.user.name)
        self.db.update_incident_status(incident_id, "ongoing")
        self.db.update_user_status(self.user.id, "busy")
        self.db.update_user_active_incidents(self.user.id, self.user.active_incidents + 1)
        self.load_data()

        dlg = FeedbackAlert(
            title="Incident accepted",
            message=f"Incident {incident_id} is now assigned to you and marked as Ongoing. Your availability is set to Busy.",
            is_error=False,
            parent=self
        )
        dlg.exec_()

    def _confirm_mark_solved(self, incident_id: str):
        dlg = ConfirmationDialog(
            title="Solve confirmation",
            heading=f"Mark {incident_id} as Solved?",
            body="Confirm that the response is complete. Active incidents will decrease, restoring Available when all tasks conclude.",
            confirm_label="Mark Solved",
            cancel_label="Cancel",
            confirm_primary=True,
            badge_flow=("ongoing", "solved"),
            parent=self
        )
        if dlg.exec_() == ConfirmationDialog.Accepted:
            self.db.update_incident_status(incident_id, "solved")
            remaining_active = max(0, self.user.active_incidents - 1)
            self.db.update_user_active_incidents(self.user.id, remaining_active)
            if remaining_active == 0:
                self.db.update_user_status(self.user.id, "available")
            self.load_data()
