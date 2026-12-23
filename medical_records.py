from datetime import datetime, date
import flet as ft
from components import (
    PRIMARY_TEAL, SECONDARY_TEAL, BG_IVORY, ACCENT_GOLD,
    TEXT_DARK, TEXT_MUTED, PURPLE_ACCENT, PURPLE_BG, PINK_ACCENT,
    card, section_header, stat_box, pill
)

VACCINES_LIST = [
    {"id": "v1", "age": "عند الولادة", "months": 0, "name": "الدرن (BCG) + الكبد ب (الجرعة الصفرية)", "notes": "يُعطى خلال أول 24 ساعة من الولادة."},
    {"id": "v2", "age": "عمر شهرين", "months": 2, "name": "الخماسي (1) + شلل الأطفال + الروتا (1) + المكورات", "notes": "استخدمي كمادات ماء فاتر عند ارتفاع الحرارة."},
    {"id": "v3", "age": "عمر 4 أشهر", "months": 4, "name": "الخماسي (2) + شلل الأطفال + الروتا (2) + المكورات", "notes": "أرضعي الطفل لتهدئته بعد الوخز."},
    {"id": "v4", "age": "عمر 6 أشهر", "months": 6, "name": "الخماسي (3) + شلل الأطفال + فيتامين (أ)", "notes": "يتزامن مع بداية إدخال الطعام التكميلي."},
    {"id": "v5", "age": "عمر 9 أشهر", "months": 9, "name": "الحصبة المنفردة + شلل الأطفال الفموي", "notes": "مهم لتعزيز مناعة الطفل."},
    {"id": "v6", "age": "عمر 12 شهراً", "months": 12, "name": "الثلاثي الفيروسي (MMR) + الجديري + فيتامين (أ)", "notes": "إتمام تطعيمات السنة الأولى."},
    {"id": "v7", "age": "عمر 18 شهراً", "months": 18, "name": "الجرعة المنشطة للخماسي + الثلاثي الفيروسي (2)", "notes": "جرعة تعزيزية أساسية."},
]

MOTHER_NUTRITION = (
    "🥗 إرشادات تغذية الأم المرضع:\n"
    "• السوائل: 10-12 كوباً من الماء والسوائل الدافئة يومياً.\n"
    "• البروتين والحديد: البيض، اللحوم، العدس، والورقيات الخضراء.\n"
    "• أوميجا 3: الأسماك مرتين أسبوعياً لدعم نمو دماغ الطفل.\n"
    "• مدرات الحليب الطبيعية: الشوفان، التمر، والحلبة باعتدال."
)

def _get_age_months(birth_str: str) -> float:
    try:
        b = datetime.strptime(birth_str, "%Y-%m-%d")
        return max(0.0, (datetime.now() - b).days / 30.4375)
    except Exception:
        return 0.0

def build_growth_chart(records: list) -> ft.Control:
    """بناء رسم بياني حقيقي وتفاعلي للوزن والطول بعناصر Flet الأساسية"""
    if not records:
        return card(
            ft.Column([
                ft.Icon(ft.Icons.SHOW_CHART, size=40, color=TEXT_MUTED),
                ft.Text("لا توجد قياسات مسجلة لعرض المنحنى البياني", size=13, color=TEXT_MUTED, text_align="center"),
            ], horizontal_alignment="center", spacing=6),
            bgcolor=BG_IVORY,
        )

    sorted_recs = sorted(records, key=lambda x: x.get("date", ""))[-6:]
    max_w = max([float(r.get("weight") or 0) for r in sorted_recs] + [10.0])
    max_h = max([float(r.get("height") or 0) for r in sorted_recs] + [80.0])

    bars_row = ft.Row(alignment=ft.MainAxisAlignment.SPACE_AROUND, vertical_alignment=ft.CrossAxisAlignment.END, spacing=6)

    for r in sorted_recs:
        w_val = float(r.get("weight") or 0)
        h_val = float(r.get("height") or 0)
        w_px = max(8, int((w_val / max_w) * 110)) if w_val > 0 else 4
        h_px = max(8, int((h_val / max_h) * 110)) if h_val > 0 else 4
        d_str = r.get("date", "")[5:]

        bars_row.controls.append(
            ft.Column([
                ft.Text(f"{w_val:g}ك" if w_val else "", size=9, color=PRIMARY_TEAL, weight="bold"),
                ft.Row([
                    ft.Container(width=12, height=w_px, bgcolor=PRIMARY_TEAL, border_radius=4, tooltip=f"الوزن: {w_val} كجم"),
                    ft.Container(width=12, height=h_px, bgcolor=PINK_ACCENT, border_radius=4, tooltip=f"الطول: {h_val} سم"),
                ], spacing=3, vertical_alignment=ft.CrossAxisAlignment.END),
                ft.Text(d_str, size=10, color=TEXT_MUTED),
            ], horizontal_alignment="center", spacing=4)
        )

    legend = ft.Row([
        ft.Row([ft.Container(width=10, height=10, bgcolor=PRIMARY_TEAL, border_radius=5), ft.Text("الوزن (كجم)", size=11, color=TEXT_DARK)], spacing=4),
        ft.Row([ft.Container(width=10, height=10, bgcolor=PINK_ACCENT, border_radius=5), ft.Text("الطول (سم)", size=11, color=TEXT_DARK)], spacing=4),
    ], alignment=ft.MainAxisAlignment.CENTER, spacing=16)

    return card(
        ft.Column([
            ft.Text("مخطط تطور القياسات الفعلية", weight="bold", size=14, color=TEXT_DARK, text_align="center"),
            legend,
            ft.Container(padding=ft.Padding(0, 10, 0, 0), content=bars_row),
        ], spacing=8),
        bgcolor="white",
    )

