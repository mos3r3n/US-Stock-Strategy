"""trainer — YAML 驱动的训练 / 回测框架。

只用于研究：读取一个冻结策略（policy.json 等）作为起点，按 YAML 里定义的窗口、评分、约束和搜索空间
做网格搜索或逐项（坐标）搜索，输出候选结果表和最优策略文件。它从不改动 policy.json。

    python3 -m trainer run configs/experiments/v4_cap_grid.yaml
    python3 -m trainer eval configs/experiments/compare_current.yaml
    python3 -m trainer show configs/experiments/v4_retrain.yaml      # 打印合并后的配置，不运行

模块：config（读 YAML）· params（按路径改参数）· data（行情）· evaluate（模拟与指标）
      · objective（评分与约束）· search（网格 / 坐标搜索，可并行）· output（结果文件）· cli（命令行）
"""
__version__ = '1.0'
