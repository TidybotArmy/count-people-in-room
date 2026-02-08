"""
count-people-in-room: Count people by rotating and scanning with camera.

Author: evil_sku
"""

import math
from robot_sdk import base, yolo, sensors


def run(
    rotation_steps: int = 6,
    confidence_threshold: float = 0.3,
    camera_id: str = None
) -> dict:
    """
    Count people in room by performing a 360° scan.
    
    Args:
        rotation_steps: Number of rotation stops (default: 6 = 60° each)
        confidence_threshold: Minimum detection confidence (default: 0.3)
        camera_id: Optional camera device ID
    
    Returns:
        dict with count, detections, and unique_people
    """
    # Calculate rotation angle per step
    angle_per_step = (2 * math.pi) / rotation_steps  # radians
    angle_per_step_deg = 360.0 / rotation_steps
    
    all_detections = []
    
    print(f"Starting 360° scan with {rotation_steps} steps ({angle_per_step_deg:.0f}° each)")
    
    # Get starting pose
    start_x, start_y, start_theta = sensors.get_base_pose()
    print(f"Starting orientation: {math.degrees(start_theta):.1f}°")
    
    # Scan at each position
    for step in range(rotation_steps):
        current_angle_deg = step * angle_per_step_deg
        print(f"\nStep {step + 1}/{rotation_steps}: scanning at {current_angle_deg:.0f}°")
        
        # Detect people
        try:
            result = yolo.segment_camera(
                text_prompt="person",
                camera_id=camera_id,
                confidence=confidence_threshold,
                save_visualization=True
            )
            
            # Record detections with angle info
            for det in result.detections:
                all_detections.append({
                    "class": det.class_name,
                    "confidence": det.confidence,
                    "bbox": det.bbox,
                    "angle": current_angle_deg,
                    "step": step
                })
            
            print(f"  Found {len(result.detections)} person(s)")
            
        except Exception as e:
            print(f"  Detection error: {e}")
        
        # Rotate to next position (skip on last step)
        if step < rotation_steps - 1:
            print(f"  Rotating {angle_per_step_deg:.0f}°...")
            base.rotate(angle_per_step)
    
    # Return to starting orientation
    print(f"\nReturning to start orientation...")
    current_x, current_y, current_theta = sensors.get_base_pose()
    angle_diff = start_theta - current_theta
    # Normalize to [-pi, pi]
    while angle_diff > math.pi:
        angle_diff -= 2 * math.pi
    while angle_diff < -math.pi:
        angle_diff += 2 * math.pi
    base.rotate(angle_diff)
    
    # Deduplicate people (simple heuristic based on detection angles)
    unique_people = _deduplicate_people(all_detections, angle_per_step_deg)
    
    count = len(unique_people)
    print(f"\n=== RESULT: {count} unique person(s) detected ===")
    
    return {
        "count": count,
        "positions_scanned": rotation_steps,
        "detections": all_detections,
        "unique_people": unique_people,
        "message": f"Found {count} person(s) in room"
    }


def _deduplicate_people(detections: list, angle_step: float) -> list:
    """
    Deduplicate people seen at adjacent angles.
    
    Simple heuristic: if a person is detected at similar bbox position
    in consecutive angles, it's likely the same person.
    """
    if not detections:
        return []
    
    # Group by angle
    by_angle = {}
    for det in detections:
        angle = det["angle"]
        if angle not in by_angle:
            by_angle[angle] = []
        by_angle[angle].append(det)
    
    # Simple approach: count max people seen at any single angle
    # This is a conservative estimate
    max_at_once = max(len(dets) for dets in by_angle.values()) if by_angle else 0
    
    # More sophisticated: track across angles
    # For now, use the simple heuristic
    unique = []
    person_id = 0
    
    # Take all detections from the angle with most people
    best_angle = max(by_angle.keys(), key=lambda a: len(by_angle[a]))
    for det in by_angle[best_angle]:
        unique.append({
            "id": person_id,
            "best_confidence": det["confidence"],
            "angles_seen": [det["angle"]],
            "bbox": det["bbox"]
        })
        person_id += 1
    
    # Check other angles for additional people not seen at best angle
    for angle, dets in by_angle.items():
        if angle == best_angle:
            continue
        
        for det in dets:
            # Check if this might be a new person (not seen at best_angle)
            is_new = True
            det_center_x = (det["bbox"][0] + det["bbox"][2]) / 2
            
            # If detection is far from center and we're at a very different angle,
            # might be same person. Simple heuristic for now.
            # TODO: improve with 3D position tracking
            
            if is_new and len(dets) > max_at_once:
                # Only add if this angle has more people than our best
                unique.append({
                    "id": person_id,
                    "best_confidence": det["confidence"],
                    "angles_seen": [det["angle"]],
                    "bbox": det["bbox"]
                })
                person_id += 1
    
    return unique


if __name__ == "__main__":
    result = run()
    print(f"\nCount: {result['count']}")
    print(f"Positions scanned: {result['positions_scanned']}")
    print(f"Total detections: {len(result['detections'])}")
