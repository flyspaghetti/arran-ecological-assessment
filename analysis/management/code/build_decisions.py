"""Emit explicit qualitative judgments and drafting tasks (planning, not essay)."""
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parents[1]
def table(name,rows):
    with (ROOT/'tables'/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

scenarios=[
 ('N_S0','North','Continuation','延续现行管理下开放—石楠—蕨丛—木本资源的变化轨迹，作为共同参照。','记录到的杜鹃及取食扰动继续处于现行管理之下；恢复机会留待处理。','作为参照保留；若选南坡，北坡沿用现行管理。','北坡地块及周边动物使用范围','现行管理维持；未来变化率未观测'),
 ('N_S1','North','Native woody regeneration led','可在既有本土木本和林缘附近增加幼树建立与后续木本结构，是北坡最明确的替代恢复方向。','木本扩展占用开放地的部分空间；措施与现有石楠、草地及候选寄主资源需要分区。','可信备选；当前建立、种源与作业单元证据尚不足以排到首位。','适宜林缘单元；多年建立到更长期结构发展','以相容地面上的自然更新为主；针对已确认限制采取措施'),
 ('N_S2','North','Open/wet mosaic led','可保持已有开放/湿润和木本资源，定向处理3个定位的杜鹃注记位置。','现有压力主要为属级注记，处理对象和可实现恢复收益尚较粗；保留开放结构也限制木本扩展范围。','可实施的候选路径；现有材料对南坡给出了更具体的压力—资源共同对象。','已定位单元；保留草地、石楠和湿润镶嵌','属级杜鹃先确认对象；兼容单元可支持局部本土更新'),
 ('S_S0','South','Continuation','延续现行管理下湿地/池塘、开放资源与既有木本的变化轨迹，提供干预比较基线。','已有种级入侵植物位置和木本受损记录缺少针对性恢复响应；近期扩张速度未知。','相较定向恢复，遗漏了已有具体对象的管理机会。','南坡地块；湿地功能可能关联邻接区域','保持实际现行实践；当前状态按现场记录描述'),
 ('S_S1','South','Native woody regeneration led','南坡既有桦、花楸、白蜡、山楂等可提供木本恢复起点；局部保护和更新具有合理方向。','木本主导目标需要在湿地/池塘和开放资源较多的背景下限定范围，可能改变地面资源与遮阴。','纳入南坡分区方案的局部组成；现有证据更支持以镶嵌资源为主目标。','适宜本土木本单元；邻接湿地和开放资源同时评价','保持水文和重要开放资源；更新收益按存活、生长阶段验证'),
 ('S_S2','South','Open/wet mosaic led','对定位的R. ponticum分批控制并保留原有本土资源；12处种级位置中5处精确接到池塘采样坐标，10处有候选寄主植物记录。','需要持续复查再生、细致作业及本土植被恢复监测；清除投入持续，短期扰动集中在处理足迹。','当前工作推荐：南坡开展保留镶嵌资源的分区压力管理，兼容处支持本土更新；北坡管理维持现状。','已定位压力—资源单元和相关湿地功能范围；预期局地收益','定位、分批和复查是方案组成；作业前核对对象、资源边界及通行条件'),
]
table('resolved_scenario_judgments.csv',[dict(scenario_id=i,site=s,strategy=t,expected_gain=g,tradeoff_or_cost=c,current_judgment=j,effect_extent_time=e,package_assumption=a,evidence_basis='2026-09 field records; original parcel geometry; source habitat map; published mechanism',historical_context='HIST01/HIST02: dated regional/local woodland management context informs competing constraints; plot preference uses located field resources',implementation_link='management_action_outcome_rules.csv',confidence='Qualitative planning judgment; achieved benefit and magnitude require follow-up') for i,s,t,g,c,j,e,a in scenarios])

effects=[
 ('E01','南坡定位的杜鹃—湿地/池塘资源','定向分批处理并复查再生','减少已记录入侵植物造成的持续竞争/遮阴压力；本土植被恢复为预期收益。','作业单元及水文相连受影响范围；初期扰动、后续多年恢复','规划阶段预期局地正效应；具体显著性由足迹和重要特征状态判断。','13条种级行合并12坐标；5坐标与池塘事件精确一致','R. ponticum清除/再生 + 地面本土植物和水体边缘状态','本土资源仍存，分批作业可避开敏感地面；方法依现场条件选择'),
 ('E02','南坡已有本土木本','在适宜单元支持更新、对受损株体采取相应保护','改善株体存活、长高与补充，逐步增加木本结构。','株体—更新斑块；多年到更长期','预期局地正效应；贡献以建立结果为依据。','5处山楂受损；另有其他本土木本记录','存活、阶段转移和损伤；同单元开放/湿润资源','控制真实限制；种源和株体状态用于选具体单元'),
 ('E03','北坡本土林缘与开放资源','林缘自然更新为重点的备选方案','增加木本建立机会，同时改变拟更新单元的地面资源和结构。','局部林缘；随结构发育扩大；多年','局地木本收益与开放资源变化需共同权衡；当前排为可信备选。','桦/桤木/花楸、开放生境与动物记录','更新存活、生长及草地/石楠/寄主资源连续性','保留重要开放湿润单元；更新单元范围尚待地图落实'),
 ('E04','两坡开放地与湿润地面资源','木本结构扩展','随树冠发展，局部光照和植被结构改变，影响草地/湿地资源使用。','实际扩展和遮阴单元；较长期、逆转较慢','作为方案取舍的局地效应纳入；大面积转换会增加影响范围。','开放/湿润植物；草地鹨/旋木雀记录；候选寄主类型','对应资源状态和目标动物重复使用','分区保留与更新；文献响应按生境、季节、指标分别应用'),
 ('E05','蛾类不同生活阶段的植物资源','处理入侵灌木或促进木本更新时保留原有候选寄主','让管理足迹避开仍可能被使用的地面和木本资源。','已记录植物位置及实际资源斑块；随措施实施','局地资源保留价值；幼虫使用调查在会改变布局时安排。','两坡14个原蛾类名称的地块内候选连接；压力位置也有寄主植物','候选寄主保留、资源状态、需要时幼期利用','以可追溯的种级/属级关系分别解释'),
 ('E06','SSSI相关湿地/林地和植物特征','拟作业进入指定地参考范围','实际特征状态改变可能影响保护目标，需把作业边界接到有关特征。','具体重要特征及功能范围；随作业持续时间','指定地重要性为国家层级；效应尺度按真实特征贡献判断。','南坡91.8%参考重叠；官方通知同时包含高地生境、桦林等','重要特征范围、状态及处理足迹','保留水文与有关特征；执行前完成现场核对和适用程序'),
 ('E07','历史whitebeam地点和移动动物','局部树木/通行作业、压力变化','核对当前本土树木及动物资源使用，调整具体作业位置和时段。','历史点附近实际树木；移动动物的地块外功能范围','当前资料提供定位线索；效应范围随实际使用和作业相交关系确定。','历史同点记录；相机和声学的既有鉴定/空间状态','针对拟改变资源的核验','其他坡维持管理；跨界生态响应纳入追踪'),
 ('E08','另一坡保持现有管理的场景','选南坡干预，北坡延续管理','提供未主动干预坡面的长期背景记录，并保留北坡资源和后续机会。','两坡与共同的移动动物范围；重复监测','履行单坡恢复要求；成效解释使用同坡前后及合适参照单元。','作业要求；两坡地块与调查布局','两坡资源变化、管理实施与可能共享压力','地块管理安排保持独立；监测设计考虑共同环境变化'),
]
table('effect_judgments_with_scope.csv',[dict(effect_id=i,feature=f,action=a,expected_effect=e,extent_duration=d,significance_judgment=j,local_evidence=l,monitoring_result=m,assumptions=c) for i,f,a,e,d,j,l,m,c in effects])

sensitivity=[
 ('移去山楂案例','南坡镶嵌—压力管理仍保留为工作推荐','种级杜鹃、湿地/池塘、现存植物资源和保护背景仍支持方案；局部更新的说明减少。'),
 ('移去蛾类寄主案例','工作地点推荐保持；作业范围说明的生态精度下降','共同对象仍包括已记录的湿地/池塘、本土植物和压力；寄主关系增加了资源保留依据。'),
 ('只使用种级杜鹃行','南坡具体管理对象仍成立','保留12个唯一坐标，含5个与池塘事件同址位置；属级注记只作辅助。'),
 ('降低SSSI叠加在选址中的权重','南坡仍有具体压力—资源对象；地点优先程度变弱','选址论证同时依赖可恢复过程；保护范围主要改变措施约束及影响评价。'),
 ('发现北坡存在更完整的可行更新单元且木本恢复为主要目标','可能改选北坡木本更新方案','新增证据将改变相同目标下的可实现收益比较；需同时评价开放资源代价。'),
 ('南坡实际作业难以避开重要湿地，或长期复查无法落实','南坡方案需要缩小或改选北坡','选择依据包含生态收益的实现条件和作业代价；执行条件属于推荐内容。'),
]
table('preference_sensitivity.csv',[dict(question=q,judgment=j,reason=r) for q,j,r in sensitivity])

plan=[
 ('Lay summary','最后完成','选址、恢复结构、主要收益和需要保留的资源','≤200词；方法和不确定性只留影响决策的内容','完整结论'),
 ('Introduction','目的','交代单坡恢复任务、现存资源和策略比较目标','简短背景→明确评价问题','原始作业'),
 ('Methods','桌面与空间','说明参考图层、KML、历史管理文档、坐标/计数单位和原始地图恢复','方法总表；原文时间、空间适用范围与来源置附录','来源记录；HIST01/HIST02/ACCESS01'),
 ('Methods','所有调查组','各组对象、采样单位、努力和现场角色/组织','正文方法表配连贯解释；所有组覆盖；补入本人/Yunyi的bracken协作与南坡后段降雨调整','原协议；用户2026-12-06亲历补充'),
 ('Methods','处理与评估','说明含蜱/去蜱、零/缺测、分类状态和共同情景比较','把关键选择与其用途相连','既有代码+本轮定性判断'),
 ('Results','保护及历史背景','历史管理问题与2026年基线在哪些方面相接','背景图和注明时间/范围的历史证据小表；按实际对应关系进入讨论','KML/SSSI/AWI/NBN；HIST01/HIST02一手管理文档'),
 ('Results','Phase I与植被','现有生境如何排列、哪些重要单元已有现场依据','生境图+target notes；冲突分类集中说明','南坡15源单元；北坡点位/手绘待定位'),
 ('Results','陆生无脊椎','不同采样生境的捕获组成与蜱贡献','含蜱/去蜱图，显示点数和采样单位','既有R图'),
 ('Results','水生资源','池塘和溪流分别记录何种组成','水生图，明确南溪流零样本、北溪边界外位置','既有R图/事件表'),
 ('Results','鸟蝙蝠哺乳类','动物记录连接到哪些资源结构和空间范围','精简综合表；AM/PM细节进附录','点计数、分类表、相机表'),
 ('Results','综合特征','把各组收束成开放/湿润、本土木本、压力与移动动物','特征—证据—拟受影响过程表','完整基线'),
 ('Discussion i','共同情景比较','六个坡面×策略组合的预期收益、代价和取舍；历史与本次证据怎样影响限制过程的优先级','共同标准比较；历史背景+本地资源/压力+可实现收益','resolved_scenario_judgments；historical_management_integration'),
 ('Discussion i','资源线','不同生活阶段需要的资源如何改变作业范围','选一个与方案选择有关的实例；全寄主表入附录','寄主筛查+压力/资源同址'),
 ('Discussion i','过程线','减少压力后怎样判断目标植被真正建立','干预→资源保留→建立→结构；接入相关实证研究','更新和清除后恢复文献'),
 ('Discussion i','影响尺度','实际足迹、持续时间及生态功能决定作用范围','以E01–E08为依据，突出重要效应','CIEEM相关章节'),
 ('Discussion ii','局限与补查','每项缺口会改变哪一个管理判断','集中说明一次；未来调查与本报告补齐任务分开','针对决策的补查表'),
 ('Discussion iii','推荐','南坡保留镶嵌资源、分批压力管理；北坡保持管理','交代原因、先后单元、目标资源和备选条件；把维护/通行列入具体措施','方案比较与敏感性检查；management_action_outcome_rules'),
 ('Discussion iii','成效与调整','什么生态结果支持继续投入、改变方法或转移位置','以本地资源为单位跟踪处理、再生、恢复和旁侧资源；结合实施成本/维护条件调整','management_action_outcome_rules；阶段性监测'),
 ('Appendices','可追溯支撑','完整方法、源行、零/缺测、寄主、地图与代码来源','按正文调用组织；每份附录有用途','现有数据包+本轮包'),
]
table('paragraph_and_figure_tasks.csv',[dict(section=s,paragraph_task=t,question=q,presentation=p,evidence=e) for s,t,q,p,e in plan])

history=[
 dict(source_id='HIST01',primary_source='Scottish Natural Heritage, 2011, Arran Northern Mountains SSSI Site Management Statement',url='https://www.nature.scot/sites/default/files/site-special-scientific-interest/90/site-management-statement.pdf',location='Printed p6, condition table',dated_observation='Upland birch woodland: unfavourable, declining (May 2008); breeding bird assemblage: favourable, maintained (July 2009)',spatial_scope='SSSI notified features; candidate-plot contribution to historical assessment not mapped',connection_to_own_evidence='两坡本土木本、开放/湿润资源与南坡指定地交集',analytical_use='为兼顾林地恢复与开放/湿润资源提供历史目标背景',placement='Desk-study Results; Discussion i',read_scope='Condition table independently read; dates and feature scope retained'),
 dict(source_id='HIST02',primary_source='Clements, V., 2016, Arran Deer Management Plan 2016–2025 Background Information, August draft',url='https://arrandmg.deer-management.co.uk/wp-content/uploads/2016/08/Arran-DMP-Background-Information.pdf',location='Printed p30, Area2 and closing assessment',dated_observation='Lochranza hill woodland: young birch/willow present; invasive shrubs judged a greater short/medium-term constraint than herbivore impacts',spatial_scope='Area2 woodland, approximately100ha; intersection with candidate plots not independently resolved',connection_to_own_evidence='本次种级杜鹃、湿地/池塘同址记录及本土木本受损',analytical_use='比较持续压力与建立过程；分批控制定位入侵植物并跟踪本土恢复',placement='Desk-study Results; Discussion i and iii',read_scope='Area2 paragraph and adjacent recommendations independently read; historical context retained'),
 dict(source_id='ACCESS01',primary_source='North Ayrshire Council, Core Paths Plan, Map1 Lochranza',url='https://www.north-ayrshire.gov.uk/Document-library/core-paths-plan-map1.pdf',location='p2 route table; p1 mapped routes',dated_observation='AR12: Lochranza to Laggan, track/path; AR13: Lochranza The Haven to Narachan, road',spatial_scope='Official Lochranza route context; no new plot/route intersection computed',connection_to_own_evidence='植物组入口图、湿润地面、拟处理植物位置',analytical_use='把通行、维护可达性和敏感地面避让纳入每项措施；具体几何关系待核对',placement='Methods/source appendix; relevant recommendation',read_scope='Official route table read; detailed route/plot spatial join remains separate'),
]
table('historical_management_integration.csv',history)

actions=[
 ('A01','南坡定位的杜鹃—池塘/湿润资源单元','以已记录种级位置及相邻需保留资源选首批小单元，按地面和水体条件选择定向处理方法','记录处理范围、杜鹃再生、本土地面植物和水体边缘状态','目标植物维持受控、本土资源保留/恢复且复查可持续时，扩展到相似单元','再生持续则调整复查/处理；恢复受阻则检查种源与建立条件；湿地或寄主资源受损则调整位置和作业方式','保留湿润地面、潜在寄主和本土木本；按现有可达路径安排人员与材料','重复植被记录、固定照片和实际维护/作业日志；按相同季节窗口跟踪','E01/E05；12处种级坐标及5个池塘同址事件；HIST02提供历史背景'),
 ('A02','兼容单元内本土木本建立','根据现有株体、种源和损伤选局部保护/更新单元，标记株体并设合适的同坡参照','记录损伤、存活、高度和阶段补充；并观察周围开放/湿润资源','持续存活和长高改善、邻接资源保持且维护可行时，考虑扩大','损伤降低但建立未改善时检查其他限制；措施失效则调整；资源或通行冲突则移动/缩小','保留地面与开放资源，通行/维护纳入保护形式选择','基线及生长季后复测；长期观察阶段转移；需要时区组化可比参照','E02/E03；多种本土木本，山楂仅为局部例子；Gullett及Maclean研究'),
 ('A03','两坡需保留的开放—湿润—木本镶嵌资源','两坡分层记录资源；南坡进一步配置保留单元与拟改变单元','跟踪植被组成与结构、候选寄主、地面状况及与管理相关的动物使用','南坡资源状态与目标恢复方向一致时维持配置；北坡持续记录背景变化','南坡出现资源损失或结构偏离目标时调整更新位置、处理范围或管理强度；北坡维持现行管理','在已记录资源范围内安排南坡作业通行；动物核查优先服务实际拟改变资源','基线/后续同位置、同方法和可比季节观察，使用既有样本单位','E04/E05/E06/E07；各组完整基线；HIST01提供目标背景'),
 ('A04','作业和维护可达性','逐单元检查入口、可用路线和敏感地面，选择设施与人员活动的位置','记录通行受阻、绕行、裸地/侵蚀及设施维护状况','可维护且通行和周围资源状态保持时继续','出现挡路或敏感地面损伤时调整设施、路线或单元大小','官方路线表与植物组入口图分别保留来源；具体路径按实际空间核对','作业/复查时记录，与生态监测共同作为下一批实施依据','ACCESS01；原植物组方法图；E01–E08的实际足迹'),
]
table('management_action_outcome_rules.csv',[dict(action_id=i,site_scope='Selected South intervention; North current-management background; North intervention only if the alternative site is selected',target_unit=t,first_action=a,ecological_result=r,continue_or_expand=c,adjust_response=j,retained_resources_access=k,monitoring_design=m,evidence=e) for i,t,a,r,c,j,k,m,e in actions])

readiness=[
 ('R01','整坡比较、资源/过程主线','已具备','六个共同情景、八条影响路径与敏感性判断齐备','已融入历史背景与措施—成效规则','可起草'),
 ('R02','各组数据与关键图形','已具备首稿材料','已整理全部调查组；R图与主要数值核对已完成','从现有图中定正文版本、图号及调用位置','与写作同步收束'),
 ('R03','Phase I空间呈现','主要内容缺口','南坡15个源单元已恢复/初审；北坡定位、若干分类及覆盖未收束','校对分类/target notes/覆盖，明确可确认和待核对范围；影响面积按证据精度呈现','初稿可用有标记工作图；完整地图在定稿前补齐'),
 ('R04','文献—论点与引用','可支撑当前论证，需最终核对','关键机制文献和历史一手资料的相关段已读','逐项核对实际引用、阅读范围、图层日期和计数口径；仅有摘要的细节按已读来源调整','与写作同步收束'),
 ('R05','个人方法事实','已补齐','Bo Xiao/Yunyi bracken分工、扫网、日期与降雨调整已确认','将确认事实接到Methods和对应局限','可起草'),
 ('R06','GitHub与交付整合','必交事项待落实','多份可重现数据包、代码与来源已存在；当前课程提交入口尚待完成','合并当前分析版本、原始/清理数据、元数据及运行入口，核对访问和复现','不阻塞首稿；提交前必须完成'),
 ('R07','正文装配与三轮修改','进入下一阶段','段落任务与主图用途已定','按Methods/Results→Discussion→Introduction/summary成文，再做结构、证据、语言版面修订','现在开始'),
]
table('current_draft_readiness.csv',[dict(item_id=i,item=t,status=s,evidence=e,next_action=a,when_needed=w) for i,t,s,e,a,w in readiness])
print('Wrote 6 scenario judgments, 8 scoped effects, 6 sensitivity checks and 19 drafting tasks.')
print('Integrated 3 primary-source context records, 4 action/outcome rules and 7 current readiness items.')
