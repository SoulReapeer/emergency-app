# dispatcher/dispatcher_dashboard.py
"""
Dispatcher Dashboard view.
Provides department-focused incident routing overview, queue management,
and real-time responder dispatch.
"""
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView,
    QGridLayout
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name
from dispatcher.dispatcher_dialogs import DispatchResponderDialog


class DispatcherDashboard(QWidget):
    """
    Main overview screen for Dispatcher role.
    Displays metrics, priority queue, and responder availability for their department.
    """

    open_case = pyqtSignal(str)  # Emits incident_id to open CaseFile
    navigate_queue = pyqtSignal()

    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.dept_incidents = []
        self.dept_responders = []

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

        title = QLabel(f"{self.user.department} Dispatch Center")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel(f"Dispatcher: {self.user.name} ({self.user.id}) · Automated incident routing active")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        # Department Badge
        self.dept_pill = QLabel(f" {self.user.department} ")
        self.dept_pill.setFont(QFont("Arial", 11, QFont.Bold))
        self.dept_pill.setStyleSheet("""
            QLabel {
                background-color: #3b1652;
                color: #d8b4fe;
                border: 1px solid #7c3aed;
                border-radius: 6px;
                padding: 6px 14px;
            }
        """)
        header_row.addWidget(self.dept_pill)
        root_layout.addLayout(header_row)

        # Scroll Area for main content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 4, 0, 4)
        c_lay.setSpacing(16)

        # ── Stat Cards Row ───────────────────────────────────────────────────
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)

        self.card_pending = self._create_stat_card("Pending Queue", "0", "Awaiting responder assignment", "#fbbf24")
        self.card_active = self._create_stat_card("Active Response", "0", "Ongoing field operations", "#38bdf8")
        self.card_responders = self._create_stat_card("Available Responders", "0", f"{self.user.department} unit", "#4ade80")
        self.card_resolved = self._create_stat_card("Resolved Cases", "0", "Closed incident records", "#a78bfa")

        stats_row.addWidget(self.card_pending)
        stats_row.addWidget(self.card_active)
        stats_row.addWidget(self.card_responders)
        stats_row.addWidget(self.card_resolved)
        c_lay.addLayout(stats_row)

        # ── Middle Layout: Queue Table & Responders Panel ────────────────────
        middle_row = QHBoxLayout()
        middle_row.setSpacing(16)

        # Left / Main: Urgent Incident Queue Table
        queue_frame = QFrame()
        queue_frame.setStyleSheet(styles.CARD_STYLE)
        q_lay = QVBoxLayout(queue_frame)
        q_lay.setContentsMargins(18, 16, 18, 16)
        q_lay.setSpacing(10)

        q_head = QHBoxLayout()
        q_title = QLabel("Priority Incident Queue")
        q_title.setFont(QFont("Arial", 14, QFont.Bold))
        q_title.setStyleSheet("color: #ffffff;")
        q_head.addWidget(q_title)
        q_head.addStretch(1)

        self.queue_count_lbl = QLabel("0 cases")
        self.queue_count_lbl.setFont(QFont("Arial", 11))
        self.queue_count_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        q_head.addWidget(self.queue_count_lbl)
        q_lay.addLayout(q_head)

        self.queue_table = QTableWidget()
        self.queue_table.setColumnCount(6)
        self.queue_table.setHorizontalHeaderLabels([
            "Case ID", "Incident Type", "Priority", "Status", "Assigned Responder", "Action"
        ])
        self.queue_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.queue_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.queue_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.queue_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.queue_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Fixed)
        self.queue_table.setColumnWidth(5, 140)
        self.queue_table.verticalHeader().setVisible(False)
        self.queue_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.queue_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.queue_table.setStyleSheet(styles.TABLE_STYLE)
        self.queue_table.setMinimumHeight(320)
        q_lay.addWidget(self.queue_table)

        # Empty Queue State Label
        self.empty_queue_lbl = QLabel("✓ No pending or active incidents in this department queue.")
        self.empty_queue_lbl.setFont(QFont("Arial", 12))
        self.empty_queue_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; padding: 24px 0;")
        self.empty_queue_lbl.setAlignment(Qt.AlignCenter)
        self.empty_queue_lbl.setVisible(False)
        q_lay.addWidget(self.empty_queue_lbl)

        middle_row.addWidget(queue_frame, 3)

        # Right: Department Responders Roster
        resp_frame = QFrame()
        resp_frame.setStyleSheet(styles.CARD_STYLE)
        resp_frame.setFixedWidth(320)
        r_lay = QVBoxLayout(resp_frame)
        r_lay.setContentsMargins(16, 16, 16, 16)
        r_lay.setSpacing(10)

        r_head = QHBoxLayout()
        r_title = QLabel("Department Units")
        r_title.setFont(QFont("Arial", 14, QFont.Bold))
        r_title.setStyleSheet("color: #ffffff;")
        r_head.addWidget(r_title)
        r_head.addStretch(1)

        self.resp_count_lbl = QLabel("0 active")
        self.resp_count_lbl.setFont(QFont("Arial", 11))
        self.resp_count_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        r_head.addWidget(self.resp_count_lbl)
        r_lay.addLayout(r_head)

        # Scroll for responders
        resp_scroll = QScrollArea()
        resp_scroll.setWidgetResizable(True)
        resp_scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)
        self.resp_container = QWidget()
        self.resp_list_lay = QVBoxLayout(self.resp_container)
        self.resp_list_lay.setContentsMargins(0, 0, 0, 0)
        self.resp_list_lay.setSpacing(8)
        resp_scroll.setWidget(self.resp_container)
        r_lay.addWidget(resp_scroll)

        middle_row.addWidget(resp_frame, 1)
        c_lay.addLayout(middle_row)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, 1)

    def _create_stat_card(self, title: str, count: str, subtext: str, accent_color: str = "#ffffff") -> QFrame:
        card = QFrame()
        card.setStyleSheet(styles.CARD_STYLE)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(4)

        t_lbl = QLabel(title)
        t_lbl.setFont(QFont("Arial", 11))
        t_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        lay.addWidget(t_lbl)

        val_lbl = QLabel(count)
        val_lbl.setFont(QFont("Arial", 22, QFont.Bold))
        val_lbl.setStyleSheet(f"color: {accent_color};")
        lay.addWidget(val_lbl)
        card.val_lbl = val_lbl

        s_lbl = QLabel(subtext)
        s_lbl.setFont(QFont("Arial", 10))
        s_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        lay.addWidget(s_lbl)

        return card

    def load_data(self):
        dept = self.user.department
        if not dept:
            return

        # Fetch incidents routed to this department
        self.dept_incidents = self.db.get_incidents_by_department(dept)

        # Fetch responders belonging to this department
        self.dept_responders = self.db.get_responders_by_department(dept)

        # Calculate counts
        pending = [i for i in self.dept_incidents if (i.status or "").lower() in ("reported", "pending")]
        active = [i for i in self.dept_incidents if (i.status or "").lower() in ("assigned", "ongoing")]
        resolved = [i for i in self.dept_incidents if (i.status or "").lower() in ("solved", "closed", "resolved")]
        avail_responders = [r for r in self.dept_responders if (r.status or "").lower() in ("available", "active")]

        self.card_pending.val_lbl.setText(str(len(pending)))
        self.card_active.val_lbl.setText(str(len(active)))
        self.card_responders.val_lbl.setText(str(len(avail_responders)))
        self.card_resolved.val_lbl.setText(str(len(resolved)))

        # Update Queue Table: show pending first, then active
        queue_items = pending + active
        self.queue_count_lbl.setText(f"{len(queue_items)} active cases")

        if not queue_items:
            self.queue_table.setVisible(False)
            self.empty_queue_lbl.setVisible(True)
        else:
            self.queue_table.setVisible(True)
            self.empty_queue_lbl.setVisible(False)
            self._populate_queue_table(queue_items)

        # Update Responders roster
        self.resp_count_lbl.setText(f"{len(avail_responders)} available")
        self._populate_responders_roster(self.dept_responders)

    def _populate_queue_table(self, incidents):
        self.queue_table.setRowCount(len(incidents))
        for row, inc in enumerate(incidents):
            # ID
            id_item = QTableWidgetItem(inc.id)
            id_item.setForeground(Qt.white)
            id_item.setFont(QFont("Arial", 11, QFont.Bold))
            self.queue_table.setItem(row, 0, id_item)

            # Type
            name = get_incident_display_name(inc.type)
            type_item = QTableWidgetItem(name)
            type_item.setForeground(Qt.white)
            type_item.setFont(QFont("Arial", 11))
            self.queue_table.setItem(row, 1, type_item)

            # Priority
            p_badge = QLabel(inc.priority.upper())
            p_badge.setStyleSheet(styles.priority_badge_style(inc.priority))
            p_badge.setAlignment(Qt.AlignCenter)
            p_cell = QWidget()
            p_lay = QHBoxLayout(p_cell)
            p_lay.setContentsMargins(6, 4, 6, 4)
            p_lay.addWidget(p_badge)
            self.queue_table.setCellWidget(row, 2, p_cell)

            # Status
            st_badge = QLabel((inc.status or "Pending").title())
            st_badge.setStyleSheet(styles.status_badge_style(inc.status))
            st_badge.setAlignment(Qt.AlignCenter)
            st_cell = QWidget()
            st_lay = QHBoxLayout(st_cell)
            st_lay.setContentsMargins(6, 4, 6, 4)
            st_lay.addWidget(st_badge)
            self.queue_table.setCellWidget(row, 3, st_cell)

            # Assigned Responder
            resp_txt = inc.responder_name or "Unassigned"
            resp_item = QTableWidgetItem(resp_txt)
            if not inc.responder_name:
                resp_item.setForeground(Qt.yellow)
            else:
                resp_item.setForeground(Qt.white)
            resp_item.setFont(QFont("Arial", 11))
            self.queue_table.setItem(row, 4, resp_item)

            # Action button
            act_cell = QWidget()
            act_lay = QHBoxLayout(act_cell)
            act_lay.setContentsMargins(4, 2, 4, 2)
            act_lay.setSpacing(6)

            dispatch_btn = QPushButton("Dispatch" if not inc.responder_id else "Reassign")
            dispatch_btn.setFixedHeight(28)
            dispatch_btn.setCursor(Qt.PointingHandCursor)
            if not inc.responder_id:
                dispatch_btn.setStyleSheet(styles.BUTTON_PRIMARY)
            else:
                dispatch_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            dispatch_btn.clicked.connect(lambda _, item=inc: self.open_dispatch_dialog(item))
            act_lay.addWidget(dispatch_btn)

            view_btn = QPushButton("Case")
            view_btn.setFixedHeight(28)
            view_btn.setCursor(Qt.PointingHandCursor)
            view_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            view_btn.clicked.connect(lambda _, item=inc: self.open_case.emit(item.id))
            act_lay.addWidget(view_btn)

            self.queue_table.setCellWidget(row, 5, act_cell)
            self.queue_table.setRowHeight(row, 44)

    def _populate_responders_roster(self, responders):
        # Clear existing
        while self.resp_list_lay.count():
            item = self.resp_list_lay.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not responders:
            empty = QLabel("No responders in this department.")
            empty.setFont(QFont("Arial", 11))
            empty.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; padding: 12px 0;")
            empty.setAlignment(Qt.AlignCenter)
            self.resp_list_lay.addWidget(empty)
            return

        for resp in responders:
            card = QFrame()
            card.setStyleSheet(f"""
                QFrame {{
                    background-color: {styles.COLOR_BG_CARD};
                    border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                    border-radius: 6px;
                }}
            """)
            c_lay = QVBoxLayout(card)
            c_lay.setContentsMargins(10, 8, 10, 8)
            c_lay.setSpacing(4)

            top_r = QHBoxLayout()
            name_lbl = QLabel(resp.name)
            name_lbl.setFont(QFont("Arial", 11, QFont.Bold))
            name_lbl.setStyleSheet("color: #ffffff; border: none;")
            top_r.addWidget(name_lbl)
            top_r.addStretch(1)

            is_avail = (resp.status or "available").lower() in ("available", "active")
            badge_txt = "Available" if is_avail else "Busy"
            status_badge = QLabel(badge_txt)
            status_badge.setStyleSheet(styles.availability_badge_style(badge_txt))
            top_r.addWidget(status_badge)
            c_lay.addLayout(top_r)

            spec = resp.responder_category or "General"
            cnt = getattr(resp, 'active_incidents', 0)
            sub_lbl = QLabel(f"{spec} · {cnt} active")
            sub_lbl.setFont(QFont("Arial", 10))
            sub_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
            c_lay.addWidget(sub_lbl)

            self.resp_list_lay.addWidget(card)

        self.resp_list_lay.addStretch(1)

    def open_dispatch_dialog(self, incident):
        dlg = DispatchResponderDialog(incident, self.user, self.db, parent=self)
        if dlg.exec_() == DispatchResponderDialog.Accepted:
            self.load_data()
