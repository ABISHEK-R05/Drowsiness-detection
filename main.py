"""
Drowsiness Detection System
----------------------------
Uses OpenCV's Haar Cascade classifiers to detect a driver's face and eyes
from a live webcam feed. If both eyes stay "closed" (i.e. not detected by
the eye cascade) for a sustained number of consecutive frames, the system
raises an audible + visual drowsiness alert.

Why Haar Cascades (instead of dlib/MediaPipe landmarks)?
- Lightweight, CPU-only, no extra model downloads (ships with OpenCV).
- Fast enough for real-time inference on low-end hardware.
- Trade-off: no direct Eye Aspect Ratio (EAR) computation since we don't get
  eye landmarks — instead we use "eye presence/absence over time" as a proxy
  for open/closed eyes, which is simpler to explain and defend in interviews.

Author: Abishek
"""

import cv2
import time
import os
import sys
import math
import wave
import struct
import platform
import numpy as np

# ---------------------------------------------------------------------------
# 1. Load pre-trained Haar Cascade classifiers (shipped with OpenCV)
# ---------------------------------------------------------------------------
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
eye_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_eye_tree_eyeglasses.xml"
)

if face_cascade.empty() or eye_cascade.empty():
    raise IOError("Failed to load Haar cascade XML files. Check your OpenCV install.")

# ---------------------------------------------------------------------------
# 2. Tunable parameters
# ---------------------------------------------------------------------------
EYE_CLOSED_FRAME_THRESHOLD = 20   # consecutive "eyes not found" frames = drowsy
FACE_SCALE_FACTOR = 1.1
FACE_MIN_NEIGHBORS = 5
EYE_SCALE_FACTOR = 1.1
EYE_MIN_NEIGHBORS = 5
ALARM_SOUND_PATH = "alarm.wav"
ALARM_FREQ_HZ = 1000        # tone pitch
ALARM_DURATION_S = 0.6      # tone length

# ---------------------------------------------------------------------------
# 3. Alarm sound
#    We generate a simple sine-wave beep as alarm.wav on first run (no need
#    to source your own audio file), then play it using an OS-appropriate
#    method. This avoids the silent "terminal bell" fallback, which is
#    muted by default on most systems and is why you weren't hearing anything.
# ---------------------------------------------------------------------------
def ensure_alarm_file(path=ALARM_SOUND_PATH, freq=ALARM_FREQ_HZ, duration=ALARM_DURATION_S):
    if os.path.exists(path):
        return path
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    with wave.open(path, "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        for i in range(n_samples):
            value = int(32767 * math.sin(2 * math.pi * freq * i / sample_rate))
            wav_file.writeframesraw(struct.pack("<h", value))
    return path


def play_alarm():
    system = platform.system()
    try:
        if system == "Windows":
            import winsound
            winsound.Beep(ALARM_FREQ_HZ, int(ALARM_DURATION_S * 1000))
            return
        elif system == "Darwin":  # macOS
            os.system("afplay " + ALARM_SOUND_PATH)
            return
        elif system == "Linux":
            # aplay ships with most distros; paplay is the PulseAudio equivalent
            if os.system("aplay -q " + ALARM_SOUND_PATH + " 2>/dev/null") != 0:
                os.system("paplay " + ALARM_SOUND_PATH + " 2>/dev/null")
            return
    except Exception as e:
        print(f"[warn] OS-native playback failed ({e}), trying playsound...")

    # Cross-platform fallback
    try:
        from playsound import playsound
        playsound(ALARM_SOUND_PATH)
    except Exception as e:
        print(f"[warn] playsound unavailable ({e}). Install it with: pip install playsound")
        print("\a")  # last-resort terminal bell (may be silent/muted)


# ---------------------------------------------------------------------------
# 4. Main detection loop
# ---------------------------------------------------------------------------
def run_drowsiness_detection(camera_index: int = 0):
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise IOError("Cannot access webcam. Try a different camera_index.")

    ensure_alarm_file()  # create alarm.wav once, if it doesn't already exist

    closed_frame_counter = 0
    alarm_on = False
    last_alarm_time = 0.0
    ALARM_COOLDOWN_S = 1.0  # don't re-trigger playback more than once/sec
    prev_time = time.time()

    print("Drowsiness detection started. Press 'q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)  # improves detection under poor lighting

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=FACE_SCALE_FACTOR,
            minNeighbors=FACE_MIN_NEIGHBORS,
            minSize=(80, 80),
        )

        eyes_detected_this_frame = False

        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 200, 0), 2)

            # Restrict eye search to the upper half of the face ROI —
            # cuts false positives from nostrils/mouth region.
            roi_gray = gray[y : y + int(h * 0.6), x : x + w]
            roi_color = frame[y : y + int(h * 0.6), x : x + w]

            eyes = eye_cascade.detectMultiScale(
                roi_gray,
                scaleFactor=EYE_SCALE_FACTOR,
                minNeighbors=EYE_MIN_NEIGHBORS,
                minSize=(20, 20),
            )

            if len(eyes) >= 1:
                eyes_detected_this_frame = True

            for (ex, ey, ew, eh) in eyes:
                cv2.rectangle(roi_color, (ex, ey), (ex + ew, ey + eh), (0, 255, 0), 2)

        # ------------------------------------------------------------
        # Drowsiness logic: no eyes found -> increment counter
        # ------------------------------------------------------------
        if len(faces) > 0 and not eyes_detected_this_frame:
            closed_frame_counter += 1
        else:
            closed_frame_counter = 0
            alarm_on = False

        if closed_frame_counter >= EYE_CLOSED_FRAME_THRESHOLD:
            alarm_on = True
            cv2.putText(
                frame,
                "DROWSINESS ALERT!",
                (30, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.1,
                (0, 0, 255),
                3,
            )
            now = time.time()
            if now - last_alarm_time >= ALARM_COOLDOWN_S:
                play_alarm()
                last_alarm_time = now

        # FPS overlay (useful to discuss performance in interviews)
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time) if curr_time != prev_time else 0
        prev_time = curr_time
        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (10, frame.shape[0] - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )

        cv2.imshow("Drowsiness Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    run_drowsiness_detection()
