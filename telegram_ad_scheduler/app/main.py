import sys
import argparse
import uvicorn
import asyncio
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ad_scheduler_universal_launcher")

def run_api():
    logger.info("Starting FastAPI Web Server on port 3000...")
    uvicorn.run("app.api.main:app", host="0.0.0.0", port=3000, log_level="info")

def run_bot():
    logger.info("Starting Aiogram Telegram Bot Service...")
    from app.bot.loader import main
    asyncio.run(main())

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Universal Launcher for Telegram Ad Scheduler")
    parser.add_argument("role", choices=["api", "bot"], default="api", nargs="?")
    args = parser.parse_args()
    
    if args.role == "api":
        run_api()
    elif args.role == "bot":
        run_bot()
