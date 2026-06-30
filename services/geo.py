from haversine import haversine, Unit

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates distance between two lat/lon points in kilometers."""
    return round(haversine((lat1, lon1), (lat2, lon2), unit=Unit.KILOMETERS), 2)
