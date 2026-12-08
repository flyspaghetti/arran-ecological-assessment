"""Export reproducible map assets and verify R/Python descriptive agreement.

Maps use the original course parcel geometry and published reference polygons.
No habitat boundaries, animal routes, or management areas are invented.
"""
from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
import fitz
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Circle
from matplotlib.ticker import MaxNLocator
from shapely.geometry import box, mapping
from shapely.ops import transform
from build_parcel_baseline import parcels
from build_spatial import layer, polygons, draw_layer, BACK, PROJECT

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'visuals/figures';OUT.mkdir(exist_ok=True,parents=True)
COL={'North':'#226C78','South':'#B45C30'}
INK='#24343A';MUTED='#66757A';SSSI='#D8D5E8';AWI='#C0D3B5'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42})

def export(fig,name):
    for ext in ['pdf','svg','png']:
        fig.savefig(OUT/f'{name}.{ext}',dpi=300,facecolor='white')
    plt.close(fig)

def scale(ax,x,y,length):
    ax.plot([x,x+length],[y,y],color=INK,lw=2)
    ax.text(x+length/2,y+15,f'{length} m',ha='center',va='bottom',fontsize=8,color=INK)

def axes_style(ax,extent):
    ax.set_xlim(extent[0],extent[2]);ax.set_ylim(extent[1],extent[3]);ax.set_aspect('equal')
    ax.ticklabel_format(style='plain',useOffset=False)
    ax.xaxis.set_major_locator(MaxNLocator(3));ax.yaxis.set_major_locator(MaxNLocator(4))
    ax.tick_params(labelsize=7.8,colors=MUTED)
    ax.set_xlabel('British National Grid easting (m)',fontsize=8,color=MUTED)
    ax.set_ylabel('Northing (m)',fontsize=8,color=MUTED)

