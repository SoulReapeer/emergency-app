# dispatcher/dispatcher_incidents.py
"""
Dispatcher Incident Queue View.
Allows filtering and managing all incidents routed to the Dispatcher's department.
"""
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView,
    QLineEdit, QComboBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name
from dispatcher.dispatcher_dialogs import DispatchResponderDialog


class DispatcherIncidents(QWidget):
    """
    Dedicated incident queue management for Dispatcher.
    Filterable by status, priority, and text search.
    """

    open_case = pyqtSignal(str)

    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.all_dept_incidents = []
        self.filtered_incidents = []

        self.init_ui()
        self.load_incidents()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_incidents)
        self.timer.start(5000)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        top_h = QHBoxLayout()
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel(f"{self.user.department} Incident Queue")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel("Review reported emergencies, assess priority, and assign department responders")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        top_h.addLayout(title_lay)
        top_h.addStretch(1)

        dept_badge = QLabel(f" {self.user.department} ")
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

        # ── Filters & Tabs ───────────────────────────────────────────────────
        filter_card = QFrame()
        filter_card.setStyleSheet(styles.CARD_STYLE)
        f_lay = QVBoxLayout(filter_card)
        f_lay.setContentsMargins(16, 14, 16, 14)
        f_lay.setSpacing(10)

        # Status Tabs row
        tabs_row = QHBoxLayout()
        tabs_row.setSpacing(8)

        self.status_tabs = ["All", "Pending", "Active", "Resolved"]
        self.tab_buttons = {}
        self.current_status_tab = "All"

        for tab_name in self.status_tabs:
            btn = QPushButton(tab_name)
            btn.setFixedHeight(32)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, t=tab_name: self.set_status_tab(t))
            tabs_row.addWidget(btn)
            self.tab_buttons[tab_name] = btn

        tabs_row.addStretch(1)
        f_lay.addLayout(tabs_row)

        # Search and Priority filter row
        search_row = QHBoxLayout()
        search_row.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by case ID, type, location or reporter...")
        self.search_input.setFixedHeight(36)
        self.search_input.setStyleSheet(styles.INPUT_STYLE)
        self.search_input.textChanged.connect(self.apply_filters)
        search_row.addWidget(self.search_input, 3)

        self.priority_filter = QComboBox()
        self.priority_filter.addItems(["All Priorities", "High", "Medium", "Low"])
        self.priority_filter.setFixedHeight(36)
        self.priority_filter.setStyleSheet(styles.COMBO_STYLE)
        self.priority_filter.currentTextChanged.connect(self.apply_filters)
        search_row.addWidget(self.priority_filter, 1)

        f_lay.addLayout(search_row)
        root_layout.addWidget(filter_card)

        # Summary count line
        self.summary_lbl = QLabel("0 incidents in queue")
        self.summary_lbl.setFont(QFont("Arial", 11))
        self.summary_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        root_layout.addWidget(self.summary_lbl)

        # ── Incident Table ───────────────────────────────────────────────────
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Case ID", "Incident Type", "Location", "Priority", "Status", "Responder", "Actions"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Fixed)
        self.table.setColumnWidth(6, 170)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setStyleSheet(styles.TABLE_STYLE)
        root_layout.addWidget(self.table, 1)

        self._update_tab_styles()

    def set_status_tab(self, tab_name: str):
        self.current_status_tab = tab_name
        self._update_tab_styles()
        self.apply_filters()

    def _update_tab_styles(self):
        active_style = f"""
            QPushButton {{
                background-color: #3b1652;
                color: #ffffff;
                border: 1px solid #7c3aed;
                border-radius: 6px;
                padding: 4px 14px;
                font-size: 12px;
                font-weight: 600;
            }}
        """
        inactive_style = f"""
            QPushButton {{
                background-color: transparent;
                color: {styles.COLOR_TEXT_MUTED};
                border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                border-radius: 6px;
                padding: 4px 14px;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: #241d30;
                color: {styles.COLOR_TEXT_MAIN};
            }}
        """
        for name, btn in self.tab_buttons.items():
            btn.setStyleSheet(active_style if name == self.current_status_tab else inactive_style)

    def load_incidents(self):
        dept = self.user.department
        if not dept:
            return
        self.all_dept_incidents = self.db.get_incidents_by_department(dept)
        self.apply_filters()

    def apply_filters(self):
        query = self.search_input.text().strip().lower()
        priority_sel = self.priority_filter.currentText().lower()

        filtered = []
        for inc in self.all_dept_incidents:
            status = (inc.status or "pending").lower()

            # Status tab filter
            if self.current_status_tab == "Pending":
                if status not in ("reported", "pending"):
                    continue
            elif self.current_status_tab == "Active":
                if status not in ("assigned", "ongoing"):
                    continue
            elif self.current_status_tab == "Resolved":
                if status not in ("solved", "closed", "resolved"):
                    continue

            # Priority filter
            if priority_sel != "all priorities" and inc.priority.lower() != priority_sel:
                continue

            # Search text filter
            if query:
                id_m = query in inc.id.lower()
                type_m = query in inc.type.lower()
                loc_m = query in (inc.location or "").lower()
                rep_m = query in (inc.reporter_name or "").lower()
                resp_m = query in (inc.responder_name or "").lower()
                if not (id_m or type_m or loc_m or rep_m or resp_m):
                    continue

            filtered.append(inc)

        self.filtered_incidents = filtered
        self.summary_lbl.setText(f"{len(filtered)} incidents matching filters in {self.user.department} queue")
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

            # Location
            loc_item = QTableWidgetItem(inc.location or "—")
            loc_item.setForeground(Qt.white)
            loc_item.setFont(QFont("Arial", 11))
            self.table.setItem(row, 2, loc_item)

            # Priority badge
            p_badge = QLabel(inc.priority.upper())
            p_badge.setStyleSheet(styles.priority_badge_style(inc.priority))
            p_badge.setAlignment(Qt.AlignCenter)
            p_cell = QWidget()
            p_lay = QHBoxLayout(p_cell)
            p_lay.setContentsMargins(6, 4, 6, 4)
            p_lay.addWidget(p_badge)
            self.table.setCellWidget(row, 3, p_cell)

            # Status badge
            st_badge = QLabel((inc.status or "Pending").title())
            st_badge.setStyleSheet(styles.status_badge_style(inc.status))
            st_badge.setAlignment(Qt.AlignCenter)
            st_cell = QWidget()
            st_lay = QHBoxLayout(st_cell)
            st_lay.setContentsMargins(6, 4, 6, 4)
            st_lay.addWidget(st_badge)
            self.table.setCellWidget(row, 4, st_cell)

            # Responder
            resp_txt = inc.responder_name or "Unassigned"
            resp_item = QTableWidgetItem(resp_txt)
            if not inc.responder_name:
                resp_item.setForeground(Qt.yellow)
            else:
                resp_item.setForeground(Qt.white)
            resp_item.setFont(QFont("Arial", 11))
            self.table.setItem(row, 5, resp_item)

            # Action buttons
            act_cell = QWidget()
            act_lay = QHBoxLayout(act_cell)
            act_lay.setContentsMargins(4, 2, 4, 2)
            act_lay.setSpacing(6)

            disp_btn = QPushButton("Dispatch" if not inc.responder_id else "Reassign")
            disp_btn.setFixedHeight(28)
            disp_btn.setCursor(Qt.PointingHandCursor)
            if not inc.responder_id:
                disp_btn.setStyleSheet(styles.BUTTON_PRIMARY)
            else:
                disp_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            disp_btn.clicked.connect(lambda _, item=inc: self.open_dispatch_dialog(item))
            act_lay.addWidget(disp_btn)

            view_btn = QPushButton("Case File")
            view_btn.setFixedHeight(28)
            view_btn.setCursor(Qt.PointingHandCursor)
            view_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            view_btn.clicked.connect(lambda _, item=inc: self.open_case.emit(item.id))
            act_lay.addWidget(view_btn)

            self.table.setCellWidget(row, 6, act_cell)
            self.table.setRowHeight(row, 44)

    def open_dispatch_dialog(self, incident):
        dlg = DispatchResponderDialog(incident, self.user, self.db, parent=self)
        if dlg.exec_() == DispatchResponderDialog.Accepted:
            self.load_incidents()
