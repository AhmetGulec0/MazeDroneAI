"""Only valid, finite, recent measurements prove a direction clear."""
import math


def direction_is_clear(angle, ranges, angle_min, angle_increment, range_min,
                       range_max, clearance, age_s, max_age_s=0.5):
    values = (angle, angle_min, angle_increment, range_min, range_max,
              clearance, age_s, max_age_s)
    if not all(math.isfinite(x) for x in values):
        return False
    if (not ranges or angle_increment <= 0 or range_min < 0
            or range_max <= range_min or clearance <= 0
            or max_age_s <= 0 or age_s < 0 or age_s > max_age_s):
        return False
    position = (angle - angle_min) / angle_increment
    if position < 0 or position > len(ranges) - 1:
        return False
    distance = ranges[int(math.floor(position + 0.5))]
    return math.isfinite(distance) and range_min <= distance <= range_max and distance >= clearance
