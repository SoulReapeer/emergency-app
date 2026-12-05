# admin/admin_dialogs.py
"""
Figma-styled dialogs for Incident Details and Manual Responder Assignment (Screenshots 7 & 8).
"""
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QWidget, QScrollArea, QRadioButton, QButtonGroup, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime
import styles
from incident_data import get_incident_display_name


class IncidentDetailsDialog(QDialog):
    """Figma Incident Details Dialog (Screenshot 7)."""

    assign_requested = pyqtSignal(str)  # emits incident_id

    def __init__(self, incident, db, parent=None):
        super().__init__(parent)
        self.incident = incident
        self.db = db
        self.setWindowTitle(f"ERS — Incident Details · {self.incident.id}")
        self.resize(760, 680)
        self.setMinimumSize(640, 560)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {styles.COLOR_BG_MAIN};
            }}
        """)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(14)

        # Header
        title = QLabel(f"Incident Details · {self.incident.id}")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(title)

        sub = QLabel("Existing report facts · read-only")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-bottom: 2px;")
        layout.addWidget(sub)

        # Badges row
        badge_row = QHBoxLayout()
        badge_row.setSpacing(8)

        p_lbl = QLabel((self.incident.priority or "P3").upper())
        p_lbl.setStyleSheet(styles.priority_badge_style(self.incident.priority))
        badge_row.addWidget(p_lbl)

        s_lbl = QLabel((self.incident.status or "pending").title())
        s_lbl.setStyleSheet(styles.status_badge_style(self.incident.status))
        badge_row.addWidget(s_lbl)

        cat_type = f"{self.incident.incident_category or 'General'} / {get_incident_display_name(self.incident.type)}"
        ct_lbl = QLabel(cat_type)
        ct_lbl.setFont(QFont("Arial", 12))
        ct_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN}; padding-left: 6px;")
        badge_row.addWidget(ct_lbl)
        badge_row.addStretch(1)
        layout.addLayout(badge_row)

        # Quick metadata lines
        meta_grid = QVBoxLayout()
        meta_grid.setSpacing(4)

        def add_meta(k, v):
            row = QHBoxLayout()
            row.setSpacing(8)
            kl = QLabel(f"{k}:")
            kl.setFixedWidth(120)
            kl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 12px;")
            vl = QLabel(str(v or "—"))
            vl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN}; font-size: 12px; font-weight: 500;")
            row.addWidget(kl)
            row.addWidget(vl, 1)
            meta_grid.addLayout(row)

        add_meta("Location", self.incident.location)
        add_meta("Reporter", f"{self.incident.reporter_name or 'Reporter'} · {self.incident.reporter_id or '—'}")
        add_meta("Responder", self.incident.responder_name or "Unassigned")
        c_time = self.incident.created_at.strftime('%d %b %Y · %H:%M') if isinstance(self.incident.created_at, datetime) else str(self.incident.created_at)
        u_time = self.incident.updated_at.strftime('%H:%M') if isinstance(self.incident.updated_at, datetime) else str(self.incident.updated_at)
        add_meta("Created / Updated", f"{c_time} / {u_time}")
        layout.addLayout(meta_grid)

        # Scrollable container for cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)
        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 8, 0, 8)
        c_lay.setSpacing(12)

        # Description Card
        desc_card = QFrame()
        desc_card.setStyleSheet(styles.CARD_STYLE)
        dc_lay = QVBoxLayout(desc_card)
        dc_lay.setContentsMargins(16, 14, 16, 14)
        dc_title = QLabel("Description")
        dc_title.setFont(QFont("Arial", 13, QFont.Bold))
        dc_title.setStyleSheet("color: #ffffff;")
        dc_text = QLabel(self.incident.description or "No description provided.")
        dc_text.setFont(QFont("Arial", 12))
        dc_text.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN}; line-height: 1.4;")
        dc_text.setWordWrap(True)
        dc_lay.addWidget(dc_title)
        dc_lay.addWidget(dc_text)
        c_lay.addWidget(desc_card)

        # Submitted Questionnaire Card
        q_card = QFrame()
        q_card.setStyleSheet(styles.CARD_STYLE)
        qc_lay = QVBoxLayout(q_card)
        qc_lay.setContentsMargins(16, 14, 16, 14)
        qc_lay.setSpacing(6)
        qc_title = QLabel("Submitted questionnaire")
        qc_title.setFont(QFont("Arial", 13, QFont.Bold))
        qc_title.setStyleSheet("color: #ffffff;")
        qc_lay.addWidget(qc_title)

        sq = getattr(self.incident, "specific_questions", {}) or {}
        if isinstance(sq, dict) and sq:
            for qk, qv in sq.items():
                q_row = QLabel(f"{qk.replace('_', ' ').capitalize()}:  {qv}")
                q_row.setFont(QFont("Arial", 12))
                q_row.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
                qc_lay.addWidget(q_row)
        else:
            no_q = QLabel("No diagnostic questions answered.")
            no_q.setFont(QFont("Arial", 12))
            no_q.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            qc_lay.addWidget(no_q)
        c_lay.addWidget(q_card)

        # Attachments Card
        att_card = QFrame()
        att_card.setStyleSheet(styles.CARD_STYLE)
        ac_lay = QVBoxLayout(att_card)
        ac_lay.setContentsMargins(16, 14, 16, 14)
        ac_lay.setSpacing(6)

        attachments = getattr(self.incident, "attachments", []) or []
        att_count = len(attachments)
        ac_title = QLabel(f"Attachments · {att_count} files" if att_count else "Attachments · None")
        ac_title.setFont(QFont("Arial", 13, QFont.Bold))
        ac_title.setStyleSheet("color: #ffffff;")
        ac_lay.addWidget(ac_title)

        if attachments:
            for att in attachments:
                fn = att if isinstance(att, str) else str(att)
                f_lbl = QLabel(f"📄  {fn}")
                f_lbl.setFont(QFont("Arial", 12))
                f_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
                ac_lay.addWidget(f_lbl)
        else:
            no_att = QLabel("No files attached.")
            no_att.setFont(QFont("Arial", 12))
            no_att.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            ac_lay.addWidget(no_att)

        ac_hint = QLabel("Filenames only. Attachment viewing, downloading and launching are not available in the current version.")
        ac_hint.setFont(QFont("Arial", 11))
        ac_hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-top: 4px;")
        ac_lay.addWidget(ac_hint)

        c_lay.addWidget(att_card)
        scroll.setWidget(container)
        layout.addWidget(scroll, 1)

        # Bottom Action Bar
        act_bar = QHBoxLayout()
        act_bar.setSpacing(12)
        sample_lbl = QLabel("Sample data")
        sample_lbl.setFont(QFont("Arial", 11))
        sample_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        act_bar.addWidget(sample_lbl)
        act_bar.addStretch(1)

        close_btn = QPushButton("Close")
        close_btn.setFixedHeight(36)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        close_btn.clicked.connect(self.accept)
        act_bar.addWidget(close_btn)

        if (self.incident.status or "").lower() == "pending":
            assign_btn = QPushButton("Assign responder")
            assign_btn.setFixedHeight(36)
            assign_btn.setCursor(Qt.PointingHandCursor)
            assign_btn.setStyleSheet(styles.BUTTON_PRIMARY)
            assign_btn.clicked.connect(self._on_assign_clicked)
            act_bar.addWidget(assign_btn)

        layout.addLayout(act_bar)

    def _on_assign_clicked(self):
        self.accept()
        self.assign_requested.emit(self.incident.id)


class ManualAssignDialog(QDialog):
    """Figma Manual Assign Responder Dialog (Screenshot 8)."""

    assigned_success = pyqtSignal()

    def __init__(self, incident, db, parent=None):
        super().__init__(parent)
        self.incident = incident
        self.db = db
        self.selected_responder = None

        self.setWindowTitle("ERS — Manual Assign Responder")
        self.resize(740, 650)
        self.setMinimumSize(620, 520)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {styles.COLOR_BG_MAIN};
            }}
        """)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(14)

        # Title
        title = QLabel("Manual Assign Responder")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(title)

        sub = QLabel(f"Select an available responder for {self.incident.id}")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(sub)

        # Incident Info Card
        inc_card = QFrame()
        inc_card.setStyleSheet(f"""
            QFrame {{
                background-color: #23162f;
                border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                border-radius: 8px;
                padding: 10px 14px;
            }}
        """)
        ic_lay = QVBoxLayout(inc_card)
        ic_lay.setSpacing(4)

        top_r = QHBoxLayout()
        name_t = QLabel(f"{self.incident.id} · {get_incident_display_name(self.incident.type)}")
        name_t.setFont(QFont("Arial", 13, QFont.Bold))
        name_t.setStyleSheet("color: #ffffff;")
        top_r.addWidget(name_t)
        top_r.addStretch(1)

        p_lbl = QLabel((self.incident.priority or "P2").upper())
        p_lbl.setStyleSheet(styles.priority_badge_style(self.incident.priority))
        top_r.addWidget(p_lbl)

        s_lbl = QLabel((self.incident.status or "pending").title())
        s_lbl.setStyleSheet(styles.status_badge_style(self.incident.status))
        top_r.addWidget(s_lbl)
        ic_lay.addLayout(top_r)

        loc_t = QLabel(f"Location:  {self.incident.location}")
        loc_t.setFont(QFont("Arial", 11))
        loc_t.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        ic_lay.addWidget(loc_t)
        layout.addWidget(inc_card)

        # Responders list
        all_users = self.db.get_all_users()
        responders = [u for u in all_users if u.role == "responder" and (u.status or "").lower() == "available"]
        
        # Filter matching category or all
        inc_cat = (self.incident.incident_category or "").lower().strip()
        matched = [r for r in responders if not r.responder_category or r.responder_category.lower().strip() == inc_cat]
        if not matched:
            matched = responders  # fallback to all available responders

        sec_title = QLabel(f"Available responders · {len(matched)}")
        sec_title.setFont(QFont("Arial", 13, QFont.Bold))
        sec_title.setStyleSheet("color: #ffffff; margin-top: 6px;")
        layout.addWidget(sec_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)
        resp_widget = QWidget()
        resp_lay = QVBoxLayout(resp_widget)
        resp_lay.setContentsMargins(0, 4, 0, 4)
        resp_lay.setSpacing(10)

        self.btn_group = QButtonGroup(self)
        self.responder_cards = []

        if not matched:
            empty_lbl = QLabel("No responders are currently available.")
            empty_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 13px; padding: 16px;")
            resp_lay.addWidget(empty_lbl)
        else:
            for idx, resp in enumerate(matched):
                card = QFrame()
                card.setCursor(Qt.PointingHandCursor)
                c_lay = QHBoxLayout(card)
                c_lay.setContentsMargins(14, 12, 14, 12)
                c_lay.setSpacing(12)

                rb = QRadioButton()
                self.btn_group.addButton(rb, idx)
                c_lay.addWidget(rb)

                info_lay = QVBoxLayout()
                info_lay.setSpacing(2)

                n_lbl = QLabel(f"{resp.name} · {resp.id}")
                n_lbl.setFont(QFont("Arial", 13, QFont.Bold))
                n_lbl.setStyleSheet("color: #ffffff;")
                info_lay.addWidget(n_lbl)

                spec = resp.responder_category or "General"
                sub_txt = f"{spec} · {resp.email} · {resp.active_incidents} active incidents"
                s_lbl = QLabel(sub_txt)
                s_lbl.setFont(QFont("Arial", 11))
                s_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
                info_lay.addWidget(s_lbl)
                c_lay.addLayout(info_lay, 1)

                av_badge = QLabel("Available")
                av_badge.setStyleSheet(styles.availability_badge_style("available"))
                c_lay.addWidget(av_badge)

                resp_lay.addWidget(card)
                self.responder_cards.append((card, resp, rb))

                if idx == 0:
                    rb.setChecked(True)
                    self.selected_responder = resp

        self.btn_group.buttonClicked.connect(self._on_responder_selected)
        self._update_cards_styling()

        scroll.setWidget(resp_widget)
        layout.addWidget(scroll, 1)

        note_lbl = QLabel("Only currently available responders are listed. Selection is manual; there is no automatic recommendation, nearest-responder ranking or routing.")
        note_lbl.setFont(QFont("Arial", 11))
        note_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; line-height: 1.4;")
        note_lbl.setWordWrap(True)
        layout.addWidget(note_lbl)

        # Assignment confirmation callout
        conf_box = QFrame()
        conf_box.setStyleSheet(styles.CALLOUT_STYLE)
        cb_lay = QVBoxLayout(conf_box)
        cb_lay.setContentsMargins(14, 12, 14, 12)
        cb_lay.setSpacing(4)
        c_head = QLabel("ⓘ  Assignment confirmation")
        c_head.setFont(QFont("Arial", 11, QFont.Bold))
        c_head.setStyleSheet("color: #d4b4e6;")
        cb_lay.addWidget(c_head)

        self.conf_body = QLabel("Confirm to link responder to incident and change its lifecycle from Pending to Assigned.")
        self.conf_body.setFont(QFont("Arial", 11))
        self.conf_body.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; line-height: 1.4;")
        self.conf_body.setWordWrap(True)
        cb_lay.addWidget(self.conf_body)
        layout.addWidget(conf_box)

        # Action bar
        act_bar = QHBoxLayout()
        act_bar.setSpacing(12)

        self.sel_summary = QLabel(f"Selected responder:  {self.selected_responder.name if self.selected_responder else 'None'}")
        self.sel_summary.setFont(QFont("Arial", 11))
        self.sel_summary.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        act_bar.addWidget(self.sel_summary)
        act_bar.addStretch(1)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(36)
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        cancel_btn.clicked.connect(self.reject)
        act_bar.addWidget(cancel_btn)

        confirm_btn = QPushButton("Confirm assignment")
        confirm_btn.setFixedHeight(36)
        confirm_btn.setCursor(Qt.PointingHandCursor)
        confirm_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        confirm_btn.clicked.connect(self.handle_confirm)
        act_bar.addWidget(confirm_btn)

        layout.addLayout(act_bar)

    def _on_responder_selected(self, button):
        idx = self.btn_group.id(button)
        if 0 <= idx < len(self.responder_cards):
            self.selected_responder = self.responder_cards[idx][1]
            self.sel_summary.setText(f"Selected responder:  {self.selected_responder.name} · {self.selected_responder.id}")
            self.conf_body.setText(f"Confirm to link {self.selected_responder.name} to {self.incident.id} and change its lifecycle from Pending to Assigned. This does not perform the responder's Accept action.")
            self._update_cards_styling()

    def _update_cards_styling(self):
        for card, resp, rb in self.responder_cards:
            if resp == self.selected_responder:
                card.setStyleSheet(f"""
                    QFrame {{
                        background-color: #36064d;
                        border: 2px solid {styles.COLOR_FOCUS};
                        border-radius: 8px;
                    }}
                """)
            else:
                card.setStyleSheet(f"""
                    QFrame {{
                        background-color: {styles.COLOR_BG_CARD};
                        border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                        border-radius: 8px;
                    }}
                """)

    def handle_confirm(self):
        if not self.selected_responder:
            QMessageBox.warning(self, "Selection Required", "Please select an available responder.")
            return

        # Perform DB assignment
        self.db.assign_incident(self.incident.id, self.selected_responder.id, self.selected_responder.name)
        # Update responder active incidents / status
        self.db.update_user_active_incidents(self.selected_responder.id, self.selected_responder.active_incidents + 1)
        self.accept()
        self.assigned_success.emit()
