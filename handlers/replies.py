from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy.future import select
from database.session import AsyncSessionLocal
from database.models import Article
import os

OWNER_ID = int(os.getenv("OWNER_ID"))

@Client.on_message(filters.reply & filters.user(OWNER_ID))
async def on_manual_edit_reply(client: Client, message: Message):
    reply_to = message.reply_to_message
    if not reply_to: return

    if "EDIT MODE ACTIVATED" in (reply_to.text or ""):
        new_text = message.text

        if len(new_text) > 950:
            await message.reply_text("⚠️ **Warning:** Text is too long for a single caption. It will be truncated when published.")

        async with AsyncSessionLocal() as db:
            stmt = select(Article).where(Article.status == "review_stage_2").order_by(Article.id.desc()).limit(1)
            article = (await db.execute(stmt)).scalar_one_or_none()
            
            if not article:
                await message.reply_text("❌ No active article to edit.")
                return

            article.content_translated = new_text
            await db.commit()
            
            await message.reply_text("✅ **Text Updated!**")
            
            final_text = (
                f"**{article.title_translated}**\n\n"
                f"{article.content_translated}"
            )
            
            buttons = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("📢 Publish Updated", callback_data=f"publish_{article.id}"),
                    InlineKeyboardButton("✏️ Edit Again", callback_data=f"edit_mode_{article.id}")
                ]
            ])
            
            caption = final_text[:1020] + "..." if len(final_text) > 1024 else final_text

            if article.image_url:
                await client.send_photo(
                    chat_id=message.chat.id,
                    photo=article.image_url,
                    caption=caption,
                    reply_markup=buttons
                )