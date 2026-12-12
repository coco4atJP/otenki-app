"""Japan Meteorological Agency (bosai) JSON client and parsers.

The two endpoints used here are the same ones the JMA website itself reads:

* ``/bosai/common/const/area.json``        - region/office code table
* ``/bosai/forecast/data/forecast/{code}``- per-office forecast (short-term
  and weekly blocks in a single response)

Both are undocumented site APIs, so every parse is defensive: missing keys or
empty values degrade to ``None`` instead of raising.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime

import requests

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{code}.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

_TIMEOUT = 15


class JmaError(RuntimeError):
    """Raised for network failures or unexpected payloads."""


# ---------------------------------------------------------------------------
# area.json
# ---------------------------------------------------------------------------


@dataclass
class Office:
    code: str
    name: str
    en_name: str = ""
    kana: str = ""
    office_name: str = ""      # supervising observatory, e.g. 札幌管区気象台
    parent: str = ""           # center code
    children: list[str] = field(default_factory=list)  # class20 sub-area codes


@dataclass
class Center:
    code: str
    name: str                  # 北海道地方
    en_name: str = ""
    office_name: str = ""
    children: list[Office] = field(default_factory=list)


def _office(raw: dict, code: str) -> Office:
    return Office(
        code=code,
        name=raw.get("name", ""),
        en_name=raw.get("enName", ""),
        kana=raw.get("kana", ""),
        office_name=raw.get("officeName", ""),
        parent=raw.get("parent", ""),
        children=list(raw.get("children", [])),
    )


def load_area_tree(raw: dict) -> list[Center]:
    """Build the ordered center -> office tree from an area.json payload."""
    centers_raw = raw.get("centers") or {}
    offices_raw = raw.get("offices") or {}
    tree: list[Center] = []
    for c_code, c_raw in centers_raw.items():
        center = Center(
            code=c_code,
            name=c_raw.get("name", ""),
            en_name=c_raw.get("enName", ""),
            office_name=c_raw.get("officeName", ""),
        )
        for child_code in c_raw.get("children", []):
            if child_code in offices_raw:
                center.children.append(_office(offices_raw[child_code], child_code))
        tree.append(center)
    return tree


def fetch_area_tree(session: requests.Session | None = None) -> list[Center]:
    sess = session or requests.Session()
    try:
        resp = sess.get(AREA_URL, headers=HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        return load_area_tree(resp.json())
    except requests.RequestException as exc:
        raise JmaError(f"地域リストを取得できませんでした: {exc}") from exc


# ---------------------------------------------------------------------------
# forecast/{office}.json
# ---------------------------------------------------------------------------


@dataclass
class PopSlot:
    time: datetime
    label: str          # e.g. "6時"
    day_label: str      # "今日" / "明日"
    pop: int | None


@dataclass
class DayForecast:
    date: datetime
    code: str
    pop: int | None
    reliability: str
    temp_min: int | None
    temp_max: int | None

    @property
    def weekday(self) -> str:
        return ["月", "火", "水", "木", "金", "土", "日"][self.date.weekday()]

    @property
    def date_label(self) -> str:
        return f"{self.date.month}/{self.date.day}"


@dataclass
class Forecast:
    office: Office
    published_by: str           # 発表官署
    report_datetime: datetime   # 発表時刻
    today_text: str             # 今日の天気（テロップ）
    tomorrow_text: str          # 明日の天気
    weather_code: str           # 今日のコード（短期ブロックの先頭）
    wind: str | None
    wave: str | None
    pops: list[PopSlot]
    days: list[DayForecast]     # 週間ブロック（通常は明日から）
    point_name: str             # 気温の観測地点名
    today_temp_min: int | None
    today_temp_max: int | None

    @property
    def kind(self) -> str:
        """Design condition, preferring the human-readable telop text."""
        from theme import kind_for_code, kind_for_telop

        if self.today_text:
            return kind_for_telop(self.today_text)
        return kind_for_code(self.weather_code)

    @property
    def today(self) -> DayForecast | None:
        report_date = self.report_datetime.date()
        return next((d for d in self.days if d.date.date() == report_date), None)

    @property
    def forecast_days(self) -> list[DayForecast]:
        """Days after the report date, capped at six for the card rail.

        The weekly block starts tomorrow, so align on dates rather than
        assuming index 0 is today (which dropped tomorrow entirely).
        """
        report_date = self.report_datetime.date()
        return [d for d in self.days if d.date.date() > report_date][:6]


def _dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _int(value: str | None) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


_FULLWIDTH_DIGITS = {chr(0xFF10 + i): str(i) for i in range(10)}
_FULLWIDTH_PUNCT = {
    "．": ".",
    "，": ",",
    "（": "(",
    "）": ")",
    "－": "-",
}


def _normalize(text: str) -> str:
    text = text.translate(str.maketrans({**_FULLWIDTH_DIGITS, **_FULLWIDTH_PUNCT}))
    return re.sub(r"[　\s]+", " ", text).strip()


def _clean(text: str | None) -> str | None:
    """Normalise JMA telop strings for UI display."""
    if text is None:
        return None
    cleaned = _normalize(text)
    return cleaned or None


def _first(ts: dict, key: str, fallback=None):
    areas = ts.get("areas") or []
    if not areas:
        return fallback
    return areas[0].get(key, fallback)


def _pick_area(ts: dict, codes: set[str]):
    """Pick the sub-area whose code belongs to the selected office."""
    for area in ts.get("areas", []):
        if area.get("area", {}).get("code") in codes:
            return area
    return ts["areas"][0] if ts.get("areas") else None


def fetch_forecast(
    office: Office,
    tree_children: list[str],
    session: requests.Session | None = None,
) -> Forecast:
    sess = session or requests.Session()
    url = FORECAST_URL.format(code=office.code)
    try:
        resp = sess.get(url, headers=HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        payload = resp.json()
    except requests.RequestException as exc:
        raise JmaError(f"天気予報を取得できませんでした: {exc}") from exc
    except ValueError as exc:
        raise JmaError(f"天気予報の形式が不正です: {exc}") from exc

    if not isinstance(payload, list) or len(payload) < 2:
        raise JmaError("天気予報のデータ構造が想定と異なります")
    return parse_forecast(payload, office, tree_children)


def parse_forecast(payload: list, office: Office, tree_children: list[str]) -> Forecast:
    short, weekly = payload[0], payload[1]
    report_datetime = (
        _dt(short.get("reportDatetime"))
        or _dt(weekly.get("reportDatetime"))
        or datetime.now()
    )
    report_date = report_datetime.date()

    # -- short-term block -------------------------------------------------
    s_ts = short.get("timeSeries", [])
    wx_ts = next((t for t in s_ts if "weathers" in json_first_keys(t)), None)
    child_codes = set(tree_children)
    area_wx = _pick_area(wx_ts or {"areas": []}, child_codes) or {}

    today_text = _clean(area_wx.get("weathers", [None])[0]) or ""
    tomorrow_text = _clean(area_wx.get("weathers", [None, None])[1]) or ""
    wind = _clean(area_wx.get("winds", [None])[0])
    wave = _clean(area_wx.get("waves", [None])[0])

    pops: list[PopSlot] = []
    pop_ts = next((t for t in s_ts if "pops" in json_first_keys(t)), None)
    if pop_ts:
        area_pop = _pick_area(pop_ts, child_codes) or {}
        pop_values = area_pop.get("pops", [])
        times = pop_ts.get("timeDefines", [])
        today_date = datetime.now().date()
        for i, pop_value in enumerate(pop_values):
            when = _dt(times[i]) if i < len(times) else None
            day_label = "今日" if (when and when.date() == today_date) else "明日"
            pops.append(
                PopSlot(
                    time=when or datetime.now(),
                    label=f"{when.hour}時" if when else "--",
                    day_label=day_label,
                    pop=_int(pop_value),
                )
            )

    # -- weekly block -----------------------------------------------------
    w_ts = weekly.get("timeSeries", [])
    week_ts = next((t for t in w_ts if "weatherCodes" in json_first_keys(t)), None)
    temp_ts = next((t for t in w_ts if "tempsMin" in json_first_keys(t)), None)

    days: list[DayForecast] = []
    if week_ts:
        area_week = _pick_area(week_ts, child_codes)
        codes = area_week.get("weatherCodes", [])
        pops_w = area_week.get("pops", [])
        reliabilities = area_week.get("reliabilities", [])
        times_w = week_ts.get("timeDefines", [])
        for i, code in enumerate(codes):
            when = _dt(times_w[i]) if i < len(times_w) else None
            days.append(
                DayForecast(
                    date=when or datetime.now(),
                    code=code or "",
                    pop=_int(pops_w[i]) if i < len(pops_w) else None,
                    reliability=reliabilities[i] if i < len(reliabilities) else "",
                    temp_min=None,
                    temp_max=None,
                )
            )

    point_name = ""
    if temp_ts:
        area_temp = None
        for area in temp_ts.get("areas", []):
            if area.get("area", {}).get("code") not in child_codes:
                area_temp = area
                break
        area_temp = area_temp or (temp_ts["areas"][0] if temp_ts.get("areas") else {})
        point_name = area_temp.get("area", {}).get("name", "")
        tmin_arr = area_temp.get("tempsMin", [])
        tmax_arr = area_temp.get("tempsMax", [])
        for i, day in enumerate(days):
            if i < len(tmin_arr):
                day.temp_min = _int(tmin_arr[i])
            if i < len(tmax_arr):
                day.temp_max = _int(tmax_arr[i])

    # Short-term temps are (date, hour) aligned: the 00:00 entry is that
    # date's minimum, the 09:00 entry its maximum. On a 17:00 report both
    # entries are tomorrow's, so never relabel them as today's. They do
    # fill the weekly block's blank first day (tomorrow).
    for ts in s_ts:
        if "temps" not in json_first_keys(ts):
            continue
        area_t = ts["areas"][0] if ts.get("areas") else {}
        for when_raw, value_raw in zip(ts.get("timeDefines", []), area_t.get("temps", [])):
            when, value = _dt(when_raw), _int(value_raw)
            if when is None or value is None:
                continue
            for day in days:
                if day.date.date() != when.date():
                    continue
                if when.hour == 0 and day.temp_min is None:
                    day.temp_min = value
                elif when.hour == 9 and day.temp_max is None:
                    day.temp_max = value
        break

    today_entry = next((d for d in days if d.date.date() == report_date), None)
    today_min = today_entry.temp_min if today_entry else None
    today_max = today_entry.temp_max if today_entry else None
    if today_min is None or today_max is None:
        for ts in s_ts:
            if "temps" not in json_first_keys(ts):
                continue
            area_t = ts["areas"][0] if ts.get("areas") else {}
            for when_raw, value_raw in zip(ts.get("timeDefines", []), area_t.get("temps", [])):
                when, value = _dt(when_raw), _int(value_raw)
                if when is None or value is None or when.date() != report_date:
                    continue
                if when.hour == 0 and today_min is None:
                    today_min = value
                elif when.hour == 9 and today_max is None:
                    today_max = value
            break

    return Forecast(
        office=office,
        published_by=weekly.get("publishingOffice") or short.get("publishingOffice") or "",
        report_datetime=report_datetime,
        today_text=today_text,
        tomorrow_text=tomorrow_text,
        weather_code=(area_wx.get("weatherCodes", [""])[0] or ""),
        wind=wind,
        wave=wave,
        pops=pops,
        days=days,
        point_name=point_name,
        today_temp_min=today_min,
        today_temp_max=today_max,
    )


def json_first_keys(ts: dict) -> set[str]:
    """Keys present in the first area entry of a timeSeries object."""
    areas = ts.get("areas") or []
    if not areas:
        return set()
    return set(areas[0].keys())
