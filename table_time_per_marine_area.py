"""
This produces a table of fishing effort (time) per marine area.

@author jonnyhuck
"""

from pandas import read_csv, DataFrame
from geopandas import GeoDataFrame, points_from_xy, read_file

def get_max_day_count(days):
    ''' convert days string to an int for the max number '''
    return int(days[days.index("-")+1:])

def get_mid_day_count(days):
    ''' convert days string to an int for the mid number to nearest 5'''
    max_n = days[days.index("-")+1:]
    min_n = days[:days.index("-")]
    return 5 * round( (((int(max_n)-1) + int(min_n)) / 2) / 5)

# set the projection for the output dataset
EPSG = 29902

# mid or max estimate
MAX_OR_MID = 'mid'

# query list
queries = [
    {'name': 'Brown Crab',  'gear_type': ['pots'], 'species': ['brown crab']},
    {'name': 'Demersal Trawl',  'gear_type': ['single demersal trawl', 'twin rig demersal trawl'], 'species': ['haddock', 'monkfish', 'nephrops', 'plaice']},
    {'name': 'Dredge',  'gear_type': ['dredges'], 'species': ['surf clam']},
    {'name': 'Gill Nets',  'gear_type': ['gill nets'], 'species': ['black pollack', 'hake', 'plaice', 'pollack', 'spider crab', 'turbot']},
    {'name': 'Hook & Line',  'gear_type': ['hook and line'], 'species': ['mackerel', 'pollack']},
    {'name': 'Lobster',  'gear_type': ['pots'], 'species': ['lobster']},
    {'name': 'Mid Water Trawl',  'gear_type': ['mid water trawl'], 'species': ['sprat']},
    {'name': 'Other Crab',  'gear_type': ['pots'], 'species': ['green crab', 'spider crab', 'velvet crab']},
    {'name': 'Shrimp',  'gear_type': ['pots'], 'species': ['shrimp']},
    {'name': 'Tangle Nets',  'gear_type': ['tangle nets'], 'species': ['crayfish', 'monkfish', 'plaice', 'spider crab', 'turbot']},
    {'name': 'Whelk',  'gear_type': ['pots'], 'species': ['whelk']},
]

# load dmap and get bounds, width & height
maritime_zones = read_file('DMAP_Proposal_Boundary/Draft_SC_DMAP_Maritime_Areas_WGS84.shp').to_crs(f'EPSG:{EPSG}')

# load spray as geo data
df = read_csv('bim_spray_new.csv')
df.loc[(df.id_participant == 62) & (df.spray_count == 6), 'species'] = 'turbot' # fix Cian Daniels error hake -> turbot
df['day_count'] = df.days.apply(get_max_day_count if MAX_OR_MID == 'max' else get_mid_day_count)
gdf = GeoDataFrame(df, geometry=points_from_xy(df.longitude, df.latitude, crs="EPSG:4326")).to_crs(f'EPSG:{EPSG}')
del df

# loop through each row
output = []
for query in queries:
    print(f"{query['name']}")

    # get relevant spray
    query_gdf = gdf[gdf['gear_type'].isin(query['gear_type']) & gdf['species'].isin(query['species'])]

    # get total time for this fishery
    total = query_gdf[['id_participant', 'spray_count', 'day_count']].groupby(['id_participant', 'spray_count']).max()['day_count'].sum()

    # get total time for this fishery within each maritime area
    abcd = [query_gdf[query_gdf.geometry.intersects(row.geometry)][['id_participant', 'spray_count', 
        'day_count']].groupby(['id_participant', 'spray_count']).max()['day_count'].sum() for _, row in maritime_zones.iterrows()]
    
    # append to results
    output.append([query['name'], total] + abcd)

# output
DataFrame(output, columns=['Fishery', 'Total', 'A', 'B', 'C', 'D']).sort_values('Total', ascending=False).to_csv(f'time_summary/fisheries_{MAX_OR_MID}_time.csv', index=False)