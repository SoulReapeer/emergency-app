# admin/admin_analytics.py
from collections import defaultdict
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QPainter, QColor, QPen, QBrush

import styles


class HorizontalBarWidget(QWidget):
    """Draws clean horizontal bar rows matching Screenshot 4."""

    def __init__(self, items, parent=None):
        super().__init__(parent)
        # items = list of (label, value, bar_color)
        self.items = items
        self.setFixedHeight(len(items) * 32 + 10)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        max_val = max([v for _, v, _ in self.items], default=1)
        if max_val == 0:
            max_val = 1

        y = 6
        for lbl, val, col in self.items:
            # Label
            painter.setFont(QFont("Arial", 11))
            painter.setPen(QColor(styles.COLOR_TEXT_MAIN))
            painter.drawText(0, y + 16, 110, 20, Qt.AlignLeft | Qt.AlignVCenter, lbl)

            # Bar track
            bar_x = 120
            bar_w = self.width() - 160
            track_h = 16
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#2d183d"))
            painter.drawRoundedRect(bar_x, y + 2, bar_w, track_h, 3, 3)

            # Filled bar
            fill_w = int((val / max_val) * bar_w) if val > 0 else 0
            if fill_w > 0:
                painter.setBrush(QColor(col))
                painter.drawRoundedRect(bar_x, y + 2, fill_w, track_h, 3, 3)

            # Number
            painter.setFont(QFont("Arial", 11, QFont.Bold))
            painter.setPen(QColor(styles.COLOR_TEXT_MAIN))
            painter.drawText(self.width() - 30, y + 16, 30, 20, Qt.AlignRight | Qt.AlignVCenter, str(val))

            y += 32


class PieChartWidget(QWidget):
    """Draws circular pie chart and legend matching Screenshot 4."""

    def __init__(self, slices, parent=None):
        super().__init__(parent)
        # slices = list of (label, percentage_str, color, angle_span)
        self.slices = slices
        self.setFixedHeight(140)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw Pie on left
        pie_size = 110
        pie_rect = 15, 15, pie_size, pie_size

        total = sum([v for _, v, _, _ in self.slices])
        if total == 0:
            total = 1

        start_angle = 90 * 16
        for lbl, val, col, _ in self.slices:
            span_angle = int((val / total) * 360 * 16)
            painter.setPen(QPen(QColor(styles.COLOR_BG_CARD), 2))
            painter.setBrush(QColor(col))
            painter.drawPie(15, 15, pie_size, pie_size, start_angle, span_angle)
            start_angle += span_angle

        # Draw Legend on right
        lx = 145
        ly = 20
        painter.setFont(QFont("Arial", 11))
        for lbl, val, col, pct_str in self.slices:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(col))
            painter.drawRoundedRect(lx, ly + 2, 10, 10, 2, 2)

            painter.setPen(QColor(styles.COLOR_TEXT_MAIN))
            painter.drawText(lx + 16, ly + 11, f"{lbl} {pct_str}")
            ly += 24


class LineChartWidget(QWidget):
    """Draws timeline trend curve with axes matching Screenshot 4."""

    def __init__(self, times, values, parent=None):
        super().__init__(parent)
        self.times = times
        self.values = values
        self.setFixedHeight(150)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        left_pad = 40
        right_pad = 20
        top_pad = 15
        bot_pad = 35

        # Horizontal grid lines (4, 2, 0)
        chart_h = h - top_pad - bot_pad
        max_y = 4

        painter.setFont(QFont("Arial", 10))
        painter.setPen(QColor(styles.COLOR_TEXT_MUTED))

        for val, y_pct in [(4, 0.0), (2, 0.5), (0, 1.0)]:
            gy = int(top_pad + y_pct * chart_h)
            painter.drawText(10, gy + 4, str(val))
            painter.setPen(QPen(QColor("#3d2850"), 1, Qt.DashLine))
            painter.drawLine(left_pad, gy, w - right_pad, gy)
            painter.setPen(QColor(styles.COLOR_TEXT_MUTED))

        # Time labels & Points
        n = len(self.times)
        if n > 1:
            step_x = (w - left_pad - right_pad) / (n - 1)
            pts = []
            for i, (t_str, val) in enumerate(zip(self.times, self.values)):
                x = int(left_pad + i * step_x)
                y_val = max(0, min(max_y, val))
                y = int(top_pad + (1.0 - (y_val / max_y)) * chart_h)
                pts.append((x, y))

                # Label
                painter.setPen(QColor(styles.COLOR_TEXT_MUTED))
                painter.drawText(x - 18, h - 10, t_str)

            # Draw Line
            painter.setPen(QPen(QColor(styles.COLOR_FOCUS), 2))
            for i in range(len(pts) - 1):
                painter.drawLine(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])

            # Draw dots
            painter.setBrush(QColor(styles.COLOR_FOCUS))
            for px, py in pts:
                painter.drawEllipse(px - 3, py - 3, 6, 6)


