# admin/admin_incidents.py
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QComboBox, QMessageBox
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name
from admin.admin_dialogs import IncidentDetailsDialog
from dialogs import FeedbackAlert, ConfirmationDialog


class AdminIncidents(QWidget):
    """
    Figma-accurate Incidents Management screen (Screenshot 2).
    """

    def __init__(self, incidents, users, db):
        super().__init__()
        self.incidents = incidents or []
        self.users = users or []
        self.db = db
        self.current_filter_tab = "all"  # 'all', 'pending', 'ongoing', 'solved'

        self.init_ui()
        self.load_data()

        # Auto refresh
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_data)
        self.timer.start(5000)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel("Incidents Management")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel("Review reports, monitor lifecycle and dispatch available responders")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        root_layout.addLayout(title_lay)

        # ── Filter Tabs ──────────────────────────────────────────────────────
        tabs_row = QHBoxLayout()
        tabs_row.setSpacing(8)

        self.tab_buttons = {}
        tab_defs = [
            ("all", "All Incidents"),
            ("pending", "Pending"),
            ("ongoing", "Ongoing"),
            ("solved", "Solved"),
            ("unmapped", "Unmapped Review"),
        ]

        for key, text in tab_defs:
            btn = QPushButton(text)
            btn.setFixedHeight(34)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, k=key: self.set_filter_tab(k))
            tabs_row.addWidget(btn)
            self.tab_buttons[key] = btn

        tabs_row.addStretch(1)
        root_layout.addLayout(tabs_row)

        # ── Search & Filter Controls ─────────────────────────────────────────
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(14)

        # Search field
        s_lay = QVBoxLayout()
        s_lay.setSpacing(4)
        s_lbl = QLabel("Search incidents")
        s_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        s_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("ID, type or location")
        self.search_input.setFixedHeight(36)
        self.search_input.setStyleSheet(styles.INPUT_STYLE)
        self.search_input.textChanged.connect(self.apply_filter)
        s_lay.addWidget(s_lbl)
        s_lay.addWidget(self.search_input)
        ctrl_row.addLayout(s_lay, 2)

        # Category combo
        c_lay = QVBoxLayout()
        c_lay.setSpacing(4)
        c_lbl = QLabel("Category")
        c_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        c_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.cat_filter = QComboBox()
        self.cat_filter.addItems(["All categories", "Medical", "Fire", "Police", "Traffic", "Hazardous Material"])
        self.cat_filter.setFixedHeight(36)
        self.cat_filter.setStyleSheet(styles.COMBO_STYLE)
        self.cat_filter.currentTextChanged.connect(self.apply_filter)
        c_lay.addWidget(c_lbl)
        c_lay.addWidget(self.cat_filter)
        ctrl_row.addLayout(c_lay, 1)

        # Status combo
        st_lay = QVBoxLayout()
        st_lay.setSpacing(4)
        st_lbl = QLabel("Status")
        st_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        st_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All statuses", "Pending", "Assigned", "Ongoing", "Solved"])
        self.status_filter.setFixedHeight(36)
        self.status_filter.setStyleSheet(styles.COMBO_STYLE)
        self.status_filter.currentTextChanged.connect(self.apply_filter)
        st_lay.addWidget(st_lbl)
        st_lay.addWidget(self.status_filter)
        ctrl_row.addLayout(st_lay, 1)

        root_layout.addLayout(ctrl_row)

        ctrl_note = QLabel("Interactive search, category and status controls are connected.")
        ctrl_note.setFont(QFont("Arial", 10))
        ctrl_note.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        root_layout.addWidget(ctrl_note)

        # ── Section Title Row ────────────────────────────────────────────────
        sec_row = QHBoxLayout()
        self.sec_title = QLabel("All incidents · 0")
        self.sec_title.setFont(QFont("Arial", 14, QFont.Bold))
        self.sec_title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        sec_row.addWidget(self.sec_title)

        sec_row.addStretch(1)

        note_aside = QLabel("Assigned records remain in All Incidents")
        note_aside.setFont(QFont("Arial", 11))
        note_aside.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        sec_row.addWidget(note_aside)
        root_layout.addLayout(sec_row)

        # ── Table ────────────────────────────────────────────────────────────
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Incident / report facts", "Priority", "Status", "Responder", "Actions"
        ])
        self.table.setStyleSheet(styles.TABLE_STYLE)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setFocusPolicy(Qt.NoFocus)
        root_layout.addWidget(self.table, 1)

        # ── Bottom Dispatch Guidance ─────────────────────────────────────────
        guidance = QLabel("Quick dispatch assigns the first available responder. To deliberately choose a responder, use manual assignment from the Admin Dashboard.")
        guidance.setFont(QFont("Arial", 11))
        guidance.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; line-height: 1.4;")
        root_layout.addWidget(guidance)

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

        self._update_tab_styles()

    def set_filter_tab(self, tab_key: str):
        self.current_filter_tab = tab_key
        self._update_tab_styles()
        self.apply_filter()

    def _update_tab_styles(self):
        for k, btn in self.tab_buttons.items():
            if k == self.current_filter_tab:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {styles.COLOR_PURPLE_PRIMARY};
                        color: #ffffff;
                        border: 1px solid {styles.COLOR_PURPLE_HOVER};
                        border-radius: 6px;
                        padding: 6px 16px;
                        font-size: 13px;
                        font-weight: 600;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: transparent;
                        color: {styles.COLOR_TEXT_MUTED};
                        border: 1px solid transparent;
                        border-radius: 6px;
                        padding: 6px 16px;
                        font-size: 13px;
                        font-weight: 500;
                    }}
                    QPushButton:hover {{
                        background-color: #2b2533;
                        color: {styles.COLOR_TEXT_MAIN};
                    }}
                """)

    def load_data(self):
        self.incidents = self.db.get_all_incidents()
        self.users = self.db.get_all_users()
        self.apply_filter()

        now_str = datetime.now().strftime("%d %b %Y, %H:%M")
        self.foot_time.setText(f"Sample data · {now_str}")

    def apply_filter(self):
        query = self.search_input.text().strip().lower()
        cat = self.cat_filter.currentText()
        st = self.status_filter.currentText().lower()

        filtered = []
        for inc in self.incidents:
            inc_status = (inc.status or "pending").lower()
            inc_cat = (inc.incident_category or "").lower()
            inc_type = (inc.type or "").lower()
            inc_loc = (inc.location or "").lower()
            inc_id = (inc.id or "").lower()

            # Tab filter
            if self.current_filter_tab == "pending" and inc_status != "pending":
                continue
            elif self.current_filter_tab == "ongoing" and inc_status not in ("ongoing", "assigned"):
                continue
            elif self.current_filter_tab == "solved" and inc_status != "solved":
                continue
            elif self.current_filter_tab == "unmapped" and getattr(inc, "department", None):
                continue

            # Status dropdown
            if st != "all statuses" and inc_status != st:
                continue

            # Category dropdown
            if cat != "All categories" and cat.lower() not in inc_cat:
                continue

            # Search query
            if query:
                if (query not in inc_id and query not in inc_type and
                    query not in inc_loc and query not in inc_cat):
                    continue

            filtered.append(inc)

        # Update section title
        prefix = "All incidents" if self.current_filter_tab == "all" else f"{self.current_filter_tab.title()} incidents"
        self.sec_title.setText(f"{prefix} · {len(filtered)}")

        self.table.setRowCount(len(filtered))
        for row_idx, inc in enumerate(filtered):
            self.table.setRowHeight(row_idx, 56)

            # Col 0: Incident / report facts
            w0 = QWidget()
            w0_lay = QVBoxLayout(w0)
            w0_lay.setContentsMargins(10, 8, 10, 8)
            w0_lay.setSpacing(2)

            t_lbl = QLabel(f"{inc.id} · {get_incident_display_name(inc.type)}")
            t_lbl.setFont(QFont("Arial", 12, QFont.Bold))
            t_lbl.setStyleSheet("color: #ffffff; border: none;")

            c_time = inc.created_at.strftime('%H:%M') if isinstance(inc.created_at, datetime) else str(inc.created_at)[:5]
            dept = getattr(inc, "department", None)
            dept_tag = dept if dept else "⚠ UNMAPPED"
            sub_facts = f"{dept_tag} · {inc.location or 'Unknown location'} · {c_time}"
            f_lbl = QLabel(sub_facts)
            f_lbl.setFont(QFont("Arial", 10))
            if not dept:
                f_lbl.setStyleSheet("color: #fca5a5; border: none; font-weight: bold;")
            else:
                f_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")

            w0_lay.addWidget(t_lbl)
            w0_lay.addWidget(f_lbl)
            self.table.setCellWidget(row_idx, 0, w0)

            # Col 1: Priority
            w1 = QWidget()
            w1_lay = QHBoxLayout(w1)
            w1_lay.setContentsMargins(8, 0, 8, 0)
            w1_lay.setAlignment(Qt.AlignCenter)
            p_badge = QLabel((inc.priority or "P3").upper())
            p_badge.setStyleSheet(styles.priority_badge_style(inc.priority))
            w1_lay.addWidget(p_badge)
            self.table.setCellWidget(row_idx, 1, w1)

            # Col 2: Status
            w2 = QWidget()
            w2_lay = QHBoxLayout(w2)
            w2_lay.setContentsMargins(8, 0, 8, 0)
            w2_lay.setAlignment(Qt.AlignCenter)
            s_badge = QLabel((inc.status or "pending").title())
            s_badge.setStyleSheet(styles.status_badge_style(inc.status))
            w2_lay.addWidget(s_badge)
            self.table.setCellWidget(row_idx, 2, w2)

            # Col 3: Responder
            resp_name = inc.responder_name if inc.responder_name else "Unassigned"
            r_item = QTableWidgetItem(resp_name)
            r_item.setFont(QFont("Arial", 11))
            if not inc.responder_name:
                r_item.setForeground(Qt.gray)
            self.table.setItem(row_idx, 3, r_item)

            # Col 4: Actions
            w4 = QWidget()
            w4_lay = QHBoxLayout(w4)
            w4_lay.setContentsMargins(6, 6, 6, 6)
            w4_lay.setSpacing(8)

            det_btn = QPushButton("Details")
            det_btn.setFixedHeight(30)
            det_btn.setCursor(Qt.PointingHandCursor)
            det_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            det_btn.clicked.connect(lambda _, i_id=inc.id: self.open_details(i_id))
            w4_lay.addWidget(det_btn)

            if (inc.status or "").lower() == "pending" and not inc.responder_name:
                qd_btn = QPushButton("Quick dispatch")
                qd_btn.setFixedHeight(30)
                qd_btn.setCursor(Qt.PointingHandCursor)
                qd_btn.setStyleSheet(styles.BUTTON_PRIMARY)
                qd_btn.clicked.connect(lambda _, i_id=inc.id: self.quick_dispatch(i_id))
                w4_lay.addWidget(qd_btn)

            self.table.setCellWidget(row_idx, 4, w4)

    def open_details(self, incident_id: str):
        # Open full Case File if possible via MainWindow, or IncidentDetailsDialog
        top = self.window()
        if hasattr(top, "open_case_file"):
            top.open_case_file(incident_id)
        else:
            inc = self.db.get_incident_by_id(incident_id)
            if inc:
                dlg = IncidentDetailsDialog(inc, self.db, parent=self)
                dlg.exec_()
                self.load_data()

    def quick_dispatch(self, incident_id: str):
        inc = self.db.get_incident_by_id(incident_id)
        if not inc:
            return

        all_users = self.db.get_all_users()
        responders = [u for u in all_users if u.role == "responder" and (u.status or "").lower() == "available"]

        # Match category if possible
        inc_cat = (inc.incident_category or "").lower().strip()
        matched = [r for r in responders if not r.responder_category or r.responder_category.lower().strip() == inc_cat]
        chosen = matched[0] if matched else (responders[0] if responders else None)

        if not chosen:
            dlg = FeedbackAlert(
                title="No available responder",
                message="The incident remains Pending. No available responder was found.",
                is_error=True,
                parent=self
            )
            dlg.exec_()
            return

        # Perform Quick dispatch
        self.db.assign_incident(inc.id, chosen.id, chosen.name)
        self.db.update_user_active_incidents(chosen.id, chosen.active_incidents + 1)
        self.load_data()

        dlg = FeedbackAlert(
            title="Responder assigned",
            message=f"{chosen.name} ({chosen.id}) was assigned to {inc.id}. Status is now Assigned.",
            is_error=False,
            parent=self
        )
        dlg.exec_()
