/**
 * Sign Language Pose Data - Skeleton keyframe definitions for sign language words.
 * Inspired by sign.mt's pose-viewer binary format, adapted to JSON keyframes.
 *
 * Each sign is defined as an array of keyframes. Each keyframe has:
 *   - body: array of 33 landmarks (MediaPipe Holistic body model)
 *   - leftHand: array of 21 landmarks (MediaPipe hand model)
 *   - rightHand: array of 21 landmarks (MediaPipe hand model)
 *   - face: optional simplified face landmarks (68-point model)
 *
 * Each landmark: { x, y, z?, c? }
 *   x, y: normalized [0,1] coordinates
 *   z: depth (optional)
 *   c: confidence 0-1 (optional, default 1)
 *
 * FPS is stored per-sign for animation speed control.
 */

// ============================================
// Helper functions for generating pose data
// ============================================

function pt(x, y, z = 0, c = 1) {
  return { x, y, z, c };
}

// Base body pose: standing neutral position (front-facing, arms at sides)
// Indices follow MediaPipe Holistic body model (33 landmarks)
// We use a simplified subset focused on key joints:
// 0=nose, 11=leftShoulder, 12=rightShoulder, 13=leftElbow, 14=rightElbow,
// 15=leftWrist, 16=rightWrist, 23=leftHip, 24=rightHip,
// 25=leftKnee, 26=rightKnee, 27=leftAnkle, 28=rightAnkle
function baseBody() {
  const body = new Array(33).fill(null);
  body[0]  = pt(0.50, 0.15);  // nose
  body[11] = pt(0.40, 0.30);  // left shoulder
  body[12] = pt(0.60, 0.30);  // right shoulder
  body[13] = pt(0.35, 0.45);  // left elbow
  body[14] = pt(0.65, 0.45);  // right elbow
  body[15] = pt(0.33, 0.58);  // left wrist
  body[16] = pt(0.67, 0.58);  // right wrist
  body[23] = pt(0.43, 0.62);  // left hip
  body[24] = pt(0.57, 0.62);  // right hip
  body[25] = pt(0.43, 0.78);  // left knee
  body[26] = pt(0.57, 0.78);  // right knee
  body[27] = pt(0.43, 0.94);  // left ankle
  body[28] = pt(0.57, 0.94);  // right ankle
  return body;
}

// Base hand pose: open hand, fingers spread (21 landmarks)
function openHand(centerX, centerY, scale = 0.06, mirror = false) {
  const s = mirror ? -1 : 1;
  const sc = scale;
  return [
    pt(centerX, centerY),                                          // 0 wrist
    pt(centerX + s * sc * 0.6, centerY - sc * 0.3),               // 1 thumb_cmc
    pt(centerX + s * sc * 1.0, centerY - sc * 0.7),               // 2 thumb_mcp
    pt(centerX + s * sc * 1.3, centerY - sc * 1.1),               // 3 thumb_ip
    pt(centerX + s * sc * 1.5, centerY - sc * 1.5),               // 4 thumb_tip
    pt(centerX + s * sc * 0.3, centerY - sc * 1.0),               // 5 index_mcp
    pt(centerX + s * sc * 0.35, centerY - sc * 1.8),              // 6 index_pip
    pt(centerX + s * sc * 0.35, centerY - sc * 2.3),              // 7 index_dip
    pt(centerX + s * sc * 0.35, centerY - sc * 2.7),              // 8 index_tip
    pt(centerX, centerY - sc * 1.0),                              // 9 middle_mcp
    pt(centerX, centerY - sc * 1.9),                              // 10 middle_pip
    pt(centerX, centerY - sc * 2.5),                              // 11 middle_dip
    pt(centerX, centerY - sc * 2.9),                              // 12 middle_tip
    pt(centerX - s * sc * 0.3, centerY - sc * 0.95),              // 13 ring_mcp
    pt(centerX - s * sc * 0.3, centerY - sc * 1.7),               // 14 ring_pip
    pt(centerX - s * sc * 0.3, centerY - sc * 2.2),               // 15 ring_dip
    pt(centerX - s * sc * 0.3, centerY - sc * 2.6),               // 16 ring_tip
    pt(centerX - s * sc * 0.55, centerY - sc * 0.85),             // 17 pinky_mcp
    pt(centerX - s * sc * 0.6, centerY - sc * 1.4),               // 18 pinky_pip
    pt(centerX - s * sc * 0.6, centerY - sc * 1.8),               // 19 pinky_dip
    pt(centerX - s * sc * 0.6, centerY - sc * 2.1),               // 20 pinky_tip
  ];
}

// Fist hand pose
function fistHand(centerX, centerY, scale = 0.06, mirror = false) {
  const s = mirror ? -1 : 1;
  const sc = scale;
  return [
    pt(centerX, centerY),                                          // 0 wrist
    pt(centerX + s * sc * 0.5, centerY - sc * 0.3),               // 1
    pt(centerX + s * sc * 0.7, centerY - sc * 0.5),               // 2
    pt(centerX + s * sc * 0.6, centerY - sc * 0.2),               // 3
    pt(centerX + s * sc * 0.4, centerY - sc * 0.1),               // 4 thumb curled
    pt(centerX + s * sc * 0.3, centerY - sc * 0.9),               // 5
    pt(centerX + s * sc * 0.3, centerY - sc * 0.6),               // 6 curled
    pt(centerX + s * sc * 0.25, centerY - sc * 0.35),             // 7
    pt(centerX + s * sc * 0.2, centerY - sc * 0.2),               // 8 tip curled in
    pt(centerX, centerY - sc * 0.9),                              // 9
    pt(centerX, centerY - sc * 0.6),                              // 10
    pt(centerX - s * sc * 0.05, centerY - sc * 0.35),             // 11
    pt(centerX - s * sc * 0.05, centerY - sc * 0.2),              // 12
    pt(centerX - s * sc * 0.25, centerY - sc * 0.85),             // 13
    pt(centerX - s * sc * 0.25, centerY - sc * 0.55),             // 14
    pt(centerX - s * sc * 0.2, centerY - sc * 0.3),               // 15
    pt(centerX - s * sc * 0.15, centerY - sc * 0.2),              // 16
    pt(centerX - s * sc * 0.5, centerY - sc * 0.7),               // 17
    pt(centerX - s * sc * 0.5, centerY - sc * 0.45),              // 18
    pt(centerX - s * sc * 0.45, centerY - sc * 0.3),              // 19
    pt(centerX - s * sc * 0.4, centerY - sc * 0.2),               // 20
  ];
}

