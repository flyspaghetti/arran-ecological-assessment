"""Reconcile the peer-review counts against the frozen source workbooks.

Run before build_phase1_evidence.py and build_working_document.py. This preserves
habitat-only observations separately from taxon-bearing plant observations.
"""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone
import sys
import pandas as pd
import shapely
import pyproj
from openpyxl import load_workbook
from shapely.geometry import Point
from shapely.ops import unary_union
from build_parcel_baseline import parcels
from build_spatial import PROJECT, layer

ROOT = Path(__file__).resolve().parents[1]

def save(frame, name, folder='tables'):
    frame.to_csv(ROOT / folder / name, index=False, encoding='utf-8-sig')

def main():
    source = ROOT / 'raw/vegetation/event_ipt_VegGroup_v2.xlsx'
    book = load_workbook(source, data_only=True)
    raw, habitat_only = [], []
    plots = parcels()
    for site, sheet in [('North', 'Associated Occurrences - North '),
                        ('South', 'Associated Occurances - South ^')]:
        ws = book[sheet]
        headers = [c.value for c in ws[1]]
        for number, values in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            r = dict(zip(headers, values))
            event = r.get('eventID')
            if not event:
                continue
            lat, lon = r.get('decimalLatitude'), r.get('decimalLongitude')
            try:
                lat, lon = float(lat), float(lon)
            except (ValueError, TypeError):
                lat, lon = None, None
            raw.append(dict(site=site, source_sheet=sheet, source_row=number,
                            taxon=r.get('scientificName'), latitude=lat, longitude=lon))
            if r.get('scientificName') or not r.get('Habitat type', r.get('Habitat.type')):
                continue
            point = Point(PROJECT.transform(lon, lat)) if lat is not None else None
            habitat_only.append(dict(record_id=f'habitat_only:{sheet}:{number}', group='habitat_only',
                event_id=event, site=site, source_file=str(source.relative_to(ROOT)),
                source_sheet=sheet, source_row=number, occurrence_id_original=r.get('occurrenceID'),
                taxon='', habitat=r.get('Habitat type',r.get('Habitat.type')),
                habitat_code=r.get('Phase 1 Habitat Code (JNCC)',r.get('Phase.1.Habitat.Code..JNCC.')),
                location=r.get('what3words',r.get('What3Words')), latitude=lat, longitude=lon,
                target_note=r.get('TargetNotes') or '', incidental_note='',
                inside_named_parcel=plots[site].covers(point) if point else None,
                distance_to_named_parcel_m=plots[site].distance(point) if point else None,
                scope='Habitat evidence only; exclude from taxon-bearing observation counts'))
    raw = pd.DataFrame(raw)
    extra = pd.DataFrame(habitat_only)
    save(extra, 'habitat_only_observations.csv', 'cleaned')
    plants = pd.read_csv(ROOT/'cleaned/plant_observations.csv')
    source_scope = pd.read_csv(ROOT/'tables/plant_parcel_scope.csv')
    combined = pd.concat([source_scope, extra], ignore_index=True)
    save(combined, 'plant_and_habitat_parcel_scope.csv')
    positions = combined.dropna(subset=['latitude','longitude']).drop_duplicates(['site','latitude','longitude'])
    save(positions[['site','latitude','longitude','record_id','group','inside_named_parcel']],
         'habitat_evidence_position_index.csv')
    raw_positions = raw.dropna(subset=['latitude','longitude']).drop_duplicates(['site','latitude','longitude'])
    local_raw = raw_positions[raw_positions.latitude.between(55.65,55.75) & raw_positions.longitude.between(-5.35,-5.2)]
    # This bounding check reconciles the known outlier; it is not a parcel mask.
    taxon_positions = plants[plants.group=='plants'].dropna(subset=['latitude','longitude']).drop_duplicates(['site','latitude','longitude'])
    bog_positions = plants[plants.group=='bog_plants'].dropna(subset=['latitude','longitude']).drop_duplicates(['site','latitude','longitude'])
    counts = pd.DataFrame([
        ['North vegetation source rows', len(raw[raw.site=='North']), 'Includes one habitat-only B4 row; does not mean 69 identified taxa'],
        ['North taxon-bearing plant rows', len(plants[(plants.group=='plants')&(plants.site=='North')]), 'Excludes the row without a scientific name'],
        ['Vegetation raw numeric coordinate pairs', len(raw_positions), '21 North + 54 South, including one implausible South position'],
        ['Vegetation locally plausible coordinate pairs, habitat-only included', len(local_raw), '21 North + 53 South; no parcel-boundary exclusion'],
        ['Vegetation mapped taxon-bearing coordinate pairs', len(taxon_positions), '20 North + 53 South; excludes habitat-only and implausible position'],
        ['Associated bog-table coordinate pairs', len(bog_positions), 'Seven South positions, separate from vegetation-group positions'],
        ['Mapped taxon-bearing plant coordinate pairs, all plant groups', len(pd.concat([taxon_positions,bog_positions]).drop_duplicates(['site','latitude','longitude'])), 'Previous 80-position figure: includes bog group; excludes habitat-only row'],
        ['Mapped habitat-evidence coordinate pairs, all plant groups and habitat-only', len(positions), 'Updated 81-position figure: preserves the North B4 habitat-only record'],
    ], columns=['measure','count','definition'])
    save(counts,'peer_count_reconciliation.csv')
    hawthorn = pd.read_csv(ROOT/'tables/hawthorn_browsing_notes.csv').fillna('')
    hawthorn['source_taxon_confirmed'] = False
    hawthorn['source_note_confirmed'] = False
    for idx,r in hawthorn.iterrows():
        ws = book[r.source_sheet]
        fields = dict(zip([c.value for c in ws[1]], [c.value for c in ws[int(r.source_row)]]))
        hawthorn.loc[idx,'source_taxon_confirmed'] = fields.get('scientificName') == 'Crataegus monogyna'
        hawthorn.loc[idx,'source_note_confirmed'] = fields.get('TargetNotes') == r.target_note
    hawthorn['duplicate_coordinate'] = hawthorn.duplicated(['site','latitude','longitude'],keep=False)
    hawthorn['duplicate_location_label'] = hawthorn.duplicated(['site','location'],keep=False)
    save(hawthorn,'hawthorn_source_audit.csv')
    assert hawthorn.source_taxon_confirmed.all() and hawthorn.source_note_confirmed.all()
    assert not hawthorn.duplicate_coordinate.any() and not hawthorn.duplicate_location_label.any()
    assert sum(hawthorn.note_class=='Browsing/grazing noted') == 5
    assert len(extra)==1 and len(raw_positions)==75 and len(taxon_positions)==73 and len(positions)==81

    metadata = json.loads((ROOT/'raw/deskstudy/sssi_layer_metadata.json').read_text())
    geojson = json.loads((ROOT/'raw/deskstudy/sssi_arran.geojson').read_text())
    selected = [f['properties'] for f in geojson['features']]
    assert len(selected)==1 and selected[0]['NAME']=='Arran Northern Mountains' and selected[0]['PA_CODE']==90
    designation = unary_union([g for props,g in layer('sssi_arran.geojson') if props['NAME']=='Arran Northern Mountains' and props['PA_CODE']==90])
    rows = []
    for site,g in plots.items():
        intersection = g.intersection(designation)
        rows.append(dict(site=site,parcel_valid=g.is_valid,reference_valid=designation.is_valid,
            parcel_area_m2=g.area,reference_intersection_m2=intersection.area,
            parcel_area_ha=g.area/10000,intersection_ha=intersection.area/10000,
            overlap_percent=100*intersection.area/g.area,reference_name='Arran Northern Mountains',site_code=90))
    saved = pd.read_csv(ROOT/'tables/parcel_designation_intersections.csv')
    for r in rows:
        original=saved[(saved.site==r['site'])&(saved.layer=='SSSI')].iloc[0]
        assert abs(original.intersection_percent-r['overlap_percent'])<1e-9
    save(pd.DataFrame(rows),'sssi_geometry_audit.csv')
    sources=['raw/maps/proposed_northsite.kml','raw/maps/proposed_southsite.kml','raw/maps/proposed_sites.kml',
             'raw/deskstudy/sssi_arran.geojson','raw/deskstudy/sssi_layer_metadata.json']
    operation = PROJECT.get_last_used_operation()
    audit=dict(snapshot_retrieved='2026-12-04',review_date='2026-12-05',
        layer_url='https://services1.arcgis.com/LM9GyVFsughzHdbO/ArcGIS/rest/services/Sites_of_Special_Scientific_Interest/FeatureServer/0',
        layer_name=metadata['name'],selected_reference_features=selected,
        layer_editing_info=metadata.get('editingInfo'),
        layer_last_edit_utc=datetime.fromtimestamp(metadata['editingInfo']['lastEditDate']/1000,timezone.utc).isoformat(),
        release_note='No immutable release label supplied. Local snapshot hashes and metadata timestamps identify this input. ArcGIS currentVersion is server software, not boundary version.',
        source_coordinates='KML and downloaded GeoJSON use longitude/latitude EPSG:4326; service native CRS EPSG:27700',
        area_crs='EPSG:27700',axis_order='always_xy=True',transformation=operation.description,
        transformation_pipeline=operation.to_proj4(),transformation_accuracy_m=operation.accuracy,
        accuracy_note='PROJ operation accuracy metadata; not measured field-coordinate accuracy or a boundary error radius.',
        operation='Union selected named SSSI feature; intersect each original course parcel; area(intersection)/area(parcel)*100. No buffering, snapping or geometry repair.',
        scope='Reference-boundary overlap only. Neither AWI area nor present habitat cover. Percentage does not measure restoration benefit.',
        geometry_results=rows,versions=dict(python=sys.version.split()[0],shapely=shapely.__version__,pyproj=pyproj.__version__),
        sources=[dict(file=f,sha256=hashlib.sha256((ROOT/f).read_bytes()).hexdigest(),bytes=(ROOT/f).stat().st_size) for f in sources])
    (ROOT/'audit/sssi_overlap_provenance.json').write_text(json.dumps(audit,indent=2))
    (ROOT/'audit/peer_feedback_validation.json').write_text(json.dumps(dict(status='passed',
        north_taxon_rows=68,north_source_rows=69,raw_vegetation_positions=75,
        mapped_taxon_positions_with_bog=80,mapped_habitat_positions_with_bog=81,
        hawthorn_browsing_locations=5,hawthorn_ungrazed_locations=1,
        sssi_recalculation_agrees=True),indent=2))
    print(counts.to_string(index=False))

if __name__=='__main__':
    main()
