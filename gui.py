from diothread import DIOThread
from threading import Thread, Event
from open_iris_client import Point
from calibrator_comm import CalibratorComm
from calibrator_analyzer import Calibrator, remove_empty_measurements
from data_pipeline import DataPipeline
from eye_tracker_settings import EyeTrackerSettings
from generator import OpenIrisClientGenerator, FakeEyeDataGenerator
import PySimpleGUI as sg
from platformdirs import PlatformDirs
from pathlib import Path
import copy
import os
import numpy as np
import argparse
import time
from dac_common import AnalogOutput, AnalogOutputPair
from globalstate import GlobalState
import logging
from shared_resources import cal_lock
from dac_common import CalibrationParameters

# Window/taskbar icon (generated from icon.svg). Tk on non-Windows platforms
# can't load .ico files, so only use it on Windows.
# _icon_file = Path(__file__).resolve().parent / 'icon.ico'
# ICON_PATH = str(_icon_file) if _icon_file.exists() and os.name == 'nt' else None
_icon = b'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'
sg.set_global_icon(icon=_icon)
logger = logging.getLogger(__name__)
MAIN_GRAPH_CANVAS_SIZE = (600, 600)
#MAIN_GRAPH_BOTTOM_LEFT = (-5.1, -5.1)
#MAIN_GRAPH_TOP_RIGHT = (5.1, 5.1)
RAW_GRAPH_CANVAS_SIZE = (400, 400)
RAW_GRAPH_BOTTOM_LEFT = (-105, -105)
RAW_GRAPH_TOP_RIGHT = (105, 105)
CAL_GRAPH_CANVAS_SIZE = (400, 400)
CAL_GRAPH_BOTTOM_LEFT = (-5.1, -5.1)
CAL_GRAPH_TOP_RIGHT = (5.1, 5.1)
MAX_VOLTS = 5.0
CR_COLOR = 'DeepSkyBlue'
DPI_COLOR = 'MediumSeaGreen'
RIGHT_CR_COLOR = 'firebrick1'       # right eye colors, so the eyes can be told apart on the main graph
RIGHT_DPI_COLOR = 'DarkOrange'
RIGHT_PUPIL_COLOR = 'MediumOrchid'

# Calibration tab signal columns: key suffix -> (CalibrationMeasurement attribute, label)
CAL_SIGNALS = {'cr': ('crsig', 'CR'), 'dpi': ('dpisig', 'DPI')}
PUPIL_COLOR = 'goldenrod1'


class GUIField:
    def __init__(self, title:str, key:str, size:tuple, obj:object, field:str, gain_factor:float=1, increment:float=1, multiplicative:bool=False,
                slider_enabled:bool=False, slider_minimum:float=-100, slider_maximum:float=100, slider_resolution:float=1, 
                flip_enabled:bool=False,color:str='default'):
        self.title = title
        self.key = key
        self.size = size
        self.color = color
        self.object = obj
        self.field = field
        self.default_value = getattr(obj, field) / gain_factor
        self.setter = lambda x: setattr(obj, field, x)
        self.getter = lambda : getattr(obj, field)
        self.gain_factor = gain_factor
        self.increment = increment
        self.multiplicative = multiplicative
        self.slider_enabled = slider_enabled
        self.slider_minimum = slider_minimum
        self.slider_maximum = slider_maximum
        self.slider_resolution = slider_resolution
        self.flip_enabled = flip_enabled
        if self.flip_enabled:
            self.flip_default = self.default_value < 0
            self.default_value = abs(self.default_value)

    def get_layout(self):
        layout_left = []
        layout_right = []
        layout_left.append([sg.Text(self.title, size=10)])
        if self.flip_enabled:
            layout_left.append([sg.Checkbox('Flip', key=self.key+'_flip', default=self.flip_default, enable_events=True)])
        layout_right.append([
                        sg.Button('<', key=self.key+'_dec', enable_events=True, s=(1, self.size[1]), button_color=self.color), 
                        sg.InputText(default_text=self.default_value, s=(self.size[0], self.size[1]), key=self.key+'_input', enable_events=True),
                        sg.Button('>', key=self.key+'_inc', enable_events=True, s=(1, self.size[1]), button_color=self.color)
                    ])
        if self.slider_enabled:
            layout_right.append([sg.Slider((self.slider_minimum, self.slider_maximum), orientation='h', s=(self.size[0]+3, 15), disable_number_display=True,
                        default_value=self.default_value, resolution=self.slider_resolution, key=self.key+'_slider', enable_events=True)])
        layout = []
        layout.append([sg.Column(layout_left, element_justification='left'), sg.Column(layout_right, element_justification='right')])
        layout.append([sg.HSeparator()])
        return sg.Column(layout)
    
    def sync_state(self, window):
        state = self.getter()
        if self.flip_enabled:
            sign = state < 0
            window[self.key+'_flip'].update(value=sign)
            state = abs(state)
        
        old_input = window[self.key+'_input'].get()
        new_input = str(state/self.gain_factor)
        if old_input != new_input:
            window[self.key+'_input'].update(value=f'{state/self.gain_factor:g}')
        if self.slider_enabled:
            old_slider = window[self.key+'_slider'].widget.get()
            new_slider = state/self.gain_factor
            if old_slider != new_slider:
                window[self.key+'_slider'].update(value=state/self.gain_factor)
        
    def update(self, window, event:str, values:dict):
        if self.key in event:
            flip = (1 - values[self.key+'_flip'] * 2) if self.flip_enabled else 1
            if event == self.key+'_input':
                try:
                    self.setter(float(values[event]) * self.gain_factor * flip)
                except:
                    pass
            if event == self.key+'_inc':
                if self.multiplicative:
                    self.setter(self.getter() * (1+self.increment))
                else:
                    self.setter(self.getter() + self.increment * self.gain_factor * flip)
            if event == self.key+'_dec':
                if self.multiplicative:
                    self.setter(self.getter() * (1-self.increment))
                else:
                    self.setter(self.getter() - self.increment * self.gain_factor * flip)
            if event == self.key+'_slider':
                self.setter(values[event] * self.gain_factor * flip)
            if event == self.key+'_flip':
                self.setter(self.getter() * -1)
            self.sync_state(window)