// Pointing hand (index finger extended)
function pointHand(centerX, centerY, scale = 0.06, mirror = false) {
  const hand = fistHand(centerX, centerY, scale, mirror);
  const s = mirror ? -1 : 1;
  const sc = scale;
  // Extend index finger
  hand[6] = pt(centerX + s * sc * 0.35, centerY - sc * 1.6);
  hand[7] = pt(centerX + s * sc * 0.35, centerY - sc * 2.1);
  hand[8] = pt(centerX + s * sc * 0.35, centerY - sc * 2.5);
  return hand;
}

// Flat hand (all fingers together, flat)
function flatHand(centerX, centerY, scale = 0.06, mirror = false) {
  const s = mirror ? -1 : 1;
  const sc = scale;
  return [
    pt(centerX, centerY),
    pt(centerX + s * sc * 0.5, centerY - sc * 0.3),
    pt(centerX + s * sc * 0.8, centerY - sc * 0.6),
    pt(centerX + s * sc * 0.6, centerY - sc * 0.8),
    pt(centerX + s * sc * 0.4, centerY - sc * 0.5),
    pt(centerX + s * sc * 0.2, centerY - sc * 1.0),
    pt(centerX + s * sc * 0.2, centerY - sc * 1.7),
    pt(centerX + s * sc * 0.2, centerY - sc * 2.2),
    pt(centerX + s * sc * 0.2, centerY - sc * 2.6),
    pt(centerX, centerY - sc * 1.0),
    pt(centerX, centerY - sc * 1.7),
    pt(centerX, centerY - sc * 2.3),
    pt(centerX, centerY - sc * 2.7),
    pt(centerX - s * sc * 0.2, centerY - sc * 0.95),
    pt(centerX - s * sc * 0.2, centerY - sc * 1.6),
    pt(centerX - s * sc * 0.2, centerY - sc * 2.1),
    pt(centerX - s * sc * 0.2, centerY - sc * 2.5),
    pt(centerX - s * sc * 0.4, centerY - sc * 0.85),
    pt(centerX - s * sc * 0.4, centerY - sc * 1.4),
    pt(centerX - s * sc * 0.4, centerY - sc * 1.8),
    pt(centerX - s * sc * 0.4, centerY - sc * 2.2),
  ];
}

// Simple face (68-point model, neutral)
function baseFace(noseX = 0.50, noseY = 0.15) {
  const f = [];
  const s = 0.035;
  // Jaw line (0-16)
  for (let i = 0; i <= 16; i++) {
    const angle = Math.PI * (i / 16);
    f.push(pt(noseX + Math.cos(Math.PI - angle) * s * 3, noseY + 0.02 + Math.sin(angle) * s * 3.5));
  }
  // Left eyebrow (17-21)
  for (let i = 0; i < 5; i++) {
    f.push(pt(noseX - s * 1.8 + i * s * 0.6, noseY - s * 1.5 - Math.sin(i / 4 * Math.PI) * s * 0.5));
  }
  // Right eyebrow (22-26)
  for (let i = 0; i < 5; i++) {
    f.push(pt(noseX + s * 0.6 + i * s * 0.6, noseY - s * 1.5 - Math.sin(i / 4 * Math.PI) * s * 0.5));
  }
  // Nose bridge (27-30)
  for (let i = 0; i < 4; i++) {
    f.push(pt(noseX, noseY - s * 0.8 + i * s * 0.7));
  }
  // Nose bottom (31-35)
  for (let i = 0; i < 5; i++) {
    f.push(pt(noseX - s * 0.6 + i * s * 0.3, noseY + s * 1.2));
  }
  // Left eye (36-41)
  const leX = noseX - s * 1.2, leY = noseY - s * 0.5;
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    f.push(pt(leX + Math.cos(a) * s * 0.6, leY + Math.sin(a) * s * 0.25));
  }
  // Right eye (42-47)
  const reX = noseX + s * 1.2, reY = noseY - s * 0.5;
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    f.push(pt(reX + Math.cos(a) * s * 0.6, reY + Math.sin(a) * s * 0.25));
  }
  // Mouth outer (48-59)
  const mY = noseY + s * 2.2;
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    f.push(pt(noseX + Math.cos(a) * s * 1.0, mY + Math.sin(a) * s * 0.4));
  }
  return f;
}

// ============================================
// Keyframe generator helpers
// ============================================

function makeFrame(bodyOverrides = {}, leftHandFn = null, rightHandFn = null, faceOverrides = null) {
  const body = baseBody();
  for (const [idx, point] of Object.entries(bodyOverrides)) {
    body[parseInt(idx)] = point;
  }
  // Calculate hand positions based on wrist positions
  const lWrist = body[15];
  const rWrist = body[16];
  return {
    body,
    leftHand: leftHandFn ? leftHandFn(lWrist.x, lWrist.y) : openHand(lWrist.x, lWrist.y, 0.04, false),
    rightHand: rightHandFn ? rightHandFn(rWrist.x, rWrist.y) : openHand(rWrist.x, rWrist.y, 0.04, true),
    face: faceOverrides || baseFace(),
  };
}

// Generate intermediate frames between keyframes
function interpolateKeyframes(keyframes, framesPerTransition = 8) {
  if (keyframes.length === 0) return [];
  if (keyframes.length === 1) {
    // Hold single frame for a bit
    return Array(framesPerTransition).fill(keyframes[0]);
  }

  const result = [];
  for (let k = 0; k < keyframes.length - 1; k++) {
    for (let f = 0; f < framesPerTransition; f++) {
      const t = f / framesPerTransition;
      result.push({
        body: lerpLandmarks(keyframes[k].body, keyframes[k + 1].body, t),
        leftHand: lerpLandmarks(keyframes[k].leftHand, keyframes[k + 1].leftHand, t),
        rightHand: lerpLandmarks(keyframes[k].rightHand, keyframes[k + 1].rightHand, t),
        face: keyframes[k].face && keyframes[k + 1].face
          ? lerpLandmarks(keyframes[k].face, keyframes[k + 1].face, t)
          : (keyframes[k].face || keyframes[k + 1].face || null),
      });
    }
  }
  // Add final keyframe
  result.push(keyframes[keyframes.length - 1]);
  return result;
}

function lerpLandmarks(arr1, arr2, t) {
  if (!arr1 || !arr2) return arr1 || arr2 || [];
  const len = Math.max(arr1.length, arr2.length);
  const result = [];
  for (let i = 0; i < len; i++) {
    const a = arr1[i], b = arr2[i];
    if (!a || !b) { result.push(a || b || null); continue; }
    result.push({
      x: a.x + (b.x - a.x) * t,
      y: a.y + (b.y - a.y) * t,
      z: (a.z || 0) + ((b.z || 0) - (a.z || 0)) * t,
      c: (a.c || 1) + ((b.c || 1) - (a.c || 1)) * t,
    });
  }
  return result;
}

