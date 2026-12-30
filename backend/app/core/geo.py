"""地理距离计算。"""

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_M = 6_371_000.0


def distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """用 Haversine 公式计算两个经纬度点之间的球面距离。

    参数:
        lat1, lng1: 第一个点的纬度、经度（度）
        lat2, lng2: 第二个点的纬度、经度（度）
    返回:
        距离，单位米
    """
    d_lat = radians(lat2 - lat1)
    d_lng = radians(lng2 - lng1)
    h = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lng / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(h))
