# admin/admin_dashboard.py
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
from admin.admin_dialogs import IncidentDetailsDialog, ManualAssignDialog


class AdminDashboard(QWidget):
    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.init_ui()
        self.load_data()

        # Auto-refresh every 5 seconds
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_data)
        self.timer.start(5000)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(18)

        # ── Header ──────────────────────────────────────────────────────────
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        header = QLabel("Admin Dashboard")
        header.setFont(QFont("Arial", 20, QFont.Bold))
        header.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(header)

        sub_header = QLabel("System-wide incident overview and dispatch access")
        sub_header.setFont(QFont("Arial", 12))
        sub_header.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub_header)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        manage_btn = QPushButton("📋 Manage incidents")
        manage_btn.setFixedHeight(38)
        manage_btn.setCursor(Qt.PointingHandCursor)
        manage_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        manage_btn.clicked.connect(self.on_manage_incidents_clicked)
        header_row.addWidget(manage_btn)

        root_layout.addLayout(header_row)

        # ── 5 Stat Cards (Screenshot 1) ──────────────────────────────────────
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)

        self.card_total = self._create_stat_card("Total incidents", "0", "All system reports")
        self.card_pending = self._create_stat_card("Pending", "0", "Awaiting assignment")
        self.card_assigned = self._create_stat_card("Assigned", "0", "Responder linked")
        self.card_ongoing = self._create_stat_card("Ongoing", "0", "Active response")
        self.card_solved = self._create_stat_card("Solved", "0", "Completed cases")

        stats_row.addWidget(self.card_total)
        stats_row.addWidget(self.card_pending)
        stats_row.addWidget(self.card_assigned)
        stats_row.addWidget(self.card_ongoing)
        stats_row.addWidget(self.card_solved)
        root_layout.addLayout(stats_row)

        # ── Routing / Unmapped / No-Dispatcher Alert Banner ──────────────────
        self.routing_alert_box = QFrame()
        self.routing_alert_box.setStyleSheet("""
            QFrame {
                background-color: #3b1111;
                border: 1px solid #7f1d1d;
                border-radius: 8px;
                padding: 10px 14px;
            }
        """)
        alert_lay = QHBoxLayout(self.routing_alert_box)
        alert_lay.setContentsMargins(12, 8, 12, 8)
        alert_lay.setSpacing(10)

        self.routing_alert_lbl = QLabel("")
        self.routing_alert_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        self.routing_alert_lbl.setStyleSheet("color: #fca5a5; border: none;")
        self.routing_alert_lbl.setWordWrap(True)
        alert_lay.addWidget(self.routing_alert_lbl, 1)

        alert_btn = QPushButton("Review in Incidents")
        alert_btn.setFixedHeight(30)
        alert_btn.setCursor(Qt.PointingHandCursor)
        alert_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        alert_btn.clicked.connect(self.on_manage_incidents_clicked)
        alert_lay.addWidget(alert_btn)

        self.routing_alert_box.setVisible(False)
        root_layout.addWidget(self.routing_alert_box)

        # ── Recent Incidents Table ───────────────────────────────────────────
        recent_hdr = QHBoxLayout()
        r_lbl = QLabel("Recent incidents")
        r_lbl.setFont(QFont("Arial", 14, QFont.Bold))
        r_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        recent_hdr.addWidget(r_lbl)
        recent_hdr.addStretch(1)

        self.table_count_lbl = QLabel("0 most recent reports · 0 total")
        self.table_count_lbl.setFont(QFont("Arial", 11))
        self.table_count_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        recent_hdr.addWidget(self.table_count_lbl)
        root_layout.addLayout(recent_hdr)

        self.incidents_table = QTableWidget()
        self.incidents_table.setColumnCount(6)
        self.incidents_table.setHorizontalHeaderLabels([
            "Incident / category", "Location", "Priority", "Status", "Reported", "Actions"
        ])
        self.incidents_table.setStyleSheet(styles.TABLE_STYLE)
        self.incidents_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.incidents_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.incidents_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.incidents_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.incidents_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.incidents_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.incidents_table.verticalHeader().setVisible(False)
        self.incidents_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.incidents_table.setFocusPolicy(Qt.NoFocus)
        root_layout.addWidget(self.incidents_table, 1)

        # ── Bottom Section: Priority overview + Manual dispatch ─────────────
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(14)

        # Left: Priority overview
        p_card = QFrame()
        p_card.setStyleSheet(styles.CARD_STYLE)
        pc_lay = QVBoxLayout(p_card)
        pc_lay.setContentsMargins(18, 16, 18, 16)
        pc_lay.setSpacing(10)

        p_title = QLabel("Priority overview")
        p_title.setFont(QFont("Arial", 13, QFont.Bold))
        p_title.setStyleSheet("color: #ffffff;")
        pc_lay.addWidget(p_title)

        self.p_pills_lay = QHBoxLayout()
        self.p_pills_lay.setSpacing(12)
        self.p1_lbl = self._create_p_pill("P1", "0")
        self.p2_lbl = self._create_p_pill("P2", "0")
        self.p3_lbl = self._create_p_pill("P3", "0")
        self.p4_lbl = self._create_p_pill("P4", "0")
        self.p_pills_lay.addWidget(self.p1_lbl)
        self.p_pills_lay.addWidget(self.p2_lbl)
        self.p_pills_lay.addWidget(self.p3_lbl)
        self.p_pills_lay.addWidget(self.p4_lbl)
        self.p_pills_lay.addStretch(1)
        pc_lay.addLayout(self.p_pills_lay)

        p_note = QLabel("P5 reserved · no operational incidents")
        p_note.setFont(QFont("Arial", 11))
        p_note.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        pc_lay.addWidget(p_note)
        bottom_row.addWidget(p_card, 1)

        # Right: Manual dispatch
        d_card = QFrame()
        d_card.setStyleSheet(styles.CARD_STYLE)
        dc_lay = QVBoxLayout(d_card)
        dc_lay.setContentsMargins(18, 16, 18, 16)
        dc_lay.setSpacing(8)

        d_title = QLabel("Manual dispatch")
        d_title.setFont(QFont("Arial", 13, QFont.Bold))
        d_title.setStyleSheet("color: #ffffff;")
        dc_lay.addWidget(d_title)

        self.disp_avail_lbl = QLabel("Available responders: 0 of 0")
        self.disp_avail_lbl.setFont(QFont("Arial", 12))
        self.disp_avail_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        dc_lay.addWidget(self.disp_avail_lbl)

        d_sub = QLabel("Use Assign on a pending incident to choose an available responder.")
        d_sub.setFont(QFont("Arial", 11))
        d_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        dc_lay.addWidget(d_sub)

        self.dispatch_action_btn = QPushButton("Assign responder")
        self.dispatch_action_btn.setFixedHeight(34)
        self.dispatch_action_btn.setCursor(Qt.PointingHandCursor)
        self.dispatch_action_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        self.dispatch_action_btn.clicked.connect(self._on_bottom_assign_clicked)
        dc_lay.addWidget(self.dispatch_action_btn)

        bottom_row.addWidget(d_card, 1)
        root_layout.addLayout(bottom_row)

        # ── Footer ───────────────────────────────────────────────────────────
        footer_row = QHBoxLayout()
        self.footer_time = QLabel("Sample data · Local SQLite workspace")
        self.footer_time.setFont(QFont("Arial", 10))
        self.footer_time.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        footer_row.addWidget(self.footer_time)

        footer_row.addStretch(1)

        refresh_info = QLabel("SQLite refresh · every 5s")
        refresh_info.setFont(QFont("Arial", 10))
        refresh_info.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        footer_row.addWidget(refresh_info)
        root_layout.addLayout(footer_row)

    def _create_stat_card(self, title: str, value: str, subtitle: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet(styles.CARD_STYLE)
        card.setFixedHeight(100)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(2)

        t_lbl = QLabel(title)
        t_lbl.setFont(QFont("Arial", 11))
        t_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; border: none;")
        lay.addWidget(t_lbl)

        v_lbl = QLabel(value)
        v_lbl.setFont(QFont("Arial", 24, QFont.Bold))
        v_lbl.setStyleSheet("color: #ffffff; border: none;")
        lay.addWidget(v_lbl)
        card._v_lbl = v_lbl

        s_lbl = QLabel(subtitle)
        s_lbl.setFont(QFont("Arial", 10))
        s_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        lay.addWidget(s_lbl)

        return card

    def _create_p_pill(self, priority: str, count: str) -> QWidget:
        container = QWidget()
        lay = QHBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        badge = QLabel(priority)
        badge.setStyleSheet(styles.priority_badge_style(priority))
        lay.addWidget(badge)

        val = QLabel(count)
        val.setFont(QFont("Arial", 12, QFont.Bold))
        val.setStyleSheet("color: #ffffff;")
        lay.addWidget(val)
        container._val_lbl = val
        return container

    def on_manage_incidents_clicked(self):
        # Notify MainWindow to navigate to incidents
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("incidents")

    def _on_bottom_assign_clicked(self):
        incidents = self.db.get_all_incidents()
        pending = [i for i in incidents if (i.status or "").lower() == "pending"]
        if pending:
            self.open_manual_assign(pending[0].id)
        else:
            self.on_manage_incidents_clicked()

    def open_details(self, incident_id: str):
        inc = self.db.get_incident_by_id(incident_id)
        if not inc:
            return
        dlg = IncidentDetailsDialog(inc, self.db, parent=self)
        dlg.assign_requested.connect(self.open_manual_assign)
        dlg.exec_()
        self.load_data()

    def open_manual_assign(self, incident_id: str):
        inc = self.db.get_incident_by_id(incident_id)
        if not inc:
            return
        dlg = ManualAssignDialog(inc, self.db, parent=self)
        dlg.assigned_success.connect(self.load_data)
        dlg.exec_()
        self.load_data()

    def load_data(self):
        all_incidents = self.db.get_all_incidents()
        all_users = self.db.get_all_users()

        total = len(all_incidents)
        pending = [i for i in all_incidents if (i.status or '').lower() == 'pending']
        assigned = [i for i in all_incidents if (i.status or '').lower() == 'assigned']
        ongoing = [i for i in all_incidents if (i.status or '').lower() == 'ongoing']
        solved = [i for i in all_incidents if (i.status or '').lower() == 'solved']

        # Update Stat Cards
        self.card_total._v_lbl.setText(str(total))
        self.card_pending._v_lbl.setText(str(len(pending)))
        self.card_assigned._v_lbl.setText(str(len(assigned)))
        self.card_ongoing._v_lbl.setText(str(len(ongoing)))
        self.card_solved._v_lbl.setText(str(len(solved)))

        # Check unmapped incidents and departments without active dispatchers
        unmapped = self.db.get_unmapped_incidents()
        active_disps = [
            u for u in all_users
            if u.role == "dispatcher" and getattr(u, "is_active", 1) == 1 and (u.status or "").lower() != "deactivated"
        ]
        covered_depts = {getattr(u, "department", "") for u in active_disps if getattr(u, "department", "")}
        uncovered_pending = [
            i for i in pending
            if getattr(i, "department", None) and i.department not in covered_depts
        ]

        alerts = []
        if unmapped:
            alerts.append(f"{len(unmapped)} incident(s) have an unmapped category requiring Admin review")
        if uncovered_pending:
            depts = sorted({i.department for i in uncovered_pending})
            alerts.append(f"{len(uncovered_pending)} pending incident(s) in department(s) with no active Dispatcher ({', '.join(depts)})")

        if alerts:
            self.routing_alert_lbl.setText("⚠  " + " · ".join(alerts))
            self.routing_alert_box.setVisible(True)
        else:
            self.routing_alert_box.setVisible(False)

        # Priority Counts
        p_counts = {'P1': 0, 'P2': 0, 'P3': 0, 'P4': 0}
        for inc in all_incidents:
            p = (inc.priority or '').upper()
            if p in p_counts:
                p_counts[p] += 1
        self.p1_lbl._val_lbl.setText(str(p_counts['P1']))
        self.p2_lbl._val_lbl.setText(str(p_counts['P2']))
        self.p3_lbl._val_lbl.setText(str(p_counts['P3']))
        self.p4_lbl._val_lbl.setText(str(p_counts['P4']))

        # Responders count
        responders = [u for u in all_users if u.role == 'responder']
        avail_resp = [u for u in responders if (u.status or '').lower() == 'available']
        self.disp_avail_lbl.setText(f"Available responders: {len(avail_resp)} of {len(responders)}")

        if pending:
            self.dispatch_action_btn.setText(f"Assign responder · {pending[0].id}")
            self.dispatch_action_btn.setEnabled(True)
        else:
            self.dispatch_action_btn.setText("No pending incidents")
            self.dispatch_action_btn.setEnabled(False)

        # Update Table (show 5 most recent)
        recent = sorted(
            all_incidents,
            key=lambda x: x.created_at if isinstance(x.created_at, datetime) else datetime.min,
            reverse=True
        )[:5]

        self.table_count_lbl.setText(f"{len(recent)} most recent reports · {total} total")
        self.incidents_table.setRowCount(len(recent))

        for row_idx, inc in enumerate(recent):
            self.incidents_table.setRowHeight(row_idx, 52)

            # Col 0: Incident / Category
            w0 = QWidget()
            w0_lay = QVBoxLayout(w0)
            w0_lay.setContentsMargins(10, 6, 10, 6)
            w0_lay.setSpacing(2)
            t_lbl = QLabel(f"{inc.id} · {get_incident_display_name(inc.type)}")
            t_lbl.setFont(QFont("Arial", 12, QFont.Bold))
            t_lbl.setStyleSheet("color: #ffffff; border: none;")
            c_lbl = QLabel(inc.incident_category or "General")
            c_lbl.setFont(QFont("Arial", 10))
            c_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
            w0_lay.addWidget(t_lbl)
            w0_lay.addWidget(c_lbl)
            self.incidents_table.setCellWidget(row_idx, 0, w0)

            # Col 1: Location
            l_item = QTableWidgetItem(inc.location or "—")
            l_item.setFont(QFont("Arial", 11))
            self.incidents_table.setItem(row_idx, 1, l_item)

            # Col 2: Priority Badge
            w2 = QWidget()
            w2_lay = QHBoxLayout(w2)
            w2_lay.setContentsMargins(8, 0, 8, 0)
            w2_lay.setAlignment(Qt.AlignCenter)
            p_badge = QLabel((inc.priority or "P3").upper())
            p_badge.setStyleSheet(styles.priority_badge_style(inc.priority))
            w2_lay.addWidget(p_badge)
            self.incidents_table.setCellWidget(row_idx, 2, w2)

            # Col 3: Status Badge
            w3 = QWidget()
            w3_lay = QHBoxLayout(w3)
            w3_lay.setContentsMargins(8, 0, 8, 0)
            w3_lay.setAlignment(Qt.AlignCenter)
            s_badge = QLabel((inc.status or "pending").title())
            s_badge.setStyleSheet(styles.status_badge_style(inc.status))
            w3_lay.addWidget(s_badge)
            self.incidents_table.setCellWidget(row_idx, 3, w3)

            # Col 4: Reported
            rep_time = inc.created_at.strftime('%H:%M') if isinstance(inc.created_at, datetime) else str(inc.created_at)[:5]
            r_item = QTableWidgetItem(rep_time)
            r_item.setTextAlignment(Qt.AlignCenter)
            r_item.setFont(QFont("Arial", 11))
            self.incidents_table.setItem(row_idx, 4, r_item)

            # Col 5: Actions
            w5 = QWidget()
            w5_lay = QHBoxLayout(w5)
            w5_lay.setContentsMargins(6, 6, 6, 6)
            w5_lay.setSpacing(8)

            det_btn = QPushButton("Details")
            det_btn.setCursor(Qt.PointingHandCursor)
            det_btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {styles.COLOR_FOCUS};
                    font-size: 12px;
                    font-weight: 600;
                    border: none;
                }}
                QPushButton:hover {{
                    text-decoration: underline;
                }}
            """)
            det_btn.clicked.connect(lambda _, i_id=inc.id: self.open_details(i_id))
            w5_lay.addWidget(det_btn)

            if (inc.status or "").lower() == "pending":
                sep_lbl = QLabel("·")
                sep_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 14px;")
                w5_lay.addWidget(sep_lbl)

                asg_btn = QPushButton("Assign")
                asg_btn.setCursor(Qt.PointingHandCursor)
                asg_btn.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent;
                        color: #ffffff;
                        font-size: 12px;
                        font-weight: 600;
                        border: none;
                    }}
                    QPushButton:hover {{
                        color: {styles.COLOR_FOCUS};
                    }}
                """)
                asg_btn.clicked.connect(lambda _, i_id=inc.id: self.open_manual_assign(i_id))
                w5_lay.addWidget(asg_btn)

            self.incidents_table.setCellWidget(row_idx, 5, w5)

        # Footer timestamp
        now_str = datetime.now().strftime("%d %b %Y, %H:%M")
        self.footer_time.setText(f"Sample data · {now_str}")
