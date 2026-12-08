"""Screen the frozen Arran trap labels against published host-resource data.

Usage: python analyse_resource_links.py
Inputs in inputs/ are unmodified CSV snapshots from the current project.
Published archives and metadata are retained in sources/.
"""
from pathlib import Path
import hashlib
import json
import re
import pandas as pd
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'tables';OUT.mkdir(exist_ok=True)
COOK='https://doi.org/10.5285/dbc7cc17-cbbd-49dd-bab4-8e8855768d66'
DBIF='https://doi.org/10.5285/33a825f3-27cb-4b39-b59c-0f8182e8e2e4'
NON_MOTHS={'Halyzia sedecimguttata','Forficula auricularia','Pedicia rivosa',
    'Athalia rosae','Trichoptera','Arachnida','Valenzuela burmeisteri','Netelia',
    'Limoniidae','Nicrophorus investigator','Tipulidae','Diptera'}
CROSSWALK={'Anchoscelis lunosa':'Omphaloscelis lunosa',
           'Dysstroma truncata truncata':'Dysstroma truncata'}
MICRO={
    'Celypha lacunana':('herbaceous plants','https://www.ukmoths.org.uk/species/celypha-lacunana/'),
    'Phiaris palustrana':('mosses','https://www.ukmoths.org.uk/species/phiaris-palustrana/'),
    'Agonopterix yeatiana':('umbelliferous plants','https://www.ukmoths.org.uk/species/agonopterix-yeatiana/'),
    'Acleris aspersana':('rolled leaves of herbs; named host genera also include woody plants','https://www.ukmoths.org.uk/species/acleris-aspersana/'),
}

def read(name):return pd.read_csv(ROOT/'inputs'/name).fillna('')
def save(d,name):d.to_csv(OUT/name,index=False,encoding='utf-8-sig')
def norm(s):return ' '.join(str(s).replace('\xa0',' ').split())

def host_match(field,host):
    field=norm(field);host=norm(host)
    if field.endswith(' spp.'):
        genus=field.split()[0]
        if re.search(r'\b'+re.escape(genus)+r'\s+(?:[a-z][a-z-]+|spp\.)\s*$',host):
            return 'field genus only'
    elif re.search(r'\b'+re.escape(field)+r'\s*$',host):
        return 'species-level name match'
    elif re.search(r'\b'+re.escape(field.split()[0])+r'\s+spp\.\s*$',host):
        return 'published host genus includes field species'
    return None

