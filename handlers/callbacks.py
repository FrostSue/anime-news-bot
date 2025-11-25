import os
from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
from database.session import AsyncSessionLocal
from database.models import Article, Config
from sqlalchemy.future import select
from services.ai_service import AIService

async def get_target_channel_id():
    async with AsyncSessionLocal() as db:
        stmt = select(Config).where(Config.key == "target_channel_id")
        config = (await db.execute(stmt)).scalar_one_or_none()
        if config:
            return int(config.value)
    env_id = os.getenv("TARGET_CHANNEL_ID")
    return int(env_id) if env_id else None

@Client.on_callback_query(filters.regex(r"^approve_s1_(\d+)"))
async def on_approve_stage1(client: Client, callback: CallbackQuery):
    article_id = int(callback.data.split("_")[-1])
    
    await callback.answer("⏳ Processing with AI...", show_alert=False)
    await callback.message.edit_caption(caption="⏳ **AI is translating... Please wait.**")

    async with AsyncSessionLocal() as db:
        stmt = select(Article).where(Article.id == article_id)
        article = (await db.execute(stmt)).scalar_one_or_none()
        
        if not article:
            await callback.message.edit_text("❌ Error: Article not found.")
            return

        ai = AIService()
        processed_data = await ai.process_article(article.title, article.content_raw)
        
        article.title_translated = processed_data['title']
        article.content_translated = processed_data['content']
        article.status = "review_stage_2"
        await db.commit()

        final_text = (
            f"**{article.title_translated}**\n\n"
            f"{article.content_translated}"
        )
        
        buttons = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("📢 Publish Now", callback_data=f"publish_{article.id}"),
                InlineKeyboardButton("✏️ Edit Text", callback_data=f"edit_mode_{article.id}")
            ],
            [
                InlineKeyboardButton("❌ Cancel", callback_data=f"reject_{article.id}")
            ]
        ])

        try:
            caption = final_text[:1020] + "..." if len(final_text) > 1024 else final_text
            await callback.message.edit_caption(caption=caption, reply_markup=buttons)
        except Exception as e:
            await callback.message.edit_caption(caption=f"⚠️ Error: {e}")

@Client.on_callback_query(filters.regex(r"^edit_mode_(\d+)"))
async def on_edit_mode(client: Client, callback: CallbackQuery):
    text = (
        "✏️ **EDIT MODE ACTIVATED**\n\n"
        "Please **REPLY** to this message with the new text. Keep it under 1000 characters."
    )
    await callback.answer("Waiting for reply...", show_alert=True)
    await client.send_message(
        chat_id=callback.message.chat.id,
        text=text,
        reply_to_message_id=callback.message.id
    )

@Client.on_callback_query(filters.regex(r"^publish_(\d+)"))
async def on_publish(client: Client, callback: CallbackQuery):
    article_id = int(callback.data.split("_")[-1])
    
    target_id = await get_target_channel_id()
    if not target_id:
        await callback.answer("❌ No Target Channel Set!", show_alert=True)
        return

    await callback.answer("🚀 Publishing...", show_alert=False)

    async with AsyncSessionLocal() as db:
        stmt = select(Article).where(Article.id == article_id)
        article = (await db.execute(stmt)).scalar_one_or_none()

        if not article: return

        public_text = (
            f"**{article.title_translated}**\n\n"
            f"{article.content_translated}"
        )

        try:
            final_caption = public_text
            if len(final_caption) > 1024:
                final_caption = final_caption[:1021] + "..."

            if article.image_url:
                await client.send_photo(
                    chat_id=target_id, 
                    photo=article.image_url, 
                    caption=final_caption
                )
            else:
                await client.send_message(
                    chat_id=target_id, 
                    text=final_caption, 
                    disable_web_page_preview=True
                )
            
            await callback.message.edit_caption(caption=f"✅ **PUBLISHED!**")
            article.status = "published"
            await db.commit()
            
        except Exception as e:
            await callback.message.edit_caption(caption=f"❌ Publish Failed: {e}")

@Client.on_callback_query(filters.regex(r"^reject_(\d+)"))
async def on_reject(client: Client, callback: CallbackQuery):
    article_id = int(callback.data.split("_")[-1])
    async with AsyncSessionLocal() as db:
        stmt = select(Article).where(Article.id == article_id)
        article = (await db.execute(stmt)).scalar_one_or_none()
        if article:
            article.status = "rejected"
            await db.commit()
    await callback.answer("🗑️ Article rejected.")
    await callback.message.delete()

@Client.on_callback_query(filters.regex(r"^view_media_(\d+)"))
async def on_view_media(client: Client, callback: CallbackQuery):
    article_id = int(callback.data.split("_")[-1])
    await callback.answer("📸 Loading album...", show_alert=False)

    async with AsyncSessionLocal() as db:
        stmt = select(Article).where(Article.id == article_id)
        article = (await db.execute(stmt)).scalar_one_or_none()
        
        if not article: return

        media_list = article.get_media_list()
        if not media_list:
            await callback.answer("❌ No media found.", show_alert=True)
            return

        album = []
        for url in media_list[:10]: 
            if url.startswith("http"): album.append(InputMediaPhoto(url))
        
        if album:
            try:
                await client.send_media_group(
                    chat_id=callback.message.chat.id,
                    media=album,
                    reply_to_message_id=callback.message.id
                )
            except Exception as e:
                await callback.answer(f"❌ Error: {e}", show_alert=True)