from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

@dataclass
class FetchedItem:
    """
    Standard data structure for a fetched article.
    Every source adapter must return a list of these objects.
    """
    title: str
    url: str
    content: str            # Full text content
    external_id: str        # Unique ID (e.g., GUID or URL)
    image_url: Optional[str] = None
    media_list: List[str] = None
    has_video: bool = False
    publish_date: datetime = datetime.utcnow()

class BaseAdapter:
    """
    Abstract base class that all source adapters must inherit from.
    """
    def __init__(self, source_id: int, source_url: str):
        self.source_id = source_id
        self.source_url = source_url

    async def fetch(self) -> List[FetchedItem]:
        """
        Main method to fetch data.
        Must be implemented by child classes.
        """
        raise NotImplementedError("Subclasses must implement fetch()")