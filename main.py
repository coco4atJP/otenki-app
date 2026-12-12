"""Otenki - a JMA weather forecast client built with Flet.

Entry point for ``flet run main.py``.

Layout: a Material-3 flavoured two-pane shell. The left rail lists the JMA
region tree (ExpansionTile per block, ListTile per office), the main pane
renders the selected office's short-term and weekly forecast. ResponsiveRow
is used for the precipitation bars, the week rail and the detail tiles, and
the whole shell collapses to a single column below 880px.
"""

from __future__ import annotations

import flet as ft
import requests

import jma
from components import (
    brand_mark,
    details_grid,
    error_card,
    hero_card,
    loading_card,
    marg,
    pad,
    pop_chart,
    radius_all,
    section_header,
    text,
    week_section,
)
from theme import DARK, LIGHT

BREAKPOINT = 880
DEFAULT_OFFICE = "130000"  # 東京地方

class App:
    def __init__(self, page: ft.Page) -> None:
        self.page = page
        self.dark = False
        self.pal = DARK if self.dark else LIGHT
        self.tree: list[jma.Center] = []
        self.cache: dict[str, jma.Forecast] = {}
        self.selected_code: str | None = None
        self.filter_text = ""
        self.wide_layout = True
        self.generation = 0
        self.session = requests.Session()

        page.title = "Otenki - 気象庁 天気予報"
        page.padding = 0
        page.bgcolor = self.pal.canvas
        page.theme = ft.Theme(
            color_scheme_seed="#1A73E8",
            use_material3=True,
            font_family="Roboto",
            scaffold_bgcolor=self.pal.canvas,
        )
        page.on_resize = self._on_resize
        page.window_width = 1360
        page.window_height = 940
        page.window_left = 30
        page.window_top = 30

        self._build()
        self.page.run_task(self._resize_later)
        self._bootstrap()

    async def _resize_later(self) -> None:
        import asyncio
        await asyncio.sleep(1.5)
        w = self.page.window
        w.width, w.height, w.left, w.top = 1360, 940, 30, 30
        try:
            w.update()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Shell
    # ------------------------------------------------------------------

    @property
    def offices(self) -> list[tuple[jma.Center, jma.Office]]:
        return [(c, o) for c in self.tree for o in c.children]

    def _find_office(self, code: str) -> tuple[jma.Center, jma.Office] | None:
        for center in self.tree:
            for office in center.children:
                if office.code == code:
                    return center, office
        return None

    def _build(self) -> None:
        """(Re)build the whole shell from current state."""
        p = self.pal

        # --- sidebar ---------------------------------------------------
        self.search_field = ft.TextField(
            hint_text="地域を検索 (例: 大阪)",
            hint_style=ft.TextStyle(size=13, color=p.text_tertiary, font_family="Roboto"),
            text_style=ft.TextStyle(size=13.5, color=p.text_primary, font_family="Roboto"),
            height=46,
            dense=True,
            bgcolor=p.surface,
            border_radius=radius_all(14),
            border_color=p.outline,
            focused_border_color=p.accent,
            focused_border_width=1.5,
            prefix_icon=ft.Icons.SEARCH,
            suffix=ft.IconButton(
                icon=ft.Icons.CLOSE,
                icon_size=16,
                icon_color=p.text_tertiary,
                tooltip="検索をクリア",
                on_click=lambda e: self._clear_search(),
            ),
            on_change=self._on_filter_change,
            on_submit=self._on_filter_change,
            content_padding=pad(12, 0, 8, 0),
        )
        self.region_list = ft.ListView(expand=True, spacing=4, auto_scroll=False)
        self.result_count = text("", 11, ft.FontWeight.W_500, p.text_tertiary)
        self.sidebar = ft.Container(
            width=380,
            bgcolor=p.surface_alt,
            padding=pad(22, 20, 22, 20),
            content=ft.Column(
                spacing=14,
                controls=[
                    ft.Row(
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            brand_mark(p, 38),
                            ft.Column(
                                spacing=1,
                                controls=[
                                    text("Otenki", 18, ft.FontWeight.W_700, p.text_primary, letter_spacing=-0.2),
                                    text("気象庁 天気予報", 11, ft.FontWeight.W_500, p.text_tertiary, letter_spacing=0.3),
                                ],
                            ),
                            ft.Container(expand=True),
                        ],
                    ),
                    self.search_field,
                    ft.Row(
                        spacing=8,
                        controls=[self.result_count],
                    ),
                    ft.Divider(height=1, thickness=1, color=p.outline),
                    ft.Container(content=self.region_list, expand=True),
                ],
            ),
        )

        # --- top bar ---------------------------------------------------
        self.top_caption = text("", 11, ft.FontWeight.W_500, p.text_tertiary, letter_spacing=0.5)
        self.top_title = text("", 20, ft.FontWeight.W_600, p.text_primary, letter_spacing=-0.2)
        self.top_report = text("", 11.5, ft.FontWeight.W_500, p.text_tertiary)
        self.refresh_btn = ft.IconButton(
            icon=ft.Icons.REFRESH,
            icon_size=20,
            icon_color=p.text_secondary,
            tooltip="予報を更新",
            on_click=lambda e: self.reload_selected(),
        )
        self.theme_btn = ft.IconButton(
            icon=ft.Icons.DARK_MODE if not self.dark else ft.Icons.LIGHT_MODE,
            icon_size=20,
            icon_color=p.text_secondary,
            tooltip="テーマ切替",
            on_click=lambda e: self.toggle_theme(),
        )
        self.topbar = ft.Container(
            padding=pad(18, 22, 18, 22),
            border=ft.Border(bottom=ft.BorderSide(1, p.outline)),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        spacing=3,
                        controls=[self.top_caption, self.top_title],
                    ),
                    ft.Container(expand=True),
                    ft.Column(
                        spacing=8,
                        horizontal_alignment=ft.CrossAxisAlignment.END,
                        controls=[
                            self.top_report,
                            ft.Row(spacing=4, controls=[self.refresh_btn, self.theme_btn]),
                        ],
                    ),
                ],
            ),
        )

        # --- region picker (narrow layout) ------------------------------
        self.dropdown = ft.Dropdown(
            value=None,
            width=260,
            height=48,
            dense=True,
            hint_text="地域を選択",
            border_color=p.outline,
            focused_border_color=p.accent,
            text_style=ft.TextStyle(size=13.5, color=p.text_primary, font_family="Roboto"),
            on_select=self._on_dropdown_change,
        )

        # --- main body -------------------------------------------------
        self.main_scroller = ft.Column(
            spacing=20,
            scroll=ft.ScrollMode.AUTO,
            auto_scroll=False,
            expand=True,
        )
        self.main_body = ft.Container(
            expand=True,
            padding=pad(26, 26, 26, 30),
            content=self.main_scroller,
        )
        self.main_col = ft.Column(spacing=0, expand=True, controls=[self.topbar, self.main_body])

        # --- shell -----------------------------------------------------
        if self.wide_layout:
            self.shell = ft.Row(
                spacing=0,
                expand=True,
                controls=[
                    self.sidebar,
                    ft.VerticalDivider(width=1, thickness=1, color=p.outline),
                    self.main_col,
                ],
            )
        else:
            self.shell = ft.Column(
                spacing=0,
                expand=True,
                controls=[
                    self.main_col,
                ],
            )
            self.main_col.controls = [
                self.topbar,
                ft.Container(
                    padding=pad(14, 22, 4, 22),
                    content=ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[text("地域", 12, ft.FontWeight.W_600, p.text_secondary), self.dropdown],
                    ),
                ),
                self.main_body,
            ]

        self.page.clean()
        self.page.add(self.shell)
        self.page.update()

    @staticmethod
    def _safe_update(*controls) -> None:
        for control in controls:
            try:
                control.update()
            except RuntimeError:
                pass

    def _set_main(self, controls: list[ft.Control]) -> None:
        self.main_scroller.controls = controls
        self._safe_update(self.main_scroller)

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def _bootstrap(self) -> None:
        self.generation += 1
        self._set_main([loading_card(self.pal, "地域リストを取得しています")])
        self.page.run_thread(self._load_tree)

    def _load_tree(self) -> None:
        gen = self.generation
        try:
            tree = jma.fetch_area_tree(self.session)
        except Exception as exc:  # noqa: BLE001 - surfaced in the UI
            if gen == self.generation:
                self._show_error(str(exc))
            return
        self.tree = tree
        self._rebuild_sidebar()
        self._rebuild_dropdown()
        if self.selected_code is None:
            self._select(DEFAULT_OFFICE)

    def _select(self, code: str) -> None:
        found = self._find_office(code)
        if found is None:
            return
        center, office = found
        self.selected_code = code
        self.generation += 1
        self._update_topbar()
        self._highlight_sidebar()
        if self.dropdown.options:
            self.dropdown.value = code
            self._safe_update(self.dropdown)
        self._set_main([loading_card(self.pal, f"{office.name} の天気予報を取得しています")])
        self.page.run_thread(lambda: self._fetch(code))

    def reload_selected(self) -> None:
        if self.selected_code:
            self.cache.pop(self.selected_code, None)
            self._select(self.selected_code)

    def _fetch(self, code: str) -> None:
        gen = self.generation

        found = self._find_office(code)
        if found is None:
            return
        _, office = found
        children = office.children
        try:
            fc = self.cache.get(code)
            if fc is None:
                fc = jma.fetch_forecast(office, children, self.session)
                self.cache[code] = fc
            if gen != self.generation:
                return
            self._render(fc)
        except Exception as exc:  # noqa: BLE001 - surfaced in the UI
            if gen == self.generation:
                self._show_error(str(exc))

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _palette_for(self, fc: jma.Forecast | None) -> object:
        if fc is None:
            return self.pal
        return self.pal.for_weather(fc.kind)

    def _render(self, fc: jma.Forecast) -> None:
        p = self._palette_for(fc)
        wide = self.wide_layout

        pop_slots = fc.pops
        first_label = pop_slots[0].label if pop_slots else "--"
        last_label = pop_slots[-1].label if pop_slots else "--"
        pop_caption = (
            f"今日 {first_label} 〜 明日 {last_label}（6時間ごと）"
            if pop_slots
            else "降水確率のデータがありません"
        )

        controls: list[ft.Control] = [
            hero_card(p, fc, wide),
            ft.Column(
                spacing=14,
                controls=[
                    section_header(p, "降水確率", pop_caption),
                    pop_chart(p, pop_slots),
                ],
            ),
        ]

        week = week_section(p, fc)
        if week is not None:
            controls.append(
                ft.Column(
                    spacing=14,
                    controls=[
                        section_header(p, "週間予報", "明日から6日間・最高/最低気温"),
                        week,
                    ],
                )
            )

        controls.append(details_grid(p, fc))
        controls.append(
            ft.Container(
                padding=pad(6, 4, 0, 0),
                content=ft.Column(
                    spacing=3,
                    controls=[
                        text(
                            "出典: 気象庁ウェブサイトAPI (jma.go.jp/bosai/)",
                            10.5,
                            ft.FontWeight.W_400,
                            p.text_tertiary,
                        ),
                        text(
                            "数値は予報値です。最新情報は気象庁ホームページをご確認ください。",
                            10.5,
                            ft.FontWeight.W_400,
                            p.text_tertiary,
                        ),
                    ],
                ),
            )
        )

        self._set_main(controls)
        self._update_topbar()

    def _show_error(self, message: str) -> None:
        p = self.pal
        retry = self.reload_selected if self.selected_code else self._bootstrap
        self._set_main([error_card(p, message, lambda e: retry())])

    def _update_topbar(self) -> None:
        found = self._find_office(self.selected_code or "")
        if found is None:
            return
        center, office = found
        self.top_caption.value = center.name
        self.top_title.value = office.name
        fc = self.cache.get(office.code)
        if fc is not None:
            self.top_report.value = f"{fc.report_datetime.strftime('%Y/%m/%d %H:%M')} 発表"
        self._safe_update(self.top_caption, self.top_title, self.top_report)

    # ------------------------------------------------------------------
    # Sidebar
    # ------------------------------------------------------------------

    def _filtered_centers(self) -> list[tuple[jma.Center, list[jma.Office], bool]]:
        query = self.filter_text.strip().lower()
        out = []
        for center in self.tree:
            matched = [
                o
                for o in center.children
                if not query
                or query in o.name.lower()
                or query in o.kana.lower()
                or query in center.name.lower()
                or query in o.office_name.lower()
            ]
            if matched or (query and query in center.name.lower()):
                out.append((center, matched, bool(query)))
        return out

    def _rebuild_sidebar(self) -> None:
        p = self.pal
        entries = self._filtered_centers()
        total = sum(len(m) for _, m, _ in entries)
        self.result_count.value = (
            f"{total} 件" if self.filter_text.strip() else f"{len(self.offices)} 地域"
        )
        self._safe_update(self.result_count)

        if not self.tree:
            self.region_list.controls = [
                ft.Container(
                    padding=pad(24, 12),
                    content=text("地域リストを読み込めませんでした", 12.5, color=p.text_secondary),
                )
            ]
        elif not entries:
            self.region_list.controls = [
                ft.Container(
                    padding=pad(24, 12),
                    content=text("該当する地域がありません", 12.5, color=p.text_secondary),
                )
            ]
        else:
            tiles: list[ft.Control] = []
            for center, offices, force_expand in entries:
                children = [self._make_office_tile(center, o) for o in offices]
                tile = ft.ExpansionTile(
                    title=ft.Text(
                        center.name,
                        size=13.5,
                        weight=ft.FontWeight.W_600,
                        color=p.text_primary,
                        font_family="Roboto",
                    ),
                    subtitle=text(
                        f"{len(offices)} 地域",
                        11,
                        ft.FontWeight.W_400,
                        p.text_tertiary,
                    ),
                    show_trailing_icon=True,
                    expanded=force_expand
                    or any(o.code == self.selected_code for o in offices),
                    controls_padding=pad(4, 0, 4, 4),
                    controls=children if children else [
                        ft.Container(
                            padding=pad(10, 12),
                            content=text("この地方に一致する地域はありません", 12, color=p.text_tertiary),
                        )
                    ],
                )
                tiles.append(tile)
            self.region_list.controls = tiles
        self._safe_update(self.region_list)

    def _make_office_tile(self, center: jma.Center, office: jma.Office) -> ft.Control:
        p = self.pal
        selected = office.code == self.selected_code
        tile = ft.ListTile(
            leading=ft.Icon(
                ft.Icons.LOCATION_ON,
                size=18,
                color=p.accent if selected else p.text_tertiary,
            ),
            title=text(
                office.name,
                13.5,
                ft.FontWeight.W_600 if selected else ft.FontWeight.W_400,
                p.text_primary,
            ),
            subtitle=text(office.office_name, 10.5, ft.FontWeight.W_400, p.text_tertiary),
            selected=selected,
            selected_color=p.on_accent_container,
            selected_tile_color=p.accent_container,
            icon_color=p.accent,
            on_click=lambda e, code=office.code: self._select(code),
        )
        return ft.Container(
            margin=marg(4, 2, 4, 2),
            bgcolor=p.accent_container if selected else None,
            border_radius=radius_all(12),
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            content=tile,
        )

    def _highlight_sidebar(self) -> None:
        """Re-render tiles so selected colours stay truthful."""
        self._rebuild_sidebar()

    def _rebuild_dropdown(self) -> None:
        p = self.pal
        options = []
        for center in self.tree:
            for office in center.children:
                options.append(
                    ft.DropdownOption(
                        key=office.code,
                        text=f"{center.name} / {office.name}",
                    )
                )
        self.dropdown.options = options
        if self.selected_code:
            self.dropdown.value = self.selected_code
        self._safe_update(self.dropdown)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    def _on_filter_change(self, e) -> None:
        self.filter_text = e.control.value or ""
        self._rebuild_sidebar()

    def _clear_search(self) -> None:
        self.filter_text = ""
        self.search_field.value = ""
        self._safe_update(self.search_field)
        self._rebuild_sidebar()

    def _on_dropdown_change(self, e) -> None:
        value = getattr(e, "value", None)
        if not value and hasattr(e, "control"):
            value = e.control.value
        if value:
            self._select(value)

    def _on_resize(self, e) -> None:
        wide = self.page.width >= BREAKPOINT
        if wide == self.wide_layout:
            return
        self.wide_layout = wide
        self.generation += 1
        self._build()
        if self.tree:
            self._rebuild_sidebar()
            self._rebuild_dropdown()
        if self.selected_code:
            self._update_topbar()
            self.page.run_thread(lambda: self._fetch(self.selected_code))
        else:
            self._bootstrap()

    def toggle_theme(self) -> None:
        self.dark = not self.dark
        self.pal = DARK if self.dark else LIGHT
        self.page.bgcolor = self.pal.canvas
        self.page.theme.scaffold_bgcolor = self.pal.canvas
        self.generation += 1
        self._build()
        if self.tree:
            self._rebuild_sidebar()
            self._rebuild_dropdown()
            if self.selected_code:
                self._update_topbar()
                if self.selected_code in self.cache:
                    self._render(self.cache[self.selected_code])
                else:
                    self.page.run_thread(lambda: self._fetch(self.selected_code))


def main(page: ft.Page) -> None:
    App(page)


if __name__ == "__main__":
    ft.run(main)
