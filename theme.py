"""Design tokens for the Otenki app.

The visual language is Google Material 3 inspired: true-white canvas, tonal
surfaces, generous radii, a compact type ramp and a weather-driven accent
palette that re-colours the hero whenever the condition changes.
"""

from __future__ import annotations

from typing import Literal

import flet as ft

# ---------------------------------------------------------------------------
# Type ramp (Roboto, Material 3 flavoured)
# ---------------------------------------------------------------------------

FONT = "Roboto"


def text(
    value: str,
    size: float = 14,
    weight: ft.FontWeight = ft.FontWeight.W_400,
    color: str = "#16181C",
    *,
    italic: bool = False,
    letter_spacing: float | None = None,
    height: float | None = None,
    align=None,
) -> ft.Text:
    """Build a styled Text in one call so no control falls back to defaults."""
    extra: dict = {}
    if letter_spacing is not None or height is not None:
        extra["style"] = ft.TextStyle(
            letter_spacing=letter_spacing, height=height
        )
    return ft.Text(
        value=value,
        size=size,
        weight=weight,
        color=color,
        italic=italic,
        font_family=FONT,
        text_align=align,
        **extra,
    )


# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------


class Palette:
    def __init__(
        self,
        *,
        mode: Literal["light", "dark"],
        canvas: str,
        surface: str,
        surface_alt: str,
        surface_variant: str,
        outline: str,
        text_primary: str,
        text_secondary: str,
        text_tertiary: str,
        track: str,
        accent: str,
        accent_container: str,
        on_accent_container: str,
        hero_from: str,
        hero_to: str,
        shadow: str,
        scrim: str,
    ) -> None:
        self.mode = mode
        self.canvas = canvas
        self.surface = surface
        self.surface_alt = surface_alt
        self.surface_variant = surface_variant
        self.outline = outline
        self.text_primary = text_primary
        self.text_secondary = text_secondary
        self.text_tertiary = text_tertiary
        self.track = track
        self.accent = accent
        self.accent_container = accent_container
        self.on_accent_container = on_accent_container
        self.hero_from = hero_from
        self.hero_to = hero_to
        self.shadow = shadow
        self.scrim = scrim

    def for_weather(self, kind: str) -> "Palette":
        """Return a copy of this palette re-accented for a weather condition."""
        spec = WEATHER_ACCENTS[kind][self.mode]
        clone = Palette(
            mode=self.mode,
            canvas=self.canvas,
            surface=self.surface,
            surface_alt=self.surface_alt,
            surface_variant=self.surface_variant,
            outline=self.outline,
            text_primary=self.text_primary,
            text_secondary=self.text_secondary,
            text_tertiary=self.text_tertiary,
            track=self.track,
            accent=self.accent,
            accent_container=self.accent_container,
            on_accent_container=self.on_accent_container,
            hero_from=self.hero_from,
            hero_to=self.hero_to,
            shadow=self.shadow,
            scrim=self.scrim,
        )
        for key, value in spec.items():
            setattr(clone, key, value)
        return clone

    def card_shadow(self, blur: int = 20, offset_y: int = 6) -> list[ft.BoxShadow]:
        return [
            ft.BoxShadow(
                spread_radius=0,
                blur_radius=blur,
                color=self.shadow,
                offset=ft.Offset(0, offset_y),
            )
        ]


LIGHT = Palette(
    mode="light",
    canvas="#FFFFFF",
    surface="#FFFFFF",
    surface_alt="#F7F9FC",
    surface_variant="#EEF2F7",
    outline="#E4E8EF",
    text_primary="#16181C",
    text_secondary="#5A6068",
    text_tertiary="#8B939E",
    track="#E6ECF4",
    accent="#1A73E8",
    accent_container="#E8F0FE",
    on_accent_container="#174EA6",
    hero_from="#EAF2FE",
    hero_to="#D6E6FC",
    shadow="#14000000",
    scrim="#000000",
)

DARK = Palette(
    mode="dark",
    canvas="#0F1216",
    surface="#161A20",
    surface_alt="#13171D",
    surface_variant="#1D232B",
    outline="#2B323B",
    text_primary="#E8EAED",
    text_secondary="#9AA0A6",
    text_tertiary="#6E7680",
    track="#232A33",
    accent="#8AB4F8",
    accent_container="#2B3A52",
    on_accent_container="#D3E3FD",
    hero_from="#18222F",
    hero_to="#101722",
    shadow="#66000000",
    scrim="#000000",
)

