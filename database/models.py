from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, ForeignKey, BigInteger
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
import json

Base = declarative_base()

class Config(Base):
    __tablename__ = 'configs'
    key = Column(String, primary_key=True)
    value = Column(String)

class Admin(Base):
    __tablename__ = 'admins'
    user_id = Column(BigInteger, primary_key=True)
    username = Column(String, nullable=True)
    added_at = Column(DateTime, default=datetime.utcnow)

class Source(Base):
    __tablename__ = 'sources'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    url = Column(String, nullable=False, unique=True)
    feed_type = Column(String, default="rss")
    is_active = Column(Boolean, default=True)
    last_fetched_at = Column(DateTime, nullable=True)
    articles = relationship("Article", back_populates="source")

class Article(Base):
    __tablename__ = 'articles'
    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(Integer, ForeignKey('sources.id'))
    external_id = Column(String, unique=True, index=True)
    title = Column(String)
    content_raw = Column(Text)
    url = Column(String)
    title_translated = Column(String, nullable=True)
    content_translated = Column(Text, nullable=True)
    image_url = Column(String, nullable=True)
    media_list = Column(Text, default="[]") 
    has_video = Column(Boolean, default=False)
    status = Column(String, default="new", index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    source = relationship("Source", back_populates="articles")

    def get_media_list(self):
        if self.media_list:
            return json.loads(self.media_list)
        return []