# admin/user_dossier.py
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QTableWidget, QTableWidgetItem,
    QHeaderView, QGridLayout
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime
import json

import styles
from incident_data import get_incident_display_name


class UserDossier(QWidget):
    """
    Figma-accurate User Dossier screen (Screenshot 5).
    """

    open_case = pyqtSignal(str)  # carries incident_id
    back_to_users = pyqtSignal()

    def __init__(self, user, db, parent=None):
        super().__init__(parent)
        self.subject = user
        self.db = db
        self.init_ui()

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        header_row = QHBoxLayout()
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel("User Dossier")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel(f"User Management / {self.subject.name}")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        back_btn = QPushButton("Back to users")
        back_btn.setFixedHeight(36)
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        back_btn.clicked.connect(self._on_back_clicked)
        header_row.addWidget(back_btn)
        root_layout.addLayout(header_row)

        # Scroll Area for Dossier Contents
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 4, 0, 4)
        c_lay.setSpacing(14)

        # ── Hero User Card Row (Avatar + Details + Status) ───────────────────
        hero_row = QHBoxLayout()
        hero_row.setSpacing(16)

        # Avatar circle
        initials = "".join([part[0].upper() for part in self.subject.name.split() if part])[:2] or "U"
        avatar_lbl = QLabel(initials)
        avatar_lbl.setFixedSize(54, 54)
        avatar_lbl.setFont(QFont("Arial", 16, QFont.Bold))
        avatar_lbl.setAlignment(Qt.AlignCenter)
        avatar_lbl.setStyleSheet(f"""
            QLabel {{
                background-color: #3b0764;
                color: #ffffff;
                border: 2px solid {styles.COLOR_FOCUS};
                border-radius: 27px;
            }}
        """)
        hero_row.addWidget(avatar_lbl)

        info_lay = QVBoxLayout()
        info_lay.setSpacing(3)
        name_lbl = QLabel(self.subject.name)
        name_lbl.setFont(QFont("Arial", 18, QFont.Bold))
        name_lbl.setStyleSheet("color: #ffffff;")
        info_lay.addWidget(name_lbl)

        uname = getattr(self.subject, "username", "") or self.subject.id
        spec = self.subject.responder_category or ("Operations" if self.subject.role == "admin" else "Citizen")
        sub_desc = f"{self.subject.id} · @{uname} · {self.subject.role.title()} / {spec}"
        sub_desc_lbl = QLabel(sub_desc)
        sub_desc_lbl.setFont(QFont("Arial", 12))
        sub_desc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        info_lay.addWidget(sub_desc_lbl)
        hero_row.addLayout(info_lay, 1)

        is_avail = (self.subject.status or "available").lower() in ("available", "active")
        badge_txt = "Available" if is_avail else "Busy"
        status_badge = QLabel(badge_txt)
        status_badge.setStyleSheet(styles.availability_badge_style(badge_txt))
        hero_row.addWidget(status_badge)
        c_lay.addLayout(hero_row)

        # ── Linked Incidents & Data Retrieval ────────────────────────────────
        all_incidents = self.db.get_all_incidents()
        user_incidents = [
            i for i in all_incidents
            if i.responder_id == self.subject.id or i.reporter_id == self.subject.id
        ]
        active_incidents = [
            i for i in user_incidents
            if (i.status or "").lower() in ("assigned", "ongoing")
        ]
        solved_incidents = [
            i for i in user_incidents
            if (i.status or "").lower() == "solved"
        ]

        # ── Callout Box (Overdue or Status Overview) ─────────────────────────
        if active_incidents:
            first_act = active_incidents[0]
            callout = QFrame()
            callout.setStyleSheet(styles.CALLOUT_STYLE)
            co_lay = QVBoxLayout(callout)
            co_lay.setContentsMargins(14, 12, 14, 12)
            co_lay.setSpacing(4)
            co_title = QLabel(f"ⓘ  Active / ongoing incident · {first_act.id}")
            co_title.setFont(QFont("Arial", 11, QFont.Bold))
            co_title.setStyleSheet("color: #fdba74;")
            co_body = QLabel(f"Response currently in progress for {get_incident_display_name(first_act.type)}. Case status: {(first_act.status or 'Ongoing').title()}.")
            co_body.setFont(QFont("Arial", 11))
            co_body.setStyleSheet("color: #fed7aa;")
            co_lay.addWidget(co_title)
            co_lay.addWidget(co_body)
            c_lay.addWidget(callout)

        # ── Contact and Account Cards (2 Columns) ────────────────────────────
        cards_row = QHBoxLayout()
        cards_row.setSpacing(14)

        # Contact Card
        contact_card = QFrame()
        contact_card.setStyleSheet(styles.CARD_STYLE)
        cc_lay = QVBoxLayout(contact_card)
        cc_lay.setContentsMargins(16, 14, 16, 14)
        cc_lay.setSpacing(8)
        cc_title = QLabel("Contact")
        cc_title.setFont(QFont("Arial", 13, QFont.Bold))
        cc_title.setStyleSheet("color: #ffffff;")
        cc_lay.addWidget(cc_title)

        cc_lay.addWidget(self._make_field("Email:", self.subject.email or "—"))
        cc_lay.addWidget(self._make_field("Phone (sample):", self.subject.phone or "+1 202 555 0101"))
        cc_lay.addWidget(self._make_field("City / Country:", "Northbridge / United States"))
        cc_lay.addStretch(1)
        cards_row.addWidget(contact_card, 1)

        # Account Card
        account_card = QFrame()
        account_card.setStyleSheet(styles.CARD_STYLE)
        ac_lay = QVBoxLayout(account_card)
        ac_lay.setContentsMargins(16, 14, 16, 14)
        ac_lay.setSpacing(8)
        ac_title = QLabel("Account")
        ac_title.setFont(QFont("Arial", 13, QFont.Bold))
        ac_title.setStyleSheet("color: #ffffff;")
        ac_lay.addWidget(ac_title)

        c_str = self.subject.created_at.strftime('%d %b %Y · %H:%M') if isinstance(self.subject.created_at, datetime) else str(self.subject.created_at or "02 Jan 2026 · 09:00")
        ac_lay.addWidget(self._make_field("Registered:", c_str))
        pos = "Paramedic" if self.subject.responder_category == "Medical" else (self.subject.role.title())
        ac_lay.addWidget(self._make_field("Work position:", pos))
        dob = getattr(self.subject, "date_of_birth", "") or "12 Jun 1991"
        ac_lay.addWidget(self._make_field("Date of birth:", dob))
        gen = getattr(self.subject, "gender", "") or "Male"
        ac_lay.addWidget(self._make_field("Gender:", gen))
        ac_lay.addStretch(1)
        cards_row.addWidget(account_card, 1)

        c_lay.addLayout(cards_row)

        # ── 4 Stat Cards Row ─────────────────────────────────────────────────
        stat_row = QHBoxLayout()
        stat_row.setSpacing(12)

        total_handled = len(solved_incidents) + len(active_incidents)
        pct = int((len(solved_incidents) / total_handled * 100)) if total_handled > 0 else 0
        stat_row.addWidget(self._make_stat_card("Success rate", f"{pct}%", f"{len(solved_incidents)} solved / {max(1, total_handled)} handled"))
        stat_row.addWidget(self._make_stat_card("Completed cases", str(len(solved_incidents)), "Current sample period"))
        stat_row.addWidget(self._make_stat_card("Accuracy", "—", "No finalized cases" if not solved_incidents else "Verified record"))
        act_sub = f"{active_incidents[0].id} · Ongoing" if active_incidents else "No active cases"
        stat_row.addWidget(self._make_stat_card("Active incidents", str(len(active_incidents)), act_sub))
        c_lay.addLayout(stat_row)

        # ── Incident Activity Table ──────────────────────────────────────────
        act_title = QLabel("Incident activity")
        act_title.setFont(QFont("Arial", 14, QFont.Bold))
        act_title.setStyleSheet("color: #ffffff; margin-top: 8px;")
        c_lay.addWidget(act_title)

        table = QTableWidget()
        table.setColumnCount(5)
        table.setHorizontalHeaderLabels(["Incident", "Priority", "Status", "Started", "Case access"])
        table.setStyleSheet(styles.TABLE_STYLE)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        table.verticalHeader().setVisible(False)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setFixedHeight(140 if len(user_incidents) <= 2 else 220)

        table.setRowCount(len(user_incidents))
        for r_idx, inc in enumerate(user_incidents):
            table.setRowHeight(r_idx, 48)

            i_item = QTableWidgetItem(f"{inc.id} · {get_incident_display_name(inc.type)}")
            i_item.setFont(QFont("Arial", 11, QFont.Bold))
            table.setItem(r_idx, 0, i_item)

            w1 = QWidget()
            w1_lay = QHBoxLayout(w1)
            w1_lay.setContentsMargins(6, 0, 6, 0)
            p_badge = QLabel((inc.priority or "P3").upper())
            p_badge.setStyleSheet(styles.priority_badge_style(inc.priority))
            w1_lay.addWidget(p_badge)
            table.setCellWidget(r_idx, 1, w1)

            w2 = QWidget()
            w2_lay = QHBoxLayout(w2)
            w2_lay.setContentsMargins(6, 0, 6, 0)
            s_badge = QLabel((inc.status or "pending").title())
            s_badge.setStyleSheet(styles.status_badge_style(inc.status))
            w2_lay.addWidget(s_badge)
            table.setCellWidget(r_idx, 2, w2)

            st_time = inc.created_at.strftime('%d %b %Y · %H:%M') if isinstance(inc.created_at, datetime) else str(inc.created_at)
            t_item = QTableWidgetItem(st_time)
            t_item.setFont(QFont("Arial", 11))
            table.setItem(r_idx, 3, t_item)

            open_btn = QPushButton("Open case file")
            open_btn.setFixedHeight(30)
            open_btn.setCursor(Qt.PointingHandCursor)
            open_btn.setStyleSheet(styles.BUTTON_SECONDARY)
            open_btn.clicked.connect(lambda _, i_id=inc.id: self.open_case.emit(i_id))
            table.setCellWidget(r_idx, 4, open_btn)

        c_lay.addWidget(table)

        # ── Account & Incident Audit Card ────────────────────────────────────
        audit_card = QFrame()
        audit_card.setStyleSheet(styles.CARD_STYLE)
        auc_lay = QVBoxLayout(audit_card)
        auc_lay.setContentsMargins(18, 16, 18, 16)
        auc_lay.setSpacing(10)

        auc_title = QLabel("Account & incident audit")
        auc_title.setFont(QFont("Arial", 13, QFont.Bold))
        auc_title.setStyleSheet("color: #ffffff;")
        auc_lay.addWidget(auc_title)

        if active_incidents:
            auc_lay.addWidget(self._make_audit_entry(
                f"{active_incidents[0].id} · Response started · 11 Oct 2026, 11:10",
                f"Accepted by {self.subject.name}. Status Ongoing; availability Busy."
            ))

        auc_lay.addWidget(self._make_audit_entry(
            "Profile updated · 10 Oct 2026, 16:20",
            "Contact details updated."
        ))

        reg_time = self.subject.created_at.strftime('%d %b %Y, %H:%M') if isinstance(self.subject.created_at, datetime) else "02 Jan 2026, 09:00"
        auc_lay.addWidget(self._make_audit_entry(
            f"Account created · {reg_time}",
            f"{self.subject.role.title()} account registered with {spec} specialization."
        ))

        c_lay.addWidget(audit_card)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, 1)

        # ── Footer ───────────────────────────────────────────────────────────
        foot_row = QHBoxLayout()
        foot_time = QLabel("Sample data · Local SQLite workspace")
        foot_time.setFont(QFont("Arial", 10))
        foot_time.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(foot_time)
        foot_row.addStretch(1)

        sqlite_lbl = QLabel("Local SQLite workspace")
        sqlite_lbl.setFont(QFont("Arial", 10))
        sqlite_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(sqlite_lbl)
        root_layout.addLayout(foot_row)

    def _make_field(self, label: str, value: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        kl = QLabel(label)
        kl.setFixedWidth(110)
        kl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 11px;")
        vl = QLabel(value)
        vl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN}; font-size: 12px; font-weight: 500;")
        lay.addWidget(kl)
        lay.addWidget(vl, 1)
        return w

    def _make_stat_card(self, title: str, value: str, sub: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet(styles.CARD_STYLE)
        card.setFixedHeight(94)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(2)

        t_lbl = QLabel(title)
        t_lbl.setFont(QFont("Arial", 11))
        t_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        lay.addWidget(t_lbl)

        v_lbl = QLabel(value)
        v_lbl.setFont(QFont("Arial", 22, QFont.Bold))
        v_lbl.setStyleSheet("color: #ffffff; border: none;")
        lay.addWidget(v_lbl)

        s_lbl = QLabel(sub)
        s_lbl.setFont(QFont("Arial", 10))
        s_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        lay.addWidget(s_lbl)
        return card

    def _make_audit_entry(self, heading: str, detail: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(10)

        bullet = QLabel("●")
        bullet.setFont(QFont("Arial", 10))
        bullet.setStyleSheet(f"color: {styles.COLOR_FOCUS}; padding-top: 2px;")
        bullet.setAlignment(Qt.AlignTop)
        lay.addWidget(bullet)

        text_lay = QVBoxLayout()
        text_lay.setSpacing(2)

        h_lbl = QLabel(heading)
        h_lbl.setFont(QFont("Arial", 12, QFont.Bold))
        h_lbl.setStyleSheet("color: #ffffff;")
        text_lay.addWidget(h_lbl)

        d_lbl = QLabel(detail)
        d_lbl.setFont(QFont("Arial", 11))
        d_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        text_lay.addWidget(d_lbl)

        lay.addLayout(text_lay, 1)
        return w

    def _on_back_clicked(self):
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("users")
        else:
            self.back_to_users.emit()