class GUI:
    colorlist = ['#e6194b', '#3cb44b', '#ffe119', '#4363d8', '#f58231', '#911eb4', '#46f0f0', '#f032e6', '#bcf60c', '#fabebe', '#008080', '#e6beff', '#9a6324', '#fffac8', '#800000', '#aaffc3', '#808000', '#ffd8b1', '#000075']
    def __init__(self, state:GlobalState, calibrator:Calibrator|None) -> None:
        self.state = state
        self.calibrator = calibrator

    def all_cal_fields(self) -> list[GUIField]:
        """All calibration GUIFields in the window: CR and DPI fields and pupil gain for each eye tab."""
        fields = []
        for eye in self.cr_fields_by_eye:
            fields += self.cr_fields_by_eye[eye] + self.dpi_fields_by_eye[eye] + [self.pupil_field_by_eye[eye]]
        return fields

    def update_sliders(self):
        for f in self.all_cal_fields():
            f.sync_state(self.window)

    # Analog output channel combo box keys. Each is also the name of the GlobalState attribute holding that channel's key.
    LEFT_CHANNEL_KEYS = ['left_x_channel', 'left_y_channel', 'pupil_x_channel', 'left_dpi_x_channel', 'left_dpi_y_channel']
    RIGHT_CHANNEL_KEYS = ['right_x_channel', 'right_y_channel', 'pupil_y_channel', 'right_dpi_x_channel', 'right_dpi_y_channel']

    def _output_for(self, channel:str) -> AnalogOutput:
        """The AnalogOutput for an output_dict key, or a do-nothing AnalogOutput for 'None' or a channel that isn't present."""
        return self.state.output_dict.get(channel, AnalogOutput()) if channel != 'None' else AnalogOutput()

    def update_output_channels(self):
        """Event callback for any of the analog output channel combo boxes. The state variables containing the keys are also
        updated, but are only used when the config is saved. Channels whose combo box is not in the window (the right eye
        channels when the right eye is not tracked) keep their current (loaded) value. This method will get called twice, as
        there are two events associated with changing a selection. The first will have all current values, the second call
        will see the changed value.
        """
        for key in self.LEFT_CHANNEL_KEYS + self.RIGHT_CHANNEL_KEYS:
            if key in self.window.AllKeysDict:
                setattr(self.state, key, self.window[key].get())
        out = lambda key: self._output_for(getattr(self.state, key))
        self.state.left_output = AnalogOutputPair(out('left_x_channel'), out('left_y_channel'))
        self.state.left_dpi_output = AnalogOutputPair(out('left_dpi_x_channel'), out('left_dpi_y_channel'))
        self.state.right_output = AnalogOutputPair(out('right_x_channel'), out('right_y_channel'))
        self.state.right_dpi_output = AnalogOutputPair(out('right_dpi_x_channel'), out('right_dpi_y_channel'))
        self.state.pupil_output = AnalogOutputPair(out('pupil_x_channel'), out('pupil_y_channel'))
        
    def update_graph(self):
        # clear graph
        self.graph.erase()

        # TODO - make checkbox to display degrees or volts
        showDegrees = True

        # update coord system. Only needed when vpdx, vpdy change! 
        # These are max (degrees), assuming that the DAC puts out values from -MAX_VOLTS to MAX_VOLTS.
        # Assign current values to be output, depending on whether we're showing degrees or volts.
        if showDegrees:
            graph_x_max = MAX_VOLTS / self.state.calibration_vpdx
            graph_y_max = MAX_VOLTS / self.state.calibration_vpdy
            right_x = self.state.right_output.v_out.x / self.state.calibration_vpdx
            right_y = self.state.right_output.v_out.y / self.state.calibration_vpdy
            right_dpi_x = self.state.right_dpi_output.v_out.x / self.state.calibration_vpdx
            right_dpi_y = self.state.right_dpi_output.v_out.y / self.state.calibration_vpdy
            left_x = self.state.left_output.v_out.x / self.state.calibration_vpdx
            left_y = self.state.left_output.v_out.y / self.state.calibration_vpdy
            left_dpi_x = self.state.left_dpi_output.v_out.x / self.state.calibration_vpdx
            left_dpi_y = self.state.left_dpi_output.v_out.y / self.state.calibration_vpdy
            pupil_x = self.state.pupil_output.v_out.x / self.state.calibration_vpdx
            pupil_y = self.state.pupil_output.v_out.y / self.state.calibration_vpdy
        else:
            graph_x_max = MAX_VOLTS
            graph_y_max = MAX_VOLTS
            right_x = self.state.right_output.v_out.x
            right_y = self.state.right_output.v_out.y
            right_dpi_x = self.state.right_dpi_output.v_out.x
            right_dpi_y = self.state.right_dpi_output.v_out.y
            left_x = self.state.left_output.v_out.x
            left_y = self.state.left_output.v_out.y
            left_dpi_x = self.state.left_dpi_output.v_out.x
            left_dpi_y = self.state.left_dpi_output.v_out.y
            pupil_x = self.state.pupil_output.v_out.x
            pupil_y = self.state.pupil_output.v_out.y

        self.graph.change_coordinates(graph_bottom_left=(-graph_x_max, -graph_y_max), graph_top_right=(graph_x_max, graph_y_max))

        # draw axes
        self.graph.draw_line((-graph_x_max,0), (graph_x_max,0))
        self.graph.draw_line((0,-graph_y_max), (0,graph_y_max))

        # draw x grid lines. Every 5th is darker.
        for x in range(1, int(graph_x_max)+1):
            if x%5:
                color='grey90'
            else:
                color='grey75'
                # draw label
                self.graph.draw_text(f"{int(x)}\u00b0", (x, -0.3))
                self.graph.draw_text(f"{int(-x)}\u00b0", (-x, -0.3))

            self.graph.draw_line((x, graph_y_max), (x, -graph_y_max), color=color)
            self.graph.draw_line((-x, graph_y_max), (-x, -graph_y_max), color=color)

        # draw y grid lines. Every 5th is darker.
        for y in range(1, int(graph_y_max)+1):
            if y%5:
                color='grey90'
            else:
                color='grey75'
                # draw label
                self.graph.draw_text(f"{int(y)}\u00b0", (-0.3, y))
                self.graph.draw_text(f"{int(-y)}\u00b0", (-0.3, -y))
            self.graph.draw_line((-graph_x_max, y), (graph_x_max, y), color=color)
            self.graph.draw_line((-graph_x_max, -y), (graph_x_max, -y), color=color)

        clipx = lambda x: min(max(x, -graph_x_max), graph_x_max)
        clipy = lambda y: min(max(y, -graph_y_max), graph_y_max)

        rx = clipx(right_x)
        ry = clipy(right_y)
        rdx = clipx(right_dpi_x)
        rdy = clipy(right_dpi_y)
        lx = clipx(left_x) 
        ly = clipy(left_y)
        ldx = clipx(left_dpi_x)
        ldy = clipy(left_dpi_y)
        px = clipx(pupil_x) 
        py = clipy(pupil_y)

        # Only draw points for tracked eye(s)
        if self.state.calibration_eye in ("Right", "Both"):
            if self.state.display_cr:
                self.graph.draw_point((rx, ry), size=.30, color=RIGHT_CR_COLOR)
            if self.state.display_dpi:
                self.graph.draw_point((rdx, rdy), size=.30, color=RIGHT_DPI_COLOR)
        if self.state.calibration_eye in ("Left", "Both"):
            if self.state.display_cr:
                self.graph.draw_point((lx, ly), size=.30, color=CR_COLOR)
            if self.state.display_dpi:
                self.graph.draw_point((ldx, ldy), size=.30, color=DPI_COLOR)
        #self.graph.draw_point((px, py), size=.30, color='DarkGoldenrod1')
        # pupil size is drawn as a circle centered at the origin: left pupil is pupil_output x, right pupil is pupil_output y
        if self.state.calibration_eye in ("Left", "Both"):
            self.graph.draw_circle((0,0), px, line_color=PUPIL_COLOR)
        if self.state.calibration_eye in ("Right", "Both"):
            self.graph.draw_circle((0,0), py, line_color=RIGHT_PUPIL_COLOR)
        
        # int0 = self.state.last_eyes_data.extra.ints[0] & 1
        # int1 = self.state.last_eyes_data.extra.ints[1] & 1
        # self.graph.draw_point((4.3, -4.7), size=.30, color='green' if int0 else 'red')
        # self.graph.draw_point((4.7, -4.7), size=.30, color='green' if int1 else 'red')

    def update_raw_graph(self, raw_graph, measurements, highlight=[], sig='crsig'):
        """Draw raw measurements. sig is the CalibrationMeasurement signal to draw ('crsig' or 'dpisig')."""
        raw_graph.erase()
        raw_graph.draw_line((-100,-100), (-100,100))
        raw_graph.draw_line((-100,100),(100,100))
        raw_graph.draw_line((100,100), (100,-100))
        raw_graph.draw_line((100,-100), (-100,-100))
        for i, (key,pts) in enumerate(measurements.items()):
            for p in pts:
                # draw raw point
                s = getattr(p, sig)
                if not np.any(np.isnan(s)):
                    raw_graph.draw_point((s[0], s[1]), color=self.colorlist[i % len(self.colorlist)], size=4)
        # highlight should be a list of i,j tuples [(i0,j0),(i1,j1),...]
        for (key,ij) in highlight:
            pts = measurements[key]
            s = getattr(pts[ij[1]], sig)
            if not np.any(np.isnan(s)):
                raw_graph.draw_point((s[0], s[1]), color=self.colorlist[ij[0] % len(self.colorlist)], size=8)


    def update_cal_graph(self, cal_graph, measurements, cal, sig='crsig'):
        cal_graph.erase()
        cal_graph.draw_line((-5,0), (5,0))
        cal_graph.draw_line((0,-5), (0,5))
        cal_graph.draw_line((-5,-5), (-5,5))
        cal_graph.draw_line((-5,5), (5,5))
        cal_graph.draw_line((5,5),(5,-5))
        cal_graph.draw_line((5,-5),(-5,-5))
        cal_graph.draw_text('5V', (0.3,4.7), color='black')
        cal_graph.draw_text('5V', (4.7,0.3), color='black')
        cal_graph.draw_text('-5V', (-0.4,-4.7), color='black')
        cal_graph.draw_text('-5V', (-4.6,-0.3), color='black')
        for xy in range(-5, 6):
            cal_graph.draw_line((xy,-0.1), (xy,0.1))
            cal_graph.draw_line((-0.1,xy), (0.1,xy))

        for i, (key,pts) in enumerate(measurements.items()):
            for p in pts:
                s = getattr(p, sig)
                if np.any(np.isnan(s)):
                    continue
                pp = cal.transform(Point(s[0], s[1]))
                cal_graph.draw_point((pp.x, pp.y), color=self.colorlist[i % len(self.colorlist)], size=0.2)

    # Live marker sizes (radius in graph units) for the Calibration tab plots
    LIVE_RAW_RADIUS = 3
    LIVE_CAL_RADIUS = 0.15
    RAW_GRAPH_LIMIT = 100

    def draw_live_markers(self):
        """Draw the current (live) eye signal of the shown eye on the Calibration tab plots: the raw CR (cr-pupil)
        and DPI (cr-p4) signals on the raw plots, and those signals transformed by the accepted calibration
        (<eye>_cal, <eye>_dpi: what is written to the DAC, ignoring mouse mode) on the fit plots, in volts.
        Signals with missing data are not drawn. Values off a plot are drawn at its edge.
        """
        data = self.state.last_eyes_data
        if data.error:
            return
        eye = self.cal_view_eye
        ed = getattr(data, eye)
        right = eye == 'right'
        with cal_lock:
            cr_cal = copy.copy(getattr(self.state, f'{eye}_cal'))
            dpi_cal = copy.copy(getattr(self.state, f'{eye}_dpi'))
        signals = [
            (not ed.cr_error, lambda: ed.cr - ed.pupil, cr_cal, self.raw_graph, self.cal_graph,
             RIGHT_CR_COLOR if right else CR_COLOR),
            (not (ed.cr_error or ed.p4_error), lambda: ed.cr - ed.p4, dpi_cal, self.raw_dpi_graph, self.cal_dpi_graph,
             RIGHT_DPI_COLOR if right else DPI_COLOR),
        ]
        for ok, rawfn, cal, raw_graph, cal_graph, color in signals:
            if not ok:
                continue
            raw = rawfn()
            v = cal.transform(raw).clip(-MAX_VOLTS, MAX_VOLTS)
            raw = Point(raw.x, raw.y).clip(-self.RAW_GRAPH_LIMIT, self.RAW_GRAPH_LIMIT)
            raw_graph.draw_circle((raw.x, raw.y), self.LIVE_RAW_RADIUS, fill_color=color, line_color='black', line_width=2)
            cal_graph.draw_circle((v.x, v.y), self.LIVE_CAL_RADIUS, fill_color=color, line_color='black', line_width=2)

    def update_calibration_graphs(self):
        """Called on timer to update calibration graphs: the calibration measurements and fits, plus a live marker
        for the current eye signal (see draw_live_markers).
        """

        if self.calibrator is not None:
            eye = self.cal_view_eye
            m = self.calibrator.get_measurements(eye).copy()     # make copy in case something is added during write
            b, tempCal = self.calibrator.get_cal(eye)
            bd, tempDpiCal = self.calibrator.get_dpi_cal(eye)
            self.update_raw_graph(self.raw_graph, m, sig='crsig')
            self.update_cal_graph(self.cal_graph, m, tempCal, sig='crsig')
            self.update_raw_graph(self.raw_dpi_graph, m, sig='dpisig')
            self.update_cal_graph(self.cal_dpi_graph, m, tempDpiCal, sig='dpisig')
            self.draw_live_markers()
            # self.all_frames_in_text.update(self.state.frames_in)
            # self.calibration_frames_in_text.update(self.state.calibration_frames_in)
            # self.calibration_frames_out_text.update(self.state.calibration_frames_out)
            # self.calibration_frames_diff_text.update(self.state.calibration_frames_in - self.state.calibration_frames_out)

    # Layout constants shared by the tab-building methods.
    FIELD_SIZE = (10,1)
    HEADER_FONT = ('Helvetica', 14, 'bold')
    BIAS_MIN = -100
    BIAS_MAX = 100
    BIAS_RES = .2
    GAIN_MIN = 0
    GAIN_MAX = 10
    GAIN_RES = .1

    def make_cal_fields(self, cal:CalibrationParameters, key_prefix:str, color:str) -> list[GUIField]:
        """Make the bias/gain/rotation GUIFields bound to cal. Keys are '<key_prefix>_x_bias', etc.
        Returns [x_bias, y_bias, x_gain, y_gain, rotation].
        """
        bias_kw = dict(increment=.5, multiplicative=False, color=color, slider_enabled=True,
                       slider_minimum=self.BIAS_MIN, slider_maximum=self.BIAS_MAX, slider_resolution=self.BIAS_RES)
        gain_kw = dict(increment=0.05, multiplicative=True, flip_enabled=True, color=color, slider_enabled=True,
                       slider_minimum=self.GAIN_MIN, slider_maximum=self.GAIN_MAX, slider_resolution=self.GAIN_RES)
        return [
            GUIField('X Bias', f'{key_prefix}_x_bias', self.FIELD_SIZE, cal, 'x_bias', gain_factor=self.bias_factor, **bias_kw),
            GUIField('Y Bias', f'{key_prefix}_y_bias', self.FIELD_SIZE, cal, 'y_bias', gain_factor=self.bias_factor, **bias_kw),
            GUIField('X Gain', f'{key_prefix}_x_gain', self.FIELD_SIZE, cal, 'x_gain', gain_factor=self.gain_factor, **gain_kw),
            GUIField('Y Gain', f'{key_prefix}_y_gain', self.FIELD_SIZE, cal, 'y_gain', gain_factor=self.gain_factor, **gain_kw),
            GUIField('Rotation', f'{key_prefix}_rotation', self.FIELD_SIZE, cal, 'rotation', gain_factor=1,
                     increment=1, multiplicative=False, color=color,
                     slider_enabled=True, slider_minimum=-180, slider_maximum=180, slider_resolution=1),
        ]

    def make_main_graph_column(self) -> sg.Column:
        """Make the column with the main (calibrated, degrees) graph, display checkboxes, mouse mode and recording controls.
        These widgets exist only once in the window, so this is only used on the left eye tab.
        """
        # which signals are drawn on the main graph. Both are always output.
        display_layout = [
            sg.Text('Display: '),
            sg.Checkbox('CR (P1-Pupil)', key='display_cr', default=self.state.display_cr, enable_events=True),
            sg.Checkbox('DPI (P1-P4)', key='display_dpi', default=self.state.display_dpi, enable_events=True)
            ]

        # max degrees in x and y. Degrees are used for coordinates/plotting in the main graph. The canvas size is in pixels.
        graph_x_max = MAX_VOLTS / self.state.calibration_vpdx
        graph_y_max = MAX_VOLTS / self.state.calibration_vpdy

        self.graph = sg.Graph(canvas_size=MAIN_GRAPH_CANVAS_SIZE, graph_bottom_left=(-graph_x_max, -graph_y_max), graph_top_right=(graph_x_max, graph_y_max), background_color='white', key='graph')
        self.cbmouse = sg.Checkbox("Mouse Mode", key='check-mouse-mode', enable_events=True, default=self.state.is_mouse_mode)

        # this transform is used for converting raw mouse coordinates, which are in canvas pixel coordinates, into
        # volts for output. This means we do not use graph_x_max,graph_y_max for the gain, but rather MAX_VOLTS.
        x_bias = -MAIN_GRAPH_CANVAS_SIZE[0]/2
        y_bias = -MAIN_GRAPH_CANVAS_SIZE[1]/2
        x_gain =  (2 * MAX_VOLTS)/MAIN_GRAPH_CANVAS_SIZE[0]
        y_gain = -(2 * MAX_VOLTS)/MAIN_GRAPH_CANVAS_SIZE[1]
        self.mouse_to_volts = CalibrationParameters(x_bias=x_bias, y_bias=y_bias, x_gain=x_gain, y_gain=y_gain, rotation=0)

        return sg.Column([
            [sg.Text('', key='error', size=(20,1), text_color='red')],
            [self.graph],
            display_layout,
            [self.cbmouse],
            [sg.Frame('Recording', [
                [sg.Text('Prefix: '), sg.Input(self.state.recording_prefix, key='rec-prefix', size=(15,1), enable_events=True),
                 sg.Button('Start Recording', key='rec-toggle', enable_events=True, size=(15,1))],
                [sg.Text('Not recording', key='rec-status', size=(50,1))]
                ])]
            ])

    def make_eye_tab(self, eye:str) -> sg.Tab:
        """Make the calibration-tuning tab for one eye. eye is 'left' or 'right'.
        CR fields are bound to state.<eye>_cal, DPI fields to state.<eye>_dpi. Element keys are prefixed with the eye
        ('left_x_bias', 'right_dpi_x_bias', 'left_zero', ...).
        The PUPIL gain is bound to state.pupil_cal: x_gain for the left pupil, y_gain for the right pupil.
        The main graph column is not per-eye, so it only appears on the left eye tab.
        """
        assert eye in ('left', 'right'), f"eye must be 'left' or 'right', not {eye!r}"
        is_left = eye == 'left'

        # CR (P1-P0) calibration fields, bound to <eye>_cal
        # Colors match this eye's points on the main graph.
        cr_color, dpi_color = (CR_COLOR, DPI_COLOR) if is_left else (RIGHT_CR_COLOR, RIGHT_DPI_COLOR)
        cr_fields = self.make_cal_fields(getattr(self.state, f'{eye}_cal'), eye, cr_color)
        # DPI (P1-P4) calibration fields, bound to <eye>_dpi
        dpi_fields = self.make_cal_fields(getattr(self.state, f'{eye}_dpi'), f'{eye}_dpi', dpi_color)
        self.cr_fields_by_eye[eye] = cr_fields
        self.dpi_fields_by_eye[eye] = dpi_fields

        cr_col_layout = [[sg.Frame('CR',
            [[f.get_layout()] for f in cr_fields] +
            [[sg.Button(' Zero ', key=f'{eye}_zero', enable_events=True, button_color=cr_color)]], font=self.HEADER_FONT)]]

        if is_left:
            # window_loop and update_sliders refer to the left eye fields by these names.
            self.lbx, self.lby, self.lgx, self.lgy, self.lr = cr_fields
            self.dbx, self.dby, self.dgx, self.dgy, self.dr = dpi_fields
            self.cr_fields = cr_fields
            self.dpi_fields = dpi_fields

        # pupil gain. Both pupils share state.pupil_cal: the left pupil area is its x, the right pupil area its y.
        pupil_field = GUIField(
            f'{eye[0].upper()}Pupil Gain', f'{eye}_pupil_gain', self.FIELD_SIZE,
            self.state.pupil_cal, 'x_gain' if is_left else 'y_gain', gain_factor=self.pupil_gain_factor,
            increment=0.05, multiplicative=True, flip_enabled=False,
            slider_enabled=True, slider_minimum=self.GAIN_MIN, slider_maximum=self.GAIN_MAX, slider_resolution=self.GAIN_RES,
            color=PUPIL_COLOR if is_left else RIGHT_PUPIL_COLOR
            )
        self.pupil_field_by_eye[eye] = pupil_field
        if is_left:
            self.plg = pupil_field
        cr_col_layout += [[sg.Frame('PUPIL', [[pupil_field.get_layout()]], font=self.HEADER_FONT)]]

        cr_col = sg.Column(cr_col_layout, expand_y=True)

        dpi_col = sg.Column(
            [[sg.Frame('DPI',
                [[f.get_layout()] for f in dpi_fields] +
                [[sg.Button(' Zero ', key=f'{eye}_dpi_zero', enable_events=True, button_color=dpi_color)]], font=self.HEADER_FONT)]],
            expand_y=True)

        row = [cr_col, dpi_col]
        if is_left:
            row.append(self.make_main_graph_column())

        return sg.Tab(f'{eye.capitalize()} Eye', [row])

    def _channel_combo(self, label:str, key:str) -> list:
        """One settings row: label and a combo box for choosing the output channel stored in state.<key>."""
        current = getattr(self.state, key)
        return [sg.Text(label, size=(6,1)),
                sg.Combo(self.output_list, default_value=current if current in self.output_list else 'None', key=key, enable_events=True)]

    def make_settings_tab(self) -> sg.Tab:
        """Make the settings tab: data folder and analog output channel assignments.
        The right eye channels are shown only when the right eye is tracked.
        """
        self.output_list = list(self.state.output_dict.keys())
        self.output_list.insert(0, 'None')
        labels = ['CR X: ', 'CR Y: ', 'Pupil: ', 'DPI X: ', 'DPI Y: ']
        channel_frames = [sg.Frame('Left eye', [self._channel_combo(l, k) for l, k in zip(labels, self.LEFT_CHANNEL_KEYS)])]
        if self.state.calibration_eye in ('Right', 'Both'):
            channel_frames.append(sg.Frame('Right eye', [self._channel_combo(l, k) for l, k in zip(labels, self.RIGHT_CHANNEL_KEYS)]))
        settings_layout = [
            [sg.Text('Data folder: '), sg.Input(self.state.recording_folder, key='rec-folder', size=(50,1), enable_events=True),
             sg.FolderBrowse(initial_folder=self.state.recording_folder)],
            [sg.Text('Channels: ')],
            channel_frames
        ]
        return sg.Tab('Settings', settings_layout)

    def _cal_column(self, s:str) -> sg.Column:
        """One Calibration tab column for signal s ('cr' or 'dpi', see CAL_SIGNALS): header, raw and fit graphs, and
        that signal's buttons. Sets self.raw_graph/self.cal_graph (CR) or self.raw_dpi_graph/self.cal_dpi_graph (DPI).
        """
        sig, label = CAL_SIGNALS[s]
        raw_graph = sg.Graph(canvas_size=RAW_GRAPH_CANVAS_SIZE, graph_bottom_left=RAW_GRAPH_BOTTOM_LEFT, graph_top_right=RAW_GRAPH_TOP_RIGHT, background_color='white', key=f'cal-raw-{s}')
        cal_graph = sg.Graph(canvas_size=CAL_GRAPH_CANVAS_SIZE, graph_bottom_left=CAL_GRAPH_BOTTOM_LEFT, graph_top_right=CAL_GRAPH_TOP_RIGHT, background_color='white', key=f'cal-fit-{s}')
        if s == 'cr':
            self.raw_graph, self.cal_graph = raw_graph, cal_graph
        else:
            self.raw_dpi_graph, self.cal_dpi_graph = raw_graph, cal_graph
        buttons = [sg.Button('Try to fit', key=f'do-cal-fit-{s}', enable_events=True),
                   sg.Button('Edit points', key=f'cal-edit-points-{s}', enable_events=True),
                   sg.Button('Accept fit', key=f'cal-accept-{s}', enable_events=True),
                   sg.Button('Clear', key=f'cal-clear-{s}', enable_events=True)]
        return sg.Column([[sg.Text(label, font=self.HEADER_FONT)], [raw_graph], [cal_graph], buttons], element_justification='center')

    def make_calibration_tab(self) -> sg.Tab:
        """Make the tab with the calibration plots (raw and fit) and buttons, in one column each for CR and DPI.
        The plots show one eye's measurements and fits (self.cal_view_eye). When both eyes are tracked, radio
        buttons choose which eye is shown. Each column's buttons act only on that column's signal: Try to fit,
        Accept fit and Clear act on every tracked eye, Edit points on the eye shown.
        """
        tracked = self.state.tracked_eyes()
        self.cal_view_eye = tracked[0]
        if len(tracked) > 1:
            eye_row = [sg.Text('Show eye: ')] + [sg.Radio(eye.capitalize(), 'cal-eye', key=f'cal-eye-{eye}', default=(eye == self.cal_view_eye),
                                                          enable_events=True) for eye in tracked]
        else:
            eye_row = [sg.Text(f'Eye: {self.cal_view_eye.capitalize()}')]
        return sg.Tab('Calibration', [eye_row, [self._cal_column('cr'), self._cal_column('dpi')]])

    def make_window(self):

        menu_def = [['File', ['Save Config', 'Load Config', 'Exit']]]

        # set theme toSystemDefault
        sg.theme('SystemDefault')

        # DJS - changing gain, bias factor to 1
        self.bias_factor = 1
        self.gain_factor = 1
        self.pupil_bias_factor = 1
        self.pupil_gain_factor = 1e-5

        # GUIFields for each eye tab, keyed by 'left'/'right'. Filled in by make_eye_tab.
        self.cr_fields_by_eye = {}
        self.dpi_fields_by_eye = {}
        self.pupil_field_by_eye = {}

        # The left eye tab is always present because it also holds the main graph, pupil and recording controls.
        # The right eye tab is added only when the right eye is tracked.
        eye_tabs = [self.make_eye_tab('left')]
        if self.state.calibration_eye in ('Right', 'Both'):
            eye_tabs.append(self.make_eye_tab('right'))
        ct = self.make_calibration_tab()
        st = self.make_settings_tab()
        tabs = sg.TabGroup([eye_tabs + [ct,st]], key='tabs', expand_y=True)

        self.layout = [
            [sg.Menu(menu_def)],
            [tabs],
            [sg.StatusBar('Status', key='statusbar', size=(100,1))]
        ]

        window = sg.Window('OpenIrisClient', self.layout, finalize=True, icon=_icon)
        return window

    def window_loop(self, verbose=False, subject=None):

        # Allow user to select a configuration
        # TODO: Remember configuration used last time this program ran.
        if not subject:
            subject = GlobalState.select_subject()
            logger.info(f"Selected subject {str(subject)}")
        if not subject:
            self.state.is_running = False
        else:
            self.state.load_config(subject=subject)

        # Make window here. This ensures that the loaded config is the one in the window
        self.window = self.make_window()
        first = True

        while self.state.is_running:
            event, values = self.window.read(timeout=20) # 20ms = 50Hz
            # if event != '__TIMEOUT__':
            #     print(event, values)
            if first:
                self.graph.bind('<Motion>', '-mouse-motion')
                self.update_output_channels()
                self.update_sliders()
                first = False
                # start recording requested on command line, now that config is loaded
                if self.state.pending_record_prefix:
                    prefix = self.state.pending_record_prefix
                    self.state.pending_record_prefix = None
                    self.start_recording(prefix)
            if verbose and event != sg.TIMEOUT_EVENT:
                logger.info(event, values)

                        # update status bar
            if event == sg.TIMEOUT_EVENT:
                self.window['statusbar'].update(f"{'Calibrating' if self.state.calibrating else 'Running'} : {self.state.subject} : frames in {self.state.frames_in} : rate {self.state.frames_in/(time.monotonic() - self.state.frames_start_time):>3.1f} fps : missed {self.state.frames_missed}")

            # handle exit
            if event == sg.WIN_CLOSED or event == 'Close' or event == 'Exit':
                self.state.stop_recording()
                self.maybe_save_config()
                self.state.is_running = False
                break

            # Recording controls
            if event == 'rec-prefix':
                self.state.recording_prefix = values['rec-prefix'].strip()
            if event == 'rec-folder':
                self.state.recording_folder = values['rec-folder']
            if event == 'rec-toggle':
                if self.state.recorder.recording:
                    self.state.stop_recording()
                else:
                    self.start_recording(values['rec-prefix'].strip())

            # Save config
            if event == 'Save Config':
                self.state.save_config()
            
            # Update which signals are displayed on the main graph
            if event in ['display_cr', 'display_dpi']:
                self.state.display_cr = values['display_cr']
                self.state.display_dpi = values['display_dpi']

            # Update states
            for f in self.all_cal_fields():
                f.update(self.window, event, values)

            # checkbox? 
            if event == "check-mouse-mode":
                logger.info(f"check-mouse-mode {self.cbmouse.get()}")
                self.state.is_mouse_mode = self.cbmouse.get()
                if self.state.is_mouse_mode:
                    self.graph.update(background_color = 'yellow')

                else:
                    self.graph.update(background_color = 'white')

            # mouse mode. The mouse event xy value is in graph pixels. The transform is for converting it to 
            # degrees. 
            if event == 'graph-mouse-motion':
                if self.state.is_mouse_mode:
                    e = self.graph.user_bind_event
                    self.state.mouse_mode_xy = self.mouse_to_volts.transform(Point(e.x, e.y))
                    # logger.info(f"graph-mouse-motion {e.x},{e.y} -> {self.state.mouse_mode_xy.x}, {self.state.mouse_mode_xy.y}")

                # print(e)

            # Update output channels
            if event in self.LEFT_CHANNEL_KEYS + self.RIGHT_CHANNEL_KEYS:
                self.update_output_channels()

            # Zero CR (P1-pupil) or DPI (P1-P4) for whichever eye tab's Zero button was pressed
            for eye in self.cr_fields_by_eye:
                if event == f'{eye}_zero':
                    self.zero_bias(eye, dpi=False)
                elif event == f'{eye}_dpi_zero':
                    self.zero_bias(eye, dpi=True)

            # Switch left and right
            if event == 'switch':
                pass

            # Load config
            if event == 'Load Config' and self.state.recorder.recording:
                sg.popup_error('Stop recording before loading a new config.', title='Recording in progress')
            elif event == 'Load Config':

                subject = GlobalState.select_subject()
                logger.info(f"Got subject {subject}")
                if subject:
                    self.maybe_save_config()
                    self.state.load_config(subject=subject)
                    self.window.close()
                    self.window = self.make_window()
                    first = True

            if self.calibrator is not None:
                # choose which eye's measurements/fits the calibration graphs show
                if event in ('cal-eye-left', 'cal-eye-right'):
                    self.cal_view_eye = event.removeprefix('cal-eye-')
                    self.update_calibration_graphs()

                # each signal column (CR, DPI) has its own buttons, acting on that signal only
                for s, (sig, label) in CAL_SIGNALS.items():
                    if event == f'do-cal-fit-{s}':
                        self.calibrator.dofit((sig,))

                    elif event == f'cal-edit-points-{s}':
                        eye = self.cal_view_eye
                        b, m = self.edit_points(self.calibrator.get_measurements(eye), sig, f'Edit {eye} {label} points')
                        if b:
                            self.calibrator.set_measurements(eye, m)

                    elif event == f'cal-clear-{s}':
                        self.calibrator.clear_signal(sig)
                        self.update_calibration_graphs()

                    elif event == f'cal-accept-{s}':
                        # accept each tracked eye's valid fit for this signal: CR -> <eye>_cal, DPI -> <eye>_dpi
                        accepted = False
                        for eye in self.state.tracked_eyes():
                            if sig == 'crsig':
                                b, cal = self.calibrator.get_cal(eye)
                                target = getattr(self.state, f'{eye}_cal')
                            else:
                                b, cal = self.calibrator.get_dpi_cal(eye)
                                target = getattr(self.state, f'{eye}_dpi')
                            if b:
                                with cal_lock:
                                    target.x_bias = cal.x_bias
                                    target.y_bias = cal.y_bias
                                    target.x_gain = cal.x_gain
                                    target.y_gain = cal.y_gain
                                    target.rotation = cal.rotation
                                logger.info(f"Accepted {eye} {label} fit: {cal}")
                                accepted = True
                        if accepted:
                            self.update_sliders()   # updates calibration values in gui. Output
                        else:
                            logger.error(f"Calibrator does not have a valid {label} calibration.")

                # update calibration graphs
                if event == 'calibration-graphs':
                    self.update_calibration_graphs()

            # update graph and errors on timeout (refresh)
            if event == sg.TIMEOUT_EVENT:
                self.update_recording_status()
                self.update_graph()
                self.update_calibration_graphs()    # TEMP HACK

                # Get eye data error, if any
                tracked = self.state.tracked_eyes()
                error = self.state.last_eyes_data.get_error(left='left' in tracked, right='right' in tracked,
                                                            left_p4=self.state.display_dpi, right_p4=self.state.display_dpi)
                if error:
                    self.window['error'].update(value = error, text_color='red')
                else:
                    self.window['error'].update(value = 'Tracking', text_color='lawn green')

    def zero_bias(self, eye:str, dpi:bool):
        """Set the x/y bias of an eye's CR calibration (P1-pupil) or DPI calibration (P1-P4) so that
        the most recent eye position maps to zero, then update that eye's bias fields in the window.
        """
        eye_data = getattr(self.state.last_eyes_data, eye)
        raw = eye_data.cr - (eye_data.p4 if dpi else eye_data.pupil)
        cal = getattr(self.state, f'{eye}_dpi' if dpi else f'{eye}_cal')
        cal.x_bias = -raw.x
        cal.y_bias = -raw.y
        logger.info(f"Zero {eye} {'DPI' if dpi else 'CR'}: bias {cal.x_bias}, {cal.y_bias}")
        fields = (self.dpi_fields_by_eye if dpi else self.cr_fields_by_eye)[eye]
        fields[0].sync_state(self.window)   # x bias
        fields[1].sync_state(self.window)   # y bias

    def start_recording(self, prefix:str):
        """Start a recording, reporting any failure to the user."""
        try:
            self.state.start_recording(prefix)
        except Exception as e:
            logger.error(f"Cannot start recording: {e}")
            sg.popup_error(f"Cannot start recording:\n{e}", title='Recording error')
        self.update_recording_status()

    def update_recording_status(self):
        """Refresh recording button/status; recording may be started/stopped by calibrator or command line."""
        rec = self.state.recorder
        if rec.recording:
            self.window['rec-toggle'].update(text='Stop Recording', button_color=('white', 'red'))
            self.window['rec-status'].update(f"Recording {rec.current_path.name} : {rec.frames_written} frames")
        else:
            self.window['rec-toggle'].update(text='Start Recording', button_color=sg.theme_button_color())
            last = f" (last: {rec.current_path.name}, {rec.frames_written} frames)" if rec.current_path else ''
            self.window['rec-status'].update(f"Not recording{last}")

    def maybe_save_config(self) -> bool:
        """If config settings changed since last load/save, ask user whether to save them.
        Returns True if the config was saved."""
        if not self.state.config_changed():
            return False
        answer = sg.popup_yes_no(f"Configuration for subject '{self.state.subject}' has changed.\nSave changes?",
                                 title='Save config?')
        if answer == 'Yes':
            self.state.save_config()
            return True
        logger.info("Config changes discarded.")
        return False

    def edit_points(self, measurements, sig:str='crsig', title:str='Edit points'):
        """Dialog for deleting measurements of one signal ('crsig' or 'dpisig'). Works on a copy; returns (ok, measurements).
        Deleting a point removes only that signal from the measurement (see CalibrationMeasurement.discard); a measurement
        with neither signal left is dropped.
        """

        # work with a copy
        tmpmeas = copy.deepcopy(measurements)

        # dialog stuff
        graph = sg.Graph(
                    canvas_size=RAW_GRAPH_CANVAS_SIZE, graph_bottom_left=RAW_GRAPH_BOTTOM_LEFT, graph_top_right=RAW_GRAPH_TOP_RIGHT,   # Define the graph area
                    change_submits=True,    # mouse click events
                    background_color='white',
                    key="edit-graph",
                    pad=0)
        delButton = sg.Button('Delete Selected', key='delete-selected', enable_events=True)
        clearButton = sg.Button('Clear Selection', key='clear-selected', enable_events=True)
        cancelButton = sg.Button('Cancel', key='cancel-edit', enable_events=True)
        okButton = sg.Button('OK', key='ok-edit', enable_events=True)
        buttons=[delButton, clearButton, cancelButton, okButton]

        # find point in meas closest to given x,y        
        def closest_point(xms,yms,meas):
            keyclose=(-1,-1)
            iclose=-1
            jclose=-1
            dsqmin=999999999
            for i, (key,pts) in enumerate(meas.items()):
                for j,p in enumerate(pts):
                    v = getattr(p, sig)
                    if np.any(np.isnan(v)):
                        continue
                    dsq = (xms-v[0])**2+(yms-v[1])**2
                    if dsq < dsqmin:
                        keyclose=key
                        iclose=i
                        jclose=j
                        dsqmin=dsq
            return keyclose, (iclose, jclose)

        # delete points in del_list.
        # del list has tuples (key, (i, j)). The key finds the list in meas, j is the index in that list.
        # Only this signal is removed from each selected measurement; then measurements with no signal left are dropped.
        def delete_points(meas, del_list):
            for (key,ij) in del_list:
                if key in meas:
                    meas[key][ij[1]].discard(sig)
            return remove_empty_measurements(meas)

        def count_meas(meas):
            n=0
            for key,pts in meas.items():
                n+=len(pts)
            return n

        layout = [[graph],buttons]
        window = sg.Window(title, layout, finalize=True, margins=(0,0), icon=_icon)
        self.update_raw_graph(graph, tmpmeas, sig=sig)
        bDirty = True
        selected_list=[]
        bOK = False
        while True:
            event, values = window.read(timeout=20)
            if event == sg.WIN_CLOSED:
                break
            #print(event, values) if event != sg.TIMEOUT_EVENT else None # our normal debug print, but for this demo, don't spam output with timeouts

            if event == "edit-graph":  # if there's a "Graph" event, then it's a mouse movement. Move the square
                xmouse, ymouse = values["edit-graph"]        # get mouse position
                # find closest point and highlight it
                k,ij = closest_point(xmouse, ymouse, tmpmeas )
                #logger.info(f"clicked at {xmouse}, {ymouse}, selected {k},{ij}")
                if ij[1] >= 0:      # -1 when there are no usable points for this signal
                    selected_list.append((k,ij))
                    bDirty = True
            elif event == "clear-selected":
                selected_list.clear()
                bDirty = True
            elif event == "delete-selected":
                delete_points(tmpmeas , selected_list)
                selected_list.clear()
                bDirty = True
            elif event == "cancel-edit":
                bOK = False
                break
            elif event == "ok-edit":
                bOK = True
                break
            if event == sg.TIMEOUT_EVENT:
                if bDirty:
                    self.update_raw_graph(graph, tmpmeas , selected_list, sig=sig)
                    bDirty = False

                # enable/disable
                if len(selected_list)>0:
                    pass
                    #enable DELETE button

        window.close()
        return bOK, tmpmeas 


    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_value, traceback):
        if self.window:
            self.window.close()
        
        self.state.is_running = False

        if exc_type:
            print(exc_type, exc_value, traceback)
            return False
        return True

    def run(self, verbose=False):
        with self as gui:
            gui.window_loop(verbose)




