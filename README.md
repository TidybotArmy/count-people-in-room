# count-people-in-room

Author: evil_sku
Dependencies: none

Count people in a room by performing a 360° scan with the mobile base.

## Usage

```python
from main import run

# Count people with full rotation
result = run()
# Returns: {"count": 3, "detections": [...], "positions_scanned": 6}

# Custom rotation steps (fewer = faster but less coverage)
result = run(rotation_steps=4)  # 90° increments

# Higher confidence threshold
result = run(confidence_threshold=0.5)
```

## How It Works

1. Records starting position
2. Rotates base in increments (default: 60° = 6 steps for 360°)
3. At each position, runs YOLO to detect "person"
4. Tracks unique people by approximate position (avoids double-counting)
5. Returns to starting orientation
6. Returns total count

## Returns

```python
{
    "count": 3,                    # Number of unique people detected
    "positions_scanned": 6,        # Number of rotation stops
    "detections": [                # All raw detections
        {"class": "person", "confidence": 0.85, "angle": 0, ...},
        ...
    ],
    "unique_people": [             # Deduplicated people
        {"id": 0, "best_confidence": 0.92, "angles_seen": [0, 60]},
        ...
    ]
}
```

## Notes

- Uses base rotation only (arm stays in place)
- Deduplication uses bbox overlap heuristic
- Returns to original orientation after scan
