import logging
import datetime
from config import log_folder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)

now = datetime.datetime.now()
log_file = log_folder + str(now.day) + '-' + str(now.month) + '-' + str(now.year) + '_' + str(now.hour) + ':' + str(now.minute) + ':' + str(now.second) + '_SWISE.log'

file_handler = logging.FileHandler(log_file)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
logger.addHandler(file_handler)
