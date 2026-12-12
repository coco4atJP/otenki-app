"""Reusable UI building blocks for the Otenki app.

Everything visual is expressed through the tokens in ``theme.py`` so repeated
elements (hero, cards, tiles, chips) stay consistent and responsive variants
share one code path.
"""

from __future__ import annotations

import flet as ft

import jma
from theme import Palette, icon_for_code, icon_for_telop, text

# ---------------------------------------------------------------------------
# Small primitives
# ---------------------------------------------------------------------------


def pad(left=0, top=0, right=0, bottom=0):
    return ft.Padding(left=left, top=top, right=right, bottom=bottom)


def marg(left=0, top=0, right=0, bottom=0):
    return ft.Margin(left=left, top=top, right=right, bottom=bottom)


def radius_all(value: float):
    return ft.BorderRadius(
        top_left=value, top_right=value, bottom_left=value, bottom_right=value
    )


def border_all(width: float, color: str):
    side = ft.BorderSide(width=width, color=color)
    return ft.Border(left=side, right=side, top=side, bottom=side)


def surface_card(p: Palette, *, radius: float = 24, border: bool = True):
    return ft.Container(
        bgcolor=p.surface,
        border_radius=radius_all(radius),
        border=border_all(1, p.outline) if border else None,
        shadow=p.card_shadow(),
    )


def brand_mark(p: Palette, size: int = 40) -> ft.Container:
    return ft.Container(
        width=size,
        height=size,
        bgcolor=p.accent,
        border_radius=radius_all(size / 2.6),
        alignment=ft.Alignment(0, 0),
        shadow=[
            ft.BoxShadow(
                spread_radius=0,
                blur_radius=12,
                color="#331A73E8",
                offset=ft.Offset(0, 4),
            )
        ],
        content=ft.Icon(ft.Icons.WB_SUNNY, size=int(size * 0.55), color="#FFFFFF"),
    )


def chip(p: Palette, icon: str, value: str | None) -> ft.Container | None:
    if not value:
        return None
    return ft.Container(
        padding=pad(10, 6, 12, 6),
        bgcolor=p.surface_variant,
        border_radius=radius_all(999),
        content=ft.Row(
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=15, color=p.accent),
                text(value, 12.5, ft.FontWeight.W_500, p.text_secondary),
            ],
        ),
    )


def section_header(p: Palette, title: str, caption: str | None = None) -> ft.Column:
    return ft.Column(
        spacing=2,
        controls=[
            text(title, 17, ft.FontWeight.W_600, p.text_primary, letter_spacing=-0.1),
            text(caption or "", 11.5, ft.FontWeight.W_400, p.text_tertiary),
        ],
    )


# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------


def hero_card(p: Palette, fc: jma.Forecast, wide: bool) -> ft.Container:
    """The primary surface: condition, big temperature and headline facts."""
    location = text(
        fc.office.name, 22, ft.FontWeight.W_600, p.text_primary, letter_spacing=-0.2
    )
    date_line = text(
        "今日の天気", 12, ft.FontWeight.W_500, p.text_secondary, letter_spacing=0.4
    )

    condition_row = ft.Row(
        spacing=14,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(icon_for_telop(fc.today_text), size=52, color=p.accent),
            ft.Column(
                spacing=4,
                controls=[location, date_line],
            ),
        ],
    )

    chips = [
        c
        for c in (
            chip(p, ft.Icons.AIR, fc.wind),
            chip(p, ft.Icons.WAVES, fc.wave),
            chip(p, ft.Icons.LOCATION_ON, fc.point_name),
        )
        if c is not None
    ]
    if chips:
        chips_row = (
            ft.Row(spacing=8, wrap=True, controls=chips)
            if wide
            else ft.Column(
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.START,
                controls=[ft.Row(spacing=8, controls=[c]) for c in chips],
            )
        )
    else:
        chips_row = None

    left = ft.Column(
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.START,
        controls=[
            condition_row,
            text(
                fc.today_text or "--",
                16,
                ft.FontWeight.W_500,
                p.on_accent_container,
                height=1.4,
            ),
            text(
                f"明日: {fc.tomorrow_text}" if fc.tomorrow_text else "明日: --",
                12.5,
                ft.FontWeight.W_500,
                p.text_secondary,
            ),
            chips_row,
        ],
    )
    # drop trailing None entries from Column.controls
    left.controls = [c for c in left.controls if c is not None]

    hi = fc.today_temp_max
    lo = fc.today_temp_min
    right = ft.Column(
        spacing=6,
        horizontal_alignment=(
            ft.CrossAxisAlignment.END if wide else ft.CrossAxisAlignment.START
        ),
        controls=[
            text("最高気温", 11, ft.FontWeight.W_500, p.text_secondary, letter_spacing=0.6),
            text(f"{hi}°" if hi is not None else "--°", 76, ft.FontWeight.W_200, p.text_primary, height=1.0),
            ft.Row(
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.DEVICE_THERMOSTAT, size=15, color=p.text_tertiary),
                    text(
                        f"最低 {lo}°" if lo is not None else "最低 --°",
                        12.5,
                        ft.FontWeight.W_500,
                        p.text_secondary,
                    ),
                ],
            ),
        ],
    )

    body_controls = (
        [left, ft.Container(expand=True), right]
        if wide
        else [left, ft.Container(height=24), right]
    )

    return ft.Container(
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=[p.hero_from, p.hero_to],
        ),
        border_radius=radius_all(28),
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        padding=pad(28, 26, 28, 28),
        content=ft.Row(
            spacing=28,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=body_controls,
        ) if wide
        else ft.Column(spacing=8, controls=body_controls),
        expand=False,
    )


