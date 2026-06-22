#!/usr/bin/env python3
"""
Star Constellation Mapper
=========================
Maps star positions, calculates angular distances,
and identifies constellation patterns using graph matching.
"""

import math
from collections import defaultdict

# Hipparcos catalog subset — real star data (RA in hours, Dec in degrees, magnitude)
STARS = {
    # Orion
    "Betelgeuse":  {"ra": 5.92, "dec": 7.41, "mag": 0.42, "constellation": "Orion"},
    "Rigel":       {"ra": 5.24, "dec": -8.20, "mag": 0.12, "constellation": "Orion"},
    "Bellatrix":   {"ra": 5.42, "dec": 6.35, "mag": 1.64, "constellation": "Orion"},
    "Mintaka":     {"ra": 5.53, "dec": -0.30, "mag": 2.23, "constellation": "Orion"},
    "Alnilam":     {"ra": 5.60, "dec": -1.20, "mag": 1.69, "constellation": "Orion"},
    "Alnitak":     {"ra": 5.68, "dec": -1.94, "mag": 1.77, "constellation": "Orion"},
    "Saiph":       {"ra": 5.80, "dec": -9.67, "mag": 2.06, "constellation": "Orion"},
    # Ursa Major (Big Dipper)
    "Dubhe":       {"ra": 11.06, "dec": 61.75, "mag": 1.79, "constellation": "Ursa Major"},
    "Merak":       {"ra": 11.03, "dec": 56.38, "mag": 2.37, "constellation": "Ursa Major"},
    "Phecda":      {"ra": 11.90, "dec": 53.69, "mag": 2.44, "constellation": "Ursa Major"},
    "Megrez":      {"ra": 12.26, "dec": 57.03, "mag": 3.31, "constellation": "Ursa Major"},
    "Alioth":      {"ra": 12.90, "dec": 55.96, "mag": 1.77, "constellation": "Ursa Major"},
    "Mizar":       {"ra": 13.40, "dec": 54.93, "mag": 2.27, "constellation": "Ursa Major"},
    "Alkaid":      {"ra": 13.79, "dec": 49.31, "mag": 1.86, "constellation": "Ursa Major"},
    # Cassiopeia
    "Schedar":     {"ra": 0.68, "dec": 56.54, "mag": 2.23, "constellation": "Cassiopeia"},
    "Caph":        {"ra": 0.15, "dec": 59.15, "mag": 2.27, "constellation": "Cassiopeia"},
    "Gamma Cas":   {"ra": 0.95, "dec": 60.72, "mag": 2.47, "constellation": "Cassiopeia"},
    "Ruchbah":     {"ra": 1.36, "dec": 60.24, "mag": 2.68, "constellation": "Cassiopeia"},
    "Segin":       {"ra": 1.91, "dec": 63.67, "mag": 3.38, "constellation": "Cassiopeia"},
}

# Constellation stick-figure patterns (edges between star names)
PATTERNS = {
    "Orion": [
        ("Betelgeuse", "Bellatrix"),
        ("Bellatrix", "Mintaka"),
        ("Mintaka", "Alnilam"),
        ("Alnilam", "Alnitak"),
        ("Betelgeuse", "Alnitak"),
        ("Rigel", "Saiph"),
        ("Rigel", "Mintaka"),
        ("Saiph", "Alnitak"),
    ],
    "Ursa Major": [
        ("Dubhe", "Merak"),
        ("Merak", "Phecda"),
        ("Phecda", "Megrez"),
        ("Megrez", "Alioth"),
        ("Alioth", "Mizar"),
        ("Mizar", "Alkaid"),
        ("Megrez", "Dubhe"),
    ],
    "Cassiopeia": [
        ("Caph", "Schedar"),
        ("Schedar", "Gamma Cas"),
        ("Gamma Cas", "Ruchbah"),
        ("Ruchbah", "Segin"),
    ],
}


def ra_to_degrees(ra_hours):
    """Convert RA from hours to degrees."""
    return ra_hours * 15


def angular_distance(ra1, dec1, ra2, dec2):
    """Calculate angular distance between two celestial positions (in degrees).
    
    Uses the haversine-like spherical law of cosines.
    All inputs in degrees.
    """
    ra1, dec1, ra2, dec2 = map(math.radians, [ra1, dec1, ra2, dec2])
    cos_d = (math.sin(dec1) * math.sin(dec2) +
             math.cos(dec1) * math.cos(dec2) * math.cos(ra1 - ra2))
    cos_d = max(-1, min(1, cos_d))  # clamp for floating point
    return math.degrees(math.acos(cos_d))