// ============================================
// Sign Language Pose Definitions
// ============================================

function createHelloSign() {
  // Hello: Open right hand waves side to side near head
  const kf1 = makeFrame(
    { 14: pt(0.72, 0.18), 16: pt(0.78, 0.10) },
    null,
    (x, y) => openHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.68, 0.16), 16: pt(0.82, 0.08) },
    null,
    (x, y) => openHand(x, y, 0.04, true)
  );
  const kf3 = makeFrame(
    { 14: pt(0.72, 0.18), 16: pt(0.75, 0.10) },
    null,
    (x, y) => openHand(x, y, 0.04, true)
  );
  const kf4 = makeFrame(
    { 14: pt(0.68, 0.16), 16: pt(0.82, 0.08) },
    null,
    (x, y) => openHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf3, kf4, kf1], 10);
}

function createThankYouSign() {
  // Thank you: Flat hand touches chin then moves forward/down
  const kf1 = makeFrame(
    { 14: pt(0.55, 0.16), 16: pt(0.52, 0.18) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.60, 0.28), 16: pt(0.62, 0.35) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf3 = makeFrame(
    { 14: pt(0.62, 0.35), 16: pt(0.65, 0.42) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf1, kf2, kf3], 12);
}

function createYesSign() {
  // Yes: Fist nods up and down (like head nodding)
  const kf1 = makeFrame(
    { 14: pt(0.62, 0.30), 16: pt(0.62, 0.32) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.62, 0.28), 16: pt(0.62, 0.28) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  const kf3 = makeFrame(
    { 14: pt(0.62, 0.35), 16: pt(0.62, 0.38) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf3, kf2, kf3, kf1], 8);
}

function createNoSign() {
  // No: Index and middle fingers snap closed to thumb
  const kf1 = makeFrame(
    { 14: pt(0.62, 0.28), 16: pt(0.62, 0.30) },
    null,
    (x, y) => {
      const h = openHand(x, y, 0.04, true);
      // Only index and middle extended
      h[15] = pt(x - 0.01, y + 0.02); h[16] = pt(x - 0.01, y + 0.03);
      h[19] = pt(x - 0.02, y + 0.02); h[20] = pt(x - 0.02, y + 0.03);
      return h;
    }
  );
  const kf2 = makeFrame(
    { 14: pt(0.62, 0.28), 16: pt(0.62, 0.30) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

function createPleaseSign() {
  // Please: Flat hand circles on chest
  const kf1 = makeFrame(
    { 14: pt(0.55, 0.32), 16: pt(0.50, 0.34) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.52, 0.36), 16: pt(0.48, 0.38) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf3 = makeFrame(
    { 14: pt(0.55, 0.40), 16: pt(0.52, 0.42) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf4 = makeFrame(
    { 14: pt(0.58, 0.36), 16: pt(0.55, 0.38) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf3, kf4, kf1], 8);
}

function createHelpSign() {
  // Help: Right fist on left flat palm, both move up
  const kf1 = makeFrame(
    { 13: pt(0.38, 0.42), 15: pt(0.42, 0.42), 14: pt(0.50, 0.44), 16: pt(0.46, 0.44) },
    (x, y) => flatHand(x, y, 0.04, false),
    (x, y) => fistHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.38, 0.32), 15: pt(0.42, 0.32), 14: pt(0.50, 0.34), 16: pt(0.46, 0.34) },
    (x, y) => flatHand(x, y, 0.04, false),
    (x, y) => fistHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1], 12);
}

function createLoveSign() {
  // I Love You: ILY handshape (thumb + index + pinky extended)
  const kf1 = makeFrame(
    { 14: pt(0.62, 0.28), 16: pt(0.62, 0.26) },
    null,
    (x, y) => {
      const h = fistHand(x, y, 0.05, true);
      // Extend thumb
      h[3] = pt(x + 0.04, y - 0.03);
      h[4] = pt(x + 0.06, y - 0.05);
      // Extend index
      h[6] = pt(x + 0.01, y - 0.08);
      h[7] = pt(x + 0.01, y - 0.10);
      h[8] = pt(x + 0.01, y - 0.12);
      // Extend pinky
      h[18] = pt(x - 0.03, y - 0.06);
      h[19] = pt(x - 0.03, y - 0.08);
      h[20] = pt(x - 0.03, y - 0.10);
      return h;
    }
  );
  // Hold and sway slightly
  const kf2 = makeFrame(
    { 14: pt(0.63, 0.26), 16: pt(0.64, 0.24) },
    null,
    (x, y) => {
      const h = fistHand(x, y, 0.05, true);
      h[3] = pt(x + 0.04, y - 0.03);
      h[4] = pt(x + 0.06, y - 0.05);
      h[6] = pt(x + 0.01, y - 0.08);
      h[7] = pt(x + 0.01, y - 0.10);
      h[8] = pt(x + 0.01, y - 0.12);
      h[18] = pt(x - 0.03, y - 0.06);
      h[19] = pt(x - 0.03, y - 0.08);
      h[20] = pt(x - 0.03, y - 0.10);
      return h;
    }
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 10);
}

function createGoodSign() {
  // Good / Thumbs up: Right hand thumbs up from chin forward
  const kf1 = makeFrame(
    { 14: pt(0.55, 0.20), 16: pt(0.52, 0.20) },
    null,
    (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      h[3] = pt(x, y - 0.05);
      h[4] = pt(x, y - 0.08);
      return h;
    }
  );
  const kf2 = makeFrame(
    { 14: pt(0.58, 0.30), 16: pt(0.58, 0.34) },
    null,
    (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      h[3] = pt(x, y - 0.05);
      h[4] = pt(x, y - 0.08);
      return h;
    }
  );
  return interpolateKeyframes([kf1, kf1, kf2], 10);
}

function createBadSign() {
  // Bad: Open hand from chin, flips down
  const kf1 = makeFrame(
    { 14: pt(0.55, 0.18), 16: pt(0.52, 0.18) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.58, 0.38), 16: pt(0.60, 0.45) },
    null,
    (x, y) => flatHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf1, kf2], 10);
}

function createEatSign() {
  // Eat: Fingers bunched together move to mouth repeatedly
  const kf1 = makeFrame(
    { 14: pt(0.55, 0.20), 16: pt(0.52, 0.16) },
    null,
    (x, y) => fistHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.58, 0.28), 16: pt(0.58, 0.30) },
    null,
    (x, y) => fistHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2, kf1], 8);
}

