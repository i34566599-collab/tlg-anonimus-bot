from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, ContextTypes, filters
import os

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

# Режим по умолчанию: 'anon', 'full', 'semi'
mode = "anon"

# Хранит: id сообщения в админ-чате -> id пользователя
message_map = {}

# Команда /start с оригинальным приветствием
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_cmd = update.message.text  # как написал пользователь
    reply_text = f"{user_cmd}\n\n<blockquote>Создано с помощью @ReFatherBot</blockquote>"
    await update.message.reply_text(reply_text, parse_mode="HTML")

# Смена режима
async def set_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global mode
    if update.effective_user.id != ADMIN_ID:
        return

    if not context.args:
        await update.message.reply_text(f"Текущий режим: {mode}")
        return

    new_mode = context.args[0].lower()
    if new_mode in ["anon", "full", "semi"]:
        mode = new_mode
        await update.message.reply_text(f"Режим изменён на: {mode}")
    else:
        await update.message.reply_text("Неверный режим! Доступные: anon, full, semi")

# Обработка сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    # Сообщение от админа
    if user.id == ADMIN_ID:
        if update.message.reply_to_message:
            original_msg_id = update.message.reply_to_message.message_id
            target_id = message_map.get(original_msg_id)
            if target_id:
                await context.bot.send_message(chat_id=target_id, text=update.message.text)
        return

    # Сообщение от обычного пользователя
    if mode == "anon":
        # Анонимно: только текст
        sent = await context.bot.send_message(chat_id=ADMIN_ID, text=update.message.text)
        message_map[sent.message_id] = user.id

    elif mode == "full":
        # Неанонимно: пересылаем + айди/ник
        forwarded = await context.bot.forward_message(
            chat_id=ADMIN_ID,
            from_chat_id=update.effective_chat.id,
            message_id=update.message.message_id
        )
        info = f"\n👤 @{user.username if user.username else 'без_ника'}\n🆔 {user.id}"
        sent_info = await context.bot.send_message(chat_id=ADMIN_ID, text=info)
        message_map[forwarded.message_id] = user.id
        message_map[sent_info.message_id] = user.id

    elif mode == "semi":
        # Полуанонимно: текст как от бота + айди/ник отдельно
        sent = await context.bot.send_message(chat_id=ADMIN_ID, text=update.message.text)
        info = f"\n👤 @{user.username if user.username else 'без_ника'}\n🆔 {user.id}"
        sent_info = await context.bot.send_message(chat_id=ADMIN_ID, text=info)
        message_map[sent.message_id] = user.id
        message_map[sent_info.message_id] = user.id

# Настройка приложения
app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("mode", set_mode))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
app.run_polling()
