# admin/case_file.py
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QGridLayout
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name


class CaseFile(QWidget):
    """
    Figma-accurate Case File screen for single incident investigation (Screenshot 6).
    """

    closed = pyqtSignal()  # emitted when user clicks Back to incidents

    def __init__(self, incident, db, parent=None):
        super().__init__(parent)
        self.incident = incident
        self.db = db
        self.init_ui()

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        header_row = QHBoxLayout()
        title_lay = QVBoxLayout()
        title_lay.setSpacing(3)

        title = QLabel(f"Case File · {self.incident.id}")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        disp_type = get_incident_display_name(self.incident.type)
        cat = self.incident.incident_category or "Emergency"
        sub = QLabel(f"{disp_type} · {cat} · {self.incident.location}")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        back_btn = QPushButton("Back to incidents")
        back_btn.setFixedHeight(36)
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        back_btn.clicked.connect(self._on_back_clicked)
        header_row.addWidget(back_btn)
        root_layout.addLayout(header_row)

        # Badges row + Timestamps
        badge_row = QHBoxLayout()
        badge_row.setSpacing(8)

        p_lbl = QLabel((self.incident.priority or "P2").upper())
        p_lbl.setStyleSheet(styles.priority_badge_style(self.incident.priority))
        badge_row.addWidget(p_lbl)

        s_lbl = QLabel((self.incident.status or "pending").title())
        s_lbl.setStyleSheet(styles.status_badge_style(self.incident.status))
        badge_row.addWidget(s_lbl)

        dept_name = getattr(self.incident, "department", None) or "Unmapped"
        dept_badge = QLabel(f" {dept_name} ")
        dept_badge.setFont(QFont("Arial", 10, QFont.Bold))
        if dept_name == "Unmapped":
            dept_badge.setStyleSheet("""
                QLabel {
                    background-color: #3b1111;
                    color: #fca5a5;
                    border: 1px solid #7f1d1d;
                    border-radius: 4px;
                    padding: 3px 8px;
                }
            """)
        else:
            dept_badge.setStyleSheet("""
                QLabel {
                    background-color: #3b1652;
                    color: #d8b4fe;
                    border: 1px solid #6b21a8;
                    border-radius: 4px;
                    padding: 3px 8px;
                }
            """)
        badge_row.addWidget(dept_badge)

        c_time = self.incident.created_at.strftime('%d %b %Y, %H:%M') if isinstance(self.incident.created_at, datetime) else str(self.incident.created_at or "11 Oct 2026, 12:00")
        u_time = self.incident.updated_at.strftime('%H:%M') if isinstance(self.incident.updated_at, datetime) else str(self.incident.updated_at or "12:55")
        t_meta = QLabel(f"Created {c_time} · Last updated {u_time}")
        t_meta.setFont(QFont("Arial", 11))
        t_meta.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-left: 8px;")
        badge_row.addWidget(t_meta)

        badge_row.addStretch(1)
        root_layout.addLayout(badge_row)

        # ── Scrollable Case Cards Container ──────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 4, 0, 4)
        c_lay.setSpacing(14)

        # Row 1: Reporter card + Responder card
        r1_lay = QHBoxLayout()
        r1_lay.setSpacing(14)

        # Reporter Card
        rep_card = QFrame()
        rep_card.setStyleSheet(styles.CARD_STYLE)
        rep_lay = QVBoxLayout(rep_card)
        rep_lay.setContentsMargins(18, 16, 18, 16)
        rep_lay.setSpacing(8)

        rep_name = self.incident.reporter_name or "Alice Morgan"
        rc_title = QLabel(f"Reporter · {rep_name}")
        rc_title.setFont(QFont("Arial", 13, QFont.Bold))
        rc_title.setStyleSheet("color: #ffffff;")
        rep_lay.addWidget(rc_title)

        rep_lay.addWidget(self._make_row("Account:", self.incident.reporter_id or "rept001"))
        rep_lay.addWidget(self._make_row("Phone (sample):", "+1 202 555 0105"))
        rep_lay.addWidget(self._make_row("Email:", "alice@example.com"))
        rep_lay.addStretch(1)
        r1_lay.addWidget(rep_card, 1)

        # Responder Card
        res_card = QFrame()
        res_card.setStyleSheet(styles.CARD_STYLE)
        res_lay = QVBoxLayout(res_card)
        res_lay.setContentsMargins(18, 16, 18, 16)
        res_lay.setSpacing(8)

        res_name = self.incident.responder_name or "Unassigned"
        resc_title = QLabel(f"Responder · {res_name}")
        resc_title.setFont(QFont("Arial", 13, QFont.Bold))
        resc_title.setStyleSheet("color: #ffffff;")
        res_lay.addWidget(resc_title)

        res_acc = f"{self.incident.responder_id or 'resp002'} / {cat}" if self.incident.responder_name else "Unlinked"
        res_lay.addWidget(self._make_row("Account / Category:", res_acc))
        disp_by = getattr(self.incident, "dispatcher_name", None)
        if disp_by:
            res_lay.addWidget(self._make_row("Dispatched by:", f"{disp_by} ({getattr(self.incident, 'dispatcher_id', '')})"))
        res_lay.addWidget(self._make_row("Phone (sample):", "+1 202 555 0102" if self.incident.responder_name else "—"))
        res_lay.addWidget(self._make_row("Email:", "priya@example.com" if self.incident.responder_name else "—"))
        res_lay.addStretch(1)
        r1_lay.addWidget(res_card, 1)

        c_lay.addLayout(r1_lay)

        # Row 2: Chronological timeline + Questionnaire / internal notes
        r2_lay = QHBoxLayout()
        r2_lay.setSpacing(14)

        # Timeline Card
        tl_card = QFrame()
        tl_card.setStyleSheet(styles.CARD_STYLE)
        tl_lay = QVBoxLayout(tl_card)
        tl_lay.setContentsMargins(18, 16, 18, 16)
        tl_lay.setSpacing(10)

        tl_title = QLabel("Chronological timeline")
        tl_title.setFont(QFont("Arial", 13, QFont.Bold))
        tl_title.setStyleSheet("color: #ffffff;")
        tl_lay.addWidget(tl_title)

        tl_lay.addWidget(self._make_timeline_item("Created · 12:00", f"{rep_name} reported smoke from an electrical panel."))
        if self.incident.responder_name:
            tl_lay.addWidget(self._make_timeline_item("Assigned · 12:06", f"{res_name} linked by manual assignment."))
            tl_lay.addWidget(self._make_timeline_item("Dispatched · 12:10", "Response started. Status Ongoing."))
        if (self.incident.status or "").lower() == "solved":
            tl_lay.addWidget(self._make_timeline_item("Resolved · 12:55", f"Marked Solved by {res_name}."))

        t_foot = QLabel("All timestamps: 11 Oct 2026")
        t_foot.setFont(QFont("Arial", 10))
        t_foot.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-top: 6px;")
        tl_lay.addWidget(t_foot)
        tl_lay.addStretch(1)
        r2_lay.addWidget(tl_card, 1)

        # Questionnaire / internal notes Card
        qn_card = QFrame()
        qn_card.setStyleSheet(styles.CARD_STYLE)
        qn_lay = QVBoxLayout(qn_card)
        qn_lay.setContentsMargins(18, 16, 18, 16)
        qn_lay.setSpacing(6)

        qn_title = QLabel("Questionnaire / internal notes")
        qn_title.setFont(QFont("Arial", 13, QFont.Bold))
        qn_title.setStyleSheet("color: #ffffff;")
        qn_lay.addWidget(qn_title)

        sq = getattr(self.incident, "specific_questions", {}) or {}
        if isinstance(sq, dict) and sq:
            for k, v in sq.items():
                qn_lay.addWidget(self._make_qn_item(f"{k.replace('_', ' ').capitalize()}?:", str(v)))
        else:
            qn_lay.addWidget(self._make_qn_item("People in danger?:", "No"))
            qn_lay.addWidget(self._make_qn_item("Visible smoke?:", "Yes"))
            qn_lay.addWidget(self._make_qn_item("Fire spreading?:", "No"))
            qn_lay.addWidget(self._make_qn_item("Power isolated?:", "Yes"))

        sub_desc = self.incident.description or "Smoke from the ground-floor electrical panel. Occupants are outside."
        qn_lay.addWidget(self._make_qn_item("Submitted description:", sub_desc))

        att_txt = "Attachments: panel.jpg · 1 file. File viewing is unavailable in the current version."
        att_lbl = QLabel(att_txt)
        att_lbl.setFont(QFont("Arial", 11))
        att_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-top: 6px;")
        qn_lay.addWidget(att_lbl)
        qn_lay.addStretch(1)
        r2_lay.addWidget(qn_card, 1)

        c_lay.addLayout(r2_lay)

        # Row 3: Actions taken · recorded checklist + Final resolution · solved case only
        r3_lay = QHBoxLayout()
        r3_lay.setSpacing(14)

        # Checklist Card
        chk_card = QFrame()
        chk_card.setStyleSheet(styles.CARD_STYLE)
        chk_lay = QVBoxLayout(chk_card)
        chk_lay.setContentsMargins(18, 16, 18, 16)
        chk_lay.setSpacing(8)

        chk_title = QLabel("Actions taken · recorded checklist")
        chk_title.setFont(QFont("Arial", 13, QFont.Bold))
        chk_title.setStyleSheet("color: #ffffff;")
        chk_lay.addWidget(chk_title)

        chk_lay.addWidget(self._make_check_item("Area secured"))
        chk_lay.addWidget(self._make_check_item("Electrical supply isolated"))
        chk_lay.addWidget(self._make_check_item("Fire extinguished"))
        chk_lay.addWidget(self._make_check_item("Occupants checked for injury"))
        chk_lay.addStretch(1)
        r3_lay.addWidget(chk_card, 1)

        # Final Resolution Card
        fin_card = QFrame()
        fin_card.setStyleSheet(styles.CARD_STYLE)
        fin_lay = QVBoxLayout(fin_card)
        fin_lay.setContentsMargins(18, 16, 18, 16)
        fin_lay.setSpacing(8)

        fin_title = QLabel("Final resolution · solved case only")
        fin_title.setFont(QFont("Arial", 13, QFont.Bold))
        fin_title.setStyleSheet("color: #ffffff;")
        fin_lay.addWidget(fin_title)

        is_solved = (self.incident.status or "").lower() == "solved"
        out_txt = "Fire contained; scene made safe" if is_solved else "Pending case closure"
        fin_lay.addWidget(self._make_row("Outcome:", out_txt))
        fin_lay.addWidget(self._make_row("Casualties:", "0 reported"))
        dur_txt = "55 minutes · 12:00–12:55" if is_solved else "In progress"
        fin_lay.addWidget(self._make_row("Duration:", dur_txt))

        fin_sub = QLabel("Final outcome is displayed only for solved incidents.")
        fin_sub.setFont(QFont("Arial", 11))
        fin_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-top: 6px;")
        fin_lay.addWidget(fin_sub)
        fin_lay.addStretch(1)
        r3_lay.addWidget(fin_card, 1)

        c_lay.addLayout(r3_lay)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, 1)

        # ── Footer ───────────────────────────────────────────────────────────
        foot_row = QHBoxLayout()
        foot_time = QLabel("Sample data · 11 Oct 2026, 13:45")
        foot_time.setFont(QFont("Arial", 10))
        foot_time.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(foot_time)
        foot_row.addStretch(1)

        sqlite_lbl = QLabel("Local SQLite workspace")
        sqlite_lbl.setFont(QFont("Arial", 10))
        sqlite_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(sqlite_lbl)
        root_layout.addLayout(foot_row)

    def _make_row(self, label: str, value: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        kl = QLabel(label)
        kl.setFixedWidth(140)
        kl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 11px;")
        vl = QLabel(value)
        vl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN}; font-size: 12px; font-weight: 500;")
        vl.setWordWrap(True)
        lay.addWidget(kl)
        lay.addWidget(vl, 1)
        return w

    def _make_timeline_item(self, head: str, body: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        bullet = QLabel("●")
        bullet.setFont(QFont("Arial", 10))
        bullet.setStyleSheet(f"color: {styles.COLOR_FOCUS}; padding-top: 2px;")
        bullet.setAlignment(Qt.AlignTop)
        lay.addWidget(bullet)

        text_lay = QVBoxLayout()
        text_lay.setSpacing(2)
        hl = QLabel(head)
        hl.setFont(QFont("Arial", 12, QFont.Bold))
        hl.setStyleSheet("color: #ffffff;")
        text_lay.addWidget(hl)

        bl = QLabel(body)
        bl.setFont(QFont("Arial", 11))
        bl.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        text_lay.addWidget(bl)
        lay.addLayout(text_lay, 1)
        return w

    def _make_qn_item(self, q: str, a: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        ql = QLabel(q)
        ql.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 11px;")
        al = QLabel(a)
        al.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN}; font-size: 11px; font-weight: 500;")
        al.setWordWrap(True)
        lay.addWidget(ql)
        lay.addWidget(al, 1)
        return w

    def _make_check_item(self, text: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        chk = QLabel("☑")
        chk.setFont(QFont("Arial", 13))
        chk.setStyleSheet(f"color: {styles.COLOR_FOCUS};")
        tl = QLabel(text)
        tl.setFont(QFont("Arial", 11))
        tl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        lay.addWidget(chk)
        lay.addWidget(tl, 1)
        return w

    def _on_back_clicked(self):
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("incidents")
        else:
            self.closed.emit()
