"""
Produce a heatmap (table) of fishing effort by fishery / month

@author jonnyhuck
"""

from numpy import zeros
from seaborn import heatmap 
import matplotlib.pyplot as plt
from pandas import read_csv, Series
from geopandas import GeoDataFrame, points_from_xy

months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

def get_month_count(row):
    """convert concatenated string of months into a list of 1s and 0s"""
    counts = zeros(12)
    for m in row.months.split("|"):
        counts[months.index(m)] += 1
    return Series(counts)

def get_mid_day_count(days):
    ''' convert days string to an int for the mid number to nearest 5'''
    max_n = days[days.index("-")+1:]
    min_n = days[:days.index("-")]
    return 5 * round( (((int(max_n)-1) + int(min_n)) / 2) / 5)

# set the projection for the output dataset
EPSG = 29902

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

# load spray as geo data
df = read_csv('bim_spray_new.csv')
df.loc[(df.id_participant == 62) & (df.spray_count == 6), 'species'] = 'turbot' # fix Cian Daniels error hake -> turbot
df['day_count'] = df.days.apply(get_mid_day_count)  # get mid-point of days
gdf = GeoDataFrame(df, geometry=points_from_xy(df.longitude, df.latitude, crs="EPSG:4326")).to_crs(f'EPSG:{EPSG}')
del df

# make empty string column and populate
gdf['fishery'] = [""] * len(gdf.index)
for query in queries:
    gdf.loc[gdf['gear_type'].isin(query['gear_type']) & gdf['species'].isin(query['species']), 'fishery'] = query['name']

# group into participant & spray count
gdf = gdf[['id_participant', 'spray_count', 'fishery', 'months', 'day_count']].groupby(['id_participant', 'spray_count']).min()

# load months in there
gdf[months] = gdf.apply(get_month_count, axis=1)

# get days per month and then update the monthly values using that figure
gdf['day_count'] /= gdf[months].sum(axis=1)
gdf[months] = gdf[months].multiply(gdf['day_count'], axis=0)

# produce final matrix
result = gdf[['fishery'] + months].groupby('fishery').sum()

# row-normalise
result = result.div(result.sum(axis=1), axis=0)

# Plot the heatmap
# https://seaborn.pydata.org/generated/seaborn.heatmap.html
plt.figure(figsize=(11, 10))
heatmap(result, annot=True, cmap="YlGnBu", cbar=False)
plt.title("Fishery Activity by Month (row normalised)")
plt.xlabel("Month")
plt.ylabel("Fishery")
plt.savefig(f'heatmaps/fisheries_heatmap.png', bbox_inches='tight')