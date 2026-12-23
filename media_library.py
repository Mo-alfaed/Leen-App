import asyncio
import os
import flet as ft
from components import (
    PRIMARY_TEAL, SECONDARY_TEAL, BG_IVORY, ACCENT_GOLD,
    TEXT_DARK, TEXT_MUTED, PURPLE_ACCENT, PURPLE_BG,
    card, section_header, pill
)
from local_media import AUDIO_EXTS, copy_from_picker, get_audio_player, get_import_dir
from offline_audio import ADHKAR_CATEGORIES, QURAN_SURAHS, SLEEP_AND_NATURE_SOUNDS


def _fmt_ms(ms: int) -> str:
    sec = max(0, int(ms or 0) // 1000)
    return f"{sec // 60:02d}:{sec % 60:02d}"


def build_library_tab(page: ft.Page, initial_section: str = "audio"):
    """
    القسم الخامس والسادس والسابع المتكامل:
    - المكتبة الصوتية (أصوات النوم والطبيعة + المشغل الكامل بمؤقت النوم)
    - القرآن الكريم (السور + الآيات + البحث + حفظ موضع القراءة)
    - الأذكار والرقية الشرعية (الأقسام الثمانية + عداد التكرار)
    """
    player = get_audio_player(page, "leen_main_player")
    p_state = {
        "index": 0,
        "paused": True,
        "loop": True,
        "duration": 0,
        "seeking": False,
        "sleep_timer_min": 0,
        "favorites": set(),
    }

    # --- عناصر المشغل الصوتي المتكامل ---
    cover_title = ft.Text(SLEEP_AND_NATURE_SOUNDS[0]["title"], size=17, weight="bold", color="white")
    cover_sub = ft.Text(SLEEP_AND_NATURE_SOUNDS[0]["category"], size=12, color=SECONDARY_TEAL)
    time_pos = ft.Text("00:00", size=11, color="white")
    time_dur = ft.Text("30:00", size=11, color="white")
    timer_status = ft.Text("مؤقت النوم: متوقف", size=11, color=ACCENT_GOLD)
    slider = ft.Slider(min=0, max=100, value=0, active_color=ACCENT_GOLD, inactive_color="#4DFFFFFF", expand=True)

    async def on_seek_end(e):
        p_state["seeking"] = False
        if p_state["duration"] > 0:
            try:
                await player.seek(int(slider.value))
            except Exception:
                pass

    slider.on_change_start = lambda e: p_state.update({"seeking": True})
    slider.on_change_end = on_seek_end

    def on_duration(e):
        try:
            dur = int(e.data or 0)
            if dur > 0:
                p_state["duration"] = dur
                slider.max = dur
                time_dur.value = _fmt_ms(dur)
                page.update()
        except Exception:
            pass

    def on_position(e):
        if p_state["seeking"]:
            return
        try:
            pos = int(e.data or 0)
            if p_state["duration"] > 0 and pos <= p_state["duration"]:
                slider.value = pos
            time_pos.value = _fmt_ms(pos)
            page.update()
        except Exception:
            pass

    async def on_complete(e):
        if p_state["loop"]:
            try:
                await player.seek(0)
                await player.play()
            except Exception:
                pass

    player.on_duration_change = on_duration
    player.on_position_change = on_position
    player.on_state_changed = lambda e: on_complete(e) if getattr(e, "data", "") == "completed" else None

    play_pause_btn = ft.IconButton(icon=ft.Icons.PLAY_CIRCLE_FILLED, icon_color="white", icon_size=46)
    loop_btn = ft.IconButton(icon=ft.Icons.REPEAT_ONE, icon_color=ACCENT_GOLD, icon_size=24, tooltip="تكرار المقطع")

    async def play_track_by_index(idx: int):
        idx = idx % len(SLEEP_AND_NATURE_SOUNDS)
        p_state["index"] = idx
        track = SLEEP_AND_NATURE_SOUNDS[idx]
        cover_title.value = track["title"]
        cover_sub.value = track["category"]
        time_dur.value = track["duration"]
        try:
            player.src = track["file"]
            await player.play()
            p_state["paused"] = False
            play_pause_btn.icon = ft.Icons.PAUSE_CIRCLE_FILLED
        except Exception as ex:
            cover_sub.value = f"تعذر التشغيل: {ex}"
        page.update()

    async def toggle_play(e):
        if p_state["paused"]:
            if not getattr(player, "src", None):
                await play_track_by_index(p_state["index"])
                return
            try:
                await player.resume()
                p_state["paused"] = False
                play_pause_btn.icon = ft.Icons.PAUSE_CIRCLE_FILLED
            except Exception:
                await play_track_by_index(p_state["index"])
        else:
            try:
                await player.pause()
                p_state["paused"] = True
                play_pause_btn.icon = ft.Icons.PLAY_CIRCLE_FILLED
            except Exception:
                pass
        page.update()

    async def seek_relative(delta_ms: int):
        try:
            new_pos = max(0, min(p_state["duration"], int(slider.value) + delta_ms))
            slider.value = new_pos
            await player.seek(new_pos)
            page.update()
        except Exception:
            pass

    def toggle_loop(e):
        p_state["loop"] = not p_state["loop"]
        loop_btn.icon_color = ACCENT_GOLD if p_state["loop"] else "#80FFFFFF"
        page.update()

    async def cycle_sleep_timer(e):
        options = [0, 15, 30, 45, 60]
        cur = p_state["sleep_timer_min"]
        nxt = options[(options.index(cur) + 1) % len(options)]
        p_state["sleep_timer_min"] = nxt
        timer_status.value = f"مؤقت النوم: بعد {nxt} دقيقة" if nxt > 0 else "مؤقت النوم: متوقف"
        page.update()
        if nxt > 0:
            await asyncio.sleep(nxt * 60)
            if p_state["sleep_timer_min"] == nxt:
                try:
                    await player.pause()
                    p_state["paused"] = True
                    play_pause_btn.icon = ft.Icons.PLAY_CIRCLE_FILLED
                    p_state["sleep_timer_min"] = 0
                    timer_status.value = "مؤقت النوم: انتهى الوقت"
                    page.update()
                except Exception:
                    pass

    play_pause_btn.on_click = toggle_play
    loop_btn.on_click = toggle_loop

    full_player_card = ft.Container(
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_RIGHT, end=ft.Alignment.BOTTOM_LEFT, colors=["#065E61", PRIMARY_TEAL, "#129B9F"]),
        padding=18,
        border_radius=22,
        content=ft.Column([
            ft.Row([
                ft.Container(padding=14, bgcolor="#26FFFFFF", border_radius=18, content=ft.Icon(ft.Icons.NIGHTLIGHT_ROUND, color=ACCENT_GOLD, size=34)),
                ft.Column([cover_title, cover_sub, timer_status], expand=True, spacing=2),
                ft.IconButton(icon=ft.Icons.TIMER_OUTLINED, icon_color=ACCENT_GOLD, tooltip="مؤقت النوم", on_click=lambda e: page.run_task(cycle_sleep_timer, e)),
            ]),
            ft.Row([time_pos, slider, time_dur], spacing=6),
            ft.Row([
                loop_btn,
                ft.IconButton(icon=ft.Icons.REPLAY_10, icon_color="white", icon_size=26, on_click=lambda e: page.run_task(seek_relative, -10000)),
                play_pause_btn,
                ft.IconButton(icon=ft.Icons.FORWARD_10, icon_color="white", icon_size=26, on_click=lambda e: page.run_task(seek_relative, 10000)),
                ft.IconButton(icon=ft.Icons.SKIP_NEXT, icon_color="white", icon_size=28, tooltip="المقطع التالي", on_click=lambda e: page.run_task(play_track_by_index, p_state["index"] + 1)),
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
        ], spacing=8),
    )

    # --- التبديل بين الأقسام الرئيسية الثلاثة: الصوتيات | القرآن | الأذكار والرقية ---
    section_body = ft.Container()
    nav_btns = {}

    def switch_section(sec: str):
        for k, btn in nav_btns.items():
            active = (k == sec)
            btn.bgcolor = PRIMARY_TEAL if active else SECONDARY_TEAL
            btn.color = "white" if active else PRIMARY_TEAL
        if sec == "audio":
            section_body.content = build_audio_section()
        elif sec == "quran":
            section_body.content = build_quran_section()
        else:
            section_body.content = build_adhkar_section()
        page.update()

    # 1. قسم أصوات النوم والطبيعة
    def build_audio_section():
        cat_state = {"filter": "الكل"}
        tracks_col = ft.Column(spacing=8)

        def render_tracks():
            tracks_col.controls.clear()
            for idx, tr in enumerate(SLEEP_AND_NATURE_SOUNDS):
                if cat_state["filter"] == "المفضلة" and tr["id"] not in p_state["favorites"]:
                    continue
                if cat_state["filter"] not in ("الكل", "المفضلة") and tr["category"] != cat_state["filter"]:
                    continue

                is_fav = tr["id"] in p_state["favorites"]

                def toggle_fav(e, tid=tr["id"]):
                    if tid in p_state["favorites"]:
                        p_state["favorites"].remove(tid)
                    else:
                        p_state["favorites"].add(tid)
                    render_tracks()
                    page.update()

                tracks_col.controls.append(card(
                    ft.Row([
                        ft.Container(padding=10, bgcolor=SECONDARY_TEAL, border_radius=14, content=ft.Icon(tr["icon"], color=PRIMARY_TEAL, size=24)),
                        ft.Column([
                            ft.Text(tr["title"], weight="bold", size=14, color=TEXT_DARK),
                            ft.Text(f"{tr['category']} • {tr['duration']}", size=11, color=TEXT_MUTED),
                        ], expand=True, spacing=2),
                        ft.IconButton(
                            icon=ft.Icons.FAVORITE if is_fav else ft.Icons.FAVORITE_BORDER,
                            icon_color="#E53935" if is_fav else TEXT_MUTED,
                            on_click=toggle_fav,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.PLAY_CIRCLE_FILL,
                            icon_color=PRIMARY_TEAL,
                            icon_size=32,
                            on_click=lambda e, i=idx: page.run_task(play_track_by_index, i),
                        ),
                    ]),
                    padding=10,
                    radius=16,
                ))

        filter_chips = ft.Row([
            ft.Button("الكل", bgcolor=PRIMARY_TEAL, color="white", on_click=lambda e: (cat_state.update({"filter": "الكل"}), render_tracks(), page.update())),
            ft.Button("أصوات النوم", bgcolor=SECONDARY_TEAL, color=PRIMARY_TEAL, on_click=lambda e: (cat_state.update({"filter": "أصوات النوم"}), render_tracks(), page.update())),
            ft.Button("أصوات الطبيعة", bgcolor=SECONDARY_TEAL, color=PRIMARY_TEAL, on_click=lambda e: (cat_state.update({"filter": "أصوات الطبيعة"}), render_tracks(), page.update())),
            ft.Button("المفضلة ❤️", bgcolor="#FCE4EC", color="#C2185B", on_click=lambda e: (cat_state.update({"filter": "المفضلة"}), render_tracks(), page.update())),
        ], scroll="adaptive", spacing=6)

        render_tracks()
        return ft.Column([
            full_player_card,
            filter_chips,
            tracks_col,
            ft.Text("تنبيه: استخدمي الصوت بمستوى هادئ وبعيداً عن سرير الطفل.", size=11, color=TEXT_MUTED),
        ], spacing=10)

    # 2. قسم القرآن الكريم
    def build_quran_section():
        q_state = {"selected_surah": None, "bookmark": "سورة الفاتحة - آية 1", "search": ""}
        q_container = ft.Container()

        def render_q():
            if q_state["selected_surah"] is None:
                search_in = ft.TextField(
                    hint_text="ابحثي باسم السورة أو كلمة من آية...",
                    value=q_state["search"],
                    bgcolor="white",
                    border=ft.OutlineInputBorder(border_radius=14),
                    prefix_icon=ft.Icons.SEARCH,
                    on_change=lambda e: (q_state.update({"search": e.control.value.strip()}), render_q(), page.update()),
                )
                surah_cards = []
                for s in QURAN_SURAHS:
                    query = q_state["search"]
                    if query and query not in s["name"] and not any(query in a for a in s["ayahs"]):
                        continue
                    surah_cards.append(card(
                        ft.Row([
                            ft.Container(
                                width=38, height=38, bgcolor=SECONDARY_TEAL, border_radius=12, alignment=ft.Alignment.CENTER,
                                content=ft.Text(str(s["number"]), weight="bold", color=PRIMARY_TEAL, size=13),
                            ),
                            ft.Column([
                                ft.Text(s["name"], weight="bold", size=15, color=TEXT_DARK),
                                ft.Text(f"{s['type']} • {s['ayah_count']} آيات", size=11, color=TEXT_MUTED),
                            ], expand=True, spacing=2),
                            ft.Icon(ft.Icons.ARROW_FORWARD_IOS, size=16, color=PRIMARY_TEAL),
                        ]),
                        padding=12,
                        radius=16,
                    ))
                    surah_cards[-1].ink = True
                    surah_cards[-1].on_click = lambda e, surah=s: (q_state.update({"selected_surah": surah}), render_q(), page.update())

                q_container.content = ft.Column([
                    card(
                        ft.Row([
                            ft.Icon(ft.Icons.BOOKMARK, color=ACCENT_GOLD),
                            ft.Text(f"آخر موضع قراءة: {q_state['bookmark']}", size=12, weight="bold", color=TEXT_DARK),
                        ]),
                        bgcolor=BG_IVORY, border_color=ACCENT_GOLD, padding=12
                    ),
                    search_in,
                    *surah_cards,
                    ft.Text("ملاحظة: يعرض هذا القسم النص القرآني المضبوط للقراءة والتدبر دون استخدام صوت اصطناعي كتلاوة.", size=11, color=TEXT_MUTED),
                ], spacing=10)
            else:
                s = q_state["selected_surah"]
                ayah_widgets = []
                for idx, ayah in enumerate(s["ayahs"]):
                    def save_bm(e, s_name=s["name"], a_num=idx + 1):
                        q_state["bookmark"] = f"{s_name} - آية {a_num}"
                        page.show_dialog(ft.SnackBar(ft.Text(f"✅ تم حفظ موضع القراءة: {q_state['bookmark']}")))
                        page.update()

                    ayah_widgets.append(
                        ft.Container(
                            padding=14,
                            bgcolor=BG_IVORY,
                            border_radius=14,
                            border=ft.Border.all(1, "#EFE5D1"),
                            content=ft.Column([
                                ft.Text(ayah, size=18, weight="bold", color=TEXT_DARK, text_align="right"),
                                ft.Row([
                                    ft.TextButton("حفظ موضع القراءة", icon=ft.Icons.BOOKMARK_ADD_OUTLINED, on_click=save_bm),
                                ], alignment=ft.MainAxisAlignment.END),
                            ], spacing=4),
                        )
                    )

                q_container.content = ft.Column([
                    ft.Row([
                        ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color=PRIMARY_TEAL, on_click=lambda e: (q_state.update({"selected_surah": None}), render_q(), page.update())),
                        ft.Text(s["name"], size=18, weight="bold", color=PRIMARY_TEAL, expand=True),
                        pill(f"{s['type']} • {s['ayah_count']} آيات"),
                    ]),
                    *ayah_widgets,
                ], spacing=10)

        render_q()
        return q_container

    # 3. قسم الأذكار والرقية الشرعية بعدّاد التكرار التفاعلي
    def build_adhkar_section():
        cats = list(ADHKAR_CATEGORIES.keys())
        a_state = {"cat": cats[0], "counts": {}}
        adhkar_col = ft.Column(spacing=10)

        def render_adhkar():
            adhkar_col.controls.clear()
            items = ADHKAR_CATEGORIES[a_state["cat"]]
            for idx, item in enumerate(items):
                key = f"{a_state['cat']}_{idx}"
                cur_val = a_state["counts"].get(key, 0)
                target = item["count"]
                done = cur_val >= target

                def inc_cnt(e, k=key, t=target):
                    a_state["counts"][k] = min(t, a_state["counts"].get(k, 0) + 1)
                    render_adhkar()
                    page.update()

                def reset_cnt(e, k=key):
                    a_state["counts"][k] = 0
                    render_adhkar()
                    page.update()

                adhkar_col.controls.append(card(
                    ft.Column([
                        ft.Text(item["text"], size=15, weight="bold", color=TEXT_DARK),
                        ft.Text(f"المصدر: {item['source']}", size=11, color=TEXT_MUTED),
                        ft.Divider(height=1, color="#EEF4F4"),
                        ft.Row([
                            ft.Button(
                                f"التكرار: {cur_val} / {target}" + (" ✅" if done else ""),
                                bgcolor=PRIMARY_TEAL if not done else "#2E7D32",
                                color="white",
                                on_click=inc_cnt,
                            ),
                            ft.IconButton(icon=ft.Icons.REFRESH, icon_color=TEXT_MUTED, tooltip="إعادة العداد", on_click=reset_cnt),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ], spacing=8),
                    bgcolor="white" if not done else "#F1F8E9",
                    padding=14,
                    radius=16,
                ))

        cat_row = ft.Row(scroll="adaptive", spacing=6)
        for c in cats:
            cat_row.controls.append(
                ft.Button(c, bgcolor=SECONDARY_TEAL, color=PRIMARY_TEAL, on_click=lambda e, cat=c: (a_state.update({"cat": cat}), render_adhkar(), page.update()))
            )

        render_adhkar()
        return ft.Column([cat_row, adhkar_col], spacing=10)

    for k, label in [("audio", "🎵 المكتبة الصوتية"), ("quran", "📖 القرآن الكريم"), ("adhkar", "🤲 الأذكار والرقية")]:
        nav_btns[k] = ft.Button(label, expand=True, on_click=lambda e, s=k: switch_section(s))

    switch_section(initial_section)
    return ft.Column([
        section_header(ft.Icons.HEADPHONES, "المكتبة الصوتية والقرآن والأذكار", "مساحة هادئة للأم والطفل بدون إنترنت"),
        ft.Row(list(nav_btns.values()), spacing=6),
        section_body,
    ], spacing=12)
