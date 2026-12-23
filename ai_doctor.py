import asyncio
from urllib.parse import quote
import flet as ft

from ai_cry import build_cry_analyzer
from components import (
    PRIMARY_TEAL, SECONDARY_TEAL, BG_IVORY, ACCENT_GOLD,
    TEXT_DARK, TEXT_MUTED, PURPLE_ACCENT, PURPLE_BG,
    card, section_header, pill
)
from local_media import copy_text, local_triage, open_url, share_text

AGE_GUIDES = {
    "0 - 3 أشهر (حديث الولادة)": (
        "• الرضاعة: من 8 إلى 12 مرة يومياً عند الطلب.\n"
        "• النوم: 14-17 ساعة متقطعة؛ ينام الطفل دائماً على ظهره في سرير آمن.\n"
        "• التجشؤ: ضروري بعد كل رضعة لتجنب المغص والغازات.\n"
        "• تنبيه طبي: أي حرارة تبلغ 38°م أو أكثر في هذا العمر تستلزم مراجعة الطبيب فوراً."
    ),
    "4 - 6 أشهر": (
        "• التطور الحركي: يبدأ الطفل برفع رأسه بثبات والتقلب.\n"
        "• التغذية: الاستعداد لإدخال الطعام التكميلي المهروس عند إتمام 6 أشهر بعد استشارة الطبيب.\n"
        "• النوم: تبدأ ساعات النوم الليلي بالانتظام تدريجياً."
    ),
    "7 - 12 شهراً": (
        "• التغذية: 3 وجبات تكميلية مهروسة/لينة بجانب الرضاعة، مع تقديم الماء.\n"
        "• السلامة: تأمين المنزل مع بداية الحبو والجلوس وإبعاد القطع الصغيرة.\n"
        "• التسنين: قد يزداد سيلان اللعاب والرغبة في العض؛ استخدمي عضاضة نظيفة ومبردة."
    ),
}

