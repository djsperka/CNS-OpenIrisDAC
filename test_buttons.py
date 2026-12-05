from globalstate import GlobalState
from threading import Event
from diothread import DIOThread
import time
import logging

logger = logging.getLogger("test_buttons")

if __name__ == "__main__":

    logging.basicConfig(level=logging.INFO)

    gs = GlobalState()

    dio_stop_event = Event()
    dio_thread = DIOThread(dio_stop_event, gs)
    dio_thread.start()

    logger.info("Press and release buttons, ctrl-C to exit")
    logger.info(f"new bits {gs.calibration_diobits:0x}")
    try:
        while True:
            bits = gs.calibration_diobits
            print(f"{bits & 0xFF:08b}")
            time.sleep(0.1)
    except KeyboardInterrupt:
        dio_stop_event.set()

    dio_thread.join()





    dio_stop_event.set()
    dio_thread.join()

