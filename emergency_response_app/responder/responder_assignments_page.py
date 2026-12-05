# responder/responder_assignments_page.py
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name
from dialogs import ConfirmationDialog


class ResponderAssignmentsPage(QWidget):
    """
    Figma-accurate My Assignments screen (Screenshot 16).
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

        title = QLabel("My Assignments")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel(f"Cases linked to {self.user.name} · {self.user.id}")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        self.top_avail_badge = QLabel("Busy")
        self.top_avail_badge.setStyleSheet(styles.availability_badge_style("busy"))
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
        c_lay.setSpacing(14)

        # ── 3 Stat Cards Row ─────────────────────────────────────────────────
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)

        self.card_linked = self._create_stat_card("Linked cases", "0")
        self.card_active = self._create_stat_card("Active incidents", "0")
        self.card_completed = self._create_stat_card("Completed", "0")

        stats_row.addWidget(self.card_linked)
        stats_row.addWidget(self.card_active)
        stats_row.addWidget(self.card_completed)
        c_lay.addLayout(stats_row)

        # Active cases section title
        act_title = QLabel("Active cases")
        act_title.setFont(QFont("Arial", 14, QFont.Bold))
        act_title.setStyleSheet("color: #ffffff; margin-top: 4px;")
        c_lay.addWidget(act_title)

        # Active cases container
        self.cases_container = QWidget()
        self.cc_lay = QVBoxLayout(self.cases_container)
        self.cc_lay.setContentsMargins(0, 0, 0, 0)
        self.cc_lay.setSpacing(14)
        c_lay.addWidget(self.cases_container)

        # Callout Box
        callout = QFrame()
        callout.setStyleSheet(styles.CALLOUT_STYLE)
        co_lay = QVBoxLayout(callout)
        co_lay.setContentsMargins(14, 12, 14, 12)
        co_lay.setSpacing(4)

        co_title = QLabel("ⓘ  Mark Solved requires confirmation")
        co_title.setFont(QFont("Arial", 11, QFont.Bold))
        co_title.setStyleSheet("color: #d4b4e6;")
        co_lay.addWidget(co_title)

        co_body = QLabel(
            "The case moves to Solved and your active count decreases from 1 to 0. "
            "With no active incidents remaining, your availability returns to Available."
        )
        co_body.setFont(QFont("Arial", 11))
        co_body.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; line-height: 1.4;")
        co_body.setWordWrap(True)
        co_lay.addWidget(co_body)
        c_lay.addWidget(callout)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, 1)

        # ── Footer ───────────────────────────────────────────────────────────
        foot_row = QHBoxLayout()
        self.foot_time = QLabel("Sample data · 11 Oct 2026, 13:45")
        self.foot_time.setFont(QFont("Arial", 10))
        self.foot_time.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(self.foot_time)
        foot_row.addStretch(1)

        sqlite_lbl = QLabel("Local SQLite workspace")
        sqlite_lbl.setFont(QFont("Arial", 10))
        sqlite_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(sqlite_lbl)
        root_layout.addLayout(foot_row)

    def _create_stat_card(self, title: str, value: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet(styles.CARD_STYLE)
        card.setFixedHeight(88)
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

    def load_data(self):
        db_user = self.db.get_user_by_id(self.user.id)
        if db_user:
            self.user = db_user

        all_incidents = self.db.get_all_incidents()
        my_incidents = [i for i in all_incidents if i.responder_id == self.user.id]
        active = [i for i in my_incidents if (i.status or "").lower() in ("assigned", "ongoing")]
        solved = [i for i in my_incidents if (i.status or "").lower() == "solved"]

        is_avail = len(active) == 0
        status_str = "Available" if is_avail else "Busy"
        self.top_avail_badge.setText(status_str)
        self.top_avail_badge.setStyleSheet(styles.availability_badge_style(status_str))

        self.card_linked._v_lbl.setText(str(len(my_incidents)))
        self.card_active._v_lbl.setText(str(len(active)))
        self.card_completed._v_lbl.setText(str(len(solved)))

        # Clear existing dynamic cases
        while self.cc_lay.count():
            item = self.cc_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not active:
            empty_card = QFrame()
            empty_card.setStyleSheet(styles.CARD_STYLE)
            e_lay = QVBoxLayout(empty_card)
            e_lay.setContentsMargins(20, 20, 20, 20)
            el = QLabel("No active cases currently linked. All tasks completed.")
            el.setFont(QFont("Arial", 12))
            el.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            e_lay.addWidget(el)
            self.cc_lay.addWidget(empty_card)
        else:
            for inc in active:
                # 1. Active Case Card (Screenshot 16)
                card = QFrame()
                card.setStyleSheet(styles.CARD_STYLE)
                lay = QVBoxLayout(card)
                lay.setContentsMargins(18, 16, 18, 16)
                lay.setSpacing(6)

                top_r = QHBoxLayout()
                h_lbl = QLabel(f"{inc.id} · {get_incident_display_name(inc.type)}")
                h_lbl.setFont(QFont("Arial", 14, QFont.Bold))
                h_lbl.setStyleSheet("color: #ffffff;")
                top_r.addWidget(h_lbl)
                top_r.addStretch(1)

                p_lbl = QLabel((inc.priority or "P1").upper())
                p_lbl.setStyleSheet(styles.priority_badge_style(inc.priority))
                top_r.addWidget(p_lbl)

                s_lbl = QLabel((inc.status or "ongoing").title())
                s_lbl.setStyleSheet(styles.status_badge_style(inc.status))
                top_r.addWidget(s_lbl)
                lay.addLayout(top_r)

                loc_lbl = QLabel(inc.location or "7 Park Street, Northbridge")
                loc_lbl.setFont(QFont("Arial", 12))
                loc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
                lay.addWidget(loc_lbl)

                cat_txt = inc.incident_category or "Medical"
                t_str = inc.created_at.strftime('%d %b, %H:%M') if isinstance(inc.created_at, datetime) else "11 Oct, 11:10"
                rep = inc.reporter_name or "Alice Morgan"
                det_lbl = QLabel(f"{cat_txt} · Reported {t_str} · {rep}")
                det_lbl.setFont(QFont("Arial", 11))
                det_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
                lay.addWidget(det_lbl)

                resp_lbl = QLabel(f"Responder: {self.user.name}")
                resp_lbl.setFont(QFont("Arial", 11))
                resp_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
                lay.addWidget(resp_lbl)

                lay.addSpacing(4)
                solve_btn = QPushButton("Mark Solved")
                solve_btn.setFixedHeight(34)
                solve_btn.setFixedWidth(120)
                solve_btn.setCursor(Qt.PointingHandCursor)
                solve_btn.setStyleSheet(styles.BUTTON_SECONDARY)
                solve_btn.clicked.connect(lambda _, i_id=inc.id: self._confirm_mark_solved(i_id))
                lay.addWidget(solve_btn)
                self.cc_lay.addWidget(card)

                # 2. Submitted Report Details Card
                rep_card = QFrame()
                rep_card.setStyleSheet(styles.CARD_STYLE)
                rc_lay = QVBoxLayout(rep_card)
                rc_lay.setContentsMargins(18, 16, 18, 16)
                rc_lay.setSpacing(6)

                rc_title = QLabel(f"{inc.id} · Submitted report")
                rc_title.setFont(QFont("Arial", 13, QFont.Bold))
                rc_title.setStyleSheet("color: #ffffff;")
                rc_lay.addWidget(rc_title)

                rc_lay.addWidget(self._make_field("Description:", inc.description or "Sudden difficulty speaking and weakness on one side."))
                rc_lay.addWidget(self._make_field("Symptom duration:", "About 10 minutes at time of report"))
                rc_lay.addWidget(self._make_field("People affected:", "1"))
                rc_lay.addWidget(self._make_field("Reporter:", f"{rep} · alice@example.com · +1 202 555 0105 (sample)"))
                self.cc_lay.addWidget(rep_card)

        now_str = datetime.now().strftime("%d %b %Y, %H:%M")
        self.foot_time.setText(f"Sample data · {now_str}")

    def _make_field(self, key: str, val: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        kl = QLabel(key)
        kl.setFixedWidth(130)
        kl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 11px;")
        vl = QLabel(val)
        vl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN}; font-size: 11px; font-weight: 500;")
        vl.setWordWrap(True)
        lay.addWidget(kl)
        lay.addWidget(vl, 1)
        return w

    def _confirm_mark_solved(self, incident_id: str):
        dlg = ConfirmationDialog(
            title="Solve confirmation",
            heading=f"Mark {incident_id} as Solved?",
            body="Confirm that the response is complete. Active incidents will decrease from 1 to 0, restoring Available.",
            confirm_label="Mark Solved",
            cancel_label="Cancel",
            confirm_primary=True,
            badge_flow=("ongoing", "solved"),
            parent=self
        )
        if dlg.exec_() == ConfirmationDialog.Accepted:
            self.db.update_incident_status(incident_id, "solved")
            remaining = max(0, self.user.active_incidents - 1)
            self.db.update_user_active_incidents(self.user.id, remaining)
            if remaining == 0:
                self.db.update_user_status(self.user.id, "available")
            self.load_data()
