import flet as ft
from abby_core import (
    assistant_reply,
    clear_history,
    clear_memory,
    memory,
    history,
    MODEL,
    BASE_URL,
)

# ==========================================
# ABBY MOBILE — Flet (Android + Desktop)
# ==========================================

ACCENT = "#43D5FF"
BG_DARK = "#050914"
PANEL = "#091321"
TEXT_MAIN = "#E8F5FF"
TEXT_MUTED = "#779CBF"
TEXT_ERROR = "#FF6B6B"


def main(page: ft.Page):
    page.title = "ABBY"
    page.bgcolor = BG_DARK
    page.padding = 0
    page.theme_mode = ft.ThemeMode.DARK
    page.fonts = {"Segoe": "Segoe UI"}

    # ---------- Estado ----------
    current_tab = {"index": 0}

    # ---------- Componentes ----------
    chat_list = ft.ListView(
        expand=True,
        spacing=12,
        padding=16,
        auto_scroll=True,
    )

    thinking = ft.Text(
        "",
        color=TEXT_MUTED,
        italic=True,
        size=12,
        visible=False,
    )

    message_input = ft.TextField(
        hint_text="Digite uma mensagem para Abby...",
        expand=True,
        border_color="#1A5B83",
        focused_border_color=ACCENT,
        color=TEXT_MAIN,
        cursor_color=ACCENT,
        on_submit=lambda e: send_click(e),
    )

    send_btn = ft.IconButton(
        icon=ft.Icons.SEND_ROUNDED,
        icon_color=ACCENT,
        icon_size=28,
        on_click=lambda e: send_click(e),
        tooltip="Enviar",
    )

    # ---------- Views (abas) ----------
    chat_view = ft.Container(
        content=ft.Column(
            [
                chat_list,
                thinking,
                ft.Container(
                    content=ft.Row(
                        [message_input, send_btn],
                        spacing=8,
                    ),
                    padding=ft.padding.only(left=12, right=8, bottom=12, top=4),
                ),
            ],
            spacing=0,
            expand=True,
        ),
        expand=True,
    )

    memory_view = ft.Container(
        content=ft.Column(
            [
                ft.Text("Memória da Abby", size=18, weight=ft.FontWeight.BOLD, color=ACCENT),
                ft.Text(
                    "Informações salvas em memory.json e injetadas nas conversas.",
                    size=12,
                    color=TEXT_MUTED,
                ),
                ft.Divider(color="#16466D"),
                ft.Text("", size=13, color=TEXT_MAIN, selectable=True),
                ft.Row(
                    [
                        ft.OutlinedButton(
                            "Atualizar",
                            icon=ft.Icons.REFRESH,
                            on_click=lambda e: refresh_memory(),
                        ),
                        ft.OutlinedButton(
                            "Limpar tudo",
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_color="#FF6B6B",
                            on_click=lambda e: confirm_clear(e),
                        ),
                    ],
                    spacing=12,
                ),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        ),
        padding=20,
        expand=True,
    )

    settings_view = ft.Container(
        content=ft.Column(
            [
                ft.Text("Configurações", size=18, weight=ft.FontWeight.BOLD, color=ACCENT),
                ft.Text("Conexão atual (chave nunca exibida).", size=12, color=TEXT_MUTED),
                ft.Divider(color="#16466D"),
                ft.Text(f"Modelo: {MODEL}", size=13, color=TEXT_MAIN),
                ft.Text(f"Base URL: {BASE_URL}", size=13, color=TEXT_MAIN),
                ft.Text("Status: conectado" if BASE_URL else "Status: não configurado",
                        size=13, color="#66F5BB" if BASE_URL else TEXT_ERROR),
            ],
            spacing=8,
        ),
        padding=20,
        expand=True,
    )

    about_view = ft.Container(
        content=ft.Column(
            [
                ft.Text("Sobre Abby", size=18, weight=ft.FontWeight.BOLD, color=ACCENT),
                ft.Divider(color="#16466D"),
                ft.Text("ABYSS TECHNOLOGY — ABBY", size=14, color=TEXT_MAIN),
                ft.Text("Assistente de IA com PySide6 (PC) e Flet (Mobile).",
                        size=12, color=TEXT_MUTED),
            ],
            spacing=8,
        ),
        padding=20,
        expand=True,
    )

    content_area = ft.Container(expand=True)
    views = [chat_view, memory_view, settings_view, about_view]

    # ---------- Navegação (bottom bar) ----------
    def switch_tab(index: int):
        current_tab["index"] = index
        content_area.content = views[index]
        # Atualiza visual dos botões
        for i, btn in enumerate(nav_buttons):
            btn.icon_color = ACCENT if i == index else TEXT_MUTED
            btn.content = ft.Text(
                btn.data,
                color=ACCENT if i == index else TEXT_MUTED,
                size=11,
            )
        if index == 1:
            refresh_memory()
        page.update()

    nav_buttons = []
    nav_labels = ["Conversa", "Memória", "Config", "Sobre"]
    nav_icons = [
        ft.Icons.CHAT_BUBBLE_OUTLINE,
        ft.Icons.PSYCHOLOGY_OUTLINED,
        ft.Icons.SETTINGS_OUTLINED,
        ft.Icons.INFO_OUTLINE,
    ]

    for i, (label, icon) in enumerate(zip(nav_labels, nav_icons)):
        btn = ft.TextButton(
            content=ft.Text(label, color=ACCENT if i == 0 else TEXT_MUTED, size=11),
            icon=icon,
            icon_color=ACCENT if i == 0 else TEXT_MUTED,
            style=ft.ButtonStyle(padding=8),
            on_click=lambda e, idx=i: switch_tab(idx),
        )
        btn.data = label
        nav_buttons.append(btn)

    bottom_bar = ft.Container(
        content=ft.Row(nav_buttons, alignment=ft.MainAxisAlignment.SPACE_AROUND),
        bgcolor=PANEL,
        padding=ft.padding.symmetric(vertical=4, horizontal=8),
        border=ft.border.only(top=ft.BorderSide(1, "#16466D")),
    )

    # ---------- Lógica de chat ----------
    def add_bubble(text: str, is_user: bool, is_error: bool = False):
        color = "#FFFFFF" if is_user else (TEXT_ERROR if is_error else TEXT_MAIN)
        bg = "#087EAC" if is_user else "#0B1A2C"
        align = ft.MainAxisAlignment.END if is_user else ft.MainAxisAlignment.START

        bubble = ft.Container(
            content=ft.Text(text, color=color, size=14, selectable=True),
            bgcolor=bg,
            border_radius=12,
            padding=ft.padding.symmetric(horizontal=14, vertical=10),
            margin=ft.margin.only(
                left=40 if is_user else 0,
                right=0 if is_user else 40,
            ),
        )
        row = ft.Row([bubble], alignment=align)
        chat_list.controls.append(row)
        page.update()

    def refresh_memory():
        name = memory.get("user_name") or "(não informado)"
        facts = memory.get("facts") or []
        lines = [f"Nome: {name}", ""]
        if facts:
            lines.append(f"Fatos ({len(facts)}):")
            for i, f in enumerate(facts, 1):
                lines.append(f"  {i}. {f}")
        else:
            lines.append("Nenhum fato memorizado ainda.")
        lines.append("")
        lines.append(f"Histórico: {len(history)} mensagem(ns) salva(s).")
        # O 4º elemento do Column da memory_view é o Text de conteúdo
        memory_view.content.controls[3].value = "\n".join(lines)
        page.update()

    def confirm_clear(e):
        def do_clear(ev):
            clear_memory()
            clear_history()
            refresh_memory()
            page.close(dlg)
            page.snack_bar = ft.SnackBar(ft.Text("Memória e histórico limpos."))
            page.snack_bar.open = True
            page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Limpar memória?"),
            content=ft.Text("Isso apaga nome, fatos e histórico salvos. Continuar?"),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda ev: page.close(dlg)),
                ft.TextButton("Limpar", on_click=do_clear),
            ],
        )
        page.open(dlg)

    def send_click(e):
        text = message_input.value.strip()
        if not text:
            return

        add_bubble(text, is_user=True)
        message_input.value = ""
        message_input.disabled = True
        send_btn.disabled = True
        thinking.visible = True
        thinking.value = "Abby está pensando…"
        page.update()

        # Executa a chamada à API em thread separada para não travar a UI
        import threading

        def worker():
            try:
                reply = assistant_reply(text)
            except Exception as ex:
                reply = f"Erro: {ex}"

            # Volta para a UI thread
            def finish():
                thinking.visible = False
                thinking.value = ""
                message_input.disabled = False
                send_btn.disabled = False
                is_error = str(reply).startswith("Erro:")
                add_bubble(str(reply), is_user=False, is_error=is_error)
                refresh_memory()
                page.update()

            page.run_task(finish)  # Flet recomenda run_task para voltar à UI

        threading.Thread(target=worker, daemon=True).start()

    # ---------- Montagem final ----------
    page.add(
        ft.Container(
            content=ft.Column(
                [
                    # Header compacto
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Icon(ft.Icons.BOLT, color=ACCENT, size=24),
                                ft.Text("ABBY", size=20, weight=ft.FontWeight.BOLD, color=ACCENT),
                            ],
                            spacing=8,
                        ),
                        padding=ft.padding.only(left=16, right=16, top=12, bottom=8),
                    ),
                    # Conteúdo dinâmico
                    content_area,
                    bottom_bar,
                ],
                spacing=0,
                expand=True,
            ),
            expand=True,
            bgcolor=BG_DARK,
        )
    )

    # Inicialização
    content_area.content = chat_view
    add_bubble(
        "Sistema visual inicializado. Pronta para receber mensagens.",
        is_user=False,
    )
    refresh_memory()


if __name__ == "__main__":
    ft.run(main)