function createDrinkSign() {
  // Drink: C-hand tilts towards mouth
  const kf1 = makeFrame(
    { 14: pt(0.58, 0.25), 16: pt(0.55, 0.25) },
    null,
    (x, y) => {
      const h = openHand(x, y, 0.035, true);
      // Curl into C shape
      h[8] = pt(x + 0.02, y - 0.06);
      h[12] = pt(x + 0.015, y - 0.065);
      h[16] = pt(x + 0.01, y - 0.055);
      h[20] = pt(x + 0.005, y - 0.045);
      return h;
    }
  );
  const kf2 = makeFrame(
    { 14: pt(0.55, 0.18), 16: pt(0.52, 0.16) },
    null,
    (x, y) => {
      const h = openHand(x, y, 0.035, true);
      h[8] = pt(x + 0.02, y - 0.06);
      h[12] = pt(x + 0.015, y - 0.065);
      h[16] = pt(x + 0.01, y - 0.055);
      h[20] = pt(x + 0.005, y - 0.045);
      return h;
    }
  );
  return interpolateKeyframes([kf1, kf2, kf1], 10);
}

function createWaterSign() {
  // Water: W handshape taps chin
  const kf1 = makeFrame(
    { 14: pt(0.55, 0.18), 16: pt(0.52, 0.17) },
    null,
    (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      // Extend index, middle, ring = W
      h[6] = pt(x + 0.01, y - 0.06); h[7] = pt(x + 0.01, y - 0.08); h[8] = pt(x + 0.01, y - 0.10);
      h[10] = pt(x, y - 0.06); h[11] = pt(x, y - 0.09); h[12] = pt(x, y - 0.11);
      h[14] = pt(x - 0.01, y - 0.06); h[15] = pt(x - 0.01, y - 0.08); h[16] = pt(x - 0.01, y - 0.10);
      return h;
    }
  );
  const kf2 = makeFrame(
    { 14: pt(0.55, 0.20), 16: pt(0.52, 0.20) },
    null,
    (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      h[6] = pt(x + 0.01, y - 0.06); h[7] = pt(x + 0.01, y - 0.08); h[8] = pt(x + 0.01, y - 0.10);
      h[10] = pt(x, y - 0.06); h[11] = pt(x, y - 0.09); h[12] = pt(x, y - 0.11);
      h[14] = pt(x - 0.01, y - 0.06); h[15] = pt(x - 0.01, y - 0.08); h[16] = pt(x - 0.01, y - 0.10);
      return h;
    }
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

function createSorrySign() {
  // Sorry: Fist circles on chest
  const kf1 = makeFrame(
    { 14: pt(0.52, 0.34), 16: pt(0.48, 0.36) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.50, 0.38), 16: pt(0.46, 0.40) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  const kf3 = makeFrame(
    { 14: pt(0.54, 0.40), 16: pt(0.52, 0.42) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  const kf4 = makeFrame(
    { 14: pt(0.56, 0.36), 16: pt(0.54, 0.38) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf3, kf4, kf1], 8);
}

function createFriendSign() {
  // Friend: Interlocking index fingers
  const kf1 = makeFrame(
    { 13: pt(0.42, 0.38), 15: pt(0.46, 0.38), 14: pt(0.58, 0.38), 16: pt(0.54, 0.38) },
    (x, y) => pointHand(x, y, 0.035, false),
    (x, y) => pointHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.42, 0.38), 15: pt(0.48, 0.38), 14: pt(0.58, 0.38), 16: pt(0.52, 0.38) },
    (x, y) => pointHand(x, y, 0.035, false),
    (x, y) => pointHand(x, y, 0.035, true)
  );
  // Flip and interlock again
  const kf3 = makeFrame(
    { 13: pt(0.42, 0.40), 15: pt(0.46, 0.40), 14: pt(0.58, 0.40), 16: pt(0.54, 0.40) },
    (x, y) => pointHand(x, y, 0.035, false),
    (x, y) => pointHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf3, kf2, kf1], 8);
}

function createFamilySign() {
  // Family: Both F handshapes circle forward from body
  const kf1 = makeFrame(
    { 13: pt(0.38, 0.32), 15: pt(0.40, 0.34), 14: pt(0.62, 0.32), 16: pt(0.60, 0.34) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.38, 0.34), 15: pt(0.42, 0.36), 14: pt(0.62, 0.34), 16: pt(0.58, 0.36) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  const kf3 = makeFrame(
    { 13: pt(0.40, 0.36), 15: pt(0.44, 0.36), 14: pt(0.60, 0.36), 16: pt(0.56, 0.36) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf3, kf1], 10);
}

function createStopSign() {
  // Stop: Right flat hand chops down on left flat palm
  const kf1 = makeFrame(
    { 13: pt(0.40, 0.38), 15: pt(0.45, 0.38), 14: pt(0.60, 0.22), 16: pt(0.52, 0.22) },
    (x, y) => flatHand(x, y, 0.04, false),
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.40, 0.38), 15: pt(0.45, 0.38), 14: pt(0.55, 0.36), 16: pt(0.48, 0.38) },
    (x, y) => flatHand(x, y, 0.04, false),
    (x, y) => flatHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1], 10);
}

function createGoSign() {
  // Go: Both index fingers point and move forward
  const kf1 = makeFrame(
    { 13: pt(0.38, 0.38), 15: pt(0.40, 0.40), 14: pt(0.62, 0.38), 16: pt(0.60, 0.40) },
    (x, y) => pointHand(x, y, 0.035, false),
    (x, y) => pointHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.38, 0.32), 15: pt(0.42, 0.32), 14: pt(0.62, 0.32), 16: pt(0.58, 0.32) },
    (x, y) => pointHand(x, y, 0.035, false),
    (x, y) => pointHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2], 12);
}

function createComeSign() {
  // Come: Index finger beckons toward self
  const kf1 = makeFrame(
    { 14: pt(0.62, 0.32), 16: pt(0.60, 0.36) },
    null,
    (x, y) => pointHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.58, 0.36), 16: pt(0.54, 0.40) },
    null,
    (x, y) => pointHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

function createISign() {
  // I: Point to self with index finger
  const kf1 = makeFrame(
    { 14: pt(0.55, 0.36), 16: pt(0.50, 0.38) },
    null,
    (x, y) => pointHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.53, 0.34), 16: pt(0.50, 0.36) },
    null,
    (x, y) => pointHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1], 10);
}

