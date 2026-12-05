# reporter/reporter_dashboard.py
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QScrollArea
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name


class ReporterDashboard(QWidget):
    """
    Figma-accurate Reporter Dashboard (Screenshot 9).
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

        title = QLabel("Reporter Dashboard")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel("Your submissions and current response status")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        new_inc_btn = QPushButton("+ Report New Incident")
        new_inc_btn.setFixedHeight(38)
        new_inc_btn.setCursor(Qt.PointingHandCursor)
        new_inc_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        new_inc_btn.clicked.connect(self._on_report_new_clicked)
        header_row.addWidget(new_inc_btn)
        root_layout.addLayout(header_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 4, 0, 4)
        c_lay.setSpacing(16)

        # ── 4 Stat Cards Row ─────────────────────────────────────────────────
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)

        self.card_total = self._create_stat_card("Total reports", "0")
        self.card_pending = self._create_stat_card("Pending", "0")
        self.card_ongoing = self._create_stat_card("Ongoing", "0")
        self.card_solved = self._create_stat_card("Solved", "0")

        stats_row.addWidget(self.card_total)
        stats_row.addWidget(self.card_pending)
        stats_row.addWidget(self.card_ongoing)
        stats_row.addWidget(self.card_solved)
        c_lay.addLayout(stats_row)

        # ── Recent Reports Table ─────────────────────────────────────────────
        r_lbl = QLabel("Recent reports")
        r_lbl.setFont(QFont("Arial", 14, QFont.Bold))
        r_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        c_lay.addWidget(r_lbl)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Incident / category", "Priority", "Status", "Responder", "Reported"
        ])
        self.table.setStyleSheet(styles.TABLE_STYLE)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setFixedHeight(180)
        c_lay.addWidget(self.table)

        # ── Active Reports Cards (2 Columns) ─────────────────────────────────
        self.cards_row = QHBoxLayout()
        self.cards_row.setSpacing(14)
        c_lay.addLayout(self.cards_row)

        # View History Button
        hist_btn = QPushButton("View My Incident History")
        hist_btn.setFixedHeight(36)
        hist_btn.setFixedWidth(200)
        hist_btn.setCursor(Qt.PointingHandCursor)
        hist_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        hist_btn.clicked.connect(self._on_view_history_clicked)
        c_lay.addWidget(hist_btn)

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

    def _create_stat_card(self, title: str, value: str) -> QFrame:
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

        return card

    def _on_report_new_clicked(self):
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("new_incident")

    def _on_view_history_clicked(self):
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("history")

    def load_data(self):
        incidents = self.db.get_incidents_by_reporter(self.user.id)
        if not incidents:
            # If current logged in user has no incidents, fallback to all for demo/specimen view
            incidents = self.db.get_all_incidents()

        total = len(incidents)
        pending = [i for i in incidents if (i.status or "").lower() == "pending"]
        ongoing = [i for i in incidents if (i.status or "").lower() in ("assigned", "ongoing")]
        solved = [i for i in incidents if (i.status or "").lower() == "solved"]

        self.card_total._v_lbl.setText(str(total))
        self.card_pending._v_lbl.setText(str(len(pending)))
        self.card_ongoing._v_lbl.setText(str(len(ongoing)))
        self.card_solved._v_lbl.setText(str(len(solved)))

        # Populate Table
        recent = sorted(
            incidents,
            key=lambda x: x.created_at if isinstance(x.created_at, datetime) else datetime.min,
            reverse=True
        )[:5]

        self.table.setRowCount(len(recent))
        for r_idx, inc in enumerate(recent):
            self.table.setRowHeight(r_idx, 48)

            t_item = QTableWidgetItem(f"{inc.id} · {get_incident_display_name(inc.type)}")
            t_item.setFont(QFont("Arial", 11, QFont.Bold))
            self.table.setItem(r_idx, 0, t_item)

            w1 = QWidget()
            w1_lay = QHBoxLayout(w1)
            w1_lay.setContentsMargins(6, 0, 6, 0)
            p_badge = QLabel((inc.priority or "P2").upper())
            p_badge.setStyleSheet(styles.priority_badge_style(inc.priority))
            w1_lay.addWidget(p_badge)
            self.table.setCellWidget(r_idx, 1, w1)

            w2 = QWidget()
            w2_lay = QHBoxLayout(w2)
            w2_lay.setContentsMargins(6, 0, 6, 0)
            s_badge = QLabel((inc.status or "pending").title())
            s_badge.setStyleSheet(styles.status_badge_style(inc.status))
            w2_lay.addWidget(s_badge)
            self.table.setCellWidget(r_idx, 2, w2)

            resp_name = inc.responder_name or "Unassigned"
            r_item = QTableWidgetItem(resp_name)
            r_item.setFont(QFont("Arial", 11))
            self.table.setItem(r_idx, 3, r_item)

            rep_time = inc.created_at.strftime('%d %b %Y · %H:%M') if isinstance(inc.created_at, datetime) else str(inc.created_at)
            time_item = QTableWidgetItem(rep_time)
            time_item.setFont(QFont("Arial", 11))
            self.table.setItem(r_idx, 4, time_item)

        # Populate Active Reports Cards (up to 2 active)
        while self.cards_row.count():
            item = self.cards_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        active_cases = (pending + ongoing)[:2]
        for inc in active_cases:
            c = QFrame()
            c.setStyleSheet(styles.CARD_STYLE)
            lay = QVBoxLayout(c)
            lay.setContentsMargins(18, 16, 18, 16)
            lay.setSpacing(6)

            h_lay = QHBoxLayout()
            h_title = QLabel(f"{inc.id} · {get_incident_display_name(inc.type)}")
            h_title.setFont(QFont("Arial", 13, QFont.Bold))
            h_title.setStyleSheet("color: #ffffff;")
            h_lay.addWidget(h_title)
            h_lay.addStretch(1)
            lay.addLayout(h_lay)

            s_badge = QLabel((inc.status or "pending").title())
            s_badge.setStyleSheet(styles.status_badge_style(inc.status))
            lay.addWidget(s_badge)

            loc_lbl = QLabel(f"Location:  {inc.location}")
            loc_lbl.setFont(QFont("Arial", 11))
            loc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
            lay.addWidget(loc_lbl)

            resp_lbl = QLabel(f"Responder:  {inc.responder_name or 'Unassigned'}")
            resp_lbl.setFont(QFont("Arial", 11))
            resp_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            lay.addWidget(resp_lbl)

            st = (inc.status or "").lower()
            note_str = "Awaiting responder assignment." if st == "pending" else "Response is in progress."
            t_str = inc.created_at.strftime('%H:%M') if isinstance(inc.created_at, datetime) else "13:42"
            status_note = QLabel(f"Reported at {t_str}. {note_str}")
            status_note.setFont(QFont("Arial", 10))
            status_note.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            lay.addWidget(status_note)

            self.cards_row.addWidget(c, 1)

        now_str = datetime.now().strftime("%d %b %Y, %H:%M")
        self.foot_time.setText(f"Sample data · {now_str}")
