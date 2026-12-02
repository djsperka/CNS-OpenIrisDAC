from globalstate import GlobalState
#from generator import FakeEyeDataGenerator, OpenIrisClientGenerator
from generator import EyeDataGenerator
from shared_resources import in_cal_lock
from open_iris_client import Point
import time
import logging
logger = logging.getLogger("DataPipeline")

class DataPipeline:
    def __init__(self, state:GlobalState, generator:EyeDataGenerator, populate_extra:bool = True):
        self.state = state
        self.generator = generator
        self.populate_extra = populate_extra
        self.last_frame = 0             # last frame number seen for frame_eye
        self.frame_eye = None           # eye whose frame numbers are used to count missed frames

    def run(self, debug=False):

        for data in self.generator.generate():    
            self.state.last_eyes_data = data
            if not self.state.frames_start_time:
                self.state.frames_start_time = time.monotonic()
            self.state.frames_in += 1
            # Count missed frames from the left eye's frame numbers, or the right eye's when only the right eye is
            # tracked (an untracked eye's frame number stays 0). If the tracked eye changes (e.g. a new config is
            # loaded), start over so the switch is not counted as missed frames.
            eye = self.state.tracked_eyes()[0]
            if eye != self.frame_eye:
                self.frame_eye = eye
                self.last_frame = 0
            frame_number = getattr(data, eye).frame_number
            if frame_number > self.last_frame+1 and self.last_frame > 0:
                self.state.frames_missed += (frame_number-(self.last_frame+1))
            self.last_frame = frame_number

            if self.state.calibrating:
                # Assign values for current calibration stuff. 
                if self.populate_extra:
                    # assign dio bits to data.extra.ints[8] 
                    data.extra.ints[8] = self.state.calibration_diobits
                    data.extra.doubles[5] = self.state.calibration_vpdx
                    data.extra.doubles[6] = self.state.calibration_vpdy
                    data.extra.doubles[7] = self.state.calibration_fixation_x
                    data.extra.doubles[8] = self.state.calibration_fixation_y

                # put the EyesData into the queue - it will get picked up by the calibration thread
                self.state.calibration_queue.put(data)
                with in_cal_lock:
                    self.state.calibration_frames_in += 1

            # record raw frame (with any calibration values stamped into extra) if recording is on
            self.state.recorder.write(data)

            # write voltage output
            # The 'calibration_eye' value is taken from the settings file (see EyeTrackerSettings usage in gui.py).
            # If mouse mode is active and 'Both' eyes are tracked, both outputs are written as the mouse output.
            if self.state.calibration_eye in ("Left", "Both"):
                # CR (P1-pupil) and DPI (P1-P4) are both computed and written to their own outputs.
                if not self.state.is_mouse_mode:
                    left_output = self.state.left_cal.transform(data.left.cr - data.left.pupil)
                    self.state.left_output.write(left_output)
                    left_dpi_output = self.state.left_dpi.transform(data.left.cr - data.left.p4)
                    self.state.left_dpi_output.write(left_dpi_output)
                else:
                    self.state.left_output.write(self.state.mouse_mode_xy)
                    self.state.left_dpi_output.write(self.state.mouse_mode_xy)

            if self.state.calibration_eye in ("Right", "Both"):            
                # CR (P1-pupil) and DPI (P1-P4) are both computed and written to their own outputs, as for the left eye.
                if not self.state.is_mouse_mode:
                    right_output = self.state.right_cal.transform(data.right.cr - data.right.pupil)
                    self.state.right_output.write(right_output)
                    right_dpi_output = self.state.right_dpi.transform(data.right.cr - data.right.p4)
                    self.state.right_dpi_output.write(right_dpi_output)
                else:
                    self.state.right_output.write(self.state.mouse_mode_xy)
                    self.state.right_dpi_output.write(self.state.mouse_mode_xy)

            pupil_output = Point(data.left.pupil_area, data.right.pupil_area)
            pupil_output = self.state.pupil_cal.transform(pupil_output)
            self.state.pupil_output.write(pupil_output)
