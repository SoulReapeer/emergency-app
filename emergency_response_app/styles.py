# styles.py
"""
Central design system and theme styles for ERS (Emergency Response System).
Dark-only foundation matching Figma specifications and UI Kit.
"""

# Core color tokens
COLOR_BG_MAIN = '#1e1b24'          # Main background
COLOR_BG_SIDEBAR = '#19171d'       # Sidebar background
COLOR_BG_CARD = '#2a163b'          # Violet-purple container card
COLOR_BG_CARD_ALT = '#231433'      # Secondary card / callout
COLOR_BG_INPUT = '#211e25'         # Inputs & form fields
COLOR_SURFACE = '#26222c'          # Surface controls
COLOR_PURPLE_PRIMARY = '#581c87'   # Primary purple (actions)
COLOR_PURPLE_HOVER = '#6b21a8'     # Primary purple hover
COLOR_PURPLE_PRESSED = '#3b0764'   # Primary purple pressed
COLOR_SECONDARY_BTN = '#28242e'    # Secondary button bg
COLOR_SECONDARY_HOVER = '#342f3c'  # Secondary button hover
COLOR_SECONDARY_PRESSED = '#1e1b23'# Secondary button pressed
COLOR_BORDER = '#514a58'           # Control & card borders
COLOR_BORDER_SUBTLE = '#37313f'    # Subtle row & item borders
COLOR_TEXT_MAIN = '#f3f4f4'        # Primary high-contrast text
COLOR_TEXT_MUTED = '#a1a1aa'       # Secondary/helper text
COLOR_TEXT_SECONDARY = '#d4d4d8'   # Secondary heading text
COLOR_FOCUS = '#d4b4e6'            # Pale purple focus outline

# Priority & status colors
PRIORITY_COLORS = {
    'P1': {'bg': '#450a0a', 'fg': '#fca5a5', 'border': '#7f1d1d'},
    'P2': {'bg': '#431407', 'fg': '#fdba74', 'border': '#78350f'},
    'P3': {'bg': '#172554', 'fg': '#93c5fd', 'border': '#1e3a8a'},
    'P4': {'bg': '#052e16', 'fg': '#86efac', 'border': '#14532d'},
    'P5': {'bg': '#27272a', 'fg': '#a1a1aa', 'border': '#3f3f46'},
}

STATUS_COLORS = {
    'pending':  {'bg': '#451a03', 'fg': '#fde047', 'border': '#78350f'},
    'assigned': {'bg': '#172554', 'fg': '#93c5fd', 'border': '#1e3a8a'},
    'ongoing':  {'bg': '#164e63', 'fg': '#67e8f9', 'border': '#0e7490'},
    'solved':   {'bg': '#052e16', 'fg': '#86efac', 'border': '#14532d'},
    'available':{'bg': '#052e16', 'fg': '#86efac', 'border': '#14532d'},
    'busy':     {'bg': '#451a03', 'fg': '#fde047', 'border': '#78350f'},
}

# Pre-formatted button stylesheets
BUTTON_PRIMARY = f"""
    QPushButton {{
        background-color: {COLOR_PURPLE_PRIMARY};
        color: #ffffff;
        border: 1px solid {COLOR_PURPLE_HOVER};
        border-radius: 6px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 600;
        min-height: 20px;
    }}
    QPushButton:hover {{
        background-color: {COLOR_PURPLE_HOVER};
    }}
    QPushButton:pressed {{
        background-color: {COLOR_PURPLE_PRESSED};
    }}
    QPushButton:disabled {{
        background-color: #2e2637;
        color: #6b6473;
        border: 1px solid #3d3546;
    }}
"""

BUTTON_SECONDARY = f"""
    QPushButton {{
        background-color: {COLOR_SECONDARY_BTN};
        color: {COLOR_TEXT_MAIN};
        border: 1px solid {COLOR_BORDER};
        border-radius: 6px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 500;
        min-height: 20px;
    }}
    QPushButton:hover {{
        background-color: {COLOR_SECONDARY_HOVER};
        border-color: #6a6174;
    }}
    QPushButton:pressed {{
        background-color: {COLOR_SECONDARY_PRESSED};
    }}
    QPushButton:disabled {{
        background-color: #1e1b23;
        color: #554f5d;
        border-color: #37313f;
    }}
"""

