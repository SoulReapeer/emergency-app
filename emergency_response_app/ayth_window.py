# auth_window.py
import os
import re
import uuid
import hashlib
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox, QFrame,
    QComboBox, QStackedWidget, QGridLayout, QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QIcon

from database import Database
from models import User
import styles

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.path.join(BASE_DIR, "icons")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def validate_password(password: str) -> bool:
    """Validate that password is at least 8 chars, has upper+lower and a special char."""
    if len(password) < 8:
        return False
    if not re.search(r"[A-Z]", password):
        return False
    if not re.search(r"[a-z]", password):
        return False
    if not re.search(r"[^A-Za-z0-9]", password):
        return False
    return True


class AuthWindow(QWidget):
    """Main authentication window with unified split-panel Figma layout."""

    login_success = pyqtSignal(object)  # Emits User instance

    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("ERS — Account access")
        self.resize(1180, 780)
        self.setMinimumSize(960, 640)
        self.setStyleSheet(f"background-color: {styles.COLOR_BG_MAIN};")

        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ── Left Purple Branding Panel (Screenshots 17, 18, 19) ─────────────
        left_panel = QFrame()
        left_panel.setFixedWidth(340)
        left_panel.setStyleSheet(f"""
            QFrame {{
                background-color: #240a38;
                border-right: 1px solid #3d145c;
            }}
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(36, 44, 36, 44)
        left_layout.setSpacing(0)

        logo_title = QLabel("ERS")
        logo_title.setFont(QFont("Arial", 28, QFont.Bold))
        logo_title.setStyleSheet("color: #ffffff;")

        app_name = QLabel("Emergency Response\nSystem")
        app_name.setFont(QFont("Arial", 16, QFont.Bold))
        app_name.setStyleSheet("color: #ffffff; line-height: 1.2;")
        app_name.setContentsMargins(0, 16, 0, 0)

        tagline = QLabel("One workspace for reporting,\nresponse and administrative\noversight.")
        tagline.setFont(QFont("Arial", 12))
        tagline.setStyleSheet("color: #d4b4e6; line-height: 1.4;")
        tagline.setContentsMargins(0, 16, 0, 0)

        left_layout.addWidget(logo_title)
        left_layout.addWidget(app_name)
        left_layout.addWidget(tagline)
        left_layout.addStretch(1)

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #481d6e;")
        left_layout.addWidget(sep)

        bottom_info = QLabel()
        bottom_info.setFont(QFont("Arial", 11))
        bottom_info.setStyleSheet("color: #c4a0d8; line-height: 1.4;")
        bottom_info.setContentsMargins(0, 18, 0, 0)
        left_layout.addWidget(bottom_info)

        specimen_label = QLabel()
        specimen_label.setFont(QFont("Arial", 11))
        specimen_label.setStyleSheet("color: #8b749f;")
        specimen_label.setContentsMargins(0, 12, 0, 0)
        left_layout.addWidget(specimen_label)

        root_layout.addWidget(left_panel)

        # ── Right Stacked Forms Panel ───────────────────────────────────────
        self.stack = QStackedWidget()
        self.stack.setStyleSheet(f"background-color: {styles.COLOR_BG_MAIN};")

        self.login_view = self._create_login_view()
        self.register_view = self._create_register_view()
        self.recovery_view = self._create_recovery_view()

        self.stack.addWidget(self.login_view)      # 0
        self.stack.addWidget(self.register_view)   # 1
        self.stack.addWidget(self.recovery_view)   # 2

        root_layout.addWidget(self.stack, 1)

    # ─────────────────────────────────────────────────────────────────────────
    # 1. Login View
    # ─────────────────────────────────────────────────────────────────────────
    def _create_login_view(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(56, 48, 56, 48)
        layout.setSpacing(18)

        # Title
        title = QLabel("Log in to ERS")
        title.setFont(QFont("Arial", 22, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(title)

        sub = QLabel("Enter your account credentials to open your role's workspace.")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-bottom: 12px;")
        layout.addWidget(sub)

        # Username
        u_lbl = QLabel("Username")
        u_lbl.setFont(QFont("Arial", 12, QFont.DemiBold))
        u_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(u_lbl)

        self.login_username = QLineEdit()
        self.login_username.setPlaceholderText("Enter username")
        self.login_username.setFixedHeight(38)
        self.login_username.setStyleSheet(styles.INPUT_STYLE)
        self.login_username.returnPressed.connect(self.handle_login)
        layout.addWidget(self.login_username)

        # Password
        p_lbl = QLabel("Password")
        p_lbl.setFont(QFont("Arial", 12, QFont.DemiBold))
        p_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(p_lbl)

        pass_row = QHBoxLayout()
        pass_row.setSpacing(6)

        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText("Enter password")
        self.login_password.setEchoMode(QLineEdit.Password)
        self.login_password.setFixedHeight(38)
        self.login_password.setStyleSheet(styles.INPUT_STYLE)
        self.login_password.returnPressed.connect(self.handle_login)
        pass_row.addWidget(self.login_password, 1)

        self.show_pass_btn = QPushButton()
        self.show_pass_btn.setCheckable(True)
        self.show_pass_btn.setFixedSize(38, 38)
        self.show_pass_btn.setCursor(Qt.PointingHandCursor)
        self.show_pass_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {styles.COLOR_SECONDARY_BTN};
                border: 1px solid {styles.COLOR_BORDER};
                border-radius: 6px;
            }}
            QPushButton:hover {{
                background-color: {styles.COLOR_SECONDARY_HOVER};
            }}
        """)
        eye_path = os.path.join(ICON_DIR, "eye.png")
        if os.path.exists(eye_path):
            self.show_pass_btn.setIcon(QIcon(eye_path))
        self.show_pass_btn.clicked.connect(self.toggle_password_visibility)
        pass_row.addWidget(self.show_pass_btn)
        layout.addLayout(pass_row)

        hint = QLabel()
        hint.setFont(QFont("Arial", 11))
        hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-bottom: 8px;")
        layout.addWidget(hint)

        # Primary Action
        login_btn = QPushButton("Log in")
        login_btn.setFixedHeight(38)
        login_btn.setCursor(Qt.PointingHandCursor)
        login_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        login_btn.clicked.connect(self.handle_login)
        layout.addWidget(login_btn)

        # Secondary Actions
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        reg_btn = QPushButton("Register account")
        reg_btn.setFixedHeight(36)
        reg_btn.setCursor(Qt.PointingHandCursor)
        reg_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        reg_btn.clicked.connect(lambda: self.switch_view(1))
        btn_row.addWidget(reg_btn)

        rec_btn = QPushButton("Password recovery")
        rec_btn.setFixedHeight(36)
        rec_btn.setCursor(Qt.PointingHandCursor)
        rec_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        rec_btn.clicked.connect(lambda: self.switch_view(2))
        btn_row.addWidget(rec_btn)

        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        layout.addStretch(1)

        # Footer note
        footer = QLabel()
        footer.setFont(QFont("Arial", 11))
        footer.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; line-height: 1.4;")
        layout.addWidget(footer)

        return widget

    # ─────────────────────────────────────────────────────────────────────────
    # 2. Register View (Screenshot 18)
    # ─────────────────────────────────────────────────────────────────────────
    def _create_register_view(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(56, 40, 56, 40)
        layout.setSpacing(14)

        title = QLabel("Register account")
        title.setFont(QFont("Arial", 22, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(title)

        sub = QLabel("Complete your details and choose an account role.")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-bottom: 4px;")
        layout.addWidget(sub)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(10)

        # Row 0: Full name | Username
        fn_lbl = QLabel("Full name *")
        fn_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        fn_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        grid.addWidget(fn_lbl, 0, 0)

        un_lbl = QLabel("Username *")
        un_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        un_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        grid.addWidget(un_lbl, 0, 1)

        self.reg_name = QLineEdit()
        self.reg_name.setPlaceholderText("Legal full name")
        self.reg_name.setFixedHeight(36)
        self.reg_name.setStyleSheet(styles.INPUT_STYLE)
        grid.addWidget(self.reg_name, 1, 0)

        self.reg_username = QLineEdit()
        self.reg_username.setPlaceholderText("Desired username")
        self.reg_username.setFixedHeight(36)
        self.reg_username.setStyleSheet(styles.INPUT_STYLE)
        grid.addWidget(self.reg_username, 1, 1)

        # Row 2: Email | Phone
        em_lbl = QLabel("Email *")
        em_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        em_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        grid.addWidget(em_lbl, 2, 0)

        ph_lbl = QLabel("Phone *")
        ph_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        ph_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        grid.addWidget(ph_lbl, 2, 1)

        self.reg_email = QLineEdit()
        self.reg_email.setPlaceholderText("user@example.com")
        self.reg_email.setFixedHeight(36)
        self.reg_email.setStyleSheet(styles.INPUT_STYLE)
        grid.addWidget(self.reg_email, 3, 0)

        self.reg_phone = QLineEdit()
        self.reg_phone.setPlaceholderText("Numeric digits only · e.g. 12025550101")
        self.reg_phone.setFixedHeight(36)
        self.reg_phone.setStyleSheet(styles.INPUT_STYLE)
        grid.addWidget(self.reg_phone, 3, 1)

        # Row 4: Password | Confirm Password
        pw_lbl = QLabel("Password *")
        pw_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        pw_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        grid.addWidget(pw_lbl, 4, 0)

        cpw_lbl = QLabel("Confirm password *")
        cpw_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        cpw_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        grid.addWidget(cpw_lbl, 4, 1)

        self.reg_password = QLineEdit()
        self.reg_password.setPlaceholderText("Create password")
        self.reg_password.setEchoMode(QLineEdit.Password)
        self.reg_password.setFixedHeight(36)
        self.reg_password.setStyleSheet(styles.INPUT_STYLE)
        grid.addWidget(self.reg_password, 5, 0)

        self.reg_confirm_password = QLineEdit()
        self.reg_confirm_password.setPlaceholderText("Confirm password")
        self.reg_confirm_password.setEchoMode(QLineEdit.Password)
        self.reg_confirm_password.setFixedHeight(36)
        self.reg_confirm_password.setStyleSheet(styles.INPUT_STYLE)
        grid.addWidget(self.reg_confirm_password, 5, 1)

        layout.addLayout(grid)

        pw_hint = QLabel("At least 8 characters, with uppercase, lowercase and a special character. Passwords must match.")
        pw_hint.setFont(QFont("Arial", 11))
        pw_hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(pw_hint)

        # Role selection
        role_lbl = QLabel("Role *")
        role_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        role_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(role_lbl)

        self.reg_role = QComboBox()
        self.reg_role.addItems(["Admin", "Reporter", "Responder", "Dispatcher"])
        self.reg_role.setCurrentText("Reporter")
        self.reg_role.setFixedHeight(36)
        self.reg_role.setStyleSheet(styles.COMBO_STYLE)
        self.reg_role.currentTextChanged.connect(self._on_reg_role_changed)
        layout.addWidget(self.reg_role)

        role_sub = QLabel("Role options: Admin, Reporter, Responder, Dispatcher")
        role_sub.setFont(QFont("Arial", 11))
        role_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        layout.addWidget(role_sub)

        # Dispatcher department (shown only for dispatcher)
        self.disp_dept_container = QWidget()
        disp_lay = QVBoxLayout(self.disp_dept_container)
        disp_lay.setContentsMargins(0, 4, 0, 0)
        disp_lay.setSpacing(4)

        disp_lbl = QLabel("Department *")
        disp_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        disp_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        disp_lay.addWidget(disp_lbl)

        self.reg_disp_dept = QComboBox()
        self.reg_disp_dept.addItems(["Medical", "Fire & Rescue", "Police", "Disaster Management"])
        self.reg_disp_dept.setFixedHeight(36)
        self.reg_disp_dept.setStyleSheet(styles.COMBO_STYLE)
        disp_lay.addWidget(self.reg_disp_dept)

        disp_sub = QLabel("Shown only when Dispatcher is selected.")
        disp_sub.setFont(QFont("Arial", 11))
        disp_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        disp_lay.addWidget(disp_sub)

        self.disp_dept_container.setVisible(False)
        layout.addWidget(self.disp_dept_container)

        # Responder category (shown only for responder)
        self.cat_container = QWidget()
        cat_lay = QVBoxLayout(self.cat_container)
        cat_lay.setContentsMargins(0, 4, 0, 0)
        cat_lay.setSpacing(4)

        cat_lbl = QLabel("Responder category *")
        cat_lbl.setFont(QFont("Arial", 11, QFont.DemiBold))
        cat_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        cat_lay.addWidget(cat_lbl)

        self.reg_category = QComboBox()
        self.reg_category.addItems(["Medical", "Fire", "Police", "Traffic", "Hazardous Material", "Rescue"])
        self.reg_category.setFixedHeight(36)
        self.reg_category.setStyleSheet(styles.COMBO_STYLE)
        cat_lay.addWidget(self.reg_category)

        cat_sub = QLabel("Shown only when Responder is selected.")
        cat_sub.setFont(QFont("Arial", 11))
        cat_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        cat_lay.addWidget(cat_sub)

        self.cat_container.setVisible(False)
        layout.addWidget(self.cat_container)

        # Error banner (callout)
        self.reg_error_box = QFrame()
        self.reg_error_box.setStyleSheet("""
            QFrame {
                background-color: #3b1111;
                border: 1px solid #7f1d1d;
                border-radius: 6px;
                padding: 10px 14px;
            }
        """)
        err_lay = QVBoxLayout(self.reg_error_box)
        err_lay.setContentsMargins(12, 10, 12, 10)
        err_lay.setSpacing(2)

        self.reg_error_title = QLabel("ⓘ  Check your account details")
        self.reg_error_title.setFont(QFont("Arial", 11, QFont.Bold))
        self.reg_error_title.setStyleSheet("color: #fca5a5;")
        err_lay.addWidget(self.reg_error_title)

        self.reg_error_msg = QLabel("Please fix errors above before proceeding.")
        self.reg_error_msg.setFont(QFont("Arial", 11))
        self.reg_error_msg.setStyleSheet("color: #fecaca;")
        err_lay.addWidget(self.reg_error_msg)

        self.reg_error_box.setVisible(False)
        layout.addWidget(self.reg_error_box)

        layout.addStretch(1)

        # Action buttons
        act_row = QHBoxLayout()
        act_row.setSpacing(12)

        create_btn = QPushButton("Create account")
        create_btn.setFixedHeight(36)
        create_btn.setCursor(Qt.PointingHandCursor)
        create_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        create_btn.clicked.connect(self.handle_register)
        act_row.addWidget(create_btn)

        back_btn = QPushButton("Back to login")
        back_btn.setFixedHeight(36)
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        back_btn.clicked.connect(lambda: self.switch_view(0))
        act_row.addWidget(back_btn)

        act_row.addStretch(1)
        layout.addLayout(act_row)

        return widget

    def _on_reg_role_changed(self, role: str):
        self.cat_container.setVisible(role.lower() == "responder")
        self.disp_dept_container.setVisible(role.lower() == "dispatcher")

    # ─────────────────────────────────────────────────────────────────────────
    # 3. Password Recovery View (Screenshot 19)
    # ─────────────────────────────────────────────────────────────────────────
    def _create_recovery_view(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(56, 48, 56, 48)
        layout.setSpacing(18)

        title = QLabel("Password Recovery")
        title.setFont(QFont("Arial", 22, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(title)

        sub = QLabel("Verify your identity using the email and phone on your account.")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-bottom: 8px;")
        layout.addWidget(sub)

        em_lbl = QLabel("Registered email")
        em_lbl.setFont(QFont("Arial", 12, QFont.DemiBold))
        em_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(em_lbl)

        self.rec_email = QLineEdit()
        self.rec_email.setPlaceholderText("e.g. user@example.com")
        self.rec_email.setFixedHeight(38)
        self.rec_email.setStyleSheet(styles.INPUT_STYLE)
        layout.addWidget(self.rec_email)

        ph_lbl = QLabel("Registered phone")
        ph_lbl.setFont(QFont("Arial", 12, QFont.DemiBold))
        ph_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(ph_lbl)

        self.rec_phone = QLineEdit()
        self.rec_phone.setPlaceholderText("e.g. 12025550105")
        self.rec_phone.setFixedHeight(38)
        self.rec_phone.setStyleSheet(styles.INPUT_STYLE)
        layout.addWidget(self.rec_phone)

        hint = QLabel("Use your account's numeric phone number.")
        hint.setFont(QFont("Arial", 11))
        hint.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; margin-bottom: 6px;")
        layout.addWidget(hint)

        act_row = QHBoxLayout()
        act_row.setSpacing(12)

        ver_btn = QPushButton("Verify identity")
        ver_btn.setFixedHeight(38)
        ver_btn.setCursor(Qt.PointingHandCursor)
        ver_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        ver_btn.clicked.connect(self.handle_recovery)
        act_row.addWidget(ver_btn)

        back_btn = QPushButton("Back to login")
        back_btn.setFixedHeight(38)
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        back_btn.clicked.connect(lambda: self.switch_view(0))
        act_row.addWidget(back_btn)

        act_row.addStretch(1)
        layout.addLayout(act_row)

        # Result callout container
        self.rec_result_box = QFrame()
        self.rec_result_box.setStyleSheet("""
            QFrame {
                background-color: #0d2818;
                border: 1px solid #14532d;
                border-radius: 8px;
                padding: 14px 16px;
            }
        """)
        res_lay = QVBoxLayout(self.rec_result_box)
        res_lay.setContentsMargins(14, 12, 14, 12)
        res_lay.setSpacing(4)

        self.rec_result_title = QLabel("✓  Identity verified · sample outcome")
        self.rec_result_title.setFont(QFont("Arial", 12, QFont.Bold))
        self.rec_result_title.setStyleSheet("color: #86efac;")
        res_lay.addWidget(self.rec_result_title)

        self.rec_result_msg = QLabel(
            "Your email and phone match an account. Please contact your administrator for help accessing your account."
        )
        self.rec_result_msg.setFont(QFont("Arial", 11))
        self.rec_result_msg.setStyleSheet("color: #bbf7d0;")
        self.rec_result_msg.setWordWrap(True)
        res_lay.addWidget(self.rec_result_msg)

        self.rec_result_box.setVisible(False)
        layout.addWidget(self.rec_result_box)

        layout.addStretch(1)

        note = QLabel()
        note.setFont(QFont("Arial", 11))
        note.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; line-height: 1.4;")
        layout.addWidget(note)

        return widget

    def switch_view(self, idx: int):
        self.stack.setCurrentIndex(idx)
        if hasattr(self, "reg_error_box"):
            self.reg_error_box.setVisible(False)
        if hasattr(self, "rec_result_box"):
            self.rec_result_box.setVisible(False)

    # ─────────────────────────────────────────────────────────────────────────
    # Event Handlers & Business Logic
    # ─────────────────────────────────────────────────────────────────────────
    def toggle_password_visibility(self):
        if self.show_pass_btn.isChecked():
            self.login_password.setEchoMode(QLineEdit.Normal)
            off_path = os.path.join(ICON_DIR, "eye-off.png")
            if os.path.exists(off_path):
                self.show_pass_btn.setIcon(QIcon(off_path))
        else:
            self.login_password.setEchoMode(QLineEdit.Password)
            eye_path = os.path.join(ICON_DIR, "eye.png")
            if os.path.exists(eye_path):
                self.show_pass_btn.setIcon(QIcon(eye_path))

    def handle_login(self):
        username = self.login_username.text().strip()
        password = self.login_password.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "Login Error", "Please enter both username and password.")
            return

        user = self.db.get_user_by_username(username)
        if not user or user.password != hash_password(password):
            QMessageBox.warning(self, "Login Error", "Invalid username or password.")
            return

        # Check account deactivation
        if getattr(user, 'is_active', 1) == 0 or getattr(user, 'status', '').lower() == 'deactivated':
            QMessageBox.warning(
                self,
                "Account Deactivated",
                "This account has been deactivated. Please contact your system administrator."
            )
            return

        self.login_success.emit(user)
        self.close()

    def handle_register(self):
        name = self.reg_name.text().strip()
        username = self.reg_username.text().strip()
        email = self.reg_email.text().strip()
        phone = self.reg_phone.text().strip()
        password = self.reg_password.text()
        confirm_pw = self.reg_confirm_password.text()
        role = self.reg_role.currentText().lower()
        responder_category = self.reg_category.currentText() if role == "responder" else ""
        department = ""
        if role == "dispatcher":
            department = self.reg_disp_dept.currentText()
        elif role == "responder":
            from incident_data.departments import get_department_for_responder
            department = get_department_for_responder(responder_category)

        errors = []
        if not name:
            errors.append("Full name is required.")
        if not username:
            errors.append("Username is required.")
        if not email:
            errors.append("Email is required.")
        if not phone:
            errors.append("Phone number is required.")
        if not password:
            errors.append("Password is required.")
        elif password != confirm_pw:
            errors.append("Passwords do not match.")
        elif not validate_password(password):
            errors.append("Password does not meet complexity requirements (min 8 chars, uppercase, lowercase, special char).")

        if not errors:
            # Check DB uniqueness
            if self.db.get_user_by_username(username):
                errors.append("Username already exists. Choose another.")
            elif self.db.get_user_by_email(email):
                errors.append("Email is already registered.")

        if errors:
            self.reg_error_title.setText("ⓘ  Check your account details")
            self.reg_error_msg.setText("\n".join(errors))
            self.reg_error_box.setVisible(True)
            return

        # Success - create user
        new_id = f"{role[:4]}{str(uuid.uuid4())[:4]}"
        new_user = User(
            id=new_id,
            name=name,
            username=username,
            email=email,
            password=hash_password(password),
            role=role,
            phone=phone,
            responder_category=responder_category,
            department=department,
            is_active=1,
            status="available"
        )
        self.db.create_user(new_user)
        QMessageBox.information(self, "Account Created", f"Account for {username} was successfully created! You may now log in.")
        self.switch_view(0)
        self.login_username.setText(username)
        self.login_password.clear()

    def handle_recovery(self):
        email = self.rec_email.text().strip()
        phone = self.rec_phone.text().strip()

        if not email or not phone:
            QMessageBox.warning(self, "Recovery", "Please provide both registered email and registered phone number.")
            return

        user = self.db.get_user_by_email(email)
        # Check phone match
        if user and getattr(user, 'phone', '') and user.phone.replace('-', '').replace(' ', '') == phone.replace('-', '').replace(' ', ''):
            self.rec_result_box.setStyleSheet("""
                QFrame {
                    background-color: #0d2818;
                    border: 1px solid #14532d;
                    border-radius: 8px;
                    padding: 14px 16px;
                }
            """)
            self.rec_result_title.setText("✓  Identity verified · sample outcome")
            self.rec_result_title.setStyleSheet("color: #86efac;")
            self.rec_result_msg.setText(f"Identity verified for account '{user.username}'. Please contact your system administrator to reset or re-issue your credentials.")
            self.rec_result_msg.setStyleSheet("color: #bbf7d0;")
            self.rec_result_box.setVisible(True)
        else:
            self.rec_result_box.setStyleSheet("""
                QFrame {
                    background-color: #3b1111;
                    border: 1px solid #7f1d1d;
                    border-radius: 8px;
                    padding: 14px 16px;
                }
            """)
            self.rec_result_title.setText("ⓘ  Account not found")
            self.rec_result_title.setStyleSheet("color: #fca5a5;")
            self.rec_result_msg.setText("No account found matching this email and phone number combination.")
            self.rec_result_msg.setStyleSheet("color: #fecaca;")
            self.rec_result_box.setVisible(True)


# Backwards compatibility wrappers
class CreateAccountWindow(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.auth = AuthWindow()
        self.auth.switch_view(1)
        self.auth.show()

class PasswordRecoveryDialog(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.auth = AuthWindow()
        self.auth.switch_view(2)
        self.auth.show()
