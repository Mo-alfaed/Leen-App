from datetime import datetime, date, timedelta
import flet as ft
from components import (
    PRIMARY_TEAL, SECONDARY_TEAL, BG_IVORY, ACCENT_GOLD,
    TEXT_DARK, TEXT_MUTED, PURPLE_ACCENT, PURPLE_BG, PINK_ACCENT,
    card, section_header, stat_box, pill
)

ACTIVITY_TYPES = [
    {"key": "الكل", "icon": ft.Icons.APPS, "color": PRIMARY_TEAL, "bg": SECONDARY_TEAL},
    {"key": "رضاعة طبيعية", "icon": ft.Icons.CHILD_FRIENDLY, "color": "#D84315", "bg": "#FBE9E7"},
    {"key": "رضاعة صناعية", "icon": ft.Icons.LOCAL_DRINK, "color": "#EF6C00", "bg": "#FFF3E0"},
    {"key": "تغيير الحفاض", "icon": ft.Icons.BABY_CHANGING_STATION, "color": "#0277BD", "bg": "#E1F5FE"},
    {"key": "نوم", "icon": ft.Icons.BEDTIME, "color": PURPLE_ACCENT, "bg": PURPLE_BG},
    {"key": "استيقاظ", "icon": ft.Icons.WB_SUNNY, "color": "#F9A825", "bg": "#FFFDE7"},
    {"key": "استحمام", "icon": ft.Icons.BATHTUB, "color": "#00838F", "bg": "#E0F7FA"},
    {"key": "أدوية", "icon": ft.Icons.MEDICATION, "color": "#C62828", "bg": "#FFEBEE"},
    {"key": "ملاحظات", "icon": ft.Icons.EDIT_NOTE, "color": "#2E7D32", "bg": "#E8F5E9"},
]

def _get_meta(kind: str) -> dict:
    for a in ACTIVITY_TYPES:
        if a["key"] == kind:
            return a
    return {"key": kind, "icon": ft.Icons.EVENT_NOTE, "color": PRIMARY_TEAL, "bg": SECONDARY_TEAL}

def _calc_sleep_minutes(ev: dict) -> int:
    try:
        if ev.get("duration_min"):
            return int(ev["duration_min"])
        s = ev.get("start_time", "")
        e = ev.get("end_time", "")
        if s and e:
            t1 = datetime.strptime(s, "%H:%M")
            t2 = datetime.strptime(e, "%H:%M")
            diff = (t2 - t1).seconds // 60
            return diff if diff > 0 else 0
    except Exception:
        pass
    return 0

