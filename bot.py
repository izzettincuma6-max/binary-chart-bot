import io
import os
from google import genai
from PIL import Image
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """
أنت محلل فني لتداول الخيارات الثنائية. حلّل صورة الشارت المرسلة باختصار ووضوح:
1. الاتجاه العام (صاعد / هابط / عرضي).
2. حركة السعر والدعوم والمقاومات والترند.
3. المؤشرات الظاهرة في الصورة (إن وجدت).
4. القرار المقترح (Call 🟢 / Put 🔴 / تجنب ⚪) والمدة التقريبية حسب الفريم.
5. مستوى الثقة وتنبيه مختصر بالمخاطر.
"""


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "أهلاً بك. أرسل صورة واضحة للشارت (ويُفضّل ذكر الفريم في الوصف) لتحليلها."
    )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not TELEGRAM_TOKEN or not GEMINI_API_KEY:
        await update.message.reply_text("المفاتيح غير مضبوطة في متغيرات البيئة.")
        return

    status_msg = await update.message.reply_text("⏳ جاري تحليل الشارت...")
    try:
        photo_file = await update.message.photo[-1].get_file()
        photo_bytes = await photo_file.download_as_bytearray()
        image = Image.open(io.BytesIO(photo_bytes))

        caption = update.message.caption or ""
        prompt = f"{SYSTEM_PROMPT}\nملاحظة المستخدم: {caption}" if caption else SYSTEM_PROMPT

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[image, prompt],
        )
        await status_msg.edit_text(response.text or "لم أتمكن من استخراج تحليل واضح.")
    except Exception as exc:
        await status_msg.edit_text(f"تعذر إتمام التحليل: {exc}")


def main() -> None:
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.run_polling()


if __name__ == "__main__":
    main()
