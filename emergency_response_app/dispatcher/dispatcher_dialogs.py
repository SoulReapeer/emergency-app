# dispatcher/dispatcher_dialogs.py
"""
Dispatcher assignment dialogs.
Strictly enforces that Dispatchers can only assign responders belonging to their department.
"""
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QRadioButton, QButtonGroup,
    QScrollArea, QWidget, QMessageBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from datetime import datetime

import styles
from incident_data import get_incident_display_name


class DispatchResponderDialog(QDialog):
    """
    Modal dialog allowing a Dispatcher to assign an incident to an eligible responder
    strictly from their own department.
    """

    def __init__(self, incident, dispatcher, db, parent=None):
        super().__init__(parent)
        self.incident = incident
        self.dispatcher = dispatcher
        self.db = db
        self.selected_responder = None

        self.setWindowTitle("Dispatch Responder")
        self.setFixedWidth(520)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {styles.COLOR_BG_CARD};
                border: 1px solid {styles.COLOR_BORDER};
                border-radius: 10px;
            }}
        """)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        # Header with Department Tag
        top_h = QHBoxLayout()
        title = QLabel("Dispatch Department Responder")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        top_h.addWidget(title)
        top_h.addStretch(1)

        dept_badge = QLabel(f" {self.dispatcher.department} ")
        dept_badge.setFont(QFont("Arial", 10, QFont.Bold))
        dept_badge.setStyleSheet("""
            QLabel {
                background-color: #3b1652;
                color: #d8b4fe;
                border: 1px solid #6b21a8;
                border-radius: 4px;
                padding: 3px 8px;
            }
        """)
        top_h.addWidget(dept_badge)
        layout.addLayout(top_h)

        # Incident Brief Box
        brief_box = QFrame()
        brief_box.setStyleSheet(f"""
            QFrame {{
                background-color: {styles.COLOR_BG_MAIN};
                border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                border-radius: 6px;
                padding: 10px 14px;
            }}
        """)
        b_lay = QVBoxLayout(brief_box)
        b_lay.setContentsMargins(12, 10, 12, 10)
        b_lay.setSpacing(4)

        disp_name = get_incident_display_name(self.incident.type)
        i_top = QHBoxLayout()
        i_title = QLabel(f"<b>{self.incident.id}</b> · {disp_name}")
        i_title.setFont(QFont("Arial", 12, QFont.Bold))
        i_title.setStyleSheet("color: #ffffff; border: none;")
        i_top.addWidget(i_title)
        i_top.addStretch(1)

        p_badge = QLabel(self.incident.priority.upper())
        p_badge.setStyleSheet(styles.priority_badge_style(self.incident.priority))
        i_top.addWidget(p_badge)
        b_lay.addLayout(i_top)

        loc_lbl = QLabel(f"Location: {self.incident.location} · Category: {self.incident.incident_category}")
        loc_lbl.setFont(QFont("Arial", 11))
        loc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        b_lay.addWidget(loc_lbl)

        # If already assigned, show warning
        is_already_assigned = bool(self.incident.responder_id) and (self.incident.status or "").lower() in ("assigned", "ongoing")
        if is_already_assigned:
            curr_resp = self.incident.responder_name or self.incident.responder_id
            warn_lbl = QLabel(f"⚠ Currently assigned to <b>{curr_resp}</b>. Selecting a new responder will reassign this case.")
            warn_lbl.setFont(QFont("Arial", 10))
            warn_lbl.setStyleSheet("color: #fbbf24; border: none; margin-top: 4px;")
            b_lay.addWidget(warn_lbl)

        layout.addWidget(brief_box)

        # Responder selection section
        res_sec_title = QLabel("Select Eligible Department Responder:")
        res_sec_title.setFont(QFont("Arial", 11, QFont.DemiBold))
        res_sec_title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(res_sec_title)

        # Fetch department responders
        responders = self.db.get_responders_by_department(self.dispatcher.department)

        # Scroll area for responder list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(220)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        self.resp_list_lay = QVBoxLayout(container)
        self.resp_list_lay.setContentsMargins(4, 4, 4, 4)
        self.resp_list_lay.setSpacing(8)

        self.btn_group = QButtonGroup(self)
        self.resp_radios = {}

        if not responders:
            # Empty state for responders
            empty_box = QFrame()
            empty_box.setStyleSheet("""
                QFrame {
                    background-color: #2b1111;
                    border: 1px solid #7f1d1d;
                    border-radius: 6px;
                    padding: 14px;
                }
            """)
            eb_lay = QVBoxLayout(empty_box)
            eb_lay.setSpacing(4)
            eb_title = QLabel(f"No responders found in {self.dispatcher.department}")
            eb_title.setFont(QFont("Arial", 12, QFont.Bold))
            eb_title.setStyleSheet("color: #fca5a5;")
            eb_lay.addWidget(eb_title)

            eb_desc = QLabel("There are currently no active responders registered for this department. Please contact the administrator.")
            eb_desc.setFont(QFont("Arial", 11))
            eb_desc.setStyleSheet("color: #fecaca;")
            eb_desc.setWordWrap(True)
            eb_lay.addWidget(eb_desc)
            self.resp_list_lay.addWidget(empty_box)
        else:
            for idx, resp in enumerate(responders):
                card = self._create_responder_row(resp, idx)
                self.resp_list_lay.addWidget(card)

        self.resp_list_lay.addStretch(1)
        scroll.setWidget(container)
        layout.addWidget(scroll)

        layout.addSpacing(6)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(36)
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        self.dispatch_btn = QPushButton("Confirm Dispatch")
        self.dispatch_btn.setFixedHeight(36)
        self.dispatch_btn.setCursor(Qt.PointingHandCursor)
        self.dispatch_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        self.dispatch_btn.setEnabled(len(responders) > 0)
        self.dispatch_btn.clicked.connect(self.handle_dispatch)
        btn_row.addWidget(self.dispatch_btn)

        layout.addLayout(btn_row)

    def _create_responder_row(self, resp, idx):
        row_frame = QFrame()
        row_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {styles.COLOR_BG_CARD};
                border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                border-radius: 6px;
            }}
            QFrame:hover {{
                border-color: #7c3aed;
                background-color: #241d30;
            }}
        """)
        r_lay = QHBoxLayout(row_frame)
        r_lay.setContentsMargins(12, 10, 12, 10)
        r_lay.setSpacing(10)

        radio = QRadioButton()
        radio.setCursor(Qt.PointingHandCursor)
        radio.setProperty("responder", resp)
        self.btn_group.addButton(radio, idx)
        self.resp_radios[resp.id] = radio

        # Default select the first available responder or first responder
        is_avail = (resp.status or "available").lower() in ("available", "active")
        if idx == 0 or (is_avail and self.selected_responder is None):
            radio.setChecked(True)
            self.selected_responder = resp

        radio.toggled.connect(lambda checked, r=resp: self._on_radio_toggled(checked, r))
        r_lay.addWidget(radio)

        # Info column
        info_lay = QVBoxLayout()
        info_lay.setSpacing(2)

        name_lbl = QLabel(resp.name)
        name_lbl.setFont(QFont("Arial", 12, QFont.Bold))
        name_lbl.setStyleSheet("color: #ffffff; border: none;")
        info_lay.addWidget(name_lbl)

        spec = resp.responder_category or "General"
        active_cnt = getattr(resp, 'active_incidents', 0)
        sub_lbl = QLabel(f"{resp.id} · {spec} · {active_cnt} active assignments")
        sub_lbl.setFont(QFont("Arial", 10))
        sub_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; border: none;")
        info_lay.addWidget(sub_lbl)
        r_lay.addLayout(info_lay, 1)

        # Status badge
        badge_txt = "Available" if is_avail else "Busy"
        status_badge = QLabel(badge_txt)
        status_badge.setStyleSheet(styles.availability_badge_style(badge_txt))
        r_lay.addWidget(status_badge)

        return row_frame

    def _on_radio_toggled(self, checked, resp):
        if checked:
            self.selected_responder = resp

    def handle_dispatch(self):
        if not self.selected_responder:
            QMessageBox.warning(self, "Selection Required", "Please select a responder to assign.")
            return

        is_already_assigned = bool(self.incident.responder_id) and (self.incident.status or "").lower() in ("assigned", "ongoing")
        try:
            self.db.assign_incident(
                self.incident.id,
                self.selected_responder.id,
                self.selected_responder.name,
                dispatcher_id=self.dispatcher.id,
                dispatcher_name=self.dispatcher.name,
                allow_reassign=is_already_assigned,
            )
            QMessageBox.information(
                self,
                "Responder Dispatched",
                f"Incident {self.incident.id} has been successfully dispatched to {self.selected_responder.name} ({self.dispatcher.department} department)."
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Dispatch Error", f"Failed to assign responder: {str(e)}")
