import json
import os
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

TZ_BR = ZoneInfo("America/Sao_Paulo")


def montar_mensagem(data_ref: datetime, santos: dict) -> str:
    chave = data_ref.strftime("%m-%d")
    entrada = santos.get(chave)
    data_br = data_ref.strftime("%d/%m/%Y")
    if not entrada:
        return f"🕊️ <b>Santo do dia</b> ({data_br})\nSem registro no arquivo para hoje."
    return (
        f"🕊️ <b>Santo do dia</b> ({data_br})\n"
        f"<b>{entrada['nome']}</b>\n\n"
        f"{entrada['resumo']}"
    )


def main() -> None:
    hoje = datetime.now(TZ_BR)
    with open("santos.json", encoding="utf-8") as f:
        santos = json.load(f)

    texto = montar_mensagem(hoje, santos)
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": texto,
        "parse_mode": "HTML",
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()


if __name__ == "__main__":
    main()
