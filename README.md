# CutePandas (moved into prettyqt)

**This package is retired.** Its dataframe models, delegates and widgets now live in
[prettyqt](https://github.com/phil65/prettyqt) as `prettyqt.dataframes`
(prettyqt 1.79.0 and later; documentation:
[Dataframes](https://phil65.github.io/prettyqt/)).

```sh
pip install "prettyqt[pyside6,dataframes]"   # add `polars` for polars frames
```

```python
# before
from cutepandas.pandaswidgets import DataFrameViewer
# now
from prettyqt.dataframes.pandaswidgets import DataFrameViewer
```

Module names below the package are unchanged (`frames`, `pandasmodels`, `pandaswidgets`,
`delegates`, `utils`). The git history of the code continues in prettyqt; the last
release of this package is 0.8.0 on PyPI. Open issues and pull requests moved to
prettyqt (#223, #224, #225).
