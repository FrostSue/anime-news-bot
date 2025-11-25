from pyrogram import Client, filters
from pyrogram.types import Message
from sqlalchemy.future import select
from database.session import AsyncSessionLocal
from database.models import Source, Admin
from services.fetcher import ContentFetchService
from services.reviewer import ReviewService
import os

OWNER_ID = int(os.getenv("OWNER_ID"))

async def is_user_admin(user_id: int):
    if user_id == OWNER_ID: return True
    async with AsyncSessionLocal() as db:
        stmt = select(Admin).where(Admin.user_id == user_id)
        admin = (await db.execute(stmt)).scalar_one_or_none()
        return admin is not None

@Client.on_message(filters.command("add_source"))
async def add_source(client: Client, message: Message):
    if not await is_user_admin(message.from_user.id): return

    args = message.command
    if len(args) < 3:
        await message.reply_text("⚠️ Usage: `/add_source URL NAME`")
        return

    url = args[1]
    name = " ".join(args[2:])

    async with AsyncSessionLocal() as db:
        stmt = select(Source).where(Source.url == url)
        existing = (await db.execute(stmt)).scalar_one_or_none()
        
        if existing:
            await message.reply_text("❌ Source already exists.")
            return

        new_source = Source(name=name, url=url, feed_type="rss", is_active=True)
        db.add(new_source)
        await db.commit()
        await db.refresh(new_source)

    await message.reply_text(f"✅ **Source Added!**\nName: **{name}**\nID: `{new_source.id}`")

@Client.on_message(filters.command("list_sources"))
async def list_sources(client: Client, message: Message):
    if not await is_user_admin(message.from_user.id): return

    async with AsyncSessionLocal() as db:
        stmt = select(Source)
        result = await db.execute(stmt)
        sources = result.scalars().all()

    if not sources:
        await message.reply_text("📭 No sources found.")
        return

    text = "📋 **Source List:**\n\n"
    for s in sources:
        status = "🟢 Active" if s.is_active else "🔴 Inactive"
        text += f"**ID: {s.id}** | {s.name}\n🔗 {s.url}\nStatus: {status}\n\n"
    
    await message.reply_text(text)

@Client.on_message(filters.command("remove_source"))
async def remove_source(client: Client, message: Message):
    if not await is_user_admin(message.from_user.id): return

    if len(message.command) != 2:
        await message.reply_text("⚠️ Usage: `/remove_source ID`")
        return

    try:
        source_id = int(message.command[1])
    except ValueError:
        await message.reply_text("❌ ID must be a number.")
        return

    async with AsyncSessionLocal() as db:
        stmt = select(Source).where(Source.id == source_id)
        source = (await db.execute(stmt)).scalar_one_or_none()

        if not source:
            await message.reply_text("❌ Source not found.")
            return

        await db.delete(source)
        await db.commit()

    await message.reply_text(f"🗑️ Source {source_id} deleted.")

@Client.on_message(filters.command("force_fetch"))
async def force_fetch(client: Client, message: Message):
    if not await is_user_admin(message.from_user.id): return

    await message.reply_text("🔄 **Starting Manual Fetch...**")
    
    async with AsyncSessionLocal() as db:
        stmt = select(Source).where(Source.is_active == True)
        result = await db.execute(stmt)
        sources = result.scalars().all()
        
        if not sources:
            await message.reply_text("⚠️ No active sources.")
            return

        fetcher = ContentFetchService(db)
        for source in sources:
            try:
                await fetcher.fetch_source(source.id)
            except Exception as e:
                await message.reply_text(f"❌ Error ({source.name}): {e}")

        reviewer = ReviewService(db, client)
        await reviewer.send_articles_for_review()

    await message.reply_text("✅ **Fetch Complete.** Check review group.")