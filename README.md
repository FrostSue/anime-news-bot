# Auto Anime News Bot

A professional, modular Telegram bot designed to automate news aggregation, translation, and publishing workflow.

This bot scrapes anime news from configured RSS sources (e.g., AnimeNewsNetwork), filters content, cleans ads, and sends articles to an **Admin Review Group**. Upon approval, it uses **AI (Llama 3.3 via Groq)** to translate and summarize the news into Turkish before publishing it to a target channel.

## 🚀 Key Features

* **Automated Fetching:** Periodically checks RSS feeds (default: every 15 mins).
* **Smart Scraping:** Extracts clean content, removing ads, captions, and junk HTML.
* **Approval Workflow:** Two-stage review system (Stage 1: Raw Preview -> Stage 2: AI Polish).
* **AI Integration:** Uses Llama 3.3-70b for high-quality, context-aware Turkish translation and summarization.
* **Database Persistence:** Uses SQLite (via SQLAlchemy) to track articles and prevent duplicates.
* **Full Admin Control:** Manage sources, admins, and configurations directly via Telegram commands.
* **Docker Ready:** Fully containerized for easy deployment.

## 🛠 Tech Stack

* **Language:** Python 3.11+
* **Framework:** Pyrogram (Telegram MTProto)
* **Database:** SQLAlchemy (Async) + SQLite
* **Scheduler:** APScheduler
* **AI Provider:** Groq API (OpenAI Compatible)
* **Scraper:** BeautifulSoup4 + Feedparser

## 📋 Prerequisites

1.  **Python 3.11** or higher.
2.  **Telegram API Credentials:** Get `API_ID` and `API_HASH` from [my.telegram.org](https://my.telegram.org).
3.  **Bot Token:** Get from [@BotFather](https://t.me/BotFather).
4.  **Groq API Key:** Get a free key from [Groq Console](https://console.groq.com).

## ⚙️ Installation

### 1. Clone the Repository
```bash
git clone https://github.com/FrostSue/anime-news-bot.git
cd anime-news-bot
````

### 2\ Setup Virtual Environment

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 3\. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4\. Configure Environment

Create a `.env` file in the root directory and fill in your credentials:

```ini
API_ID=123456
API_HASH=your_api_hash
BOT_TOKEN=your_bot_token
OWNER_ID=your_telegram_user_id
GROQ_API_KEY=gsk_your_groq_api_key
```

### 5\. Run the Bot

```bash
python main.py
```

-----

## 🐳 Docker Deployment

You can run the bot in a container without installing Python manually.

1.  **Build and Run:**
    ```bash
    docker-compose up -d --build
    ```
2.  **View Logs:**
    ```bash
    docker-compose logs -f
    ```

-----

## 🎮 Usage & Commands

Once the bot is running, go to your private chat with the bot or the admin group.

### Configuration Commands

  * `/start` - Check bot status and help menu.
  * `/set_review_chat` - Set the current group as the **Approval Center**.
  * `/set_target_channel` - Set the current channel as the **Publishing Target**. (Bot must be admin in the channel).

### Source Management

  * `/add_source <url> <name>` - Add a new RSS feed.
      * *Example:* `/add_source https://www.animenewsnetwork.com/news/rss.xml ANN`
  * `/list_sources` - List all active sources.
  * `/remove_source <id>` - Remove a source by its ID.
  * `/force_fetch` - Trigger an immediate manual fetch (bypasses the scheduler).

### Admin Management (Owner Only)

  * `/add_admin <user_id>` - Grant admin access to a user.
  * `/remove_admin <user_id>` - Revoke admin access.

-----

## 🧠 Workflow Explanation

1.  **Fetch:** The bot scrapes the configured source.
2.  **Clean:** It parses HTML, removes `Image via...` captions, ads, and incomplete sentences.
3.  **Review (Stage 1):** Sends a preview to the Review Group.
4.  **AI Process:** Admin clicks **Approve**. The bot sends the *full raw content* to Groq AI.
5.  **Review (Stage 2):** AI returns a translated, summarized Turkish version (Max 980 chars).
6.  **Publish:** Admin clicks **Publish Now**. The news is posted to the Main Channel.

## 📂 Project Structure

```text
.
├── adapters/           # Logic for parsing different websites (ANN, etc.)
├── database/           # Database models and session management
├── handlers/           # Telegram command and callback handlers
├── services/           # Business logic (AI, Fetcher, Reviewer)
├── main.py             # Entry point
├── Dockerfile          # Docker build instructions
├── docker-compose.yml  # Container orchestration
└── requirements.txt    # Python dependencies
```

## 📜 License

This project is licensed under the MIT License.
