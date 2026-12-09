import sys

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTextEdit,
    QLineEdit,
    QPushButton,
    QFrame,
    QMessageBox,
    QStackedWidget,
)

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
# ABBY — ABYSS TECHNOLOGY
# Futuristic Desktop Interface
# ==========================================

ACCENT = "#43D5FF"
ACCENT_SOFT = "#42CFFF"
TEXT_MAIN = "#E8F5FF"
TEXT_REPLY = "#D9ECFF"
TEXT_MUTED = "#779CBF"
TEXT_ERROR = "#FF6B6B"
TEXT_QUOTE = "#73B9E9"

STYLE = f"""
QMainWindow, QWidget {{
    background-color: #050914;
    color: {TEXT_MAIN};
    font-family: Segoe UI;
    font-size: 13px;
}}

QFrame#sidebar {{
    background-color: #080F1D;
    border: 1px solid #123C5D;
    border-radius: 14px;
}}

QFrame#header, QFrame#panel {{
    background-color: #091321;
    border: 1px solid #16466D;
    border-radius: 14px;
}}

QLabel#brand {{
    color: {ACCENT};
    font-size: 30px;
    font-weight: bold;
    letter-spacing: 5px;
}}

QLabel#subtitle {{
    color: {TEXT_MUTED};
    font-size: 10px;
    letter-spacing: 2px;
}}

QLabel#section {{
    color: {ACCENT};
    font-size: 12px;
    font-weight: bold;
}}

QLabel#status {{
    color: #66F5BB;
    background-color: #0C2928;
    border: 1px solid #176B60;
    border-radius: 10px;
    padding: 6px 12px;
}}

QLabel#info {{
    color: #A6C2DF;
    font-size: 12px;
}}

QLabel#thinking {{
    color: {TEXT_MUTED};
    font-style: italic;
    padding-left: 4px;
}}

QPushButton {{
    background-color: #0B1A2C;
    color: #A9C7E5;
    border: 1px solid #153653;
    border-radius: 9px;
    padding: 11px;
    text-align: left;
}}

QPushButton:hover {{
    background-color: #102B45;
    color: #54D8FF;
    border: 1px solid #218BC0;
}}

QPushButton:checked {{
    background-color: #102B45;
    color: #54D8FF;
    border: 1px solid #218BC0;
}}

QPushButton#send {{
    background-color: #087EAC;
    color: white;
    border: 1px solid #27C9FF;
    border-radius: 10px;
    padding: 12px 20px;
    font-weight: bold;
}}

QPushButton#send:hover {{
    background-color: #10A9DE;
}}

QPushButton#send:disabled {{
    background-color: #083A50;
    color: #7DA9C0;
    border: 1px solid #1A5B83;
}}

QPushButton#danger {{
    background-color: #4A1515;
    color: #FF9C9C;
    border: 1px solid #8A2E2E;
    border-radius: 9px;
    padding: 10px 16px;
    font-weight: bold;
}}

QPushButton#danger:hover {{
    background-color: #6B1E1E;
    color: #FFC4C4;
    border: 1px solid #B84A4A;
}}

QTextEdit#chat {{
    background-color: #060C17;
    color: {TEXT_MAIN};
    border: 1px solid #16466D;
    border-radius: 12px;
    padding: 14px;
    font-size: 14px;
    selection-background-color: #087EAC;
}}

QTextEdit#readonly {{
    background-color: #060C17;
    color: #A6C2DF;
    border: 1px solid #16466D;
    border-radius: 12px;
    padding: 14px;
    font-size: 13px;
    font-family: Consolas, "Courier New", monospace;
}}

QLineEdit#message {{
    background-color: #0B1422;
    color: #F0F8FF;
    border: 1px solid #1A5B83;
    border-radius: 10px;
    padding: 14px;
    font-size: 14px;
}}

QLineEdit#message:focus {{
    border: 1px solid #39CBFF;
}}

QScrollBar:vertical {{
    background: #07101D;
    width: 8px;
    margin: 4px;
}}

QScrollBar::handle:vertical {{
    background: #176B91;
    border-radius: 4px;
    min-height: 25px;
}}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0px;
}}
"""


