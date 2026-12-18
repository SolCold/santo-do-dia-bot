import json
import logging
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from aiohttp import web
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("santo-webhook")

TZ_BR = ZoneInfo("America/Sao_Paulo")


def carregar_santos() -> dict:
    if not os.path.exists("santos.json"):
        logger.warning("santos.json não encontrado na raiz.")
        return {}
    with open("santos.json", encoding="utf-8") as f:
        return json.load(f)


SANTOS = carregar_santos()
PTB_APP: Application | None = None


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
    port = int(os.environ.get("PORT", "8080"))

    async def healthcheck(request: web.Request) -> web.Response:
        return web.Response(text="ok")

    async def telegram_webhook(request: web.Request) -> web.Response:
        if PTB_APP is None:
            logger.error("TELEGRAM_BOT_TOKEN não configurado; webhook ignorado.")
            return web.Response(status=503, text="bot not initialized")
        data = await request.json()
        update = Update.de_json(data, PTB_APP.bot)
        await PTB_APP.process_update(update)
        return web.Response(text="ok")

    async def on_startup(app: web.Application) -> None:
        global PTB_APP
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            logger.error("Variável TELEGRAM_BOT_TOKEN ausente ou vazia.")
            return
        try:
            ptb = Application.builder().token(token).build()
            ptb.add_handler(CommandHandler("start", start))
            ptb.add_handler(CommandHandler("santohoje", santohoje))
            await ptb.initialize()
            await ptb.start()
            PTB_APP = ptb
            logger.info("Bot Telegram inicializado com sucesso.")
        except Exception:
            logger.exception("Falha ao inicializar o bot Telegram no startup.")

    async def on_cleanup(app: web.Application) -> None:
        if PTB_APP is not None:
            await PTB_APP.stop()
            await PTB_APP.shutdown()

    web_app = web.Application()
    web_app.router.add_get("/", healthcheck)
    web_app.router.add_post("/webhook", telegram_webhook)
    web_app.on_startup.append(on_startup)
    web_app.on_cleanup.append(on_cleanup)

    logger.info("Iniciando servidor webhook na porta %s", port)
    web.run_app(web_app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
