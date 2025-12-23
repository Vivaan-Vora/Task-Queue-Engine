import logging
import random
import time

logger = logging.getLogger(__name__)


def send_email(payload: dict) -> None:
    """Simulate sending an email."""
    logger.info("Sending email with payload: %s", payload)
    time.sleep(1)
    logger.info("Email sent successfully")


def resize_image(payload: dict) -> None:
    """Simulate image processing."""
    logger.info("Resizing image with payload: %s", payload)
    time.sleep(2)
    logger.info("Image resized successfully")


def generate_report(payload: dict) -> None:
    """Simulate a slow computation that may fail."""
    logger.info("Generating report with payload: %s", payload)
    time.sleep(3)
    if random.random() < 0.3:
        raise RuntimeError("Report generation failed due to simulated error")
    logger.info("Report generated successfully")


TASK_REGISTRY = {
    "send_email": send_email,
    "resize_image": resize_image,
    "generate_report": generate_report,
}
