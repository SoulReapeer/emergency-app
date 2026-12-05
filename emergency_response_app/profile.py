# profile.py
import os
import json
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QLineEdit, QScrollArea,
    QFileDialog, QMessageBox, QGridLayout
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap

import styles
from dialogs import FeedbackAlert


class Profile(QWidget):
    """
    Figma-accurate Profile management screen (Screenshot 20).
    """

    def __init__(self, current_user, db):
        super().__init__()
        self.current_user = current_user
        self.db = db

        self.backup_phone_inputs = []
        self.backup_address_inputs = []

        self._ensure_profile_table()
        self.profile_data = self._load_profile_data()

        self.init_ui()

    def _ensure_profile_table(self):
        conn = self.db.get_connection()
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id TEXT PRIMARY KEY,
                full_name TEXT,
                address TEXT,
                phone TEXT,
                backup_numbers TEXT,
                email TEXT,
                backup_addresses TEXT,
                country TEXT,
                city TEXT,
                responder_category TEXT,
                responder_role TEXT,
                work_position TEXT,
                extra_json TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        conn.commit()
        conn.close()

    def _load_profile_data(self):
        conn = self.db.get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM user_profiles WHERE user_id = ?", (self.current_user.id,))
        row = c.fetchone()
        conn.close()

        if not row:
            return {
                "full_name": self.current_user.name or "",
                "address": "14 Birch Street, Northbridge",
                "phone": self.current_user.phone or "12025550101",
                "backup_numbers": ["12025550111"],
                "email": self.current_user.email or "",
                "backup_addresses": ["22 Elm Street, Northbridge"],
                "country": "United States",
                "city": "Northbridge",
                "responder_category": getattr(self.current_user, "responder_category", "") or "Medical",
                "responder_role": "",
                "work_position": "Paramedic" if getattr(self.current_user, "responder_category", "") == "Medical" else self.current_user.role.title(),
                "extra_json": {},
            }

        backup_numbers = json.loads(row[4]) if row[4] else []
        backup_addresses = json.loads(row[6]) if row[6] else []
        extra_json = json.loads(row[12]) if row[12] else {}

        return {
            "full_name": row[1] or self.current_user.name,
            "address": row[2] or "14 Birch Street, Northbridge",
            "phone": row[3] or self.current_user.phone,
            "backup_numbers": backup_numbers or ["12025550111"],
            "email": row[5] or self.current_user.email,
            "backup_addresses": backup_addresses or ["22 Elm Street, Northbridge"],
            "country": row[7] or "United States",
            "city": row[8] or "Northbridge",
            "responder_category": row[9] or getattr(self.current_user, "responder_category", "Medical"),
            "responder_role": row[10] or "",
            "work_position": row[11] or ("Paramedic" if getattr(self.current_user, "responder_category", "") == "Medical" else self.current_user.role.title()),
            "extra_json": extra_json,
        }

    def _save_profile_data(self, data: dict):
        conn = self.db.get_connection()
        c = conn.cursor()
        c.execute("SELECT 1 FROM user_profiles WHERE user_id = ?", (self.current_user.id,))
        exists = c.fetchone() is not None

        b_num_json = json.dumps(data.get("backup_numbers", []))
        b_addr_json = json.dumps(data.get("backup_addresses", []))
        extra_json = json.dumps(data.get("extra_json", {}))

        if exists:
            c.execute("""
                UPDATE user_profiles
                SET full_name=?, address=?, phone=?, backup_numbers=?, email=?,
                    backup_addresses=?, country=?, city=?, responder_category=?,
                    responder_role=?, work_position=?, extra_json=?
                WHERE user_id=?
            """, (
                data.get("full_name", ""), data.get("address", ""), data.get("phone", ""),
                b_num_json, data.get("email", ""), b_addr_json,
                data.get("country", ""), data.get("city", ""), data.get("responder_category", ""),
                data.get("responder_role", ""), data.get("work_position", ""), extra_json,
                self.current_user.id
            ))
        else:
            c.execute("""
                INSERT INTO user_profiles (
                    user_id, full_name, address, phone, backup_numbers, email,
                    backup_addresses, country, city, responder_category,
                    responder_role, work_position, extra_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                self.current_user.id, data.get("full_name", ""), data.get("address", ""),
                data.get("phone", ""), b_num_json, data.get("email", ""),
                b_addr_json, data.get("country", ""), data.get("city", ""),
                data.get("responder_category", ""), data.get("responder_role", ""),
                data.get("work_position", ""), extra_json
            ))

        # Also update users table name and email
        c.execute("""
            UPDATE users SET name = ?, email = ?, phone = ? WHERE id = ?
        """, (data.get("full_name", ""), data.get("email", ""), data.get("phone", ""), self.current_user.id))

        conn.commit()
        conn.close()

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # ── Header ──────────────────────────────────────────────────────────
        header_row = QHBoxLayout()
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)

        title = QLabel("Profile")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel(f"Personal details for {self.current_user.name} · {self.current_user.id}")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        header_row.addLayout(title_lay)

        header_row.addStretch(1)

        save_btn = QPushButton("Save profile")
        save_btn.setFixedHeight(36)
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        save_btn.clicked.connect(self.save_profile)
        header_row.addWidget(save_btn)
        root_layout.addLayout(header_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 4, 0, 4)
        c_lay.setSpacing(14)

        # ── Avatar Row ───────────────────────────────────────────────────────
        avatar_row = QHBoxLayout()
        avatar_row.setSpacing(14)

        initials = "".join([part[0].upper() for part in self.current_user.name.split() if part])[:2] or "U"
        self.avatar_lbl = QLabel(initials)
        self.avatar_lbl.setFixedSize(54, 54)
        self.avatar_lbl.setFont(QFont("Arial", 16, QFont.Bold))
        self.avatar_lbl.setAlignment(Qt.AlignCenter)
        self.avatar_lbl.setStyleSheet(f"""
            QLabel {{
                background-color: #3b0764;
                color: #ffffff;
                border: 2px solid {styles.COLOR_FOCUS};
                border-radius: 27px;
            }}
        """)
        avatar_row.addWidget(self.avatar_lbl)

        av_btn_lay = QVBoxLayout()
        av_btn_lay.setSpacing(2)
        choose_btn = QPushButton("Choose local avatar...")
        choose_btn.setFixedHeight(32)
        choose_btn.setFixedWidth(160)
        choose_btn.setCursor(Qt.PointingHandCursor)
        choose_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        choose_btn.clicked.connect(self._choose_avatar)
        av_btn_lay.addWidget(choose_btn)

        av_sub = QLabel("Local preview only. Avatar selection is not saved between sessions.")
        av_sub.setFont(QFont("Arial", 10))
        av_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        av_btn_lay.addWidget(av_sub)
        avatar_row.addLayout(av_btn_lay)

        avatar_row.addStretch(1)
        c_lay.addLayout(avatar_row)

        # ── Row 1 Cards: Contact Information | Location & Work ───────────────
        r1_lay = QHBoxLayout()
        r1_lay.setSpacing(14)

        # Card 1: Contact Information
        card_contact = QFrame()
        card_contact.setStyleSheet(styles.CARD_STYLE)
        cc_lay = QVBoxLayout(card_contact)
        cc_lay.setContentsMargins(18, 16, 18, 16)
        cc_lay.setSpacing(8)

        cc_title = QLabel("Contact information")
        cc_title.setFont(QFont("Arial", 13, QFont.Bold))
        cc_title.setStyleSheet("color: #ffffff;")
        cc_lay.addWidget(cc_title)

        cc_lay.addWidget(self._field_title("Full name"))
        self.fn_input = QLineEdit(self.profile_data.get("full_name", ""))
        self.fn_input.setFixedHeight(34)
        self.fn_input.setStyleSheet(styles.INPUT_STYLE)
        cc_lay.addWidget(self.fn_input)

        cc_lay.addWidget(self._field_title("Email"))
        self.em_input = QLineEdit(self.profile_data.get("email", ""))
        self.em_input.setFixedHeight(34)
        self.em_input.setStyleSheet(styles.INPUT_STYLE)
        cc_lay.addWidget(self.em_input)

        cc_lay.addWidget(self._field_title("Phone"))
        self.ph_input = QLineEdit(self.profile_data.get("phone", ""))
        self.ph_input.setFixedHeight(34)
        self.ph_input.setStyleSheet(styles.INPUT_STYLE)
        cc_lay.addWidget(self.ph_input)
        ph_hint = QLabel("Sample phone")
        ph_hint.setFont(QFont("Arial", 10))
        ph_hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        cc_lay.addWidget(ph_hint)

        cc_lay.addWidget(self._field_title("Address"))
        self.addr_input = QLineEdit(self.profile_data.get("address", ""))
        self.addr_input.setFixedHeight(34)
        self.addr_input.setStyleSheet(styles.INPUT_STYLE)
        cc_lay.addWidget(self.addr_input)

        cc_lay.addStretch(1)
        r1_lay.addWidget(card_contact, 1)

        # Card 2: Location & Work
        card_work = QFrame()
        card_work.setStyleSheet(styles.CARD_STYLE)
        cw_lay = QVBoxLayout(card_work)
        cw_lay.setContentsMargins(18, 16, 18, 16)
        cw_lay.setSpacing(8)

        cw_title = QLabel("Location & work")
        cw_title.setFont(QFont("Arial", 13, QFont.Bold))
        cw_title.setStyleSheet("color: #ffffff;")
        cw_lay.addWidget(cw_title)

        loc_grid = QHBoxLayout()
        loc_grid.setSpacing(10)
        c_box = QVBoxLayout()
        c_box.setSpacing(2)
        c_box.addWidget(self._field_title("Country"))
        self.country_input = QLineEdit(self.profile_data.get("country", "United States"))
        self.country_input.setFixedHeight(34)
        self.country_input.setStyleSheet(styles.INPUT_STYLE)
        c_box.addWidget(self.country_input)
        loc_grid.addLayout(c_box, 1)

        ci_box = QVBoxLayout()
        ci_box.setSpacing(2)
        ci_box.addWidget(self._field_title("City"))
        self.city_input = QLineEdit(self.profile_data.get("city", "Northbridge"))
        self.city_input.setFixedHeight(34)
        self.city_input.setStyleSheet(styles.INPUT_STYLE)
        ci_box.addWidget(self.city_input)
        loc_grid.addLayout(ci_box, 1)
        cw_lay.addLayout(loc_grid)

        cw_lay.addWidget(self._field_title("Work Position"))
        self.work_pos_input = QLineEdit(self.profile_data.get("work_position", ""))
        self.work_pos_input.setFixedHeight(34)
        self.work_pos_input.setStyleSheet(styles.INPUT_STYLE)
        cw_lay.addWidget(self.work_pos_input)

        cw_lay.addWidget(self._field_title("Account role"))
        self.role_ro = QLineEdit(self.current_user.role.title())
        self.role_ro.setReadOnly(True)
        self.role_ro.setEnabled(False)
        self.role_ro.setFixedHeight(34)
        self.role_ro.setStyleSheet(styles.INPUT_STYLE)
        cw_lay.addWidget(self.role_ro)
        r_hint = QLabel("Read-only · set at registration")
        r_hint.setFont(QFont("Arial", 10))
        r_hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        cw_lay.addWidget(r_hint)

        if self.current_user.role == "dispatcher":
            cw_lay.addWidget(self._field_title("Assigned department"))
            dept_val = getattr(self.current_user, "department", "") or "Unassigned"
            self.spec_ro = QLineEdit(dept_val)
            self.spec_ro.setReadOnly(True)
            self.spec_ro.setEnabled(False)
            self.spec_ro.setFixedHeight(34)
            self.spec_ro.setStyleSheet(styles.INPUT_STYLE)
            cw_lay.addWidget(self.spec_ro)
            sp_hint = QLabel("Read-only · managed by system administrator")
            sp_hint.setFont(QFont("Arial", 10))
            sp_hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            cw_lay.addWidget(sp_hint)
        else:
            cw_lay.addWidget(self._field_title("Responder specialization"))
            spec_val = self.profile_data.get("responder_category", "") or "Medical"
            self.spec_ro = QLineEdit(spec_val)
            self.spec_ro.setReadOnly(True)
            self.spec_ro.setEnabled(False)
            self.spec_ro.setFixedHeight(34)
            self.spec_ro.setStyleSheet(styles.INPUT_STYLE)
            cw_lay.addWidget(self.spec_ro)
            sp_hint = QLabel("Read-only · set at registration")
            sp_hint.setFont(QFont("Arial", 10))
            sp_hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            cw_lay.addWidget(sp_hint)

        cw_lay.addStretch(1)
        r1_lay.addWidget(card_work, 1)

        c_lay.addLayout(r1_lay)

        # ── Row 2 Cards: Backup phone numbers | Backup addresses ─────────────
        r2_lay = QHBoxLayout()
        r2_lay.setSpacing(14)

        # Card 3: Backup Phones
        card_phones = QFrame()
        card_phones.setStyleSheet(styles.CARD_STYLE)
        self.cph_lay = QVBoxLayout(card_phones)
        self.cph_lay.setContentsMargins(18, 16, 18, 16)
        self.cph_lay.setSpacing(8)

        cp_title = QLabel("Backup phone numbers")
        cp_title.setFont(QFont("Arial", 13, QFont.Bold))
        cp_title.setStyleSheet("color: #ffffff;")
        self.cph_lay.addWidget(cp_title)

        self.phone_items_lay = QVBoxLayout()
        self.phone_items_lay.setSpacing(6)
        self.cph_lay.addLayout(self.phone_items_lay)

        add_p_btn = QPushButton("Add phone")
        add_p_btn.setFixedHeight(32)
        add_p_btn.setFixedWidth(110)
        add_p_btn.setCursor(Qt.PointingHandCursor)
        add_p_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        add_p_btn.clicked.connect(lambda: self._add_backup_phone(""))
        self.cph_lay.addWidget(add_p_btn)
        self.cph_lay.addStretch(1)
        r2_lay.addWidget(card_phones, 1)

        # Card 4: Backup Addresses
        card_addrs = QFrame()
        card_addrs.setStyleSheet(styles.CARD_STYLE)
        self.caddr_lay = QVBoxLayout(card_addrs)
        self.caddr_lay.setContentsMargins(18, 16, 18, 16)
        self.caddr_lay.setSpacing(8)

        ca_title = QLabel("Backup addresses")
        ca_title.setFont(QFont("Arial", 13, QFont.Bold))
        ca_title.setStyleSheet("color: #ffffff;")
        self.caddr_lay.addWidget(ca_title)

        self.addr_items_lay = QVBoxLayout()
        self.addr_items_lay.setSpacing(6)
        self.caddr_lay.addLayout(self.addr_items_lay)

        add_a_btn = QPushButton("Add address")
        add_a_btn.setFixedHeight(32)
        add_a_btn.setFixedWidth(110)
        add_a_btn.setCursor(Qt.PointingHandCursor)
        add_a_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        add_a_btn.clicked.connect(lambda: self._add_backup_address(""))
        self.caddr_lay.addWidget(add_a_btn)
        self.caddr_lay.addStretch(1)
        r2_lay.addWidget(card_addrs, 1)

        c_lay.addLayout(r2_lay)

        # ── Password Callout & Disabled Button ───────────────────────────────
        pwd_box = QFrame()
        pwd_box.setStyleSheet(styles.CALLOUT_STYLE)
        pb_lay = QVBoxLayout(pwd_box)
        pb_lay.setContentsMargins(14, 12, 14, 12)
        pb_lay.setSpacing(4)
        pbt = QLabel("ⓘ  Password change unavailable")
        pbt.setFont(QFont("Arial", 11, QFont.Bold))
        pbt.setStyleSheet("color: #d4b4e6;")
        pb_lay.addWidget(pbt)

        pbb = QLabel("The current version provides an informational message only; there is no working password update form.")
        pbb.setFont(QFont("Arial", 11))
        pbb.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY};")
        pb_lay.addWidget(pbb)
        c_lay.addWidget(pwd_box)

        pwd_btn = QPushButton("Change password · unavailable")
        pwd_btn.setFixedHeight(34)
        pwd_btn.setFixedWidth(220)
        pwd_btn.setEnabled(False)
        pwd_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        c_lay.addWidget(pwd_btn)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, 1)

        # Populate backup entries
        for p in self.profile_data.get("backup_numbers", []):
            self._add_backup_phone(p)
        for a in self.profile_data.get("backup_addresses", []):
            self._add_backup_address(a)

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

    def _field_title(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setFont(QFont("Arial", 11))
        lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        return lbl

    def _add_backup_phone(self, val: str = ""):
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        inp = QLineEdit(val)
        inp.setPlaceholderText("Backup phone number")
        inp.setFixedHeight(34)
        inp.setStyleSheet(styles.INPUT_STYLE)
        lay.addWidget(inp, 1)

        rem_btn = QPushButton("Remove")
        rem_btn.setFixedHeight(34)
        rem_btn.setCursor(Qt.PointingHandCursor)
        rem_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        rem_btn.clicked.connect(lambda: self._remove_backup_phone(row, inp))
        lay.addWidget(rem_btn)

        self.phone_items_lay.addWidget(row)
        self.backup_phone_inputs.append((row, inp))

    def _remove_backup_phone(self, row, inp):
        if (row, inp) in self.backup_phone_inputs:
            self.backup_phone_inputs.remove((row, inp))
            row.deleteLater()

    def _add_backup_address(self, val: str = ""):
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        inp = QLineEdit(val)
        inp.setPlaceholderText("Backup address")
        inp.setFixedHeight(34)
        inp.setStyleSheet(styles.INPUT_STYLE)
        lay.addWidget(inp, 1)

        rem_btn = QPushButton("Remove")
        rem_btn.setFixedHeight(34)
        rem_btn.setCursor(Qt.PointingHandCursor)
        rem_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        rem_btn.clicked.connect(lambda: self._remove_backup_address(row, inp))
        lay.addWidget(rem_btn)

        self.addr_items_lay.addWidget(row)
        self.backup_address_inputs.append((row, inp))

    def _remove_backup_address(self, row, inp):
        if (row, inp) in self.backup_address_inputs:
            self.backup_address_inputs.remove((row, inp))
            row.deleteLater()

    def _choose_avatar(self):
        fpath, _ = QFileDialog.getOpenFileName(self, "Choose Avatar", "", "Images (*.png *.jpg *.jpeg)")
        if fpath:
            pm = QPixmap(fpath)
            if not pm.isNull():
                pm = pm.scaled(54, 54, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                self.avatar_lbl.setPixmap(pm)

    def save_profile(self):
        fn = self.fn_input.text().strip()
        em = self.em_input.text().strip()
        ph = self.ph_input.text().strip()
        ad = self.addr_input.text().strip()

        if not fn or not em:
            QMessageBox.warning(self, "Required Fields", "Full name and email are required.")
            return

        phones = [inp.text().strip() for _, inp in self.backup_phone_inputs if inp.text().strip()]
        addrs = [inp.text().strip() for _, inp in self.backup_address_inputs if inp.text().strip()]

        data = {
            "full_name": fn,
            "email": em,
            "phone": ph,
            "address": ad,
            "country": self.country_input.text().strip(),
            "city": self.city_input.text().strip(),
            "work_position": self.work_pos_input.text().strip(),
            "responder_category": getattr(self.current_user, "responder_category", ""),
            "backup_numbers": phones,
            "backup_addresses": addrs,
        }
        self._save_profile_data(data)
        self.current_user.name = fn
        self.current_user.email = em
        self.current_user.phone = ph

        dlg = FeedbackAlert(
            title="Profile updated",
            message="Your profile details have been saved to the local database.",
            is_error=False,
            parent=self
        )
        dlg.exec_()
