import React, { useRef, useEffect, useState, useCallback, useImperativeHandle, forwardRef } from 'react';

/**
 * PoseViewer - Canvas-based skeleton pose renderer inspired by sign.mt's pose-viewer.
 * Renders animated human body skeletons with body, hands, and face landmarks.
 *
 * Props:
 *  - poseData: array of frames, each frame is { body, leftHand, rightHand, face }
 *  - fps: frames per second (default 24)
 *  - autoplay: start playing immediately
 *  - loop: loop the animation
 *  - width/height: canvas dimensions
 *  - background: background color
 *  - playbackRate: speed multiplier
 *  - onEnded: callback when animation ends
 */

// ============================================
// Skeleton connection definitions (limbs)
// ============================================

// Body connections (MediaPipe Holistic-style indices)
const BODY_CONNECTIONS = [
  // Torso
  [11, 12], // left shoulder - right shoulder
  [11, 23], // left shoulder - left hip
  [12, 24], // right shoulder - right hip
  [23, 24], // left hip - right hip
  // Left arm
  [11, 13], // left shoulder - left elbow
  [13, 15], // left elbow - left wrist
  // Right arm
  [12, 14], // right shoulder - right elbow
  [14, 16], // right elbow - right wrist
  // Left leg
  [23, 25], // left hip - left knee
  [25, 27], // left knee - left ankle
  // Right leg
  [24, 26], // right hip - right knee
  [26, 28], // right knee - right ankle
  // Neck/head
  [11, 0],  // left shoulder - nose (approximation)
  [12, 0],  // right shoulder - nose
];

// Hand connections (21 landmarks per hand, MediaPipe format)
const HAND_CONNECTIONS = [
  // Thumb
  [0, 1], [1, 2], [2, 3], [3, 4],
  // Index
  [0, 5], [5, 6], [6, 7], [7, 8],
  // Middle
  [0, 9], [9, 10], [10, 11], [11, 12],
  // Ring
  [0, 13], [13, 14], [14, 15], [15, 16],
  // Pinky
  [0, 17], [17, 18], [18, 19], [19, 20],
  // Palm base
  [5, 9], [9, 13], [13, 17],
];

// Face outline connections (simplified)
const FACE_CONNECTIONS = [
  // Jaw line
  [0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8],
  [8, 9], [9, 10], [10, 11], [11, 12], [12, 13], [13, 14], [14, 15], [15, 16],
  // Left eyebrow
  [17, 18], [18, 19], [19, 20], [20, 21],
  // Right eyebrow
  [22, 23], [23, 24], [24, 25], [25, 26],
  // Nose bridge
  [27, 28], [28, 29], [29, 30],
  // Nose bottom
  [31, 32], [32, 33], [33, 34], [34, 35],
  // Left eye
  [36, 37], [37, 38], [38, 39], [39, 40], [40, 41], [41, 36],
  // Right eye
  [42, 43], [43, 44], [44, 45], [45, 46], [46, 47], [47, 42],
  // Outer lip
  [48, 49], [49, 50], [50, 51], [51, 52], [52, 53], [53, 54],
  [54, 55], [55, 56], [56, 57], [57, 58], [58, 59], [59, 48],
];

// ============================================
// Color definitions
// ============================================
const COLORS = {
  body: { joint: '#00e676', limb: 'rgba(0, 230, 118, 0.7)', jointStroke: '#004d25' },
  leftHand: { joint: '#448aff', limb: 'rgba(68, 138, 255, 0.7)', jointStroke: '#1a3a6e' },
  rightHand: { joint: '#ff6e40', limb: 'rgba(255, 110, 64, 0.7)', jointStroke: '#6e2e1a' },
  face: { joint: '#e040fb', limb: 'rgba(224, 64, 251, 0.35)', jointStroke: '#5c1a66' },
};

// ============================================
// Interpolation helper
// ============================================
function lerpPoint(a, b, t) {
  if (!a || !b) return a || b || null;
  return {
    x: a.x + (b.x - a.x) * t,
    y: a.y + (b.y - a.y) * t,
    z: (a.z || 0) + ((b.z || 0) - (a.z || 0)) * t,
    c: (a.c || 1) + ((b.c || 1) - (a.c || 1)) * t,
  };
}

