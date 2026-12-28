"""Where everything stands, in metres (x right, y away from the camera, z up from the table), shared by the Blender
plates (plate.py) and the renderer (studio/madeof_video.py). The camera looks straight along y with a shifted lens."""
W, H = 1080, 1920                    # the frame the numbers below are in
CAM_Y, CAM_Z, F, VC = -1.70, 0.62, 2203.0, 640.0      # focal length and the horizon's row, in pixels of that frame
JARS = 5; JAR_Y = -0.15; JAR_DX = 0.143; JAR_R = 0.0635; WALL = 0.0032; BASE = 0.007
FULL = 0.270                         # inner height that stands for the whole picture (100%)
SHOULDER = BASE + FULL; NECK_R = 0.047; TOP = 0.320
LABEL = (0.176, 0.262, 0.88)         # bottom, top, half angle (radians) of the paper slip on each jar's front
CANVAS_Y, CANVAS_Z, LEAN = 0.15, 0.326, 0.07          # the bottom edge's place; how far it leans back (radians)
CAN_W, CAN_H, DEEP = 0.70, 0.530, 0.02


def jar_x(j): return (j - (JARS - 1) / 2) * JAR_DX


def canvas(aspect):
    """Width and height of a canvas for a picture w/h = aspect."""
    w = min(CAN_W, CAN_H * aspect); return w, w / aspect


def project(x, y, z):
    d = y - CAM_Y; return W / 2 + F * x / d, VC - F * (z - CAM_Z) / d
