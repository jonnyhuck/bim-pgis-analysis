"""
This produces raster surfaces of fishing effort (time) for each fishery.

@author jonnyhuck
"""

# SETTINGS
RESOLUTION = 1000   # set resolution of the output layer
EPSG = 29902        # set the projection for the output dataset
BUFFER = True       # buffer cells to represent uncertainty in spray
PREVIEW = False     # show map preview after creating image
FILES = True        # output GeoTiff file of results

# mid or max estimate
MAX_OR_MID = 'mid'

from math import ceil
from affine import Affine 
from pandas import read_csv
from skimage.draw import disk
from numpy import zeros, column_stack
from rasterio import open as rio_open, CRS
from matplotlib.pyplot import imshow, show
from geopandas import GeoDataFrame, points_from_xy, read_file

# query list
queries = [
    {'name': 'Brown Crab',  'gear_type': ['pots'], 'species': ['brown crab']},
    {'name': 'Demersal Trawl',  'gear_type': ['single demersal trawl', 'twin rig demersal trawl'], 'species': ['haddock', 'monkfish', 'nephrops', 'plaice']},
    {'name': 'Dredge',  'gear_type': ['dredges'], 'species': ['surf clam']},
    {'name': 'Gill Nets',  'gear_type': ['gill nets'], 'species': ['black pollack', 'hake', 'plaice', 'pollack', 'spider crab', 'turbot']},
    {'name': 'Hook & Line',  'gear_type': ['hook and line'], 'species': ['mackrel', 'pollack']},
    {'name': 'Lobster',  'gear_type': ['pots'], 'species': ['lobster']},
    {'name': 'Mid Water Trawl',  'gear_type': ['mid water trawl'], 'species': ['sprat']},
    {'name': 'Other Crab',  'gear_type': ['pots'], 'species': ['green crab', 'spider crab', 'velvet crab']},
    {'name': 'Shrimp',  'gear_type': ['pots'], 'species': ['shrimp']},
    {'name': 'Tangle Nets',  'gear_type': ['tangle nets'], 'species': ['crayfish', 'monkfish', 'plaice', 'spider crab', 'turbot']},
    {'name': 'Whelk',  'gear_type': ['pots'], 'species': ['whelk']},
]

def coord_2_array(row):
    ''' apply function to  '''
    r, c = ~fwd * (row.x, row.y)
    return (int(c), int(r))

def get_radius(zoom):
    ''' convert zoom to approx. radius in px (z9=10km) '''
    if zoom < 9:
        print(f'ERROR: need to update zoom calculation (zoo level {zoom} required)'); exit()
    rad = 20000 / (zoom - 8)**2
    return min(round(rad / RESOLUTION), 1)

def get_max_day_count(days):
    ''' convert days string to an int for the max number '''
    return int(days[days.index("-")+1:])

def get_mid_day_count(days):
    ''' convert days string to an int for the mid number to nearest 5'''
    max_n = days[days.index("-")+1:]
    min_n = days[:days.index("-")]
    return 5 * round( (((int(max_n)-1) + int(min_n)) / 2) / 5)


# load dmap and get bounds, width & height
dmap_bounds = read_file('DMAP_Proposal_Boundary/DMAP_Proposal_Boundary.shp').to_crs(f'EPSG:{EPSG}').total_bounds
width = ceil((dmap_bounds[2] - dmap_bounds[0]) / RESOLUTION)
height = ceil((dmap_bounds[3] - dmap_bounds[1]) / RESOLUTION)
# print("\n", dmap_bounds)

# load spray as geo data
df = read_csv('bim_spray_new.csv')
df.loc[(df.id_participant == 62) & (df.spray_count == 6), 'species'] = 'turbot' # fix Cian Daniels error hake -> turbot
df['img_radius'] = df.zoom.apply(get_radius)
df['day_count'] = df.days.apply(get_max_day_count if MAX_OR_MID == 'max' else get_mid_day_count)
gdf = GeoDataFrame(df, geometry=points_from_xy(df.longitude, df.latitude, 
        crs="EPSG:4326")).to_crs(f'EPSG:{EPSG}').cx[dmap_bounds[0]:dmap_bounds[2], dmap_bounds[1]:dmap_bounds[3]]
del df

# build transform object
fwd = Affine.from_gdal(*(dmap_bounds[0], RESOLUTION, 0.0, dmap_bounds[3], 0.0, -RESOLUTION))
# print(fwd * (0, 0), dmap_bounds[0], dmap_bounds[3])
# print(fwd * (height, width), dmap_bounds[1], dmap_bounds[2])
# print(~fwd * (dmap_bounds[0], dmap_bounds[3]), 0, 0)
# print(~fwd * ((dmap_bounds[2]), dmap_bounds[1]), width, height)

# populate gdf with image coords
gdf['img_coords'] = gdf.geometry.get_coordinates().apply(coord_2_array, axis=1)

# build raster params
raster_params = {
    'driver': 'GTiff', 
    'dtype': 'int16', 
    'nodata': -9999, 
    'width': width, 
    'height': height, 
    'count': 1, 
    'crs': CRS.from_epsg(EPSG),
    'transform': fwd, 
    'blockysize': 1, 
    'tiled': False
 }

# loop through species
for query in queries:
    print(f"{query['name']}")

    # init output raster
    output = zeros((height, width))

    # get relevant spray
    query_gdf = gdf[gdf['gear_type'].isin(query['gear_type']) & gdf['species'].isin(query['species'])]

    # loop through participants
    for participant in query_gdf.id_participant.unique():

        # get list of unique pixel coords and radius (largest zoom level used at each px to ensure a full buffer)
        px_coords = query_gdf[query_gdf.id_participant == participant][['img_coords', 'img_radius', 'day_count']].groupby([gdf.img_coords], as_index=False).max()

        # update raster
        for id, row in px_coords.iterrows():

            # if we don't want to buffer, simply apply to the pixel
            if not BUFFER:
                output[row.img_coords] += row.day_count
            
            # if we do want to buffer, construct a disk and add it in
            else:
                for r, c in column_stack(disk(row.img_coords, row.img_radius)):
                    if 0 <= r < output.shape[0] and 0 <= c < output.shape[1]:
                        output[(r, c)] += row.day_count

    # output to raster
    with rio_open(f'out/{query["name"]}_by_time{"_buffer" if BUFFER else ""}.tif', 'w', **raster_params) as dst:
        dst.write(output, 1)
    
    # display preview if required
    if PREVIEW:
        imshow(output); show()