# ==========================================
# BACKGROUND WORKER (keeps GUI responsive)
# ==========================================

class ReplyWorker(QThread):
    finished_reply = Signal(str)

    def __init__(self, text, parent=None):
        super().__init__(parent)
        self._text = text

    def run(self):
        try:
            reply = assistant_reply(self._text)
        except Exception as e:
            reply = f"Erro: {e}"
        self.finished_reply.emit(reply)


# ==========================================
# MAIN WINDOW
# ==========================================

class AbbyWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("ABYSS TECHNOLOGY — ABBY")
        self.resize(1200, 760)
        self.setMinimumSize(850, 550)
        self.setStyleSheet(STYLE)

        self._worker = None

        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(12)

        # LEFT SIDEBAR
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)

        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 24, 14, 16)
        side.setSpacing(12)

        logo = QLabel("◈")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("color: #36D5FF; font-size: 42px;")
        side.addWidget(logo)

        brand = QLabel("A B B Y")
        brand.setObjectName("brand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side.addWidget(brand)

        tagline = QLabel("SUA ASSISTENTE DE IA")
        tagline.setObjectName("subtitle")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side.addWidget(tagline)

        side.addSpacing(24)

        self.btn_chat = QPushButton("◈   Conversa")
        self.btn_memory = QPushButton("◎   Memória")
        self.btn_settings = QPushButton("⚙   Configurações")
        self.btn_about = QPushButton("ⓘ   Sobre")

        for btn in (self.btn_chat, self.btn_memory, self.btn_settings, self.btn_about):
            btn.setCheckable(True)
            side.addWidget(btn)

        self.btn_chat.setChecked(True)

        side.addStretch()

        motto = QLabel("P E N S A R\nA P R E N D E R\nE V O L U I R")
        motto.setStyleSheet("color: #2789B9; font-size: 11px;")
        motto.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side.addWidget(motto)

        side.addSpacing(20)

        signature = QLabel("◈ ABYSS TECHNOLOGY")
        signature.setStyleSheet("color: #43CFFF; font-size: 9px;")
        signature.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side.addWidget(signature)

        root.addWidget(sidebar)

        # CENTER + STACKED PAGES
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(12)

        root.addWidget(center, 1)

        header = QFrame()
        header.setObjectName("header")

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 14, 20, 14)

        header_text = QVBoxLayout()

        heading = QLabel("ABBY")
        heading.setObjectName("brand")
        heading.setStyleSheet("font-size: 28px;")

        description = QLabel("Inteligência Artificial  •  Sempre com você")
        description.setObjectName("info")

        header_text.addWidget(heading)
        header_text.addWidget(description)

        header_layout.addLayout(header_text)
        header_layout.addStretch()

        status = QLabel("●  Sistema iniciado")
        status.setObjectName("status")
        header_layout.addWidget(status)

        center_layout.addWidget(header)

        # QStackedWidget
        self.stack = QStackedWidget()
        center_layout.addWidget(self.stack, 1)

        # --- Página de Conversa ---
        self.chat_page = QWidget()
        chat_layout = QVBoxLayout(self.chat_page)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(10)

        self.chat = QTextEdit()
        self.chat.setObjectName("chat")
        self.chat.setReadOnly(True)
        self.chat.setPlaceholderText("Suas conversas com Abby aparecerão aqui...")
        chat_layout.addWidget(self.chat, 1)

        self.thinking = QLabel("")
        self.thinking.setObjectName("thinking")
        self.thinking.setVisible(False)
        chat_layout.addWidget(self.thinking)

        composer = QHBoxLayout()
        composer.setSpacing(10)

        self.message = QLineEdit()
        self.message.setObjectName("message")
        self.message.setPlaceholderText("Digite uma mensagem para Abby...")
        self.message.returnPressed.connect(self.send_message)
        composer.addWidget(self.message, 1)

        self.send_btn = QPushButton("➤  ENVIAR")
        self.send_btn.setObjectName("send")
        self.send_btn.setMinimumWidth(110)
        self.send_btn.clicked.connect(self.send_message)
        composer.addWidget(self.send_btn)

        chat_layout.addLayout(composer)

        self.stack.addWidget(self.chat_page)

        # --- Página de Memória ---
        self.memory_page = QWidget()
        mem_layout = QVBoxLayout(self.memory_page)
        mem_layout.setContentsMargins(0, 0, 0, 0)
        mem_layout.setSpacing(12)

        mem_frame = QFrame()
        mem_frame.setObjectName("panel")
        mem_inner = QVBoxLayout(mem_frame)
        mem_inner.setContentsMargins(24, 24, 24, 24)
        mem_inner.setSpacing(12)

        mem_title = QLabel("MEMÓRIA DA ABBY")
        mem_title.setObjectName("section")
        mem_inner.addWidget(mem_title)

        mem_hint = QLabel(
            "Tudo o que a Abby lembra sobre você fica salvo em memory.json "
            "e é injetado automaticamente nas conversas."
        )
        mem_hint.setObjectName("info")
        mem_hint.setWordWrap(True)
        mem_inner.addWidget(mem_hint)

        self.memory_view = QTextEdit()
        self.memory_view.setObjectName("readonly")
        self.memory_view.setReadOnly(True)
        mem_inner.addWidget(self.memory_view, 1)

        mem_actions = QHBoxLayout()
        mem_actions.setSpacing(10)

        self.btn_refresh_mem = QPushButton("↻  Atualizar")
        self.btn_refresh_mem.clicked.connect(self.refresh_memory_view)
        mem_actions.addWidget(self.btn_refresh_mem)

        self.btn_clear_mem = QPushButton("✕  Limpar memória")
        self.btn_clear_mem.setObjectName("danger")
        self.btn_clear_mem.clicked.connect(self.confirm_clear_memory)
        mem_actions.addWidget(self.btn_clear_mem)

        mem_actions.addStretch()
        mem_inner.addLayout(mem_actions)

        mem_layout.addWidget(mem_frame)

        self.stack.addWidget(self.memory_page)

        # --- Página de Configurações ---
        self.settings_page = QWidget()
        set_layout = QVBoxLayout(self.settings_page)
        set_layout.setContentsMargins(0, 0, 0, 0)

        set_frame = QFrame()
        set_frame.setObjectName("panel")
        set_inner = QVBoxLayout(set_frame)
        set_inner.setContentsMargins(24, 24, 24, 24)
        set_inner.setSpacing(12)

        set_title = QLabel("CONFIGURAÇÕES")
        set_title.setObjectName("section")
        set_inner.addWidget(set_title)

        set_hint = QLabel(
            "Informações da conexão atual. A chave da API nunca é exibida."
        )
        set_hint.setObjectName("info")
        set_hint.setWordWrap(True)
        set_inner.addWidget(set_hint)

        self.settings_view = QTextEdit()
        self.settings_view.setObjectName("readonly")
        self.settings_view.setReadOnly(True)
        set_inner.addWidget(self.settings_view, 1)

        set_inner.addStretch()

        set_layout.addWidget(set_frame)

        self.stack.addWidget(self.settings_page)

        # --- Página Sobre ---
        self.about_page = QWidget()
        ab_layout = QVBoxLayout(self.about_page)
        ab_layout.setContentsMargins(0, 0, 0, 0)

        ab_frame = QFrame()
        ab_frame.setObjectName("panel")
        ab_inner = QVBoxLayout(ab_frame)
        ab_inner.setContentsMargins(24, 24, 24, 24)
        ab_inner.setSpacing(12)

        ab_title = QLabel("SOBRE ABBY")
        ab_title.setObjectName("section")
        ab_inner.addWidget(ab_title)

        ab_body = QLabel(
            "ABYSS TECHNOLOGY — ABBY\n\n"
            "Assistente de IA construída com PySide6 + Python.\n"
            "Interface futurista, memória persistente e conexão via Groq."
        )
        ab_body.setObjectName("info")
        ab_body.setWordWrap(True)
        ab_inner.addWidget(ab_body)

        ab_inner.addStretch()

        ab_layout.addWidget(ab_frame)

        self.stack.addWidget(self.about_page)

        # Navegação da sidebar
        self.btn_chat.clicked.connect(lambda: self._go_to(0, self.btn_chat))
        self.btn_memory.clicked.connect(lambda: self._go_to(1, self.btn_memory))
        self.btn_settings.clicked.connect(lambda: self._go_to(2, self.btn_settings))
        self.btn_about.clicked.connect(lambda: self._go_to(3, self.btn_about))

        # RIGHT PANEL
        right = QFrame()
        right.setObjectName("panel")
        right.setFixedWidth(205)

        info_layout = QVBoxLayout(right)
        info_layout.setContentsMargins(14, 20, 14, 20)
        info_layout.setSpacing(14)

        core = QLabel("◉")
        core.setAlignment(Qt.AlignmentFlag.AlignCenter)
        core.setStyleSheet("color: #39D5FF; font-size: 76px;")
        info_layout.addWidget(core)

        core_name = QLabel("A B B Y")
        core_name.setObjectName("brand")
        core_name.setStyleSheet("font-size: 22px;")
        core_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info_layout.addWidget(core_name)

        core_status = QLabel("Assistente pessoal")
        core_status.setObjectName("info")
        core_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info_layout.addWidget(core_status)

        info_layout.addSpacing(12)

        capabilities = QLabel("CAPACIDADES")
        capabilities.setObjectName("section")
        info_layout.addWidget(capabilities)

        for capability in [
            "◈  Conversação com IA",
            "◎  Memória persistente",
            "◇  Conexão com Groq",
            "⌘  Assistência inteligente",
        ]:
            label = QLabel(capability)
            label.setObjectName("info")
            label.setWordWrap(True)
            info_layout.addWidget(label)

        info_layout.addSpacing(14)

        system_title = QLabel("SISTEMA")
        system_title.setObjectName("section")
        info_layout.addWidget(system_title)

        for line in [
            "●  Interface iniciada",
            "●  Núcleo Python",
            "●  Pronto para conversar",
        ]:
            label = QLabel(line)
            label.setObjectName("info")
            label.setWordWrap(True)
            info_layout.addWidget(label)

        info_layout.addStretch()

        quote = QLabel(
            "“Não sou apenas uma IA.\n"
            "Sou a Abby, pronta para\n"
            "ajudar você.”"
        )
        quote.setWordWrap(True)
        quote.setStyleSheet(f"color: {TEXT_QUOTE}; font-style: italic;")
        info_layout.addWidget(quote)

        root.addWidget(right)

        # Initial message
        self.chat.append(
            f'<span style="color:{ACCENT};">'
            '<b>ABBY</b></span><br>'
            f'<span style="color:{TEXT_MAIN};">'
            'Sistema visual inicializado. '
            'Pronta para receber mensagens.</span><br><br>'
        )

        # Popular views iniciais
        self.refresh_memory_view()
        self.refresh_settings_view()

        self.message.setFocus()

    # --------------------------------------
    # Helpers
    # --------------------------------------

    def _go_to(self, index, button):
        for btn in (self.btn_chat, self.btn_memory, self.btn_settings, self.btn_about):
            btn.setChecked(btn is button)
        self.stack.setCurrentIndex(index)

        if index == 1:
            self.refresh_memory_view()
        elif index == 2:
            self.refresh_settings_view()

    # --------------------------------------
    # Memória
    # --------------------------------------

    def refresh_memory_view(self):
        name = memory.get("user_name") or "(ainda não informado)"
        facts = memory.get("facts") or []

        lines = [
            "Nome do usuário:",
            f"  {name}",
            "",
            f"Fatos memorizados ({len(facts)}):",
        ]

        if facts:
            for i, fact in enumerate(facts, 1):
                lines.append(f"  {i}. {fact}")
        else:
            lines.append("  (nenhum fato memorizado ainda)")

        lines.append("")
        lines.append(f"Histórico de conversas: {len(history)} mensagem(ns) salva(s)")

        self.memory_view.setPlainText("\n".join(lines))

    def confirm_clear_memory(self):
        reply = QMessageBox.question(
            self,
            "Limpar memória",
            "Isso apaga o nome, os fatos e o histórico salvos.\nDeseja continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            clear_memory()
            clear_history()
            self.refresh_memory_view()
            QMessageBox.information(self, "Memória", "Memória e histórico limpos.")

    # --------------------------------------
    # Configurações
    # --------------------------------------

    def refresh_settings_view(self):
        api_status = "conectada" if BASE_URL else "não configurada"
        lines = [
            "Conexão:",
            f"  Modelo:   {MODEL}",
            f"  Base URL: {BASE_URL}",
            f"  Status:   {api_status}",
            "",
            "Arquivos:",
            "  openai.env         (chave da API — não versionado)",
            "  memory.json        (memória persistente)",
            "  conversations.json (histórico de conversas)",
            "",
            "A chave da API é carregada do openai.env e nunca é exibida aqui.",
        ]
        self.settings_view.setPlainText("\n".join(lines))

    # --------------------------------------
    # Envio de mensagem
    # --------------------------------------

    def send_message(self):
        if self._worker is not None and self._worker.isRunning():
            return

        text = self.message.text().strip()
        if not text:
            return

        self.chat.append(
            f'<span style="color:{ACCENT_SOFT};"><b>VOCÊ</b></span><br>'
            f'<span style="color:#FFFFFF;">{self.escape_html(text)}</span><br><br>'
        )
        self.message.clear()

        self.message.setEnabled(False)
        self.send_btn.setEnabled(False)

        self.thinking.setText("Abby está pensando…")
        self.thinking.setVisible(True)

        self._worker = ReplyWorker(text, self)
        self._worker.finished_reply.connect(self._on_reply)
        self._worker.start()

    def _on_reply(self, reply):
        self.thinking.setVisible(False)
        self.thinking.setText("")

        text = str(reply)
        is_error = text.startswith("Erro:")
        color = TEXT_ERROR if is_error else TEXT_REPLY

        self.chat.append(
            f'<span style="color:{ACCENT_SOFT};"><b>ABBY</b></span><br>'
            f'<span style="color:{color};">{self.escape_html(text)}</span><br><br>'
        )

        self._worker = None

        self.message.setEnabled(True)
        self.send_btn.setEnabled(True)
        self.message.setFocus()

        self.chat.verticalScrollBar().setValue(
            self.chat.verticalScrollBar().maximum()
        )

        # Atualiza a view de memória (caso a Abby tenha aprendido algo)
        self.refresh_memory_view()

    # --------------------------------------
    # Ciclo de vida
    # --------------------------------------

    def closeEvent(self, event):
        if self._worker is not None and self._worker.isRunning():
            self._worker.quit()
            self._worker.wait(2000)
        super().closeEvent(event)

    # --------------------------------------
    # Utilitário
    # --------------------------------------

    @staticmethod
    def escape_html(text):
        return (
            text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&#39;")
                .replace("\n", "<br>")
        )


# ==========================================
# START ABBY
# ==========================================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AbbyWindow()
    window.show()
    sys.exit(app.exec())