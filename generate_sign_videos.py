"""
Sign Language Skeleton Video Generator
Generates MP4 videos matching the sign.mt skeleton style:
  - 552x552 square canvas, light gray background
  - Dark maroon stylized face (outlined with features)
  - Red/pink body trapezoid and limb lines
  - Multi-colored hand fingers (rainbow palette)
  - 25 FPS smooth animations
"""

import cv2
import numpy as np
import os
import math

# ============================================
# Configuration
# ============================================
WIDTH = 552
HEIGHT = 552
FPS = 25
BG_COLOR = (240, 240, 240)  # light gray BGR

# Colors (BGR format for OpenCV)
FACE_COLOR = (16, 16, 92)         # dark maroon
FACE_FEATURE_COLOR = (16, 16, 92)
BODY_COLOR = (57, 57, 230)        # red
BODY_COLOR_LIGHT = (120, 120, 240) # lighter red for shoulders
LEG_COLOR = (128, 128, 240)       # pink-red
FOOT_COLOR = (200, 200, 245)      # very light pink

# Hand finger colors (BGR) - rainbow per finger
FINGER_COLORS = [
    (0, 0, 255),     # red - thumb
    (0, 165, 255),   # orange - index
    (0, 255, 0),     # green - middle
    (255, 255, 0),   # cyan - ring
    (255, 0, 128),   # purple-blue - pinky
]
PALM_COLOR = (180, 0, 60)  # dark blue-ish for palm connections

# Thickness
BODY_THICK = 8
ARM_THICK = 7
LEG_THICK = 7
FOOT_THICK = 5
HAND_LINE_THICK = 3
HAND_DOT_RADIUS = 4


# ============================================
# Coordinate helpers (normalized 0-1 -> pixel)
# ============================================
def px(nx, ny):
    return (int(nx * WIDTH), int(ny * HEIGHT))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_pt(p1, p2, t):
    return (lerp(p1[0], p2[0], t), lerp(p1[1], p2[1], t))


def lerp_pts(pts1, pts2, t):
    return [lerp_pt(a, b, t) for a, b in zip(pts1, pts2)]


# ============================================
# Body structure definition
# ============================================
class Pose:
    """Represents a full body pose with normalized coordinates."""
    def __init__(self):
        # Head/face center
        self.head = (0.50, 0.155)
        # Shoulders
        self.l_shoulder = (0.32, 0.37)
        self.r_shoulder = (0.68, 0.37)
        # Elbows
        self.l_elbow = (0.28, 0.52)
        self.r_elbow = (0.72, 0.52)
        # Wrists
        self.l_wrist = (0.26, 0.65)
        self.r_wrist = (0.74, 0.65)
        # Hips
        self.l_hip = (0.38, 0.62)
        self.r_hip = (0.62, 0.62)
        # Knees
        self.l_knee = (0.34, 0.78)
        self.r_knee = (0.66, 0.78)
        # Ankles / feet
        self.l_ankle = (0.32, 0.93)
        self.r_ankle = (0.68, 0.93)
        # Hand visibility and type
        self.l_hand_visible = False
        self.r_hand_visible = False
        self.l_hand_shape = 'open'  # open, fist, point, flat, ily, peace, claw
        self.r_hand_shape = 'open'
        # Arm visibility (False = arms hidden at sides, not drawn)
        self.l_arm_visible = False
        self.r_arm_visible = False
        # Face expression
        self.mouth_open = 0.0  # 0 = closed, 1 = fully open
        self.eyes_open = 0.7   # 0 = closed, 1 = wide open

    def copy(self):
        p = Pose()
        for attr in vars(self):
            setattr(p, attr, getattr(self, attr))
        return p


def interpolate_pose(p1, p2, t):
    """Smoothly interpolate between two poses."""
    p = Pose()
    for attr in ['head', 'l_shoulder', 'r_shoulder', 'l_elbow', 'r_elbow',
                 'l_wrist', 'r_wrist', 'l_hip', 'r_hip', 'l_knee', 'r_knee',
                 'l_ankle', 'r_ankle']:
        v1 = getattr(p1, attr)
        v2 = getattr(p2, attr)
        setattr(p, attr, lerp_pt(v1, v2, t))

    p.mouth_open = lerp(p1.mouth_open, p2.mouth_open, t)
    p.eyes_open = lerp(p1.eyes_open, p2.eyes_open, t)

    # For booleans, switch at midpoint
    p.l_hand_visible = p2.l_hand_visible if t > 0.3 else p1.l_hand_visible
    p.r_hand_visible = p2.r_hand_visible if t > 0.3 else p1.r_hand_visible
    p.l_arm_visible = p2.l_arm_visible if t > 0.3 else p1.l_arm_visible
    p.r_arm_visible = p2.r_arm_visible if t > 0.3 else p1.r_arm_visible
    p.l_hand_shape = p2.l_hand_shape if t > 0.5 else p1.l_hand_shape
    p.r_hand_shape = p2.r_hand_shape if t > 0.5 else p1.r_hand_shape

    return p


# ============================================
# Drawing functions
# ============================================