if __name__ == "__main__":
    from threading import Thread

    logging.basicConfig(level=logging.INFO)

    parser = argparse.ArgumentParser()
    parser.add_argument("--fake", help="Use fake data generator instead of OpenIrisClient", action='store_true')
    parser.add_argument("--fake-speed", help="Fake data: gaze speed along Lissajous path, deg/s", type=float, default=2.0)
    parser.add_argument("--fake-cr-noise", help="Fake data: CR noise amplitude, deg", type=float, default=0.05)
    parser.add_argument("--fake-dpi-noise", help="Fake data: DPI noise amplitude, deg", type=float, default=0.05)
    parser.add_argument("--address", help="Address of OpenIrisServer", default='localhost')
    parser.add_argument("--port", help="Port of OpenIrisServer", default=9003, type=int)
    parser.add_argument("--cal-port", help="Port of calibrator server", default=9292, type=int)
    parser.add_argument("--fps", help="Capture rate, in frames per second, of eye tracker.", type=int, default=0)
    parser.add_argument("--eye", help="Eye(s) tracked: Left, Right or Both (case-insensitive). Overrides tracker settings and the config file. If single camera, configure it correctly. If dual, then this must be specified.",
                        type=str.capitalize, choices=['Left', 'Right', 'Both'], default='')
    parser.add_argument("--tracker-folder", help="Folder with the EyeTrackerSettings.xml file", type=str, default='')
    parser.add_argument("--subject", help="Current subject (part of path to config file)", type=str, default=None)
    parser.add_argument("--record", help="Start recording binary data at startup, using this filename prefix", type=str, default=None, metavar='PREFIX')
    args = parser.parse_args()

    if not args.fake:
        kwargs = {'server_address': args.address, 'port': args.port}
    else:
        logger.warning('Using fake data generator')
        kwargs = {}

    gs = GlobalState()

    # get fps and eye if not on command line. With --fake there is no tracker, so use defaults.
    if args.fake:
        (capture_fps, calibration_eye) = (500, 'Left')
    elif not (args.fps and args.eye):
        ets = EyeTrackerSettings(tracker_folder=args.tracker_folder)
        (capture_fps, calibration_eye) = ets.get_frame_rate()
    if not args.fps:
        gs.capture_fps = capture_fps
    else:
        gs.capture_fps = args.fps
    if not args.eye:
        gs.calibration_eye = calibration_eye
    else:
        gs.calibration_eye = args.eye
    # The eye from --eye, or from the tracker settings, takes precedence over the eye in the subject's config file.
    # With --fake and no --eye there is no tracker, so the config file's eye is used.
    if args.eye or not args.fake:
        gs.calibration_eye_override = gs.calibration_eye
    logger.info(f"Using {gs.calibration_eye} eye for calibration.")
    logger.info(f"Using capture frame rate of {gs.capture_fps}fps for calibration measurements")

    # create a generator for the pipeline
    if args.fake:
        generator = FakeEyeDataGenerator(gs, speed_deg_per_sec=args.fake_speed,
                                         cr_noise_deg=args.fake_cr_noise, dpi_noise_deg=args.fake_dpi_noise)
    else:  
        generator = OpenIrisClientGenerator(gs, args.address, args.port)


    # set state to running
    gs.is_running = True
    gs.pending_record_prefix = args.record

    # start calibrator server if specified
    calibrator_comm_thread = None
    calibrator_ana_thread = None
    dio_thread = None
    dio_stop_event = None
    if args.cal_port:
        calibrator_comm_thread = CalibratorComm(gs, port=args.cal_port)
        calibrator_comm_thread.start()
        calibrator_ana_thread = Calibrator(gs)
        calibrator_ana_thread.start()
        dio_stop_event = Event()
        dio_thread = DIOThread(dio_stop_event, gs)
        dio_thread.start()

    gui_thread = Thread(target=GUI(gs, calibrator_ana_thread).window_loop, args=(False,args.subject))
    gui_thread.start()

    # start data pipeline
    dp_thread = Thread(target=DataPipeline(gs, generator).run, args=(False,))
    dp_thread.start()

    dp_thread.join()
    gs.stop_recording()
    if args.cal_port:
        calibrator_comm_thread.stop()
        calibrator_comm_thread.join()
        calibrator_ana_thread.stop()
        calibrator_ana_thread.join()
    if dio_thread:
        dio_stop_event.set()
        dio_thread.join()
    gui_thread.join()
    