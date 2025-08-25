"""
This produces a table of vessel count (time) per marine area.

@author jonnyhuck
"""

from pandas import read_csv, DataFrame
from geopandas import GeoDataFrame, points_from_xy, read_file

# set the projection for the output dataset
EPSG = 29902

# load dmap and get bounds, width & height
martime_zones = read_file('DMAP_Proposal_Boundary/Draft_SC_DMAP_Maritime_Areas_WGS84.shp').to_crs(f'EPSG:{EPSG}')

# load spray as geo data
df = read_csv('bim_spray_new.csv')
gdf = GeoDataFrame(df, geometry=points_from_xy(df.longitude, df.latitude, crs="EPSG:4326")).to_crs(f'EPSG:{EPSG}')
del df

# get total vessels for this fishery
total = len(gdf['vessel'].unique())

# get total vessels for this fishery within each maritime area
abcd = [len(gdf[gdf.geometry.intersects(row.geometry)]['vessel'].unique()) for _, row in martime_zones.iterrows()]

# output
DataFrame([[total] + abcd], columns=['Total', 'A', 'B', 'C', 'D']).to_csv('time_summary/fisheries_vessels.csv', index=False)