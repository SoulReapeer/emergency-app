# dispatcher/dispatcher_responders.py
"""
Dispatcher Responders View.
Displays live availability, specialties, and active workloads of responders
belonging exclusively to the Dispatcher's department.
"""
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QGridLayout,
    QLineEdit, QComboBox
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

import styles


class DispatcherResponders(QWidget):
    """
    Roster of responders assigned to the Dispatcher's department.
    """

    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.all_responders = []
        self.filtered_responders = []

        self.init_ui()
        self.load_responders()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_responders)
        self.timer.start(5000)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        top_h = QHBoxLayout()
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel(f"{self.user.department} Responders Roster")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel("Monitor unit availability, field workloads, and deploy personnel to active incidents")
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

        # ── Filters Row ──────────────────────────────────────────────────────
        filters_row = QHBoxLayout()
        filters_row.setSpacing(14)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search responders by name, ID, specialty, phone...")
        self.search_input.setFixedHeight(36)
        self.search_input.setStyleSheet(styles.INPUT_STYLE)
        self.search_input.textChanged.connect(self.apply_filters)
        filters_row.addWidget(self.search_input, 3)

        self.avail_filter = QComboBox()
        self.avail_filter.addItems(["All Units", "Available Units Only", "Busy / Assigned Units"])
        self.avail_filter.setFixedHeight(36)
        self.avail_filter.setStyleSheet(styles.COMBO_STYLE)
        self.avail_filter.currentTextChanged.connect(self.apply_filters)
        filters_row.addWidget(self.avail_filter, 1)

        root_layout.addLayout(filters_row)

        # Summary line
        self.summary_bar = QLabel("0 responders in department")
        self.summary_bar.setFont(QFont("Arial", 11))
        self.summary_bar.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        root_layout.addWidget(self.summary_bar)

        # ── Scroll Area with Grid ────────────────────────────────────────────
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

        # Empty state container
        self.empty_box = QFrame()
        self.empty_box.setStyleSheet(styles.CARD_STYLE)
        eb_lay = QVBoxLayout(self.empty_box)
        eb_lay.setContentsMargins(24, 28, 24, 28)
        eb_lay.setSpacing(8)
        eb_lay.setAlignment(Qt.AlignCenter)

        eb_title = QLabel("No Matching Responders Found")
        eb_title.setFont(QFont("Arial", 16, QFont.Bold))
        eb_title.setStyleSheet("color: #ffffff;")
        eb_lay.addWidget(eb_title)

        eb_sub = QLabel(f"No responders in {self.user.department} match your search criteria.")
        eb_sub.setFont(QFont("Arial", 12))
        eb_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        eb_lay.addWidget(eb_sub)

        self.empty_box.setVisible(False)
        root_layout.addWidget(self.empty_box)

    def load_responders(self):
        dept = self.user.department
        if not dept:
            return

        self.all_responders = self.db.get_responders_by_department(dept)
        avail_cnt = len([r for r in self.all_responders if (r.status or "available").lower() in ("available", "active")])
        self.summary_bar.setText(f"{len(self.all_responders)} total responders in {dept} · {avail_cnt} currently available for dispatch")
        self.apply_filters()

    def apply_filters(self):
        query = self.search_input.text().strip().lower()
        avail_sel = self.avail_filter.currentText()

        filtered = []
        for r in self.all_responders:
            is_avail = (r.status or "available").lower() in ("available", "active")

            if avail_sel == "Available Units Only" and not is_avail:
                continue
            if avail_sel == "Busy / Assigned Units" and is_avail:
                continue

            if query:
                name_m = query in (r.name or "").lower()
                id_m = query in r.id.lower()
                spec_m = query in (r.responder_category or "").lower()
                email_m = query in (r.email or "").lower()
                phone_m = query in (r.phone or "").lower()
                if not (name_m or id_m or spec_m or email_m or phone_m):
                    continue

            filtered.append(r)

        self.filtered_responders = filtered
        self._populate_grid()

    def _populate_grid(self):
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not self.filtered_responders:
            self.empty_box.setVisible(True)
            self.cards_container.setVisible(False)
            return

        self.empty_box.setVisible(False)
        self.cards_container.setVisible(True)

        all_dept_incidents = self.db.get_incidents_by_department(self.user.department)

        cols = 2
        for idx, resp in enumerate(self.filtered_responders):
            row = idx // cols
            col = idx % cols
            card = self._create_responder_card(resp, all_dept_incidents)
            self.grid_layout.addWidget(card, row, col)

    def _create_responder_card(self, resp, incidents):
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

        # Top row: Name bold + Availability badge
        top_r = QHBoxLayout()
        name_lbl = QLabel(resp.name)
        name_lbl.setFont(QFont("Arial", 13, QFont.Bold))
        name_lbl.setStyleSheet("color: #ffffff; border: none;")
        top_r.addWidget(name_lbl)
        top_r.addStretch(1)

        is_avail = (resp.status or "available").lower() in ("available", "active")
        badge_txt = "Available" if is_avail else "Busy"
        status_badge = QLabel(badge_txt)
        status_badge.setStyleSheet(styles.availability_badge_style(badge_txt))
        top_r.addWidget(status_badge)
        lay.addLayout(top_r)

        # Subtitle: ID · Specialty · Department
        spec = resp.responder_category or "General"
        sub_info = f"{resp.id} · {spec} · {self.user.department} Department"
        sub_lbl = QLabel(sub_info)
        sub_lbl.setFont(QFont("Arial", 11))
        sub_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        lay.addWidget(sub_lbl)

        # Contact info & active assignments count
        resp_active_inc = [i for i in incidents if i.responder_id == resp.id and (i.status or "").lower() in ("assigned", "ongoing")]
        contact_txt = f"📞 {resp.phone or 'No phone'} · ✉ {resp.email} · {len(resp_active_inc)} active tasks"
        contact_lbl = QLabel(contact_txt)
        contact_lbl.setFont(QFont("Arial", 11))
        contact_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        lay.addWidget(contact_lbl)

        # Assigned cases tags if any
        if resp_active_inc:
            lay.addSpacing(4)
            cases_row = QHBoxLayout()
            cases_row.setSpacing(6)
            tag_title = QLabel("Active Cases:")
            tag_title.setFont(QFont("Arial", 10, QFont.DemiBold))
            tag_title.setStyleSheet("color: #c084fc; border: none;")
            cases_row.addWidget(tag_title)

            for c in resp_active_inc[:3]:
                c_pill = QLabel(f" {c.id} ({c.priority[:1].upper()}) ")
                c_pill.setFont(QFont("Arial", 9))
                c_pill.setStyleSheet("""
                    QLabel {
                        background-color: #2b1d3d;
                        color: #e9d5ff;
                        border: 1px solid #581c87;
                        border-radius: 3px;
                        padding: 1px 4px;
                    }
                """)
                cases_row.addWidget(c_pill)

            if len(resp_active_inc) > 3:
                more_lbl = QLabel(f"+{len(resp_active_inc) - 3} more")
                more_lbl.setFont(QFont("Arial", 9))
                more_lbl.setStyleSheet("color: #a855f7; border: none;")
                cases_row.addWidget(more_lbl)

            cases_row.addStretch(1)
            lay.addLayout(cases_row)

        return card
