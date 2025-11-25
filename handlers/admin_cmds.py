from pyrogram import Client, filters
from pyrogram.types import Message
from sqlalchemy.future import select
from database.session import AsyncSessionLocal
from database.models import Config, Admin
import os

OWNER_ID = int(os.getenv("OWNER_ID"))

async def is_user_admin(user_id: int):
    if user_id == OWNER_ID:
        return True
    async with AsyncSessionLocal() as db:
        stmt = select(Admin).where(Admin.user_id == user_id)
        admin = (await db.execute(stmt)).scalar_one_or_none()
        return admin is not None

@Client.on_message(filters.command(["start", "help"]))
async def start_help_command(client: Client, message: Message):
    if not await is_user_admin(message.from_user.id):
        return

    await message.reply_text(
        "👋 **News Bot Interface**\n\n"
        "**Source Management:**\n"
        "`/add_source URL NAME` - Add RSS Source\n"
        "`/list_sources` - Show all sources\n"
        "`/remove_source ID` - Remove a source\n"
        "`/force_fetch` - Force check news now\n\n"
        "**Configuration:**\n"
        "`/set_review_chat` - Set current group for approvals\n"
        "`/set_target_channel` - Set current channel for publishing\n\n"
        "**Admin Management (Owner Only):**\n"
        "`/add_admin ID` - Add new admin\n"
        "`/remove_admin ID` - Remove admin"
    )

@Client.on_message(filters.command("add_admin") & filters.user(OWNER_ID))
async def add_admin_cmd(client: Client, message: Message):
    if len(message.command) < 2:
        await message.reply_text("⚠️ Usage: `/add_admin USER_ID`")
        return
    
    try:
        new_admin_id = int(message.command[1])
    except ValueError:
        await message.reply_text("❌ User ID must be a number.")
        return

    async with AsyncSessionLocal() as db:
        stmt = select(Admin).where(Admin.user_id == new_admin_id)
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing:
            await message.reply_text("❌ User is already an admin.")
            return
        
        db.add(Admin(user_id=new_admin_id))
        await db.commit()
    
    await message.reply_text(f"✅ User `{new_admin_id}` is now an Admin.")

@Client.on_message(filters.command("remove_admin") & filters.user(OWNER_ID))
async def remove_admin_cmd(client: Client, message: Message):
    if len(message.command) < 2:
        await message.reply_text("⚠️ Usage: `/remove_admin USER_ID`")
        return
    
    try:
        target_id = int(message.command[1])
    except ValueError:
        await message.reply_text("❌ User ID must be a number.")
        return

    async with AsyncSessionLocal() as db:
        stmt = select(Admin).where(Admin.user_id == target_id)
        admin = (await db.execute(stmt)).scalar_one_or_none()
        if not admin:
            await message.reply_text("❌ Admin not found.")
            return
        
        await db.delete(admin)
        await db.commit()
    
    await message.reply_text(f"🗑️ Admin `{target_id}` removed.")

@Client.on_message(filters.command("set_review_chat"))
async def set_review_chat(client: Client, message: Message):
    if not await is_user_admin(message.from_user.id): return

    chat_id = str(message.chat.id)
    chat_title = message.chat.title or "This Chat"

    async with AsyncSessionLocal() as db:
        stmt = select(Config).where(Config.key == "review_chat_id")
        config = (await db.execute(stmt)).scalar_one_or_none()

        if config:
            config.value = chat_id
        else:
            db.add(Config(key="review_chat_id", value=chat_id))
        await db.commit()

    await message.reply_text(f"✅ **Review Group Set!**\nTitle: **{chat_title}**\nID: `{chat_id}`")

@Client.on_message(filters.command("set_target_channel"))
async def set_target_channel(client: Client, message: Message):
    if not await is_user_admin(message.from_user.id): return

    chat_id = str(message.chat.id)
    chat_title = message.chat.title or "This Channel"

    if message.chat.type.name not in ["CHANNEL", "SUPERGROUP"]:
        await message.reply_text("⚠️ Use this command inside the Target Channel.")
        return

    async with AsyncSessionLocal() as db:
        stmt = select(Config).where(Config.key == "target_channel_id")
        config = (await db.execute(stmt)).scalar_one_or_none()

        if config:
            config.value = chat_id
        else:
            db.add(Config(key="target_channel_id", value=chat_id))
        await db.commit()

    await message.reply_text(f"✅ **Target Channel Set!**\nTitle: **{chat_title}**\nID: `{chat_id}`")