# reporter/reporter_incident_page.py
import os
import uuid
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTextEdit, QComboBox, QPushButton, QFrame, QScrollArea,
    QStackedWidget, QFileDialog, QMessageBox, QGridLayout
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from models import Incident
from incident_data import (
    incident_categories,
    get_questions_for_incident,
    get_feedback_for_incident,
    get_incident_display_name,
    get_incident_priority,
)
import styles
from dialogs import FeedbackAlert


class ReporterNewIncidentPage(QWidget):
    """
    Figma-accurate 3-Step Guided Incident Reporting Flow (Screenshots 10, 11, 12).
    """

    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db

        self.current_step = 1
        self.selected_category = "medical"
        self.selected_type = "cardiac_arrest"
        self.attachments = []
        self.dynamic_question_inputs = {}

        self.init_ui()

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)
        title = QLabel("Report New Incident")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        self.header_sub = QLabel("Illustrative intake · before submission")
        self.header_sub.setFont(QFont("Arial", 12))
        self.header_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(self.header_sub)
        root_layout.addLayout(title_lay)

        # ── Stepper Indicator ────────────────────────────────────────────────
        self.stepper_row = QHBoxLayout()
        self.stepper_row.setSpacing(10)

        self.step_btn_1 = self._create_step_pill(1, "Category & Incident Type")
        self.step_btn_2 = self._create_step_pill(2, "Incident Details")
        self.step_btn_3 = self._create_step_pill(3, "Review & Submit")

        self.stepper_row.addWidget(self.step_btn_1)
        self.stepper_row.addWidget(self.step_btn_2)
        self.stepper_row.addWidget(self.step_btn_3)
        root_layout.addLayout(self.stepper_row)

        # ── Stacked Wizard Pages ─────────────────────────────────────────────
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: transparent;")

        self.page_1 = self._build_step1_widget()
        self.page_2 = self._build_step2_widget()
        self.page_3 = self._build_step3_widget()

        self.stack.addWidget(self.page_1)
        self.stack.addWidget(self.page_2)
        self.stack.addWidget(self.page_3)

        root_layout.addWidget(self.stack, 1)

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

        self._go_to_step(1)

    def _create_step_pill(self, step_num: int, label: str) -> QFrame:
        frame = QFrame()
        frame.setFixedHeight(40)
        lay = QHBoxLayout(frame)
        lay.setContentsMargins(14, 0, 14, 0)
        lay.setSpacing(8)

        lbl = QLabel(f"{step_num}  {label}")
        lbl.setFont(QFont("Arial", 11, QFont.Bold))
        lay.addWidget(lbl)
        frame._lbl = lbl
        frame._num = step_num
        frame._title = label
        return frame

    def _update_stepper(self):
        for frame in [self.step_btn_1, self.step_btn_2, self.step_btn_3]:
            n = frame._num
            if n == self.current_step:
                frame.setStyleSheet(f"""
                    QFrame {{
                        background-color: {styles.COLOR_PURPLE_PRIMARY};
                        border: 1px solid {styles.COLOR_FOCUS};
                        border-radius: 6px;
                    }}
                """)
                frame._lbl.setText(f"{n}  {frame._title}")
                frame._lbl.setStyleSheet("color: #ffffff;")
            elif n < self.current_step:
                frame.setStyleSheet(f"""
                    QFrame {{
                        background-color: #2b183d;
                        border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                        border-radius: 6px;
                    }}
                """)
                frame._lbl.setText(f"✓  {frame._title}")
                frame._lbl.setStyleSheet(f"color: {styles.COLOR_FOCUS};")
            else:
                frame.setStyleSheet(f"""
                    QFrame {{
                        background-color: #211d27;
                        border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                        border-radius: 6px;
                    }}
                """)
                frame._lbl.setText(f"{n}  {frame._title}")
                frame._lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")

    def _go_to_step(self, step_num: int):
        self.current_step = step_num
        self.stack.setCurrentIndex(step_num - 1)
        self._update_stepper()

        if step_num == 1:
            self.header_sub.setText("Illustrative intake · before submission")
        elif step_num == 2:
            self.header_sub.setText(f"Illustrative intake · {self.selected_category.title()} / {get_incident_display_name(self.selected_type)}")
            self._update_step2_questions()
        elif step_num == 3:
            self.header_sub.setText("Illustrative intake · final check before submission")
            self._update_step3_summary()

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 1: Category & Incident Type (Screenshot 10)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_step1_widget(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(14)

        sec_title = QLabel("Category & Incident Type")
        sec_title.setFont(QFont("Arial", 14, QFont.Bold))
        sec_title.setStyleSheet("color: #ffffff;")
        layout.addWidget(sec_title)

        sec_sub = QLabel("Select a category first, then the supported incident type.")
        sec_sub.setFont(QFont("Arial", 11))
        sec_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(sec_sub)

        # 4 Selectable Category Cards Row
        cards_row = QHBoxLayout()
        cards_row.setSpacing(14)
        self.cat_cards = {}

        cats = [
            ("medical", "💜", "Medical"),
            ("fire", "🔥", "Fire"),
            ("hazardous_material", "⚠️", "Hazardous Material"),
            ("police", "🛡️", "Police / Traffic"),
        ]

        for code, icon, title in cats:
            card = QFrame()
            card.setCursor(Qt.PointingHandCursor)
            card.setFixedHeight(105)
            c_lay = QVBoxLayout(card)
            c_lay.setContentsMargins(14, 12, 14, 12)
            c_lay.setSpacing(4)

            i_lbl = QLabel(icon)
            i_lbl.setFont(QFont("Arial", 16))
            c_lay.addWidget(i_lbl)

            t_lbl = QLabel(title)
            t_lbl.setFont(QFont("Arial", 12, QFont.Bold))
            t_lbl.setStyleSheet("color: #ffffff;")
            c_lay.addWidget(t_lbl)

            s_lbl = QLabel("Supported example")
            s_lbl.setFont(QFont("Arial", 10))
            s_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            c_lay.addWidget(s_lbl)
            card._sub = s_lbl

            # Click selection
            card.mousePressEvent = lambda _, c=code: self._select_category(c)
            cards_row.addWidget(card, 1)
            self.cat_cards[code] = card

        layout.addLayout(cards_row)

        # Dropdowns: Category * | Incident type *
        dd_row = QHBoxLayout()
        dd_row.setSpacing(16)

        c_box = QVBoxLayout()
        c_box.setSpacing(4)
        cl = QLabel("Category *")
        cl.setFont(QFont("Arial", 11, QFont.Bold))
        cl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.combo_cat = QComboBox()
        self.combo_cat.addItems(["Medical", "Fire", "Hazardous Material", "Police / Traffic"])
        self.combo_cat.setFixedHeight(36)
        self.combo_cat.setStyleSheet(styles.COMBO_STYLE)
        self.combo_cat.currentTextChanged.connect(self._on_combo_cat_changed)
        c_box.addWidget(cl)
        c_box.addWidget(self.combo_cat)
        dd_row.addLayout(c_box, 1)

        t_box = QVBoxLayout()
        t_box.setSpacing(4)
        tl = QLabel("Incident type *")
        tl.setFont(QFont("Arial", 11, QFont.Bold))
        tl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.combo_type = QComboBox()
        self.combo_type.setFixedHeight(36)
        self.combo_type.setStyleSheet(styles.COMBO_STYLE)
        self.combo_type.currentTextChanged.connect(self._on_combo_type_changed)
        t_box.addWidget(tl)
        t_box.addWidget(self.combo_type)
        dd_row.addLayout(t_box, 1)

        layout.addLayout(dd_row)

        self.type_examples_lbl = QLabel("Medical examples: Cardiac arrest, Stroke")
        self.type_examples_lbl.setFont(QFont("Arial", 10))
        self.type_examples_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(self.type_examples_lbl)

        # Immediate Safety Guidance Callout
        self.step1_guidance_box = QFrame()
        self.step1_guidance_box.setStyleSheet(styles.CALLOUT_STYLE)
        gb_lay = QVBoxLayout(self.step1_guidance_box)
        gb_lay.setContentsMargins(16, 12, 16, 12)
        gb_lay.setSpacing(4)

        self.step1_guidance_title = QLabel("ⓘ  Immediate safety guidance · Cardiac arrest")
        self.step1_guidance_title.setFont(QFont("Arial", 11, QFont.Bold))
        self.step1_guidance_title.setStyleSheet("color: #fde047;")
        gb_lay.addWidget(self.step1_guidance_title)

        self.step1_guidance_text = QLabel(
            "Illustrative guidance, not personalized medical advice. Call your local emergency number immediately. "
            "Keep the area safe and follow the emergency dispatcher's instructions; start CPR only as directed or if trained."
        )
        self.step1_guidance_text.setFont(QFont("Arial", 11))
        self.step1_guidance_text.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; line-height: 1.4;")
        self.step1_guidance_text.setWordWrap(True)
        gb_lay.addWidget(self.step1_guidance_text)
        layout.addWidget(self.step1_guidance_box)

        hint = QLabel("Guidance appears as soon as the incident type is selected. Priority is determined automatically; it cannot be edited.")
        hint.setFont(QFont("Arial", 11))
        hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(hint)

        layout.addStretch(1)

        # Buttons Row
        act_row = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(36)
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        cancel_btn.clicked.connect(self._on_cancel_clicked)
        act_row.addWidget(cancel_btn)

        act_row.addStretch(1)

        next_btn = QPushButton("Next · Incident Details")
        next_btn.setFixedHeight(36)
        next_btn.setCursor(Qt.PointingHandCursor)
        next_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        next_btn.clicked.connect(lambda: self._go_to_step(2))
        act_row.addWidget(next_btn)
        layout.addLayout(act_row)

        self._select_category("medical")
        return widget

    def _select_category(self, cat_code: str):
        self.selected_category = cat_code
        cat_map = {
            "medical": "Medical",
            "fire": "Fire",
            "hazardous_material": "Hazardous Material",
            "police": "Police / Traffic",
        }
        display = cat_map.get(cat_code, "Medical")
        self.combo_cat.blockSignals(True)
        self.combo_cat.setCurrentText(display)
        self.combo_cat.blockSignals(False)

        # Update card highlights
        for code, card in self.cat_cards.items():
            if code == cat_code:
                card.setStyleSheet(f"""
                    QFrame {{
                        background-color: #36064d;
                        border: 2px solid {styles.COLOR_FOCUS};
                        border-radius: 8px;
                    }}
                """)
                card._sub.setText("Selected")
                card._sub.setStyleSheet(f"color: {styles.COLOR_FOCUS};")
            else:
                card.setStyleSheet(f"""
                    QFrame {{
                        background-color: {styles.COLOR_BG_CARD};
                        border: 1px solid {styles.COLOR_BORDER_SUBTLE};
                        border-radius: 8px;
                    }}
                """)
                card._sub.setText("Supported example")
                card._sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")

        # Update types combo
        type_keys = incident_categories.get(cat_code, ["cardiac_arrest", "stroke"])
        self.combo_type.clear()
        for tk in type_keys:
            self.combo_type.addItem(get_incident_display_name(tk), tk)

        ex_str = ", ".join([get_incident_display_name(k) for k in type_keys[:3]])
        self.type_examples_lbl.setText(f"{display} examples: {ex_str}")
        self._on_combo_type_changed()

    def _on_combo_cat_changed(self, text: str):
        rev_map = {
            "Medical": "medical",
            "Fire": "fire",
            "Hazardous Material": "hazardous_material",
            "Police / Traffic": "police",
        }
        cat_code = rev_map.get(text, "medical")
        self._select_category(cat_code)

    def _on_combo_type_changed(self):
        self.selected_type = self.combo_type.currentData() or "cardiac_arrest"
        disp = get_incident_display_name(self.selected_type)
        self.step1_guidance_title.setText(f"ⓘ  Immediate safety guidance · {disp}")

        fb = get_feedback_for_incident(self.selected_type)
        self.step1_guidance_text.setText(fb or "Keep the area secure and await responder arrival.")

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 2: Incident Details (Screenshot 11)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_step2_widget(self) -> QWidget:
        widget = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(14)

        # Guidance callout at top
        self.step2_guidance_box = QFrame()
        self.step2_guidance_box.setStyleSheet(styles.CALLOUT_STYLE)
        g_lay = QVBoxLayout(self.step2_guidance_box)
        g_lay.setContentsMargins(14, 10, 14, 10)
        self.step2_guidance_title = QLabel("ⓘ  Immediate safety guidance")
        self.step2_guidance_title.setFont(QFont("Arial", 11, QFont.Bold))
        self.step2_guidance_title.setStyleSheet("color: #fde047;")
        self.step2_guidance_text = QLabel("Safety instructions...")
        self.step2_guidance_text.setFont(QFont("Arial", 11))
        self.step2_guidance_text.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; line-height: 1.4;")
        self.step2_guidance_text.setWordWrap(True)
        g_lay.addWidget(self.step2_guidance_title)
        g_lay.addWidget(self.step2_guidance_text)
        layout.addWidget(self.step2_guidance_box)

        # Title + Priority Badge
        h_row = QHBoxLayout()
        dt = QLabel("Incident Details")
        dt.setFont(QFont("Arial", 14, QFont.Bold))
        dt.setStyleSheet("color: #ffffff;")
        h_row.addWidget(dt)
        h_row.addStretch(1)

        self.step2_prio_badge = QLabel("P1")
        self.step2_prio_badge.setStyleSheet(styles.priority_badge_style("P1"))
        h_row.addWidget(self.step2_prio_badge)

        p_note = QLabel("Automatically determined · read-only")
        p_note.setFont(QFont("Arial", 11))
        p_note.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        h_row.addWidget(p_note)
        layout.addLayout(h_row)

        # Location *
        loc_lbl = QLabel("Location *")
        loc_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        loc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(loc_lbl)
        self.input_location = QLineEdit()
        self.input_location.setPlaceholderText("e.g. 18 Cedar Lane, Northbridge")
        self.input_location.setFixedHeight(36)
        self.input_location.setStyleSheet(styles.INPUT_STYLE)
        layout.addWidget(self.input_location)

        # Description *
        desc_lbl = QLabel("Description *")
        desc_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        desc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(desc_lbl)
        self.input_description = QTextEdit()
        self.input_description.setPlaceholderText("Detailed description of the emergency...")
        self.input_description.setFixedHeight(80)
        self.input_description.setStyleSheet(styles.INPUT_STYLE)
        layout.addWidget(self.input_description)

        # General Questions
        gq_title = QLabel("General questions")
        gq_title.setFont(QFont("Arial", 13, QFont.Bold))
        gq_title.setStyleSheet("color: #ffffff; margin-top: 6px;")
        layout.addWidget(gq_title)

        gq_row = QHBoxLayout()
        gq_row.setSpacing(16)

        pa_lay = QVBoxLayout()
        pa_lay.setSpacing(4)
        pa_lbl = QLabel("People affected *")
        pa_lbl.setFont(QFont("Arial", 11))
        pa_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.input_people = QLineEdit("1")
        self.input_people.setFixedHeight(36)
        self.input_people.setStyleSheet(styles.INPUT_STYLE)
        pa_lay.addWidget(pa_lbl)
        pa_lay.addWidget(self.input_people)
        gq_row.addLayout(pa_lay, 1)

        hz_lay = QVBoxLayout()
        hz_lay.setSpacing(4)
        hz_lbl = QLabel("Immediate hazards *")
        hz_lbl.setFont(QFont("Arial", 11))
        hz_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.input_hazards = QLineEdit("No visible hazards")
        self.input_hazards.setFixedHeight(36)
        self.input_hazards.setStyleSheet(styles.INPUT_STYLE)
        hz_lay.addWidget(hz_lbl)
        hz_lay.addWidget(self.input_hazards)
        gq_row.addLayout(hz_lay, 1)
        layout.addLayout(gq_row)

        # Specific Questions Container
        self.specific_q_container = QWidget()
        self.sq_lay = QVBoxLayout(self.specific_q_container)
        self.sq_lay.setContentsMargins(0, 4, 0, 0)
        self.sq_lay.setSpacing(8)
        layout.addWidget(self.specific_q_container)

        # Attachments Section
        att_hdr = QHBoxLayout()
        self.att_title_lbl = QLabel("Attachments · 0 files")
        self.att_title_lbl.setFont(QFont("Arial", 13, QFont.Bold))
        self.att_title_lbl.setStyleSheet("color: #ffffff;")
        att_hdr.addWidget(self.att_title_lbl)
        att_hdr.addStretch(1)

        sel_files_btn = QPushButton("📎 Select files...")
        sel_files_btn.setFixedHeight(32)
        sel_files_btn.setCursor(Qt.PointingHandCursor)
        sel_files_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        sel_files_btn.clicked.connect(self._on_select_files)
        att_hdr.addWidget(sel_files_btn)
        layout.addLayout(att_hdr)

        self.chips_row = QHBoxLayout()
        self.chips_row.setSpacing(8)
        layout.addLayout(self.chips_row)

        att_hint = QLabel("Select multiple local files. Use × to remove a file before submission.")
        att_hint.setFont(QFont("Arial", 10))
        att_hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(att_hint)

        layout.addSpacing(12)

        # Buttons
        b_row = QHBoxLayout()
        back_btn = QPushButton("Back · Category")
        back_btn.setFixedHeight(36)
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        back_btn.clicked.connect(lambda: self._go_to_step(1))
        b_row.addWidget(back_btn)

        b_row.addStretch(1)

        next_btn = QPushButton("Next · Review & Submit")
        next_btn.setFixedHeight(36)
        next_btn.setCursor(Qt.PointingHandCursor)
        next_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        next_btn.clicked.connect(self._validate_step2)
        b_row.addWidget(next_btn)
        layout.addLayout(b_row)

        scroll.setWidget(container)
        root = QVBoxLayout(widget)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)
        return widget

    def _update_step2_questions(self):
        disp = get_incident_display_name(self.selected_type)
        self.step2_guidance_title.setText(f"ⓘ  Immediate safety guidance · {disp}")
        self.step2_guidance_text.setText(get_feedback_for_incident(self.selected_type))

        prio = get_incident_priority(self.selected_type) or "P2"
        self.step2_prio_badge.setText(prio.upper())
        self.step2_prio_badge.setStyleSheet(styles.priority_badge_style(prio))

        # Clear existing dynamic question widgets
        while self.sq_lay.count():
            item = self.sq_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                # clear sub-layout
                while item.layout().count():
                    sub = item.layout().takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()

        self.dynamic_question_inputs.clear()

        sec_title = QLabel(f"{disp} questions")
        sec_title.setFont(QFont("Arial", 13, QFont.Bold))
        sec_title.setStyleSheet("color: #ffffff; margin-top: 6px;")
        self.sq_lay.addWidget(sec_title)

        questions = get_questions_for_incident(self.selected_type)
        q_row = QHBoxLayout()
        q_row.setSpacing(14)

        if not questions:
            # Fallback questions for specimen consistency
            questions = [
                ("Is the person conscious?", ["Yes", "No"]),
                ("Breathing normally?", ["Yes", "No"]),
                ("When did this occur?", "text")
            ]

        for q in questions:
            q_text = q[0] if isinstance(q, tuple) else str(q)
            q_box = QVBoxLayout()
            q_box.setSpacing(4)
            ql = QLabel(f"{q_text} *")
            ql.setFont(QFont("Arial", 11))
            ql.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
            q_box.addWidget(ql)

            if isinstance(q, tuple) and isinstance(q[1], list):
                combo = QComboBox()
                combo.addItems(q[1])
                combo.setFixedHeight(36)
                combo.setStyleSheet(styles.COMBO_STYLE)
                q_box.addWidget(combo)
                self.dynamic_question_inputs[q_text] = combo
            else:
                inp = QLineEdit("About 13:40")
                inp.setFixedHeight(36)
                inp.setStyleSheet(styles.INPUT_STYLE)
                q_box.addWidget(inp)
                self.dynamic_question_inputs[q_text] = inp

            q_row.addLayout(q_box, 1)

        self.sq_lay.addLayout(q_row)

    def _on_select_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Select Attachments")
        if paths:
            for p in paths:
                fn = os.path.basename(p)
                if fn not in self.attachments:
                    self.attachments.append(fn)
            self._render_chips()

    def _render_chips(self):
        while self.chips_row.count():
            item = self.chips_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.att_title_lbl.setText(f"Attachments · {len(self.attachments)} files")
        for fn in self.attachments:
            chip = QFrame()
            chip.setStyleSheet(f"""
                QFrame {{
                    background-color: {styles.COLOR_PURPLE_PRIMARY};
                    border: 1px solid {styles.COLOR_FOCUS};
                    border-radius: 6px;
                    padding: 4px 8px;
                }}
            """)
            c_lay = QHBoxLayout(chip)
            c_lay.setContentsMargins(6, 2, 6, 2)
            c_lay.setSpacing(6)

            nl = QLabel(fn)
            nl.setFont(QFont("Arial", 11))
            nl.setStyleSheet("color: #ffffff; border: none;")
            c_lay.addWidget(nl)

            rem = QPushButton("✕")
            rem.setFixedSize(16, 16)
            rem.setCursor(Qt.PointingHandCursor)
            rem.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    color: #d4b4e6;
                    font-size: 11px;
                    font-weight: bold;
                    border: none;
                }
                QPushButton:hover {
                    color: #ffffff;
                }
            """)
            rem.clicked.connect(lambda _, f=fn: self._remove_attachment(f))
            c_lay.addWidget(rem)

            self.chips_row.addWidget(chip)
        self.chips_row.addStretch(1)

    def _remove_attachment(self, fn: str):
        if fn in self.attachments:
            self.attachments.remove(fn)
            self._render_chips()

    def _validate_step2(self):
        loc = self.input_location.text().strip()
        desc = self.input_description.toPlainText().strip()
        if not loc:
            QMessageBox.warning(self, "Missing Location", "Please enter the incident location before proceeding.")
            return
        if not desc:
            QMessageBox.warning(self, "Missing Description", "Please enter a brief incident description before proceeding.")
            return

        self._go_to_step(3)

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 3: Review & Submit (Screenshot 12)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_step3_widget(self) -> QWidget:
        widget = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(14)

        sec_title = QLabel("Review & Submit")
        sec_title.setFont(QFont("Arial", 14, QFont.Bold))
        sec_title.setStyleSheet("color: #ffffff;")
        layout.addWidget(sec_title)

        # 1. Incident Summary Card
        self.sum_card = QFrame()
        self.sum_card.setStyleSheet(styles.CARD_STYLE)
        sc_lay = QVBoxLayout(self.sum_card)
        sc_lay.setContentsMargins(18, 16, 18, 16)
        sc_lay.setSpacing(8)

        st_lbl = QLabel("Incident summary")
        st_lbl.setFont(QFont("Arial", 13, QFont.Bold))
        st_lbl.setStyleSheet("color: #ffffff;")
        sc_lay.addWidget(st_lbl)

        p_row = QHBoxLayout()
        self.sum_prio_badge = QLabel("P1")
        self.sum_prio_badge.setStyleSheet(styles.priority_badge_style("P1"))
        p_row.addWidget(self.sum_prio_badge)
        p_desc = QLabel("Immediate Life Threat · automatically determined, not editable")
        p_desc.setFont(QFont("Arial", 11))
        p_desc.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        p_row.addWidget(p_desc)
        p_row.addStretch(1)
        sc_lay.addLayout(p_row)

        self.sum_cat_type = QLabel("Category / Type: Medical / Cardiac arrest")
        self.sum_cat_type.setFont(QFont("Arial", 11))
        self.sum_cat_type.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        sc_lay.addWidget(self.sum_cat_type)

        self.sum_location = QLabel("Location: 18 Cedar Lane, Northbridge")
        self.sum_location.setFont(QFont("Arial", 11))
        self.sum_location.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        sc_lay.addWidget(self.sum_location)

        self.sum_reporter = QLabel(f"Reporter: {self.user.name} · {self.user.id}")
        self.sum_reporter.setFont(QFont("Arial", 11))
        self.sum_reporter.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        sc_lay.addWidget(self.sum_reporter)

        self.sum_desc = QLabel("Description: ...")
        self.sum_desc.setFont(QFont("Arial", 11))
        self.sum_desc.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        self.sum_desc.setWordWrap(True)
        sc_lay.addWidget(self.sum_desc)

        layout.addWidget(self.sum_card)

        # 2. Questions Cards (2 Columns)
        q_row = QHBoxLayout()
        q_row.setSpacing(14)

        # General questions card
        gqc = QFrame()
        gqc.setStyleSheet(styles.CARD_STYLE)
        gqc_lay = QVBoxLayout(gqc)
        gqc_lay.setContentsMargins(18, 16, 18, 16)
        gqc_lay.setSpacing(6)
        gt = QLabel("General questions")
        gt.setFont(QFont("Arial", 13, QFont.Bold))
        gt.setStyleSheet("color: #ffffff;")
        gqc_lay.addWidget(gt)
        self.sum_people = QLabel("People affected: 1")
        self.sum_people.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; font-size: 11px;")
        self.sum_hazards = QLabel("Immediate hazards: None")
        self.sum_hazards.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; font-size: 11px;")
        gqc_lay.addWidget(self.sum_people)
        gqc_lay.addWidget(self.sum_hazards)
        gqc_lay.addStretch(1)
        q_row.addWidget(gqc, 1)

        # Specific questions card
        self.sqc = QFrame()
        self.sqc.setStyleSheet(styles.CARD_STYLE)
        self.sqc_lay = QVBoxLayout(self.sqc)
        self.sqc_lay.setContentsMargins(18, 16, 18, 16)
        self.sqc_lay.setSpacing(6)
        self.sqc_title = QLabel("Specific questions")
        self.sqc_title.setFont(QFont("Arial", 13, QFont.Bold))
        self.sqc_title.setStyleSheet("color: #ffffff;")
        self.sqc_lay.addWidget(self.sqc_title)
        q_row.addWidget(self.sqc, 1)

        layout.addLayout(q_row)

        # 3. Attachments Card
        self.att_summary_card = QFrame()
        self.att_summary_card.setStyleSheet(styles.CARD_STYLE)
        atc_lay = QVBoxLayout(self.att_summary_card)
        atc_lay.setContentsMargins(18, 16, 18, 16)
        atc_lay.setSpacing(6)
        self.sum_att_title = QLabel("Attachments · 0 files")
        self.sum_att_title.setFont(QFont("Arial", 13, QFont.Bold))
        self.sum_att_title.setStyleSheet("color: #ffffff;")
        atc_lay.addWidget(self.sum_att_title)
        self.sum_att_files = QLabel("None")
        self.sum_att_files.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; font-size: 11px;")
        atc_lay.addWidget(self.sum_att_files)
        layout.addWidget(self.att_summary_card)

        # 4. Immediate Safety Guidance Callout
        self.sum_guidance_box = QFrame()
        self.sum_guidance_box.setStyleSheet(styles.CALLOUT_STYLE)
        sgb_lay = QVBoxLayout(self.sum_guidance_box)
        sgb_lay.setContentsMargins(16, 12, 16, 12)
        sgb_lay.setSpacing(4)
        sg_title = QLabel("ⓘ  Immediate safety guidance")
        sg_title.setFont(QFont("Arial", 11, QFont.Bold))
        sg_title.setStyleSheet("color: #fde047;")
        sgb_lay.addWidget(sg_title)
        self.sum_guidance_text = QLabel("Safety text...")
        self.sum_guidance_text.setFont(QFont("Arial", 11))
        self.sum_guidance_text.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; line-height: 1.4;")
        self.sum_guidance_text.setWordWrap(True)
        sgb_lay.addWidget(self.sum_guidance_text)
        layout.addWidget(self.sum_guidance_box)

        sub_note = QLabel("Submission creates a Pending report. A responder has not been assigned yet.")
        sub_note.setFont(QFont("Arial", 11))
        sub_note.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(sub_note)

        layout.addSpacing(10)

        # Buttons
        b_row = QHBoxLayout()
        back_btn = QPushButton("Back · Incident Details")
        back_btn.setFixedHeight(36)
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        back_btn.clicked.connect(lambda: self._go_to_step(2))
        b_row.addWidget(back_btn)

        b_row.addStretch(1)

        submit_btn = QPushButton("Submit incident")
        submit_btn.setFixedHeight(36)
        submit_btn.setCursor(Qt.PointingHandCursor)
        submit_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        submit_btn.clicked.connect(self._handle_submit)
        b_row.addWidget(submit_btn)
        layout.addLayout(b_row)

        scroll.setWidget(container)
        root = QVBoxLayout(widget)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)
        return widget

    def _update_step3_summary(self):
        disp = get_incident_display_name(self.selected_type)
        cat = self.selected_category.title()
        prio = get_incident_priority(self.selected_type) or "P2"

        self.sum_prio_badge.setText(prio.upper())
        self.sum_prio_badge.setStyleSheet(styles.priority_badge_style(prio))
        self.sum_cat_type.setText(f"Category / Type: {cat} / {disp}")
        self.sum_location.setText(f"Location: {self.input_location.text().strip()}")
        self.sum_desc.setText(f"Description: {self.input_description.toPlainText().strip()}")

        self.sum_people.setText(f"People affected: {self.input_people.text().strip()}")
        self.sum_hazards.setText(f"Immediate hazards: {self.input_hazards.text().strip()}")

        # Update specific questions summary
        while self.sqc_lay.count() > 1:
            item = self.sqc_lay.takeAt(1)
            if item.widget():
                item.widget().deleteLater()

        self.sqc_title.setText(f"{disp} questions")
        for qk, widget in self.dynamic_question_inputs.items():
            val = widget.currentText() if isinstance(widget, QComboBox) else widget.text()
            ql = QLabel(f"{qk}:  {val}")
            ql.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; font-size: 11px;")
            self.sqc_lay.addWidget(ql)
        self.sqc_lay.addStretch(1)

        # Attachments summary
        self.sum_att_title.setText(f"Attachments · {len(self.attachments)} files")
        if self.attachments:
            self.sum_att_files.setText(", ".join(self.attachments))
        else:
            self.sum_att_files.setText("Return to Incident Details to change or remove selected files.")

        self.sum_guidance_text.setText(get_feedback_for_incident(self.selected_type))

    def _handle_submit(self):
        inc_id = f"INC-{str(uuid.uuid4())[:3].upper()}"
        disp = get_incident_display_name(self.selected_type)
        prio = get_incident_priority(self.selected_type) or "P2"

        q_dict = {
            "people_affected": self.input_people.text().strip(),
            "immediate_hazards": self.input_hazards.text().strip()
        }
        for qk, widget in self.dynamic_question_inputs.items():
            val = widget.currentText() if isinstance(widget, QComboBox) else widget.text()
            q_dict[qk] = val

        new_inc = Incident(
            id=inc_id,
            type=self.selected_type,
            location=self.input_location.text().strip(),
            description=self.input_description.toPlainText().strip(),
            priority=prio,
            status="pending",
            reporter_id=self.user.id,
            reporter_name=self.user.name,
            incident_category=self.selected_category,
            specific_questions=q_dict,
            emergency_feedback=get_feedback_for_incident(self.selected_type),
            attachments=self.attachments
        )
        self.db.create_incident(new_inc)

        dlg = FeedbackAlert(
            title="Incident reported successfully",
            message=f"Incident {inc_id} ({disp}) has been created as Pending. You will receive updates as responders are assigned.",
            is_error=False,
            parent=self
        )
        dlg.exec_()

        # Reset & Navigate to Dashboard
        self.input_location.clear()
        self.input_description.clear()
        self.attachments.clear()
        self._go_to_step(1)

        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("dashboard")

    def _on_cancel_clicked(self):
        top = self.window()
        if hasattr(top, "navigate_to"):
            top.navigate_to("dashboard")