def build_care_tab(page: ft.Page, baby: dict, on_save):
    """القسم الثالث: متابعة الطفل اليومية بالتصنيفات والجدول الزمني وملخص اليوم"""
    today_str = date.today().isoformat()
    baby.setdefault("daily_log", {}).setdefault(today_str, {"events": []})
    day_data = baby["daily_log"][today_str]
    day_data.setdefault("events", [])

    state = {"filter": "الكل", "selected_date": today_str}
    timeline_col = ft.Column(spacing=8)
    summary_row = ft.Row(spacing=8)

    def get_events() -> list:
        d = state["selected_date"]
        return baby.setdefault("daily_log", {}).setdefault(d, {"events": []}).setdefault("events", [])

    def refresh():
        evs = get_events()
        feeds_count = sum(1 for x in evs if "رضاعة" in x.get("type", ""))
        diapers_count = sum(1 for x in evs if "حفاض" in x.get("type", "").lower())
        sleep_mins = sum(_calc_sleep_minutes(x) for x in evs if x.get("type") == "نوم")
        sleep_str = f"{sleep_mins // 60}س {sleep_mins % 60}د" if sleep_mins > 0 else "0 س"

        summary_row.controls = [
            stat_box(ft.Icons.LOCAL_DRINK, f"{feeds_count} مرات", "الرضاعة", "#EF6C00", "#FFF3E0"),
            stat_box(ft.Icons.BEDTIME, sleep_str, "النوم", PURPLE_ACCENT, PURPLE_BG),
            stat_box(ft.Icons.BABY_CHANGING_STATION, f"{diapers_count} مرات", "الحفاضات", "#0277BD", "#E1F5FE"),
        ]

        timeline_col.controls.clear()
        filtered = [
            (idx, x) for idx, x in enumerate(evs)
            if state["filter"] == "الكل" or x.get("type") == state["filter"]
        ]

        if not filtered:
            timeline_col.controls.append(
                card(ft.Text("لا توجد أنشطة مسجلة في هذا التصنيف اليوم.", size=12, color=TEXT_MUTED, text_align="center"), padding=16)
            )
            return

        for idx, item in reversed(filtered):
            meta = _get_meta(item.get("type", ""))
            sub_parts = []
            if item.get("type") == "نوم" and item.get("start_time") and item.get("end_time"):
                sub_parts.append(f"من {item['start_time']} إلى {item['end_time']}")
            elif item.get("time"):
                sub_parts.append(item["time"])
            if item.get("amount"):
                sub_parts.append(item["amount"])
            if item.get("note"):
                sub_parts.append(item["note"])

            def del_ev(e, i=idx):
                get_events().pop(i)
                on_save()
                refresh()
                page.update()

            timeline_col.controls.append(card(
                ft.Row([
                    ft.Container(padding=10, bgcolor=meta["bg"], border_radius=14, content=ft.Icon(meta["icon"], color=meta["color"], size=22)),
                    ft.Column([
                        ft.Text(item.get("type", "نشاط"), weight="bold", size=14, color=TEXT_DARK),
                        ft.Text(" • ".join(sub_parts), size=12, color=TEXT_MUTED),
                    ], expand=True, spacing=2),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", icon_size=20, on_click=del_ev),
                ], spacing=10),
                padding=12,
                radius=16,
            ))

    def open_add_dialog(preset_kind: str = "رضاعة طبيعية"):
        kind_dd = ft.Dropdown(
            label="نوع النشاط",
            value=preset_kind if preset_kind != "الكل" else "رضاعة طبيعية",
            options=[ft.dropdown.Option(a["key"]) for a in ACTIVITY_TYPES if a["key"] != "الكل"],
            border=ft.OutlineInputBorder(border_radius=12),
        )
        now_hm = datetime.now().strftime("%H:%M")
        time_in = ft.TextField(label="الوقت", value=now_hm, border=ft.OutlineInputBorder(border_radius=12))
        start_in = ft.TextField(label="وقت بداية النوم (HH:MM)", value=now_hm, visible=(kind_dd.value == "نوم"), border=ft.OutlineInputBorder(border_radius=12))
        end_in = ft.TextField(label="وقت الاستيقاظ (HH:MM)", value=now_hm, visible=(kind_dd.value == "نوم"), border=ft.OutlineInputBorder(border_radius=12))
        amount_in = ft.TextField(label="المدة أو الكمية (مثال: 15 دقيقة / 90 مل)", visible=(kind_dd.value != "نوم"), border=ft.OutlineInputBorder(border_radius=12))
        note_in = ft.TextField(label="ملاحظات إضافية", border=ft.OutlineInputBorder(border_radius=12))

        def on_kind_change(e):
            is_sleep = (kind_dd.value == "نوم")
            time_in.visible = not is_sleep
            amount_in.visible = not is_sleep
            start_in.visible = is_sleep
            end_in.visible = is_sleep
            page.update()

        kind_dd.on_change = on_kind_change

        def save_activity(e):
            ev = {"type": kind_dd.value, "note": note_in.value.strip()}
            if kind_dd.value == "نوم":
                ev["start_time"] = start_in.value.strip()
                ev["end_time"] = end_in.value.strip()
                mins = _calc_sleep_minutes(ev)
                ev["duration_min"] = mins
                if mins > 0:
                    ev["amount"] = f"المدة: {mins // 60}س {mins % 60}د"
            else:
                ev["time"] = time_in.value.strip()
                ev["amount"] = amount_in.value.strip()

            get_events().append(ev)
            on_save()
            page.pop_dialog()
            refresh()
            page.update()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("تسجيل نشاط جديد", weight="bold", color=PRIMARY_TEAL),
            content=ft.Column([kind_dd, time_in, start_in, end_in, amount_in, note_in], tight=True, scroll="auto", spacing=10),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button("حفظ النشاط", bgcolor=PRIMARY_TEAL, color="white", on_click=save_activity),
            ],
        ))
    filter_row = ft.Row(scroll="adaptive", spacing=8)
    for act in ACTIVITY_TYPES:
        k = act["key"]
        filter_row.controls.append(
            ft.Container(
                padding=ft.Padding(12, 8, 12, 8),
                border_radius=14,
                bgcolor="white",
                border=ft.Border.all(1, "#DCEAEA"),
                ink=True,
                on_click=lambda e, key=k: (state.update({"filter": key}), refresh(), page.update()),
                content=ft.Column([
                    ft.Icon(act["icon"], color=act["color"], size=20),
                    ft.Text(k, size=11, weight="bold", color=TEXT_DARK),
                ], horizontal_alignment="center", spacing=4),
            )
        )

    refresh()
    return ft.Column([
        section_header(ft.Icons.EVENT_NOTE, f"متابعة {baby['name']} اليومية", f"التاريخ: {today_str}"),
        filter_row,
        timeline_col,
        ft.Button("+ إضافة نشاط جديد", icon=ft.Icons.ADD, bgcolor=PRIMARY_TEAL, color="white", height=48, on_click=lambda e: open_add_dialog(state["filter"])),
        ft.Text("ملخص اليوم", weight="bold", size=15, color=TEXT_DARK),
        summary_row,
    ], spacing=12)

