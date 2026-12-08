"""Trace co-located pressure and resource observations without pseudo-replication."""
from pathlib import Path
import json
import pandas as pd
from shapely.geometry import shape,Point

ROOT=Path(__file__).resolve().parents[1]
p=pd.read_csv(ROOT/'inputs/plant_parcel_scope.csv').fillna('')
p=p[p.inside_named_parcel.astype(str).str.lower()=='true'].copy()
h=pd.read_csv(ROOT/'inputs/host_links_within_candidate_parcels.csv').fillna('')
w=pd.read_csv(ROOT/'inputs/water_sites.csv').fillna('')
units=json.loads((ROOT/'maps/south_original_habitat_paths.geojson').read_text())['features']
u=[(f['properties'],shape(f['geometry'])) for f in units]
rows=[];links=[]
for (site,lat,lon),g in p.groupby(['site','latitude','longitude']):
    species=g[g.taxon.str.contains(r'Rhododendr(?:on|um) ponticum',case=False,regex=True)]
    notes=g[g.target_note.str.contains('rhododend',case=False)]
    if species.empty and notes.empty:continue
    candidates=h[(h.site==site)&(h.latitude==lat)&(h.longitude==lon)]
    water=w[(w.site==site)&(w.latitude==lat)&(w.longitude==lon)]
    point=Point(float(lon),float(lat))
    mapped=[prop['unit_id']+':'+prop['source_label'] for prop,geom in u if site=='South' and geom.covers(point)]
    woody=g[g.taxon.str.contains(r'^(?:Betula |Alnus |Sorbus |Crataegus |Quercus |Fraxinus )',regex=True)]
    rid=f'RP{len(rows)+1:02d}'
    rows.append(dict(pressure_position_id=rid,site=site,latitude=lat,longitude=lon,
        location_labels=' | '.join(sorted(set(g.location))),
        identification='species row' if len(species) else 'genus-level target note',
        rhododendron_record_ids='|'.join(species.record_id),
        rhododendron_dafor=' | '.join(sorted(set(species.dafor))),
        note_record_ids='|'.join(notes.record_id),
        field_habitats=' | '.join(sorted(set(g.habitat))),
        co_recorded_native_woody_taxa=' | '.join(sorted(set(woody.taxon))),
        candidate_host_plant_taxa=' | '.join(sorted(set(candidates.plant_label))),
        candidate_moth_labels=' | '.join(sorted(set(candidates.moth_label))),
        exact_coordinate_water_events='|'.join(water.event_id),
        source_mapped_units=' | '.join(mapped),
        all_local_plant_record_ids='|'.join(g.record_id),
        interpretation='Co-recorded resources guide treatment footprint and recovery monitoring'))
    for r in candidates.drop_duplicates(['moth_label','plant_record_id']).itertuples():
        links.append(dict(pressure_position_id=rid,site=site,moth_label=r.moth_label,
            host_plant=r.plant_label,plant_record_id=r.plant_record_id,
            match_level=r.match_level,relation='same recorded coordinate as pressure; candidate host relation'))
out=pd.DataFrame(rows);out.to_csv(ROOT/'tables/pressure_resource_positions.csv',index=False)
pd.DataFrame(links).to_csv(ROOT/'tables/pressure_candidate_host_trace.csv',index=False)
summary=[]
for site,g in out.groupby('site'):
    summary.append(dict(site=site,pressure_note_or_species_positions=len(g),
        species_identified_positions=sum(g.identification=='species row'),
        positions_with_candidate_host_plants=sum(g.candidate_host_plant_taxa!=''),
        positions_with_native_woody_records=sum(g.co_recorded_native_woody_taxa!=''),
        positions_exactly_matching_water_event=sum(g.exact_coordinate_water_events!=''),
        counting_unit='unique supplied coordinate within candidate parcel; no effort-standardised slope comparison'))
pd.DataFrame(summary).to_csv(ROOT/'tables/pressure_resource_summary.csv',index=False)
print(pd.DataFrame(summary).to_string(index=False))
print(out[out.identification=='species row'][['pressure_position_id','rhododendron_dafor','candidate_host_plant_taxa','co_recorded_native_woody_taxa','exact_coordinate_water_events','source_mapped_units']].to_string(index=False))
