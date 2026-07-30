"""TwinDesk AI — MediaPipe Pose Estimator.

Uses MediaPipe Pose to extract body landmarks and compute
ergonomic joint angles for posture risk assessment.
"""

import logging
import math
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class PostureSnapshot:
    """A single posture assessment result."""

    score: float  # 0-100 (100 = perfect)
    risk_level: str  # "good" | "attention" | "poor"
    angles: Dict[str, float]  # Joint angles in degrees
    recommendations: List[str]
    timestamp: datetime = field(default_factory=datetime.now)
    landmarks_detected: bool = True


def _angle_between_points(
    a: Tuple[float, float, float],
    b: Tuple[float, float, float],
    c: Tuple[float, float, float],
) -> float:
    """Calculate angle at point b formed by points a-b-c (in degrees)."""
    ba = (a[0] - b[0], a[1] - b[1], a[2] - b[2])
    bc = (c[0] - b[0], c[1] - b[1], c[2] - b[2])

    dot = sum(x * y for x, y in zip(ba, bc))
    mag_ba = math.sqrt(sum(x ** 2 for x in ba))
    mag_bc = math.sqrt(sum(x ** 2 for x in bc))

    if mag_ba * mag_bc == 0:
        return 0.0

    cos_angle = max(-1.0, min(1.0, dot / (mag_ba * mag_bc)))
    return math.degrees(math.acos(cos_angle))


