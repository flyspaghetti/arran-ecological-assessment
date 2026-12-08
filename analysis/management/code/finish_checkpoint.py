"""Add reviewed interpretation, a management evidence map and validation receipt."""
from pathlib import Path
import json,hashlib,csv,warnings
import pandas as pd
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly,Patch
from matplotlib.lines import Line2D
warnings.filterwarnings('ignore',category=DeprecationWarning)
ROOT=Path(__file__).resolve().parents[1]
review={
 'SM01':('分类需重看','原图Scrub；现场为D6/E1.7，且含杜鹃记录。保留湿润地面与灌木覆盖两个属性，避免直接归入可清除灌丛。'),
 'SM02':('原图单元，缺同单元植被点','保留为原图Woodland边界；核对现状与林型后用于面积预算。'),
 'SM03':('原图单元，缺同单元植被点','同SM02；附近记录可作背景。'),
 'SM04':('部分现场吻合','2坐标分别为A2与C1；检查灌丛—蕨丛镶嵌与边界。'),
 'SM05':('镶嵌/边界需核对','2坐标分别为B1.2与C1；保留现场草地和蕨丛属性。'),
 'SM06':('原图单元，缺同单元植被点','保留原图Tall fern and bracken边界待复核。'),
 'SM07':('镶嵌/边界需核对','3坐标分属B1.2、C1与B1；检查覆盖和镶嵌。'),
 'SM08':('镶嵌/边界需核对','3坐标分属B1.2、C1与B5；湿润资源进入保留范围。'),
 'SM09':('湿地大类有现场支持','3坐标有E1.7，另有同坐标D6描述；核对细分类与局部边界。'),
 'SM10':('原图单元，缺同单元植被点','保留原图Tall fern and bracken边界待复核。'),
 'SM11':('大类有现场支持','2坐标均为C1；原图Tall fern and bracken与点记录吻合。'),
 'SM12':('分类需重看','5坐标为草地、蕨丛及其镶嵌；原图Scrub尚缺对应点记录支持。'),
 'SM13':('部分现场吻合','4坐标含2个E1.7及蕨丛/草地描述；检查湿地与边缘镶嵌。'),
 'SM14':('原图单元，缺同单元植被点','保留原图Wet modified bog边界；检查现状和细分类。'),
 'SM15':('分类需重看','1坐标为B1；原图Scrub需核对。'),
}
units=pd.read_csv(ROOT/'tables/south_source_map_units.csv')
units['review_status']=[review[i][0] for i in units.unit_id]
units['review_action']=[review[i][1] for i in units.unit_id]
units.to_csv(ROOT/'tables/south_map_unit_review.csv',index=False,encoding='utf-8-sig')

# Evidence locations, not invented treatment polygons or arbitrary buffers.
ll=Transformer.from_crs(4326,27700,always_xy=True)
source=json.loads((ROOT/'maps/south_original_habitat_paths.geojson').read_text())['features']
parcel=next(f for f in json.loads((ROOT/'inputs/proposed_parcels.geojson').read_text())['features'] if f['properties']['site']=='South')
parcel=transform(ll.transform,shape(parcel['geometry']))
pressure=pd.read_csv(ROOT/'tables/pressure_resource_positions.csv').fillna('')
pressure=pressure[pressure.site=='South']
water=pd.read_csv(ROOT/'inputs/water_sites.csv').fillna('')
water=water[(water.site=='South')&(water.protocol=='Pond dipping')]
fig,ax=plt.subplots(figsize=(9,6.7))
colors={'Tall fern and bracken':'#c4ba81','Woodland':'#b6cbb0','Wet modified bog':'#c4dce3','Scrub':'#dbccdf'}
def polys(g):
    if g.geom_type=='Polygon':yield g
    elif hasattr(g,'geoms'):
        for k in g.geoms:yield from polys(k)
for f in source:
    g=transform(ll.transform,shape(f['geometry'])).intersection(parcel)
    for k in polys(g):ax.add_patch(MPoly(list(k.exterior.coords),fc='#e5e7e5',ec='white',lw=.6,alpha=.8))