PRESET_QA = {
    "ماذا أفعل عندما يبكي طفلي؟": (
        "1) تحققي من الحاجات الأساسية بالترتيب: الجوع، الحفاض، درجة حرارة الجسم.\n"
        "2) ساعديه على التجشؤ أو دلكي بطنه بلطف بحركة دائرية.\n"
        "3) احتضنيه بهدوء أو شغلي أصوات النوم الهادئة في المكتبة الصوتية.\n"
        "⚠️ راجعي الطبيب إذا كان البكاء حاداً ومستمراً لأكثر من ساعتين أو مصحوباً بحرارة أو خمول."
    ),
    "كيف أساعد طفلي على النوم؟": (
        "1) ثبتي روتيناً مسائياً هادئاً (حمام دافئ، رضعة، إضاءة خافتة).\n"
        "2) ضعي الطفل في سريره وهو يشعر بالنعاس وقبل أن يستغرق تماماً في النوم.\n"
        "3) حافظي على درجة حرارة الغرفة معتدلة (20-22°م) واستخدمي الضوضاء الوردية أو المطر الخفيف."
    ),
    "ما علامات الجفاف؟": (
        "• جفاف الفم واللسان وتشقق الشفاه.\n"
        "• قلة الحفاضات المبللة (أقل من 5 حفاضات يومياً) أو تغير لون البول للداكن.\n"
        "• البكاء بدون دموع أو غؤور اليافوخ (المنطقة اللينة أعلى الرأس) أو الخمول.\n"
        "⚠️ عند ملاحظة هذه العلامات، يجب مراجعة الطبيب فوراً."
    ),
    "ما طرق التجشؤ الصحيحة؟": (
        "• وضعية الكتف: احملي الطفل عمودياً وذقنه على كتفك وربتي بلطف على ظهره 5-10 دقائق.\n"
        "• وضعية الجلوس: أجلسيه في حجرك مع سند صدره وذقنه بيدك والتربيت باليد الأخرى.\n"
        "• وضعية الاستلقاء على البطن فوق حجرك مع إبقاء رأسه أعلى من صدره."
    ),
    "متى أراجع الطبيب؟": (
        "يجب طلب الرعاية الطبية الفورية عند ظهور أي من هذه العلامات:\n"
        "• حرارة 38°م أو أكثر لرضيع دون 3 أشهر، أو حرارة مستمرة لأكثر من 24 ساعة.\n"
        "• صعوبة أو سرعة في التنفس أو ازرقاق حول الشفاه.\n"
        "• رفض تام للرضاعة أو قيء متكرر أو إسهال شديد.\n"
        "• خمول غير معتاد أو صعوبة في إيقاظ الطفل."
    ),
}
def build_doctor_chat_only(page: ft.Page, baby_data: dict):
    chat_history = ft.Column(spacing=8, scroll="adaptive", height=260)
    user_input = ft.TextField(
        hint_text="اكتبي سؤالك هنا...",
        expand=True,
        bgcolor="white",
        border=ft.OutlineInputBorder(border_radius=14),
    )
    loading = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False)
    chat_log = []

    def add_message(sender: str, text: str, is_user: bool = False):
        chat_log.append(f"{sender}: {text}")
        chat_history.controls.append(
            ft.Container(
                bgcolor=SECONDARY_TEAL if is_user else "white",
                padding=12,
                border_radius=16,
                border=ft.Border.all(1, "#B2DFDB" if is_user else "#E5EFEF"),
                alignment=ft.Alignment.CENTER_RIGHT if is_user else ft.Alignment.CENTER_LEFT,
                content=ft.Column(
                    [
                        ft.Text(sender, weight="bold", size=11, color=PRIMARY_TEAL if is_user else TEXT_DARK),
                        ft.Text(text, size=13, color=TEXT_DARK),
                    ],
                    spacing=4,
                ),
            )
        )
        page.update()

    add_message(
        "مساعد لين",
        f"مرحباً! كيف يمكنني مساعدتك اليوم في رعاية {baby_data.get('name', 'طفلك')}؟ أعمل محلياً بدون إنترنت ولا أقدم تشخيصاً طبياً.",
    )

    async def ask_local(e, preset_q: str = None):
        question = preset_q or user_input.value.strip()
        if not question:
            return
        if not preset_q:
            user_input.value = ""
        add_message("الأم", question, is_user=True)
        loading.visible = True
        page.update()
        await asyncio.sleep(0.15)
        reply = PRESET_QA.get(question) or local_triage(question, baby_data)
        loading.visible = False
        add_message("مساعد لين", reply, is_user=False)

    # الأسئلة المقترحة الجاهزة
    suggested_col = ft.Column(spacing=6)
    for q_text in PRESET_QA.keys():
        suggested_col.controls.append(
            ft.Container(
                padding=ft.Padding(12, 8, 12, 8),
                bgcolor=BG_IVORY,
                border_radius=12,
                border=ft.Border.all(1, "#EFE5D1"),
                ink=True,
                on_click=lambda e, q=q_text: page.run_task(ask_local, e, q),
                content=ft.Row([
                    ft.Icon(ft.Icons.HELP_OUTLINE, size=16, color=PRIMARY_TEAL),
                    ft.Text(q_text, size=12, weight="bold", color=TEXT_DARK, expand=True),
                    ft.Icon(ft.Icons.ARROW_FORWARD_IOS, size=12, color=TEXT_MUTED),
                ]),
            )
        )

    # إرشادات حسب عمر الطفل
    age_dd = ft.Dropdown(
        label="إرشادات حسب الفئة العمرية",
        value=list(AGE_GUIDES.keys())[0],
        options=[ft.dropdown.Option(k) for k in AGE_GUIDES.keys()],
        border=ft.OutlineInputBorder(border_radius=12),
    )
    age_text = ft.Text(AGE_GUIDES[age_dd.value], size=12, color=TEXT_DARK)
    age_dd.on_change = lambda e: (setattr(age_text, "value", AGE_GUIDES[age_dd.value]), page.update())

    def build_external_prompt():
        current_q = user_input.value.strip()
        history_text = "\n".join(chat_log[-6:]) if len(chat_log) > 1 else ""
        if not current_q and not history_text:
            return None
        prompt = (
            "أنت مساعد رعاية أطفال. أجب بالعربية المبسطة مع خطوات عملية دون تشخيص طبي قطعي.\n"
            f"بيانات الطفل: الاسم {baby_data.get('name', '')}، الوزن {baby_data.get('weight', '')} كجم.\n"
        )
        if history_text:
            prompt += f"\nسجل المحادثة:\n{history_text}\n"
        if current_q:
            prompt += f"\nسؤال الأم: {current_q}\n"
        return prompt

    async def send_via_share(e):
        prompt = build_external_prompt()
        if not prompt:
            page.show_dialog(ft.SnackBar(ft.Text("اكتبي سؤالاً أو اختاري من الأسئلة المقترحة أولاً.")))
            page.update()
            return
        if not await share_text(page, prompt):
            await copy_text(page, prompt)
            page.show_dialog(ft.SnackBar(ft.Text("تم نسخ النص للمشاركة.")))
            page.update()

    return ft.Column([
        card(ft.Column([
            section_header(ft.Icons.SUPPORT_AGENT, "المساعد والإرشادات", "إجابات عربية سريعة بدون إنترنت"),
            chat_history,
            ft.Row([
                loading,
                user_input,
                ft.IconButton(icon=ft.Icons.SEND, icon_color="white", bgcolor=PRIMARY_TEAL, on_click=ask_local),
            ]),
            ft.Text("الأسئلة المقترحة:", weight="bold", size=13, color=PRIMARY_TEAL),
            suggested_col,
        ], spacing=10), bgcolor="white"),
        card(ft.Column([
            section_header(ft.Icons.CHILD_CARE, "إرشادات حسب عمر الطفل", color=PURPLE_ACCENT),
            age_dd,
            age_text,
        ], spacing=8), bgcolor=PURPLE_BG, border_color="#E1BEE7"),
        card(ft.Column([
            ft.Text("مشاركة المحادثة مع تطبيق AI خارجي (اختياري)", size=12, weight="bold", color=TEXT_MUTED),
            ft.Button("مشاركة النص", icon=ft.Icons.SHARE, bgcolor=SECONDARY_TEAL, color=PRIMARY_TEAL, on_click=send_via_share),
        ], spacing=6), bgcolor="white"),
    ], spacing=12)


def build_ai_and_scanner_view(page: ft.Page, baby_data: dict, initial_mode: str = "cry"):
    """ربط قسم تحليل البكاء (كما هو تماماً) مع قسم المساعد والإرشادات"""
    if initial_mode == "cry":
        return build_cry_analyzer(page)
    return build_doctor_chat_only(page, baby_data)
