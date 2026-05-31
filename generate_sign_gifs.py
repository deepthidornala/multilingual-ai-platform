"""
Generate sign language GIF animations using MediaPipe hand landmark drawing.
Each GIF shows an animated hand gesture representing an ASL/ISL sign word.
Uses OpenCV to draw hand skeletons and Pillow to create animated GIFs.
"""

import math
import os
import cv2
import numpy as np
from PIL import Image

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "frontend", "public", "signs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

WIDTH, HEIGHT = 300, 300
BG_COLOR = (26, 26, 46)  # Dark background matching the app theme
BONE_COLOR = (100, 220, 255)  # Cyan bones
JOINT_COLOR = (180, 130, 255)  # Purple joints
TEXT_COLOR = (200, 200, 200)
FPS = 12
NUM_FRAMES = 18

# MediaPipe hand connections (21 landmarks)
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),       # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),       # Index
    (0, 9), (9, 10), (10, 11), (11, 12),  # Middle
    (0, 13), (13, 14), (14, 15), (15, 16),# Ring
    (0, 17), (17, 18), (18, 19), (19, 20),# Pinky
    (5, 9), (9, 13), (13, 17),            # Palm
]

# Base hand landmark positions (normalized 0-1, open hand facing viewer)
BASE_HAND = [
    (0.50, 0.85),  # 0: Wrist
    (0.58, 0.72),  # 1: Thumb CMC
    (0.65, 0.58),  # 2: Thumb MCP
    (0.70, 0.45),  # 3: Thumb IP
    (0.74, 0.34),  # 4: Thumb Tip
    (0.52, 0.52),  # 5: Index MCP
    (0.53, 0.38),  # 6: Index PIP
    (0.54, 0.27),  # 7: Index DIP
    (0.54, 0.18),  # 8: Index Tip
    (0.46, 0.50),  # 9: Middle MCP
    (0.46, 0.35),  # 10: Middle PIP
    (0.46, 0.24),  # 11: Middle DIP
    (0.46, 0.15),  # 12: Middle Tip
    (0.40, 0.52),  # 13: Ring MCP
    (0.39, 0.38),  # 14: Ring PIP
    (0.38, 0.27),  # 15: Ring DIP
    (0.38, 0.19),  # 16: Ring Tip
    (0.34, 0.56),  # 17: Pinky MCP
    (0.32, 0.44),  # 18: Pinky PIP
    (0.31, 0.35),  # 19: Pinky DIP
    (0.30, 0.27),  # 20: Pinky Tip
]