# Per-condition accents, per mode.
WEATHER_ACCENTS: dict[str, dict[str, dict]] = {
    "clear": {
        "light": {
            "accent": "#F2A900",
            "accent_container": "#FDF0CE",
            "on_accent_container": "#6B4B00",
            "hero_from": "#FFF7DE",
            "hero_to": "#FDEBB8",
        },
        "dark": {
            "accent": "#FFC94D",
            "accent_container": "#3A2F12",
            "on_accent_container": "#FFE3A6",
            "hero_from": "#2C2512",
            "hero_to": "#1E1A0D",
        },
    },
    "partly": {
        "light": {
            "accent": "#E8930C",
            "accent_container": "#FBEBC9",
            "on_accent_container": "#6E4A00",
            "hero_from": "#FFF4DC",
            "hero_to": "#F7E3BC",
        },
        "dark": {
            "accent": "#FFB84D",
            "accent_container": "#382C14",
            "on_accent_container": "#FFDDA6",
            "hero_from": "#2A2212",
            "hero_to": "#1D180E",
        },
    },
    "cloudy": {
        "light": {
            "accent": "#5F6B7A",
            "accent_container": "#E8EDF2",
            "on_accent_container": "#2A3440",
            "hero_from": "#F2F5F9",
            "hero_to": "#E2E8EF",
        },
        "dark": {
            "accent": "#9FB0C3",
            "accent_container": "#2A333E",
            "on_accent_container": "#D3DEEA",
            "hero_from": "#1B222B",
            "hero_to": "#141A22",
        },
    },
    "rain": {
        "light": {
            "accent": "#1A73E8",
            "accent_container": "#E8F0FE",
            "on_accent_container": "#174EA6",
            "hero_from": "#EAF2FE",
            "hero_to": "#CFE0FB",
        },
        "dark": {
            "accent": "#8AB4F8",
            "accent_container": "#243650",
            "on_accent_container": "#CBDDFF",
            "hero_from": "#16233A",
            "hero_to": "#0F1929",
        },
    },
    "snow": {
        "light": {
            "accent": "#4C8DF6",
            "accent_container": "#E8F1FE",
            "on_accent_container": "#174EA6",
            "hero_from": "#EFF7FF",
            "hero_to": "#DBEBFF",
        },
        "dark": {
            "accent": "#A8C7FA",
            "accent_container": "#233349",
            "on_accent_container": "#D6E6FF",
            "hero_from": "#182539",
            "hero_to": "#101A29",
        },
    },
    "thunder": {
        "light": {
            "accent": "#4A5460",
            "accent_container": "#E4E9EE",
            "on_accent_container": "#20262E",
            "hero_from": "#EDEFF2",
            "hero_to": "#D8DEE4",
        },
        "dark": {
            "accent": "#C4CAD2",
            "accent_container": "#2C323A",
            "on_accent_container": "#E2E7EC",
            "hero_from": "#1E2227",
            "hero_to": "#15181C",
        },
    },
    "fog": {
        "light": {
            "accent": "#7E8794",
            "accent_container": "#EBEDEF",
            "on_accent_container": "#33383E",
            "hero_from": "#F2F3F5",
            "hero_to": "#E2E5E8",
        },
        "dark": {
            "accent": "#AEB6BF",
            "accent_container": "#2A2E33",
            "on_accent_container": "#DDE2E6",
            "hero_from": "#1C1F23",
            "hero_to": "#15171A",
        },
    },
}


# ---------------------------------------------------------------------------
# Weather-code classification
# ---------------------------------------------------------------------------


def kind_for_code(code: str) -> str:
    """Classify a JMA weatherCode into one of the seven design conditions."""
    try:
        n = int(code)
    except (TypeError, ValueError):
        return "cloudy"
    if n in (0, 100):
        return "clear"
    cat, sub = divmod(n, 100)
    if cat == 1:
        # 1xx = clear-ish sky with intermittent clouds / precipitation
        return "partly"
    if cat == 2:
        return "cloudy"
    if cat == 3:
        return "rain"
    if cat in (4, 5):
        return "snow"
    if cat in (6, 7):
        return "thunder"
    if cat == 8:
        # 8xx: showers / thunderstorms embedded in a mixed code
        return "thunder" if sub >= 50 else "rain"
    if cat == 9:
        return "fog"
    return "cloudy"


# Keyword-driven classification for the human-readable telop strings.
# Lower rank wins; the rank order mirrors how a viewer reads the headline.
_TELOP_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("雷", "thunder"),
    ("みぞれ", "snow"),
    ("ふぶ", "snow"),   # ふぶく / ふぶき
    ("雪", "snow"),
    ("雨", "rain"),
    ("霧", "fog"),
    ("もや", "fog"),
)


def kind_for_telop(telop: str | None) -> str:
    """Classify a JMA telop string (e.g. '雨 時々 くもり') into a design condition."""
    if not telop:
        return "cloudy"
    best: tuple[int, int, str] | None = None
    for rank, (keyword, kind) in enumerate(_TELOP_KEYWORDS):
        pos = telop.find(keyword)
        if pos >= 0:
            cand = (rank, pos, kind)
            if best is None or cand < best:
                best = cand
    has_clear = "晴" in telop
    has_cloud = "くもり" in telop
    if best is None:
        if has_clear and has_cloud:
            return "partly"
        return "clear" if has_clear else "cloudy"
    if best[2] == "rain" and has_cloud and not has_clear:
        # keep rain: mixed forecasts lead with precipitation impact
        return "rain"
    return best[2]


def icon_for_kind(kind: str) -> str:
    return {
        "clear": ft.Icons.WB_SUNNY,
        "partly": ft.Icons.WB_SUNNY,
        "cloudy": ft.Icons.CLOUD,
        "rain": ft.Icons.WATER_DROP,
        "snow": ft.Icons.AC_UNIT,
        "thunder": ft.Icons.THUNDERSTORM,
        "fog": ft.Icons.FOGGY,
    }[kind]


def icon_for_code(code: str) -> str:
    return icon_for_kind(kind_for_code(code))


def icon_for_telop(telop: str | None) -> str:
    return icon_for_kind(kind_for_telop(telop))


WEEKDAYS_JP = ["月", "火", "水", "木", "金", "土", "日"]
