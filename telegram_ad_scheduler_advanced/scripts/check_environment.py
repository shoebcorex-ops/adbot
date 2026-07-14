import sys
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("check_environment")

def check_python_version():
    major, minor = sys.version_info.major, sys.version_info.minor
    logger.info(f"Detected Python Version: {sys.version}")
    if major < 3 or (major == 3 and minor < 12):
        logger.error("❌ Python 3.12 or newer is required.")
        return False
    logger.info("✓ Python version is compatible.")
    return True

def check_modules():
    required_modules = ["fastapi", "aiogram", "telethon", "sqlalchemy", "celery", "redis", "passlib", "cryptography"]
    missing = []
    for m in required_modules:
        try:
            __import__(m)
        except ImportError:
            missing.append(m)
    
    if missing:
        logger.warning(f"⚠️ Missing packages in environment: {', '.join(missing)}")
        return False
    logger.info("✓ Core system dependency modules are present.")
    return True

if __name__ == "__main__":
    py_ok = check_python_version()
    mod_ok = check_modules()
    if py_ok and mod_ok:
        logger.info("✓ System environment verification successful.")
        sys.exit(0)
    else:
        logger.error("❌ Environment check failed.")
        sys.exit(1)