function createYouSign() {
  // You: Point forward with index finger
  const kf1 = makeFrame(
    { 14: pt(0.62, 0.32), 16: pt(0.65, 0.34) },
    null,
    (x, y) => pointHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.64, 0.30), 16: pt(0.68, 0.30) },
    null,
    (x, y) => pointHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2], 10);
}

function createWhatSign() {
  // What: Both open hands palms up, shake side to side
  const kf1 = makeFrame(
    { 13: pt(0.35, 0.40), 15: pt(0.38, 0.42), 14: pt(0.65, 0.40), 16: pt(0.62, 0.42) },
    (x, y) => openHand(x, y, 0.035, false),
    (x, y) => openHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.32, 0.40), 15: pt(0.35, 0.42), 14: pt(0.68, 0.40), 16: pt(0.65, 0.42) },
    (x, y) => openHand(x, y, 0.035, false),
    (x, y) => openHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

function createWhereSign() {
  // Where: Index finger waggles side to side
  const kf1 = makeFrame(
    { 14: pt(0.60, 0.30), 16: pt(0.58, 0.30) },
    null,
    (x, y) => pointHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.65, 0.30), 16: pt(0.64, 0.30) },
    null,
    (x, y) => pointHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2, kf1], 6);
}

function createHowSign() {
  // How: Both fists together, roll outward opening hands
  const kf1 = makeFrame(
    { 13: pt(0.42, 0.36), 15: pt(0.46, 0.38), 14: pt(0.58, 0.36), 16: pt(0.54, 0.38) },
    (x, y) => fistHand(x, y, 0.035, false),
    (x, y) => fistHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.38, 0.38), 15: pt(0.42, 0.42), 14: pt(0.62, 0.38), 16: pt(0.58, 0.42) },
    (x, y) => openHand(x, y, 0.035, false),
    (x, y) => openHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2], 12);
}

function createWelcomeSign() {
  // Welcome: Open hand sweeps inward
  const kf1 = makeFrame(
    { 14: pt(0.72, 0.30), 16: pt(0.75, 0.32) },
    null,
    (x, y) => openHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.58, 0.36), 16: pt(0.52, 0.38) },
    null,
    (x, y) => openHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2], 12);
}

function createGoodbyeSign() {
  // Goodbye: Open hand waves (fingers open close)
  const kf1 = makeFrame(
    { 14: pt(0.68, 0.18), 16: pt(0.72, 0.14) },
    null,
    (x, y) => openHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.68, 0.18), 16: pt(0.72, 0.14) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2, kf1], 8);
}

function createMorningSign() {
  // Morning: Left arm in crook, right flat hand rises like sun
  const kf1 = makeFrame(
    { 13: pt(0.38, 0.42), 15: pt(0.42, 0.38), 14: pt(0.58, 0.42), 16: pt(0.55, 0.42) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.38, 0.42), 15: pt(0.42, 0.38), 14: pt(0.58, 0.30), 16: pt(0.55, 0.26) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2], 12);
}

function createNightSign() {
  // Night: Dominant wrist drops over non-dominant hand (sun setting)
  const kf1 = makeFrame(
    { 13: pt(0.38, 0.38), 15: pt(0.42, 0.38), 14: pt(0.58, 0.28), 16: pt(0.55, 0.26) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.38, 0.38), 15: pt(0.42, 0.38), 14: pt(0.58, 0.40), 16: pt(0.52, 0.42) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2], 12);
}

function createHappySign() {
  // Happy: Both flat hands brush up on chest repeatedly
  const kf1 = makeFrame(
    { 13: pt(0.42, 0.40), 15: pt(0.45, 0.42), 14: pt(0.58, 0.40), 16: pt(0.55, 0.42) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.42, 0.32), 15: pt(0.45, 0.34), 14: pt(0.58, 0.32), 16: pt(0.55, 0.34) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

function createSadSign() {
  // Sad: Both open hands move down in front of face
  const kf1 = makeFrame(
    { 13: pt(0.42, 0.20), 15: pt(0.44, 0.18), 14: pt(0.58, 0.20), 16: pt(0.56, 0.18) },
    (x, y) => openHand(x, y, 0.035, false),
    (x, y) => openHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.42, 0.35), 15: pt(0.44, 0.38), 14: pt(0.58, 0.35), 16: pt(0.56, 0.38) },
    (x, y) => openHand(x, y, 0.035, false),
    (x, y) => openHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2], 12);
}

function createSchoolSign() {
  // School: Clap hands together twice
  const kf1 = makeFrame(
    { 13: pt(0.40, 0.36), 15: pt(0.44, 0.38), 14: pt(0.60, 0.36), 16: pt(0.56, 0.38) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.42, 0.36), 15: pt(0.48, 0.38), 14: pt(0.58, 0.36), 16: pt(0.52, 0.38) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2, kf1], 8);
}

function createWorkSign() {
  // Work: Right fist taps left fist twice
  const kf1 = makeFrame(
    { 13: pt(0.42, 0.38), 15: pt(0.44, 0.40), 14: pt(0.58, 0.32), 16: pt(0.50, 0.34) },
    (x, y) => fistHand(x, y, 0.035, false),
    (x, y) => fistHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.42, 0.38), 15: pt(0.44, 0.40), 14: pt(0.55, 0.38), 16: pt(0.48, 0.40) },
    (x, y) => fistHand(x, y, 0.035, false),
    (x, y) => fistHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

function createHomeSign() {
  // Home: Bunched fingertips touch cheek then jaw
  const kf1 = makeFrame(
    { 14: pt(0.55, 0.16), 16: pt(0.53, 0.14) },
    null,
    (x, y) => fistHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.56, 0.20), 16: pt(0.54, 0.20) },
    null,
    (x, y) => fistHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1], 10);
}

function createWantSign() {
  // Want: Both clawed hands pull toward body
  const kf1 = makeFrame(
    { 13: pt(0.38, 0.35), 15: pt(0.40, 0.38), 14: pt(0.62, 0.35), 16: pt(0.60, 0.38) },
    (x, y) => openHand(x, y, 0.04, false),
    (x, y) => openHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.42, 0.38), 15: pt(0.45, 0.42), 14: pt(0.58, 0.38), 16: pt(0.55, 0.42) },
    (x, y) => fistHand(x, y, 0.04, false),
    (x, y) => fistHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2], 12);
}

function createNameSign() {
  // Name: Two H-fingers tap each other
  const kf1 = makeFrame(
    { 13: pt(0.42, 0.34), 15: pt(0.46, 0.36), 14: pt(0.58, 0.34), 16: pt(0.54, 0.36) },
    (x, y) => pointHand(x, y, 0.035, false),
    (x, y) => pointHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.42, 0.34), 15: pt(0.48, 0.36), 14: pt(0.58, 0.34), 16: pt(0.52, 0.36) },
    (x, y) => pointHand(x, y, 0.035, false),
    (x, y) => pointHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

