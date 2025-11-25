from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Article, Source
from adapters.animenewsnetwork import AnimeNewsNetworkAdapter
import json

class ContentFetchService:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def fetch_source(self, source_id: int):
        """
        Fetches articles from a specific source and saves new ones to DB.
        """

        result = await self.db.execute(select(Source).where(Source.id == source_id))
        source = result.scalar_one_or_none()
        
        if not source:
            print(f"❌ Source ID {source_id} not found.")
            return

        print(f"🔄 Processing Source: {source.name} ({source.url})")

        adapter = AnimeNewsNetworkAdapter(source_id=source.id, source_url=source.url)

        fetched_items = await adapter.fetch()
        new_count = 0

        
        for item in fetched_items:
            stmt = select(Article).where(Article.external_id == item.external_id)
            existing = await self.db.execute(stmt)
            
            if existing.scalar_one_or_none():
                continue

            new_article = Article(
                source_id=source.id,
                external_id=item.external_id,
                title=item.title,
                url=item.url,
                content_raw=item.content,
                image_url=item.image_url,
                media_list=json.dumps(item.media_list) if item.media_list else "[]",
                has_video=item.has_video,
                status="new"
            )
            self.db.add(new_article)
            new_count += 1

        if new_count > 0:
            await self.db.commit()
            print(f"✅ Saved {new_count} new articles to database.")
        else:
            print("💤 No new articles found.")