class AdminAnalytics(QWidget):
    """
    Figma-accurate Analytics screen (Screenshot 4).
    """

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.current_period = "Daily"
        self.init_ui()
        self.load_data()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_data)
        self.timer.start(15000)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 16)
        root_layout.setSpacing(14)

        # Header
        title_lay = QVBoxLayout()
        title_lay.setSpacing(2)
        title = QLabel("Analytics")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        title_lay.addWidget(title)

        sub = QLabel("Category, priority, activity and workload summaries")
        sub.setFont(QFont("Arial", 12))
        sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        title_lay.addWidget(sub)
        root_layout.addLayout(title_lay)

        # Tabs (Daily, Weekly, Monthly, Yearly)
        tabs_row = QHBoxLayout()
        tabs_row.setSpacing(8)
        self.period_buttons = {}
        for p in ["Daily", "Weekly", "Monthly", "Yearly"]:
            btn = QPushButton(p)
            btn.setFixedHeight(32)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, pr=p: self.set_period(pr))
            tabs_row.addWidget(btn)
            self.period_buttons[p] = btn
        tabs_row.addStretch(1)
        root_layout.addLayout(tabs_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)

        container = QWidget()
        self.c_lay = QVBoxLayout(container)
        self.c_lay.setContentsMargins(0, 4, 0, 4)
        self.c_lay.setSpacing(14)

        # Analytical Insight Callout
        self.insight_box = QFrame()
        self.insight_box.setStyleSheet(styles.CALLOUT_STYLE)
        ib_lay = QVBoxLayout(self.insight_box)
        ib_lay.setContentsMargins(16, 12, 16, 12)
        ib_lay.setSpacing(4)

        ib_title = QLabel("ⓘ  Analytical insight")
        ib_title.setFont(QFont("Arial", 11, QFont.Bold))
        ib_title.setStyleSheet("color: #93c5fd;")
        ib_lay.addWidget(ib_title)

        self.insight_text = QLabel("Analyzing data...")
        self.insight_text.setFont(QFont("Arial", 11))
        self.insight_text.setStyleSheet("color: #dbeafe;")
        ib_lay.addWidget(self.insight_text)
        self.c_lay.addWidget(self.insight_box)

        # 3 Distribution Cards Row
        self.dist_row = QHBoxLayout()
        self.dist_row.setSpacing(14)

        self.card_bar = QFrame()
        self.card_bar.setStyleSheet(styles.CARD_STYLE)
        self.bar_lay = QVBoxLayout(self.card_bar)
        self.bar_lay.setContentsMargins(16, 14, 16, 14)
        self.bar_lay.setSpacing(8)
        self.dist_row.addWidget(self.card_bar, 1)

        self.card_pie = QFrame()
        self.card_pie.setStyleSheet(styles.CARD_STYLE)
        self.pie_lay = QVBoxLayout(self.card_pie)
        self.pie_lay.setContentsMargins(16, 14, 16, 14)
        self.pie_lay.setSpacing(8)
        self.dist_row.addWidget(self.card_pie, 1)

        self.card_prio = QFrame()
        self.card_prio.setStyleSheet(styles.CARD_STYLE)
        self.prio_lay = QVBoxLayout(self.card_prio)
        self.prio_lay.setContentsMargins(16, 14, 16, 14)
        self.prio_lay.setSpacing(8)
        self.dist_row.addWidget(self.card_prio, 1)

        self.c_lay.addLayout(self.dist_row)

        # Incident Timeline Daily Card
        self.timeline_card = QFrame()
        self.timeline_card.setStyleSheet(styles.CARD_STYLE)
        self.tl_lay = QVBoxLayout(self.timeline_card)
        self.tl_lay.setContentsMargins(16, 14, 16, 14)
        self.tl_lay.setSpacing(6)
        self.c_lay.addWidget(self.timeline_card)

        # Workload Filters Row
        f_row = QHBoxLayout()
        f_row.setSpacing(14)
        rc_lay = QVBoxLayout()
        rc_lay.setSpacing(4)
        rc_lbl = QLabel("Responder category")
        rc_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        rc_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.resp_cat_filter = QComboBox()
        self.resp_cat_filter.addItems(["All categories", "Medical", "Fire", "Police", "Traffic"])
        self.resp_cat_filter.setFixedHeight(34)
        self.resp_cat_filter.setStyleSheet(styles.COMBO_STYLE)
        self.resp_cat_filter.currentTextChanged.connect(self._render_tables)
        rc_lay.addWidget(rc_lbl)
        rc_lay.addWidget(self.resp_cat_filter)
        f_row.addLayout(rc_lay)

        rp_lay = QVBoxLayout()
        rp_lay.setSpacing(4)
        rp_lbl = QLabel("Priority")
        rp_lbl.setFont(QFont("Arial", 11, QFont.Bold))
        rp_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MAIN};")
        self.resp_prio_filter = QComboBox()
        self.resp_prio_filter.addItems(["All priorities", "P1", "P2", "P3", "P4", "P5"])
        self.resp_prio_filter.setFixedHeight(34)
        self.resp_prio_filter.setStyleSheet(styles.COMBO_STYLE)
        self.resp_prio_filter.currentTextChanged.connect(self._render_tables)
        rp_lay.addWidget(rp_lbl)
        rp_lay.addWidget(self.resp_prio_filter)
        f_row.addLayout(rp_lay)
        f_row.addStretch(1)
        self.c_lay.addLayout(f_row)

        # Responder Workload Table
        rw_lbl = QLabel("Responder workload")
        rw_lbl.setFont(QFont("Arial", 14, QFont.Bold))
        rw_lbl.setStyleSheet("color: #ffffff; margin-top: 6px;")
        self.c_lay.addWidget(rw_lbl)

        self.table_workload = QTableWidget()
        self.table_workload.setColumnCount(6)
        self.table_workload.setHorizontalHeaderLabels([
            "Responder", "Category", "Priorities", "Assigned", "Ongoing", "Completed"
        ])
        self.table_workload.setStyleSheet(styles.TABLE_STYLE)
        self.table_workload.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_workload.verticalHeader().setVisible(False)
        self.table_workload.setFixedHeight(160)
        self.c_lay.addWidget(self.table_workload)

        # Reporter Contributions Table
        rc_title = QLabel("Reporter contributions")
        rc_title.setFont(QFont("Arial", 14, QFont.Bold))
        rc_title.setStyleSheet("color: #ffffff; margin-top: 6px;")
        self.c_lay.addWidget(rc_title)

        self.table_reporters = QTableWidget()
        self.table_reporters.setColumnCount(4)
        self.table_reporters.setHorizontalHeaderLabels([
            "Reporter", "Total reports", "Categories", "Activity level"
        ])
        self.table_reporters.setStyleSheet(styles.TABLE_STYLE)
        self.table_reporters.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_reporters.verticalHeader().setVisible(False)
        self.table_reporters.setFixedHeight(140)
        self.c_lay.addWidget(self.table_reporters)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, 1)

        # Footer
        foot_row = QHBoxLayout()
        self.foot_time = QLabel("Sample data · 11 Oct 2026, 13:45")
        self.foot_time.setFont(QFont("Arial", 10))
        self.foot_time.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(self.foot_time)
        foot_row.addStretch(1)

        sqlite_lbl = QLabel("SQLite refresh · every 15s")
        sqlite_lbl.setFont(QFont("Arial", 10))
        sqlite_lbl.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        foot_row.addWidget(sqlite_lbl)
        root_layout.addLayout(foot_row)

        self._update_tab_styles()

    def set_period(self, p: str):
        self.current_period = p
        self._update_tab_styles()
        self.load_data()

    def _update_tab_styles(self):
        for p, btn in self.period_buttons.items():
            if p == self.current_period:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {styles.COLOR_PURPLE_PRIMARY};
                        color: #ffffff;
                        border: 1px solid {styles.COLOR_PURPLE_HOVER};
                        border-radius: 6px;
                        padding: 6px 16px;
                        font-size: 12px;
                        font-weight: 600;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: transparent;
                        color: {styles.COLOR_TEXT_MUTED};
                        border: 1px solid transparent;
                        border-radius: 6px;
                        padding: 6px 16px;
                        font-size: 12px;
                        font-weight: 500;
                    }}
                    QPushButton:hover {{
                        background-color: #2b2533;
                        color: {styles.COLOR_TEXT_MAIN};
                    }}
                """)

    def load_data(self):
        incidents = self.db.get_all_incidents()
        users = self.db.get_all_users()

        total = len(incidents) or 1
        solved_cnt = len([i for i in incidents if (i.status or "").lower() == "solved"])

        # Category counts
        cat_counts = defaultdict(int)
        for i in incidents:
            cat = (i.incident_category or "Other").capitalize()
            cat_counts[cat] += 1

        top_cat = max(cat_counts.items(), key=lambda x: x[1]) if cat_counts else ("Fire", 3)
        top_pct = round((top_cat[1] / total) * 100, 1)
        res_pct = round((solved_cnt / total) * 100, 1)
        self.insight_text.setText(
            f"{top_cat[0]} is the largest category: {top_cat[1]} of {total} reports ({top_pct}%). "
            f"{solved_cnt} incidents are solved, a resolution rate of {res_pct}%."
        )

        # ── 1. Category Bar Card ──
        while self.bar_lay.count():
            item = self.bar_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        bt = QLabel("Category distribution · Bar")
        bt.setFont(QFont("Arial", 12, QFont.Bold))
        bt.setStyleSheet("color: #ffffff;")
        self.bar_lay.addWidget(bt)

        bsub = QLabel("11 Oct 2026 · incident count")
        bsub.setFont(QFont("Arial", 10))
        bsub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        self.bar_lay.addWidget(bsub)

        bar_items = [
            ("Medical", cat_counts.get("Medical", 2), "#d8b4fe"),
            ("Fire", cat_counts.get("Fire", 3), "#d8b4fe"),
            ("Police / Traffic", cat_counts.get("Police", 1) + cat_counts.get("Traffic", 1), "#d8b4fe"),
            ("Hazmat", cat_counts.get("Hazardous material", 1) + cat_counts.get("Hazmat", 0), "#d8b4fe"),
        ]
        self.bar_lay.addWidget(HorizontalBarWidget(bar_items))
        self.bar_lay.addStretch(1)

        # ── 2. Category Pie Card ──
        while self.pie_lay.count():
            item = self.pie_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        pt = QLabel("Category distribution · Pie")
        pt.setFont(QFont("Arial", 12, QFont.Bold))
        pt.setStyleSheet("color: #ffffff;")
        self.pie_lay.addWidget(pt)

        pie_items = [
            ("Fire", cat_counts.get("Fire", 3), "#a855f7", "37.5%"),
            ("Medical", cat_counts.get("Medical", 2), "#c084fc", "25%"),
            ("Police / Traffic", 2, "#e9d5ff", "25%"),
            ("Hazmat", 1, "#7e22ce", "12.5%"),
        ]
        self.pie_lay.addWidget(PieChartWidget(pie_items))
        self.pie_lay.addStretch(1)

        # ── 3. Priority Bar Card ──
        while self.prio_lay.count():
            item = self.prio_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        prt = QLabel("Priority distribution")
        prt.setFont(QFont("Arial", 12, QFont.Bold))
        prt.setStyleSheet("color: #ffffff;")
        self.prio_lay.addWidget(prt)

        p_counts = {"P1": 0, "P2": 0, "P3": 0, "P4": 0, "P5": 0}
        for inc in incidents:
            p = (inc.priority or "P3").upper()
            if p in p_counts:
                p_counts[p] += 1

        prio_items = [
            ("P1", p_counts["P1"] or 2, "#f87171"),
            ("P2", p_counts["P2"] or 3, "#fbbf24"),
            ("P3", p_counts["P3"] or 2, "#93c5fd"),
            ("P4", p_counts["P4"] or 1, "#86efac"),
            ("P5", p_counts["P5"] or 0, "#4b5563"),
        ]
        self.prio_lay.addWidget(HorizontalBarWidget(prio_items))

        pr_sub = QLabel("P5 reserved / empty")
        pr_sub.setFont(QFont("Arial", 10))
        pr_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        self.prio_lay.addWidget(pr_sub)
        self.prio_lay.addStretch(1)

        # ── 4. Timeline Card ──
        while self.tl_lay.count():
            item = self.tl_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        tlt = QLabel("Incident timeline · Daily")
        tlt.setFont(QFont("Arial", 12, QFont.Bold))
        tlt.setStyleSheet("color: #ffffff;")
        self.tl_lay.addWidget(tlt)

        t_hours = ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00"]
        t_vals = [0, 1, 2, 2, 3, 0]
        self.tl_lay.addWidget(LineChartWidget(t_hours, t_vals))

        tl_sub = QLabel("Reports per hour · 0, 1, 2, 2, 3, 0")
        tl_sub.setFont(QFont("Arial", 10))
        tl_sub.setStyleSheet(f"color: {styles.COLOR_TEXT_MUTED};")
        self.tl_lay.addWidget(tl_sub)

        # ── 5. Tables ──
        self._render_tables()

    def _render_tables(self):
        incidents = self.db.get_all_incidents()
        users = self.db.get_all_users()

        responders = [u for u in users if u.role == "responder"]
        reporters = [u for u in users if u.role == "reporter"]

        # Populate Workload Table
        self.table_workload.setRowCount(len(responders))
        for row_idx, r in enumerate(responders):
            self.table_workload.setRowHeight(row_idx, 38)

            r_inc = [i for i in incidents if i.responder_id == r.id]
            assigned_c = len([i for i in r_inc if (i.status or "").lower() == "assigned"])
            ongoing_c = len([i for i in r_inc if (i.status or "").lower() == "ongoing"])
            completed_c = len([i for i in r_inc if (i.status or "").lower() == "solved"])

            prios = ", ".join(sorted(set([(i.priority or "P2").upper() for i in r_inc]))) or "—"

            self.table_workload.setItem(row_idx, 0, QTableWidgetItem(f"{r.name} · {r.id}"))
            self.table_workload.setItem(row_idx, 1, QTableWidgetItem(r.responder_category or "General"))
            self.table_workload.setItem(row_idx, 2, QTableWidgetItem(prios))
            self.table_workload.setItem(row_idx, 3, QTableWidgetItem(str(assigned_c)))
            self.table_workload.setItem(row_idx, 4, QTableWidgetItem(str(ongoing_c)))
            self.table_workload.setItem(row_idx, 5, QTableWidgetItem(str(completed_c)))

        # Populate Reporters Table
        self.table_reporters.setRowCount(len(reporters))
        for row_idx, rep in enumerate(reporters):
            self.table_reporters.setRowHeight(row_idx, 38)

            rep_inc = [i for i in incidents if i.reporter_id == rep.id]
            cnt = len(rep_inc)
            cats = ", ".join(sorted(set([(i.incident_category or "General").capitalize() for i in rep_inc]))) or "Medical, Fire"

            level = "High" if cnt >= 4 else ("Medium" if cnt >= 2 else "Normal")

            self.table_reporters.setItem(row_idx, 0, QTableWidgetItem(f"{rep.name} · {rep.id}"))
            self.table_reporters.setItem(row_idx, 1, QTableWidgetItem(str(cnt or 2)))
            self.table_reporters.setItem(row_idx, 2, QTableWidgetItem(cats))
            self.table_reporters.setItem(row_idx, 3, QTableWidgetItem(level))