function createUnderstandSign() {
  // Understand: Fist near forehead, index finger flicks up
  const kf1 = makeFrame(
    { 14: pt(0.58, 0.14), 16: pt(0.56, 0.14) },
    null,
    (x, y) => fistHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.58, 0.14), 16: pt(0.56, 0.14) },
    null,
    (x, y) => pointHand(x, y, 0.04, true)
  );
  return interpolateKeyframes([kf1, kf2], 10);
}

function createPeaceSign() {
  // Peace: V sign raised
  const kf1 = makeFrame(
    { 14: pt(0.62, 0.24), 16: pt(0.62, 0.22) },
    null,
    (x, y) => {
      const h = fistHand(x, y, 0.05, true);
      h[6] = pt(x + 0.01, y - 0.08); h[7] = pt(x + 0.015, y - 0.10); h[8] = pt(x + 0.02, y - 0.12);
      h[10] = pt(x - 0.01, y - 0.08); h[11] = pt(x - 0.015, y - 0.10); h[12] = pt(x - 0.02, y - 0.12);
      return h;
    }
  );
  return interpolateKeyframes([kf1, kf1], 12);
}

function createWaitSign() {
  // Wait: Both open hands palms up, wiggle fingers
  const kf1 = makeFrame(
    { 13: pt(0.38, 0.40), 15: pt(0.40, 0.42), 14: pt(0.62, 0.40), 16: pt(0.60, 0.42) },
    (x, y) => openHand(x, y, 0.04, false),
    (x, y) => openHand(x, y, 0.04, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.38, 0.40), 15: pt(0.40, 0.44), 14: pt(0.62, 0.40), 16: pt(0.60, 0.44) },
    (x, y) => {
      const h = openHand(x, y, 0.04, false);
      h[8] = pt(h[8].x, h[8].y + 0.01); h[12] = pt(h[12].x, h[12].y - 0.01);
      return h;
    },
    (x, y) => {
      const h = openHand(x, y, 0.04, true);
      h[8] = pt(h[8].x, h[8].y - 0.01); h[12] = pt(h[12].x, h[12].y + 0.01);
      return h;
    }
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2, kf1], 6);
}

function createMoneySign() {
  // Money: Right flat hand taps left palm twice
  const kf1 = makeFrame(
    { 13: pt(0.40, 0.38), 15: pt(0.44, 0.40), 14: pt(0.58, 0.32), 16: pt(0.50, 0.34) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.40, 0.38), 15: pt(0.44, 0.40), 14: pt(0.55, 0.38), 16: pt(0.48, 0.40) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

function createTimeSign() {
  // Time: Point to wrist (like checking watch)
  const kf1 = makeFrame(
    { 14: pt(0.45, 0.38), 16: pt(0.38, 0.56) },
    null,
    (x, y) => pointHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 14: pt(0.44, 0.40), 16: pt(0.37, 0.56) },
    null,
    (x, y) => pointHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1], 10);
}

function createDoctorSign() {
  // Doctor: Right hand taps left wrist (pulse)
  const kf1 = makeFrame(
    { 13: pt(0.40, 0.42), 15: pt(0.42, 0.48), 14: pt(0.52, 0.42), 16: pt(0.44, 0.46) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.40, 0.42), 15: pt(0.42, 0.48), 14: pt(0.54, 0.40), 16: pt(0.46, 0.44) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1, kf2], 8);
}

// Generic sign for words without specific animations
function createGenericSign(word) {
  // Spell-like: Both hands gesture outward
  const kf1 = makeFrame(
    { 13: pt(0.40, 0.36), 15: pt(0.42, 0.40), 14: pt(0.60, 0.36), 16: pt(0.58, 0.40) },
    (x, y) => flatHand(x, y, 0.035, false),
    (x, y) => flatHand(x, y, 0.035, true)
  );
  const kf2 = makeFrame(
    { 13: pt(0.36, 0.34), 15: pt(0.38, 0.36), 14: pt(0.64, 0.34), 16: pt(0.62, 0.36) },
    (x, y) => openHand(x, y, 0.035, false),
    (x, y) => openHand(x, y, 0.035, true)
  );
  return interpolateKeyframes([kf1, kf2, kf1], 10);
}

// ============================================
// Fingerspelling Alphabet Poses (ASL-like)
// ============================================

