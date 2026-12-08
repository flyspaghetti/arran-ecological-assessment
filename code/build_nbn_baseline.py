"""Summarise the cached NBN background search and compare uncertainty locally.

Centre points are never treated as confirmed parcel occurrences when positional
uncertainty crosses a parcel edge. No site geometry is sent to the service.
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import math
import warnings

import pandas as pd
from shapely.geometry import Point

from build_parcel_baseline import parcels
from build_spatial import ROOT, PROJECT, csv

TARGETS = {'Sciurus vulgaris','Aquila chrysaetos','Circus cyaneus','Rhododendron ponticum',
           'Reynoutria japonica','Fallopia japonica','Denticucullus pygmina','Salix aurita'}


def normal(value):
    if value is None:return ''
    if isinstance(value,list):return '|'.join(map(str,value))
    return str(value)


def main():
    warnings.filterwarnings('ignore',category=DeprecationWarning)
    manifest=json.loads((ROOT/'audit/nbn_retrieval_manifest.json').read_text())
    all_records=[]
    for source in manifest['pages']:
        all_records.extend(json.loads((ROOT/source['file']).read_text())['occurrences'])
    if len(all_records)!=manifest['total_records'] or len({r['uuid'] for r in all_records})!=len(all_records):
        raise ValueError('NBN retrieval coverage mismatch')
    plots=parcels();rows=[]
    field_start=datetime(2026,9,13,tzinfo=timezone.utc)
    for original in all_records:
        lat=original.get('decimalLatitude');lon=original.get('decimalLongitude')
        r=original.get('coordinateUncertaintyInMeters');r=float(r) if r is not None else math.nan
        if not (r>0 and math.isfinite(r)):r=math.nan
        date_raw=original.get('eventDate');date='';date_end='';prior='unresolved'
        end_raw=original.get('eventDateEnd')
        end=None
        if isinstance(end_raw,(int,float)):
            try:end=datetime.fromtimestamp(end_raw/1000,timezone.utc);date_end=end.strftime('%Y-%m-%d')
            except (ValueError,OSError,OverflowError):pass
        if isinstance(date_raw,(int,float)):
            try:
                d=datetime.fromtimestamp(date_raw/1000,timezone.utc);date=d.strftime('%Y-%m-%d')
                if d>=field_start:prior='on or after field survey'
                elif end is not None and end>=field_start:prior='date interval overlaps field survey start'
                else:prior='before field survey'
            except (ValueError,OSError,OverflowError):pass
        year=original.get('year')
        if prior=='unresolved' and isinstance(year,int) and year<=2025:prior='before field survey (year only)'
        status=normal(original.get('occurrenceStatus')).lower()
        basis=normal(original.get('basisOfRecord'))
        eligible=not ('absent' in status or 'fossil' in basis.lower())
        verification=normal(original.get('identificationVerificationStatus'))
        accepted=verification.lower().startswith('accepted')
        row=dict(nbn_uuid=original['uuid'],occurrence_id_original=normal(original.get('occurrenceID')),
                 scientific_name=normal(original.get('scientificName')),common_name=normal(original.get('vernacularName')),
                 taxon_id=normal(original.get('taxonConceptID')),taxon_rank=normal(original.get('taxonRank')),
                 kingdom=normal(original.get('kingdom')),class_name=normal(original.get('classs')),
                 order_name=normal(original.get('order')),family=normal(original.get('family')),
                 species_groups=normal(original.get('speciesGroups')),date=date,date_end=date_end,year=year,
                 date_relation=prior,occurrence_status_source=status or 'not supplied',basis_of_record=basis,
                 ecologically_eligible=eligible,verification_status=verification,accepted_by_provider=accepted,
                 latitude=lat,longitude=lon,coordinate_uncertainty_m=r,
                 grid_reference=normal(original.get('gridReference')),
                 data_resource_uid=normal(original.get('dataResourceUid')),data_resource_name=normal(original.get('dataResourceName')),
                 data_provider=normal(original.get('dataProviderName')),license=normal(original.get('license')),
                 reference=normal(original.get('references')),geospatial_status=normal(original.get('spatiallyValid')),
                 sensitive_source_flag=normal(original.get('sensitive')))
        if lat is not None and lon is not None:
            point=Point(PROJECT.transform(lon,lat))
            for site,plot in plots.items():
                inside=plot.covers(point);boundary=plot.boundary.distance(point);distance=plot.distance(point)
                if normal(original.get('spatiallyValid')).lower() in {'false','0'}:scope='source flags coordinates invalid'
                elif math.isnan(r):scope='centre inside; uncertainty unknown' if inside else 'background; uncertainty unknown'
                elif inside and r<=boundary:scope='uncertainty radius contained in parcel'
                elif inside:scope='centre inside; uncertainty crosses boundary'
                elif distance<=r:scope='uncertainty may overlap parcel'
                else:scope='background only'
                row[site.lower()+'_spatial_scope']=scope
                row[site.lower()+'_centre_inside']=inside
                row[site.lower()+'_centre_distance_to_parcel_m']=distance
        rows.append(row)
    frame=pd.DataFrame(rows)
    frame.to_csv(ROOT/'cleaned/nbn_background_records.csv',index=False,encoding='utf-8-sig')
    historical=frame[frame.ecologically_eligible & frame.date_relation.str.startswith('before')]
    coverage=[];taxa=[]
    for site in ['North','South']:
        scope=site.lower()+'_spatial_scope'
        for label,part in historical.groupby(scope):
            coverage.append(dict(site=site,spatial_scope=label,record_rows=len(part),taxon_labels=part.scientific_name.nunique(),
                                 provider_accepted_rows=int(part.accepted_by_provider.sum()),
                                 year_min=part.year.min(),year_max=part.year.max()))
        for (name,label),part in historical.groupby(['scientific_name',scope]):
            taxa.append(dict(site=site,scientific_name=name,spatial_scope=label,record_rows=len(part),
                             provider_accepted_rows=int(part.accepted_by_provider.sum()),year_min=part.year.min(),year_max=part.year.max(),
                             smallest_reported_uncertainty_m=part.coordinate_uncertainty_m.min(),
                             source_datasets='|'.join(sorted(set(part.data_resource_name))),
                             representative_uuid=part.nbn_uuid.iloc[0]))
    csv(pd.DataFrame(coverage),'nbn_parcel_precision_summary.csv')
    csv(pd.DataFrame(taxa),'nbn_historical_taxon_scope.csv')
    datasets=frame.groupby(['data_resource_uid','data_resource_name','data_provider','license'],dropna=False).agg(
        record_rows=('nbn_uuid','size'),taxon_labels=('scientific_name','nunique'),year_min=('year','min'),year_max=('year','max')).reset_index()
    csv(datasets,'nbn_dataset_attribution.csv')
    verification=frame.groupby(['verification_status','accepted_by_provider'],dropna=False).size().reset_index(name='record_rows')
    csv(verification,'nbn_verification_summary.csv')
    bins=pd.cut(frame.coordinate_uncertainty_m,[0,100,1000,10000,float('inf')],labels=['<=100 m','100–1000 m','1000–10000 m','>10000 m'])
    precision=bins.value_counts(sort=False).rename_axis('reported_uncertainty').reset_index(name='record_rows')
    precision=pd.concat([precision,pd.DataFrame([dict(reported_uncertainty='unknown / zero not treated as exact',record_rows=int(frame.coordinate_uncertainty_m.isna().sum()))])],ignore_index=True)
    csv(precision,'nbn_record_precision.csv')
    # A bounded screening set, not a claim to have classified all 1337 taxon labels.
    targets=historical[historical.scientific_name.isin(TARGETS) |
                       historical.order_name.isin(['Odonata','Chiroptera']) |
                       historical.species_groups.str.contains('Bats',case=False)].copy()
    csv(targets,'nbn_selected_feature_records.csv')
    target_summary=targets.groupby(['scientific_name','common_name'],dropna=False).agg(record_rows=('nbn_uuid','size'),
          provider_accepted_rows=('accepted_by_provider','sum'),year_min=('year','min'),year_max=('year','max'),
          minimum_uncertainty_m=('coordinate_uncertainty_m','min')).reset_index()
    csv(target_summary,'nbn_selected_feature_summary.csv')
    result=dict(background_record_rows=len(frame),background_taxon_labels=frame.scientific_name.nunique(),
                eligible_pre_field_rows=len(historical),source_dataset_rows=len(datasets),
                unknown_date_rows=int((frame.date_relation=='unresolved').sum()),
                on_or_after_field_rows=int((frame.date_relation=='on or after field survey').sum()),
                date_interval_overlaps_field_start_rows=int((frame.date_relation=='date interval overlaps field survey start').sum()),
                invalid_source_coordinate_rows=int(frame.geospatial_status.str.lower().isin(['false','0']).sum()),
                unknown_or_zero_uncertainty_rows=int(frame.coordinate_uncertainty_m.isna().sum()),
                selection_scope='Selected previously identified features plus Odonata/bat records; not an exhaustive statutory list',
                positional_interpretation='Uncertainty radius containment is a conservative local screening rule, not proof that historical use or current occupancy is confirmed',
                query_limitation='2 km query uses supplied/generalised record centres; records with centres outside it may still have uncertainty overlapping parcels')
    (ROOT/'audit/nbn_analysis_summary.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2));print(target_summary.to_string(index=False))


if __name__=='__main__':main()