function lerpLandmarks(arr1, arr2, t) {
  if (!arr1 || !arr2) return arr1 || arr2 || [];
  const len = Math.max(arr1.length, arr2.length);
  const result = [];
  for (let i = 0; i < len; i++) {
    result.push(lerpPoint(arr1[i] || null, arr2[i] || null, t));
  }
  return result;
}

function lerpFrame(f1, f2, t) {
  if (!f1 || !f2) return f1 || f2;
  return {
    body: lerpLandmarks(f1.body, f2.body, t),
    leftHand: lerpLandmarks(f1.leftHand, f2.leftHand, t),
    rightHand: lerpLandmarks(f1.rightHand, f2.rightHand, t),
    face: f1.face && f2.face ? lerpLandmarks(f1.face, f2.face, t) : (f1.face || f2.face || null),
  };
}

// ============================================
// Canvas renderer
// ============================================
function renderFrame(ctx, frame, width, height, thickness) {
  if (!frame) return;

  const mapX = (v) => v * width;
  const mapY = (v) => v * height;

  function drawLimbs(landmarks, connections, color) {
    if (!landmarks || landmarks.length === 0) return;
    ctx.strokeStyle = color;
    ctx.lineWidth = thickness * 1.25;
    ctx.lineCap = 'round';

    for (const [i, j] of connections) {
      const a = landmarks[i];
      const b = landmarks[j];
      if (!a || !b) continue;
      const conf = ((a.c || 1) + (b.c || 1)) / 2;
      if (conf < 0.1) continue;

      ctx.globalAlpha = Math.min(conf, 1);
      ctx.beginPath();
      ctx.moveTo(mapX(a.x), mapY(a.y));
      ctx.lineTo(mapX(b.x), mapY(b.y));
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  function drawJoints(landmarks, colors, radius) {
    if (!landmarks || landmarks.length === 0) return;

    for (const pt of landmarks) {
      if (!pt) continue;
      const conf = pt.c || 1;
      if (conf < 0.1) continue;

      ctx.globalAlpha = Math.min(conf, 1);
      ctx.fillStyle = colors.joint;
      ctx.strokeStyle = colors.jointStroke;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(mapX(pt.x), mapY(pt.y), radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  const jointRadius = thickness / 2.5;
  const handJointRadius = thickness / 3.5;
  const faceJointRadius = thickness / 5;

  // Draw in z-order: face (back) -> body -> hands (front)
  if (frame.face) {
    drawLimbs(frame.face, FACE_CONNECTIONS, COLORS.face.limb);
    drawJoints(frame.face, COLORS.face, faceJointRadius);
  }

  if (frame.body) {
    drawLimbs(frame.body, BODY_CONNECTIONS, COLORS.body.limb);
    drawJoints(frame.body, COLORS.body, jointRadius);
  }

  if (frame.leftHand) {
    drawLimbs(frame.leftHand, HAND_CONNECTIONS, COLORS.leftHand.limb);
    drawJoints(frame.leftHand, COLORS.leftHand, handJointRadius);
  }

  if (frame.rightHand) {
    drawLimbs(frame.rightHand, HAND_CONNECTIONS, COLORS.rightHand.limb);
    drawJoints(frame.rightHand, COLORS.rightHand, handJointRadius);
  }
}

// ============================================
// PoseViewer Component
// ============================================
const PoseViewer = forwardRef(function PoseViewer({
  poseData = [],
  fps = 24,
  autoplay = false,
  loop = false,
  width = 400,
  height = 400,
  background = '#1a1a2e',
  playbackRate = 1,
  onEnded = null,
  showControls = true,
}, ref) {
  const canvasRef = useRef(null);
  const animRef = useRef(null);
  const startTimeRef = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [currentFrameIndex, setCurrentFrameIndex] = useState(0);
  const totalFrames = poseData.length;
  const duration = totalFrames > 0 ? (totalFrames / fps) * 1000 : 0;

  const play = useCallback(() => {
    if (totalFrames === 0) return;
    startTimeRef.current = null;
    setPlaying(true);
  }, [totalFrames]);

  const pause = useCallback(() => {
    setPlaying(false);
    if (animRef.current) {
      cancelAnimationFrame(animRef.current);
      animRef.current = null;
    }
  }, []);

  const stop = useCallback(() => {
    setPlaying(false);
    setCurrentFrameIndex(0);
    startTimeRef.current = null;
    if (animRef.current) {
      cancelAnimationFrame(animRef.current);
      animRef.current = null;
    }
  }, []);

  useImperativeHandle(ref, () => ({
    play, pause, stop,
    get playing() { return playing; },
    get currentFrame() { return currentFrameIndex; },
    get totalFrames() { return totalFrames; },
  }));

  // Auto-play on mount or data change
  useEffect(() => {
    if (autoplay && totalFrames > 0) {
      play();
    }
  }, [autoplay, totalFrames, play]);

  // Animation loop
  useEffect(() => {
    if (!playing || totalFrames === 0) return;

    const frameDuration = (1000 / fps) / playbackRate;

    const animate = (timestamp) => {
      if (!startTimeRef.current) {
        startTimeRef.current = timestamp - (currentFrameIndex * frameDuration);
      }

      const elapsed = timestamp - startTimeRef.current;
      const exactFrame = elapsed / frameDuration;
      const frameIdx = Math.floor(exactFrame);

      if (frameIdx >= totalFrames) {
        if (loop) {
          startTimeRef.current = timestamp;
          setCurrentFrameIndex(0);
        } else {
          setPlaying(false);
          setCurrentFrameIndex(totalFrames - 1);
          if (onEnded) onEnded();
          return;
        }
      } else {
        setCurrentFrameIndex(frameIdx);
      }

      animRef.current = requestAnimationFrame(animate);
    };

    animRef.current = requestAnimationFrame(animate);

    return () => {
      if (animRef.current) {
        cancelAnimationFrame(animRef.current);
        animRef.current = null;
      }
    };
  }, [playing, totalFrames, fps, playbackRate, loop, onEnded, currentFrameIndex]);

  // Render current frame
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    const thickness = Math.sqrt(w * h) / 100;

    // Clear with background
    ctx.fillStyle = background;
    ctx.fillRect(0, 0, w, h);

    if (totalFrames === 0) return;

    // Get current frame with interpolation for smoothness
    const safeIdx = Math.min(currentFrameIndex, totalFrames - 1);
    const frame1 = poseData[safeIdx];
    const frame2 = safeIdx < totalFrames - 1 ? poseData[safeIdx + 1] : frame1;

    // Calculate sub-frame interpolation
    const frameDuration = (1000 / fps) / playbackRate;
    const elapsed = startTimeRef.current ? (performance.now() - startTimeRef.current) : 0;
    const exactFrame = elapsed / frameDuration;
    const t = exactFrame - Math.floor(exactFrame);

    const interpolatedFrame = playing ? lerpFrame(frame1, frame2, t) : frame1;

    renderFrame(ctx, interpolatedFrame, w, h, thickness);
  }, [currentFrameIndex, poseData, totalFrames, width, height, background, playing, fps, playbackRate]);

  const progress = totalFrames > 0 ? (currentFrameIndex / (totalFrames - 1)) * 100 : 0;

  return (
    <div className="pose-viewer-container">
      <canvas
        ref={canvasRef}
        width={width}
        height={height}
        className="pose-viewer-canvas"
      />
      {showControls && (
        <div className="pose-viewer-controls">
          <div className="pose-viewer-progress">
            <div
              className="pose-viewer-progress-fill"
              style={{ width: `${Math.min(progress, 100)}%` }}
            />
          </div>
          <div className="pose-viewer-buttons">
            <button
              className="btn btn-sm btn-primary"
              onClick={playing ? pause : play}
              disabled={totalFrames === 0}
            >
              {playing ? 'Pause' : (currentFrameIndex >= totalFrames - 1 ? 'Replay' : 'Play')}
            </button>
            <button
              className="btn btn-sm btn-secondary"
              onClick={stop}
              disabled={!playing && currentFrameIndex === 0}
            >
              Stop
            </button>
            <span className="pose-viewer-time">
              {totalFrames > 0
                ? `${Math.floor(currentFrameIndex / fps * 10) / 10}s / ${Math.floor(duration / 100) / 10}s`
                : '0s'}
            </span>
          </div>
        </div>
      )}
    </div>
  );
});

export default PoseViewer;