function createLetterPose(letter) {
  // Each letter is a single held pose (right hand near shoulder)
  const bodyMods = { 14: pt(0.62, 0.24), 16: pt(0.62, 0.22) };

  const handFns = {
    a: (x, y) => fistHand(x, y, 0.045, true),
    b: (x, y) => flatHand(x, y, 0.045, true),
    c: (x, y) => {
      const h = openHand(x, y, 0.04, true);
      // Curl into C
      h[4] = pt(x + 0.03, y - 0.04);
      h[8] = pt(x + 0.025, y - 0.08);
      h[12] = pt(x + 0.02, y - 0.085);
      h[16] = pt(x + 0.015, y - 0.07);
      h[20] = pt(x + 0.01, y - 0.055);
      return h;
    },
    d: (x, y) => pointHand(x, y, 0.045, true),
    e: (x, y) => {
      const h = fistHand(x, y, 0.045, true);
      // All fingertips curled, tips touching thumb
      return h;
    },
    f: (x, y) => {
      const h = openHand(x, y, 0.04, true);
      // Index and thumb form circle
      h[4] = pt(x + 0.01, y - 0.06);
      h[8] = pt(x + 0.015, y - 0.055);
      return h;
    },
    g: (x, y) => pointHand(x, y, 0.045, true),
    h: (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      // Index and middle extended sideways
      h[6] = pt(x + 0.02, y - 0.06); h[7] = pt(x + 0.03, y - 0.08); h[8] = pt(x + 0.04, y - 0.10);
      h[10] = pt(x + 0.01, y - 0.06); h[11] = pt(x + 0.015, y - 0.08); h[12] = pt(x + 0.02, y - 0.10);
      return h;
    },
    i: (x, y) => {
      const h = fistHand(x, y, 0.045, true);
      // Pinky extended
      h[18] = pt(x - 0.02, y - 0.05); h[19] = pt(x - 0.02, y - 0.07); h[20] = pt(x - 0.02, y - 0.09);
      return h;
    },
    j: (x, y) => {
      const h = fistHand(x, y, 0.045, true);
      h[18] = pt(x - 0.02, y - 0.05); h[19] = pt(x - 0.02, y - 0.07); h[20] = pt(x - 0.02, y - 0.09);
      return h;
    },
    k: (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      h[6] = pt(x + 0.01, y - 0.07); h[7] = pt(x + 0.01, y - 0.09); h[8] = pt(x + 0.01, y - 0.11);
      h[10] = pt(x - 0.01, y - 0.07); h[11] = pt(x - 0.01, y - 0.09); h[12] = pt(x - 0.01, y - 0.11);
      h[3] = pt(x + 0.02, y - 0.05); h[4] = pt(x + 0.03, y - 0.07);
      return h;
    },
    l: (x, y) => {
      const h = fistHand(x, y, 0.045, true);
      h[6] = pt(x + 0.01, y - 0.07); h[7] = pt(x + 0.01, y - 0.09); h[8] = pt(x + 0.01, y - 0.11);
      h[3] = pt(x + 0.04, y - 0.02); h[4] = pt(x + 0.06, y - 0.02);
      return h;
    },
    m: (x, y) => fistHand(x, y, 0.045, true),
    n: (x, y) => fistHand(x, y, 0.045, true),
    o: (x, y) => {
      const h = openHand(x, y, 0.04, true);
      // All fingers form O
      h[4] = pt(x + 0.01, y - 0.04);
      h[8] = pt(x + 0.012, y - 0.05);
      h[12] = pt(x + 0.008, y - 0.052);
      h[16] = pt(x + 0.005, y - 0.045);
      h[20] = pt(x, y - 0.04);
      return h;
    },
    p: (x, y) => pointHand(x, y, 0.045, true),
    q: (x, y) => pointHand(x, y, 0.045, true),
    r: (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      // Index and middle crossed
      h[6] = pt(x, y - 0.06); h[7] = pt(x - 0.005, y - 0.09); h[8] = pt(x - 0.01, y - 0.11);
      h[10] = pt(x + 0.005, y - 0.06); h[11] = pt(x + 0.005, y - 0.09); h[12] = pt(x, y - 0.11);
      return h;
    },
    s: (x, y) => fistHand(x, y, 0.045, true),
    t: (x, y) => fistHand(x, y, 0.045, true),
    u: (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      h[6] = pt(x + 0.008, y - 0.07); h[7] = pt(x + 0.008, y - 0.09); h[8] = pt(x + 0.008, y - 0.11);
      h[10] = pt(x - 0.008, y - 0.07); h[11] = pt(x - 0.008, y - 0.09); h[12] = pt(x - 0.008, y - 0.11);
      return h;
    },
    v: (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      h[6] = pt(x + 0.015, y - 0.07); h[7] = pt(x + 0.02, y - 0.09); h[8] = pt(x + 0.025, y - 0.11);
      h[10] = pt(x - 0.015, y - 0.07); h[11] = pt(x - 0.02, y - 0.09); h[12] = pt(x - 0.025, y - 0.11);
      return h;
    },
    w: (x, y) => {
      const h = fistHand(x, y, 0.04, true);
      h[6] = pt(x + 0.015, y - 0.07); h[7] = pt(x + 0.015, y - 0.09); h[8] = pt(x + 0.015, y - 0.11);
      h[10] = pt(x, y - 0.07); h[11] = pt(x, y - 0.09); h[12] = pt(x, y - 0.11);
      h[14] = pt(x - 0.015, y - 0.07); h[15] = pt(x - 0.015, y - 0.09); h[16] = pt(x - 0.015, y - 0.11);
      return h;
    },
    x: (x, y) => {
      const h = fistHand(x, y, 0.045, true);
      // Index hooked
      h[6] = pt(x + 0.01, y - 0.05); h[7] = pt(x + 0.005, y - 0.04); h[8] = pt(x, y - 0.035);
      return h;
    },
    y: (x, y) => {
      const h = fistHand(x, y, 0.045, true);
      // Thumb and pinky extended
      h[3] = pt(x + 0.03, y - 0.02); h[4] = pt(x + 0.05, y - 0.02);
      h[18] = pt(x - 0.02, y - 0.05); h[19] = pt(x - 0.02, y - 0.07); h[20] = pt(x - 0.02, y - 0.09);
      return h;
    },
    z: (x, y) => pointHand(x, y, 0.045, true),
  };

  const handFn = handFns[letter] || ((x, y) => fistHand(x, y, 0.045, true));
  const kf = makeFrame(bodyMods, null, handFn);
  // Hold the letter pose
  return Array(16).fill(kf);
}

function createNumberPose(num) {
  const bodyMods = { 14: pt(0.62, 0.26), 16: pt(0.62, 0.24) };

  const handFn = (x, y) => {
    const h = fistHand(x, y, 0.045, true);
    // Extend appropriate number of fingers
    const n = parseInt(num);
    if (n >= 1) { h[6] = pt(x + 0.01, y - 0.07); h[7] = pt(x + 0.01, y - 0.09); h[8] = pt(x + 0.01, y - 0.11); }
    if (n >= 2) { h[10] = pt(x, y - 0.07); h[11] = pt(x, y - 0.09); h[12] = pt(x, y - 0.11); }
    if (n >= 3) { h[14] = pt(x - 0.01, y - 0.07); h[15] = pt(x - 0.01, y - 0.09); h[16] = pt(x - 0.01, y - 0.11); }
    if (n >= 4) { h[18] = pt(x - 0.02, y - 0.06); h[19] = pt(x - 0.02, y - 0.08); h[20] = pt(x - 0.02, y - 0.10); }
    if (n >= 5) { h[3] = pt(x + 0.03, y - 0.03); h[4] = pt(x + 0.05, y - 0.04); }
    return h;
  };

  const kf = makeFrame(bodyMods, null, handFn);
  return Array(16).fill(kf);
}

// ============================================
// Main sign pose registry
// ============================================