def maps():
    plots=parcels();sssi=layer('sssi_arran.geojson');awi=layer('awi_northern_arran_context.geojson')
    points=pd.read_csv(ROOT/'tables/survey_positions_parcel_scope.csv')
    markers={'Plant location':'o','Terrestrial invertebrate point':'^','Moth trap':'*','Pond dipping':'s','Kick sampling':'s','Camera location':'D','Linked AudioMoth location':'P'}
    fig,axes=plt.subplots(1,2,figsize=(7.05,4.8))
    extents=[];excluded={}
    for ax,site,label in zip(axes,['North','South'],['A','B']):
        g=plots[site];cx=(g.bounds[0]+g.bounds[2])/2;cy=(g.bounds[1]+g.bounds[3])/2
        extent=(cx-1000,cy-925,cx+1000,cy+925);extents.append(extent)
        ax.set_facecolor('#FAFBFA');draw_layer(ax,sssi,extent,SSSI,alpha=.65)
        draw_layer(ax,awi,extent,AWI,alpha=.9,zorder=2)
        for poly in polygons(g):
            x,y=poly.exterior.xy;ax.plot(x,y,color=COL[site],lw=1.8,zorder=5)
        p=points[points.site==site]
        for source,marker in markers.items():
            part=p[p.source_type==source]
            ax.scatter(part.easting,part.northing,s=28 if marker!='*' else 95,marker=marker,
                color=COL[site],edgecolor='white',linewidth=.45,alpha=.85,zorder=4)
        excluded[site]=int((~p.easting.between(extent[0],extent[2])|~p.northing.between(extent[1],extent[3])).sum())
        axes_style(ax,extent)
        ax.set_title(f'{label}   {site} parcel  |  {g.area/10000:.2f} ha',loc='left',fontsize=11,color=COL[site],pad=12)
        scale(ax,extent[0]+110,extent[1]+120,500)
        ax.annotate('N',xy=(.93,.94),xytext=(.93,.84),xycoords='axes fraction',ha='center',va='bottom',fontsize=10,arrowprops={'arrowstyle':'->','color':INK})
    handles=[Patch(facecolor=SSSI,label='SSSI reference polygon'),Patch(facecolor=AWI,label='Ancient Woodland Inventory')]
    handles += [Line2D([],[],marker=m,linestyle='none',markerfacecolor='#60787B',markeredgecolor='white',markersize=6,label=n) for n,m in [('Plants','o'),('Terrestrial insects','^'),('Aquatic sites','s'),('Moth traps','*'),('Cameras','D'),('Linked audio','P')]]
    fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.045),ncol=4,frameon=False,fontsize=8)
    fig.text(.045,.015,f'Original course KML; EPSG:27700. Source-specific positions may overlap. Outside-view records retained: North {excluded["North"]}, South {excluded["South"]}.\nReference polygons are not current habitat cover. NatureScot / OS source credits and metadata are retained in the project.',fontsize=7,color=MUTED)
    fig.subplots_adjust(left=.08,right=.98,bottom=.22,top=.91,wspace=.25)
    export(fig,'M01_parcels_and_survey_coverage')

    resource=pd.read_csv(ROOT/'tables/small_wainscot_resources_designation_context.csv')
    fig,ax=plt.subplots(figsize=(4.7,5.2));x,y=PROJECT.transform(float(resource.trap_longitude.iloc[0]),float(resource.trap_latitude.iloc[0]))
    extent=(min(resource.easting.min(),x)-85,min(resource.northing.min(),y)-90,max(resource.easting.max(),x)+80,max(resource.northing.max(),y)+75)
    ax.set_facecolor('#FAFBFA');draw_layer(ax,sssi,extent,SSSI,alpha=.65)
    for props,g in sssi:
        if g.intersects(box(*extent)):
            for poly in polygons(g):
                xx,yy=poly.exterior.xy;ax.plot(xx,yy,color='#88799E',lw=1.1)
    for poly in polygons(plots['South']):
        xx,yy=poly.exterior.xy;ax.plot(xx,yy,color=COL['South'],lw=1.3,ls='--')
    ax.add_patch(Circle((x,y),30,facecolor='#EEE4D5',edgecolor='#B69763',alpha=.6,ls=':',lw=1,zorder=2))
    ax.scatter([x],[y],s=170,marker='*',c=COL['South'],edgecolor='white',linewidth=.8,zorder=5)
    ax.annotate('Adult trap',(x,y),xytext=(-14,-35),textcoords='offset points',fontsize=9,color=COL['South'])
    offsets={1:(-19,-18),2:(7,0),3:(6,9),4:(7,-18)}
    for row in resource.itertuples():
        ax.scatter(row.easting,row.northing,s=80,facecolor='#E4CF72',edgecolor=INK,lw=.8,zorder=6)
        ax.annotate(f'R{row.resource_number}',(row.easting,row.northing),xytext=offsets[row.resource_number],textcoords='offset points',fontsize=9,fontweight='bold',color=INK)
    axes_style(ax,extent);scale(ax,extent[0]+25,extent[1]+25,50)
    ax.set_title('Recorded adult and potential\nlarval resources',loc='left',fontsize=11,pad=12)
    handles=[Line2D([],[],marker='o',color='none',markerfacecolor='#E4CF72',markeredgecolor=INK,label='Carex flacca record'),Patch(facecolor=SSSI,label='SSSI reference polygon'),Line2D([],[],color=COL['South'],ls='--',label='South candidate parcel boundary'),Patch(facecolor='#EEE4D5',edgecolor='#B69763',linestyle=':',label='Trap position uncertainty: reported ~30 m')]
    fig.legend(handles=handles,loc='lower left',bbox_to_anchor=(.11,.055),frameon=False,fontsize=7.5)
    fig.text(.11,.018,'R1-R4 link to source rows. Nearest recorded plant: approximately 40 m.\nNo breeding locality, flight route or larval use is established by this map.',fontsize=7,color=MUTED)
    fig.subplots_adjust(left=.14,right=.97,top=.9,bottom=.25)
    export(fig,'M02_moth_resource_case')

    # GIS-editable source layers in the ordinary WGS84 GeoJSON interchange format.
    geo=ROOT/'visuals/gis';geo.mkdir(exist_ok=True)
    for name in ['proposed_parcels','survey_positions']:
        (geo/f'{name}.geojson').write_bytes((ROOT/f'cleaned/spatial/{name}.geojson').read_bytes())
    crop=box(*extents[0]).union(box(*extents[1]))
    for name,items in [('sssi_reference',sssi),('awi_reference',awi)]:
        features=[dict(type='Feature',properties=p,geometry=mapping(transform(BACK.transform,g.intersection(crop)))) for p,g in items if g.intersects(crop)]
        (geo/f'{name}.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=features)))
    features=[]
    for row in resource.to_dict('records'):
        from shapely.geometry import Point
        features.append(dict(type='Feature',geometry=mapping(Point(row['plant_longitude'],row['plant_latitude'])),properties=row))
    (geo/'potential_host_records.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=features)))

def check_and_render():
    # A cross-language check of the plotted quantities, not visual resemblance.
    r=pd.read_csv(ROOT/'audit/r_insect_crosscheck.csv');p=pd.read_csv(ROOT/'tables/insect_habitat_summary.csv')
    keys=['site','habitat','protocol'];cols=['sample_points','caught_total','caught_ticks','caught_other','mean_caught','mean_other']
    merged=r.merge(p,on=keys,suffixes=('_r','_py'),validate='one_to_one')
    assert len(merged)==len(r)==len(p)
    differences={c:float(np.max(np.abs(merged[c+'_r']-merged[c+'_py']))) for c in cols}
    assert max(differences.values())<1e-10
    r=pd.read_csv(ROOT/'audit/r_bird_crosscheck.csv');p=pd.read_csv(ROOT/'cleaned/bird_bat_events.csv');p=p[p.protocol=='Point count']
    m=r.merge(p,on='event_id',suffixes=('_r','_py'),validate='one_to_one')
    assert len(m)==12 and (m.positive_taxon_labels_r==m.positive_taxon_labels_py).all()
    r=pd.read_csv(ROOT/'audit/r_aquatic_crosscheck.csv',index_col=0)
    p=pd.read_csv(ROOT/'cleaned/water_occurrences.csv').fillna('');positive=p[p.status=='present']
    matrix=positive.pivot_table(index='event_id',columns='taxon',values='quantity',aggfunc='sum').reindex(index=r.index,columns=r.columns).fillna(0)
    assert np.array_equal(r.to_numpy(),matrix.to_numpy())
    for file in OUT.glob('R*.pdf'):
        d=fitz.open(file);assert len(d)==1
        d[0].get_pixmap(matrix=fitz.Matrix(300/72,300/72)).save(file.with_suffix('.png'))
        file.with_suffix('.svg').write_text(d[0].get_svg_image())
    result=dict(status='passed',insect_groups=len(merged),insect_max_absolute_difference=differences,bird_visits=len(m),aquatic_matrix_cells=int(r.size),R_execution=json.loads((ROOT/'audit/r_execution.json').read_text()))
    (ROOT/'audit/visual_numeric_validation.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    check_and_render();maps()
