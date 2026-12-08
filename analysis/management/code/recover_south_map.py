"""Recover ORIGINAL habitat paths from the supplied South GeoPDF.

Uses the named source layer once. Includes source paths with zero opacity or
PDF 'n' (end without paint), retaining this provenance. No point interpolation.
The recovered classifications are the map author's broad labels, not a new
field-verified Phase I survey. Run from any directory; requires PyMuPDF,
numpy, pandas, shapely, pyproj, matplotlib.
"""
from pathlib import Path
import json, re, hashlib, warnings
import fitz
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import Polygon, Point, shape, mapping, box
from shapely.ops import transform, unary_union
from shapely import make_valid
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Patch

ROOT = Path(__file__).resolve().parents[1]
warnings.filterwarnings('ignore',category=DeprecationWarning)
SRC = ROOT/'inputs/Method_map_1_original.pdf'
doc = fitz.open(SRC)
page = doc[0]
# The original PDF supplies all four GPTS/LPTS control points and the viewport.
vp = doc.xref_get_key(page.xref, 'VP')[1]
gpts = list(map(float, re.search(r'/GPTS\[([^]]+)\]', vp)[1].split()))
lpts = list(map(float, re.search(r'/LPTS\[([^]]+)\]', vp)[1].split()))
bbox = list(map(float, re.search(r'/BBox\[([^]]+)\]', vp)[1].split()))
x0, y0, x1, y1 = bbox
top, bottom = page.rect.height-y1, page.rect.height-y0
pdf_pts = np.array([[x0+u*(x1-x0), bottom-v*(bottom-top), 1]
                    for u,v in zip(lpts[::2],lpts[1::2])])
wm = Transformer.from_crs(4326,3857,always_xy=True)
bn = Transformer.from_crs(3857,27700,always_xy=True)
ll = Transformer.from_crs(27700,4326,always_xy=True)
world_pts = np.array([wm.transform(lon,lat) for lat,lon in zip(gpts[::2],gpts[1::2])])
coeff = np.linalg.lstsq(pdf_pts,world_pts,rcond=None)[0]
fit_error = np.sqrt(((pdf_pts@coeff-world_pts)**2).sum(axis=1))
def georef(x,y):
    x=np.asarray(x);y=np.asarray(y)
    q=np.stack([x,y,np.ones_like(x)],axis=-1)@coeff
    return bn.transform(q[...,0],q[...,1])

# Restore painting only in a temporary in-memory copy to expose 'n' paths to
# PyMuPDF. Original bytes stay unchanged. The named layer precedes the PDF's
# duplicate clipped rendering pass; using it once avoids double counting.
streams=[]
for i in range(1,doc.xref_length()):
    if doc.xref_is_stream(i):
        s=doc.xref_stream(i).decode('latin1')
        if '/OC /Layer_15 BDC' in s and '0.93333' in s:
            streams.append((i,s))
assert len(streams)==1
ix,s=streams[0]
start=s.index('/OC /Layer_15 BDC')
end=s.index('\nQ\nq\n',start)
segment=s[start:end]
restored=segment.replace('h\nn\n','h\nf*\n').replace('h\nS\n','h\nf*\n')
doc.update_stream(ix,(s[:start]+restored+s[end:]).encode('latin1'))
drawings=doc[0].get_drawings()
classes={
 (1.0,.93333,.39608):('Scrub','A2 broad class; subtype to check'),
 (.79608,.92549,.76863):('Woodland','A1 broad class; subtype to check'),
 (.49412,.69020,.83529):('Tall fern and bracken','C1 candidate'),
 (.74510,.72549,.85882):('Wet modified bog','E1.7 source label'),
}
# Verify each label against its ORIGINAL legend swatch. Conventional habitat
# colours differ from this map's colours and cannot be used as a substitute.
legenddoc=fitz.open(SRC)
legenddoc.update_stream(ix,s.replace('h\nn\n','h\nf*\n').replace('h\nS\n','h\nf*\n').encode('latin1'))
legend=[]
for d in legenddoc[0].get_drawings():
    if d.get('layer')!='Legend' or d.get('fill') is None:continue
    for block in legenddoc[0].get_text('blocks'):
        label=block[4].strip()
        if label not in {v[0] for v in classes.values()}:continue
        if abs((block[1]+block[3])/2-d['rect'].y0-d['rect'].height/2)<3 and 0<block[0]-d['rect'].x1<10:
            expected=next(k for k,v in classes.items() if v[0]==label)
            assert max(abs(a-b) for a,b in zip(expected,d['fill']))<.0001
            legend.append(dict(label=label,source_rgb=list(expected),legend_y=d['rect'].y0))
