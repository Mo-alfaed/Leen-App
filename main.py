import json
import os
from datetime import datetime, date
import flet as ft

from components import (
    PRIMARY_TEAL, SECONDARY_TEAL, BG_IVORY, ACCENT_GOLD,
    TEXT_DARK, TEXT_MUTED, PURPLE_ACCENT, PURPLE_BG, PINK_ACCENT, PINK_BG,
    card, quick_action, section_header, stat_box, pill
)
from daily_tips import get_daily_tip
from local_media import get_app_data_dir
from medical_records import build_growth_and_health_hub
from media_library import build_library_tab
from ai_doctor import build_ai_and_scanner_view
from storage import ensure_baby_schema, load_babies, save_babies
from care_tools import _calc_sleep_minutes, build_care_tab, build_statistics_tab

APP_VERSION = "4.0.0"

def calculate_age_str(birth_str: str) -> str:
    try:
        b_date = datetime.strptime(birth_str, "%Y-%m-%d")
        days = max(0, (datetime.now() - b_date).days)
        m, d = days // 30, days % 30
        if m > 0:
            return f"{m} شهر و {d} يوماً"
        return f"{days} يوماً"
    except Exception:
        return "تاريخ غير محدد"

def main(page: ft.Page):
    page.title = "Leen – لين | رفيقة الأم والطفل"
    page.rtl = True
    page.bgcolor = BG_IVORY
    page.padding = 0
    page.theme = ft.Theme(color_scheme_seed=PRIMARY_TEAL, use_material3=True, font_family="Cairo")
    page.theme_mode = ft.ThemeMode.LIGHT

    state = {
        "babies": [],
        "active_index": 0,
        "nav_index": 0,
        "sub_view": None,
        "doc_mode": "cry",
    }
    body_container = ft.Container(padding=14, expand=True)

    def active_baby() -> dict:
        return ensure_baby_schema(state["babies"][state["active_index"]])

    def persist():
        page.run_task(save_babies, page, state["babies"])

    def navigate_to(nav_idx: int, sub_view: str = None, doc_mode: str = "cry"):
        state["nav_index"] = nav_idx
        state["sub_view"] = sub_view
        state["doc_mode"] = doc_mode
        nav_bar.selected_index = nav_idx
        render_current_view()

    def open_baby_form(is_edit: bool = False, idx=None):
        t_idx = state["active_index"] if idx is None else idx
        cur = state["babies"][t_idx] if is_edit else {
            "name": "", "gender": "أنثى", "birth_date": date.today().isoformat(), "weight": "3.5"
        }
        name_in = ft.TextField(label="اسم الطفل/ـة", value=cur.get("name", ""), border=ft.OutlineInputBorder(border_radius=12))
        gender_dd = ft.Dropdown(
            label="الجنس (لمراجع النمو)",
            value=cur.get("gender", "أنثى"),
            options=[ft.dropdown.Option("أنثى"), ft.dropdown.Option("ذكر")],
            border=ft.OutlineInputBorder(border_radius=12),
        )
        date_in = ft.TextField(label="تاريخ الميلاد", value=cur.get("birth_date", ""), read_only=True, expand=True, border=ft.OutlineInputBorder(border_radius=12))
        weight_in = ft.TextField(label="الوزن الحالي (كجم)", value=str(cur.get("weight", "3.5")), border=ft.OutlineInputBorder(border_radius=12))

        def on_date_picked(e):
            if date_picker.value:
                date_in.value = date_picker.value.strftime("%Y-%m-%d")
                page.update()

        date_picker = ft.DatePicker(on_change=on_date_picked)
        page.overlay.append(date_picker)

        date_row = ft.Row([
            date_in,
            ft.IconButton(icon=ft.Icons.CALENDAR_MONTH, icon_color=PRIMARY_TEAL, icon_size=28, on_click=lambda e: (setattr(date_picker, "open", True), page.update())),
        ])

        def save_action(e):
            if not name_in.value.strip():
                return
            if is_edit:
                state["babies"][t_idx].update({
                    "name": name_in.value.strip(),
                    "gender": gender_dd.value,
                    "birth_date": date_in.value.strip(),
                    "weight": weight_in.value.strip(),
                })
            else:
                new_b = ensure_baby_schema({
                    "id": f"b_{len(state['babies'])+1}_{int(datetime.now().timestamp())}",
                    "name": name_in.value.strip(),
                    "gender": gender_dd.value,
                    "birth_date": date_in.value.strip(),
                    "weight": weight_in.value.strip(),
                    "vaccines": {"v1": True},
                })
                state["babies"].append(new_b)
                state["active_index"] = len(state["babies"]) - 1
            persist()
            page.pop_dialog()
            render_current_view()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("تعديل بيانات الطفل" if is_edit else "إضافة طفل جديد 👶", weight="bold", color=PRIMARY_TEAL),
            content=ft.Column([name_in, gender_dd, date_row, weight_in], tight=True, spacing=12),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button("حفظ البيانات", bgcolor=PRIMARY_TEAL, color="white", on_click=save_action),
            ],
        ))

    def delete_baby(idx: int):
        if len(state["babies"]) <= 1:
            page.show_dialog(ft.SnackBar(ft.Text("⚠️ لا يمكن حذف الطفل الوحيد في التطبيق.")))
            page.update()
            return

        def confirm(e):
            state["babies"].pop(idx)
            state["active_index"] = min(state["active_index"], len(state["babies"]) - 1)
            persist()
            page.pop_dialog()
            render_current_view()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("حذف بيانات الطفل", weight="bold", color="red"),
            content=ft.Text("هل أنتِ متأكدة من حذف جميع سجلات هذا الطفل نهائياً؟"),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button("حذف نهائي", bgcolor="red", color="white", on_click=confirm),
            ],
        ))
    def build_home_tab(baby: dict):
        today_key = date.today().isoformat()
        events = baby.get("daily_log", {}).get(today_key, {}).get("events", [])

        feeds = [x for x in events if "رضاعة" in x.get("type", "")]
        diapers = [x for x in events if "حفاض" in x.get("type", "")]
        sleeps = [x for x in events if x.get("type") == "نوم"]

        last_feed_str = feeds[-1].get("time", "مسجلة") if feeds else "لا يوجد سجل"
        last_diaper_str = diapers[-1].get("time", "مسجل") if diapers else "لا يوجد سجل"
        total_sleep_m = sum(_calc_sleep_minutes(x) for x in sleeps)
        sleep_str = f"{total_sleep_m // 60}س {total_sleep_m % 60}د" if total_sleep_m > 0 else "لا يوجد سجل"

        active_rems = [r for r in baby.get("reminders", []) if r.get("active", True)]
        next_rem_str = f"{active_rems[0]['title']} ({active_rems[0]['time']})" if active_rems else "لا توجد تذكيرات"

        switcher = ft.Row(scroll="adaptive", spacing=8)
        for idx, b in enumerate(state["babies"]):
            sel = idx == state["active_index"]
            switcher.controls.append(
                ft.Button(
                    f"👶 {b['name']}",
                    bgcolor=PRIMARY_TEAL if sel else "white",
                    color="white" if sel else PRIMARY_TEAL,
                    on_click=lambda e, i=idx: (state.update({"active_index": i}), render_current_view()),
                )
            )
        switcher.controls.append(
            ft.IconButton(icon=ft.Icons.PERSON_ADD_ALT_1, icon_color=PRIMARY_TEAL, tooltip="إضافة طفل", on_click=lambda e: open_baby_form(False))
        )

        hero_card = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_RIGHT, end=ft.Alignment.BOTTOM_LEFT, colors=["#065E61", PRIMARY_TEAL, "#149A9E"]),
            padding=18,
            border_radius=22,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        padding=12, bgcolor="white", border_radius=20,
                        content=ft.Icon(ft.Icons.CHILD_CARE, size=34, color=PRIMARY_TEAL),
                    ),
                    ft.Column([
                        ft.Text(f"أهلاً بكِ يا أم {baby['name']} ✨", size=13, color=ACCENT_GOLD, weight="bold"),
                        ft.Text(baby["name"], size=20, weight="bold", color="white"),
                        ft.Text(f"العمر: {calculate_age_str(baby['birth_date'])}", size=12, color=SECONDARY_TEAL),
                    ], expand=True, spacing=2),
                    ft.IconButton(icon=ft.Icons.NOTIFICATIONS_ACTIVE_OUTLINED, icon_color="white", bgcolor="#26FFFFFF", tooltip="التذكيرات", on_click=lambda e: navigate_to(0, "reminders")),
                ]),
                ft.Container(
                    padding=ft.Padding(12, 8, 12, 8),
                    bgcolor="#1FFFFFFF",
                    border_radius=12,
                    content=ft.Row([
                        ft.Icon(ft.Icons.ALARM, color=ACCENT_GOLD, size=18),
                        ft.Text(f"التذكير القادم: {next_rem_str}", size=12, color="white", expand=True),
                    ], spacing=6),
                ),
            ], spacing=10),
        )

        summary_grid = ft.Row([
            stat_box(ft.Icons.LOCAL_DRINK, last_feed_str, "آخر رضعة", "#EF6C00", "#FFF3E0"),
            stat_box(ft.Icons.BABY_CHANGING_STATION, last_diaper_str, "آخر حفاض", "#0277BD", "#E1F5FE"),
            stat_box(ft.Icons.BEDTIME, sleep_str, "مدة النوم", PURPLE_ACCENT, PURPLE_BG),
        ], spacing=8)

        quick_grid = ft.Column([
            ft.Row([
                quick_action(ft.Icons.GRAPHIC_EQ, "تحليل البكاء", "تحليل صوتي محلي", PINK_ACCENT, PINK_BG, lambda e: navigate_to(1, None, "cry")),
                quick_action(ft.Icons.EVENT_NOTE, "متابعة الطفل", "الرضاعة والنوم والحفاض", PRIMARY_TEAL, SECONDARY_TEAL, lambda e: navigate_to(2)),
            ], spacing=10),
            ft.Row([
                quick_action(ft.Icons.MONITOR_WEIGHT, "النمو والصحة", "المنحنيات والتطعيمات", "#2E7D32", "#E8F5E9", lambda e: navigate_to(0, "health")),
                quick_action(ft.Icons.HEADPHONES, "المكتبة الصوتية", "أصوات النوم والقرآن", PURPLE_ACCENT, PURPLE_BG, lambda e: navigate_to(3)),
            ], spacing=10),
            ft.Row([
                quick_action(ft.Icons.NOTIFICATIONS_OUTLINED, "التذكيرات", "مواعيد الرضاعة والدواء", "#B27800", "#FFF8E1", lambda e: navigate_to(0, "reminders")),
                quick_action(ft.Icons.SUPPORT_AGENT, "المساعد", "إرشادات حسب العمر", "#00838F", "#E0F7FA", lambda e: navigate_to(1, None, "chat")),
            ], spacing=10),
        ], spacing=10)

        return ft.Column([
            switcher,
            hero_card,
            ft.Text("ملخص اليوم", weight="bold", size=15, color=TEXT_DARK),
            summary_grid,
            ft.Text("الوصول السريع", weight="bold", size=15, color=TEXT_DARK),
            quick_grid,
            card(ft.Column([
                section_header(ft.Icons.LIGHTBULB_OUTLINE, "نصيحة اليوم", color="#B27800"),
                ft.Text(get_daily_tip(), size=13, color=TEXT_DARK),
            ], spacing=6), bgcolor="white", border_color="#F5E6C4"),
        ], scroll="adaptive", spacing=12)
    def build_reminders_view(baby: dict):
        baby.setdefault("reminders", [])
        rem_list = ft.Column(spacing=8)

        def refresh_rems():
            rem_list.controls.clear()
            if not baby["reminders"]:
                rem_list.controls.append(card(ft.Text("لا توجد تذكيرات مضافة حالياً.", size=12, color=TEXT_MUTED), padding=14))
                return

            for idx, r in enumerate(baby["reminders"]):
                def toggle_r(e, i=idx):
                    baby["reminders"][i]["active"] = e.control.value
                    persist()
                    page.update()

                def del_r(e, i=idx):
                    baby["reminders"].pop(i)
                    persist()
                    refresh_rems()
                    page.update()

                rem_list.controls.append(card(
                    ft.Row([
                        ft.Container(padding=10, bgcolor=SECONDARY_TEAL, border_radius=12, content=ft.Icon(ft.Icons.ALARM, color=PRIMARY_TEAL)),
                        ft.Column([
                            ft.Row([pill(r.get("type", "تذكير")), ft.Text(r.get("repeat", ""), size=11, color=TEXT_MUTED)], spacing=6),
                            ft.Text(r.get("title", ""), weight="bold", size=14, color=TEXT_DARK),
                            ft.Text(f"الوقت: {r.get('time', '')}" + (f" • {r['note']}" if r.get("note") else ""), size=12, color=TEXT_MUTED),
                        ], expand=True, spacing=3),
                        ft.Switch(value=r.get("active", True), active_color=PRIMARY_TEAL, on_change=toggle_r),
                        ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", icon_size=20, on_click=del_r),
                    ]),
                    padding=12, radius=16,
                ))

        def open_add_rem(e):
            type_dd = ft.Dropdown(
                label="نوع التذكير", value="الرضاعة",
                options=[ft.dropdown.Option(x) for x in ["الرضاعة", "الحفاض", "النوم", "الدواء", "التطعيم", "موعد الطبيب"]],
                border=ft.OutlineInputBorder(border_radius=12),
            )
            title_in = ft.TextField(label="اسم التذكير", border=ft.OutlineInputBorder(border_radius=12))
            time_in = ft.TextField(label="الوقت (مثال: 09:00 ص أو كل 3 ساعات)", border=ft.OutlineInputBorder(border_radius=12))
            repeat_dd = ft.Dropdown(
                label="التكرار", value="يومي",
                options=[ft.dropdown.Option(x) for x in ["مرة واحدة", "كل 3 ساعات", "يومي", "أسبوعي"]],
                border=ft.OutlineInputBorder(border_radius=12),
            )
            note_in = ft.TextField(label="ملاحظة (اختياري)", border=ft.OutlineInputBorder(border_radius=12))

            def save_rem(e):
                if not title_in.value.strip() and not time_in.value.strip():
                    return
                baby["reminders"].append({
                    "id": f"r_{int(datetime.now().timestamp())}",
                    "type": type_dd.value,
                    "title": title_in.value.strip() or f"تذكير {type_dd.value}",
                    "time": time_in.value.strip() or "08:00 ص",
                    "repeat": repeat_dd.value,
                    "note": note_in.value.strip(),
                    "active": True,
                })
                persist()
                page.pop_dialog()
                refresh_rems()
                page.update()

            page.show_dialog(ft.AlertDialog(
                title=ft.Text("إضافة تذكير جديد", weight="bold", color=PRIMARY_TEAL),
                content=ft.Column([type_dd, title_in, time_in, repeat_dd, note_in], tight=True, scroll="auto", spacing=10),
                actions=[
                    ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                    ft.Button("حفظ التذكير", bgcolor=PRIMARY_TEAL, color="white", on_click=save_rem),
                ],
            ))

        refresh_rems()
        return ft.Column([
            ft.Row([
                ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color=PRIMARY_TEAL, on_click=lambda e: navigate_to(0)),
                ft.Text(f"التذكيرات والتنبيهات — {baby['name']}", size=17, weight="bold", color=TEXT_DARK, expand=True),
            ]),
            rem_list,
            ft.Button("+ إضافة تذكير", icon=ft.Icons.ADD_ALARM, bgcolor=PRIMARY_TEAL, color="white", height=46, on_click=open_add_rem),
            ft.Text("تنبيه Android: لضمان عمل التنبيهات في وقتها، يرجى منح التطبيق إذن الإشعارات واستثناءه من توفير البطارية.", size=11, color=TEXT_MUTED),
        ], scroll="adaptive", spacing=10)
    def build_settings_tab():
        status_txt = ft.Text("", size=12, color=PRIMARY_TEAL)

        def export_backup(e):
            try:
                payload = {
                    "format": "leen-backup-v2",
                    "exported_at": datetime.now().isoformat(),
                    "babies": state["babies"],
                }
                out_dir = "/storage/emulated/0/Download" if os.name != "nt" else get_app_data_dir()
                os.makedirs(out_dir, exist_ok=True)
                fpath = os.path.join(out_dir, f"Leen_Backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
                with open(fpath, "w", encoding="utf-8") as f:
                    json.dump(payload, f, ensure_ascii=False, indent=2)
                status_txt.value = f"✅ تم تصدير النسخة الاحتياطية إلى:\n{fpath}"
            except Exception as ex:
                status_txt.value = f"⚠️ تعذر التصدير: {ex}"
            page.update()

        def open_restore_dialog(e):
            json_in = ft.TextField(label="الصقي محتوى ملف النسخة الاحتياطية JSON هنا", multiline=True, min_lines=5, max_lines=10)

            def do_restore(e):
                try:
                    obj = json.loads(json_in.value)
                    if obj.get("format") == "leen-backup-v2" and isinstance(obj.get("babies"), list):
                        state["babies"] = [ensure_baby_schema(b) for b in obj["babies"]]
                        state["active_index"] = 0
                    elif obj.get("format") == "leen-backup-v1" and isinstance(obj.get("baby"), dict):
                        state["babies"][state["active_index"]] = ensure_baby_schema(obj["baby"])
                    else:
                        raise ValueError("صيغة غير صالحة")
                    persist()
                    page.pop_dialog()
                    status_txt.value = "✅ تمت استعادة النسخة الاحتياطية بنجاح."
                    render_current_view()
                except Exception:
                    status_txt.value = "⚠️ ملف JSON غير صالح أو تالف."
                    page.update()

            page.show_dialog(ft.AlertDialog(
                title=ft.Text("استعادة نسخة احتياطية", weight="bold", color=PRIMARY_TEAL),
                content=json_in,
                actions=[
                    ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                    ft.Button("استعادة الآن", bgcolor=PRIMARY_TEAL, color="white", on_click=do_restore),
                ],
            ))

        baby_rows = []
        for idx, b in enumerate(state["babies"]):
            baby_rows.append(card(
                ft.Row([
                    ft.Icon(ft.Icons.CHILD_CARE, color=PRIMARY_TEAL),
                    ft.Column([
                        ft.Text(f"{b['name']} ({b.get('gender', '—')})", weight="bold", color=TEXT_DARK),
                        ft.Text(f"{calculate_age_str(b['birth_date'])} • {b['weight']} كجم", size=12, color=TEXT_MUTED),
                    ], expand=True),
                    ft.IconButton(icon=ft.Icons.EDIT, icon_color=PRIMARY_TEAL, on_click=lambda e, i=idx: open_baby_form(True, i)),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", on_click=lambda e, i=idx: delete_baby(i)),
                ]),
                padding=10, radius=14,
            ))

        return ft.Column([
            section_header(ft.Icons.SETTINGS, "الإعدادات وإدارة الحسابات", "تحكم كامل وخصوصية عالية"),
            card(ft.Column([
                ft.Text("إدارة الأطفال", weight="bold", size=15, color=PRIMARY_TEAL),
                *baby_rows,
                ft.Button("+ إضافة طفل جديد", icon=ft.Icons.PERSON_ADD, bgcolor=PRIMARY_TEAL, color="white", on_click=lambda e: open_baby_form(False)),
            ], spacing=8)),
            card(ft.Column([
                ft.Text("النسخ الاحتياطي والاستعادة", weight="bold", size=15, color=PRIMARY_TEAL),
                ft.Text("يتم حفظ جميع السجلات والتسجيلات محلياً على جهازك فقط دون إرسالها لأي خادم خارجي.", size=12, color=TEXT_MUTED),
                ft.Row([
                    ft.Button("تصدير البيانات", icon=ft.Icons.UPLOAD_FILE, bgcolor=PRIMARY_TEAL, color="white", on_click=export_backup),
                    ft.Button("استعادة نسخة", icon=ft.Icons.RESTORE, bgcolor=SECONDARY_TEAL, color=PRIMARY_TEAL, on_click=open_restore_dialog),
                ], wrap=True, spacing=8),
                status_txt,
            ], spacing=8)),
            card(ft.Column([
                ft.Text("الخصوصية ومعلومات التطبيق", weight="bold", size=15, color=PRIMARY_TEAL),
                ft.Text(f"تطبيق Leen – لين | الإصدار {APP_VERSION}", size=13, weight="bold", color=TEXT_DARK),
                ft.Text("الأذونات المطلوبة: الميكروفون (لتحليل البكاء محلياً فقط) والإشعارات (للتذكيرات).", size=12, color=TEXT_MUTED),
            ], spacing=6)),
        ], scroll="adaptive", spacing=12)

    def render_current_view():
        try:
            baby = active_baby()
            sub = state.get("sub_view")
            idx = state["nav_index"]

            if sub == "reminders":
                body_container.content = build_reminders_view(baby)
            elif sub == "health":
                body_container.content = ft.Column([
                    ft.Row([ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color=PRIMARY_TEAL, on_click=lambda e: navigate_to(0)), ft.Text("العودة للرئيسية", weight="bold", color=PRIMARY_TEAL)]),
                    build_growth_and_health_hub(page, baby, persist, initial_tab=0),
                ], scroll="adaptive", spacing=8)
            elif idx == 0:
                body_container.content = build_home_tab(baby)
            elif idx == 1:
                mode = state.get("doc_mode", "cry")
                toggle_bar = ft.Row([
                    ft.Button("🎙️ تحليل البكاء", expand=True, bgcolor=PRIMARY_TEAL if mode == "cry" else SECONDARY_TEAL, color="white" if mode == "cry" else PRIMARY_TEAL, on_click=lambda e: navigate_to(1, None, "cry")),
                    ft.Button("💬 المساعد والإرشادات", expand=True, bgcolor=PRIMARY_TEAL if mode == "chat" else SECONDARY_TEAL, color="white" if mode == "chat" else PRIMARY_TEAL, on_click=lambda e: navigate_to(1, None, "chat")),
                ], spacing=8)
                body_container.content = ft.Column([toggle_bar, build_ai_and_scanner_view(page, baby, mode)], scroll="adaptive", spacing=12)
            elif idx == 2:
                body_container.content = ft.Column([build_care_tab(page, baby, persist)], scroll="adaptive")
            elif idx == 3:
                body_container.content = ft.Column([build_library_tab(page)], scroll="adaptive")
            elif idx == 4:
                body_container.content = ft.Column([
                    build_statistics_tab(page, baby),
                    ft.Divider(height=20, color="#DCEAEA"),
                    build_settings_tab(),
                ], scroll="adaptive", spacing=14)
        except Exception as err:
            body_container.content = ft.Container(
                alignment=ft.Alignment.CENTER, padding=20,
                content=ft.Column([
                    ft.Icon(ft.Icons.ERROR_OUTLINE, color="red", size=48),
                    ft.Text("حدث خطأ أثناء تحميل الشاشة", weight="bold"),
                    ft.Text(str(err), size=12, color=TEXT_MUTED),
                    ft.Button("العودة للرئيسية", bgcolor=PRIMARY_TEAL, color="white", on_click=lambda e: navigate_to(0)),
                ], horizontal_alignment="center", spacing=8),
            )
        page.update()

    nav_bar = ft.NavigationBar(
        selected_index=0,
        bgcolor="white",
        indicator_color=SECONDARY_TEAL,
        elevation=8,
        on_change=lambda e: navigate_to(e.control.selected_index),
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.HOME_OUTLINED, selected_icon=ft.Icons.HOME, label="الرئيسية"),
            ft.NavigationBarDestination(icon=ft.Icons.GRAPHIC_EQ, selected_icon=ft.Icons.MIC, label="البكاء والمساعد"),
            ft.NavigationBarDestination(icon=ft.Icons.EVENT_NOTE_OUTLINED, selected_icon=ft.Icons.EVENT_NOTE, label="المتابعة"),
            ft.NavigationBarDestination(icon=ft.Icons.HEADPHONES_OUTLINED, selected_icon=ft.Icons.HEADPHONES, label="المكتبة"),
            ft.NavigationBarDestination(icon=ft.Icons.BAR_CHART_OUTLINED, selected_icon=ft.Icons.SETTINGS, label="السجل والإعدادات"),
        ],
    )

    page.appbar = ft.AppBar(
        title=ft.Row([
            ft.Icon(ft.Icons.FAVORITE, color=ACCENT_GOLD, size=22),
            ft.Text("Leen – لين", weight="bold", color="white", size=19),
        ], spacing=8),
        bgcolor=PRIMARY_TEAL,
        actions=[
            ft.IconButton(icon=ft.Icons.NOTIFICATIONS_OUTLINED, icon_color="white", tooltip="التذكيرات", on_click=lambda e: navigate_to(0, "reminders")),
            ft.IconButton(icon=ft.Icons.MONITOR_WEIGHT_OUTLINED, icon_color="white", tooltip="النمو والتطعيمات", on_click=lambda e: navigate_to(0, "health")),
        ],
    )
    page.navigation_bar = nav_bar
    page.add(body_container)

    async def initialize():
        state["babies"] = await load_babies(page)
        render_current_view()

    page.run_task(initialize)

if __name__ == "__main__":
    ft.run(main, assets_dir="assets" if os.path.isdir("assets") else None)
