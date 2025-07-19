import logging
from datetime import datetime
from pathlib import Path
from typing import Union

import pytz


class Logger:
    def __init__(self, name: str, log_dir: Union[Path, str]):
        if isinstance(log_dir, str):
            log_dir_path = Path(log_dir)
        log_dir_path.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)

        # Create a custom formatter that uses IST timezone
        class ISTFormatter(logging.Formatter):
            def converter(self, timestamp):
                dt = datetime.fromtimestamp(timestamp)
                tz = pytz.timezone("Asia/Kolkata")
                return dt.astimezone(tz)

            def formatTime(self, record, datefmt=None):
                dt = self.converter(record.created)
                if datefmt:
                    return dt.strftime(datefmt)
                return dt.strftime("%Y-%m-%d %H:%M:%S %z")

        formatter = ISTFormatter("%(asctime)s | %(levelname)s | %(message)s")

        stream_handler = logging.StreamHandler()
        file_handler1 = logging.FileHandler(str(log_dir / Path(name + ".log")))
        file_handler2 = logging.FileHandler(str(log_dir / Path("all_logs.log")))
        file_handler1.setFormatter(formatter)
        file_handler2.setFormatter(formatter)

        self.logger.addHandler(file_handler1)
        self.logger.addHandler(file_handler2)
        self.logger.addHandler(stream_handler)

    def get_logger(self):
        return self.logger