def draw_face(img, cx, cy, scale=1.0, mouth_open=0.0, eyes_open=0.7):
    """Draw stylized face matching the reference video style."""
    s = int(50 * scale)

    # Face outline (rounded rectangle / oval)
    face_pts = []
    for angle in range(0, 360, 5):
        rad = math.radians(angle)
        rx = s * 0.72
        ry = s * 0.9
        x = cx + int(rx * math.cos(rad))
        y = cy + int(ry * math.sin(rad))
        face_pts.append([x, y])
    face_pts = np.array(face_pts, dtype=np.int32)
    cv2.polylines(img, [face_pts], True, FACE_COLOR, 3, cv2.LINE_AA)

    # Eyebrows
    ey = cy - int(s * 0.32)
    # Left eyebrow
    cv2.ellipse(img, (cx - int(s * 0.28), ey), (int(s * 0.22), int(s * 0.08)),
                0, 200, 340, FACE_FEATURE_COLOR, 2, cv2.LINE_AA)
    # Right eyebrow
    cv2.ellipse(img, (cx + int(s * 0.28), ey), (int(s * 0.22), int(s * 0.08)),
                0, 200, 340, FACE_FEATURE_COLOR, 2, cv2.LINE_AA)

    # Eyes
    eye_y = cy - int(s * 0.15)
    eye_h = max(1, int(s * 0.06 * eyes_open))
    # Left eye
    cv2.ellipse(img, (cx - int(s * 0.25), eye_y), (int(s * 0.12), eye_h),
                0, 0, 360, FACE_FEATURE_COLOR, 2, cv2.LINE_AA)
    # Right eye
    cv2.ellipse(img, (cx + int(s * 0.25), eye_y), (int(s * 0.12), eye_h),
                0, 0, 360, FACE_FEATURE_COLOR, 2, cv2.LINE_AA)

    # Nose (small line/dot)
    nose_y = cy + int(s * 0.05)
    cv2.circle(img, (cx, nose_y), int(s * 0.04), FACE_FEATURE_COLOR, 2, cv2.LINE_AA)

    # Mouth
    mouth_y = cy + int(s * 0.30)
    mouth_w = int(s * 0.25)
    mouth_h = max(1, int(s * 0.08 + s * 0.12 * mouth_open))
    cv2.ellipse(img, (cx, mouth_y), (mouth_w, mouth_h),
                0, 0, 360, FACE_FEATURE_COLOR, 2, cv2.LINE_AA)


def draw_body_trapezoid(img, pose):
    """Draw body as trapezoid shape with thick red lines."""
    ls = px(*pose.l_shoulder)
    rs = px(*pose.r_shoulder)
    lh = px(*pose.l_hip)
    rh = px(*pose.r_hip)

    # Draw trapezoid
    pts = np.array([ls, rs, rh, lh], dtype=np.int32)
    cv2.polylines(img, [pts], True, BODY_COLOR, BODY_THICK, cv2.LINE_AA)


def draw_legs(img, pose):
    """Draw legs with gradient from red to pink."""
    lh = px(*pose.l_hip)
    rh = px(*pose.r_hip)
    lk = px(*pose.l_knee)
    rk = px(*pose.r_knee)
    la = px(*pose.l_ankle)
    ra = px(*pose.r_ankle)

    # Upper legs
    cv2.line(img, lh, lk, LEG_COLOR, LEG_THICK, cv2.LINE_AA)
    cv2.line(img, rh, rk, LEG_COLOR, LEG_THICK, cv2.LINE_AA)
    # Lower legs
    cv2.line(img, lk, la, LEG_COLOR, LEG_THICK, cv2.LINE_AA)
    cv2.line(img, rk, ra, LEG_COLOR, LEG_THICK, cv2.LINE_AA)
    # Feet (short horizontal lines, very light)
    foot_w = 12
    cv2.line(img, (la[0] - foot_w, la[1]), (la[0] + foot_w, la[1]), FOOT_COLOR, FOOT_THICK, cv2.LINE_AA)
    cv2.line(img, (ra[0] - foot_w, ra[1]), (ra[0] + foot_w, ra[1]), FOOT_COLOR, FOOT_THICK, cv2.LINE_AA)


def draw_arm(img, shoulder, elbow, wrist, color=BODY_COLOR):
    """Draw arm segments."""
    s = px(*shoulder)
    e = px(*elbow)
    w = px(*wrist)
    cv2.line(img, s, e, color, ARM_THICK, cv2.LINE_AA)
    cv2.line(img, e, w, color, ARM_THICK, cv2.LINE_AA)


