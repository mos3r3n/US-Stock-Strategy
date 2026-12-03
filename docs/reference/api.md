# 代码参考

从源码文档字符串自动生成。只列出可安全导入的模块：`report.py`、`v4.py`、`daily_check.py`、`context.py`、`merge.py` 是脚本，导入即运行，作用见 [数据与运行流程](../guide/pipeline.md)。

## 核心模块

```{eval-rst}
.. automodule:: load
   :members:
   :undoc-members:

.. automodule:: engine
   :members:
   :undoc-members:

.. automodule:: live
   :members:
   :undoc-members:

.. automodule:: portfolio
   :members:
   :undoc-members:

.. automodule:: pit
   :members:

.. automodule:: metrics
   :members:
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
