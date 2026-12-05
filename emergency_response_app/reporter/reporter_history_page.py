# reporter/reporter_history_page.py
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


class ReporterHistoryPage(QWidget):
    """
    Figma-accurate My Incident History screen (Screenshot 13).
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
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        header_row = QHBoxLayout()
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel("My Incident History")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel(f"All submissions by {self.user.name} · {self.user.id}")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        rep_btn = QPushButton("Report New Incident")
        rep_btn.setFixedHeight(36)
        rep_btn.setCursor(Qt.PointingHandCursor)
        rep_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        rep_btn.clicked.connect(self._on_report_new_clicked)
        header_row.addWidget(rep_btn)
        root_layout.addLayout(header_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 4, 0, 4)
        c_lay.setSpacing(14)

        # Section Header
        self.sec_header = QLabel("Personal submissions · 0 reports")
        self.sec_header.setFont(QFont("Arial", 13, QFont.Bold))
        self.sec_header.setStyleSheet("color: #ffffff;")
        c_lay.addWidget(self.sec_header)

        # Table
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
        self.table.setFixedHeight(220)
        c_lay.addWidget(self.table)

        # ── Lifecycle Reference Card ─────────────────────────────────────────
        life_card = QFrame()
        life_card.setStyleSheet(styles.CARD_STYLE)
        lc_lay = QVBoxLayout(life_card)
        lc_lay.setContentsMargins(18, 16, 18, 16)
        lc_lay.setSpacing(8)

        lc_title = QLabel("Lifecycle reference")
        lc_title.setFont(QFont("Arial", 13, QFont.Bold))
        lc_title.setStyleSheet("color: #ffffff;")
        lc_lay.addWidget(lc_title)

        def add_ref(status_key: str, desc: str):
            row = QHBoxLayout()
            row.setSpacing(8)
            badge = QLabel(status_key.title())
            badge.setStyleSheet(styles.status_badge_style(status_key))
            badge.setFixedWidth(70)
            badge.setAlignment(Qt.AlignCenter)
            dl = QLabel(desc)
            dl.setFont(QFont("Arial", 11))
            dl.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
            row.addWidget(badge)
            row.addWidget(dl, 1)
            lc_lay.addLayout(row)

        add_ref("pending", "Waiting for responder assignment")
        add_ref("assigned", "Responder linked by an administrator")
        add_ref("ongoing", "Response in progress")
        add_ref("solved", "Response completed")

        c_lay.addWidget(life_card)

        foot_note = QLabel("Reported timestamps use local application time. Responder names appear after assignment or acceptance.")
        foot_note.setFont(QFont("Arial", 11))
        foot_note.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        c_lay.addWidget(foot_note)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, 1)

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

    def _on_report_new_clicked(self):
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("new_incident")

    def load_data(self):
        incidents = self.db.get_incidents_by_reporter(self.user.id)
        if not incidents:
            incidents = self.db.get_all_incidents()

        self.sec_header.setText(f"Personal submissions · {len(incidents)} reports")
        self.table.setRowCount(len(incidents))

        for r_idx, inc in enumerate(incidents):
            self.table.setRowHeight(r_idx, 46)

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

        now_str = datetime.now().strftime("%d %b %Y, %H:%M")
        self.foot_time.setText(f"Sample data · {now_str}")
