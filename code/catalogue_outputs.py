"""Write a catalogue of recomputed analytical tables and runtime versions."""
from pathlib import Path
import csv,json,platform,importlib.metadata
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
catalogue=[]
groups=[('cleaned','Field/historical records','code/build_analysis.py and standard/spatial exports'),('tables','Descriptive/spatial summaries','code/ field and spatial stages'),('analysis/resource_links/tables','Published host associations and local plant matches','analysis/resource_links/analyse_resource_links.py'),('analysis/site_comparison/tables','Common-strategy comparison and feature links','analysis/site_comparison/build_comparison.py'),('analysis/management/tables','Map review, pressure joins and reviewed management judgments','analysis/management/code/')]
for folder,kind,generator in groups:
    for p in sorted((ROOT/folder).glob('*.csv')):
        d=pd.read_csv(p);n=p.name
        if 'occurrence' in n or n in ['plant_observations.csv','habitat_only_observations.csv']:unit='Source observation record; see record/event identifiers'
        elif 'event' in n:unit='Sampling or processing event, as defined by protocol'
        elif 'host_link' in n or 'candidate_host' in n:unit='Published moth-host association matched to a field plant record; sources can repeat the same association'
        elif 'positions' in n or 'target_note' in n:unit='Recorded coordinate position; group/source scope retained'
        elif 'scenario' in n or 'judgment' in n or 'outcome_rules' in n:unit='Reviewed qualitative assessment statement or site/strategy combination'
        elif 'map_unit' in n or 'source_map_unit' in n:unit='Recovered source-map polygon; provisional habitat class'
        else:unit='Defined by grouping/identifier columns; consult DATA_DICTIONARY.md and generator'
        privacy='Restricted external record data' if n in ['nbn_background_records.csv','nbn_selected_feature_records.csv','ati_regional_record_screen.csv'] else 'Private course assessment data or analytical summary'
        catalogue.append(dict(path=str(p.relative_to(ROOT)),rows=len(d),columns=len(d.columns),record_unit=unit,content=kind,generator=generator,access=privacy,column_names=' | '.join(d.columns)))
pd.DataFrame(catalogue).to_csv(ROOT/'metadata/file_catalogue.csv',index=False)
versions={'python':platform.python_version()}
for name in ['pandas','numpy','matplotlib','openpyxl','PyMuPDF','Pillow','shapely','pyproj']:
    versions[name]=importlib.metadata.version(name)
versions['R']=json.loads((ROOT/'audit/r_execution.json').read_text())
(ROOT/'metadata/executed_environment.json').write_text(json.dumps(versions,indent=2))
print('Catalogued',len(catalogue),'generated CSV tables.')