assert len({x['label'] for x in legend})==4
(ROOT/'maps/source_legend_verified.json').write_text(json.dumps(legend,indent=2))
features=[];seen=[]
for d in drawings:
    if d.get('layer')!='SIte habitat areas' or d.get('fill') is None:continue
    closest=min(classes,key=lambda c:sum((a-b)**2 for a,b in zip(c,d['fill'])))
    if max(abs(a-b) for a,b in zip(closest,d['fill']))>.0001:continue
    # Habitat paths contain straight segments. Reject other path types rather
    # than silently approximate curves or combine disconnected rings.
    if not d['items'] or any(x[0]!='l' for x in d['items']):continue
    coords=[tuple(d['items'][0][1])]+[tuple(x[2]) for x in d['items']]
    if len(coords)<4:continue
    p=make_valid(Polygon(coords))
    if p.is_empty or p.area<1:continue
    if any(p.equals(g) for g in seen):continue
    seen.append(p)
    p=transform(georef,p)
    label,code=classes[closest]
    features.append(dict(type='Feature',geometry=mapping(transform(ll.transform,p)),properties=dict(
        unit_id=f'SM{len(features)+1:02d}',source_label=label,phase1_crosswalk=code,
        source='Vegetation group Method map 1.pdf, dated 28 Nov 2026',
        source_layer='SIte habitat areas',source_fill_rgb=list(closest),
        original_render_opacity=d['fill_opacity'],original_path_recovery='Original PDF paths; invisible paths retained',
        validation_status='Source boundary recovered; classification and ground boundary provisional')))
out=dict(type='FeatureCollection',features=features)
(ROOT/'maps/south_original_habitat_paths.geojson').write_text(json.dumps(out,indent=2))
parcel_data=json.loads((ROOT/'inputs/proposed_parcels.geojson').read_text())
from_ll=Transformer.from_crs(4326,27700,always_xy=True)
parcel=transform(from_ll.transform,shape(next(f['geometry'] for f in parcel_data['features'] if f['properties']['site']=='South')))
plants=pd.read_csv(ROOT/'inputs/plant_parcel_scope.csv').fillna('')
plants=plants[(plants.site=='South')&(plants.inside_named_parcel.astype(str).str.lower()=='true')]
rows=[];joins=[];parts=[]
for f in features:
    g=transform(from_ll.transform,shape(f['geometry']));clip=g.intersection(parcel);parts.append(clip)
    inside=[]
    for r in plants.itertuples():
        p=Point(from_ll.transform(float(r.longitude),float(r.latitude)))
        if clip.covers(p):
            inside.append(r)
            joins.append(dict(unit_id=f['properties']['unit_id'],source_label=f['properties']['source_label'],
                record_id=r.record_id,field_habitat=r.habitat,field_code=r.habitat_code,
                taxon=r.taxon,boundary_distance_m=clip.boundary.distance(p)))
    codes=pd.Series([str(r.habitat_code) for r in inside],dtype=str).value_counts().to_dict()
    position_codes=pd.DataFrame([dict(lat=r.latitude,lon=r.longitude,code=str(r.habitat_code)) for r in inside])
    position_codes=position_codes.drop_duplicates().code.value_counts().to_dict() if len(position_codes) else {}
    rows.append(dict(**f['properties'],source_geometry_ha=g.area/10000,within_parcel_ha=clip.area/10000,
        field_record_rows=len(inside),field_positions=len(set((r.latitude,r.longitude) for r in inside)),
        field_code_counts=json.dumps(codes),field_code_position_counts=json.dumps(position_codes),
        area_use='Diagnostic source-boundary area; broad class unverified'))
