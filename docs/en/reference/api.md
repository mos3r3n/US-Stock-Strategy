# Code reference

Generated from the source docstrings. The core code is the `usstrat/` package, split into layered modules; the root scripts `report.py`, `v4.py`, `daily_check.py`, `context.py` and `merge.py` are only entry points for `run.sh` and the scheduled tasks; see the [Code guide](../guide/code.md).

## Core library `usstrat`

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

## Daily jobs (`python3 -m usstrat ...`)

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

## Training framework `trainer`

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

## Tools

```{eval-rst}
.. automodule:: tools.fill_fetch
   :members: fill
```
