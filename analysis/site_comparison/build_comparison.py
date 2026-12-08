"""Build a whole-site, common-scenario assessment from frozen Arran inputs.

The assessment keeps observations, literature mechanisms and management
judgements in separate fields. Run from any directory: python build_comparison.py
"""
from pathlib import Path
import json
import hashlib
import pandas as pd

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'tables';OUT.mkdir(parents=True,exist_ok=True)

def read(n):return pd.read_csv(ROOT/'inputs'/n).fillna('')
def save(d,n):d.to_csv(OUT/n,index=False,encoding='utf-8-sig')
def truth(v):return str(v).lower()=='true'
def locations(d):return len(d.dropna(subset=['latitude','longitude']).drop_duplicates(['latitude','longitude']))

WOODY={'Alnus glutinosa','Betula pendula','Betula pubescens','Crataegus monogyna',
       'Fraxinus excelsior','Ilex aquifolium','Quercus spp.','Sorbus aucuparia',
       'Sambucus nigra','Taxus baccata','Myrica gale','Ulex europaeus'}

def main():
    plants=read('plant_parcel_scope.csv')
    inside=plants[plants.inside_named_parcel.map(truth)].copy()
    habitat=inside.habitat.astype(str).str.lower()
    inside['wet_resource']=habitat.str.contains('wet|bog|marsh|mire|pool',regex=True)
    inside['open_resource']=habitat.str.contains('grassland|bracken|heath|moorland',regex=True)
    inside['woody_resource']=habitat.str.contains('woodland|scrub',regex=True)|inside.taxon.isin(WOODY)
    inside['pressure']=inside.taxon.str.contains('Rhododend',case=False,regex=False)|inside.target_note.str.contains('Rhododend|graz|brows',case=False,regex=True)
    # Habitat evidence types can overlap at a shared field position.
    plant_evidence=[]
    for r in inside.to_dict('records'):
        for feature in ['wet_resource','open_resource','woody_resource','pressure']:
            if r[feature]:plant_evidence.append(dict(feature=feature,site=r['site'],record_id=r['record_id'],
                taxon=r['taxon'],habitat=r['habitat'],habitat_code=r['habitat_code'],
                location=r['location'],latitude=r['latitude'],longitude=r['longitude'],
                target_note=r['target_note'],source_file=r['source_file'],
                source_sheet=r['source_sheet'],source_row=r['source_row']))
    plant_evidence=pd.DataFrame(plant_evidence);save(plant_evidence,'parcel_plant_feature_evidence.csv')
    coverage=[]
    for (site,feature),p in plant_evidence.groupby(['site','feature']):
        coverage.append(dict(site=site,feature=feature,observation_rows=len(p),
            recorded_coordinate_positions=locations(p),
            source_habitat_descriptions=' | '.join(sorted(set(p.habitat))),
            counted_unit='source observation rows and coordinate positions'))
    save(pd.DataFrame(coverage),'plant_feature_evidence_coverage.csv')
    links=read('same_slope_candidate_host_links.csv')
    links=links.merge(plants[['record_id','inside_named_parcel']],left_on='plant_record_id',right_on='record_id',validate='many_to_one')
    links=links[links.inside_named_parcel.map(truth)]
    save(links,'host_links_within_candidate_parcels.csv')
    birds=read('bird_bat_occurrences.csv')
    point=birds[(birds.protocol=='Point count')&(birds.status=='present')]
    focus={'Anthus pratensis':'open/bog/moorland resources','Saxicola rubicola':'grass/heath resources',
           'Certhia familiaris':'woody resources'}
    selected=point[point.taxon.isin(focus)].copy();selected['resource_context']=selected.taxon.map(focus)
    selected['literature_basis']=selected.taxon.map({
        'Anthus pratensis':'https://www.bto.org/learn/about-birds/birdfacts/meadow-pipit',
        'Saxicola rubicola':'https://www.bto.org/learn/about-birds/birdfacts/stonechat',
        'Certhia familiaris':'https://www.bto.org/learn/about-birds/birdfacts/treecreeper'})
    selected['geographic_scope']='visit recording context; locate use before defining a work footprint'
    save(selected,'bird_resource_context_records.csv')
    counts=selected.groupby(['site','taxon','resource_context']).agg(positive_visits=('event_id','nunique'),
        source_rows=('record_id','size')).reset_index()
    save(counts,'bird_resource_context_summary.csv')
    water=read('water_sites.csv');positions=read('survey_positions_parcel_scope.csv')
    scopes=positions[positions.source_type.isin(['Pond dipping','Kick sampling'])][['source_ids','inside_named_parcel','distance_to_named_parcel_m']]
    water=water.merge(scopes,left_on='event_id',right_on='source_ids',validate='one_to_one')
    save(water,'aquatic_resource_context.csv')

    # Site and strategy have common definitions. S0 is the management reference.
    strategies={
        'S0':dict(name='Continuation of current management',action='Continue existing grazing and vegetation management; document actual practice',target='Reference trajectory'),
        'S1':dict(name='Native woody regeneration led restoration',action='Support natural native woody establishment in compatible units; address verified establishment constraints',target='Successful native recruitment with retained important resources'),
        'S2':dict(name='Open/wet mosaic led restoration',action='Retain open, wet and existing woody resource units; treat located pressures and support compatible local recruitment',target='Existing resource continuity with targeted recovery'),
    }
    local={
        'North':dict(
            wet='In-parcel bog/wet mosaic descriptions and Eriophorum observations; neighbouring stream sample 13.26 m outside the reference boundary',
            open='Grassland, heath and bracken mosaics; meadow pipit recorded on four visits and stonechat on one',
            woody='In-parcel birch, alder and rowan records; treecreeper on one visit; surrounding woodland mammal records',
            pressure='Grazing signs and Rhododendron target notes; locate establishment stages and relevant pressure units',
            mobile='Six point-count visits; acoustic outputs; red deer and squirrel photo records in surrounding woodland',
            history='74.97 ha parcel; 0.52 ha ancient semi-natural AWI intersection; SSSI nearest boundary approximately 213 m'),
        'South':dict(
            wet='Nine in-parcel pond sites, wet vegetation and bog-group records; six pond sites with exact plant-location matches',
            open='Wet heath, acid grassland, bracken and scrub mosaics; meadow pipit recorded on one visit',
            woody='In-parcel birch, rowan, ash and hawthorn records; treecreeper on two visits; same-location woody and ground resource examples',
            pressure='Five distinct in-parcel hawthorn browsing-note locations; species-labelled Rhododendron rows and target notes',
            mobile='Six point-count visits; acoustic outputs, including three bird-classifier events linked to one wet-bog plant location; camera records',
            history='69.68 ha parcel; 91.8% SSSI reference intersection; 6.64 ha ancient semi-natural AWI intersection; boundary-near historical whitebeam locality')
    }
    # Responses are assessment hypotheses and prescriptions, with source type explicit.
    effects={
        'S0':{
            'wet':('Continue the existing wet/open resource setting','Track water/ground condition and recorded pressures','wet vegetation condition; pond-margin condition'),
            'open':('Retain present management as the baseline for structural change','Track sward, heath, bracken and scrub structure','vegetation structure and repeated standardised observations'),
            'woody':('Observe recruitment under current conditions','Track seed availability, establishment, survival and growth','native plant stages and survival'),
            'pressure':('Continue current practice as documented','Locate persistent damage and invasive-plant change','damage by plant stage; target-plant extent and regeneration'),
            'mobile':('Record animal use alongside management continuity','Repeat comparable observations at decision-relevant resources','seasonal resource use and usable survey effort'),
            'history':('Maintain a reference record of important features','Use protected/historical information to prioritise feature checks','feature condition and verified feature locations')},
        'S1':{
            'wet':('Retain wet resource units while placing woody regeneration in compatible ground','Check soil, hydrology and the regeneration footprint together','wet vegetation and water conditions alongside woody establishment'),
            'open':('Evaluate where increasing woody structure changes open-resource availability','Retain suitable open units through the planned development stages','open/scrub/woody structure and associated resources'),
            'woody':('Improve native establishment where a limiting process is identified','Choose measures from seed supply, competition and herbivory evidence','survival, height/stage progression and native composition'),
            'pressure':('Treat the pressure limiting the selected establishment objective','Match local herbivore protection or invasive-plant work to baseline conditions','damage, recruitment, regrowth and target community response'),
            'mobile':('Maintain existing woody resources and assess changing open/edge resources','Check use of features exposed to work and subsequent structural change','resource use by visit/season; work-relevant feature checks'),
            'history':('Use native woodland history and protected features to place regeneration','Verify current features at the proposed work footprint','retained feature condition and regeneration unit extent')},
        'S2':{
            'wet':('Keep wet vegetation and aquatic margins central to the restoration objective','Treat a located pressure while retaining hydrological and resource continuity','wet vegetation, water conditions and repeat aquatic records'),
            'open':('Retain open/heath/scrub variation as a managed resource mosaic','Locate the vegetation structure and resource patches to retain','resource patch condition and structural variation'),
            'woody':('Retain current woody resources and support compatible local recruitment','Place local establishment measures within the wider resource mosaic','native growth stages and surrounding ground resources'),
            'pressure':('Prioritise pressures affecting identified retained features or recovery units','Verify target identity, pressure process and manageable footprint','target pressure, target feature condition and recovery'),
            'mobile':('Retain the combination of open, wet and woody resource structures','Align work footprint and follow-up with the animal resources exposed to change','repeat resource-use observations with documented effort'),
            'history':('Use designated and historical interests to specify retention and recovery targets','Check important feature locations before fixing work boundaries','verified features, retained resource units and targeted improvement')}
    }
    sources={
        'wet':'field plants + aquatic records; NatureScot site citation; Friggens et al. 2020 for soil-sensitive woody scenarios',
        'open':'field vegetation + terrestrial catches + point-count birds; BTO accounts; Malm et al. 2020',
        'woody':'field woody plants + point-count birds + published moth host links; Gullett et al. 2023',
        'pressure':'plant target notes + mammal background; Gullett et al. 2023; existing restoration reading ledger',
        'mobile':'bird visits + acoustic outputs + camera records; survey-position scope tables',
        'history':'original KML + NatureScot SSSI/AWI + NBN/ATI historical scope tables'}
    labels={'wet':'Wet vegetation and aquatic resources','open':'Open vegetation and invertebrate/bird resources',
            'woody':'Existing woody resources and native establishment','pressure':'Herbivory and invasive-plant pressures',
            'mobile':'Mobile-animal use and surrounding resources','history':'Designated/historical context and effect scale'}
    scales={
        'wet':'Assess the treated wetland unit and connected water/ground system; relate changes in actual feature condition and function to the SSSI interests where relevant',
        'open':'Assess the retained or changing open-resource units and their contribution to plot-level habitat structure; use mapped animal-use evidence for population relevance',
        'woody':'Assess recruitment within the establishment units and continuity with existing woodland; evaluate any actual upland-birch feature contribution',
        'pressure':'Assess the affected resource/recovery units; significance follows the feature whose condition changes and the extent of that change',
        'mobile':'Assess relevant parcel and surrounding resource areas; work footprint and observed seasonal use define the functional assessment area',
        'history':'Use the designation, historical locality and woodland-inventory context to select features, then evaluate actual affected feature extent, condition and function'}
    matrix=[];packages=[]
    for site in ['North','South']:
        for strategy,definition in strategies.items():
            packages.append(dict(scenario_id=site[0]+'_'+strategy,site=site,strategy_id=strategy,
                strategy=definition['name'],action=definition['action'],target=definition['target'],
                other_hillside='Continue current management on '+('South' if site=='North' else 'North')))
            for f,(response,check,indicator) in effects[strategy].items():
                matrix.append(dict(scenario_id=site[0]+'_'+strategy,site=site,strategy_id=strategy,
                    ecological_feature=labels[f],local_observations=local[site][f],
                    assessment_hypothesis_or_objective=response,implementation_check=check,
                    monitoring_indicator=indicator,evidence_sources=sources[f],
                    inference_type='Management reference' if strategy=='S0' else 'Proposed effect pathway and management design',
                    spatial_unit='Actual retained/treated habitat units and connected resource area',
                    scale_judgment=scales[f]))
    packages=pd.DataFrame(packages);matrix=pd.DataFrame(matrix)
    save(packages,'six_common_scenarios.csv');save(matrix,'scenario_feature_assessment.csv')
    stages=pd.DataFrame([
        ['T0','Before work','Define the resource and recovery objective','Habitat/resource footprint, native plant stages, pressure and current animal records','Select the compatible units and appropriate intervention'],
        ['T1','Initial response','Track response to the chosen pressure treatment','Damage, regrowth, plant survival and retained resource condition','Adjust the method and footprint to the observed response'],
        ['T2','Establishment','Follow survival and progression through growth stages','Native recruitment/growth alongside open/wet/host resource condition','Retain, change or expand the intervention using both recovery and retention outcomes'],
        ['T3','Structural development','Evaluate the developing habitat mosaic','Open/scrub/wood structure, resource continuity and repeat animal-use observations','Adjust the spatial pattern and future establishment allocation'],
    ],columns=['stage','timing','question','observations','decision'])
    save(stages,'recovery_trajectory_and_decisions.csv')
    value=pd.DataFrame([
        ['Protected/historical overlay','Identify the setting','Choose the protected/historical features whose condition and function need attention','Desk study to feature objectives'],
        ['Catch composition with/without ticks','Describe the supplied catch','Select ecologically relevant resource observations for strategy assessment','Terrestrial results to open-resource interpretation'],
        ['Full moth host screening','Identify published host connections','Include ground, shrub and woody resources in work-footprint decisions','Baseline to resource-sensitive intervention layout'],
        ['Browsing and establishment sequence','Locate recovery-related notes','Choose a limiting process to address and track plant-stage progress','Pressure evidence to intervention and monitoring'],
        ['Bird resource contexts','Retain all visits and source labels','Evaluate open/woody resource changes using different observed resource users','Bird baseline to structural-development evaluation'],
        ['Spatial scope and mobile animals','Locate source records','Define treated units and relevant surrounding resources','Plot boundary to functional effect scale'],
    ],columns=['analysis','initial_use','management_contribution','join_in_argument'])
    save(value,'contribution_of_deeper_analyses.csv')
    assert len(packages)==6 and len(matrix)==36
    assert packages.groupby('site').strategy_id.apply(set).tolist()==[{'S0','S1','S2'},{'S0','S1','S2'}]
    assert matrix.groupby(['site','strategy_id']).size().eq(6).all()
    assert set(selected.site)=={'North','South'}
    assert len(water[water.protocol=='Pond dipping'])==9
    assert water[water.protocol=='Pond dipping'].inside_named_parcel.map(truth).all()
    assert counts.set_index(['site','taxon']).loc[('North','Anthus pratensis'),'positive_visits']==4
    assert counts.set_index(['site','taxon']).loc[('South','Anthus pratensis'),'positive_visits']==1
    summary=dict(common_scenarios=6,feature_assessments=36,trajectory_stages=4,
        data_groups_in_scope=['plants','terrestrial invertebrates','moths','aquatic invertebrates','birds','bats','mammals','desk study'],
        plant_observations_inside_by_source=inside.groupby(['site','group']).size().reset_index(name='observation_rows').to_dict('records'),
        inside_host_link_labels_by_site=links.groupby('site').moth_label.nunique().to_dict(),
        aquatic_site_scope=water[['event_id','site','inside_named_parcel','distance_to_named_parcel_m']].to_dict('records'),
        judgment='Mosaic retention with targeted recovery is the common candidate structure; complete the parcel comparison using feasible unit extent and recovery conditions.',
        checks='passed')
    (ROOT/'comparison_checks.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:summary[k] for k in ['common_scenarios','feature_assessments','trajectory_stages','inside_host_link_labels_by_site','checks']},indent=2))

if __name__=='__main__':main()