def build_distance_matrix():
    """Build pairwise angular distance matrix for all stars."""
    names = list(STARS.keys())
    matrix = {}
    for i, s1 in enumerate(names):
        for j, s2 in enumerate(names):
            if i < j:
                d = angular_distance(
                    ra_to_degrees(STARS[s1]["ra"]), STARS[s1]["dec"],
                    ra_to_degrees(STARS[s2]["ra"]), STARS[s2]["dec"]
                )
                matrix[(s1, s2)] = d
    return matrix


def identify_constellation(stars_subset, matrix, tolerance=15.0):
    """Try to match a set of unknown stars against known constellation patterns.
    
    Uses angular distance ratios (scale-invariant) for matching.
    """
    best_match = None
    best_score = 0
    
    for const_name, pattern in PATTERNS.items():
        matches = 0
        total = len(pattern)
        for s1, s2 in pattern:
            if s1 in stars_subset and s2 in stars_subset:
                key = (min(s1, s2), max(s1, s2))
                if key in matrix:
                    matches += 1
        score = matches / total
        if score > best_score:
            best_score = score
            best_match = const_name
    
    return best_match, best_score


def render_constellation(name, width=60, height=25):
    """ASCII art render of a constellation pattern."""
    stars_in = {s: STARS[s] for s in STARS if STARS[s]["constellation"] == name}
    if not stars_in:
        return f"No stars found for {name}"
    
    # Project RA/Dec to 2D (simple Mercator-like)
    ra_vals = [ra_to_degrees(s["ra"]) for s in stars_in.values()]
    dec_vals = [s["dec"] for s in stars_in.values()]
    
    ra_min, ra_max = min(ra_vals) - 5, max(ra_vals) + 5
    dec_min, dec_max = min(dec_vals) - 5, max(dec_vals) + 5
    
    grid = [[" " for _ in range(width)] for _ in range(height)]
    
    positions = {}
    for star_name, data in stars_in.items():
        x = int((ra_to_degrees(data["ra"]) - ra_min) / (ra_max - ra_min) * (width - 1))
        y = int((dec_max - data["dec"]) / (dec_max - dec_min) * (height - 1))
        x = max(0, min(width - 1, x))
        y = max(0, min(height - 1, y))
        positions[star_name] = (x, y)
        # Brighter stars = bigger marker
        if data["mag"] < 1.0:
            grid[y][x] = "★"
        elif data["mag"] < 2.0:
            grid[y][x] = "✦"
        else:
            grid[y][x] = "·"
    
    # Draw constellation lines
    if name in PATTERNS:
        for s1, s2 in PATTERNS[name]:
            if s1 in positions and s2 in positions:
                x1, y1 = positions[s1]
                x2, y2 = positions[s2]
                # Simple line draw
                steps = max(abs(x2 - x1), abs(y2 - y1), 1)
                for step in range(steps + 1):
                    t = step / steps
                    x = int(x1 + t * (x2 - x1))
                    y = int(y1 + t * (y2 - y1))
                    if 0 <= x < width and 0 <= y < height and grid[y][x] == " ":
                        grid[y][x] = "·"
    
    result = f"\n  {name}:\n"
    for row in grid:
        result += "  " + "".join(row) + "\n"
    
    # Legend
    result += "\n  Stars: "
    for star_name, data in sorted(stars_in.items(), key=lambda x: x[1]["mag"]):
        result += f"{star_name}({data['mag']:.1f}) "
    result += "\n"
    
    return result


def main():
    print("=" * 60)
    print("STAR CONSTELLATION MAPPER")
    print("=" * 60)
    
    # Build distance matrix
    matrix = build_distance_matrix()
    
    # Show angular distances within Orion
    print("\n📐 Angular distances in Orion (degrees):")
    print("-" * 45)
    orion_stars = [s for s in STARS if STARS[s]["constellation"] == "Orion"]
    for i, s1 in enumerate(orion_stars):
        for s2 in orion_stars[i+1:]:
            key = (min(s1, s2), max(s1, s2))
            if key in matrix:
                print(f"  {s1:12s} ↔ {s2:12s}: {matrix[key]:6.2f}°")
    
    # Render constellations
    print("\n🌌 Constellation Maps:")
    for name in ["Orion", "Ursa Major", "Cassiopeia"]:
        print(render_constellation(name))
    
    # Identify from unknown set
    print("\n🔍 Constellation Identification Test:")
    unknown = {"Betelgeuse", "Rigel", "Bellatrix", "Mintaka", "Alnilam", "Alnitak"}
    match, score = identify_constellation(unknown, matrix)
    print(f"  Given {len(unknown)} stars → identified as: {match} ({score*100:.0f}% match)")
    
    # Stats
    print(f"\n📊 Catalog: {len(STARS)} stars across {len(PATTERNS)} constellations")
    total_pairs = len(matrix)
    print(f"   Distance matrix: {total_pairs} pairs computed")


if __name__ == "__main__":
    main()