def build_statistics_tab(page: ft.Page, baby: dict):
    """القسم العاشر: السجل والإحصائيات الحقيقية (اليوم / الأسبوع / الشهر)"""
    state = {"period": 7}
    body = ft.Column(spacing=12)
    period_btns = {}

    def set_period(days: int):
        state["period"] = days
        for d, btn in period_btns.items():
            active = (d == days)
            btn.bgcolor = PRIMARY_TEAL if active else SECONDARY_TEAL
            btn.color = "white" if active else PRIMARY_TEAL
        render_stats()
        page.update()

    def render_stats():
        body.controls.clear()
        days_count = state["period"]
        daily_log = baby.get("daily_log", {})
        today = date.today()

        total_feeds = 0
        total_diapers = 0
        total_sleep_mins = 0
        days_data = []
        day_names_ar = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]

        for offset in range(days_count - 1, -1, -1):
            d_obj = today - timedelta(days=offset)
            d_key = d_obj.isoformat()
            evs = daily_log.get(d_key, {}).get("events", [])
            f_c = sum(1 for x in evs if "رضاعة" in x.get("type", ""))
            dp_c = sum(1 for x in evs if "حفاض" in x.get("type", ""))
            sl_m = sum(_calc_sleep_minutes(x) for x in evs if x.get("type") == "نوم")

            total_feeds += f_c
            total_diapers += dp_c
            total_sleep_mins += sl_m

            if days_count <= 7:
                lbl = day_names_ar[d_obj.weekday()] if days_count == 7 else "اليوم"
                days_data.append((lbl, f_c, dp_c))

        avg_sleep_hrs = round((total_sleep_mins / 60.0) / max(1, days_count), 1)
        avg_feeds = round(total_feeds / max(1, days_count), 1)

        body.controls.append(
            ft.Row([
                stat_box(ft.Icons.LOCAL_DRINK, f"{total_feeds} مرة", f"الرضعات ({avg_feeds}/يوم)", "#EF6C00", "#FFF3E0"),
                stat_box(ft.Icons.BEDTIME, f"{avg_sleep_hrs} س/يوم", "متوسط النوم", PURPLE_ACCENT, PURPLE_BG),
                stat_box(ft.Icons.BABY_CHANGING_STATION, f"{total_diapers} مرة", "تغيير الحفاض", "#0277BD", "#E1F5FE"),
            ], spacing=8)
        )

        if days_count <= 7 and days_data:
            max_val = max([max(f, d) for _, f, d in days_data] + [5])
            chart_row = ft.Row(alignment=ft.MainAxisAlignment.SPACE_AROUND, vertical_alignment=ft.CrossAxisAlignment.END, spacing=4)

            for lbl, f_c, dp_c in days_data:
                f_h = max(6, int((f_c / max_val) * 100)) if f_c > 0 else 4
                d_h = max(6, int((dp_c / max_val) * 100)) if dp_c > 0 else 4
                chart_row.controls.append(
                    ft.Column([
                        ft.Text(f"{f_c}/{dp_c}", size=9, color=TEXT_MUTED),
                        ft.Row([
                            ft.Container(width=10, height=f_h, bgcolor=PRIMARY_TEAL, border_radius=4, tooltip=f"رضعات: {f_c}"),
                            ft.Container(width=10, height=d_h, bgcolor=PINK_ACCENT, border_radius=4, tooltip=f"حفاضات: {dp_c}"),
                        ], spacing=2, vertical_alignment=ft.CrossAxisAlignment.END),
                        ft.Text(lbl, size=10, color=TEXT_DARK),
                    ], horizontal_alignment="center", spacing=4)
                )

            body.controls.append(card(
                ft.Column([
                    ft.Text("مقارنة النشاط اليومي (الرضاعات بالفيروزي • الحفاضات بالوردي)", size=12, weight="bold", color=TEXT_DARK),
                    ft.Container(padding=ft.Padding(0, 10, 0, 0), content=chart_row),
                ], spacing=8),
                bgcolor="white",
            ))

        recs = baby.get("growth_records", [])
        if recs:
            last_r = recs[-1]
            body.controls.append(card(
                ft.Column([
                    ft.Text("آخر قياس نمو مسجل", weight="bold", size=14, color=PRIMARY_TEAL),
                    ft.Text(f"التاريخ: {last_r.get('date', '')} | الوزن: {last_r.get('weight', '—')} كجم | الطول: {last_r.get('height', '—')} سم", size=12, color=TEXT_DARK),
                ], spacing=4),
                bgcolor=BG_IVORY,
            ))

    for d, label in [(1, "اليوم"), (7, "الأسبوع"), (30, "الشهر")]:
        period_btns[d] = ft.Button(label, expand=True, on_click=lambda e, days=d: set_period(days))

    set_period(7)
    return ft.Column([
        section_header(ft.Icons.BAR_CHART, f"السجل والإحصائيات — {baby['name']}", "أرقام مستخرجة من السجلات الفعلية للطفل"),
        ft.Row(list(period_btns.values()), spacing=8),
        body,
    ], spacing=12)
