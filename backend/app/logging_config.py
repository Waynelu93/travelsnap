"""
Logging configuration for the application.
Sets up file-based logging with rotation and structured format.
"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from datetime import datetime


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """
    Configure logging for the application.
    
    Args:
        log_level: The logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
        Configured logger instance
    """
    # Create logs directory if it doesn't exist
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Convert log_level string to logging constant
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Create logger
    logger = logging.getLogger("budaka")  # 补打卡
    logger.setLevel(numeric_level)
    
    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Console Handler (stdout) - for general logs
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)
    
    # File Handler - all logs with rotation (10MB max, keep 5 backups)
    file_handler = RotatingFileHandler(
        log_dir / "app.log",
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    # Error File Handler - only errors and critical (5MB max, keep 3 backups)
    error_handler = RotatingFileHandler(
        log_dir / "error.log",
        maxBytes=5 * 1024 * 1024,  # 5MB
        backupCount=3,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(detailed_formatter)
    logger.addHandler(error_handler)
    
    # Daily log file - useful for debugging specific days
    today = datetime.now().strftime('%Y-%m-%d')
    daily_handler = RotatingFileHandler(
        log_dir / f"app_{today}.log",
        maxBytes=50 * 1024 * 1024,  # 50MB
        backupCount=1,
        encoding='utf-8'
    )
    daily_handler.setLevel(numeric_level)
    daily_handler.setFormatter(detailed_formatter)
    logger.addHandler(daily_handler)
    
    # Prevent propagation to root logger
    logger.propagate = False
    
    logger.info("=" * 80)
    logger.info("Logging system initialized")
    logger.info(f"Log level: {log_level.upper()}")
    logger.info(f"Log directory: {log_dir.absolute()}")
    logger.info("=" * 80)
    
    return logger


def get_logger(name: str = "budaka") -> logging.Logger:
    """
    Get a logger instance.
    
    Args:
        name: Logger name (defaults to "budaka")
    
    Returns:
        Logger instance
    """
    return logging.getLogger(name)

