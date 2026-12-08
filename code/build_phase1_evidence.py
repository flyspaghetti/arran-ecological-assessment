"""Map recorded habitat evidence and selected target notes on real parcel outlines.

No unobserved habitat polygons or area fractions are interpolated. This figure
supports drafting while the final field-mapped Phase I subdivision is checked.
"""
import warnings
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import pandas as pd
from shapely.geometry import Point

from build_parcel_baseline import parcels
from build_spatial import ROOT,PROJECT,polygons,csv

COLORS={'Woodland':'#74a653','Scrub':'#bba74b','Grassland':'#e0be4b','Bracken':'#997857',
        'Heath':'#bd89bd','Mire / wet modified bog':'#69a8c3','Mosaic / boundary':'#8d9297','Classification to check':'#cf6149'}


def category(row):
    h=str(row.habitat).lower();code=str(row.habitat_code).upper().strip()
    if 'neutral grassland' in h and code=='B1.2':return 'Classification to check'
    if 'mosaic' in h or code in ['D5','D6'] or '-' in code:return 'Mosaic / boundary'
    if code.startswith('A1'):return 'Woodland'
    if code.startswith('A2'):return 'Scrub'
    return {'B':'Grassland','C':'Bracken','D':'Heath','E':'Mire / wet modified bog'}.get(code[:1],'Classification to check')


def main():
    warnings.filterwarnings('ignore',category=DeprecationWarning)
    reconciled=ROOT/'tables/plant_and_habitat_parcel_scope.csv'
    frame=pd.read_csv(reconciled if reconciled.exists() else ROOT/'tables/plant_parcel_scope.csv').fillna('')
    frame['category']=[category(r) for r in frame.itertuples()]
    locs=[];notes=[]
    for (site,lat,lon),part in frame[(frame.latitude!='')&(frame.longitude!='')].groupby(['site','latitude','longitude']):
        categories=sorted(set(part.category));cat=categories[0] if len(categories)==1 else 'Mosaic / boundary'
        x,y=PROJECT.transform(float(lon),float(lat))
        locs.append(dict(site=site,latitude=lat,longitude=lon,easting=x,northing=y,category=cat,source_record_ids='|'.join(part.record_id),
                         source_codes=' | '.join(sorted(set(part.habitat_code))),inside_named_parcel=bool(part.inside_named_parcel.iloc[0])))
        texts=sorted(set(t for t in list(part.target_note)+list(part.incidental_note) if str(t).strip()))
        if texts:notes.append(dict(site=site,latitude=lat,longitude=lon,easting=x,northing=y,note=' | '.join(texts),source_record_ids='|'.join(part.record_id)))
    positions=pd.DataFrame(locs);notes=pd.DataFrame(notes).sort_values(['site','latitude','longitude']).reset_index(drop=True)
    notes.insert(0,'target_note_id',[f'TN{i:02d}' for i in range(1,len(notes)+1)])
    notes['shown_on_figure']=False
    # Select a few interpretable notes; full numbered registry remains available.
    patterns=[('North','bare peat'),('North','rhododendron'),('North','beech'),('South','Appear ungrazed'),
              ('South','smaller individuals'),('South','young common frog'),('South','Heavy sheep scat'),('South','Molinia caerulea predominates')]
    for site,pattern in patterns:
        match=notes[(notes.site==site)&notes.note.str.contains(pattern,case=False,regex=False)]
        if not match.empty:notes.loc[match.index[0],'shown_on_figure']=True
    csv(positions,'phase1_record_positions.csv');csv(notes,'target_note_registry.csv')
    plots=parcels();fig,axes=plt.subplots(1,2,figsize=(12,6.8))
    for ax,site in zip(axes,['North','South']):
        g=plots[site]
        for poly in polygons(g):x,y=poly.exterior.xy;ax.plot(x,y,color='#333',lw=1.4)
        subset=positions[positions.site==site]
        for name,color in COLORS.items():
            part=subset[subset.category==name];ax.scatter(part.easting,part.northing,s=35,c=color,edgecolor='white',linewidth=.4,zorder=3)
        for row in notes[(notes.site==site)&notes.shown_on_figure].itertuples():
            ax.scatter([row.easting],[row.northing],s=70,facecolor='none',edgecolor='#222',lw=.7,zorder=4)
            ax.annotate(row.target_note_id,(row.easting,row.northing),xytext=(4,4),textcoords='offset points',fontsize=7,
                        bbox=dict(facecolor='white',alpha=.8,edgecolor='none',pad=1))
        x0,y0,x1,y1=g.bounds;ax.set_xlim(x0-100,x1+100);ax.set_ylim(y0-100,y1+100);ax.set_aspect('equal')
        ax.set_title(site);ax.ticklabel_format(style='plain',useOffset=False);ax.xaxis.set_major_locator(MaxNLocator(3));ax.yaxis.set_major_locator(MaxNLocator(4));ax.tick_params(axis='x',rotation=25)
        ax.set_xlabel('Easting (British National Grid, m)');ax.set_ylabel('Northing (m)')
    fig.legend(handles=[Line2D([],[],marker='o',linestyle='none',markerfacecolor=c,markeredgecolor='none',label=n) for n,c in COLORS.items()],
               loc='lower center',bbox_to_anchor=(.5,.055),ncol=4,frameon=False,fontsize=8)
    fig.suptitle('Recorded habitat evidence and selected target notes',fontsize=13)
    fig.text(.02,.015,'Points represent supplied habitat records, not habitat cover or inferred parcel boundaries. Course KML outlines shown.\nSelected notes are indexed in target_note_registry.csv; records outside these map extents remain in the scope table.',fontsize=7)
    fig.tight_layout(rect=(0,.18,1,.94));fig.savefig(ROOT/'figures/phase1_record_evidence.png',dpi=180);plt.close(fig)
    print('Phase I evidence positions',len(positions),'target-note locations',len(notes))


if __name__=='__main__':main()
