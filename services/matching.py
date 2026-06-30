from sqlalchemy.ext.asyncio import AsyncSession
from database.crud.drivers import get_online_verified_drivers
from database.models import Driver
from services.geo import calculate_distance
from loguru import logger

async def find_closest_drivers(
    session: AsyncSession,
    from_lat: float,
    from_lon: float,
    limit: int = 5
) -> list[tuple[Driver, float]]:
    """
    Finds the closest online and verified drivers to a passenger's starting location.
    Returns list of tuples (driver_object, distance_in_km).
    """
    drivers = await get_online_verified_drivers(session)
    logger.info(f"Checking matching for {len(drivers)} online drivers.")
    
    matches = []
    for driver in drivers:
        if driver.current_lat is not None and driver.current_lon is not None:
            dist = calculate_distance(from_lat, from_lon, driver.current_lat, driver.current_lon)
            matches.append((driver, dist))

    # Sort by distance
    matches.sort(key=lambda x: x[1])
    return matches[:limit]