def lerp(a, b, t):
    """Linear interpolation between two points."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def lerp_landmarks(lm_a, lm_b, t):
    """Interpolate between two full sets of landmarks."""
    return [lerp(a, b, t) for a, b in zip(lm_a, lm_b)]


def curl_finger(base, tip_indices, amount):
    """Curl finger tips toward palm by a given amount (0=open, 1=fully curled)."""
    lm = [list(p) for p in base]
    for idx in tip_indices:
        # Move tip toward wrist
        wrist = base[0]
        mcp = base[idx - 3] if idx >= 3 else base[idx]
        lm[idx] = list(lerp(base[idx], (mcp[0], mcp[1] + 0.08), amount))
        if idx - 1 >= 0 and idx - 1 not in [0, 1, 5, 9, 13, 17]:
            lm[idx - 1] = list(lerp(base[idx - 1], (mcp[0], mcp[1] + 0.04), amount * 0.7))
        if idx - 2 >= 0 and idx - 2 not in [0, 1, 5, 9, 13, 17]:
            lm[idx - 2] = list(lerp(base[idx - 2], (mcp[0], mcp[1] + 0.02), amount * 0.4))
    return [tuple(p) for p in lm]


def offset_hand(landmarks, dx, dy):
    """Shift all landmarks by (dx, dy)."""
    return [(x + dx, y + dy) for x, y in landmarks]


def scale_hand(landmarks, sx, sy, cx=0.5, cy=0.5):
    """Scale landmarks around center point."""
    return [(cx + (x - cx) * sx, cy + (y - cy) * sy) for x, y in landmarks]


def rotate_hand(landmarks, angle, cx=0.5, cy=0.5):
    """Rotate landmarks around center point."""
    rad = math.radians(angle)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    result = []
    for x, y in landmarks:
        dx, dy = x - cx, y - cy
        result.append((cx + dx * cos_a - dy * sin_a, cy + dx * sin_a + dy * cos_a))
    return result


def draw_hand(img, landmarks, bone_color=BONE_COLOR, joint_color=JOINT_COLOR, thickness=3):
    """Draw a hand skeleton on the image."""
    h, w = img.shape[:2]
    pts = [(int(x * w), int(y * h)) for x, y in landmarks]

    # Draw connections
    for i, j in HAND_CONNECTIONS:
        if i < len(pts) and j < len(pts):
            cv2.line(img, pts[i], pts[j], bone_color, thickness, cv2.LINE_AA)

    # Draw joints
    for idx, pt in enumerate(pts):
        radius = 5 if idx in [4, 8, 12, 16, 20] else 4  # Bigger for tips
        cv2.circle(img, pt, radius, joint_color, -1, cv2.LINE_AA)
        cv2.circle(img, pt, radius, (255, 255, 255), 1, cv2.LINE_AA)


def draw_label(img, word):
    """Draw the word label at the bottom of the image."""
    h, w = img.shape[:2]
    label = word.upper().replace("_", " ")
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.7
    thickness = 2
    (tw, th), _ = cv2.getTextSize(label, font, scale, thickness)
    x = (w - tw) // 2
    y = h - 15
    cv2.putText(img, label, (x, y), font, scale, TEXT_COLOR, thickness, cv2.LINE_AA)


def make_frame(landmarks_list, word, frame_idx, total_frames, two_hands=False):
    """Create a single frame image."""
    img = np.full((HEIGHT, WIDTH, 3), BG_COLOR, dtype=np.uint8)

    # Subtle radial gradient overlay
    cy, cx = HEIGHT // 2, WIDTH // 2
    for r in range(0, max(WIDTH, HEIGHT), 2):
        alpha = max(0, 1.0 - r / (max(WIDTH, HEIGHT) * 0.7))
        overlay_color = tuple(int(c + (40 - c) * alpha * 0.15) for c in BG_COLOR)
        cv2.circle(img, (cx, cy), r, overlay_color, 1)

    if two_hands:
        # Draw two hands
        left_lm = landmarks_list[0] if len(landmarks_list) > 0 else BASE_HAND
        right_lm = landmarks_list[1] if len(landmarks_list) > 1 else BASE_HAND
        draw_hand(img, left_lm, BONE_COLOR, JOINT_COLOR)
        draw_hand(img, right_lm, (255, 180, 100), (255, 130, 200))
    else:
        lm = landmarks_list[0] if landmarks_list else BASE_HAND
        draw_hand(img, lm)

    draw_label(img, word)

    # Convert BGR to RGB for PIL
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def ease_in_out(t):
    """Smooth easing function."""
    return t * t * (3 - 2 * t)


def generate_keyframes(word):
    """Generate keyframe landmark sets for each sign word animation."""
    base = list(BASE_HAND)

    # Finger tip landmark indices
    THUMB_TIP = 4
    INDEX_TIP = 8
    MIDDLE_TIP = 12
    RING_TIP = 16
    PINKY_TIP = 20
    ALL_TIPS = [INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
    ALL_TIPS_WITH_THUMB = [THUMB_TIP] + ALL_TIPS

    if word == "hello":
        # Wave gesture - hand open, rotating side to side
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            angle = math.sin(t * math.pi * 3) * 15
            lm = rotate_hand(base, angle, 0.5, 0.7)
            lm = offset_hand(lm, math.sin(t * math.pi * 3) * 0.05, 0)
            frames.append(([lm], False))
        return frames

    elif word == "thank_you":
        # Flat hand from chin forward
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = offset_hand(base, 0, -t * 0.15)
            lm = rotate_hand(lm, -t * 20, 0.5, 0.7)
            frames.append(([lm], False))
        return frames

    elif word == "yes":
        # Fist nodding (curl all fingers, move up/down)
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            curl = 0.8
            lm = curl_finger(base, ALL_TIPS, curl)
            dy = math.sin(t * math.pi * 2) * 0.08
            lm = offset_hand(lm, 0, dy)
            frames.append(([lm], False))
        return frames

    elif word == "no":
        # Index and middle extended, waving side to side
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            lm = curl_finger(base, [RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            angle = math.sin(t * math.pi * 3) * 12
            lm = rotate_hand(lm, angle, 0.5, 0.5)
            frames.append(([lm], False))
        return frames

    elif word == "please":
        # Circular rubbing on chest - hand moves in circle
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            dx = math.cos(t * math.pi * 2) * 0.06
            dy = math.sin(t * math.pi * 2) * 0.06
            lm = offset_hand(base, dx, dy)
            frames.append(([lm], False))
        return frames

    elif word == "help":
        # Fist on open palm, lifting up
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            fist = curl_finger(base, ALL_TIPS, 0.9)
            fist = scale_hand(fist, 0.7, 0.7)
            fist = offset_hand(fist, -0.12, -t * 0.12)
            palm = scale_hand(base, 0.8, 0.8)
            palm = offset_hand(palm, 0.12, 0)
            palm = rotate_hand(palm, 90, 0.62, 0.5)
            frames.append(([fist, palm], True))
        return frames

    elif word in ("eat", "food"):
        # Fingers to mouth repeatedly
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            curl = 0.5 + math.sin(t * math.pi * 2) * 0.3
            lm = curl_finger(base, ALL_TIPS_WITH_THUMB, curl)
            dy = math.sin(t * math.pi * 2) * 0.06
            lm = offset_hand(lm, 0, dy - 0.1)
            frames.append(([lm], False))
        return frames

    elif word in ("drink", "water"):
        # C-hand tipping toward mouth
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = curl_finger(base, [RING_TIP, PINKY_TIP], 0.7)
            # Curve thumb and index into C shape
            lm_list = list(lm)
            lm_list = [list(p) for p in lm_list]
            lm_list[4] = [lm_list[4][0] - 0.03, lm_list[4][1] + 0.05]
            lm = [tuple(p) for p in lm_list]
            angle = -t * 30
            lm = rotate_hand(lm, angle, 0.5, 0.7)
            lm = offset_hand(lm, 0, -t * 0.08)
            frames.append(([lm], False))
        return frames

    elif word == "good":
        # Flat hand from chin moving forward/down
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = offset_hand(base, 0, t * 0.1)
            lm = rotate_hand(lm, -t * 15, 0.5, 0.7)
            frames.append(([lm], False))
        return frames

    elif word == "bad":
        # Open hand from chin flipping down
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = rotate_hand(base, t * 45, 0.5, 0.7)
            lm = offset_hand(lm, 0, t * 0.1)
            frames.append(([lm], False))
        return frames

    elif word == "morning":
        # Arm rising like sun
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = offset_hand(base, 0, -t * 0.2)
            lm = rotate_hand(lm, t * 20, 0.5, 0.85)
            frames.append(([lm], False))
        return frames

    elif word == "night":
        # Hand arcing downward
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = rotate_hand(base, -t * 30, 0.5, 0.4)
            lm = offset_hand(lm, 0, t * 0.15)
            frames.append(([lm], False))
        return frames

    elif word == "sorry":
        # Fist circular on chest
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            lm = curl_finger(base, ALL_TIPS, 0.85)
            dx = math.cos(t * math.pi * 2) * 0.05
            dy = math.sin(t * math.pi * 2) * 0.05
            lm = offset_hand(lm, dx, dy)
            frames.append(([lm], False))
        return frames

    elif word == "welcome":
        # Open hand sweeping inward
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = offset_hand(base, 0.15 - t * 0.3, 0)
            lm = rotate_hand(lm, -10 + t * 20, 0.5, 0.5)
            frames.append(([lm], False))
        return frames

    elif word == "goodbye":
        # Open-close wave
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            curl_amt = (math.sin(t * math.pi * 3) + 1) / 2 * 0.6
            lm = curl_finger(base, ALL_TIPS, curl_amt)
            lm = offset_hand(lm, math.sin(t * math.pi * 2) * 0.04, -0.05)
            frames.append(([lm], False))
        return frames

    elif word == "love":
        # ILY handshape (thumb, index, pinky extended)
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            lm = curl_finger(base, [MIDDLE_TIP, RING_TIP], 0.9)
            pulse = 1.0 + math.sin(t * math.pi * 2) * 0.05
            lm = scale_hand(lm, pulse, pulse)
            frames.append(([lm], False))
        return frames

    elif word == "friend":
        # Interlocking index fingers
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            h1 = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            h1 = scale_hand(h1, 0.6, 0.6)
            h1 = offset_hand(h1, -0.1, 0)
            h1 = rotate_hand(h1, t * 15, 0.4, 0.5)
            h2 = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            h2 = scale_hand(h2, 0.6, 0.6)
            h2 = offset_hand(h2, 0.1, 0)
            h2 = rotate_hand(h2, 180 - t * 15, 0.6, 0.5)
            frames.append(([h1, h2], True))
        return frames

    elif word == "family":
        # F handshape circling
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            lm = curl_finger(base, [RING_TIP, PINKY_TIP], 0.7)
            # Touch thumb to index
            lm_list = [list(p) for p in lm]
            lm_list[4] = list(lerp(tuple(lm_list[4]), tuple(lm_list[8]), 0.7))
            lm = [tuple(p) for p in lm_list]
            angle = t * 360
            dx = math.cos(math.radians(angle)) * 0.05
            dy = math.sin(math.radians(angle)) * 0.05
            lm = offset_hand(lm, dx, dy)
            frames.append(([lm], False))
        return frames

    elif word == "school":
        # Clapping motion
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            gap = abs(math.sin(t * math.pi * 2)) * 0.15
            h1 = scale_hand(base, 0.6, 0.6)
            h1 = offset_hand(h1, -gap, 0)
            h2 = scale_hand(base, 0.6, 0.6)
            h2 = offset_hand(h2, gap, 0)
            h2 = rotate_hand(h2, 180, 0.5 + gap, 0.5)
            frames.append(([h1, h2], True))
        return frames

    elif word == "work":
        # Fist tapping on other fist
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            fist1 = curl_finger(base, ALL_TIPS, 0.9)
            fist1 = scale_hand(fist1, 0.65, 0.65)
            fist1 = offset_hand(fist1, -0.08, abs(math.sin(t * math.pi * 2)) * 0.08 - 0.08)
            fist2 = curl_finger(base, ALL_TIPS, 0.9)
            fist2 = scale_hand(fist2, 0.65, 0.65)
            fist2 = offset_hand(fist2, 0.08, 0.05)
            frames.append(([fist1, fist2], True))
        return frames

    elif word == "home":
        # Bunched fingers touching cheek then jaw
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = curl_finger(base, ALL_TIPS_WITH_THUMB, 0.5)
            lm = offset_hand(lm, 0, t * 0.1 - 0.05)
            frames.append(([lm], False))
        return frames

    elif word == "go":
        # Index pointing and sweeping forward
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            lm = rotate_hand(lm, -t * 40, 0.5, 0.7)
            frames.append(([lm], False))
        return frames

    elif word == "come":
        # Index beckoning
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            curl_amt = (math.sin(t * math.pi * 3) + 1) / 2 * 0.7
            lm = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            # Only curl index
            lm_list = [list(p) for p in lm]
            idx_base_y = lm_list[5][1]
            lm_list[8] = list(lerp(tuple(BASE_HAND[8]), (BASE_HAND[8][0], idx_base_y + 0.05), curl_amt))
            lm_list[7] = list(lerp(tuple(BASE_HAND[7]), (BASE_HAND[7][0], idx_base_y + 0.03), curl_amt * 0.7))
            lm = [tuple(p) for p in lm_list]
            frames.append(([lm], False))
        return frames

    elif word == "stop":
        # Open palm thrust forward
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(min(i / (NUM_FRAMES * 0.4), 1.0))
            s = 1.0 + t * 0.15
            lm = scale_hand(base, s, s)
            lm = offset_hand(lm, 0, -t * 0.05)
            frames.append(([lm], False))
        return frames

    elif word in ("want", "need"):
        # Claw hands pulling toward self
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = curl_finger(base, ALL_TIPS, 0.3 + t * 0.4)
            lm = offset_hand(lm, 0, t * 0.08)
            frames.append(([lm], False))
        return frames

    elif word == "understand":
        # Index flicking up near forehead
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            lm = offset_hand(lm, 0, -0.15)
            # Flick index up
            lm_list = [list(p) for p in lm]
            lm_list[8][1] -= t * 0.12
            lm_list[7][1] -= t * 0.08
            lm = [tuple(p) for p in lm_list]
            frames.append(([lm], False))
        return frames

    elif word == "name":
        # H fingers tapping
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            lm = curl_finger(base, [RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            dy = abs(math.sin(t * math.pi * 3)) * 0.06
            lm = offset_hand(lm, 0, dy - 0.05)
            frames.append(([lm], False))
        return frames

    elif word in ("how", "what", "where", "when", "who", "why"):
        # Questioning gesture - open hand rotating with shrug
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            angle = math.sin(t * math.pi * 2) * 20
            lm = rotate_hand(base, angle, 0.5, 0.6)
            dx = math.sin(t * math.pi * 2) * 0.04
            lm = offset_hand(lm, dx, 0)
            frames.append(([lm], False))
        return frames

    elif word in ("i", "you", "he", "she", "we", "they"):
        # Pointing gesture
        frames = []
        target_angles = {"i": 0, "you": -20, "he": -30, "she": -30, "we": 10, "they": -25}
        target_dx = {"i": 0, "you": 0.05, "he": 0.1, "she": -0.1, "we": -0.05, "they": 0.08}
        angle = target_angles.get(word, 0)
        dx = target_dx.get(word, 0)
        for i in range(NUM_FRAMES):
            t = ease_in_out(min(i / (NUM_FRAMES * 0.5), 1.0))
            lm = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP, THUMB_TIP], 0.85 * t)
            lm = rotate_hand(lm, angle * t, 0.5, 0.7)
            lm = offset_hand(lm, dx * t, 0)
            frames.append(([lm], False))
        return frames

    elif word in ("happy", "sad", "angry", "tired", "sick"):
        # Emotional expressions via hand movement
        if word == "happy":
            frames = []
            for i in range(NUM_FRAMES):
                t = i / NUM_FRAMES
                lm = offset_hand(base, 0, -0.15 + abs(math.sin(t * math.pi * 2)) * 0.1)
                s = 1.0 + math.sin(t * math.pi * 2) * 0.08
                lm = scale_hand(lm, s, s)
                frames.append(([lm], False))
            return frames
        elif word == "sad":
            frames = []
            for i in range(NUM_FRAMES):
                t = ease_in_out(i / NUM_FRAMES)
                lm = offset_hand(base, 0, t * 0.12)
                lm = scale_hand(lm, 1.0 - t * 0.1, 1.0 - t * 0.1)
                frames.append(([lm], False))
            return frames
        elif word == "angry":
            frames = []
            for i in range(NUM_FRAMES):
                t = i / NUM_FRAMES
                lm = curl_finger(base, ALL_TIPS, 0.6 + math.sin(t * math.pi * 4) * 0.3)
                lm = offset_hand(lm, math.sin(t * math.pi * 6) * 0.03, -0.1)
                frames.append(([lm], False))
            return frames
        elif word == "tired":
            frames = []
            for i in range(NUM_FRAMES):
                t = ease_in_out(i / NUM_FRAMES)
                lm = offset_hand(base, 0, t * 0.15)
                lm = rotate_hand(lm, t * 10, 0.5, 0.5)
                frames.append(([lm], False))
            return frames
        else:  # sick
            frames = []
            for i in range(NUM_FRAMES):
                t = i / NUM_FRAMES
                lm = curl_finger(base, [RING_TIP, PINKY_TIP, THUMB_TIP], 0.7)
                dx = math.sin(t * math.pi * 2) * 0.04
                lm = offset_hand(lm, dx, -0.08)
                frames.append(([lm], False))
            return frames

    elif word in ("doctor", "hospital"):
        # Cross/plus sign motion
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            if i < NUM_FRAMES // 2:
                lm = offset_hand(lm, t * 0.1, 0)
            else:
                lm = offset_hand(lm, 0, (t - 0.5) * 0.2)
            frames.append(([lm], False))
        return frames

    elif word == "money":
        # Rubbing fingers
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            curl_amt = (math.sin(t * math.pi * 3) + 1) / 2 * 0.5
            lm = curl_finger(base, [RING_TIP, PINKY_TIP], 0.7)
            lm_list = [list(p) for p in lm]
            lm_list[4] = list(lerp(tuple(BASE_HAND[4]), tuple(BASE_HAND[8]), curl_amt))
            lm = [tuple(p) for p in lm_list]
            frames.append(([lm], False))
        return frames

    elif word == "time":
        # Tapping wrist
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            pointer = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP, THUMB_TIP], 0.85)
            pointer = scale_hand(pointer, 0.6, 0.6)
            pointer = offset_hand(pointer, 0.05, abs(math.sin(t * math.pi * 3)) * 0.06 - 0.1)
            wrist_hand = scale_hand(base, 0.6, 0.6)
            wrist_hand = offset_hand(wrist_hand, -0.05, 0.1)
            wrist_hand = rotate_hand(wrist_hand, 90, 0.45, 0.6)
            frames.append(([pointer, wrist_hand], True))
        return frames

    elif word in ("today", "tomorrow", "yesterday"):
        # Temporal signs - directional movement
        frames = []
        for i in range(NUM_FRAMES):
            t = ease_in_out(i / NUM_FRAMES)
            lm = curl_finger(base, [MIDDLE_TIP, RING_TIP, PINKY_TIP], 0.8)
            if word == "tomorrow":
                lm = offset_hand(lm, t * 0.1, -t * 0.05)
            elif word == "yesterday":
                lm = offset_hand(lm, -t * 0.1, t * 0.05)
            else:  # today
                lm = offset_hand(lm, 0, abs(math.sin(t * math.pi * 2)) * 0.06)
            frames.append(([lm], False))
        return frames

    else:
        # Default: finger-spell first letter vibe - open hand pulse
        frames = []
        for i in range(NUM_FRAMES):
            t = i / NUM_FRAMES
            s = 1.0 + math.sin(t * math.pi * 2) * 0.08
            lm = scale_hand(base, s, s)
            angle = math.sin(t * math.pi * 2) * 8
            lm = rotate_hand(lm, angle, 0.5, 0.5)
            frames.append(([lm], False))
        return frames


def create_gif(word, filepath):
    """Generate and save a GIF for the given sign word."""
    keyframes = generate_keyframes(word)
    pil_frames = []

    for idx, (landmarks_list, two_hands) in enumerate(keyframes):
        frame_img = make_frame(landmarks_list, word, idx, len(keyframes), two_hands)
        pil_frames.append(Image.fromarray(frame_img))

    if pil_frames:
        pil_frames[0].save(
            filepath,
            save_all=True,
            append_images=pil_frames[1:],
            duration=int(1000 / FPS),
            loop=0,
            optimize=True,
        )


def main():
    words = [
        "hello", "thank_you", "yes", "no", "please", "help",
        "eat", "drink", "water", "food", "good", "bad",
        "morning", "night", "sorry", "welcome", "goodbye",
        "love", "friend", "family", "school", "work", "home",
        "go", "come", "stop", "want", "need", "understand",
        "name", "how", "what", "where", "when", "who", "why",
        "i", "you", "he", "she", "we", "they",
        "happy", "sad", "angry", "tired", "sick",
        "doctor", "hospital", "money", "time",
        "today", "tomorrow", "yesterday",
    ]

    print(f"Generating {len(words)} sign language GIFs...")
    for i, word in enumerate(words):
        filepath = os.path.join(OUTPUT_DIR, f"{word}.gif")
        create_gif(word, filepath)
        print(f"  [{i+1}/{len(words)}] {word}.gif")

    print(f"\nDone! All GIFs saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