# ---------------------------------------------------------------------------
# Precipitation bars
# ---------------------------------------------------------------------------


POP_TRACK_HEIGHT = 84


def pop_chart(p: Palette, pops: list[jma.PopSlot]) -> ft.Container:
    slots: list[ft.Control] = []
    for slot in pops:
        pct = slot.pop if slot.pop is not None else None
        fill_height = max(4, int(POP_TRACK_HEIGHT * (pct or 0) / 100))
        slots.append(
            ft.Column(
                width=64,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    text(
                        f"{pct}%" if pct is not None else "--",
                        12.5,
                        ft.FontWeight.W_600,
                        p.accent if (pct or 0) >= 50 else p.text_secondary,
                    ),
                    ft.Container(
                        width=30,
                        height=POP_TRACK_HEIGHT,
                        bgcolor=p.track,
                        border_radius=radius_all(15),
                        alignment=ft.Alignment(0, 1),
                        content=(
                            ft.Container(
                                width=30,
                                height=fill_height,
                                bgcolor=p.accent,
                                border_radius=radius_all(15),
                            )
                            if pct is not None
                            else ft.Container(
                                width=30,
                                height=4,
                                bgcolor=p.track,
                                border_radius=radius_all(15),
                                opacity=0.6,
                            )
                        ),
                    ),
                    text(slot.label, 11, ft.FontWeight.W_400, p.text_tertiary),
                ],
            )
        )

    card = surface_card(p)
    card.content = ft.Column(
        spacing=18,
        controls=[
            ft.Row(
                spacing=10,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=slots,
            )
        ],
    )
    return card


# ---------------------------------------------------------------------------
# Week rail
# ---------------------------------------------------------------------------


DAY_LABELS = ["今日", "明日"]


def day_card(p: Palette, col: dict, day: jma.DayForecast, index: int) -> ft.Control:
    label = DAY_LABELS[index] if index < len(DAY_LABELS) else day.weekday
    sub = f"{day.date_label} {day.weekday}曜"
    pop = f"{day.pop}%" if day.pop is not None else "--"

    tile = ft.Container(
        col=col,
        padding=pad(16, 14, 16, 14),
        bgcolor=p.surface_variant,
        border_radius=radius_all(20),
        border=border_all(1, p.outline),
        content=ft.Column(
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.START,
            controls=[
                text(label, 12.5, ft.FontWeight.W_600, p.accent, letter_spacing=0.4),
                text(sub, 11, ft.FontWeight.W_400, p.text_tertiary),
                ft.Icon(icon_for_code(day.code), size=26, color=p.accent),
                ft.Row(
                    spacing=5,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(ft.Icons.WATER_DROP, size=13, color=p.accent),
                        text(pop, 12, ft.FontWeight.W_500, p.text_secondary),
                    ],
                ),
                ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        text(
                            f"{day.temp_max}°" if day.temp_max is not None else "--°",
                            15,
                            ft.FontWeight.W_600,
                            p.text_primary,
                        ),
                        text(
                            f"{day.temp_min}°" if day.temp_min is not None else "--°",
                            13,
                            ft.FontWeight.W_400,
                            p.text_tertiary,
                        ),
                    ],
                ),
            ],
        ),
    )
    return tile