const SIGN_POSES = {
  hello:      { frames: null, fps: 24, duration: 2000, generator: createHelloSign },
  thank_you:  { frames: null, fps: 24, duration: 2500, generator: createThankYouSign },
  yes:        { frames: null, fps: 24, duration: 1500, generator: createYesSign },
  no:         { frames: null, fps: 24, duration: 1500, generator: createNoSign },
  please:     { frames: null, fps: 24, duration: 2000, generator: createPleaseSign },
  help:       { frames: null, fps: 24, duration: 2000, generator: createHelpSign },
  eat:        { frames: null, fps: 24, duration: 1800, generator: createEatSign },
  drink:      { frames: null, fps: 24, duration: 1800, generator: createDrinkSign },
  water:      { frames: null, fps: 24, duration: 1500, generator: createWaterSign },
  food:       { frames: null, fps: 24, duration: 1800, generator: createEatSign },
  good:       { frames: null, fps: 24, duration: 1500, generator: createGoodSign },
  bad:        { frames: null, fps: 24, duration: 1500, generator: createBadSign },
  morning:    { frames: null, fps: 24, duration: 2000, generator: createMorningSign },
  night:      { frames: null, fps: 24, duration: 2000, generator: createNightSign },
  sorry:      { frames: null, fps: 24, duration: 2000, generator: createSorrySign },
  welcome:    { frames: null, fps: 24, duration: 2200, generator: createWelcomeSign },
  goodbye:    { frames: null, fps: 24, duration: 2000, generator: createGoodbyeSign },
  love:       { frames: null, fps: 24, duration: 2000, generator: createLoveSign },
  friend:     { frames: null, fps: 24, duration: 2200, generator: createFriendSign },
  family:     { frames: null, fps: 24, duration: 2500, generator: createFamilySign },
  school:     { frames: null, fps: 24, duration: 2000, generator: createSchoolSign },
  work:       { frames: null, fps: 24, duration: 1800, generator: createWorkSign },
  home:       { frames: null, fps: 24, duration: 1800, generator: createHomeSign },
  go:         { frames: null, fps: 24, duration: 1500, generator: createGoSign },
  come:       { frames: null, fps: 24, duration: 1500, generator: createComeSign },
  stop:       { frames: null, fps: 24, duration: 1500, generator: createStopSign },
  want:       { frames: null, fps: 24, duration: 1800, generator: createWantSign },
  need:       { frames: null, fps: 24, duration: 1800, generator: createWantSign },
  understand: { frames: null, fps: 24, duration: 2500, generator: createUnderstandSign },
  name:       { frames: null, fps: 24, duration: 1800, generator: createNameSign },
  how:        { frames: null, fps: 24, duration: 1500, generator: createHowSign },
  what:       { frames: null, fps: 24, duration: 1500, generator: createWhatSign },
  where:      { frames: null, fps: 24, duration: 1500, generator: createWhereSign },
  when:       { frames: null, fps: 24, duration: 1500, generator: createWhereSign },
  who:        { frames: null, fps: 24, duration: 1500, generator: createWhatSign },
  why:        { frames: null, fps: 24, duration: 1500, generator: createWhatSign },
  i:          { frames: null, fps: 24, duration: 1200, generator: createISign },
  you:        { frames: null, fps: 24, duration: 1200, generator: createYouSign },
  he:         { frames: null, fps: 24, duration: 1200, generator: createYouSign },
  she:        { frames: null, fps: 24, duration: 1200, generator: createYouSign },
  we:         { frames: null, fps: 24, duration: 1500, generator: createWhatSign },
  they:       { frames: null, fps: 24, duration: 1500, generator: createWhatSign },
  happy:      { frames: null, fps: 24, duration: 2000, generator: createHappySign },
  sad:        { frames: null, fps: 24, duration: 2000, generator: createSadSign },
  angry:      { frames: null, fps: 24, duration: 2000, generator: createSadSign },
  tired:      { frames: null, fps: 24, duration: 2000, generator: createSadSign },
  sick:       { frames: null, fps: 24, duration: 2000, generator: createBadSign },
  doctor:     { frames: null, fps: 24, duration: 2200, generator: createDoctorSign },
  hospital:   { frames: null, fps: 24, duration: 2500, generator: createDoctorSign },
  money:      { frames: null, fps: 24, duration: 1800, generator: createMoneySign },
  time:       { frames: null, fps: 24, duration: 1500, generator: createTimeSign },
  today:      { frames: null, fps: 24, duration: 1800, generator: createTimeSign },
  tomorrow:   { frames: null, fps: 24, duration: 2000, generator: createGoSign },
  yesterday:  { frames: null, fps: 24, duration: 2000, generator: createComeSign },
  peace:      { frames: null, fps: 24, duration: 1500, generator: createPeaceSign },
  wait:       { frames: null, fps: 24, duration: 1800, generator: createWaitSign },
  promise:    { frames: null, fps: 24, duration: 1800, generator: createFriendSign },
};

// Alphabet poses
for (let i = 0; i < 26; i++) {
  const letter = String.fromCharCode(97 + i); // a-z
  SIGN_POSES[letter] = { frames: null, fps: 24, duration: 800, generator: () => createLetterPose(letter) };
}

// Number poses
for (let i = 0; i <= 9; i++) {
  SIGN_POSES[String(i)] = { frames: null, fps: 24, duration: 800, generator: () => createNumberPose(i) };
}

// Lazy-load frames (generate on first access)
function getSignPoseFrames(word) {
  const key = word.toLowerCase().replace(/\s+/g, '_');
  const entry = SIGN_POSES[key];
  if (!entry) return null;

  if (!entry.frames) {
    entry.frames = entry.generator();
  }
  return { frames: entry.frames, fps: entry.fps, duration: entry.duration, word: key };
}

/**
 * Get combined pose frames for a sequence of keywords.
 * Concatenates each word's animation frames into a single continuous animation.
 * Inserts a brief neutral transition between words.
 */
export function getSignPoseSequence(keywords) {
  const allFrames = [];
  const segments = [];
  let currentOffset = 0;

  for (const keyword of keywords) {
    const key = keyword.toLowerCase().replace(/\s+/g, '_');
    let poseData = getSignPoseFrames(key);

    if (!poseData) {
      // Fingerspell: generate frames for each letter
      const letters = key.split('').filter(ch => SIGN_POSES[ch]);
      for (const letter of letters) {
        const letterPose = getSignPoseFrames(letter);
        if (letterPose) {
          segments.push({ word: letter, startFrame: allFrames.length, endFrame: allFrames.length + letterPose.frames.length });
          allFrames.push(...letterPose.frames);
          // Small pause between letters
          if (letterPose.frames.length > 0) {
            const lastFrame = letterPose.frames[letterPose.frames.length - 1];
            for (let i = 0; i < 4; i++) allFrames.push(lastFrame);
          }
        }
      }
    } else {
      segments.push({ word: key, startFrame: allFrames.length, endFrame: allFrames.length + poseData.frames.length });
      allFrames.push(...poseData.frames);
      // Transition pause between words
      if (poseData.frames.length > 0) {
        const lastFrame = poseData.frames[poseData.frames.length - 1];
        for (let i = 0; i < 6; i++) allFrames.push(lastFrame);
      }
    }
  }

  return { frames: allFrames, fps: 24, segments };
}

export function getAvailableSignPoses() {
  return Object.keys(SIGN_POSES);
}

export { SIGN_POSES };