BUTTON_DANGER = f"""
    QPushButton {{
        background-color: #450a0a;
        color: #fca5a5;
        border: 1px solid #7f1d1d;
        border-radius: 6px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 600;
        min-height: 20px;
    }}
    QPushButton:hover {{
        background-color: #7f1d1d;
        color: #ffffff;
    }}
    QPushButton:pressed {{
        background-color: #3b0707;
    }}
"""

BUTTON_SUCCESS = f"""
    QPushButton {{
        background-color: #052e16;
        color: #86efac;
        border: 1px solid #14532d;
        border-radius: 6px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 600;
        min-height: 20px;
    }}
    QPushButton:hover {{
        background-color: #14532d;
        color: #ffffff;
    }}
"""

INPUT_STYLE = f"""
    QLineEdit, QTextEdit, QPlainTextEdit {{
        background-color: {COLOR_BG_INPUT};
        color: {COLOR_TEXT_MAIN};
        border: 1px solid {COLOR_BORDER};
        border-radius: 6px;
        padding: 8px 12px;
        font-size: 13px;
        selection-background-color: {COLOR_PURPLE_PRIMARY};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
        border: 2px solid {COLOR_FOCUS};
        background-color: #25212a;
    }}
    QLineEdit:disabled, QTextEdit:disabled {{
        background-color: #1a171f;
        color: #6b6473;
        border-color: #37313f;
    }}
"""

COMBO_STYLE = f"""
    QComboBox {{
        background-color: {COLOR_BG_INPUT};
        color: {COLOR_TEXT_MAIN};
        border: 1px solid {COLOR_BORDER};
        border-radius: 6px;
        padding: 6px 12px;
        font-size: 13px;
        min-height: 22px;
    }}
    QComboBox:focus {{
        border: 2px solid {COLOR_FOCUS};
    }}
    QComboBox::drop-down {{
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 24px;
        border-left: none;
    }}
    QComboBox QAbstractItemView {{
        background-color: #24202b;
        color: {COLOR_TEXT_MAIN};
        border: 1px solid {COLOR_BORDER};
        selection-background-color: {COLOR_PURPLE_PRIMARY};
        selection-color: #ffffff;
        padding: 4px;
        outline: none;
    }}
"""

CARD_STYLE = f"""
    QFrame {{
        background-color: {COLOR_BG_CARD};
        border: 1px solid {COLOR_BORDER_SUBTLE};
        border-radius: 8px;
        padding: 16px;
    }}
"""

CALLOUT_STYLE = f"""
    QFrame {{
        background-color: #23162f;
        border: 1px solid {COLOR_BORDER};
        border-radius: 8px;
        padding: 14px 16px;
    }}
"""

TABLE_STYLE = f"""
    QTableWidget, QTableView {{
        background-color: transparent;
        color: {COLOR_TEXT_MAIN};
        gridline-color: {COLOR_BORDER_SUBTLE};
        border: 1px solid {COLOR_BORDER_SUBTLE};
        border-radius: 6px;
        selection-background-color: #3b1847;
        selection-color: #ffffff;
        outline: none;
        font-size: 12px;
    }}
    QTableWidget::item, QTableView::item {{
        padding: 10px 8px;
        border-bottom: 1px solid {COLOR_BORDER_SUBTLE};
    }}
    QTableWidget::item:selected, QTableView::item:selected {{
        background-color: #3b1847;
        color: #ffffff;
    }}
    QHeaderView::section {{
        background-color: #301147;
        color: {COLOR_TEXT_MAIN};
        font-weight: 600;
        font-size: 12px;
        padding: 10px 8px;
        border: none;
        border-bottom: 1px solid {COLOR_BORDER};
    }}
    QHeaderView {{
        background-color: #301147;
        border: none;
    }}
    QScrollBar:vertical {{
        background: #1e1b24;
        width: 10px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        background: #514a58;
        min-height: 20px;
        border-radius: 5px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: #6a6174;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
"""

SCROLL_AREA_STYLE = f"""
    QScrollArea {{
        border: none;
        background: transparent;
    }}
    QScrollBar:vertical {{
        background: #1e1b24;
        width: 8px;
        border-radius: 4px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: #473f4e;
        border-radius: 4px;
        min-height: 20px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: #62586c;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
"""

