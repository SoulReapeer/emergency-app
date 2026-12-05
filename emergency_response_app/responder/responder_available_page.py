# responder/responder_available_page.py
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name
from dialogs import FeedbackAlert


class ResponderAvailablePage(QWidget):
    """
    Figma-accurate Available Incidents queue screen (Screenshot 15).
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

        title = QLabel("Available Incidents")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        spec = self.user.responder_category or "Medical"
        sub = QLabel(f"{spec} specialty queue · automatic category filtering")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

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
        self.c_lay = QVBoxLayout(container)
        self.c_lay.setContentsMargins(0, 4, 0, 4)
        self.c_lay.setSpacing(14)

        self.info_sub = QLabel(f"Your registered specialization is {spec}. General responders see all categories.")
        self.info_sub.setFont(QFont("Arial", 11))
        self.info_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        self.c_lay.addWidget(self.info_sub)

        # Container for incident cards
        self.incidents_container = QWidget()
        self.ic_lay = QVBoxLayout(self.incidents_container)
        self.ic_lay.setContentsMargins(0, 0, 0, 0)
        self.ic_lay.setSpacing(14)
        self.c_lay.addWidget(self.incidents_container)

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

    def load_data(self):
        db_user = self.db.get_user_by_id(self.user.id)
        if db_user:
            self.user = db_user

        all_incidents = self.db.get_all_incidents()
        my_active = [i for i in all_incidents if i.responder_id == self.user.id and (i.status or "").lower() in ("assigned", "ongoing")]

        is_avail = len(my_active) == 0
        status_str = "Available" if is_avail else "Busy"
        self.top_avail_badge.setText(status_str)
        self.top_avail_badge.setStyleSheet(styles.availability_badge_style(status_str))

        spec = self.user.responder_category or "Medical"
        user_cat = (self.user.responder_category or "").lower().strip()
        pending = [
            i for i in all_incidents
            if (i.status or "").lower() == "pending" and
            (not user_cat or (i.incident_category or "").lower().strip() == user_cat)
        ]

        self.info_sub.setText(f"{len(pending)} available incident{'s' if len(pending) != 1 else ''} · Your registered specialization is {spec}. General responders see all categories.")

        # Clear existing dynamic cards
        while self.ic_lay.count():
            item = self.ic_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not pending:
            empty_card = QFrame()
            empty_card.setStyleSheet(styles.CARD_STYLE)
            e_lay = QVBoxLayout(empty_card)
            e_lay.setContentsMargins(20, 20, 20, 20)
            el = QLabel("No pending incidents available in your category queue.")
            el.setFont(QFont("Arial", 12))
            el.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            e_lay.addWidget(el)
            self.ic_lay.addWidget(empty_card)
        else:
            for inc in pending:
                # 1. Main Actionable Card (Screenshot 15)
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

                s_lbl = QLabel("Pending")
                s_lbl.setStyleSheet(styles.status_badge_style("pending"))
                top_r.addWidget(s_lbl)
                lay.addLayout(top_r)

                loc_lbl = QLabel(inc.location or "Northbridge")
                loc_lbl.setFont(QFont("Arial", 12))
                loc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
                lay.addWidget(loc_lbl)

                cat_txt = inc.incident_category or "Medical"
                t_str = inc.created_at.strftime('%d %b, %H:%M') if isinstance(inc.created_at, datetime) else "11 Oct, 13:42"
                rep = inc.reporter_name or "Alice Morgan"
                det_lbl = QLabel(f"{cat_txt} · Reported {t_str} · {rep}")
                det_lbl.setFont(QFont("Arial", 11))
                det_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
                lay.addWidget(det_lbl)

                resp_lbl = QLabel("Responder: Unassigned")
                resp_lbl.setFont(QFont("Arial", 11))
                resp_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
                lay.addWidget(resp_lbl)

                lay.addSpacing(4)
                accept_btn = QPushButton("Accept")
                accept_btn.setFixedHeight(34)
                accept_btn.setFixedWidth(110)
                accept_btn.setCursor(Qt.PointingHandCursor)
                accept_btn.setStyleSheet(styles.BUTTON_PRIMARY)
                accept_btn.clicked.connect(lambda _, i_id=inc.id: self._accept_incident(i_id))
                lay.addWidget(accept_btn)
                self.ic_lay.addWidget(card)

                # 2. Report Facts Card
                facts_card = QFrame()
                facts_card.setStyleSheet(styles.CARD_STYLE)
                fc_lay = QVBoxLayout(facts_card)
                fc_lay.setContentsMargins(18, 16, 18, 16)
                fc_lay.setSpacing(6)

                ft_title = QLabel(f"Report facts · {inc.id}")
                ft_title.setFont(QFont("Arial", 13, QFont.Bold))
                ft_title.setStyleSheet("color: #ffffff;")
                fc_lay.addWidget(ft_title)

                fc_lay.addWidget(self._make_fact("Location:", inc.location or "Northbridge"))
                fc_lay.addWidget(self._make_fact("Description:", inc.description or "Adult collapsed in reception; unresponsive."))

                sq = getattr(inc, "specific_questions", {}) or {}
                if isinstance(sq, dict) and sq:
                    q_str = " · ".join([f"{k.replace('_', ' ').capitalize()}: {v}" for k, v in sq.items()])
                else:
                    q_str = "Conscious: No · Breathing normally: No · Collapse: about 13:40"
                fc_lay.addWidget(self._make_fact("Questionnaire:", q_str))

                att = getattr(inc, "attachments", []) or []
                att_str = f"{', '.join(att)} · {len(att)} files (filenames only)" if att else "entrance.jpg, scene-note.txt · 2 files (filenames only)"
                fc_lay.addWidget(self._make_fact("Attachments:", att_str))
                self.ic_lay.addWidget(facts_card)

                # 3. Callout Box
                callout = QFrame()
                callout.setStyleSheet(styles.CALLOUT_STYLE)
                co_lay = QVBoxLayout(callout)
                co_lay.setContentsMargins(14, 12, 14, 12)
                co_lay.setSpacing(4)
                co_title = QLabel("ⓘ  Accepting this incident")
                co_title.setFont(QFont("Arial", 11, QFont.Bold))
                co_title.setStyleSheet("color: #d4b4e6;")
                co_lay.addWidget(co_title)

                act_cnt = len(my_active)
                co_body = QLabel(
                    f"Links the case to {self.user.name}, moves it to Ongoing, increases active incidents from {act_cnt} to {act_cnt + 1} "
                    "and keeps availability Busy. This is responder acceptance, not administrator dispatch."
                )
                co_body.setFont(QFont("Arial", 11))
                co_body.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; line-height: 1.4;")
                co_body.setWordWrap(True)
                co_lay.addWidget(co_body)
                self.ic_lay.addWidget(callout)

        now_str = datetime.now().strftime("%d %b %Y, %H:%M")
        self.foot_time.setText(f"Sample data · {now_str}")

    def _make_fact(self, key: str, val: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        kl = QLabel(key)
        kl.setFixedWidth(100)
        kl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 11px;")
        vl = QLabel(val)
        vl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN}; font-size: 11px; font-weight: 500;")
        vl.setWordWrap(True)
        lay.addWidget(kl)
        lay.addWidget(vl, 1)
        return w

    def _accept_incident(self, incident_id: str):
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
