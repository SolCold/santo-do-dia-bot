import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from aiohttp import web
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TZ_BR = ZoneInfo("America/Sao_Paulo")


def carregar_santos() -> dict:
    if not os.path.exists("santos.json"):
        return {}
    with open("santos.json", encoding="utf-8") as f:
        return json.load(f)


SANTOS = carregar_santos()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "Use /santohoje para ver o santo do dia (horário de Brasília)."
        )


async def santohoje(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return

    hoje = datetime.now(TZ_BR)
    chave = hoje.strftime("%m-%d")
    entrada = SANTOS.get(chave)
    data_br = hoje.strftime("%d/%m/%Y")

    if not entrada:
        msg = f"🕊️ <b>Santo do dia</b> ({data_br})\nSem registro no arquivo para hoje."
    else:
        msg = (
            f"🕊️ <b>Santo do dia</b> ({data_br})\n"
            f"<b>{entrada['nome']}</b>\n\n"
            f"{entrada['resumo']}"
        )

    await update.message.reply_html(msg)


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN não configurado nas variáveis de ambiente.")

    port = int(os.environ.get("PORT", "8080"))
    ptb_app = Application.builder().token(token).build()
    ptb_app.add_handler(CommandHandler("start", start))
    ptb_app.add_handler(CommandHandler("santohoje", santohoje))

    async def healthcheck(request: web.Request) -> web.Response:
        return web.Response(text="ok")

    async def telegram_webhook(request: web.Request) -> web.Response:
        data = await request.json()
        update = Update.de_json(data, ptb_app.bot)
        await ptb_app.process_update(update)
        return web.Response(text="ok")

    async def on_startup(app: web.Application) -> None:
        await ptb_app.initialize()
        await ptb_app.start()

    async def on_cleanup(app: web.Application) -> None:
        await ptb_app.stop()
        await ptb_app.shutdown()

    web_app = web.Application()
    web_app.router.add_get("/", healthcheck)
    web_app.router.add_post("/webhook", telegram_webhook)
    web_app.on_startup.append(on_startup)
    web_app.on_cleanup.append(on_cleanup)

    web.run_app(web_app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