for k in polys(parcel):x,y=k.exterior.xy;ax.plot(x,y,c='#333',lw=1.2)
for kind,g in pressure.groupby('identification'):
    x,y=ll.transform(g.longitude.to_numpy(float),g.latitude.to_numpy(float))
    ax.scatter(x,y,marker='^',s=50,facecolor='#9e3f4c' if kind=='species row' else 'none',edgecolor='#9e3f4c',lw=1,zorder=5)
x,y=ll.transform(water.longitude.to_numpy(float),water.latitude.to_numpy(float))
ax.scatter(x,y,marker='o',s=150,facecolor='none',edgecolor='#146981',lw=1.5,zorder=4)
joined=pressure[pressure.exact_coordinate_water_events!='']
for r in joined.itertuples():
    x,y=ll.transform(r.longitude,r.latitude)
    label=r.exact_coordinate_water_events.replace('SS-INV-PD-149-','P')
    ax.annotate(label,(x,y),xytext=(8,9),textcoords='offset points',fontsize=8,
                bbox=dict(fc='white',ec='none',alpha=.85,pad=1))
a,b,c,d=parcel.bounds;ax.set_xlim(a-40,c+40);ax.set_ylim(b-40,d+60);ax.set_aspect('equal')
ax.ticklabel_format(style='plain',useOffset=False);ax.tick_params(axis='x',rotation=20)
ax.set_xlabel('Easting (British National Grid, m)');ax.set_ylabel('Northing (m)')
ax.set_title('South: located pressure and pond-resource evidence',fontsize=12)
ax.text(.98,.97,'N ↑',transform=ax.transAxes,ha='right',fontsize=12)
ax.plot([a+40,a+240],[b+30,b+30],c='#222',lw=2);ax.text(a+140,b+42,'200 m',ha='center',fontsize=8)
handles=[Line2D([],[],marker='^',mfc='#9e3f4c',mec='#9e3f4c',ls='',label='R. ponticum source row'),Line2D([],[],marker='^',mfc='none',mec='#9e3f4c',ls='',label='Rhododendron target note'),Line2D([],[],marker='o',mfc='none',mec='#146981',ls='',label='Pond sampling coordinate')]
fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.075),ncol=3,frameon=False,fontsize=8)
fig.text(.04,.015,'Five pond events share exact recorded coordinates with R. ponticum labelled Dominant.\nGrey polygons: recovered source-map units. Symbols guide work-unit checks; treatment boundaries remain to be set.',fontsize=8)
fig.tight_layout(rect=(0,.15,1,1))
for ext in ['png','svg','pdf']:fig.savefig(ROOT/f'maps/south_pressure_pond_evidence.{ext}',dpi=220)

checks=[]
def check(name,test):
    assert test,name
    checks.append(dict(check=name,passed=True))
audit=json.loads((ROOT/'maps/map_recovery_audit.json').read_text())
check('15 distinct source habitat paths recovered',len(source)==15)
check('All four source classes independently verified against legend',len({d['label'] for d in json.loads((ROOT/'maps/source_legend_verified.json').read_text())})==4)
check('GeoJSON polygons valid after original-path repair',all(shape(f['geometry']).is_valid for f in source))
check('Source units union does not exceed original parcel',audit['source_units_union_inside_parcel_ha']<audit['parcel_area_ha'])
check('Unclassified remainder retained in budget',abs(audit['source_units_union_inside_parcel_ha']+audit['unclassified_parcel_remainder_ha']-audit['parcel_area_ha'])<1e-7)
check('Overlapping source units reported separately',audit['source_units_overlap_ha']>0)
check('12 South species-identified pressure coordinates',sum(pressure.identification=='species row')==12)
check('Five exact pressure/pond coordinate joins',len(joined)==5)
check('Five pond-associated species rows are Dominant',set(joined.rhododendron_dafor)=={'Dominant'})
check('All 9 pond events retained',len(water)==9)
for f,n in [('resolved_scenario_judgments.csv',6),('effect_judgments_with_scope.csv',8),('preference_sensitivity.csv',6),('paragraph_and_figure_tasks.csv',19)]:check(f,len(pd.read_csv(ROOT/'tables'/f))==n)
(ROOT/'validation.json').write_text(json.dumps(dict(passed=len(checks),failed=0,checks=checks),indent=2))
print(json.dumps(dict(passed=len(checks),failed=0),indent=2))
