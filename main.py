import asyncio
import os
import logging
from pyrogram import Client, idle
from pyrogram.types import BotCommand
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.future import select

from database.session import init_db, AsyncSessionLocal
from database.models import Source
from services.fetcher import ContentFetchService
from services.reviewer import ReviewService
import handlers.callbacks 

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

load_dotenv()

API_ID = os.getenv("API_ID")
API_HASH = os.getenv("API_HASH")
BOT_TOKEN = os.getenv("BOT_TOKEN")

async def scheduled_job(app: Client):
    logger.info("⏰ Scheduled job started: Checking for news...")
    
    async with AsyncSessionLocal() as db:
        stmt = select(Source).where(Source.is_active == True)
        result = await db.execute(stmt)
        sources = result.scalars().all()
        
        if not sources:
            logger.warning("⚠️ No active sources found.")
            return

        fetcher = ContentFetchService(db)
        for source in sources:
            try:
                await fetcher.fetch_source(source.id)
            except Exception as e:
                logger.error(f"❌ Error fetching source {source.name}: {e}")

        reviewer = ReviewService(db, app)
        await reviewer.send_articles_for_review()
        
    logger.info("✅ Scheduled job finished.")

async def main():
    logger.info("⏳ Initializing database...")
    await init_db()

    app = Client(
        "my_bot_session",
        api_id=API_ID,
        api_hash=API_HASH,
        bot_token=BOT_TOKEN,
        plugins=dict(root="handlers")
    )

    logger.info("🚀 Starting Bot...")
    await app.start()

    
    
    commands = [
        BotCommand("start", "Show status and help"),
        BotCommand("force_fetch", "Check for news immediately"),
        BotCommand("add_source", "Add new RSS source"),
        BotCommand("list_sources", "List all sources"),
        BotCommand("set_review_chat", "Set current chat for reviews"),
        BotCommand("set_target_channel", "Set current channel for posts"),
        BotCommand("add_admin", "Add new admin (Owner only)"),
        BotCommand("remove_admin", "Remove admin (Owner only)")
    ]
    await app.set_bot_commands(commands)
    logger.info("✅ Bot commands registered.")

    scheduler = AsyncIOScheduler()
    scheduler.add_job(scheduled_job, "interval", minutes=15, args=[app])
    scheduler.start()
    
    me = await app.get_me()
    logger.info(f"✅ Bot is running as @{me.username}")
    
    await idle()
    await app.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass