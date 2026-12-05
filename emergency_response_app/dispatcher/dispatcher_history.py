# dispatcher/dispatcher_history.py
"""
Dispatcher Department Incident History View.
Shows past resolved, solved, and closed incident records for the Dispatcher's department.
"""
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QLineEdit
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name


class DispatcherHistory(QWidget):
    """
    Department Incident History archive view for Dispatcher.
    """

    open_case = pyqtSignal(str)

    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.history_incidents = []
        self.filtered_incidents = []

        self.init_ui()
        self.load_history()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_history)
        self.timer.start(8000)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # Header
        top_h = QHBoxLayout()
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel(f"{self.user.department} Department History")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel("Historical record of resolved emergency operations, dispatcher logs, and responder outcomes")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        top_h.addLayout(title_lay)
        top_h.addStretch(1)

        dept_badge = QLabel(f" {self.user.department} Archive ")
        dept_badge.setFont(QFont("Arial", 11, QFont.Bold))
        dept_badge.setStyleSheet("""
            QLabel {
                background-color: #3b1652;
                color: #d8b4fe;
                border: 1px solid #7c3aed;
                border-radius: 6px;
                padding: 6px 14px;
            }
        """)
        top_h.addWidget(dept_badge)
        root_layout.addLayout(top_h)

        # Search filter
        search_card = QFrame()
        search_card.setStyleSheet(styles.CARD_STYLE)
        s_lay = QHBoxLayout(search_card)
        s_lay.setContentsMargins(16, 12, 16, 12)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search history by case ID, type, reporter or responder...")
        self.search_input.setFixedHeight(36)
        self.search_input.setStyleSheet(styles.INPUT_STYLE)
        self.search_input.textChanged.connect(self.apply_filters)
        s_lay.addWidget(self.search_input)

        root_layout.addWidget(search_card)

        # Summary line
        self.summary_lbl = QLabel("0 resolved cases recorded")
        self.summary_lbl.setFont(QFont("Arial", 11))
        self.summary_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        root_layout.addWidget(self.summary_lbl)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Case ID", "Incident Type", "Priority", "Status", "Responder", "Dispatched By", "Actions"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Fixed)
        self.table.setColumnWidth(6, 120)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setStyleSheet(styles.TABLE_STYLE)
        root_layout.addWidget(self.table, 1)

    def load_history(self):
        dept = self.user.department
        if not dept:
            return

        all_dept = self.db.get_incidents_by_department(dept)
        # Filter for resolved/solved/closed
        self.history_incidents = [
            i for i in all_dept
            if (i.status or "").lower() in ("solved", "closed", "resolved")
        ]
        self.apply_filters()

    def apply_filters(self):
        query = self.search_input.text().strip().lower()

        filtered = []
        for inc in self.history_incidents:
            if query:
                id_m = query in inc.id.lower()
                type_m = query in inc.type.lower()
                rep_m = query in (inc.reporter_name or "").lower()
                resp_m = query in (inc.responder_name or "").lower()
                disp_m = query in (getattr(inc, 'dispatcher_name', '') or '').lower()
                if not (id_m or type_m or rep_m or resp_m or disp_m):
                    continue
            filtered.append(inc)

        self.filtered_incidents = filtered
        self.summary_lbl.setText(f"{len(filtered)} resolved operations in {self.user.department} archive")
        self._populate_table()

    def _populate_table(self):
        self.table.setRowCount(len(self.filtered_incidents))
        for row, inc in enumerate(self.filtered_incidents):
            # ID
            id_item = QTableWidgetItem(inc.id)
            id_item.setForeground(Qt.white)
            id_item.setFont(QFont("Arial", 11, QFont.Bold))
            self.table.setItem(row, 0, id_item)

            # Type
            type_item = QTableWidgetItem(get_incident_display_name(inc.type))
            type_item.setForeground(Qt.white)
            type_item.setFont(QFont("Arial", 11))
            self.table.setItem(row, 1, type_item)

            # Priority
            p_badge = QLabel(inc.priority.upper())
            p_badge.setStyleSheet(styles.priority_badge_style(inc.priority))
            p_badge.setAlignment(Qt.AlignCenter)
            p_cell = QWidget()
            p_lay = QHBoxLayout(p_cell)
            p_lay.setContentsMargins(6, 4, 6, 4)
            p_lay.addWidget(p_badge)
            self.table.setCellWidget(row, 2, p_cell)

            # Status
            st_badge = QLabel((inc.status or "Solved").title())
            st_badge.setStyleSheet(styles.status_badge_style(inc.status))
            st_badge.setAlignment(Qt.AlignCenter)
            st_cell = QWidget()
            st_lay = QHBoxLayout(st_cell)
            st_lay.setContentsMargins(6, 4, 6, 4)
            st_lay.addWidget(st_badge)
            self.table.setCellWidget(row, 3, st_cell)

            # Responder
            resp_item = QTableWidgetItem(inc.responder_name or "—")
            resp_item.setForeground(Qt.white)
            resp_item.setFont(QFont("Arial", 11))
            self.table.setItem(row, 4, resp_item)

            # Dispatched By
            disp_txt = getattr(inc, 'dispatcher_name', None) or "Direct / Auto"
            disp_item = QTableWidgetItem(disp_txt)
            disp_item.setForeground(Qt.lightGray)
            disp_item.setFont(QFont("Arial", 11))
            self.table.setItem(row, 5, disp_item)

            # Action button
            act_cell = QWidget()
            act_lay = QHBoxLayout(act_cell)
            act_lay.setContentsMargins(4, 2, 4, 2)

            view_btn = QPushButton("Case File")
            view_btn.setFixedHeight(28)
            view_btn.setCursor(Qt.PointingHandCursor)
            view_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            view_btn.clicked.connect(lambda _, item=inc: self.open_case.emit(item.id))
            act_lay.addWidget(view_btn)

            self.table.setCellWidget(row, 6, act_cell)
            self.table.setRowHeight(row, 44)
