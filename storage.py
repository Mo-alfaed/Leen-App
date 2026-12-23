import copy
import json
import os
import tempfile

DEFAULT_BABIES = [
    {
        "id": "b1",
        "name": "سارة",
        "gender": "أنثى",
        "birth_date": "2026-06-11",
        "weight": "7.2",
        "height": "66",
        "head": "42.5",
        "avatar": "",
        "vaccines": {"v1": True, "v2": True, "v3": True},
        "vaccine_dates": {"v1": "2026-06-12", "v2": "2026-08-11", "v3": "2026-10-11"},
        "daily_log": {},
        "growth_records": [
            {"date": "2026-06-11", "weight": 3.3, "height": 50.0, "head": 34.5, "note": "الولادة"},
            {"date": "2026-08-11", "weight": 5.1, "height": 57.5, "head": 38.2, "note": "شهرين"},
            {"date": "2026-10-11", "weight": 6.4, "height": 62.0, "head": 40.8, "note": "4 أشهر"},
            {"date": "2026-12-11", "weight": 7.2, "height": 66.0, "head": 42.5, "note": "6 أشهر"},
        ],
        "health_records": [],
        "reminders": [
            {"id": "r1", "type": "رضاعة", "title": "تذكير الرضاعة", "time": "كل 3 ساعات", "repeat": "يومي", "note": "", "active": True},
            {"id": "r2", "type": "حفاض", "title": "تذكير الحفاض", "time": "عند الحاجة", "repeat": "يومي", "note": "", "active": True},
            {"id": "r3", "type": "نوم", "title": "تذكير النوم", "time": "08:00 م", "repeat": "يومي", "note": "تهيئة غرفة النوم", "active": True},
            {"id": "r4", "type": "دواء", "title": "فيتامين د (400 وحدة)", "time": "09:00 ص", "repeat": "يومي", "note": "4 نقاط", "active": True},
        ],
    }
]


def ensure_baby_schema(baby: dict) -> dict:
    baby.setdefault("id", "b_default")
    baby.setdefault("name", "طفلي")
    baby.setdefault("gender", "أنثى")
    baby.setdefault("birth_date", "2026-06-01")
    baby.setdefault("weight", "3.5")
    baby.setdefault("height", "50")
    baby.setdefault("head", "35")
    baby.setdefault("avatar", "")
    baby.setdefault("vaccines", {})
    baby.setdefault("vaccine_dates", {})
    baby.setdefault("daily_log", {})
    baby.setdefault("growth_records", [])
    baby.setdefault("health_records", [])
    baby.setdefault("reminders", [])
    return baby


def get_data_file_path() -> str:
    base = os.getenv("FLET_APP_STORAGE_DATA") or tempfile.gettempdir()
    os.makedirs(base, exist_ok=True)
    new_path = os.path.join(base, "leen_babies_data.json")
    legacy_path = os.path.join(base, "reaya_babies_data.json")
    if not os.path.exists(new_path) and os.path.exists(legacy_path):
        try:
            import shutil
            shutil.copy2(legacy_path, new_path)
        except Exception:
            return legacy_path
    return new_path


async def load_babies(page):
    try:
        path = get_data_file_path()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and len(data) > 0:
                return [ensure_baby_schema(b) for b in data]
    except Exception as e:
        print(f"[storage] load failed: {e}")
    return [ensure_baby_schema(b) for b in copy.deepcopy(DEFAULT_BABIES)]


async def save_babies(page, babies_list):
    try:
        path = get_data_file_path()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(babies_list, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[storage] save failed: {e}")