def get_hand_points(wrist_nx, wrist_ny, shape='open', scale=0.055, flip=False):
    """Generate hand landmark points based on shape. Returns list of (nx, ny) tuples.
    21 points: 0=wrist, then 4 per finger (thumb, index, middle, ring, pinky)."""
    wx, wy = wrist_nx, wrist_ny
    s = scale
    d = -1 if flip else 1  # direction for left/right

    if shape == 'fist':
        return [
            (wx, wy),
            (wx + d*s*0.4, wy - s*0.2), (wx + d*s*0.5, wy - s*0.3), (wx + d*s*0.3, wy - s*0.15), (wx + d*s*0.2, wy - s*0.1),
            (wx + d*s*0.2, wy - s*0.6), (wx + d*s*0.2, wy - s*0.4), (wx + d*s*0.15, wy - s*0.25), (wx + d*s*0.1, wy - s*0.15),
            (wx, wy - s*0.6), (wx, wy - s*0.4), (wx - d*s*0.02, wy - s*0.25), (wx - d*s*0.02, wy - s*0.15),
            (wx - d*s*0.2, wy - s*0.55), (wx - d*s*0.2, wy - s*0.38), (wx - d*s*0.15, wy - s*0.22), (wx - d*s*0.1, wy - s*0.15),
            (wx - d*s*0.38, wy - s*0.48), (wx - d*s*0.38, wy - s*0.32), (wx - d*s*0.32, wy - s*0.2), (wx - d*s*0.28, wy - s*0.15),
        ]
    elif shape == 'point':
        return [
            (wx, wy),
            (wx + d*s*0.4, wy - s*0.2), (wx + d*s*0.5, wy - s*0.3), (wx + d*s*0.3, wy - s*0.15), (wx + d*s*0.2, wy - s*0.1),
            (wx + d*s*0.2, wy - s*0.6), (wx + d*s*0.22, wy - s*1.2), (wx + d*s*0.22, wy - s*1.6), (wx + d*s*0.22, wy - s*1.9),
            (wx, wy - s*0.6), (wx, wy - s*0.4), (wx - d*s*0.02, wy - s*0.25), (wx - d*s*0.02, wy - s*0.15),
            (wx - d*s*0.2, wy - s*0.55), (wx - d*s*0.2, wy - s*0.38), (wx - d*s*0.15, wy - s*0.22), (wx - d*s*0.1, wy - s*0.15),
            (wx - d*s*0.38, wy - s*0.48), (wx - d*s*0.38, wy - s*0.32), (wx - d*s*0.32, wy - s*0.2), (wx - d*s*0.28, wy - s*0.15),
        ]
    elif shape == 'flat':
        return [
            (wx, wy),
            (wx + d*s*0.4, wy - s*0.2), (wx + d*s*0.55, wy - s*0.4), (wx + d*s*0.4, wy - s*0.55), (wx + d*s*0.25, wy - s*0.4),
            (wx + d*s*0.15, wy - s*0.65), (wx + d*s*0.15, wy - s*1.2), (wx + d*s*0.15, wy - s*1.6), (wx + d*s*0.15, wy - s*1.9),
            (wx, wy - s*0.65), (wx, wy - s*1.2), (wx, wy - s*1.6), (wx, wy - s*1.9),
            (wx - d*s*0.15, wy - s*0.62), (wx - d*s*0.15, wy - s*1.1), (wx - d*s*0.15, wy - s*1.5), (wx - d*s*0.15, wy - s*1.8),
            (wx - d*s*0.32, wy - s*0.55), (wx - d*s*0.32, wy - s*0.95), (wx - d*s*0.32, wy - s*1.3), (wx - d*s*0.32, wy - s*1.6),
        ]
    elif shape == 'ily':
        # I Love You: thumb + index + pinky extended
        return [
            (wx, wy),
            (wx + d*s*0.45, wy - s*0.3), (wx + d*s*0.7, wy - s*0.6), (wx + d*s*0.85, wy - s*0.9), (wx + d*s*0.95, wy - s*1.2),
            (wx + d*s*0.2, wy - s*0.65), (wx + d*s*0.22, wy - s*1.2), (wx + d*s*0.22, wy - s*1.6), (wx + d*s*0.22, wy - s*1.9),
            (wx, wy - s*0.6), (wx, wy - s*0.4), (wx - d*s*0.02, wy - s*0.25), (wx - d*s*0.02, wy - s*0.15),
            (wx - d*s*0.2, wy - s*0.55), (wx - d*s*0.2, wy - s*0.38), (wx - d*s*0.15, wy - s*0.22), (wx - d*s*0.1, wy - s*0.15),
            (wx - d*s*0.38, wy - s*0.55), (wx - d*s*0.4, wy - s*1.0), (wx - d*s*0.42, wy - s*1.4), (wx - d*s*0.42, wy - s*1.7),
        ]
    elif shape == 'peace':
        # V sign: index + middle extended
        return [
            (wx, wy),
            (wx + d*s*0.4, wy - s*0.2), (wx + d*s*0.5, wy - s*0.3), (wx + d*s*0.3, wy - s*0.15), (wx + d*s*0.2, wy - s*0.1),
            (wx + d*s*0.2, wy - s*0.65), (wx + d*s*0.25, wy - s*1.2), (wx + d*s*0.28, wy - s*1.6), (wx + d*s*0.3, wy - s*1.9),
            (wx, wy - s*0.65), (wx - d*s*0.05, wy - s*1.2), (wx - d*s*0.08, wy - s*1.6), (wx - d*s*0.1, wy - s*1.9),
            (wx - d*s*0.2, wy - s*0.55), (wx - d*s*0.2, wy - s*0.38), (wx - d*s*0.15, wy - s*0.22), (wx - d*s*0.1, wy - s*0.15),
            (wx - d*s*0.38, wy - s*0.48), (wx - d*s*0.38, wy - s*0.32), (wx - d*s*0.32, wy - s*0.2), (wx - d*s*0.28, wy - s*0.15),
        ]
    elif shape == 'claw':
        # Spread fingers slightly curled
        return [
            (wx, wy),
            (wx + d*s*0.45, wy - s*0.25), (wx + d*s*0.6, wy - s*0.5), (wx + d*s*0.5, wy - s*0.7), (wx + d*s*0.35, wy - s*0.6),
            (wx + d*s*0.2, wy - s*0.65), (wx + d*s*0.22, wy - s*1.1), (wx + d*s*0.18, wy - s*1.35), (wx + d*s*0.12, wy - s*1.2),
            (wx, wy - s*0.65), (wx, wy - s*1.15), (wx - d*s*0.04, wy - s*1.4), (wx - d*s*0.08, wy - s*1.25),
            (wx - d*s*0.2, wy - s*0.6), (wx - d*s*0.22, wy - s*1.0), (wx - d*s*0.26, wy - s*1.25), (wx - d*s*0.22, wy - s*1.1),
            (wx - d*s*0.38, wy - s*0.5), (wx - d*s*0.42, wy - s*0.85), (wx - d*s*0.44, wy - s*1.05), (wx - d*s*0.4, wy - s*0.9),
        ]
    else:  # open
        return [
            (wx, wy),
            (wx + d*s*0.45, wy - s*0.3), (wx + d*s*0.7, wy - s*0.6), (wx + d*s*0.85, wy - s*0.9), (wx + d*s*0.95, wy - s*1.2),
            (wx + d*s*0.2, wy - s*0.65), (wx + d*s*0.22, wy - s*1.2), (wx + d*s*0.22, wy - s*1.6), (wx + d*s*0.22, wy - s*1.9),
            (wx, wy - s*0.65), (wx, wy - s*1.2), (wx, wy - s*1.65), (wx, wy - s*2.0),
            (wx - d*s*0.2, wy - s*0.62), (wx - d*s*0.22, wy - s*1.1), (wx - d*s*0.22, wy - s*1.5), (wx - d*s*0.22, wy - s*1.8),
            (wx - d*s*0.38, wy - s*0.55), (wx - d*s*0.42, wy - s*0.95), (wx - d*s*0.42, wy - s*1.3), (wx - d*s*0.42, wy - s*1.6),
        ]


HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),  # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),  # index
    (0, 9), (9, 10), (10, 11), (11, 12),  # middle
    (0, 13), (13, 14), (14, 15), (15, 16),  # ring
    (0, 17), (17, 18), (18, 19), (19, 20),  # pinky
    (5, 9), (9, 13), (13, 17),  # palm
]


def draw_hand(img, wrist_nx, wrist_ny, shape='open', scale=0.055, flip=False):
    """Draw a hand with colored fingers."""
    pts_n = get_hand_points(wrist_nx, wrist_ny, shape, scale, flip)
    pts = [px(x, y) for x, y in pts_n]

    # Draw connections with finger colors
    for i, j in HAND_CONNECTIONS:
        # Determine which finger this connection belongs to
        if i == 0 and j <= 4 or (1 <= i <= 4 and 1 <= j <= 4):
            color = FINGER_COLORS[0]  # thumb
        elif i == 0 and j == 5 or (5 <= min(i,j) and max(i,j) <= 8):
            color = FINGER_COLORS[1]  # index
        elif i == 0 and j == 9 or (9 <= min(i,j) and max(i,j) <= 12):
            color = FINGER_COLORS[2]  # middle
        elif i == 0 and j == 13 or (13 <= min(i,j) and max(i,j) <= 16):
            color = FINGER_COLORS[3]  # ring
        elif i == 0 and j == 17 or (17 <= min(i,j) and max(i,j) <= 20):
            color = FINGER_COLORS[4]  # pinky
        else:
            color = PALM_COLOR  # palm connections

        if i < len(pts) and j < len(pts):
            cv2.line(img, pts[i], pts[j], color, HAND_LINE_THICK, cv2.LINE_AA)

    # Draw joint dots
    for idx, pt_px in enumerate(pts):
        if idx == 0:
            color = PALM_COLOR
        elif idx <= 4:
            color = FINGER_COLORS[0]
        elif idx <= 8:
            color = FINGER_COLORS[1]
        elif idx <= 12:
            color = FINGER_COLORS[2]
        elif idx <= 16:
            color = FINGER_COLORS[3]
        else:
            color = FINGER_COLORS[4]
        cv2.circle(img, pt_px, HAND_DOT_RADIUS, color, -1, cv2.LINE_AA)


def render_frame(pose):
    """Render a single frame from a Pose object."""
    img = np.full((HEIGHT, WIDTH, 3), BG_COLOR, dtype=np.uint8)

    # Draw legs first (behind body)
    draw_legs(img, pose)

    # Draw body trapezoid
    draw_body_trapezoid(img, pose)

    # Draw arms if visible
    if pose.l_arm_visible:
        draw_arm(img, pose.l_shoulder, pose.l_elbow, pose.l_wrist, BODY_COLOR)
    if pose.r_arm_visible:
        draw_arm(img, pose.r_shoulder, pose.r_elbow, pose.r_wrist, BODY_COLOR)

    # Draw hands if visible
    if pose.l_hand_visible:
        draw_hand(img, pose.l_wrist[0], pose.l_wrist[1], pose.l_hand_shape, 0.048, flip=True)
    if pose.r_hand_visible:
        draw_hand(img, pose.r_wrist[0], pose.r_wrist[1], pose.r_hand_shape, 0.048, flip=False)

    # Draw face on top
    hx, hy = px(*pose.head)
    draw_face(img, hx, hy, 1.0, pose.mouth_open, pose.eyes_open)

    return img


