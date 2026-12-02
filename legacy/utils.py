import geopandas as gpd
import pandas as pd
import numpy as np
import rasterio
from rasterio import features
from rasterio.plot import show
from shapely.geometry import box, Point
import matplotlib.pyplot as plt
from scipy.ndimage import sobel
from rasterio.features import geometry_mask
import os
from scipy.stats import mode

def get_slope_for_cell(cell_geom, slope_array, transform):
    mask = geometry_mask([cell_geom], transform=transform, invert=True,
                         out_shape=slope_array.shape)
    cell_slopes = slope_array[mask]
    if cell_slopes.size == 0:
        return np.nan
    # Не mean, а median или даже 10-й перцентиль — это "типичный" уклон
    return np.median(cell_slopes)



def get_mode(vals):
    vals = np.array(vals)
    if len(vals) == 0:
        return np.nan
    return mode(vals, nan_policy='omit').mode[0]

def get_climate_for_cell(cell_geom, arr, transform):
    mask = geometry_mask([cell_geom], transform=transform, invert=True, out_shape=arr.shape)
    cell_vals = arr[mask]
    # Можно медиану или среднее
    if cell_vals.size == 0:
        return np.nan
    return np.mean(cell_vals)

def dist_to_water(point, water_geom):
    return point.distance(water_geom)

def value_at_point(point, arr, transform):
    x, y = point.x, point.y
    row, col = ~transform * (x, y)
    row, col = int(row), int(col)
    if 0 <= row < arr.shape[0] and 0 <= col < arr.shape[1]:
        return arr[row, col]
    return np.nan

def find_nearest_city(row, modern_cities):
    dists = modern_cities.distance(row.geometry.centroid)
    i = dists.idxmin()
    return modern_cities.loc[i, 'name'], dists[i]*111  # 1° ≈ 111 км


def filter_far_sites(sites_gdf, min_dist_km=100):
    """
    Оставляет только города, удалённые друг от друга минимум на min_dist_km.
    """
    selected = []
    coords = []
    for idx, row in sites_gdf.iterrows():
        pt = row.geometry.centroid  # если grid ячейки, то возьми .centroid
        # Если ни один выбранный город не ближе min_dist_km, добавляем
        if all(pt.distance(Point(lon, lat)) * 111 > min_dist_km for lon, lat in coords):
            selected.append(idx)
            coords.append((pt.x, pt.y))
    return sites_gdf.loc[selected]

def bell_curve(val, center, width):
    return np.exp(-((val - center) ** 2) / (2 * width ** 2))

def get_culture_shares(row, culture_centers, culture_spread):
    x, y = row.geometry.centroid.x, row.geometry.centroid.y
    shares = {}
    for culture, (cx, cy) in culture_centers.items():
        d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        spread = culture_spread[culture]
        shares[culture] = np.exp(-0.5 * (d / spread) ** 2)
    total = sum(shares.values())
    for culture in shares:
        shares[culture] /= total if total > 0 else 1
    return pd.Series(shares)