class PoseEstimator:
    """MediaPipe-based pose estimator with ergonomic scoring.

    Extracts 33 body landmarks and computes key angles for
    RULA-inspired posture risk assessment.
    """

    def __init__(
        self,
        min_detection_confidence: float = 0.6,
        min_tracking_confidence: float = 0.6,
    ):
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence
        self._pose = None
        self._mp_pose = None
        self._mock_score_offset = 0

    def _load_model(self):
        """Lazy-load MediaPipe Pose."""
        if self._pose is None:
            try:
                import mediapipe as mp

                self._mp_pose = mp.solutions.pose
                self._pose = self._mp_pose.Pose(
                    static_image_mode=False,
                    model_complexity=1,
                    smooth_landmarks=True,
                    min_detection_confidence=self.min_detection_confidence,
                    min_tracking_confidence=self.min_tracking_confidence,
                )
                logger.info("MediaPipe Pose loaded successfully")
            except ImportError:
                logger.warning(
                    "mediapipe not installed — pose estimator will return mock data"
                )
            except Exception as e:
                logger.error(f"Failed to load MediaPipe Pose: {e}")

    def estimate(self, frame: np.ndarray) -> Optional[PostureSnapshot]:
        """Estimate posture from a single frame.

        Args:
            frame: BGR image as numpy array.

        Returns:
            PostureSnapshot with score, risk level, angles, and recommendations.
            Returns None if no person is detected.
        """
        self._load_model()

        if self._pose is None:
            return self._mock_estimate()

        import cv2

        # MediaPipe expects RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self._pose.process(rgb_frame)

        if not results.pose_landmarks:
            return None

        landmarks = results.pose_landmarks.landmark

        # Extract key landmarks as (x, y, z) tuples
        def lm(idx):
            l = landmarks[idx]
            return (l.x, l.y, l.z)

        # Calculate ergonomic angles
        angles = {}

        try:
            # Neck angle: ear → shoulder → hip
            # Left side
            left_ear = lm(7)
            left_shoulder = lm(11)
            left_hip = lm(23)
            neck_angle_left = _angle_between_points(left_ear, left_shoulder, left_hip)

            # Right side
            right_ear = lm(8)
            right_shoulder = lm(12)
            right_hip = lm(24)
            neck_angle_right = _angle_between_points(
                right_ear, right_shoulder, right_hip
            )

            angles["neck_angle"] = (neck_angle_left + neck_angle_right) / 2

            # Shoulder angle: elbow → shoulder → hip
            left_elbow = lm(13)
            right_elbow = lm(14)
            shoulder_angle_left = _angle_between_points(
                left_elbow, left_shoulder, left_hip
            )
            shoulder_angle_right = _angle_between_points(
                right_elbow, right_shoulder, right_hip
            )
            angles["shoulder_angle"] = (
                shoulder_angle_left + shoulder_angle_right
            ) / 2

            # Trunk angle: shoulder → hip → knee
            left_knee = lm(25)
            right_knee = lm(26)
            trunk_angle_left = _angle_between_points(
                left_shoulder, left_hip, left_knee
            )
            trunk_angle_right = _angle_between_points(
                right_shoulder, right_hip, right_knee
            )
            angles["trunk_angle"] = (trunk_angle_left + trunk_angle_right) / 2

            # Head forward angle: nose → mid-shoulder vertical deviation
            nose = lm(0)
            mid_shoulder_x = (left_shoulder[0] + right_shoulder[0]) / 2
            mid_shoulder_y = (left_shoulder[1] + right_shoulder[1]) / 2
            head_forward = abs(nose[0] - mid_shoulder_x) * 180  # Scaled to degrees
            angles["head_forward_angle"] = min(head_forward, 45.0)

        except (IndexError, ZeroDivisionError) as e:
            logger.warning(f"Angle calculation error: {e}")
            return PostureSnapshot(
                score=50.0,
                risk_level="attention",
                angles=angles,
                recommendations=["Could not fully analyze posture — partial view"],
                landmarks_detected=True,
            )

        # Score calculation (RULA-inspired)
        score, risk_level, recommendations = self._compute_score(angles)

        return PostureSnapshot(
            score=score,
            risk_level=risk_level,
            angles=angles,
            recommendations=recommendations,
        )

    def _compute_score(
        self, angles: Dict[str, float]
    ) -> Tuple[float, str, List[str]]:
        """Compute posture score and generate recommendations.

        Returns:
            (score, risk_level, recommendations)
        """
        score = 100.0
        recommendations: List[str] = []

        # Neck angle (ideal: ~155-175° — meaning head aligned with torso)
        neck = angles.get("neck_angle", 165)
        if neck < 140:
            penalty = (140 - neck) * 1.0
            score -= penalty
            recommendations.append(
                f"Neck is tilted at {neck:.0f}° — try to keep head aligned with spine (ideal: >155°)"
            )
        elif neck < 155:
            score -= 10
            recommendations.append(
                "Slight neck tilt detected — consider raising your monitor"
            )

        # Shoulder angle (ideal: ~15-45° — arms relaxed by side)
        shoulder = angles.get("shoulder_angle", 30)
        if shoulder > 90:
            penalty = (shoulder - 90) * 0.8
            score -= penalty
            recommendations.append(
                f"Arms raised to {shoulder:.0f}° — keep elbows close to body"
            )
        elif shoulder > 60:
            score -= 10
            recommendations.append(
                "Shoulders slightly elevated — relax arms and lower desk if possible"
            )

        # Trunk angle (ideal: ~90-110° — upright seated)
        trunk = angles.get("trunk_angle", 95)
        if trunk < 70:
            penalty = (70 - trunk) * 1.2
            score -= penalty
            recommendations.append(
                f"Significant forward lean detected ({trunk:.0f}°) — sit upright"
            )
        elif trunk < 85:
            score -= 12
            recommendations.append(
                "Slight forward lean — try sitting back in your chair"
            )
        elif trunk > 120:
            score -= 8
            recommendations.append(
                "Leaning back excessively — maintain neutral spine"
            )

        # Head forward angle
        head_fwd = angles.get("head_forward_angle", 0)
        if head_fwd > 20:
            score -= head_fwd * 0.5
            recommendations.append(
                f"Head forward posture detected ({head_fwd:.0f}°) — bring monitor closer"
            )

        # Clamp score
        score = max(0.0, min(100.0, score))

        # Determine risk level
        if score >= 75:
            risk_level = "good"
            if not recommendations:
                recommendations.append("Great posture! Keep it up 👍")
        elif score >= 50:
            risk_level = "attention"
        else:
            risk_level = "poor"
            recommendations.insert(
                0, "⚠️ Poor posture detected — consider taking a break and stretching"
            )

        return score, risk_level, recommendations

    def _mock_estimate(self) -> PostureSnapshot:
        """Generate mock posture data for development."""
        self._mock_score_offset = (self._mock_score_offset + 1) % 100

        # Simulate varying posture quality
        base_score = 65 + 25 * math.sin(self._mock_score_offset * 0.1)
        score = max(0, min(100, base_score))

        if score >= 75:
            risk_level = "good"
            recs = ["Good posture maintained"]
        elif score >= 50:
            risk_level = "attention"
            recs = ["Consider adjusting your monitor height"]
        else:
            risk_level = "poor"
            recs = [
                "⚠️ Poor posture detected",
                "Sit upright and bring monitor closer",
            ]

        return PostureSnapshot(
            score=round(score, 1),
            risk_level=risk_level,
            angles={
                "neck_angle": 155 + 20 * math.sin(self._mock_score_offset * 0.08),
                "shoulder_angle": 30 + 15 * math.sin(self._mock_score_offset * 0.06),
                "trunk_angle": 95 + 20 * math.sin(self._mock_score_offset * 0.07),
                "head_forward_angle": max(
                    0, 10 + 10 * math.sin(self._mock_score_offset * 0.09)
                ),
            },
            recommendations=recs,
            landmarks_detected=True,
        )

    def close(self):
        """Release MediaPipe resources."""
        if self._pose is not None:
            self._pose.close()
            self._pose = None

    @property
    def is_loaded(self) -> bool:
        return self._pose is not None