# ============================================
# Animation helpers
# ============================================

def generate_frames(keyframes, frames_per_transition=18):
    """Generate smooth animation frames from keyframes using interpolation."""
    all_frames = []

    for k in range(len(keyframes) - 1):
        for f in range(frames_per_transition):
            t = f / frames_per_transition
            # Smooth easing
            t = t * t * (3 - 2 * t)  # smoothstep
            pose = interpolate_pose(keyframes[k], keyframes[k + 1], t)
            all_frames.append(pose)

    # Add last keyframe hold
    for _ in range(8):
        all_frames.append(keyframes[-1])

    return all_frames


def save_video(frames, output_path):
    """Save list of rendered frames as MP4 video."""
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, FPS, (WIDTH, HEIGHT))

    for pose in frames:
        img = render_frame(pose)
        out.write(img)

    out.release()
    print(f"  Saved: {output_path} ({len(frames)} frames, {len(frames)/FPS:.1f}s)")


# ============================================
# Sign definitions - keyframe sequences
# ============================================

def neutral_pose():
    """Standing neutral - arms at sides, not visible."""
    return Pose()


def sign_hello():
    """Hello: right open hand waves near head."""
    kf = []
    # Start neutral
    kf.append(neutral_pose())

    # Raise right hand
    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'open'
    p.r_elbow = (0.65, 0.22)
    p.r_wrist = (0.72, 0.12)
    p.mouth_open = 0.3
    kf.append(p)

    # Wave right
    p2 = p.copy()
    p2.r_wrist = (0.78, 0.10)
    p2.r_elbow = (0.68, 0.20)
    kf.append(p2)

    # Wave left
    p3 = p.copy()
    p3.r_wrist = (0.66, 0.10)
    p3.r_elbow = (0.62, 0.20)
    kf.append(p3)

    # Wave right again
    kf.append(p2.copy())

    # Wave left again
    kf.append(p3.copy())

    # Return to neutral
    kf.append(neutral_pose())

    return generate_frames(kf, 14)


def sign_love():
    """Love: cross arms over chest."""
    kf = []
    kf.append(neutral_pose())

    # Both arms up, crossing at chest
    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'fist'
    p.r_hand_shape = 'fist'
    p.l_elbow = (0.38, 0.38)
    p.r_elbow = (0.62, 0.38)
    p.l_wrist = (0.55, 0.38)
    p.r_wrist = (0.45, 0.38)
    p.mouth_open = 0.2
    kf.append(p)

    # Hold crossed
    p2 = p.copy()
    p2.l_wrist = (0.56, 0.36)
    p2.r_wrist = (0.44, 0.36)
    kf.append(p2)

    # Hold
    kf.append(p.copy())

    kf.append(neutral_pose())
    return generate_frames(kf, 16)


def sign_thank_you():
    """Thank you: flat hand from chin forward."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'flat'
    p.r_elbow = (0.58, 0.22)
    p.r_wrist = (0.52, 0.18)
    p.mouth_open = 0.3
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.62, 0.32)
    p2.r_wrist = (0.62, 0.38)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 18)


def sign_yes():
    """Yes: fist nods."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'fist'
    p.r_elbow = (0.62, 0.30)
    p.r_wrist = (0.60, 0.28)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.60, 0.34)
    p2.r_elbow = (0.62, 0.34)
    kf.append(p2)

    p3 = p.copy()
    kf.append(p3)

    p4 = p2.copy()
    kf.append(p4)

    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_no():
    """No: index+middle fingers snap to thumb."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'peace'
    p.r_elbow = (0.62, 0.28)
    p.r_wrist = (0.60, 0.26)
    kf.append(p)

    p2 = p.copy()
    p2.r_hand_shape = 'fist'
    kf.append(p2)

    p3 = p.copy()
    kf.append(p3)

    p4 = p2.copy()
    kf.append(p4)

    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_please():
    """Please: flat hand circles on chest."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'flat'
    p.r_elbow = (0.55, 0.34)
    p.r_wrist = (0.50, 0.36)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.48, 0.40)
    kf.append(p2)

    p3 = p.copy()
    p3.r_wrist = (0.52, 0.42)
    kf.append(p3)

    p4 = p.copy()
    p4.r_wrist = (0.54, 0.38)
    kf.append(p4)

    kf.append(p.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 12)


def sign_help():
    """Help: fist on flat palm, both move up."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'flat'
    p.r_hand_shape = 'fist'
    p.l_elbow = (0.38, 0.42)
    p.l_wrist = (0.44, 0.44)
    p.r_elbow = (0.56, 0.40)
    p.r_wrist = (0.48, 0.42)
    kf.append(p)

    p2 = p.copy()
    p2.l_elbow = (0.38, 0.32)
    p2.l_wrist = (0.44, 0.34)
    p2.r_elbow = (0.56, 0.30)
    p2.r_wrist = (0.48, 0.32)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 16)


def sign_good():
    """Good: thumb up from chin forward."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'fist'
    p.r_elbow = (0.58, 0.22)
    p.r_wrist = (0.54, 0.20)
    p.mouth_open = 0.2
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.60, 0.30)
    p2.r_wrist = (0.58, 0.34)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 14)