def week_section(p: Palette, fc: jma.Forecast) -> ft.Container | None:
    days = fc.forecast_days
    if not days:
        return None
    grid = ft.ResponsiveRow(
        spacing=12,
        run_spacing=12,
        controls=[day_card(p, {"xs": 4, "sm": 3, "md": 2}, day, i + 1) for i, day in enumerate(days)],
    )
    card = surface_card(p)
    card.content = ft.Column(spacing=18, controls=[grid])
    return card


# ---------------------------------------------------------------------------
# Detail tiles
# ---------------------------------------------------------------------------


def stat_tile(p: Palette, col: dict, icon: str, label: str, value: str) -> ft.Control:
    return ft.Container(
        col=col,
        padding=pad(18, 16, 18, 16),
        bgcolor=p.surface_variant,
        border_radius=radius_all(18),
        content=ft.Column(
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(icon, size=16, color=p.accent),
                        text(label.upper() if label.isascii() else label, 11, ft.FontWeight.W_600, p.text_tertiary, letter_spacing=0.6),
                    ],
                ),
                text(value or "--", 14, ft.FontWeight.W_500, p.text_primary, height=1.3),
            ],
        ),
    )


def details_grid(p: Palette, fc: jma.Forecast) -> ft.Container:
    reliabilities = {"A": "高い", "B": "やや高い", "C": "低い"}
    rel_value = ""
    rel_label = "信頼度"
    for offset, day in enumerate(fc.forecast_days[:2], start=1):
        if day.reliability in reliabilities:
            rel_value = f"{day.reliability}（{reliabilities[day.reliability]}）"
            rel_label = ("明日" if offset == 1 else "明後日") + "の信頼度"
            break
    tiles = [
        stat_tile(p, {"xs": 6, "sm": 4, "md": 4}, ft.Icons.LOCATION_ON, "観測地点", fc.point_name),
        stat_tile(p, {"xs": 6, "sm": 4, "md": 4}, ft.Icons.VERIFIED if hasattr(ft.Icons, "VERIFIED") else ft.Icons.INFO_OUTLINE, "発表官署", fc.published_by),
        stat_tile(p, {"xs": 6, "sm": 4, "md": 4}, ft.Icons.SHIELD if hasattr(ft.Icons, "SHIELD") else ft.Icons.INFO_OUTLINE, rel_label, rel_value),
    ]
    card = surface_card(p)
    card.content = ft.Column(spacing=18, controls=[ft.ResponsiveRow(spacing=12, run_spacing=12, controls=tiles)])
    return card


# ---------------------------------------------------------------------------
# States
# ---------------------------------------------------------------------------


def loading_card(p: Palette, message: str) -> ft.Container:
    return ft.Container(
        padding=pad(48, 0),
        alignment=ft.Alignment(0, 0),
        content=ft.Column(
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.ProgressRing(width=34, height=34, stroke_width=3, color=p.accent),
                text(message, 13, ft.FontWeight.W_500, p.text_secondary),
            ],
        ),
    )


def error_card(p: Palette, message: str, on_retry) -> ft.Container:
    card = surface_card(p, radius=22)
    card.content = ft.Column(
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Container(
                width=46,
                height=46,
                bgcolor=p.accent_container,
                border_radius=radius_all(23),
                alignment=ft.Alignment(0, 0),
                content=ft.Icon(ft.Icons.ERROR_OUTLINE, size=24, color=p.accent),
            ),
            text("天気予報を取得できません", 15, ft.FontWeight.W_600, p.text_primary, align=ft.TextAlign.CENTER),
            text(message, 12.5, ft.FontWeight.W_400, p.text_secondary, align=ft.TextAlign.CENTER, height=1.4),
            ft.FilledButton(
                content=text("再読み込み", 13, ft.FontWeight.W_600, "#FFFFFF"),
                style=ft.ButtonStyle(
                    bgcolor=p.accent,
                    shape=ft.RoundedRectangleBorder(radius=radius_all(12)),
                    padding=ft.Padding(left=22, top=12, right=22, bottom=12),
                ),
                on_click=on_retry,
            ),
        ],
    )
    return card
