# GitHub项目与评分者补充包

GitHub公开仓库放注释代码、来源与字段说明、汇总CSV、运行核查记录，以及两张R图。
老师点仓库链接即可查看这些内容。

完整重跑还需要随报告提交的 `Arran_Assessor_Inputs_2026-12-08_v2.zip`。
把它解压到项目根目录，保留 `raw/` 和 `metadata/reference_results/` 两个目录。
补充包内有原始工作簿、地图、下载的参考数据及9张只用于最终核查的既有结果表。
逐条课程记录和外部数据保留原来源使用条件，供获授权的评分者使用。

准备Python 3.12和R，然后在项目目录执行：

```bash
python -m pip install -r requirements.txt
python run_all.py
```

20步流水线会生成完整清洗数据、Darwin Core格式导出、空间叠加、蛾类寄主匹配、
管理比较及五张正文图，最后执行38项核查。R与Python数值核对也在流水线中。
R安装方式及WebR替代路线见 `docs/R_RUNTIME.md`。

公开仓库与补充包已在空目录联合重跑；本次报告正文未修改。
提交时需要把仓库链接及最终commit写入报告，同时附上补充包。
作者应理解并审阅分析选择、代码和生态解释。
