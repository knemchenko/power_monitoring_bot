from typing import Union


def get_hour_declension(hours: int) -> str:
    if hours % 10 == 1 and hours % 100 != 11:
        return "годину"
    elif 2 <= hours % 10 <= 4 and (hours % 100 < 10 or hours % 100 >= 20):
        return "години"
    else:
        return "годин"


def get_minute_declension(minutes: int) -> str:
    if minutes % 10 == 1 and minutes % 100 != 11:
        return "хвилину"
    elif 2 <= minutes % 10 <= 4 and (minutes % 100 < 10 or minutes % 100 >= 20):
        return "хвилини"
    else:
        return "хвилин"


def get_day_declension(days: int) -> str:
    if days % 10 == 1 and days % 100 != 11:
        return "день"
    elif 2 <= days % 10 <= 4 and (days % 100 < 10 or days % 100 >= 20):
        return "дні"
    else:
        return "днів"


def format_time_difference(minutes: int) -> str:
    days, remainder = divmod(minutes, 1440)
    hours, minutes = divmod(remainder, 60)

    parts = []
    if days > 0:
        parts.append(f"{int(days)} {get_day_declension(days)}")
    if hours > 0:
        parts.append(f"{int(hours)} {get_hour_declension(hours)}")
    if minutes > 0:
        parts.append(f"{int(minutes)} {get_minute_declension(minutes)}")

    return " ".join(parts)


def format_message(current_status: int, time_difference: Union[int, float]) -> str:
    if current_status == 1:
        status_msg = "🟢 Вуху! Світло з'явилось!"
        time_msg = f"Світла не було {format_time_difference(time_difference)}."
    else:
        status_msg = "🔴 Сумні новини, світло зникло ((("
        time_msg = f"Світло було {format_time_difference(time_difference)}."

    return f"{status_msg}\n{time_msg}"