def sign_bad():
    """Bad: open hand from chin flips down."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'flat'
    p.r_elbow = (0.58, 0.20)
    p.r_wrist = (0.52, 0.18)
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.60, 0.36)
    p2.r_wrist = (0.60, 0.44)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 14)


def sign_eat():
    """Eat: bunched hand moves to mouth."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'fist'
    p.r_elbow = (0.60, 0.26)
    p.r_wrist = (0.54, 0.18)
    p.mouth_open = 0.4
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.58, 0.28)
    p2.mouth_open = 0.1
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_drink():
    """Drink: C-hand tilts to mouth."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'claw'
    p.r_elbow = (0.60, 0.28)
    p.r_wrist = (0.55, 0.24)
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.58, 0.22)
    p2.r_wrist = (0.52, 0.17)
    p2.mouth_open = 0.3
    kf.append(p2)

    kf.append(p.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 14)


def sign_water():
    """Water: W hand taps chin."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'open'
    p.r_elbow = (0.58, 0.20)
    p.r_wrist = (0.52, 0.18)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.52, 0.21)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_sorry():
    """Sorry: fist circles on chest."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'fist'
    p.r_elbow = (0.55, 0.34)
    p.r_wrist = (0.50, 0.36)
    kf.append(p)

    for angle in [0, 90, 180, 270, 360]:
        pa = p.copy()
        rad = math.radians(angle)
        pa.r_wrist = (0.50 + 0.04 * math.cos(rad), 0.38 + 0.04 * math.sin(rad))
        kf.append(pa)

    kf.append(neutral_pose())
    return generate_frames(kf, 8)


def sign_welcome():
    """Welcome: open hand sweeps inward."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'open'
    p.r_elbow = (0.72, 0.30)
    p.r_wrist = (0.78, 0.28)
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.55, 0.34)
    p2.r_wrist = (0.50, 0.36)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 18)


def sign_goodbye():
    """Goodbye: open hand waves, fingers open/close."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'open'
    p.r_elbow = (0.68, 0.20)
    p.r_wrist = (0.72, 0.14)
    kf.append(p)

    p2 = p.copy()
    p2.r_hand_shape = 'fist'
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(p.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_morning():
    """Morning: flat hand rises like sun."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.l_hand_visible = False
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'flat'
    p.l_elbow = (0.38, 0.42)
    p.l_wrist = (0.42, 0.40)
    p.r_elbow = (0.60, 0.42)
    p.r_wrist = (0.56, 0.44)
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.60, 0.28)
    p2.r_wrist = (0.56, 0.22)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 18)


def sign_night():
    """Night: flat hand drops (sun setting)."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'flat'
    p.l_elbow = (0.38, 0.40)
    p.l_wrist = (0.42, 0.40)
    p.r_elbow = (0.60, 0.28)
    p.r_wrist = (0.56, 0.24)
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.60, 0.42)
    p2.r_wrist = (0.56, 0.46)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 18)


def sign_happy():
    """Happy: both flat hands brush up chest."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'flat'
    p.r_hand_shape = 'flat'
    p.l_elbow = (0.38, 0.40)
    p.l_wrist = (0.42, 0.42)
    p.r_elbow = (0.62, 0.40)
    p.r_wrist = (0.58, 0.42)
    p.mouth_open = 0.4
    kf.append(p)

    p2 = p.copy()
    p2.l_elbow = (0.38, 0.30)
    p2.l_wrist = (0.42, 0.32)
    p2.r_elbow = (0.62, 0.30)
    p2.r_wrist = (0.58, 0.32)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_sad():
    """Sad: both hands move down face."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'open'
    p.r_hand_shape = 'open'
    p.l_elbow = (0.40, 0.22)
    p.l_wrist = (0.44, 0.18)
    p.r_elbow = (0.60, 0.22)
    p.r_wrist = (0.56, 0.18)
    kf.append(p)

    p2 = p.copy()
    p2.l_elbow = (0.40, 0.36)
    p2.l_wrist = (0.44, 0.40)
    p2.r_elbow = (0.60, 0.36)
    p2.r_wrist = (0.56, 0.40)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 16)


def sign_friend():
    """Friend: interlocking index fingers."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'point'
    p.r_hand_shape = 'point'
    p.l_elbow = (0.40, 0.36)
    p.l_wrist = (0.46, 0.38)
    p.r_elbow = (0.60, 0.36)
    p.r_wrist = (0.54, 0.38)
    kf.append(p)

    p2 = p.copy()
    p2.l_wrist = (0.48, 0.38)
    p2.r_wrist = (0.52, 0.38)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 12)


