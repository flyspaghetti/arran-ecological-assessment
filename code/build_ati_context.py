"""Locally screen the official Woodland Trust ATI regional extract.

Private study preparation only. Preserve the original non-commercial licence;
this extract and derived row-level positions are excluded from Git publication.
"""
import json
import pandas as pd
from shapely.geometry import shape
from shapely.ops import transform
from build_spatial import ROOT, PROJECT, csv
from build_parcel_baseline import parcels

def main():
    source=json.loads((ROOT/'raw/deskstudy/ati_arran_context.geojson').read_text())
    if source.get('exceededTransferLimit') or not isinstance(source.get('features'),list):
        raise ValueError('ATI extraction incomplete')
    plots=parcels(); rows=[]
    for feature in source['features']:
        p=feature['properties'];g=transform(PROJECT.transform,shape(feature['geometry']))
        row={k:p.get(k) for k in ['Id','Species','Town','VeteranStatus','SurveyDate','VerifiedDate','StandingStatus','LivingStatus','Link']}
        row['attribution']='Data reproduced with the permission of The Woodland Trust.'
        for site,plot in plots.items():
            row[site.lower()+'_inside']=plot.covers(g)
            row[site.lower()+'_distance_m']=plot.distance(g)
        rows.append(row)
    frame=pd.DataFrame(rows);csv(frame,'ati_regional_record_screen.csv')
    summary={'regional_rows':len(frame),'query_scope':'Public regional envelope -5.5,55.4,-5.0,55.75; includes adjacent mainland; not a parcel query',
             'by_parcel':{site:{'inside_rows':int(frame[site.lower()+'_inside'].sum()),'within_2km_rows':int((frame[site.lower()+'_distance_m']<=2000).sum()),'nearest_returned_record_m':float(frame[site.lower()+'_distance_m'].min())} for site in plots},
             'interpretation':'No returned record is not evidence of no ancient/veteran trees; inventory is incomplete. Field checks depend on management actions.',
             'attribution':'Data reproduced with the permission of The Woodland Trust.',
             'citation':'Ancient Tree Inventory, Woodland Trust, Accessed 12/2026.',
             'publication':'Non-commercial licensed study use; keep extract and row-level output out of public GitHub and web mapping.'}
    (ROOT/'audit/ati_analysis_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