def main():
    insects=read('insect_occurrences.csv')
    traps=insects[insects.event_id.str.contains('-MT-',regex=False)]
    moths=traps[~traps.taxon.isin(NON_MOTHS)].copy()
    moths['lookup_name']=moths.taxon.map(lambda x:CROSSWALK.get(x,x))
    save(traps.assign(screen_role=traps.taxon.map(lambda x:'other trap catch' if x in NON_MOTHS else 'moth label')), 'all_trap_records.csv')
    plants=read('plant_observations.csv')
    traits=pd.read_csv(ROOT/'sources/moth_traits_2024/data/ecological_traits_2024.csv',encoding='cp1252',header=1)
    traits.columns=traits.columns.str.strip();traits['scientific_name']=traits.scientific_name.map(norm)
    traits['trait_excel_row']=traits.index+3
    hosts=pd.read_csv(ROOT/'sources/moth_traits_2024/data/hostplant_list_stacked_2024.csv',encoding='cp1252')
    hosts['host_csv_row']=hosts.index+2
    dbif=pd.read_csv(ROOT/'sources/dbif_data/data/DBIFInteractionFrequencies.csv')
    dbif['dbif_csv_row']=dbif.index+2
    categories=['sedges','rushes','grasses','forbs','ferns','broadleaf_trees','coniferous_trees','shrubs_dwarf_shrubs','mosses']
    selected=traits[traits.scientific_name.isin(moths.lookup_name)].copy()
    save(selected[['scientific_name','abh_number','trait_excel_row','specificity',*categories,'stem_shoot']], 'macro_trait_rows.csv')
    screen=[];host_rows=[]
    for name,part in moths.groupby('taxon'):
        lookup=CROSSWALK.get(name,name);found=traits[traits.scientific_name==lookup]
        groups=[]
        if len(found):
            r=found.iloc[0]
            groups=[c for c in categories if str(r[c]).strip() in ['1','1.0']]
            for h in hosts[hosts.abh_number==r.abh_number].to_dict('records'):
                host_rows.append(dict(moth_label=name,lookup_name=lookup,host_label=norm(h['plant_species']),
                    source='Cook et al. (2025), 2024 dataset',source_doi=COOK,
                    published_category=h['hostplant_category'],source_row=h['host_csv_row'],
                    source_file='hostplant_list_stacked_2024.csv'))
        for h in dbif[dbif['Insect Species Name']==lookup].to_dict('records'):
            host_rows.append(dict(moth_label=name,lookup_name=lookup,host_label=h['Plant Species Name'],
                source='Padovani et al. (2020), DBIF v2',source_doi=DBIF,
                published_category='verified British interaction',source_row=h['dbif_csv_row'],
                source_file='DBIFInteractionFrequencies.csv',original_reference=h['DBIF Source']))
        screen.append(dict(moth_label=name,lookup_name=lookup,
            lookup_note='source name retained' if lookup==name else ('synonym documented in UKMoths' if name.startswith('Anchoscelis') else 'species-level lookup; source subspecies retained'),
            source_record_ids='|'.join(part.record_id),trap_sites='|'.join(sorted(set(part.site))),
            North_recorded_catch=part[part.site=='North'].quantity.sum(),South_recorded_catch=part[part.site=='South'].quantity.sum(),
            macro_traits_found=bool(len(found)),main_host_categories=' | '.join(groups),
            account_summary=MICRO.get(name,('',''))[0],account_url=MICRO.get(name,('',''))[1],
            source_doi=COOK if len(found) else '',
            diet_status='macro trait categories available' if groups else ('micro account reviewed' if name in MICRO else 'macro database entry lacks host data; account reviewed separately')))
    screen=pd.DataFrame(screen);host_rows=pd.DataFrame(host_rows)
    save(screen,'all_21_moth_labels_screen.csv');save(host_rows,'published_host_records_for_trap_labels.csv')
    links=[]
    for m in moths.itertuples():
        for h in host_rows[host_rows.moth_label==m.taxon].to_dict('records'):
            if h['source'].startswith('Cook') and h['published_category']!=1:
                continue
            for p in plants[plants.site==m.site].itertuples():
                level=host_match(p.taxon,h['host_label'])
                if not level:continue
                links.append(dict(moth_label=m.taxon,trap_event=m.event_id,site=m.site,
                    trap_record_id=m.record_id,trap_source_row=m.source_row,
                    plant_record_id=p.record_id,plant_label=p.taxon,plant_group=p.group,
                    plant_source_file=p.source_file,plant_source_sheet=p.source_sheet,plant_source_row=p.source_row,
                    plant_location=p.location,latitude=p.latitude,longitude=p.longitude,
                    field_habitat=p.habitat,plant_dafor=p.dafor,match_level=level,
                    published_host_label=h['host_label'],host_source=h['source'],host_source_doi=h['source_doi'],
                    host_source_row=h['source_row'],host_source_file=h['source_file'],
                    original_reference=h.get('original_reference','')))
    links=pd.DataFrame(links);save(links,'same_slope_candidate_host_links.csv')
    distinct=links.drop_duplicates(['moth_label','site','plant_record_id'])
    summary=distinct.groupby(['moth_label','site']).agg(plant_observation_rows=('plant_record_id','nunique'),
        plant_labels=('plant_label',lambda x:' | '.join(sorted(set(x)))),
        recorded_location_labels=('plant_location',lambda x:len({v for v in x if v}))).reset_index()
    save(summary,'same_slope_link_summary.csv')
    hawthorn=read('hawthorn_browsing_notes.csv');co=[]
    for h in hawthorn.itertuples():
        at=plants[(plants.site==h.site)&(plants.location==h.location)]
        # Require exact shared coordinate AND location label; retain each source row.
        at=at[(at.latitude==h.latitude)&(at.longitude==h.longitude)]
        for p in at.itertuples():
            associations=distinct[distinct.plant_record_id==p.record_id]
            co.append(dict(hawthorn_record_id=h.record_id,hawthorn_source_row=h.source_row,
                hawthorn_note=h.target_note,note_class=h.note_class,site=h.site,
                location=h.location,latitude=h.latitude,longitude=h.longitude,
                plant_record_id=p.record_id,plant_label=p.taxon,plant_source_row=p.source_row,
                plant_dafor=p.dafor,linked_moth_labels=' | '.join(sorted(set(associations.moth_label))),
                match_levels=' | '.join(sorted(set(associations.match_level)))))
    co=pd.DataFrame(co);save(co,'hawthorn_shared_location_resources.csv')
    focal=co[co.location=='tiger.streak.appeal'];save(focal,'focal_hawthorn_sedge_location.csv')
    assert set(focal.plant_source_row.astype(int))=={79,80,81,82}
    assert len(focal[['latitude','longitude']].drop_duplicates())==1
    assert 'Denticucullus pygmina' in focal[focal.plant_label=='Carex flacca'].linked_moth_labels.iloc[0]
    assert len(moths.taxon.unique())==21 and len(moths)==25
    assert moths.groupby('site').quantity.sum().to_dict()=={'North':44.0,'South':22.0}
    assert distinct.plant_record_id.isin(plants.record_id).all()
    assert len(selected)==17
    workbook=load_workbook(ROOT/'inputs/vegetation_snapshot.xlsx',data_only=True)
    sheet=workbook['Associated Occurances - South ^']
    headers=[c.value for c in sheet[1]]
    originals={n:dict(zip(headers,[c.value for c in sheet[n]])) for n in [79,80,81,82]}
    assert originals[81]['scientificName']=='Crataegus monogyna'
    assert originals[82]['scientificName']=='Carex flacca'
    assert originals[81]['TargetNotes']=='Heavily grazed Hawthorne'
    assert originals[82]['Abundance..DAFOR.']=='Rare'
    assert len({(r['What3Words'],r['decimalLatitude'],r['decimalLongitude']) for r in originals.values()})==1
    assert {r['eventID'] for r in originals.values()}=={'SS-Veg-TS-139-2'}
    # Distinguish the species-level links and agreement between data sources.
    strict=links[links.match_level=='species-level name match'].drop_duplicates(['moth_label','site','plant_record_id'])
    paired=links.groupby(['moth_label','site','plant_record_id']).host_source.nunique()
    save(links[links.match_level=='species-level name match'],'species_level_name_links.csv')
    result=dict(moth_labels=21,moth_occurrence_rows=25,macro_trait_entries=17,
        macro_entries_with_main_resource_categories=int(selected[categories].apply(pd.to_numeric,errors='coerce').eq(1).any(axis=1).sum()),
        micro_accounts_reviewed=4,same_slope_linked_labels=int(distinct.moth_label.nunique()),
        same_slope_linked_label_site_pairs=int(len(distinct[['moth_label','site']].drop_duplicates())),
        distinct_moth_label_site_plant_record_links=len(distinct),
        linked_labels_species_level_name_match=int(strict.moth_label.nunique()),
        links_listed_by_both_published_datasets=int((paired>1).sum()),
        main_resource_category_label_counts={c:int(pd.to_numeric(selected[c],errors='coerce').eq(1).sum()) for c in categories},
        browsed_hawthorn_locations_with_host_links=int(co[(co.note_class=='Browsing/grazing noted')&co.linked_moth_labels.ne('')].location.nunique()),
        focal_location='tiger.streak.appeal',focal_hawthorn_row=81,focal_carex_row=82,
        original_workbook_focal_rows_checked=[79,80,81,82],
        interpretation='Published host associations joined to same-slope field plant observations. Associations carry source rank; candidate resources are the analysis unit.',
        checks='passed',inputs=[dict(file=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted((ROOT/'inputs').glob('*.csv'))])
    (ROOT/'analysis_summary.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