def badge_style(bg: str, fg: str, border: str = None) -> str:
    """Returns CSS string for priority/status badges matching UI kit (radius: 4px, font-weight: 600)."""
    b_css = f"border: 1px solid {border};" if border else "border: none;"
    return f"""
        QLabel {{
            background-color: {bg};
            color: {fg};
            {b_css}
            border-radius: 4px;
            padding: 3px 8px;
            font-size: 11px;
            font-weight: 600;
        }}
    """

def priority_badge_style(priority: str) -> str:
    p = (priority or '').upper()
    info = PRIORITY_COLORS.get(p, PRIORITY_COLORS['P5'])
    return badge_style(info['bg'], info['fg'], info['border'])

def status_badge_style(status: str) -> str:
    s = (status or '').lower()
    info = STATUS_COLORS.get(s, {'bg': '#27272a', 'fg': '#a1a1aa', 'border': '#3f3f46'})
    return badge_style(info['bg'], info['fg'], info['border'])

def availability_badge_style(status: str) -> str:
    s = (status or '').lower()
    if s in ('available', 'active'):
        return badge_style('#052e16', '#86efac', '#14532d')
    return badge_style('#451a03', '#fde047', '#78350f')


# ─────────────────────────────────────────────────────────────────────────────
# Backward compatibility STYLES dictionary for existing views
# ─────────────────────────────────────────────────────────────────────────────
DARK_STYLES = {
    'is_dark': True,
    'primary_color': COLOR_PURPLE_PRIMARY,
    'secondary_color': COLOR_SECONDARY_BTN,
    'accent_color': COLOR_FOCUS,
    'success_color': '#14532d',
    'warning_color': '#78350f',
    'danger_color': '#7f1d1d',
    'light_color': '#2a163b',
    'dark_color': COLOR_BG_MAIN,

    'bg_main': COLOR_BG_MAIN,
    'bg_card': COLOR_BG_CARD,
    'bg_input': COLOR_BG_INPUT,
    'border': COLOR_BORDER,
    'text_main': COLOR_TEXT_MAIN,
    'text_muted': COLOR_TEXT_MUTED,

    'sidebar_bg': COLOR_BG_SIDEBAR,
    'sidebar_header': '#19171d',
    'sidebar_hover': '#2a163b',
    'sidebar_border': COLOR_PURPLE_PRIMARY,

    'feedback_bg': '#23162f',

    'button_style': BUTTON_PRIMARY,
    'secondary_button_style': BUTTON_SECONDARY,
    'danger_button_style': BUTTON_DANGER,
    'success_button_style': BUTTON_SUCCESS,
    'card_style': CARD_STYLE,

    'status_pending': "background-color: #451a03; color: #fde047; padding: 3px 8px; border-radius: 4px; font-weight: 600; border: 1px solid #78350f;",
    'status_ongoing': "background-color: #164e63; color: #67e8f9; padding: 3px 8px; border-radius: 4px; font-weight: 600; border: 1px solid #0e7490;",
    'status_solved':  "background-color: #052e16; color: #86efac; padding: 3px 8px; border-radius: 4px; font-weight: 600; border: 1px solid #14532d;",
    'status_assigned': "background-color: #172554; color: #93c5fd; padding: 3px 8px; border-radius: 4px; font-weight: 600; border: 1px solid #1e3a8a;",

    'severity_low':    "background-color: #052e16; color: #86efac; padding: 3px 8px; border-radius: 4px; font-weight: 600;",
    'severity_medium': "background-color: #431407; color: #fdba74; padding: 3px 8px; border-radius: 4px; font-weight: 600;",
    'severity_high':   "background-color: #450a0a; color: #fca5a5; padding: 3px 8px; border-radius: 4px; font-weight: 600;",
}

LIGHT_STYLES = DARK_STYLES  # Strict Dark-Only requirement per UI Kit & ERS-UI_UX.md

class ThemeManager:
    def __init__(self):
        self._dark = True
        self._listeners = []

    @property
    def STYLES(self):
        return DARK_STYLES

    @property
    def is_dark(self):
        return True

    def toggle(self):
        # Dark-only per specification; no-op
        pass

    def register(self, callback):
        if callback not in self._listeners:
            self._listeners.append(callback)

    def unregister(self, callback):
        if callback in self._listeners:
            self._listeners.remove(callback)

theme = ThemeManager()
STYLES = DARK_STYLES
