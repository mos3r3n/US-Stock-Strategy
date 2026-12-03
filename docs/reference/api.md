# 代码参考

从源码文档字符串自动生成。核心代码在 `usstrat/` 包里，按层次分模块；根目录的 `report.py`、`v4.py`、`daily_check.py`、`context.py`、`merge.py` 只是给 `run.sh` 和定时任务用的入口，结构见 [代码导览](../guide/code.md)。

## 核心库 `usstrat`

```{eval-rst}
.. automodule:: usstrat

.. automodule:: usstrat.paths
   :members:

.. automodule:: usstrat.policy
   :members:

.. automodule:: usstrat.config

.. automodule:: usstrat.data
   :members:

.. automodule:: usstrat.signals
   :members:
   :undoc-members:

.. automodule:: usstrat.rangemodel
   :members:
   :undoc-members:

.. automodule:: usstrat.execution
   :members:
   :undoc-members:

.. automodule:: usstrat.rules
   :members:
   :undoc-members:

.. automodule:: usstrat.pit
   :members:

.. automodule:: usstrat.portfolio
   :members:
   :undoc-members:

.. automodule:: usstrat.metrics
   :members:
```

## 每日任务（`python3 -m usstrat ...`）

```{eval-rst}
.. automodule:: usstrat.__main__
   :members:

.. automodule:: usstrat.report
   :members: main

.. automodule:: usstrat.compare
   :members: main

.. automodule:: usstrat.alerts
   :members: main

.. automodule:: usstrat.context
   :members: main

.. automodule:: usstrat.merge
   :members: main
```

## 训练框架 `trainer`

```{eval-rst}
.. automodule:: trainer

.. automodule:: trainer.schema
   :members: find, check, check_config, expand, value

.. automodule:: trainer.config
   :members:

.. automodule:: trainer.params
   :members:

.. automodule:: trainer.data
   :members:

.. automodule:: trainer.evaluate
   :members:

.. automodule:: trainer.objective
   :members:

.. automodule:: trainer.search
   :members:

.. automodule:: trainer.output
   :members:

.. automodule:: trainer.cli
   :members:
```

## 工具

```{eval-rst}
.. automodule:: tools.fill_fetch
   :members: fill
```
