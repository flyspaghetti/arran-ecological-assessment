"""Check raw-to-output joins, numeric results and agreement with the working draft.

metadata/reference_results contains frozen previously delivered tables. These
files are used only here, after all analyses have been recomputed from sources.
"""
from pathlib import Path
import json
import pandas as pd
from pandas.testing import assert_frame_equal
ROOT=Path(__file__).resolve().parents[1]
checks=[]
def check(name,test):
    if not bool(test):raise AssertionError(name)
    checks.append(dict(check=name,passed=True))
def read(path):return pd.read_csv(ROOT/path)

plan=json.loads((ROOT/'metadata/reference_comparisons.json').read_text())
for spec in plan:
    a=read(spec['actual']);b=read('metadata/reference_results/'+spec['reference'])
    cols=spec['columns'];keys=spec['keys']
    a=a[cols].sort_values(keys,na_position='last').reset_index(drop=True)
    b=b[cols].sort_values(keys,na_position='last').reset_index(drop=True)
    assert_frame_equal(a,b,check_dtype=False,check_exact=False,rtol=1e-8,atol=1e-8)
    check('Working draft table reproduced: '+spec['actual'],True)

plants=read('cleaned/plant_observations.csv')
check('405 taxon-bearing plant records',len(plants)==405)
check('Plant record IDs unique',plants.record_id.is_unique)
check('North vegetation has 68 taxon-bearing rows',len(plants[(plants.site=='North')&(plants.group=='plants')])==68)
check('South vegetation has 299 taxon-bearing rows',len(plants[(plants.site=='South')&(plants.group=='plants')])==299)
check('Bog plant table has 38 rows',len(plants[plants.group=='bog_plants'])==38)
events=read('cleaned/insect_events.csv');occ=read('cleaned/insect_occurrences.csv')
check('All insect occurrences link to defined events',occ.event_id.isin(events.event_id).all())
check('Insect event IDs unique',events.event_id.is_unique)
ter=events[events.protocol!='Moth trap']
check('75 daytime invertebrate sampling points',len(ter)==75)
for site,n,total,ticks in [('North',36,304,138),('South',39,207,100)]:
    q=ter[ter.site==site]
    check(site+' point count and catches',(len(q),q.caught_total.sum(),q.caught_ticks.sum())==(n,total,ticks))
water=read('cleaned/water_sites.csv')
check('Nine ponds all have positive catches',len(water[(water.protocol=='Pond dipping')&(water.recorded_catch>0)])==9)
check('South stream retains explicit zero',water[(water.site=='South')&(water.protocol=='Kick sampling')].recorded_catch.iloc[0]==0)
links=read('analysis/site_comparison/tables/host_links_within_candidate_parcels.csv')
check('All linked plants retain source IDs',links.plant_record_id.isin(plants.record_id).all())
check('14 moth labels have in-parcel host links',links.moth_label.nunique()==14)
check('North 10 and South 8 linked labels',links.groupby('site').moth_label.nunique().to_dict()=={'North':10,'South':8})
pressure=read('analysis/management/tables/pressure_resource_positions.csv').fillna('')
pressure=pressure[pressure.site=='South']
check('24 South rhododendron locations',len(pressure)==24)
check('12 species-level rhododendron locations',sum(pressure.identification=='species row')==12)
check('Five exact pond/rhododendron joins',sum(pressure.exact_coordinate_water_events!='')==5)
habitat=read('tables/phase1_record_positions.csv');notes=read('tables/target_note_registry.csv')
check('81 habitat evidence positions',len(habitat)==81)
check('55 target-note locations',len(notes)==55)
nbn=json.loads((ROOT/'audit/nbn_analysis_summary.json').read_text())
check('NBN cached retrieval has 17134 unique records',len(read('cleaned/nbn_background_records.csv'))==17134)
dwce=read('cleaned/dwc_event.csv');dwco=read('cleaned/dwc_occurrence.csv')
check('Darwin Core event IDs unique',dwce.eventID.is_unique)
check('Darwin Core occurrences all link to exported events',dwco.eventID.isin(dwce.eventID).all())
visual=json.loads((ROOT/'audit/visual_numeric_validation.json').read_text())
check('R/Python plotted quantities agree',visual['status']=='passed')
for item in pd.read_csv(ROOT/'metadata/report_output_index.csv').itertuples():
    check(item.report_item+' output generated',(ROOT/item.output).is_file() and (ROOT/item.output).stat().st_size>1000)
result=dict(passed=len(checks),failed=0,checks=checks,reference_role='Frozen working-draft outputs used only for validation, never as analysis inputs.')
(ROOT/'audit/report_validation.json').write_text(json.dumps(result,indent=2))
print(json.dumps(dict(passed=len(checks),failed=0),indent=2))