def build_growth_and_health_hub(page: ft.Page, baby: dict, on_save, initial_tab: int = 0):
    """القسم الرابع المتكامل: النمو | الصحة | التطعيمات"""
    baby.setdefault("growth_records", [])
    baby.setdefault("health_records", [])
    baby.setdefault("vaccines", {})
    baby.setdefault("vaccine_dates", {})

    state = {"tab": initial_tab}
    body = ft.Container()
    tab_btns = {}

    def switch_subtab(idx: int):
        state["tab"] = idx
        for k, btn in tab_btns.items():
            active = (k == idx)
            btn.bgcolor = PRIMARY_TEAL if active else SECONDARY_TEAL
            btn.color = "white" if active else PRIMARY_TEAL
        render_subtab()
        page.update()

    def open_add_growth(e):
        d_in = ft.TextField(label="تاريخ القياس (YYYY-MM-DD)", value=date.today().isoformat(), border=ft.OutlineInputBorder(border_radius=12))
        w_in = ft.TextField(label="الوزن (كجم)", keyboard_type=ft.KeyboardType.NUMBER, border=ft.OutlineInputBorder(border_radius=12))
        h_in = ft.TextField(label="الطول (سم)", keyboard_type=ft.KeyboardType.NUMBER, border=ft.OutlineInputBorder(border_radius=12))
        hc_in = ft.TextField(label="محيط الرأس (سم)", keyboard_type=ft.KeyboardType.NUMBER, border=ft.OutlineInputBorder(border_radius=12))
        note_in = ft.TextField(label="ملاحظة (اختياري)", border=ft.OutlineInputBorder(border_radius=12))
        err_txt = ft.Text("", color="red", size=12)

        def save_g(e):
            try:
                date.fromisoformat(d_in.value.strip())
                rec = {"date": d_in.value.strip(), "note": note_in.value.strip()}
                if w_in.value.strip():
                    rec["weight"] = round(float(w_in.value.strip()), 2)
                    baby["weight"] = str(rec["weight"])
                if h_in.value.strip():
                    rec["height"] = round(float(h_in.value.strip()), 1)
                    baby["height"] = str(rec["height"])
                if hc_in.value.strip():
                    rec["head"] = round(float(hc_in.value.strip()), 1)
                    baby["head"] = str(rec["head"])
                if not any(k in rec for k in ("weight", "height", "head")):
                    raise ValueError("أدخلي قياساً واحداً على الأقل")
                baby["growth_records"].append(rec)
                baby["growth_records"].sort(key=lambda x: x["date"])
                on_save()
                page.pop_dialog()
                render_subtab()
                page.update()
            except Exception:
                err_txt.value = "يرجى التأكد من صحة التاريخ والأرقام المدخلة."
                page.update()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("إضافة قياس نمو جديد", weight="bold", color=PRIMARY_TEAL),
            content=ft.Column([d_in, w_in, h_in, hc_in, note_in, err_txt], tight=True, scroll="auto", spacing=10),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button("حفظ القياس", bgcolor=PRIMARY_TEAL, color="white", on_click=save_g),
            ],
        ))
    def render_growth():
        recs = baby["growth_records"]
        latest = recs[-1] if recs else {}
        w_val = f"{latest.get('weight', baby.get('weight', '—'))} كجم"
        h_val = f"{latest.get('height', baby.get('height', '—'))} سم"
        hc_val = f"{latest.get('head', baby.get('head', '—'))} سم"

        history_cards = []
        for idx, r in reversed(list(enumerate(recs))):
            parts = []
            if r.get("weight") is not None:
                parts.append(f"الوزن: {r['weight']} كجم")
            if r.get("height") is not None:
                parts.append(f"الطول: {r['height']} سم")
            if r.get("head") is not None:
                parts.append(f"الرأس: {r['head']} سم")

            def del_g(e, i=idx):
                baby["growth_records"].pop(i)
                on_save()
                render_subtab()
                page.update()

            history_cards.append(card(
                ft.Row([
                    ft.Icon(ft.Icons.STRAIGHTEN, color=PRIMARY_TEAL),
                    ft.Column([
                        ft.Text(r.get("date", ""), weight="bold", size=13, color=TEXT_DARK),
                        ft.Text(" • ".join(parts), size=12, color=PRIMARY_TEAL, weight="bold"),
                        ft.Text(r.get("note", ""), size=11, color=TEXT_MUTED) if r.get("note") else ft.Container(),
                    ], expand=True, spacing=2),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", icon_size=20, on_click=del_g),
                ]),
                padding=12, radius=14
            ))

        if not history_cards:
            history_cards.append(card(ft.Text("لا توجد قياسات سابقة مسجلة.", size=12, color=TEXT_MUTED), padding=12))

        return ft.Column([
            build_growth_chart(recs),
            ft.Text("القراءات الحالية", weight="bold", size=15, color=TEXT_DARK),
            ft.Row([
                stat_box(ft.Icons.MONITOR_WEIGHT, w_val, "الوزن", PRIMARY_TEAL, SECONDARY_TEAL),
                stat_box(ft.Icons.HEIGHT, h_val, "الطول", PINK_ACCENT, "#FCE4EC"),
                stat_box(ft.Icons.FACE, hc_val, "محيط الرأس", PURPLE_ACCENT, PURPLE_BG),
            ], spacing=8),
            ft.Button("+ إضافة قياس جديد", icon=ft.Icons.ADD, bgcolor=PRIMARY_TEAL, color="white", height=46, on_click=open_add_growth),
            ft.Text(
                f"ملاحظة: مرجع النمو يعتمد على الجنس ({baby.get('gender', 'غير محدد')}) والعمر الفعلي ويُفسر مع طبيب الأطفال.",
                size=11, color=TEXT_MUTED
            ),
            ft.Text("سجل القياسات السابقة", weight="bold", size=14, color=TEXT_DARK),
            *history_cards,
        ], spacing=10)

    def open_add_health(e):
        cat_in = ft.Dropdown(
            label="نوع السجل الصحي",
            value="زيارة طبيب",
            options=[ft.dropdown.Option(x) for x in ["زيارة طبيب", "أعراض وحرارة", "دواء موصوف", "ملاحظة صحية"]],
            border=ft.OutlineInputBorder(border_radius=12),
        )
        d_in = ft.TextField(label="التاريخ", value=date.today().isoformat(), border=ft.OutlineInputBorder(border_radius=12))
        title_in = ft.TextField(label="العنوان (مثال: فحص دوري / حرارة 38)", border=ft.OutlineInputBorder(border_radius=12))
        detail_in = ft.TextField(label="التفاصيل أو الجرعة أو توصية الطبيب", multiline=True, min_lines=2, border=ft.OutlineInputBorder(border_radius=12))

        def save_h(e):
            if not title_in.value.strip():
                return
            baby["health_records"].append({
                "category": cat_in.value,
                "date": d_in.value.strip(),
                "title": title_in.value.strip(),
                "detail": detail_in.value.strip(),
            })
            on_save()
            page.pop_dialog()
            render_subtab()
            page.update()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("إضافة سجل صحي", weight="bold", color=PRIMARY_TEAL),
            content=ft.Column([cat_in, d_in, title_in, detail_in], tight=True, scroll="auto", spacing=10),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button("حفظ", bgcolor=PRIMARY_TEAL, color="white", on_click=save_h),
            ],
        ))

    def render_health():
        items = baby["health_records"]
        cards = []
        for idx, h in reversed(list(enumerate(items))):
            def del_h(e, i=idx):
                baby["health_records"].pop(i)
                on_save()
                render_subtab()
                page.update()

            cards.append(card(
                ft.Row([
                    ft.Container(padding=10, bgcolor=PURPLE_BG, border_radius=12, content=ft.Icon(ft.Icons.MEDICAL_INFORMATION, color=PURPLE_ACCENT)),
                    ft.Column([
                        ft.Row([pill(h.get("category", "صحة"), PURPLE_ACCENT, PURPLE_BG), ft.Text(h.get("date", ""), size=11, color=TEXT_MUTED)], spacing=6),
                        ft.Text(h.get("title", ""), weight="bold", size=14, color=TEXT_DARK),
                        ft.Text(h.get("detail", ""), size=12, color=TEXT_MUTED) if h.get("detail") else ft.Container(),
                    ], expand=True, spacing=4),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", on_click=del_h),
                ]),
                padding=12, radius=16
            ))

        if not cards:
            cards.append(card(ft.Text("لا توجد سجلات صحية أو زيارات طبية مسجلة بعد.", size=12, color=TEXT_MUTED), padding=14))

        return ft.Column([
            ft.Button("+ تسجيل زيارة طبية / عرض / دواء", icon=ft.Icons.ADD_CIRCLE_OUTLINE, bgcolor=PURPLE_ACCENT, color="white", height=46, on_click=open_add_health),
            *cards,
        ], spacing=10)

    def render_vaccines():
        age_m = _get_age_months(baby.get("birth_date", ""))
        v_cards = []
        for vac in VACCINES_LIST:
            v_id = vac["id"]
            is_done = baby["vaccines"].get(v_id, False)
            v_date = baby["vaccine_dates"].get(v_id, "")

            if is_done:
                status_text = "✅ مكتمل"
                st_color = PRIMARY_TEAL
                st_bg = SECONDARY_TEAL
            elif age_m > (vac["months"] + 0.7):
                status_text = "⚠️ متأخر"
                st_color = "#C62828"
                st_bg = "#FFEBEE"
            else:
                status_text = "⏳ قادم"
                st_color = "#B27800"
                st_bg = "#FFF8E1"

            def toggle_vac(e, vid=v_id):
                val = e.control.value
                baby["vaccines"][vid] = val
                if val and not baby["vaccine_dates"].get(vid):
                    baby["vaccine_dates"][vid] = date.today().isoformat()
                on_save()
                render_subtab()
                page.update()

            v_cards.append(card(
                ft.Column([
                    ft.Row([
                        ft.Checkbox(value=is_done, active_color=PRIMARY_TEAL, on_change=toggle_vac),
                        ft.Column([
                            ft.Text(vac["age"], weight="bold", color=PRIMARY_TEAL, size=13),
                            ft.Text(vac["name"], weight="bold", color=TEXT_DARK, size=13),
                            ft.Text(f"تاريخ الجرعة: {v_date}", size=11, color=TEXT_MUTED) if (is_done and v_date) else ft.Container(),
                        ], expand=True, spacing=2),
                        pill(status_text, st_color, st_bg),
                    ]),
                    ft.Text(f"💡 {vac['notes']}", size=11, color=TEXT_MUTED),
                ], spacing=6),
                padding=12,
                radius=16,
                border_color="#80CBC4" if is_done else "#F0E6D2",
            ))
        return ft.Column(v_cards, spacing=10)

    def render_subtab():
        if state["tab"] == 0:
            body.content = render_growth()
        elif state["tab"] == 1:
            body.content = render_health()
        else:
            body.content = render_vaccines()

    for idx, label in [(0, "📈 النمو"), (1, "🩺 الصحة"), (2, "💉 التطعيمات")]:
        tab_btns[idx] = ft.Button(label, expand=True, on_click=lambda e, i=idx: switch_subtab(i))

    switch_subtab(initial_tab)
    return ft.Column([
        section_header(ft.Icons.HEALTH_AND_SAFETY, f"النمو والصحة والتطعيمات — {baby['name']}", "متابعة دقيقة مبنية على القياسات الفعلية"),
        ft.Row(list(tab_btns.values()), spacing=6),
        body,
    ], spacing=12)