def sign_family():
    """Family: both hands circle outward."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'flat'
    p.r_hand_shape = 'flat'
    p.l_elbow = (0.38, 0.34)
    p.l_wrist = (0.42, 0.36)
    p.r_elbow = (0.62, 0.34)
    p.r_wrist = (0.58, 0.36)
    kf.append(p)

    p2 = p.copy()
    p2.l_wrist = (0.40, 0.38)
    p2.r_wrist = (0.60, 0.38)
    kf.append(p2)

    p3 = p.copy()
    p3.l_wrist = (0.44, 0.38)
    p3.r_wrist = (0.56, 0.38)
    kf.append(p3)

    kf.append(neutral_pose())
    return generate_frames(kf, 14)


def sign_stop():
    """Stop: flat hand chops down on palm."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'flat'
    p.r_hand_shape = 'flat'
    p.l_elbow = (0.40, 0.38)
    p.l_wrist = (0.46, 0.40)
    p.r_elbow = (0.62, 0.24)
    p.r_wrist = (0.52, 0.22)
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.58, 0.38)
    p2.r_wrist = (0.50, 0.40)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 14)


def sign_go():
    """Go: both pointing hands move forward."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'point'
    p.r_hand_shape = 'point'
    p.l_elbow = (0.38, 0.36)
    p.l_wrist = (0.42, 0.38)
    p.r_elbow = (0.62, 0.36)
    p.r_wrist = (0.58, 0.38)
    kf.append(p)

    p2 = p.copy()
    p2.l_elbow = (0.38, 0.30)
    p2.l_wrist = (0.42, 0.28)
    p2.r_elbow = (0.62, 0.30)
    p2.r_wrist = (0.58, 0.28)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 16)


def sign_come():
    """Come: index finger beckons."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'point'
    p.r_elbow = (0.64, 0.32)
    p.r_wrist = (0.62, 0.30)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.56, 0.36)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_i_me():
    """I/Me: point to self."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'point'
    p.r_elbow = (0.56, 0.34)
    p.r_wrist = (0.50, 0.38)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.50, 0.36)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 12)


def sign_you():
    """You: point forward."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'point'
    p.r_elbow = (0.64, 0.32)
    p.r_wrist = (0.68, 0.30)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.70, 0.28)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 14)


def sign_what():
    """What: both hands palms up, shake."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'open'
    p.r_hand_shape = 'open'
    p.l_elbow = (0.35, 0.38)
    p.l_wrist = (0.38, 0.42)
    p.r_elbow = (0.65, 0.38)
    p.r_wrist = (0.62, 0.42)
    kf.append(p)

    p2 = p.copy()
    p2.l_wrist = (0.34, 0.42)
    p2.r_wrist = (0.66, 0.42)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_where():
    """Where: index finger waggles."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'point'
    p.r_elbow = (0.62, 0.30)
    p.r_wrist = (0.60, 0.28)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.66, 0.28)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(p.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 8)


def sign_how():
    """How: both fists roll outward to open."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'fist'
    p.r_hand_shape = 'fist'
    p.l_elbow = (0.40, 0.36)
    p.l_wrist = (0.46, 0.38)
    p.r_elbow = (0.60, 0.36)
    p.r_wrist = (0.54, 0.38)
    kf.append(p)

    p2 = p.copy()
    p2.l_hand_shape = 'open'
    p2.r_hand_shape = 'open'
    p2.l_wrist = (0.40, 0.42)
    p2.r_wrist = (0.60, 0.42)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 16)


def sign_school():
    """School: clap twice."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'flat'
    p.r_hand_shape = 'flat'
    p.l_elbow = (0.40, 0.34)
    p.l_wrist = (0.46, 0.36)
    p.r_elbow = (0.60, 0.34)
    p.r_wrist = (0.54, 0.36)
    kf.append(p)

    p2 = p.copy()
    p2.l_wrist = (0.48, 0.36)
    p2.r_wrist = (0.52, 0.36)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(p.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 8)


def sign_work():
    """Work: right fist taps left fist."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'fist'
    p.r_hand_shape = 'fist'
    p.l_elbow = (0.40, 0.38)
    p.l_wrist = (0.44, 0.40)
    p.r_elbow = (0.60, 0.30)
    p.r_wrist = (0.52, 0.32)
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.58, 0.38)
    p2.r_wrist = (0.50, 0.40)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_home():
    """Home: fingers touch cheek then jaw."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'flat'
    p.r_elbow = (0.58, 0.18)
    p.r_wrist = (0.54, 0.16)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.55, 0.22)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 14)


def sign_want():
    """Want: claw hands pull toward body."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'claw'
    p.r_hand_shape = 'claw'
    p.l_elbow = (0.36, 0.34)
    p.l_wrist = (0.38, 0.38)
    p.r_elbow = (0.64, 0.34)
    p.r_wrist = (0.62, 0.38)
    kf.append(p)

    p2 = p.copy()
    p2.l_hand_shape = 'fist'
    p2.r_hand_shape = 'fist'
    p2.l_wrist = (0.44, 0.42)
    p2.r_wrist = (0.56, 0.42)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 16)


def sign_understand():
    """Understand: fist near forehead, finger flicks up."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'fist'
    p.r_elbow = (0.60, 0.18)
    p.r_wrist = (0.56, 0.14)
    kf.append(p)

    p2 = p.copy()
    p2.r_hand_shape = 'point'
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 16)


