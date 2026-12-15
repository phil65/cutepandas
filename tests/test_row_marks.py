"""Row marks: display-only highlighted rows (`DataFrameHolder.row_marks`)."""

import time

import numpy as np
import pandas as pd
from prettyqt import constants, gui
import pyarrow as pa
import pytest

from cutepandas import pandasmodels, pandaswidgets
from cutepandas.pandasmodels.dataframemodel import DEFAULT_MARK_COLOR


pl = pytest.importorskip("polars")

BACKGROUND = constants.BACKGROUND_ROLE


def base_frame() -> pd.DataFrame:
    return pd.DataFrame({"n": [3, 1, 2, 5, 4], "s": ["c", "a", "b", "e", "d"]})


@pytest.fixture(params=["pandas", "pandas-arrow", "pyarrow", "polars"])
def frame(request):
    df = base_frame()
    match request.param:
        case "pandas-arrow":
            return df.convert_dtypes(dtype_backend="pyarrow")
        case "pyarrow":
            return pa.Table.from_pandas(df, preserve_index=False)
        case "polars":
            return pl.from_pandas(df)
    return df


def marked(model) -> list[int]:
    """Model rows whose cells have the mark colour (every column)."""
    rows = []
    for row in range(model.rowCount()):
        colors = [model.data(model.index(row, c), BACKGROUND) for c in range(2)]
        if colors == [model.mark_color] * 2:
            rows.append(row)
        else:
            assert colors == [None, None]
    return rows


def test_marks_by_mask_and_positions(frame):
    model = pandasmodels.DataFrameModel(frame)
    assert not model.has_row_marks()
    assert marked(model) == []
    model.set_row_marks(np.array([False, True, False, True, False]))
    assert model.has_row_marks()
    assert marked(model) == [1, 3]
    assert model.mark_color == gui.QColor(*DEFAULT_MARK_COLOR)
    model.set_row_marks([4, 0])  # row positions
    assert model.row_marks is not None
    assert model.row_marks.tolist() == [True, False, False, False, True]
    assert marked(model) == [0, 4]
    model.clear_row_marks()
    assert model.row_marks is None
    assert marked(model) == []


def test_marks_follow_a_display_sort(frame):
    model = pandasmodels.DataFrameModel(frame, sort_mode="permutation")
    model.set_row_marks([1, 3])  # n = 1 and n = 5
    model.sort(0, constants.ASCENDING)  # n: 1, 2, 3, 4, 5
    assert [model.source_row(r) for r in range(5)] == [1, 2, 0, 4, 3]
    assert marked(model) == [0, 4]
    assert model.next_marked_row() == 0
    assert model.next_marked_row(0) == 4
    assert model.next_marked_row(4) is None
    model.clear_sort()
    assert model.next_marked_row(1) == 3


def test_marks_are_shared_and_cleared_with_the_frame(qtbot, frame):
    holder = pandasmodels.DataFrameHolder(frame)
    model = pandasmodels.DataFrameModel(holder)
    other = pandasmodels.DataFrameModel(holder)
    with qtbot.waitSignal(other.dataChanged) as signal:
        holder.set_row_marks([2])
    assert signal.args is not None
    assert signal.args[2] == [BACKGROUND]  # only the background changed
    assert marked(model) == marked(other) == [2]
    holder.df = base_frame()  # a new frame: the marks belonged to the old one
    assert holder.row_marks is None
    assert marked(model) == []


def test_marks_over_value_colours():
    model = pandasmodels.DataFrameModel(base_frame(), color_values=True)
    plain = model.data(model.index(0, 0), BACKGROUND)
    assert plain is not None  # value colour
    model.set_row_marks([0])
    assert model.data(model.index(0, 0), BACKGROUND) == model.mark_color
    assert model.data(model.index(1, 0), BACKGROUND) is not None  # still value colours
    model.mark_color = gui.QColor("red")
    assert model.data(model.index(0, 0), BACKGROUND) == gui.QColor("red")


def test_bad_marks_are_rejected():
    holder = pandasmodels.DataFrameHolder(base_frame())
    with pytest.raises(ValueError, match="5 flags"):
        holder.set_row_marks(np.array([True, False]))
    with pytest.raises(ValueError, match="outside"):
        holder.set_row_marks([0, 5])
    with pytest.raises(TypeError, match="boolean mask or row positions"):
        holder.set_row_marks([0.5])
    holder.set_row_marks(np.array([], dtype=np.int64))  # no positions: nothing marked
    assert holder.row_marks is not None
    assert not holder.row_marks.any()


def test_viewer_paints_marked_rows(qtbot):
    viewer = pandaswidgets.DataFrameViewer(base_frame())
    qtbot.addWidget(viewer)
    viewer.resize(400, 300)
    viewer.show()
    model = viewer.table_data.get_model(skip_proxies=True)
    model.set_row_marks([0])
    image = viewer.table_data.grab().toImage()
    rect = viewer.table_data.visualRect(model.index(0, 0))
    unmarked = viewer.table_data.visualRect(model.index(2, 0))
    marked_color = image.pixelColor(rect.center().x(), rect.top() + 2)
    plain_color = image.pixelColor(unmarked.center().x(), unmarked.top() + 2)
    assert marked_color != plain_color


def test_marks_lookup_is_cheap_on_many_rows():
    """One array index per `data()` call: the same cost on 2M rows as on a few."""
    rows = 2_000_000
    model = pandasmodels.DataFrameModel(pd.DataFrame({"n": np.arange(rows)}))
    mask = np.zeros(rows, dtype=bool)
    mask[::3] = True
    started = time.perf_counter()
    model.set_row_marks(mask)
    assert time.perf_counter() - started < 0.5
    index = model.index(rows - 1, 0)
    started = time.perf_counter()
    for _ in range(1000):
        model.data(index, BACKGROUND)
    assert time.perf_counter() - started < 0.5
    assert model.next_marked_row(rows - 3) == rows - 2  # 1_999_998 = 3 * 666_666
