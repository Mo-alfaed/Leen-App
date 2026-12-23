import flet as ft

# لوحة ألوان هوية Leen المعتمدة
PRIMARY_TEAL = "#087F83"
SECONDARY_TEAL = "#DDF4F0"
BG_IVORY = "#FFF9F0"
ACCENT_GOLD = "#E8B85C"
TEXT_DARK = "#1E3A3A"
TEXT_MUTED = "#607D8B"
PURPLE_ACCENT = "#7E57C2"
PURPLE_BG = "#F3E5F5"
PINK_ACCENT = "#EC407A"
PINK_BG = "#FCE4EC"


def section_header(icon, title: str, subtitle: str = None, color: str = PRIMARY_TEAL):
    controls = [
        ft.Row(
            [
                ft.Container(
                    padding=8,
                    bgcolor=f"{color}1A",
                    border_radius=12,
                    content=ft.Icon(icon, color=color, size=20),
                ),
                ft.Text(title, weight="bold", size=16, color=TEXT_DARK),
            ],
            spacing=10,
        )
    ]
    if subtitle:
        controls.append(ft.Text(subtitle, size=12, color=TEXT_MUTED))
    return ft.Column(controls, spacing=4)


def card(content, bgcolor="white", border_color=None, padding=16, radius=20):
    return ft.Container(
        bgcolor=bgcolor,
        padding=padding,
        border_radius=radius,
        border=ft.Border.all(1, border_color or "#E5EFEF"),
        shadow=ft.BoxShadow(
            spread_radius=0,
            blur_radius=10,
            color="#0A087F83",
            offset=ft.Offset(0, 4),
        ),
        content=content,
    )


def quick_action(icon, title: str, subtitle: str, color: str, bgcolor: str, on_click):
    return ft.Container(
        expand=True,
        bgcolor="white",
        padding=14,
        border_radius=18,
        ink=True,
        on_click=on_click,
        border=ft.Border.all(1, "#E5EFEF"),
        shadow=ft.BoxShadow(
            spread_radius=0,
            blur_radius=8,
            color="#08000000",
            offset=ft.Offset(0, 3),
        ),
        content=ft.Column(
            [
                ft.Container(
                    padding=12,
                    bgcolor=bgcolor,
                    border_radius=14,
                    content=ft.Icon(icon, color=color, size=26),
                ),
                ft.Text(title, weight="bold", size=13, color=TEXT_DARK, text_align="center"),
                ft.Text(subtitle, size=11, color=TEXT_MUTED, text_align="center", max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ],
            horizontal_alignment="center",
            spacing=6,
        ),
    )


def stat_box(icon, value: str, label: str, color: str, bgcolor: str):
    return ft.Container(
        expand=True,
        bgcolor=bgcolor,
        padding=12,
        border_radius=16,
        content=ft.Column(
            [
                ft.Icon(icon, color=color, size=22),
                ft.Text(value, weight="bold", size=14, color=TEXT_DARK, text_align="center"),
                ft.Text(label, size=11, color=TEXT_MUTED, text_align="center"),
            ],
            horizontal_alignment="center",
            spacing=4,
        ),
    )


def pill(text: str, color: str = PRIMARY_TEAL, bg: str = SECONDARY_TEAL):
    return ft.Container(
        bgcolor=bg,
        padding=ft.Padding(12, 6, 12, 6),
        border_radius=20,
        content=ft.Text(text, size=11, weight="bold", color=color),
    )