pd.DataFrame(rows).to_csv(ROOT/'tables/south_source_map_units.csv',index=False)
pd.DataFrame(joins).to_csv(ROOT/'tables/south_map_field_crosscheck.csv',index=False)
union=unary_union(parts);overlap=sum(g.area for g in parts)-union.area
audit=dict(source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),units=len(features),
    georef_control_fit_residual_webmercator_m=fit_error.tolist(),
    georef_note='Four rounded PDF control points; fit residual excludes map/field boundary uncertainty',
    parcel_area_ha=parcel.area/10000,source_units_union_inside_parcel_ha=union.area/10000,
    source_units_overlap_ha=overlap/10000,unclassified_parcel_remainder_ha=parcel.difference(union).area/10000,
    north_status='Hand sketch has no control points or reliable scale; retain as schematic inset',
    status='Recovered provisional source map; overlapping/contradictory labels require reconciliation')
(ROOT/'maps/map_recovery_audit.json').write_text(json.dumps(audit,indent=2))

colors={'Tall fern and bracken':'#d4ba53','Woodland':'#86ad75','Wet modified bog':'#83b9cd','Scrub':'#b7a2c6'}
fig,ax=plt.subplots(figsize=(9,6.8))
def polys(g):
    if g.geom_type=='Polygon':yield g
    elif hasattr(g,'geoms'):
        for h in g.geoms:yield from polys(h)
for label in ['Wet modified bog','Woodland','Scrub','Tall fern and bracken']:
    for f,g in zip(features,parts):
        if f['properties']['source_label']!=label:continue
        for p in polys(g):ax.add_patch(MPoly(np.array(p.exterior.coords),facecolor=colors[label],alpha=.65,edgecolor='#666',lw=.7))
        c=g.representative_point();ax.text(c.x,c.y,f['properties']['unit_id'],fontsize=7,ha='center',bbox=dict(fc='white',ec='none',alpha=.8,pad=1))
for p in polys(parcel):x,y=p.exterior.xy;ax.plot(x,y,c='#222',lw=1.5)
loc=plants[['longitude','latitude']].drop_duplicates();xx,yy=from_ll.transform(loc.longitude.to_numpy(float),loc.latitude.to_numpy(float));ax.scatter(xx,yy,s=8,c='#333',zorder=8)
a,b,c,d=parcel.bounds;ax.set_xlim(a-40,c+40);ax.set_ylim(b-40,d+60);ax.set_aspect('equal')
ax.ticklabel_format(style='plain',useOffset=False);ax.tick_params(axis='x',rotation=20)
ax.set_xlabel('Easting (British National Grid, m)');ax.set_ylabel('Northing (m)')
ax.set_title('South: original mapped habitat units recovered from GeoPDF',fontsize=12)
ax.text(.98,.97,'N ↑',transform=ax.transAxes,ha='right',fontsize=12)
ax.plot([a+40,a+240],[b+30,b+30],c='#222',lw=2);ax.text(a+140,b+42,'200 m',ha='center',fontsize=8)
fig.legend(handles=[Patch(fc=v,label=k) for k,v in colors.items()]+[Patch(fc='white',ec='#222',label='Unclassified remainder')],loc='lower center',bbox_to_anchor=(.5,.05),ncol=3,frameon=False,fontsize=8)
fig.text(.04,.012,'Source labels and boundaries are provisional. Dots: supplied plant-record positions.\nRecovered units overlap; diagnostic areas are not a completed Phase I habitat-cover budget.',fontsize=8)
fig.tight_layout(rect=(0,.15,1,1))
for ext in ['png','pdf','svg']:fig.savefig(ROOT/f'maps/south_recovered_habitat_units.{ext}',dpi=220)
print(json.dumps(audit,indent=2));print(pd.DataFrame(rows)[['unit_id','source_label','within_parcel_ha','field_positions','field_code_counts']].to_string(index=False))
