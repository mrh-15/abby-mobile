import json
import os
import logging

from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


# =========================
# LOGGING
# =========================

log = logging.getLogger("abby")
if not log.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


# =========================
# CONFIG
# =========================

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / "openai.env"

# Carrega o openai.env ANTES de ler qualquer variável
load_dotenv(ENV_FILE)

API_KEY = os.getenv("GROQ_API_KEY")
BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

client: OpenAI | None = None
if API_KEY:
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL, timeout=30.0)
    log.info("Cliente Groq inicializado (modelo=%s)", MODEL)
else:
    log.warning(
        "GROQ_API_KEY não encontrada em %s — Abby rodará em modo local.",
        ENV_FILE,
    )


# =========================
# PATHS
# =========================

MEMORY_FILE = BASE_DIR / "memory.json"
HISTORY_FILE = BASE_DIR / "conversations.json"

MAX_HISTORY_TURNS = 10  # 10 turnos = 20 mensagens (user + assistant)


# =========================
# MEMORY (persistent)
# =========================

DEFAULT_MEMORY = {
    "user_name": None,
    "facts": [],  # lista de strings, ex: "tem um gato chamado Mimi"
}


def load_memory() -> dict:
    if not MEMORY_FILE.exists():
        return dict(DEFAULT_MEMORY)

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        log.warning("Could not load memory: %s", e)
        return dict(DEFAULT_MEMORY)

    if not isinstance(data, dict):
        log.warning("Memory file has unexpected format, resetting.")
        return dict(DEFAULT_MEMORY)

    # Garante que todas as chaves existem (compatibilidade com versões antigas)
    merged = dict(DEFAULT_MEMORY)
    merged.update(data)
    return merged


def save_memory() -> None:
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory, f, indent=4, ensure_ascii=False)
    except OSError as e:
        log.error("Could not save memory: %s", e)


memory = load_memory()


# =========================
# HISTORY (persistent)
# =========================

def load_history() -> list:
    if not HISTORY_FILE.exists():
        return []

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        log.warning("Could not load history: %s", e)
        return []

    if not isinstance(data, list):
        log.warning("History file has unexpected format, resetting.")
        return []

    return data


def save_history() -> None:
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=4, ensure_ascii=False)
    except OSError as e:
        log.error("Could not save history: %s", e)


history: list = load_history()


# =========================
# SYSTEM PROMPT
# =========================

SYSTEM_PROMPT = (
    "You are Abby, a helpful AI assistant created by ABYSS TECHNOLOGY. "
    "Be friendly, clear, and concise. "
    "You can remember facts about the user when they tell you. "
    "Reply in the same language the user writes in."
)


# =========================
# MESSAGE BUILDING
# =========================

def _build_messages(user_input: str) -> list:
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Injeta o nome do usuário, se conhecido
    if memory.get("user_name"):
        msgs.append({
            "role": "system",
            "content": f"The user's name is {memory['user_name']}.",
        })

    # Injeta fatos lembrados
    facts = memory.get("facts") or []
    if facts:
        facts_text = "Known facts about the user:\n" + "\n".join(
            f"- {fact}" for fact in facts
        )
        msgs.append({"role": "system", "content": facts_text})

    # Histórico recente (rolling window)
    for turn in history[-MAX_HISTORY_TURNS * 2:]:
        msgs.append(turn)

    msgs.append({"role": "user", "content": user_input})
    return msgs


def _remember_turn(user_input: str, reply: str) -> None:
    history.append({"role": "user", "content": user_input})
    history.append({"role": "assistant", "content": reply})

    # Mantém só as últimas N*2 mensagens
    if len(history) > MAX_HISTORY_TURNS * 2:
        history[:] = history[-MAX_HISTORY_TURNS * 2:]

    save_history()


def _local_reply(user_input: str, reply: str) -> str:
    _remember_turn(user_input, reply)
    return reply


# =========================
# LOCAL INTENTS
# =========================

def _handle_local_intents(text: str, user_input: str) -> str | None:
    """Retorna resposta local ou None para cair na API."""

    if text in {"hi", "hello", "hey", "oi", "olá", "ola"}:
        return _local_reply(user_input, "Hello! How can I help you?")

    if text in {"bye", "exit", "tchau", "adeus"}:
        return _local_reply(user_input, "Goodbye!")

    # "my name is X" / "meu nome é X"
    for prefix in ("my name is ", "meu nome é ", "meu nome e "):
        if text.startswith(prefix):
            name = user_input[len(prefix):].strip()
            if name:
                memory["user_name"] = name
                save_memory()
                return _local_reply(user_input, f"Nice to meet you, {name}!")
            return _local_reply(user_input, "What name should I call you?")

    if "your name" in text or "seu nome" in text:
        return _local_reply(user_input, "I'm Abby.")

    if (
        "what's my name" in text
        or "what is my name" in text
        or "qual é o meu nome" in text
        or "qual o meu nome" in text
    ):
        if memory.get("user_name"):
            return _local_reply(
                user_input,
                f"Your name is {memory['user_name']}.",
            )
        return _local_reply(
            user_input,
            "You haven't told me your name yet.",
        )

    # "remember that ..." / "lembre que ..."
    for prefix in ("remember that ", "lembre que ", "lembra que "):
        if text.startswith(prefix):
            fact = user_input[len(prefix):].strip()
            if fact:
                memory.setdefault("facts", []).append(fact)
                save_memory()
                return _local_reply(user_input, f"Got it — I'll remember: {fact}")
            return _local_reply(user_input, "What should I remember?")

    return None


# =========================
# ASSISTANT
# =========================

def assistant_reply(user_input: str) -> str:
    text = user_input.lower().strip()

    # 1) Intenções locais (sem API)
    local = _handle_local_intents(text, user_input)
    if local is not None:
        return local

    # 2) Sem cliente → modo local
    if client is None:
        return (
            "Erro: chave da API não configurada. "
            "Defina GROQ_API_KEY no openai.env."
        )

    # 3) Chamada à API
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=_build_messages(user_input),
            temperature=0.7,
        )
        reply = response.choices[0].message.content or "(empty reply)"
        _remember_turn(user_input, reply)
        return reply

    except Exception as e:
        log.exception("API call failed")
        return f"Erro: falha na API ({type(e).__name__}: {e})"


# =========================
# UTILS
# =========================

def clear_history() -> None:
    history.clear()
    save_history()


def clear_memory() -> None:
    memory.clear()
    memory.update(DEFAULT_MEMORY)
    save_memory()


# =========================
# TESTE RÁPIDO (rodar direto)
# =========================

if __name__ == "__main__":
    print("=== Teste do abby_core ===")
    print(f"API configurada: {client is not None}")
    print(f"Modelo: {MODEL}")
    print()

    for msg in [
        "hi",
        "my name is Luna",
        "what's my name",
        "lembre que tenho um gato chamado Mimi",
        "bye",
    ]:
        print(f"> {msg}")
        print(f"< {assistant_reply(msg)}")
        print()