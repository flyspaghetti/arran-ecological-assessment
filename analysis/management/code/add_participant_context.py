"""Attach participant-supplied context without altering original counts/effort."""
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
d=pd.read_csv(ROOT/'inputs/insect_events.csv')
d=d[d.habitat=='Bracken'].copy()
d['point_number']=d.event_id.str.extract(r'-B(\d+)$').astype(int)
d=d.sort_values(['date','point_number'])
d['sampling_identification_data_team']='Bo Xiao; Yunyi Zhang'
d['participant_confirmed_tool']='Sweep net'
d['participant_weather_context']=d.site.map({'North':'First day sunny','South':'Second day: rain began at approximately the tenth bracken point'})
d['participant_late_session_adjustment']=d.site.map({'North':'No adjustment reported in this clarification','South':'Last few points closer together and sampled more hurriedly'})
d['rain_status_at_individual_event']='Not individually assigned; onset recalled approximately'
d['context_provenance']='Bo Xiao, personal field recollection, project conversation 2026-12-06'
d['date_link_provenance']='Event Core and General Summary v4 p2: North 14 September, South 15 September 2026'
d.to_csv(ROOT/'tables/bracken_participant_context.csv',index=False,encoding='utf-8-sig')
assert d.groupby('site').size().to_dict()=={'North':15,'South':14}
assert set(d.effort_actions)=={4.0}
print('Added participant context to 29 bracken events; original effort and catches retained.')
