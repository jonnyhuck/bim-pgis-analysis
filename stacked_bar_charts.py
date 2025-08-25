"""
This produces stacked bar charts for fishing effort (time) per month by fishery

@author jonnyhuck
"""

from numpy import zeros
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

# group into participant & Spray Pattern
gdf = gdf[['id_participant', 'spray_count', 'fishery', 'months', 'day_count']].groupby(['id_participant', 'spray_count']).min()

# load months in there
gdf[months] = gdf.apply(get_month_count, axis=1)

# get days per month and then update the monthly values using that figure
gdf['day_count'] /= gdf[months].sum(axis=1)
gdf[months] = gdf[months].multiply(gdf['day_count'], axis=0)

# produce final matrix (transpose)
result = gdf[['fishery'] + months].groupby('fishery').sum().T

# Plot the stacked bar chart
result.plot(kind='bar', stacked=True, figsize=(12, 6))
plt.title('Monthly Fishery Activity', fontsize=16)
plt.xlabel('Month', fontsize=14)
plt.ylabel('Number of Fishing Days', fontsize=14)
plt.legend(title='Fishery', bbox_to_anchor=(1.05, 1), loc='upper left')
plt.savefig(f'heatmaps/stacked_bar.png', bbox_inches='tight')

# clear
plt.close()

# row-normalise
result = result.div(result.sum(axis=1), axis=0)

# Plot the stacked bar chart
result.plot(kind='bar', stacked=True, figsize=(12, 6))
plt.title('Monthly Fishery Activity', fontsize=16)
plt.xlabel('Month', fontsize=14)
plt.ylabel('Proportion of Fishing Days', fontsize=14)
plt.legend(title='Fishery', bbox_to_anchor=(1.05, 1), loc='upper left')
plt.savefig(f'heatmaps/stacked_bar_norm.png', bbox_inches='tight')