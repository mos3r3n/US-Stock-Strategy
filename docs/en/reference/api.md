# Code reference

Generated from the source docstrings. Only modules that are safe to import are listed: `report.py`, `v4.py`, `daily_check.py`, `context.py` and `merge.py` are scripts that run when imported; their role is described in [Data and pipeline](../guide/pipeline.md) and the [Code guide](../guide/code.md).

## Core modules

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
