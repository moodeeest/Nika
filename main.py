import json
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

TELEGRAM_TOKEN = "8190948114:AAF2Q6M9IG1jTYyIGZZRWbzEXJ6FPOKme4M"
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3"

# --- Load system prompt from JSON file ---
def load_system_prompt():
    with open("prompt.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("system_prompt", "")

SYSTEM_PROMPT = load_system_prompt()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Ollama is ready. Send me a message!")

def stream_ollama_response(prompt):
    payload = {
        "model": MODEL,
        "prompt": f"{SYSTEM_PROMPT}\n\nUser: {prompt}\n\nAssistant:",
        "stream": True
    }

    with requests.post(OLLAMA_URL, json=payload, stream=True) as r:
        for line in r.iter_lines():
            if line:
                try:
                    obj = json.loads(line.decode("utf-8"))
                    if "response" in obj:
                        yield obj["response"]
                except json.JSONDecodeError:
                    continue

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_input = update.message.text
    chat_id = update.message.chat_id

    try:
        await context.bot.send_chat_action(chat_id, "typing")

        full_text = ""
        for token in stream_ollama_response(user_input):
            full_text += token

        await context.bot.send_message(chat_id, full_text.strip() or "⚠️ Ollama gave an empty response.")
    except Exception as e:
        await context.bot.send_message(chat_id, f"Error: {str(e)}")

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("✅ Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()