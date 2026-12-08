"""Use the three original Learn KML files to complete local parcel analysis."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import pandas as pd
from shapely.geometry import Polygon, Point, mapping
from shapely.ops import transform, unary_union

from build_spatial import ROOT, GIS, PROJECT, BACK, layer, draw_layer, polygons, csv

NS = {"k":"http://www.opengis.net/kml/2.2"}


def kml_polygons(path):
    rows = []
    for item in ET.parse(path).findall('.//k:Placemark', NS):
        for poly in item.findall('.//k:Polygon', NS):
            def ring(name):
                values = poly.findtext(name+'/k:LinearRing/k:coordinates', '', NS)
                return [tuple(map(float, p.split(',')[:2])) for p in values.split()]
            outer = ring('k:outerBoundaryIs')
            holes = []
            for inner in poly.findall('k:innerBoundaryIs/k:LinearRing/k:coordinates', NS):
                holes.append([tuple(map(float,p.split(',')[:2])) for p in inner.text.split()])
            if outer:
                rows.append((item.findtext('k:name','',NS),Polygon(outer,holes)))
    return rows


def parcels():
    return {site:unary_union([transform(PROJECT.transform,g) for _,g in kml_polygons(ROOT/f'raw/maps/proposed_{site.lower()}site.kml')])
            for site in ['North','South']}


def main():
    warnings.filterwarnings('ignore', category=DeprecationWarning)
    plots = parcels()
    combined = unary_union([transform(PROJECT.transform,g) for _,g in kml_polygons(ROOT/'raw/maps/proposed_sites.kml')])
    agreement = unary_union(list(plots.values())).symmetric_difference(combined).area
    if agreement > .01:
        raise ValueError('Combined and split KML boundaries differ: '+str(agreement))
    features = [dict(type='Feature',geometry=mapping(transform(BACK.transform,g)),properties=dict(site=s,area_ha=g.area/10000,source='Original Learn KML')) for s,g in plots.items()]
    (ROOT/'cleaned/spatial/proposed_parcels.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=features)))
    source_layers={'SSSI':layer('sssi_arran.geojson'),'SPA':layer('spa_arran.geojson'), 'AWI':layer('awi_northern_arran_context.geojson'),
                   'SAC':layer('sac_context.geojson'),'LNR':layer('lnr_context.geojson')}
    overlay=[]
    for site,plot in plots.items():
        for category,items in source_layers.items():
            if category=='AWI':
                bins=sorted(set(p.get('ANTIQUITY','') for p,g in items))
                groups=[(b,[(p,g) for p,g in items if p.get('ANTIQUITY','')==b]) for b in bins]
            else:
                groups=[('All returned polygons',items)]
            for group,items in groups:
                union=unary_union([g for _,g in items]);area=plot.intersection(union).area
                overlay.append(dict(site=site,parcel_area_ha=plot.area/10000,layer=category,category=group,
                                    intersection_ha=area/10000,intersection_percent=100*area/plot.area,
                                    minimum_distance_m=plot.distance(union) if not union.is_empty else None,
                                    interpretation='Parcel-to-reference-polygon result; AWI is inventory, not current habitat area'))
    frame=pd.DataFrame(overlay);csv(frame,'parcel_designation_intersections.csv')
    positions=pd.read_csv(ROOT/'tables/survey_positions_protected_overlay.csv');records=[]
    for row in positions.to_dict('records'):
        point=Point(row['easting'],row['northing']);plot=plots[row['site']]
        row['inside_named_parcel']=plot.covers(point)
        row['distance_to_named_parcel_m']=plot.distance(point)
        row['distance_to_parcel_boundary_m']=plot.boundary.distance(point)
        row['within_30m_parcel_boundary']=plot.boundary.distance(point)<=30
        row['other_parcels_covering_position']='|'.join(s for s,g in plots.items() if s!=row['site'] and g.covers(point))
        row['scope_note']='Inside original candidate parcel' if row['inside_named_parcel'] else 'Outside named parcel; retain as surrounding/boundary record, verify original location'
        records.append(row)
    scoped=pd.DataFrame(records);csv(scoped,'survey_positions_parcel_scope.csv')
    coverage=scoped.groupby(['site','source_type']).agg(recorded_positions=('position_id','size'),inside_named_parcel=('inside_named_parcel','sum'),near_boundary=('within_30m_parcel_boundary','sum')).reset_index()
    csv(coverage,'parcel_survey_coverage.csv')
    # A direct habitat inventory of observations, without interpolating polygons.
    plants=pd.read_csv(ROOT/'cleaned/plant_observations.csv');plant_rows=[]
    for row in plants.to_dict('records'):
        if pd.notna(row['latitude']) and pd.notna(row['longitude']):
            point=Point(PROJECT.transform(row['longitude'],row['latitude']));inside=plots[row['site']].covers(point);distance=plots[row['site']].distance(point)
            status='inside candidate parcel' if inside else 'surrounding record / location to check'
        else:inside=None;distance=None;status='location missing'
        row.update(parcel_scope=status,inside_named_parcel=inside,distance_to_named_parcel_m=distance);plant_rows.append(row)
    csv(pd.DataFrame(plant_rows),'plant_parcel_scope.csv')
    # Update the main context figure with actual candidate outlines.
    colors={'North':'#157c84','South':'#b45c30'}
    bbox=unary_union(list(plots.values())).bounds
    fig,axes=plt.subplots(1,2,figsize=(13,7))
    extents=[(bbox[0]-400,bbox[1]-800,bbox[2]+1300,bbox[3]+400),(bbox[0]-100,bbox[1]-100,bbox[2]+100,bbox[3]+100)]
    for ax,extent,title in zip(axes,extents,['Candidate parcels and designation context','Survey records relative to original parcel outlines']):
        ax.set_facecolor('#fafaf7');draw_layer(ax,source_layers['SSSI'],extent,'#9f84b8',alpha=.22)
        draw_layer(ax,source_layers['SPA'],extent,'#426d9b',alpha=.25,hatch='//')
        draw_layer(ax,source_layers['AWI'],extent,'#569744',alpha=.35,zorder=2)
        for site,g in plots.items():
            for poly in polygons(g):
                x,y=poly.exterior.xy;ax.plot(x,y,color=colors[site],linewidth=1.8,zorder=5)
            part=scoped[scoped.site==site];ax.scatter(part.easting,part.northing,c=colors[site],s=12,alpha=.8,edgecolor='white',linewidth=.2,zorder=4)
            label=g.representative_point();ax.text(label.x,label.y,site,ha='center',fontsize=12,color=colors[site],fontweight='bold',bbox=dict(facecolor='white',alpha=.8,edgecolor='none'))
        ax.set_xlim(extent[0],extent[2]);ax.set_ylim(extent[1],extent[3]);ax.set_aspect('equal');ax.ticklabel_format(style='plain',useOffset=False)
        ax.xaxis.set_major_locator(MaxNLocator(4));ax.yaxis.set_major_locator(MaxNLocator(5));ax.tick_params(axis='x',labelrotation=25)
        ax.set_xlabel('Easting (British National Grid, m)');ax.set_ylabel('Northing (m)');ax.set_title(title,fontsize=10)
        sx,sy=extent[0]+100,extent[1]+130;ax.plot([sx,sx+500],[sy,sy],color='#222',linewidth=2);ax.text(sx,sy+40,'500 m',fontsize=8)
    fig.legend(handles=[Patch(facecolor='#9f84b8',alpha=.4,label='Arran Northern Mountains SSSI'),Patch(facecolor='#426d9b',alpha=.4,hatch='//',label='Arran Moors SPA'),Patch(facecolor='#569744',alpha=.5,label='Ancient Woodland Inventory categories')],loc='lower center',bbox_to_anchor=(.5,.055),ncol=3,frameon=False,fontsize=8)
    fig.suptitle('Original candidate boundaries, survey positions and published reference polygons',fontsize=13)
    fig.text(.02,.012,'Course KML downloaded from Learn 4 Dec 2026. NatureScot / OS credits retained in source metadata.\nAreas describe parcel/reference intersections. They are not Phase I habitat-cover estimates; outside records remain traceable.',fontsize=7)
    fig.tight_layout(rect=(0,.13,1,.94));fig.savefig(ROOT/'figures/protected_context_and_survey_positions.png',dpi=180);plt.close(fig)
    result=dict(split_combined_difference_m2=agreement,parcels={s:dict(area_ha=g.area/10000,valid=g.is_valid) for s,g in plots.items()},
                source='Learn / Professional Skills / EcIA assignment details',spatial_crs='EPSG:27700',
                source_note='Three downloaded original KML files agree; full Phase I habitat subdivision still needed')
    (ROOT/'audit/parcel_analysis_summary.json').write_text(json.dumps(result,indent=2))
    print(frame.round(2).to_string(index=False));print(coverage.to_string(index=False))


if __name__=='__main__':main()
