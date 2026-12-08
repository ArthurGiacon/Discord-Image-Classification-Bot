"""Discord bot that receives images and answers in Portuguese."""
from __future__ import annotations

import asyncio
import io
import logging
import os
import tempfile
import time
from pathlib import Path
from typing import Any

import discord
from discord.ext import commands
from dotenv import load_dotenv
from PIL import Image, ImageOps, UnidentifiedImageError

from inference import ImageInference, load_class_catalog
from responses import format_answer

load_dotenv()
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("discord-image-classification-bot")

TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
PREFIX = os.getenv("BOT_PREFIX", "!")
MAX_IMAGE_BYTES = int(os.getenv("MAX_IMAGE_BYTES", str(8 * 1024 * 1024)))
RATE_LIMIT_SECONDS = float(os.getenv("RATE_LIMIT_SECONDS", "4"))
MAX_IMAGES_PER_MESSAGE = int(os.getenv("MAX_IMAGES_PER_MESSAGE", "1"))
CLASS_CATALOG_PATH = os.getenv("CLASS_CATALOG_PATH", str(Path(__file__).parent / "models" / "classes.json"))

intents = discord.Intents.default()
intents.message_content = True  # Enable Message Content Intent in the Discord Developer Portal.
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)
bot.analyzer: ImageInference | None = None  # type: ignore[attr-defined]
bot.startup_error: str | None = None  # type: ignore[attr-defined]
last_request_by_user: dict[int, float] = {}


@bot.event
async def on_ready() -> None:
    if bot.analyzer is None and bot.startup_error is None:  # type: ignore[attr-defined]
        try:
            logger.info("Carregando o classificador multilíngue de imagens...")
            bot.analyzer = await asyncio.to_thread(ImageInference.from_environment)  # type: ignore[attr-defined]
            logger.info("Classificador carregado. Bot conectado como %s", bot.user)
        except Exception as exc:
            bot.startup_error = str(exc)  # type: ignore[attr-defined]
            logger.exception("Não foi possível carregar o classificador")
    else:
        logger.info("Bot conectado como %s", bot.user)


@bot.command(name="ajuda", aliases=["help", "comandos"])
async def help_command(ctx: commands.Context) -> None:
    prefix = PREFIX
    await ctx.reply(
        f"Olá! Eu comparo imagens com categorias de animais, objetos, alimentos e paisagens.\n\n"
        f"• Envie uma imagem com uma pergunta, por exemplo: `Que animal é esse?`\n"
        f"• `{prefix}categorias` — lista as categorias disponíveis.\n"
        f"• `{prefix}status` — verifica se a IA está pronta.\n"
        f"• `{prefix}ajuda` — mostra esta mensagem.\n\n"
        "Envie uma imagem nítida para obter melhores resultados."
    )


@bot.command(name="categorias", aliases=["classes", "lista"])
async def categories_command(ctx: commands.Context) -> None:
    """Show the categories currently available to the image classifier."""
    try:
        catalog = load_class_catalog(CLASS_CATALOG_PATH)
    except Exception:
        logger.exception("Não foi possível ler o catálogo de categorias")
        await ctx.reply("Não consegui carregar a lista de categorias. Confira models/classes.json.")
        return

    grouped: dict[str, list[str]] = {}
    for item in catalog:
        grouped.setdefault(item["group"], []).append(item["name"])
    sections = [f"**{group.title()}**: {', '.join(names)}" for group, names in grouped.items()]
    await ctx.reply("**Categorias que consigo comparar:**\n" + "\n".join(sections))


@bot.command(name="status")
async def status_command(ctx: commands.Context) -> None:
    if bot.analyzer is not None:  # type: ignore[attr-defined]
        message = "Estou online e o classificador multilíngue foi carregado."
    elif bot.startup_error:  # type: ignore[attr-defined]
        message = "Estou online, mas não consegui carregar os modelos. Confira os caminhos e as dependências no terminal."
    else:
        message = "Estou online e ainda estou inicializando os modelos."
    await ctx.reply(message)


def is_image_attachment(attachment: discord.Attachment) -> bool:
    content_type = (attachment.content_type or "").lower()
    suffix = Path(attachment.filename).suffix.lower()
    return content_type.startswith("image/") or suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def validate_image_bytes(data: bytes) -> None:
    if not data:
        raise ValueError("O arquivo enviado está vazio.")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f"A imagem é muito grande. O limite configurado é {MAX_IMAGE_BYTES // (1024 * 1024)} MB.")
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
        with Image.open(io.BytesIO(data)) as image:
            ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError("Não consegui abrir essa imagem. Envie um arquivo PNG, JPG ou WEBP válido.") from exc


@bot.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot:
        return

    await bot.process_commands(message)

    image_attachments = [item for item in message.attachments if is_image_attachment(item)]
    if not image_attachments:
        if message.content.strip() and not message.content.strip().startswith(PREFIX):
            # Avoid replying to every ordinary chat message; only guide users who clearly ask about an image.
            text = message.content.casefold()
            if any(word in text for word in ("analise essa imagem", "analisa essa imagem", "classifique a imagem", "identifique a imagem")):
                await message.reply("Claro! Envie a imagem junto com a sua pergunta para eu analisar.")
        return

    now = time.monotonic()
    previous = last_request_by_user.get(message.author.id, 0.0)
    if now - previous < RATE_LIMIT_SECONDS:
        await message.reply("Aguarde alguns segundos antes de enviar outra imagem.")
        return
    last_request_by_user[message.author.id] = now

    analyzer: ImageInference | None = bot.analyzer  # type: ignore[attr-defined]
    if analyzer is None:
        if bot.startup_error:  # type: ignore[attr-defined]
            await message.reply(
                "Ainda não consigo analisar imagens porque os modelos não foram carregados. "
                "O responsável pelo bot precisa conferir os arquivos e as configurações."
            )
        else:
            await message.reply("Estou iniciando os modelos. Tente novamente em instantes.")
        return

    for attachment in image_attachments[:MAX_IMAGES_PER_MESSAGE]:
        try:
            data = await attachment.read()
            validate_image_bytes(data)
            with tempfile.TemporaryDirectory(prefix="discord_upload_") as directory:
                image_path = Path(directory) / "upload_image.jpg"
                with Image.open(io.BytesIO(data)) as uploaded:
                    ImageOps.exif_transpose(uploaded).convert("RGB").save(image_path, format="JPEG", quality=95)

                async with message.channel.typing():
                    result: dict[str, Any] = await asyncio.to_thread(analyzer.analyze_image, image_path)

            answer = format_answer(result, message.content)
            annotated = result.get("annotated_image")
            if annotated:
                file = discord.File(io.BytesIO(annotated), filename="resultado_analise.jpg")
                await message.reply(content=answer, file=file, mention_author=False)
            else:
                await message.reply(content=answer, mention_author=False)
        except ValueError as exc:
            await message.reply(str(exc), mention_author=False)
        except discord.HTTPException:
            logger.exception("Falha ao responder no Discord")
        except Exception:
            logger.exception("Erro ao analisar imagem enviada por %s", message.author.id)
            await message.reply(
                "Ocorreu um erro durante a análise. Tente enviar outra imagem. "
                "Se o problema continuar, o responsável pelo bot deve conferir o terminal.",
                mention_author=False,
            )


if __name__ == "__main__":
    if not TOKEN or TOKEN == "COLE_SEU_TOKEN_AQUI":
        raise SystemExit(
            "Token do Discord não configurado. Copie .env.example para .env e preencha DISCORD_TOKEN."
        )
    bot.run(TOKEN, log_handler=None)
