# bim-pgis-analysis
Scripts for analysis of PGIS data from Tray et al., (2025)

This repository contains the scripts used in production of the maniscript _"Participatory mapping of small fishing vessel activities for marine spatial planning"_ and other presentations and reports related this this research.

Below they are listed by output type:

## Data
Due to the confidentiality of the raw data, unfortunately the original datasets cannot be released. These scripts are therefore included for research transparency, but cannot be used to reproduce the original figures.

## Scripts
### Maps
* `map_by_participant_count.py` produces a raster dataset (GeoTiff) in which each cell value is the number of participants that contributed data to that cell.
* `map_by_time.py` produces a raster dataset (GeoTiff) in which each cell value is the total amount of fishing time reported by the participants that contributed data to that cell.
* `map_uncertainty_bayes.py` produces a raster dataset (GeoTiff) in which each cell value is the level of uncertainty associated with the data collected in this cell. This is calculated using Bayes Theorem to combine validations scores for each participant (see manuscript for details).

### Other Figures
* `heatmap_fishing_effort.py` produces an image (PNG) containing a heatmap table representing the amount of fishing effort by fishery type and month.
* `stacked_bar_charts.py` produces two images (PNG) containing stacked bar charts representing monthly fishing activity per fishery (one normalised, one 'raw')

### Data Tables
* `table_vessels_per_marine_area.py` produces a CSV table describing the number of vessels per marine area.
* `table_time_per_marine_area.py` produces a CSV table describing the amount of fishing time per marine area.
