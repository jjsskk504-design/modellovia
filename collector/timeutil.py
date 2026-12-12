"""현지 시간·한국 시간 변환.

shortcut: Windows Python에 시간대 DB(tzdata)가 없어 수집 도시 4곳의 서머타임 규칙만 직접 계산.
도시가 늘거나 규칙이 바뀌면 tzdata 패키지를 설치하고 zoneinfo로 바꿀 것.
"""
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9), "KST")  # 한국은 서머타임 없음


def _nth_sunday(year, month, n):
    d = datetime(year, month, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_sunday(year, month):
    d = datetime(year, month + 1, 1) - timedelta(days=1) if month < 12 else datetime(year, 12, 31)
    return d - timedelta(days=(d.weekday() + 1) % 7)


def _eu_offset(utc, std):
    """EU: 3월 마지막 일요일 01:00 UTC ~ 10월 마지막 일요일 01:00 UTC 동안 +1시간"""
    start = _last_sunday(utc.year, 3).replace(hour=1)
    end = _last_sunday(utc.year, 10).replace(hour=1)
    return std + (1 if start <= utc.replace(tzinfo=None) < end else 0)


def _us_offset(utc):
    """미국 동부: 3월 둘째 일요일 02:00 현지(07:00 UTC) ~ 11월 첫째 일요일 02:00 현지(06:00 UTC)"""
    start = _nth_sunday(utc.year, 3, 2).replace(hour=7)
    end = _nth_sunday(utc.year, 11, 1).replace(hour=6)
    return -4 if start <= utc.replace(tzinfo=None) < end else -5


ZONES = {
    "Europe/Paris": lambda u: _eu_offset(u, 1),
    "Europe/Milan": lambda u: _eu_offset(u, 1),
    "Europe/London": lambda u: _eu_offset(u, 0),
    "America/New_York": _us_offset,
}


def utc_offset_hours(zone, utc):
    return ZONES[zone](utc)


def from_utc(utc, zone):
    """UTC(시간대 포함) → (현지 시각, 한국 시각) 둘 다 시간대 없는 datetime으로 (DB DATETIME 저장용)"""
    utc = utc.astimezone(timezone.utc)
    local = utc + timedelta(hours=utc_offset_hours(zone, utc))
    return local.replace(tzinfo=None), utc.astimezone(KST).replace(tzinfo=None)


def from_local(local, zone):
    """현지 시각(시간대 없음) → UTC(시간대 포함). 서머타임 경계 1시간은 표준시로 계산."""
    guess = local.replace(tzinfo=timezone.utc) - timedelta(hours=utc_offset_hours(zone, local.replace(tzinfo=timezone.utc)))
    return local.replace(tzinfo=timezone.utc) - timedelta(hours=utc_offset_hours(zone, guess))


# 자체 점검: 알려진 서머타임 날짜와 비교
assert from_utc(datetime(2026, 10, 5, 18, 0, tzinfo=timezone.utc), "Europe/Paris")[0] == datetime(2026, 10, 5, 20, 0)
assert from_utc(datetime(2026, 11, 2, 18, 0, tzinfo=timezone.utc), "Europe/Paris")[0] == datetime(2026, 11, 2, 19, 0)
assert from_utc(datetime(2026, 9, 17, 9, 0, tzinfo=timezone.utc), "Europe/London")[0] == datetime(2026, 9, 17, 10, 0)
assert from_utc(datetime(2026, 2, 20, 9, 0, tzinfo=timezone.utc), "Europe/London")[0] == datetime(2026, 2, 20, 9, 0)
assert from_utc(datetime(2026, 9, 12, 16, 0, tzinfo=timezone.utc), "America/New_York")[0] == datetime(2026, 9, 12, 12, 0)
assert from_utc(datetime(2026, 2, 12, 17, 0, tzinfo=timezone.utc), "America/New_York")[0] == datetime(2026, 2, 12, 12, 0)
assert from_utc(datetime(2026, 10, 5, 18, 0, tzinfo=timezone.utc), "Europe/Paris")[1] == datetime(2026, 10, 6, 3, 0)
assert from_local(datetime(2026, 9, 22, 10, 30), "Europe/Milan") == datetime(2026, 9, 22, 8, 30, tzinfo=timezone.utc)
