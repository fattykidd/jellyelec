"""The Sound view's room, seen from behind and above the seat: where a point in the room
lands on screen.

The same drawing as Soundstage's web page. Room points run x -1 (left) to 1 (right),
y -1 (back) to 1 (the screen), z 0 (ear height) to 1 (the ceiling). tools/make_textures.py
draws the room's lines from this into a texture, and sound_view.py places speakers and
objects on it with the same numbers, so they line up.

Plain Python, with no Kodi in it, so the texture tool can use it too.
"""

import math

# The room's shape: width, depth and height, in the same units.
ROOM_WIDTH = 2.0
ROOM_DEPTH = 2.5
ROOM_HEIGHT = 1.05
# The camera: behind the back wall and raised, looking down at the room.
CAMERA_Y = -3.6
CAMERA_Z = 3.0
TILT = 0.6


def _raw(x, y, z):
    """A room point, seen by the camera, before it's fitted to an area: (x, y, depth)."""
    px = x * ROOM_WIDTH / 2
    py = (y + 1) / 2 * ROOM_DEPTH
    pz = z * ROOM_HEIGHT
    dy, dz = py - CAMERA_Y, pz - CAMERA_Z
    depth = dy * math.cos(TILT) - dz * math.sin(TILT)
    up = dy * math.sin(TILT) + dz * math.cos(TILT)
    return px / depth, -up / depth, depth


class Projection:
    """The room fitted into an area of the screen (left, top, width, height), keeping its shape."""

    def __init__(self, left, top, width, height):
        corners = [_raw(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)]
        low_x, high_x = min(c[0] for c in corners), max(c[0] for c in corners)
        low_y, high_y = min(c[1] for c in corners), max(c[1] for c in corners)
        self.scale = min(width / (high_x - low_x), height / (high_y - low_y))
        self.offset_x = left + width / 2 - (low_x + high_x) / 2 * self.scale
        self.offset_y = top + height / 2 - (low_y + high_y) / 2 * self.scale
        self.middle_depth = _raw(0, 0, 0.5)[2]

    def point(self, x, y, z):
        """Where a room point lands, and how near it is: (x, y, nearness), nearness 1 at the
        room's middle, more nearer the camera. Sizes shrink with distance, gently."""
        rx, ry, depth = _raw(x, y, z)
        nearness = math.sqrt(self.middle_depth / depth)
        return self.offset_x + rx * self.scale, self.offset_y + ry * self.scale, nearness

    def lines(self):
        """The room's lines, as ((x1, y1), (x2, y2), kind) on screen: kind "floor" for the floor's
        outline, "grid" for its grid, "wall" for the corners and ceiling, "screen" for the screen."""
        out = []

        def line(a, b, kind):
            out.append((self.point(*a)[:2], self.point(*b)[:2], kind))

        for i in range(-4, 5):
            line((i / 4, -1, 0), (i / 4, 1, 0), "grid")
            line((-1, i / 4, 0), (1, i / 4, 0), "grid")
        floor = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for k in range(4):
            (x1, y1), (x2, y2) = floor[k], floor[(k + 1) % 4]
            line((x1, y1, 0), (x2, y2, 0), "floor")
            line((x1, y1, 1), (x2, y2, 1), "wall")
            line((x1, y1, 0), (x1, y1, 1), "wall")
        screen = [(-0.62, 0.12), (0.62, 0.12), (0.62, 0.78), (-0.62, 0.78)]
        for k in range(4):
            (x1, z1), (x2, z2) = screen[k], screen[(k + 1) % 4]
            line((x1, 1, z1), (x2, 1, z2), "screen")
        return out


# Where the Sound view sits, in the skin's 1920x1080: the panel, and the room inside it.
# Custom_1190_JellyELECSound.xml (tools/sound_xml.py) is generated from these, and the room
# textures (jellyelec-sound-room-*.png) are drawn at the room's size.
LAYOUTS = {
    "corner": {"panel": (1236, 56, 628, 500), "room": (1252, 112, 596, 372)},
    "full": {"panel": (160, 40, 1600, 1000), "room": (200, 112, 1520, 818)},
}


def projection(layout):
    """The room's projection for a layout, in screen coordinates."""
    return Projection(*LAYOUTS[layout]["room"])
