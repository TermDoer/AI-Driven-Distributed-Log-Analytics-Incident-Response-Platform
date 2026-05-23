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

while True:
    msg = random.choice(messages)
    logging.info(msg)
    for handler in logging.getLogger().handlers:
        handler.flush()
    time.sleep(1)
