import random
import time
import logging

logging.basicConfig(filename='app.log', level=logging.INFO)

messages = [
    "User login successful",
    "Database timeout",
    "Memory usage high",
    "Payment failed",
]

levels = ["INFO", "ERROR", "WARNING"]

while True:
    msg = random.choice(messages)
    level = random.choice(levels)
    logging.log(getattr(logging, level), msg)
    for handler in logging.getLogger().handlers:
        handler.flush()
    time.sleep(1)
