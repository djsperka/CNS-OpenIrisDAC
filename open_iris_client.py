import socket
import time
import json
from dataclasses import dataclass
import numpy as np

class Point:
    def __init__(self, x:float=0, y:float=0):
        self._d = np.array([x,y], dtype=np.float32)

    @property
    def x(self):
        return self._d[0]

    @property
    def y(self):
        return self._d[1]
    
    def __sub__(self, other):
        return Point(self.x - other.x, self.y - other.y)
    
    def __add__(self, other):
        return Point(self.x + other.x, self.y + other.y)

    def __mul__(self, other):
        if isinstance(other, Point):
            return Point(self.x * other.x, self.y * other.y)
        else:
            return Point(self.x * other, self.y * other)
    
    def copy(self):
        return Point(self.x, self.y)

    def clip(self, minimum, maximum):
        np.clip(self._d, minimum, maximum, out=self._d)
        return self

    def rotate(self, angle:float):
        R = np.array([[np.cos(angle), np.sin(angle)],[-np.sin(angle), np.cos(angle)]])
        self._d = np.matmul(self._d, R)
        return self
    
    def __repr__(self):
        return str(self._d)

@dataclass
class EyeData:
    frame_number:int
    pupil: Point
    pupil_area:float
    cr: Point
    p4: Point
    cr_error: str
    p4_error: str
    def __init__(self, struct:dict = {}):
        if struct:
            self.frame_number=struct['FrameNumber']
            self.pupil = Point(struct['Pupil']['Center']['X'], struct['Pupil']['Center']['Y'])
            self.pupil_area = struct['Pupil']['Size']['Width'] * struct['Pupil']['Size']['Height']
            if struct['CRs']:
                self.cr = Point(struct['CRs'][0]['X'], struct['CRs'][0]['Y'])
                self.cr_error = ''
            else:
                self.cr = Point(0,0)
                self.cr_error = 'No CRs'
            if len(struct['CRs']) >= 4:
                self.p4 = Point(struct['CRs'][3]['X'], struct['CRs'][3]['Y'])
                self.p4_error = ''
            else:
                self.p4 = Point(0,0)
                self.p4_error = 'No P4'
        else:
            self.frame_number = 0
            self.pupil_area = 0.0
            self.pupil = Point(0,0)
            self.cr = Point(0,0)
            self.p4 = Point(0,0)
            self.cr_error = 'No Data'
            self.p4_error = 'No Data'

    def __repr__(self):
        return f"EyeData({self.frame_number}, Pupil={self.pupil}, Pupil Area={self.pupil_area}, CR={self.cr}, P4={self.p4})"

class ExtraData:
    def __init__(self, struct:dict = {}):
        try:
            if struct: 
                self.ints = [struct[f'Int{i}'] for i in range(0, 9)]
                self.doubles = [struct[f'Double{i}'] for i in range(0, 9)]
            else:
                self.ints = [0] * 9
                self.doubles = [0.0] * 9
            self.error = False
        except:
            self.ints = [0] * 9
            self.doubles = [0.0] * 9
            self.error = True
            
    def __repr__(self):
        return f"ExtraData(Ints={self.ints}, Doubles={self.doubles})"

@dataclass
class EyesData:
    left: EyeData
    right: EyeData
    error: str
    def __init__(self, struct:dict = {}):
        if struct:
            self.left = EyeData(struct['Left'])
            self.right = EyeData(struct['Right'])
            if 'Extra' in struct: # Extra was added in OpenIrisDPI 1.4
                self.extra = ExtraData(struct['Extra'])
            else:
                self.extra = ExtraData()
            self.error = ''
        else:
            self.left = EyeData()
            self.right = EyeData()
            self.extra = ExtraData()
            self.error = 'No Data'
    
    def __repr__(self):
        return f"EyesData\n\tLeft: {repr(self.left)}\n\tRight: {repr(self.right)}\n\tExtra: {self.extra}"
    
    def get_error(self, left_p4:bool=True, right_p4:bool=True, left:bool=True, right:bool=True) -> str:
        """Error string for the frame, or ''. left/right False skips that eye entirely (e.g. not tracked);
        left_p4/right_p4 False ignores a missing P4 for that eye."""
        if self.error:
            return self.error
        error = ''
        left_p4 = left_p4 and left
        right_p4 = right_p4 and right
        left_cr_error = self.left.cr_error if left else ''
        right_cr_error = self.right.cr_error if right else ''
        if left_cr_error or (self.left.p4_error and left_p4):
            error += f"Left:"
            if left_cr_error:
                error += f" {left_cr_error}"
            if self.left.p4_error and left_p4:
                error += f" {self.left.p4_error}"
            if right_cr_error or (self.right.p4_error and right_p4):
                error += ', '
        if right_cr_error or (self.right.p4_error and right_p4):
            error += f"Right:"
            if right_cr_error:
                error += f" {right_cr_error}"
            if self.right.p4_error and right_p4:
                error += f" {self.right.p4_error}"

        return error

class OpenIrisClient:
    def __init__(self, server_address='localhost', port=9003, timeout=1):
        self.server_address = (server_address, port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(timeout) # 200 Hz

    def fetch_data_raw(self, debug=False):
        try:
            self.sock.sendto("getdata".encode("utf-8"), self.server_address)
            data = self.sock.recvfrom(8192)  # Adjust the buffer size as needed
            return json.loads(data[0].decode("utf-8"))
        except Exception as e:
            if debug:
                print(f"Error receiving data: {e}")
            return '{}'
        
    def fetch_data_json(self, debug=False):
        return json.loads(self.fetch_data_raw(debug))
    
    def fetch_data(self, debug=False):
        return EyesData(self.fetch_data_json(debug))
    
    def fetch_next_data_raw(self, debug=False):
        try:
            self.sock.sendto("WAITFORDATA".encode("utf-8"), self.server_address)
            data = self.sock.recvfrom(8192)  # Adjust the buffer size as needed
            return data[0].decode("utf-8")
        except Exception as e:
            if debug:
                print(f"Error receiving data: {e}")
            return '{}'

    def fetch_next_data_json(self, debug=False):
        return json.loads(self.fetch_next_data_raw(debug))
    
    def fetch_next_data(self, debug=False):
        return EyesData(self.fetch_next_data_json(debug))
    
    def __enter__(self):
        self.sock.connect(self.server_address)
        return self
    
    def __exit__(self, exc_type, exc_value, traceback):
        self.sock.close()
        if exc_type:
            print(f"Exception: {exc_type} {exc_value}")
            return False
        return True
    
if __name__ == "__main__":
    with OpenIrisClient() as client:
        while True:
            data = client.fetch_next_data(True)
            if data is not None:
                print(f"Received data: {data}")
            else:
                break
    