def sign_name():
    """Name: H-fingers tap."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'point'
    p.r_hand_shape = 'point'
    p.l_elbow = (0.42, 0.34)
    p.l_wrist = (0.46, 0.36)
    p.r_elbow = (0.58, 0.34)
    p.r_wrist = (0.54, 0.36)
    kf.append(p)

    p2 = p.copy()
    p2.l_wrist = (0.48, 0.36)
    p2.r_wrist = (0.52, 0.36)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_money():
    """Money: flat hand taps palm."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'flat'
    p.r_hand_shape = 'flat'
    p.l_elbow = (0.40, 0.38)
    p.l_wrist = (0.46, 0.40)
    p.r_elbow = (0.60, 0.32)
    p.r_wrist = (0.52, 0.34)
    kf.append(p)

    p2 = p.copy()
    p2.r_elbow = (0.58, 0.38)
    p2.r_wrist = (0.50, 0.40)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_time():
    """Time: point to wrist."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'point'
    p.l_elbow = (0.38, 0.42)
    p.l_wrist = (0.40, 0.50)
    p.r_elbow = (0.52, 0.42)
    p.r_wrist = (0.42, 0.48)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.41, 0.49)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 14)


def sign_doctor():
    """Doctor: hand taps wrist (pulse)."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.l_arm_visible = True
    p.r_arm_visible = True
    p.l_hand_visible = True
    p.r_hand_visible = True
    p.l_hand_shape = 'flat'
    p.r_hand_shape = 'flat'
    p.l_elbow = (0.40, 0.42)
    p.l_wrist = (0.44, 0.48)
    p.r_elbow = (0.56, 0.40)
    p.r_wrist = (0.46, 0.46)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.48, 0.44)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(p2.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 10)


def sign_peace():
    """Peace: V sign raised."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'peace'
    p.r_elbow = (0.64, 0.24)
    p.r_wrist = (0.64, 0.18)
    kf.append(p)

    kf.append(p.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 16)


def sign_ily():
    """I Love You handshape."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'ily'
    p.r_elbow = (0.64, 0.26)
    p.r_wrist = (0.64, 0.20)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.65, 0.19)
    kf.append(p2)

    kf.append(p.copy())
    kf.append(neutral_pose())
    return generate_frames(kf, 14)


# Generic sign for words without specific animations
def sign_generic():
    """Generic sign gesture."""
    kf = []
    kf.append(neutral_pose())

    p = Pose()
    p.r_arm_visible = True
    p.r_hand_visible = True
    p.r_hand_shape = 'open'
    p.r_elbow = (0.62, 0.32)
    p.r_wrist = (0.60, 0.30)
    kf.append(p)

    p2 = p.copy()
    p2.r_wrist = (0.62, 0.28)
    kf.append(p2)

    kf.append(neutral_pose())
    return generate_frames(kf, 14)


# ============================================
# Word -> sign function mapping
# ============================================
SIGN_MAP = {
    'hello': sign_hello,
    'thank_you': sign_thank_you,
    'yes': sign_yes,
    'no': sign_no,
    'please': sign_please,
    'help': sign_help,
    'eat': sign_eat,
    'drink': sign_drink,
    'water': sign_water,
    'food': sign_eat,
    'good': sign_good,
    'bad': sign_bad,
    'morning': sign_morning,
    'night': sign_night,
    'sorry': sign_sorry,
    'welcome': sign_welcome,
    'goodbye': sign_goodbye,
    'love': sign_love,
    'friend': sign_friend,
    'family': sign_family,
    'school': sign_school,
    'work': sign_work,
    'home': sign_home,
    'go': sign_go,
    'come': sign_come,
    'stop': sign_stop,
    'want': sign_want,
    'need': sign_want,
    'understand': sign_understand,
    'name': sign_name,
    'how': sign_how,
    'what': sign_what,
    'where': sign_where,
    'when': sign_where,
    'who': sign_what,
    'why': sign_what,
    'i': sign_i_me,
    'you': sign_you,
    'he': sign_you,
    'she': sign_you,
    'we': sign_what,
    'they': sign_what,
    'happy': sign_happy,
    'sad': sign_sad,
    'angry': sign_sad,
    'tired': sign_sad,
    'sick': sign_bad,
    'doctor': sign_doctor,
    'hospital': sign_doctor,
    'money': sign_money,
    'time': sign_time,
    'today': sign_time,
    'tomorrow': sign_go,
    'yesterday': sign_come,
    'peace': sign_peace,
    'wait': sign_what,
    'promise': sign_friend,
}


def main():
    output_dir = os.path.join(os.path.dirname(__file__), 'frontend', 'public', 'signs')
    os.makedirs(output_dir, exist_ok=True)

    print(f"Generating sign language skeleton videos...")
    print(f"Output: {output_dir}")
    print(f"Format: {WIDTH}x{HEIGHT} @ {FPS}fps MP4")
    print()

    count = 0
    for word, sign_fn in SIGN_MAP.items():
        output_path = os.path.join(output_dir, f'{word}.mp4')
        print(f"[{count+1}/{len(SIGN_MAP)}] Generating '{word}'...")
        frames = sign_fn()
        save_video(frames, output_path)
        count += 1

    print(f"\nDone! Generated {count} sign language videos.")


if __name__ == '__main__':
    main()
