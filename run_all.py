"""Reproduce the assessment from frozen source files, then check report values.

Run: python run_all.py
R: uses native Rscript when available, or official WebR via WEBR_MODULE.
The original input files are read only. No source-data downloads are performed.
"""
from pathlib import Path
import argparse,csv,hashlib,json,os,shutil,subprocess,sys,time,zipfile,platform
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parent
LOG=ROOT/'audit/reproduction'

def sync(src,dst):
    src=ROOT/src;dst=ROOT/dst
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)
    return dict(input=str(src.relative_to(ROOT)),staged_as=str(dst.relative_to(ROOT)),sha256=hashlib.sha256(src.read_bytes()).hexdigest())

def verify_inputs():
    errors=[]
    for row in csv.DictReader((ROOT/'metadata/input_manifest.csv').open()):
        p=ROOT/row['path']
        if not p.exists():errors.append(row['path']+' missing')
        elif hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:errors.append(row['path']+' hash differs')
    if errors:
        raise RuntimeError('Restore the assessor input supplement into this project before running. See INPUTS.md.\n'+'\n'.join(errors[:12]))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--r-engine',choices=['auto','native','webr'],default='auto')
    args=parser.parse_args()
    for d in ['cleaned/spatial','tables','figures','audit','visuals/figures','visuals/gis','report_figures','analysis/resource_links/inputs','analysis/resource_links/sources','analysis/resource_links/tables','analysis/site_comparison/inputs','analysis/site_comparison/tables','analysis/management/inputs','analysis/management/tables','analysis/management/maps']:
        (ROOT/d).mkdir(parents=True,exist_ok=True)
    LOG.mkdir(parents=True,exist_ok=True)
    verify_inputs()
    sync('metadata/nbn_retrieval_manifest.json','audit/nbn_retrieval_manifest.json')
    receipt=dict(started=datetime.now(timezone.utc).isoformat(),python=sys.version,platform=platform.platform(),steps=[],input_transfers=[],status='running')
    start=time.perf_counter()
    def run(label,command):
        print(label,flush=True);t=time.perf_counter()
        result=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
        name=f'{len(receipt["steps"])+1:02d}_{label}.log'
        (LOG/name).write_text(result.stdout,encoding='utf-8')
        receipt['steps'].append(dict(stage=label,command=command,exit_code=result.returncode,seconds=round(time.perf_counter()-t,3),log='audit/reproduction/'+name))
        if result.returncode:raise RuntimeError(label+' failed; see '+name+'\n'+result.stdout[-3500:])
    def py(label,path):run(label,[sys.executable,str(ROOT/path)])
    def transfer(src,dst):receipt['input_transfers'].append(sync(src,dst))
    try:
        py('01_clean_field_workbooks','code/build_analysis.py')
        py('02_standard_exports_and_browsing_notes','code/export_standard_tables.py')
        py('03_designation_layers_and_positions','code/build_spatial.py')
        py('04_parcel_intersections','code/build_parcel_baseline.py')
        py('05_source_and_geometry_checks','code/audit_peer_feedback.py')
        py('06_habitat_evidence_and_target_notes','code/build_phase1_evidence.py')
        py('07_cached_historical_records','code/build_nbn_baseline.py')
        py('08_ancient_tree_inventory','code/build_ati_context.py')

        stage='analysis/resource_links'
        for name,src in [('plant_observations.csv','cleaned/plant_observations.csv'),('insect_occurrences.csv','cleaned/insect_occurrences.csv'),('hawthorn_browsing_notes.csv','tables/hawthorn_browsing_notes.csv'),('vegetation_snapshot.xlsx','raw/vegetation/event_ipt_VegGroup_v2.xlsx')]:transfer(src,f'{stage}/inputs/{name}')
        for archive in ['moth_traits_2024','dbif_data']:
            dest=ROOT/stage/'sources'/archive;dest.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(ROOT/f'raw/published_hosts/{archive}.zip') as z:
                for member in z.infolist():
                    target=(dest/member.filename).resolve()
                    if not target.is_relative_to(dest.resolve()):raise ValueError('Archive member outside source directory')
                z.extractall(dest)
        py('09_published_host_plant_matching',stage+'/analyse_resource_links.py')

        stage='analysis/site_comparison'
        for name in ['water_occurrences.csv','bird_bat_occurrences.csv','water_sites.csv','mammal_photo_records.csv','bird_bat_events.csv']:transfer('cleaned/'+name,f'{stage}/inputs/{name}')
        for name in ['insect_habitat_summary.csv','parcel_designation_intersections.csv','target_note_registry.csv','survey_positions_parcel_scope.csv','hawthorn_browsing_notes.csv','plant_parcel_scope.csv']:transfer('tables/'+name,f'{stage}/inputs/{name}')
        transfer('analysis/resource_links/tables/same_slope_candidate_host_links.csv',stage+'/inputs/same_slope_candidate_host_links.csv')
        py('10_common_site_and_strategy_comparison',stage+'/build_comparison.py')

        stage='analysis/management'
        for name in ['water_sites.csv','bird_bat_events.csv','insect_events.csv']:transfer('cleaned/'+name,f'{stage}/inputs/{name}')
        for name in ['insect_habitat_summary.csv','target_note_registry.csv','hawthorn_browsing_notes.csv','plant_parcel_scope.csv']:transfer('tables/'+name,f'{stage}/inputs/{name}')
        transfer('cleaned/spatial/proposed_parcels.geojson',stage+'/inputs/proposed_parcels.geojson')
        transfer('analysis/site_comparison/tables/host_links_within_candidate_parcels.csv',stage+'/inputs/host_links_within_candidate_parcels.csv')
        transfer('raw/vegetation/Figs/Method map 1.pdf',stage+'/inputs/Method_map_1_original.pdf')
        for label,file in [('11_recover_supplied_habitat_map','recover_south_map.py'),('12_join_pressure_ponds_and_plants','connect_pressure_resources.py'),('13_export_reviewed_management_judgments','build_decisions.py'),('14_participant_sampling_context','add_participant_context.py'),('15_map_review_and_pressure_figure','finish_checkpoint.py')]:py(label,stage+'/code/'+file)

        engine=args.r_engine
        native=shutil.which('Rscript');module=os.environ.get('WEBR_MODULE')
        if engine=='auto':engine='native' if native else 'webr' if module else 'missing'
        if engine=='native':
            if not native:raise RuntimeError('Rscript not found. Install R or use the documented WebR route.')
            run('16_R_biological_figures',[native,str(ROOT/'code/plot_report_figures.R')])
        elif engine=='webr':
            node=shutil.which('node')
            if not module or not node:raise RuntimeError('WebR needs Node and WEBR_MODULE. See docs/R_RUNTIME.md.')
            run('16_R_biological_figures',[node,str(ROOT/'code/run_r_with_webr.mjs'),str(ROOT)])
        else:raise RuntimeError('Install R so Rscript is on PATH, or set WEBR_MODULE. See docs/R_RUNTIME.md.')
        # R itself writes a runtime receipt, also when run natively.
        py('17_cross_language_checks_and_context_maps','code/build_visual_assets.py')
        py('18_report_habitat_map','code/build_habitat_map.py')
        for name in ['M01_parcels_and_survey_coverage','R01_insect_sampling_and_ticks','R03_aquatic_record_matrix']:
            for ext in ['png','pdf','svg']:transfer(f'visuals/figures/{name}.{ext}',f'report_figures/{name}.{ext}')
        for ext in ['png','pdf','svg']:transfer(f'analysis/management/maps/south_pressure_pond_evidence.{ext}',f'report_figures/south_pressure_pond_evidence.{ext}')
        py('19_validate_current_report_results','code/validate_report_results.py')
        py('20_catalogue_and_dictionary','code/catalogue_outputs.py')
        verify_inputs()
        receipt['status']='passed'
    except Exception as error:
        receipt['status']='failed';receipt['error']=str(error)
        raise
    finally:
        receipt['total_seconds']=round(time.perf_counter()-start,3)
        # Avoid machine-specific executable paths in the delivered receipt.
        for step in receipt['steps']:
            step['command']=[sys.executable if k==0 and v==sys.executable else v for k,v in enumerate(step['command'])]
        (ROOT/'audit/run_receipt.json').write_text(json.dumps(receipt,indent=2))
    print(f'Complete: {len(receipt["steps"])} stages; {receipt["total_seconds"]} seconds. See audit/run_receipt.json.',flush=True)

if __name__=='__main__':main()
