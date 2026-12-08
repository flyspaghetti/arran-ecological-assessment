"""Map supplied habitat evidence and provisional source boundaries for the draft."""
from pathlib import Path
import json,warnings
import pandas as pd
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
warnings.filterwarnings('ignore',category=DeprecationWarning)
ROOT=Path(__file__).resolve().parents[1]
T=Transformer.from_crs(4326,27700,always_xy=True)
parcels={f['properties']['site']:transform(T.transform,shape(f['geometry'])) for f in json.loads((ROOT/'cleaned/spatial/proposed_parcels.geojson').read_text())['features']}
units=json.loads((ROOT/'analysis/management/maps/south_original_habitat_paths.geojson').read_text())['features']
positions=pd.read_csv(ROOT/'tables/phase1_record_positions.csv')
notes=pd.read_csv(ROOT/'tables/target_note_registry.csv')
# Broad colours follow JNCC Appendix1: green woodland/scrub; terracotta
# bracken; orange grassland; ochre heath; purple bog. Mixed evidence is grey.
colors={'Woodland':'#37904b','Scrub':'#37904b','Grassland':'#ec9e3b','Bracken':'#bd775d','Heath':'#c7ab47','Mire / wet modified bog':'#b49ac8','Mosaic / boundary':'#8e9397','Classification to check':'#f4f4f1'}
sourceclass={'Woodland':'Woodland','Scrub':'Scrub','Tall fern and bracken':'Bracken','Wet modified bog':'Mire / wet modified bog'}
selected={'North':['TN04','TN07','TN10'],'South':['TN19','TN22','TN23','TN42']}
def polys(g):
    if g.geom_type=='Polygon':yield g
    elif hasattr(g,'geoms'):
        for x in g.geoms:yield from polys(x)
fig,axes=plt.subplots(1,2,figsize=(10,7.2))
for ax,site in zip(axes,['North','South']):
    parcel=parcels[site];ax.set_facecolor('#fbfbf8')
    if site=='South':
        for f in units:
            g=transform(T.transform,shape(f['geometry'])).intersection(parcel)
            cls=sourceclass[f['properties']['source_label']]
            pending=f['properties']['unit_id'] in ['SM01','SM12','SM15']
            for p in polys(g):ax.add_patch(Polygon(list(p.exterior.coords),fc=colors[cls],ec='#777',lw=.4,alpha=.24,hatch='//' if pending else None))
    for p in polys(parcel):x,y=p.exterior.xy;ax.plot(x,y,c='#333',lw=1.3,zorder=6)
    a,b,c,d=parcel.bounds;pad=65
    loc=positions[(positions.site==site)&positions.easting.between(a-pad,c+pad)&positions.northing.between(b-pad,d+pad)]
    for cat,g in loc.groupby('category'):
        ax.scatter(g.easting,g.northing,c=colors[cat],s=28,edgecolor='#222',linewidth=.35,zorder=8)
    for r in notes[(notes.site==site)&notes.target_note_id.isin(selected[site])].itertuples():
        if a-pad<r.easting<c+pad and b-pad<r.northing<d+pad:
            ax.annotate(r.target_note_id,(r.easting,r.northing),xytext=(5,5),textcoords='offset points',fontsize=7,color='#962d31',bbox=dict(fc='white',alpha=.85,ec='none',pad=1),zorder=10)
    ax.set_xlim(a-pad,c+pad);ax.set_ylim(b-pad,d+pad);ax.set_aspect('equal')
    ax.xaxis.set_major_locator(MaxNLocator(3));ax.yaxis.set_major_locator(MaxNLocator(4));ax.ticklabel_format(style='plain',useOffset=False);ax.tick_params(labelsize=8,axis='x',rotation=25)
    ax.set_title(site+(' — field-point evidence' if site=='North' else ' — source units and field points'),fontsize=11)
    ax.set_xlabel('Easting (m)',fontsize=9);ax.set_ylabel('Northing (m)',fontsize=9)
    ax.text(.96,.95,'N ↑',ha='right',transform=ax.transAxes,fontsize=10)
    ax.plot([a+35,a+235],[b+25,b+25],c='#222',lw=1.8);ax.text(a+135,b+42,'200 m',ha='center',fontsize=8)
handles=[Line2D([],[],marker='o',ls='',mfc=colors[c],mec='#222',label=c.replace('Woodland','Woodland / scrub').replace('Mire / wet modified bog','Bog / mire').replace('Classification to check','Class under review')) for c in colors if c!='Scrub']
handles.extend([Patch(fc='#ddd',alpha=.5,label='South provisional source units'),Patch(fc='white',hatch='//',label='Source class needing review')])
fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.04),ncol=3,frameon=False,fontsize=8)
fig.suptitle('Habitat evidence and selected target notes',fontsize=13)
fig.text(.02,.005,'British National Grid. Field colours: JNCC broad groups. Filled South units retain provisional source boundaries.\nNorth field sketch is in Appendix A; complete note and source-unit reviews accompany the draft.',fontsize=8)
fig.tight_layout(rect=(0,.24,1,.94))
for ext in ['png','pdf','svg']:fig.savefig(ROOT/f'report_figures/M03_habitat_evidence.{ext}',dpi=240)
print('Created habitat evidence map from supplied coordinates and recovered source units.')
