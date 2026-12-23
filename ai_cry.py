import asyncio
import os
import tempfile
import wave

import flet as ft
import numpy as np

try:
    import flet_audio_recorder as far
except Exception:
    far = None


def analyze_wav_locally(file_path: str) -> dict:
    """
    تحليل وصفي محلي لجودة التسجيل وخصائصه الصوتية.
    لا يستنتج سبب البكاء ولا يقدم تشخيصاً طبياً.
    """
    try:
        with wave.open(file_path, "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            sample_rate = wf.getframerate()
            frame_count = wf.getnframes()
            raw = wf.readframes(frame_count)
    except Exception:
        return {
            "reason": "تعذرت قراءة التسجيل الصوتي",
            "confidence": 0,
            "advice": "أعيدي التسجيل بعد التأكد من إذن الميكروفون ومساحة التخزين.",
        }

    duration = frame_count / float(sample_rate or 1)
    if sample_width != 2 or frame_count == 0 or sample_rate < 8000:
        return {
            "reason": "صيغة التسجيل أو جودته غير مناسبة للتحليل",
            "confidence": 0,
            "advice": "أعيدي المحاولة. يجب أن يكون التسجيل واضحاً وبصيغة WAV مدعومة.",
        }

    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        samples = samples[: (len(samples) // channels) * channels].reshape(-1, channels).mean(axis=1)
    if len(samples) < sample_rate * 2:
        return {
            "reason": "مدة التسجيل قصيرة جداً",
            "confidence": 0,
            "advice": "سجلي من 5 إلى 8 ثوانٍ مع إبقاء الهاتف بعيداً عن الطفل بمسافة آمنة.",
        }

    # تقليل أثر الانحياز المستمر قبل قياس مستوى الصوت.
    samples = samples - float(np.mean(samples))
    rms = float(np.sqrt(np.mean(samples ** 2)))
    peak = float(np.max(np.abs(samples)))
    clipping = float(np.mean(np.abs(samples) >= 0.985))
    if rms < 0.008:
        return {
            "reason": "لم يُلتقط صوت واضح أو كان التسجيل هادئاً جداً",
            "confidence": 20,
            "advice": "تحققي من عمل الميكروفون، وابتعدي عن الضوضاء، ثم أعيدي التسجيل. لا توقظي الطفل للحصول على تسجيل.",
        }

    # مؤشرات عامة للصوت وليست علامات تشخيصية لسبب البكاء.
    frame_len = max(256, int(sample_rate * 0.04))
    usable = samples[: (len(samples) // frame_len) * frame_len]
    frames = usable.reshape(-1, frame_len)
    frame_rms = np.sqrt(np.mean(frames ** 2, axis=1))
    active_ratio = float(np.mean(frame_rms > max(0.01, rms * 0.25)))
    zcr = float(np.mean(np.abs(np.diff(np.signbit(samples))).astype(np.float32)))
    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples))))
    freqs = np.fft.rfftfreq(len(samples), d=1.0 / sample_rate)
    band = (freqs >= 100) & (freqs <= min(4000, sample_rate / 2))
    if np.any(band) and float(np.sum(spectrum[band])) > 0:
        centroid = float(np.sum(freqs[band] * spectrum[band]) / np.sum(spectrum[band]))
    else:
        centroid = 0.0

    quality = 90
    notes = []
    if duration < 4:
        quality -= 15
        notes.append("مدة التسجيل أقصر من المفضّل")
    if clipping > 0.01:
        quality -= 25
        notes.append("الصوت مرتفع/مشوّه؛ أبعدي الهاتف قليلاً")
    if rms > 0.75:
        quality -= 15
        notes.append("مستوى الصوت مرتفع جداً")
    if active_ratio < 0.15:
        quality -= 15
        notes.append("الصوت غير مستمر أو توجد فترات هدوء")
    quality = max(10, min(95, quality))
    if not notes:
        notes.append("مستوى التسجيل مقبول")

    if active_ratio >= 0.2:
        summary = "التسجيل يحتوي على صوت مستمر نسبياً"
    else:
        summary = "التسجيل يحتوي على صوت متقطع أو فترات هدوء"

    advice = (
        "لا يمكن تحديد الجوع أو المغص أو النعاس من نبرة الصوت وحدها. "
        "تحققي بالترتيب من الجوع والرضاعة، والحفاض، وحرارة الطفل وراحته، "
        "والتجشؤ والغازات، ثم علامات التعب والحاجة للنوم. "
        "قارني النتيجة بسلوك طفلك المعتاد ولا تعتمدي على التحليل وحده."
    )
    return {
        "reason": summary,
        "confidence": quality,
        "advice": advice,
        "observations": (
            f"مدة التسجيل: {duration:.1f} ثانية | "
            f"مستوى الصوت: {rms:.2f} | "
            f"مركز التردد التقريبي: {centroid:.0f} هرتز | "
            f"نشاط الصوت: {active_ratio * 100:.0f}% | "
            + "؛ ".join(notes)
        ),
    }


def build_cry_analyzer(page: ft.Page):
    recorder = getattr(page, "_leen_recorder", None)
    if recorder is None and far is not None:
        try:
            recorder = far.AudioRecorder()
            page.services.append(recorder)
            page._leen_recorder = recorder
        except Exception as ex:
            print(f"[cry] recorder init error: {ex}")
            recorder = None

    cry_status = ft.Text(
        "سجّلي صوت البكاء لمدة 5 ثوانٍ لتحليل خصائص التسجيل محلياً",
        size=15, weight="bold", color="white", text_align="center",
    )
    cry_advice = ft.Text(
        "ضعي الهاتف على بُعد مناسب وآمن، ولا تضعيه داخل سرير الطفل.",
        size=12, color="#E0F2F1", text_align="center",
    )
    confidence_chip = ft.Text("", size=12, weight="bold", color="#FFD54F")
    observations = ft.Text("", size=11, color="#E0F2F1", text_align="center")

    async def run_cry_ai(e):
        if recorder is None:
            cry_status.value = "⚠️ التسجيل الصوتي غير متاح في هذه النسخة"
            cry_advice.value = "تحققي من تشغيل التطبيق على أندرويد وتثبيت إضافة التسجيل ومنح إذن الميكروفون."
            page.update()
            return

        temp_wav = os.path.join(tempfile.gettempdir(), "leen_cry_sample.wav")
        try:
            has_perm = await recorder.has_permission()
            if not has_perm:
                cry_status.value = "⚠️ يرجى السماح بصلاحية الميكروفون أولاً"
                page.update()
                return

            mic_btn.disabled = True
            mic_btn.icon = ft.Icons.GRAPHIC_EQ
            mic_btn.icon_color = "orange"
            cry_status.value = "🎙️ جارٍ تسجيل الصوت (5 ثوانٍ)..."
            cry_advice.value = "حافظي على هدوء المكان ولا تؤخري تهدئة الطفل من أجل التسجيل."
            confidence_chip.value = ""
            observations.value = ""
            page.update()

            await recorder.start_recording(output_path=temp_wav)
            await asyncio.sleep(5)
            await recorder.stop_recording()

            cry_status.value = "⚙️ يجري تحليل خصائص الصوت على الجهاز..."
            page.update()
            await asyncio.sleep(0.1)

            if os.path.exists(temp_wav):
                result = analyze_wav_locally(temp_wav)
                cry_status.value = f"ملاحظة صوتية: {result['reason']}"
                confidence_chip.value = f"جودة التسجيل التقريبية: {result['confidence']}%"
                cry_advice.value = result["advice"]
                observations.value = result.get("observations", "")
            else:
                cry_status.value = "⚠️ لم يُحفظ ملف الصوت؛ تحققي من الميكروفون."
        except Exception as ex:
            print(f"[cry] error: {ex}")
            cry_status.value = "⚠️ تعذر التسجيل؛ تحققي من إذن الميكروفون."
        finally:
            mic_btn.disabled = False
            mic_btn.icon = ft.Icons.MIC
            mic_btn.icon_color = "teal"
            if os.path.exists(temp_wav):
                try:
                    os.remove(temp_wav)
                except Exception:
                    pass
            page.update()

    mic_btn = ft.IconButton(
        icon=ft.Icons.MIC, icon_size=38, icon_color="teal",
        bgcolor="white", on_click=run_cry_ai,
    )

    return ft.Container(
        gradient=ft.LinearGradient(colors=["#00695C", "#26A69A"]),
        padding=18, border_radius=20,
        content=ft.Column(
            horizontal_alignment="center", spacing=8,
            controls=[
                ft.Row(
                    [ft.Icon(ft.Icons.MIC, color="white"),
                     ft.Text("مساعد فهم بكاء الطفل (تحليل محلي)", size=18, weight="bold", color="white")],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                mic_btn, cry_status, confidence_chip, observations, cry_advice,
                ft.Text(
                    "تنبيه مهم: لا يستطيع التحليل الصوتي وحده معرفة سبب البكاء أو تشخيص المرض. "
                    "اطلبي المساعدة الطبية فوراً عند صعوبة التنفس أو ازرقاق الشفاه أو الخمول الشديد أو التشنج. "
                    "والحمى 38°م أو أكثر لدى رضيع دون 3 أشهر تستلزم تقييماً طبياً عاجلاً.",
                    size=10, color="#E0F2F1", text_align="center",
                ),
            ],
        ),
    )
