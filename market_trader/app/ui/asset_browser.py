from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from market_trader.app.data.asset_catalog import AssetCategory, AssetOption


class AssetBrowserWidget(QWidget):
    asset_selected = Signal(object)
    asset_activated = Signal(object)

    def __init__(self, categories: tuple[AssetCategory, ...], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.categories = categories
        self.tables: dict[str, QTableWidget] = {}
        self._asset_map: dict[tuple[str, int], AssetOption] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        hint = QLabel("Выберите актив из списка. Двойной клик по строке сразу запускает проверку.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #475569;")

        self.tabs = QTabWidget()
        self.tabs.currentChanged.connect(self._handle_tab_changed)

        layout.addWidget(hint)
        layout.addWidget(self.tabs)

        self._build_tabs()

    def _build_tabs(self) -> None:
        for category in self.categories:
            table = QTableWidget(0, 5)
            table.setHorizontalHeaderLabels(["Актив", "Тикер", "Рынок", "Тип", "Кратко"])
            table.setEditTriggers(QAbstractItemView.NoEditTriggers)
            table.setSelectionBehavior(QAbstractItemView.SelectRows)
            table.setSelectionMode(QAbstractItemView.SingleSelection)
            table.setAlternatingRowColors(True)
            table.verticalHeader().setVisible(False)
            table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)

            for row, asset in enumerate(category.assets):
                table.insertRow(row)
                values = [asset.name, asset.ticker, asset.market, asset.instrument_type, asset.summary]
                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    if column == 4:
                        item.setToolTip(value)
                    table.setItem(row, column, item)
                self._asset_map[(category.key, row)] = asset

            table.itemSelectionChanged.connect(lambda category_key=category.key: self._emit_selection(category_key))
            table.itemDoubleClicked.connect(lambda _item, category_key=category.key: self._emit_activation(category_key))

            self.tables[category.key] = table
            self.tabs.addTab(table, category.label)

        if self.categories:
            first_category = self.categories[0]
            first_table = self.tables[first_category.key]
            if first_table.rowCount() > 0:
                first_table.selectRow(0)
                self._emit_selection(first_category.key)

    def _handle_tab_changed(self, index: int) -> None:
        if index < 0 or index >= len(self.categories):
            return
        category = self.categories[index]
        table = self.tables[category.key]
        if table.currentRow() < 0 and table.rowCount() > 0:
            table.selectRow(0)
        self._emit_selection(category.key)

    def _emit_selection(self, category_key: str) -> None:
        table = self.tables[category_key]
        row = table.currentRow()
        asset = self._asset_map.get((category_key, row))
        if asset is not None:
            self.asset_selected.emit(asset)

    def _emit_activation(self, category_key: str) -> None:
        table = self.tables[category_key]
        row = table.currentRow()
        asset = self._asset_map.get((category_key, row))
        if asset is not None:
            self.asset_activated.emit(asset)

    def current_asset(self) -> AssetOption | None:
        index = self.tabs.currentIndex()
        if index < 0 or index >= len(self.categories):
            return None
        category = self.categories[index]
        row = self.tables[category.key].currentRow()
        return self._asset_map.get((category.key, row))

    def current_category(self) -> AssetCategory | None:
        index = self.tabs.currentIndex()
        if index < 0 or index >= len(self.categories):
            return None
        return self.categories[index]

    def current_assets(self) -> tuple[AssetOption, ...]:
        category = self.current_category()
        return category.assets if category is not None else ()

    def select_asset_by_ticker(self, ticker: str) -> bool:
        for category_index, category in enumerate(self.categories):
            for row, asset in enumerate(category.assets):
                if asset.ticker != ticker:
                    continue
                self.tabs.setCurrentIndex(category_index)
                table = self.tables[category.key]
                table.selectRow(row)
                self._emit_selection(category.key)
                return True
        return False
