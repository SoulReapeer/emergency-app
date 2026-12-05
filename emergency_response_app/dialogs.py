# dialogs.py
"""
Custom dialogs for ERS matching Figma confirmation & feedback specifications (Screenshot 21).
"""
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QWidget
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
import styles


class ConfirmationDialog(QDialog):
    """Figma styled confirmation dialog (Logout, Solve, Assign, etc.)."""

    def __init__(self, title: str, heading: str, body: str, 
                 confirm_label: str = "Confirm", cancel_label: str = "Cancel",
                 confirm_primary: bool = True, is_danger: bool = False,
                 subtext: str = "", badge_flow: tuple = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedWidth(460)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {styles.COLOR_BG_CARD};
                border: 1px solid {styles.COLOR_BORDER};
                border-radius: 10px;
            }}
        """)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        if title:
            sec_lbl = QLabel(title.upper())
            sec_lbl.setFont(QFont("Arial", 10, QFont.Bold))
            sec_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; letter-spacing: 0.5px;")
            layout.addWidget(sec_lbl)

        head_lbl = QLabel(heading)
        head_lbl.setFont(QFont("Arial", 16, QFont.Bold))
        head_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        layout.addWidget(head_lbl)

        body_lbl = QLabel(body)
        body_lbl.setFont(QFont("Arial", 12))
        body_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_SECONDARY}; line-height: 1.4;")
        body_lbl.setWordWrap(True)
        layout.addWidget(body_lbl)

        if badge_flow:
            # (e.g. ('Ongoing', 'Solved'))
            flow_lay = QHBoxLayout()
            flow_lay.setSpacing(8)
            b1 = QLabel(badge_flow[0])
            b1.setStyleSheet(styles.status_badge_style(badge_flow[0]))
            arr = QLabel("→")
            arr.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED}; font-size: 14px;")
            b2 = QLabel(badge_flow[1])
            b2.setStyleSheet(styles.status_badge_style(badge_flow[1]))
            flow_lay.addWidget(b1)
            flow_lay.addWidget(arr)
            flow_lay.addWidget(b2)
            flow_lay.addStretch(1)
            layout.addLayout(flow_lay)

        if subtext:
            sub_lbl = QLabel(subtext)
            sub_lbl.setFont(QFont("Arial", 11))
            sub_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
            layout.addWidget(sub_lbl)

        layout.addSpacing(6)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        cancel_btn = QPushButton(cancel_label)
        cancel_btn.setFixedHeight(36)
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        confirm_btn = QPushButton(confirm_label)
        confirm_btn.setFixedHeight(36)
        confirm_btn.setCursor(Qt.PointingHandCursor)
        if is_danger:
            confirm_btn.setStyleSheet(styles.BUTTON_DANGER)
        elif confirm_primary:
            confirm_btn.setStyleSheet(styles.BUTTON_PRIMARY)
        else:
            confirm_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        confirm_btn.clicked.connect(self.accept)
        btn_row.addWidget(confirm_btn)

        layout.addLayout(btn_row)


class FeedbackAlert(QDialog):
    """Figma styled feedback / alert popup dialog (Success, Error)."""

    def __init__(self, title: str, message: str, is_error: bool = False, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Alert" if is_error else "Notice")
        self.setFixedWidth(440)
        bg = "#3b1111" if is_error else "#0d2818"
        bdr = "#7f1d1d" if is_error else "#14532d"
        fg_title = "#fca5a5" if is_error else "#86efac"
        fg_msg = "#fecaca" if is_error else "#bbf7d0"

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg};
                border: 1px solid {bdr};
                border-radius: 8px;
            }}
        """)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        icon = "ⓘ" if is_error else "✓"
        t_lbl = QLabel(f"{icon}  {title}")
        t_lbl.setFont(QFont("Arial", 14, QFont.Bold))
        t_lbl.setStyleSheet(f"color: {fg_title};")
        layout.addWidget(t_lbl)

        m_lbl = QLabel(message)
        m_lbl.setFont(QFont("Arial", 12))
        m_lbl.setStyleSheet(f"color: {fg_msg}; line-height: 1.4;")
        m_lbl.setWordWrap(True)
        layout.addWidget(m_lbl)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        close_btn = QPushButton("Close")
        close_btn.setFixedHeight(34)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(styles.BUTTON_SECONDARY)
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)
