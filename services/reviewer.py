from pyrogram import Client
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Article, Config
import os

DEFAULT_OWNER_ID = int(os.getenv("OWNER_ID"))

class ReviewService:
    def __init__(self, db_session: AsyncSession, bot_client: Client):
        self.db = db_session
        self.bot = bot_client

    async def get_review_chat_id(self):
        try:
            stmt = select(Config).where(Config.key == "review_chat_id")
            result = await self.db.execute(stmt)
            config = result.scalar_one_or_none()
            if config:
                return int(config.value)
        except Exception:
            pass
        return DEFAULT_OWNER_ID

    async def send_articles_for_review(self):
        target_chat_id = await self.get_review_chat_id()
        stmt = select(Article).where(Article.status == "new")
        result = await self.db.execute(stmt)
        articles = result.scalars().all()

        if not articles:
            return

        for article in articles:
            try:
                await self.send_single_article(article, target_chat_id)
            except Exception as e:
                print(f"Error sending article {article.id}: {e}")

    async def send_single_article(self, article: Article, chat_id: int):
        header = (
            f"📰 **Review Required (Stage 1)**\n"
            f"**{article.title}**\n\n"
        )
        
        header_len = len(header)
        available_space = 1024 - header_len - 50 
        if available_space < 100: available_space = 100 

        content_preview = article.content_raw[:available_space]
        if len(article.content_raw) > available_space:
            content_preview += "..."

        final_caption = header + content_preview
        
        buttons_list = [
            [
                InlineKeyboardButton("✅ Approve (AI)", callback_data=f"approve_s1_{article.id}"),
                InlineKeyboardButton("❌ Reject", callback_data=f"reject_{article.id}")
            ]
        ]

        media_items = article.get_media_list()
        if media_items:
            count = len(media_items)
            buttons_list.append([
                InlineKeyboardButton(f"📸 View Extra Media ({count})", callback_data=f"view_media_{article.id}")
            ])

        markup = InlineKeyboardMarkup(buttons_list)

        try:
            if article.image_url:
                if len(final_caption) > 1024:
                    await self.bot.send_message(
                        chat_id=chat_id,
                        text=final_caption,
                        reply_markup=markup,
                        disable_web_page_preview=True
                    )
                else:
                    await self.bot.send_photo(
                        chat_id=chat_id,
                        photo=article.image_url,
                        caption=final_caption, 
                        reply_markup=markup
                    )
            else:
                await self.bot.send_message(
                    chat_id=chat_id,
                    text=final_caption,
                    reply_markup=markup,
                    disable_web_page_preview=True
                )
                
            article.status = "in_review" 
            await self.db.commit()

        except Exception as e:
            print(f"Failed to send article (ID: {article.id}): {e}")