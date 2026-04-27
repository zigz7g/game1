from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from market_trader.app.agents.final_decision_agent import FinalDecisionAgent
from market_trader.app.agents.market_scan_agent import AnalysisBundle, MarketScanAgent, MarketScanRow
from market_trader.app.backtesting.backtester import Backtester
from market_trader.app.config import Settings
from market_trader.app.data import QuoteRequest, build_default_market_data_service
from market_trader.app.data.asset_catalog import AssetOption, get_catalog
from market_trader.app.data.cache import DataFrameCache
from market_trader.app.data.data_provider import DataProviderError
from market_trader.app.portfolio import PortfolioCalculator, PortfolioPlan, PortfolioRebalancer, StoredPortfolioPlan
from market_trader.app.risk.risk_manager import RiskManager
from market_trader.app.storage.database import Database
from market_trader.app.strategies.strategy_modes import MODE_SETTINGS, ModeSettings, get_mode_settings
from market_trader.app.trading.paper_broker import PaperBroker
from market_trader.app.ui.advanced_details import AdvancedDetailsWidget
from market_trader.app.ui.asset_browser import AssetBrowserWidget
from market_trader.app.ui.market_overview import MarketOverviewWidget
from market_trader.app.ui.portfolio_planner import PortfolioPlannerWidget
from market_trader.app.ui.widgets import ResultCard


def format_money(value: float) -> str:
    sign = "+" if value > 0 else ""
    return f"{sign}{value:,.2f} ₽"


def format_timestamp(value: datetime | None) -> str:
    if value is None:
        return "время не указано"
    return value.strftime("%d.%m.%Y %H:%M")


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings

        self.provider = build_default_market_data_service(
            cache=DataFrameCache(settings.cache_dir),
            settings=settings,
        )
        self.backtester = Backtester(
            initial_capital=settings.default_balance,
            commission_rate=settings.commission_rate,
        )
        self.risk_manager = RiskManager()
        self.database = Database(settings.database_path, default_balance=settings.default_balance)
        self.paper_broker = PaperBroker(self.database)
        self.decision_agent = FinalDecisionAgent()
        self.portfolio_calculator = PortfolioCalculator()
        self.portfolio_rebalancer = PortfolioRebalancer()
        self.scan_agent = MarketScanAgent(
            provider=self.provider,
            backtester=self.backtester,
            risk_manager=self.risk_manager,
            decision_agent=self.decision_agent,
            default_period=settings.default_period,
            default_interval=settings.default_interval,
        )

        self.selected_asset: AssetOption | None = None
        self.current_portfolio_plan: PortfolioPlan | StoredPortfolioPlan | None = None
        self.latest_decision = None
        self.latest_evaluation = None
        self.latest_backtest = None
        self.latest_prices: dict[str, float] = {}
        self.latest_asset_ticker: str | None = None
        self.latest_asset_name: str | None = None
        self.latest_scan_rows: list[MarketScanRow] = []
        self.latest_scan_scope: str | None = None
        self.latest_scan_mode_label: str | None = None

        self.setWindowTitle("Market Trader MVP")
        self.resize(1500, 960)
        self._build_ui()
        self._apply_styles()
        self.result_card.set_idle()
        self._load_saved_portfolio_plan()
        self.refresh_portfolio()
        self._update_action_buttons()

    def _build_ui(self) -> None:
        root = QWidget()
        outer_layout = QVBoxLayout(root)
        outer_layout.setContentsMargins(18, 18, 18, 18)
        outer_layout.setSpacing(12)

        title = QLabel("Простой AI-помощник по рынку")
        title.setStyleSheet("font-size: 28px; font-weight: 700; color: #0f172a;")
        subtitle = QLabel(
            "Слева выберите актив или целую категорию. Справа находятся отдельные рабочие зоны: решение, обзор рынка, портфель, demo-торговля и подробности."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #475569; font-size: 14px;")

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_right_panel())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([420, 1040])

        self.status_label = QLabel(
            "Важно: реальные сделки отключены. Приложение работает только в demo mode."
        )
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #7c2d12; font-weight: 600;")

        outer_layout.addWidget(title)
        outer_layout.addWidget(subtitle)
        outer_layout.addWidget(splitter, 1)
        outer_layout.addWidget(self.status_label)

        self.setCentralWidget(root)
        initial_asset = self.asset_browser.current_asset()
        if initial_asset is not None:
            self._on_asset_selected(initial_asset)

    def _build_left_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        selection_box = QGroupBox("Выбор актива")
        selection_layout = QVBoxLayout(selection_box)
        selection_layout.setSpacing(10)

        self.asset_browser = AssetBrowserWidget(get_catalog())
        self.asset_browser.asset_selected.connect(self._on_asset_selected)
        self.asset_browser.asset_activated.connect(lambda _asset: self.check_asset())
        selection_layout.addWidget(self.asset_browser)

        action_box = QGroupBox("Действия")
        action_layout = QGridLayout(action_box)
        action_layout.addWidget(QLabel("Режим"), 0, 0)

        self.mode_combo = QComboBox()
        for mode in MODE_SETTINGS.values():
            self.mode_combo.addItem(mode.label)
        self.mode_combo.currentTextChanged.connect(self._update_mode_description)

        self.mode_description = QLabel(get_mode_settings(self.mode_combo.currentText()).description)
        self.mode_description.setWordWrap(True)
        self.mode_description.setStyleSheet("color: #475569;")

        self.selected_asset_label = QLabel("Выбран актив: —")
        self.selected_asset_label.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a;")
        self.selected_asset_summary = QLabel("Сначала выберите актив из списка.")
        self.selected_asset_summary.setWordWrap(True)
        self.selected_asset_summary.setStyleSheet("color: #475569;")

        self.check_button = QPushButton("Проверить актив")
        self.scan_button = QPushButton("Проверить всю вкладку")
        self.plan_button = QPushButton("Рассчитать портфель")
        self.buy_button = QPushButton("Купить в demo")
        self.sell_button = QPushButton("Продать в demo")

        self.check_button.clicked.connect(self.check_asset)
        self.scan_button.clicked.connect(self.scan_asset_list)
        self.plan_button.clicked.connect(self.calculate_portfolio_plan)
        self.buy_button.clicked.connect(self.buy_demo)
        self.sell_button.clicked.connect(self.sell_demo)

        action_layout.addWidget(self.mode_combo, 1, 0)
        action_layout.addWidget(self.mode_description, 2, 0)
        action_layout.addWidget(self.selected_asset_label, 3, 0)
        action_layout.addWidget(self.selected_asset_summary, 4, 0)
        action_layout.addWidget(self.check_button, 5, 0)
        action_layout.addWidget(self.scan_button, 6, 0)
        action_layout.addWidget(self.plan_button, 7, 0)
        action_layout.addWidget(self.buy_button, 8, 0)
        action_layout.addWidget(self.sell_button, 9, 0)

        layout.addWidget(selection_box, 3)
        layout.addWidget(action_box, 2)
        return panel

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self.workspace_tabs = QTabWidget()

        self.decision_tab = QWidget()
        decision_layout = QVBoxLayout(self.decision_tab)
        decision_layout.setContentsMargins(0, 0, 0, 0)
        self.result_card = ResultCard()
        decision_layout.addWidget(self.result_card)

        self.market_overview = MarketOverviewWidget()
        self.market_overview.asset_activated.connect(self._open_asset_from_overview)

        self.portfolio_planner = PortfolioPlannerWidget(default_capital=self.settings.default_balance)
        self.portfolio_planner.calculate_button.clicked.connect(self.calculate_portfolio_plan)
        self.portfolio_planner.apply_button.clicked.connect(self.apply_portfolio_plan_demo)

        self.demo_tab = QWidget()
        demo_layout = QVBoxLayout(self.demo_tab)
        demo_layout.setContentsMargins(0, 0, 0, 0)
        demo_layout.setSpacing(12)

        self.balance_label = QLabel()
        self.invested_label = QLabel()
        self.total_label = QLabel()
        self.pnl_label = QLabel()

        summary_box = QGroupBox("Виртуальный баланс")
        summary_layout = QHBoxLayout(summary_box)
        for widget in [self.balance_label, self.invested_label, self.total_label, self.pnl_label]:
            widget.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            summary_layout.addWidget(widget)

        self.positions_table = QTableWidget(0, 6)
        self.positions_table.setHorizontalHeaderLabels(
            ["Актив", "Количество", "Средняя цена", "Текущая цена", "Стоимость", "P/L"]
        )
        self.positions_table.horizontalHeader().setStretchLastSection(True)

        self.trades_table = QTableWidget(0, 7)
        self.trades_table.setHorizontalHeaderLabels(
            ["Дата", "Актив", "Сторона", "Количество", "Цена", "Сумма", "Заметка"]
        )
        self.trades_table.horizontalHeader().setStretchLastSection(True)

        demo_layout.addWidget(summary_box)
        demo_layout.addWidget(self.positions_table, 1)
        demo_layout.addWidget(self.trades_table, 1)

        self.advanced_details = AdvancedDetailsWidget()

        self.workspace_tabs.addTab(self.decision_tab, "Решение")
        self.workspace_tabs.addTab(self.market_overview, "Обзор рынка")
        self.workspace_tabs.addTab(self.portfolio_planner, "Портфель")
        self.workspace_tabs.addTab(self.demo_tab, "Тестовая торговля")
        self.workspace_tabs.addTab(self.advanced_details, "Подробности")

        layout.addWidget(self.workspace_tabs)
        return panel

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background: #f5f7f2;
                color: #0f172a;
                font-family: "Segoe UI";
                font-size: 13px;
            }
            QGroupBox {
                border: 1px solid #dbe4dc;
                border-radius: 16px;
                margin-top: 12px;
                padding: 12px;
                background: #ffffff;
                font-weight: 700;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 4px 0 4px;
            }
            QComboBox, QDoubleSpinBox, QSpinBox, QTableWidget, QTabWidget::pane {
                background: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 10px;
            }
            QPushButton {
                background: #0f766e;
                color: white;
                border: none;
                border-radius: 12px;
                padding: 10px 16px;
                font-weight: 700;
                min-height: 40px;
            }
            QPushButton:hover {
                background: #115e59;
            }
            QPushButton:disabled {
                background: #94a3b8;
                color: #e2e8f0;
            }
            QHeaderView::section {
                background: #e7efe9;
                padding: 6px;
                border: none;
                font-weight: 700;
            }
            QTableWidget {
                alternate-background-color: #f7faf8;
                selection-background-color: #d8efe7;
                selection-color: #0f172a;
            }
            QTabBar::tab {
                background: #ebf2ee;
                border: 1px solid #cbd5e1;
                border-bottom: none;
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
                padding: 8px 14px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background: #ffffff;
            }
            #resultCard {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #fff8ec, stop:1 #ffffff);
                border: 1px solid #f4d7a1;
                border-radius: 20px;
                padding: 18px;
            }
            """
        )

    def _load_saved_portfolio_plan(self) -> None:
        stored_plan = self.database.load_latest_portfolio_plan()
        if stored_plan is None:
            return
        self.current_portfolio_plan = stored_plan
        self.portfolio_planner.set_plan(stored_plan)
        self.portfolio_planner.capital_input.setValue(stored_plan.capital)
        self.portfolio_planner.set_execution_text(
            "Последний портфельный план восстановлен из локальной базы. Можно сразу обновить расчет или применить его в demo."
        )

    def _on_asset_selected(self, asset: AssetOption) -> None:
        self.selected_asset = asset
        self.selected_asset_label.setText(f"Выбран актив: {asset.name} ({asset.ticker})")
        self.selected_asset_summary.setText(self._build_asset_summary(asset))
        if self.latest_asset_ticker != asset.ticker:
            self.result_card.set_idle()
            self.status_label.setText(
                f"Выбран {asset.name}. Нажмите «Проверить актив», чтобы получить решение, или «Проверить всю вкладку», чтобы увидеть идеи по списку."
            )
        self._update_action_buttons()

    def _build_asset_summary(self, asset: AssetOption) -> str:
        record = self.provider.get_security(asset.ticker)
        if record is None:
            return f"{asset.market} • {asset.instrument_type}. {asset.summary}"
        provider_chain = " → ".join(provider.upper() for provider in record.provider_priority)
        return (
            f"{record.exchange} • {record.instrument_type} • валюта {record.currency}. "
            f"Источники: {provider_chain}. {record.summary}"
        )

    def _update_mode_description(self, mode_text: str) -> None:
        self.mode_description.setText(get_mode_settings(mode_text).description)

    def _set_busy_state(self, busy: bool, status_text: str | None = None) -> None:
        self.check_button.setDisabled(busy)
        self.scan_button.setDisabled(busy)
        self.plan_button.setDisabled(busy)
        self.buy_button.setDisabled(busy)
        self.sell_button.setDisabled(busy)
        self.mode_combo.setDisabled(busy)
        self.asset_browser.setDisabled(busy)
        self.portfolio_planner.calculate_button.setDisabled(busy)
        self.portfolio_planner.apply_button.setDisabled(busy or not self.portfolio_planner.has_plan())
        if status_text:
            self.status_label.setText(status_text)
        if busy:
            QApplication.setOverrideCursor(Qt.WaitCursor)
        else:
            QApplication.restoreOverrideCursor()
        QApplication.processEvents()

    def _friendly_error_message(self, asset: AssetOption, error: Exception) -> str:
        if isinstance(error, DataProviderError):
            return str(error)
        if isinstance(error, ValueError):
            return (
                f"По активу {asset.name} пока не хватило данных для уверенного сигнала. "
                "Лучше попробовать другой актив из списка или повторить позже."
            )
        return f"Пока не получилось проверить {asset.name}. Попробуйте еще раз через пару минут."

    def _has_position(self, ticker: str, latest_price: float) -> bool:
        return self.paper_broker.get_position(ticker, latest_price).quantity > 0

    def _current_position_amounts(self) -> dict[str, float]:
        snapshot = self.paper_broker.get_snapshot(self.latest_prices)
        return {position.ticker: position.market_value for position in snapshot.positions}

    def _update_action_buttons(self) -> None:
        selected_ticker = self.selected_asset.ticker if self.selected_asset else None
        can_buy = (
            self.latest_decision is not None
            and selected_ticker is not None
            and self.latest_asset_ticker == selected_ticker
            and self.latest_decision.decision in {"BUY", "HOLD"}
        )
        self.buy_button.setEnabled(bool(can_buy))

        has_position = False
        if selected_ticker and selected_ticker in self.latest_prices:
            latest_price = self.latest_prices[selected_ticker]
            has_position = self._has_position(selected_ticker, latest_price)
        self.sell_button.setEnabled(has_position)
        self.portfolio_planner.apply_button.setEnabled(self.current_portfolio_plan is not None)

    def _store_analysis_bundle(self, bundle: AnalysisBundle) -> None:
        self.latest_decision = bundle.decision
        self.latest_evaluation = bundle.evaluation
        self.latest_backtest = bundle.backtest
        self.latest_asset_ticker = bundle.asset.ticker
        self.latest_asset_name = bundle.asset.name
        self.latest_prices[bundle.asset.ticker] = bundle.latest_price

    def _apply_data_source_details(self, ticker: str, fallback_price: float | None = None) -> None:
        history_resolution = self.provider.get_last_resolution(ticker, "history")
        history_provider = history_resolution.provider_key.upper() if history_resolution else "—"
        history_time = format_timestamp(history_resolution.as_of if history_resolution else None)

        try:
            quote = self.provider.get_quote(QuoteRequest(ticker=ticker))
            self.latest_prices[ticker] = quote.price
            quote_provider = quote.provider_key.upper()
            quote_time = format_timestamp(quote.as_of)
            quote_price = f"{quote.price:,.2f} {quote.currency or ''}".strip()
            source_text = (
                f"история: {history_provider}, обновление {history_time}; "
                f"текущая цена: {quote_price} через {quote_provider}, обновление {quote_time}"
            )
        except DataProviderError:
            price_text = f"{fallback_price:,.2f}" if fallback_price is not None else "—"
            source_text = (
                f"история: {history_provider}, обновление {history_time}; "
                f"текущая цена уточняется, используем последнюю доступную цену {price_text}"
            )

        self.result_card.set_source_details(source_text)

    def _open_asset_from_overview(self, ticker: str) -> None:
        if self.asset_browser.select_asset_by_ticker(ticker):
            self.check_asset()

    def _scan_current_category(
        self,
        mode_settings: ModeSettings,
        show_in_overview: bool,
    ) -> tuple[object | None, list[MarketScanRow]]:
        category = self.asset_browser.current_category()
        assets = self.asset_browser.current_assets()
        if category is None or not assets:
            if show_in_overview:
                self.market_overview.set_error("Во вкладке пока нет активов для проверки.")
                self.workspace_tabs.setCurrentWidget(self.market_overview)
            return None, []

        if show_in_overview:
            self.market_overview.set_loading(category.label, len(assets))
            self.workspace_tabs.setCurrentWidget(self.market_overview)

        self._set_busy_state(
            True,
            f"Проверяем список «{category.label}». Это может занять немного времени.",
        )
        try:
            rows = self.scan_agent.scan_assets(
                assets=assets,
                mode_settings=mode_settings,
                start_capital=self.settings.default_balance,
            )
        finally:
            self._set_busy_state(False)

        for row in rows:
            if row.latest_price is not None:
                self.latest_prices[row.ticker] = row.latest_price

        self.latest_scan_rows = rows
        self.latest_scan_scope = category.label
        self.latest_scan_mode_label = mode_settings.label

        if show_in_overview:
            self.market_overview.set_results(rows, f"{category.label} | режим: {mode_settings.label}")

        return category, rows

    def check_asset(self) -> None:
        asset = self.selected_asset or self.asset_browser.current_asset()
        if asset is None:
            QMessageBox.warning(self, "Нет актива", "Сначала выберите актив из списка.")
            return

        mode_settings = get_mode_settings(self.mode_combo.currentText())
        self.result_card.set_loading(asset.name)
        self.workspace_tabs.setCurrentWidget(self.decision_tab)
        self._set_busy_state(True, f"Проверяем {asset.name} ({asset.ticker}) и собираем простое решение...")

        try:
            bundle = self.scan_agent.analyze_asset(
                asset=asset,
                mode_settings=mode_settings,
                start_capital=self.settings.default_balance,
                has_position_resolver=self._has_position,
            )
        except (DataProviderError, ValueError) as error:
            message = self._friendly_error_message(asset, error)
            self.result_card.set_error(asset.name, message)
            self.status_label.setText(message)
            QMessageBox.warning(self, "Пока не удалось проверить актив", message)
            return
        except Exception as error:  # pragma: no cover
            message = self._friendly_error_message(asset, error)
            self.result_card.set_error(asset.name, message)
            self.status_label.setText(message)
            QMessageBox.warning(self, "Пока не удалось проверить актив", message)
            return
        finally:
            self._set_busy_state(False)

        self._store_analysis_bundle(bundle)
        self.result_card.update_content(bundle.decision)
        self._apply_data_source_details(bundle.asset.ticker, fallback_price=bundle.latest_price)
        self.advanced_details.update_analysis(
            f"{bundle.asset.name} ({bundle.asset.ticker})",
            bundle.evaluation,
            bundle.backtest,
        )
        self.refresh_portfolio()
        self._update_action_buttons()

        history_resolution = self.provider.get_last_resolution(bundle.asset.ticker, "history")
        provider_name = history_resolution.provider_key.upper() if history_resolution else "—"
        self.status_label.setText(
            f"{bundle.asset.name} ({bundle.asset.ticker}) проверен. Режим: {mode_settings.label}. "
            f"История загружена через {provider_name}. Реальные сделки по-прежнему отключены."
        )

    def scan_asset_list(self) -> None:
        mode_settings = get_mode_settings(self.mode_combo.currentText())
        category, rows = self._scan_current_category(mode_settings, show_in_overview=True)
        if category is None:
            return

        buy_count = sum(1 for row in rows if row.decision_code == "BUY")
        self.status_label.setText(
            f"Список «{category.label}» проверен. Сигнал «Можно купить» найден у {buy_count} активов."
        )
        self.refresh_portfolio()
        self._update_action_buttons()

    def calculate_portfolio_plan(self) -> None:
        mode_settings = get_mode_settings(self.mode_combo.currentText())
        category = self.asset_browser.current_category()
        if category is None:
            QMessageBox.information(self, "Нет списка", "Сначала откройте вкладку с активами для расчета портфеля.")
            return

        rows = self.latest_scan_rows
        if (
            not rows
            or self.latest_scan_scope != category.label
            or self.latest_scan_mode_label != mode_settings.label
        ):
            category, rows = self._scan_current_category(mode_settings, show_in_overview=False)
            if category is None:
                QMessageBox.information(self, "Нет данных", "Во вкладке пока нет активов для расчета портфеля.")
                return

        plan = self.portfolio_calculator.calculate_plan(
            rows=rows,
            mode_settings=mode_settings,
            capital=self.portfolio_planner.capital(),
            source_scope=f"{category.label} | режим: {mode_settings.label}",
            current_amounts=self._current_position_amounts(),
            max_positions=self.portfolio_planner.max_positions(),
        )
        self.current_portfolio_plan = plan
        self.portfolio_planner.set_plan(plan)
        self.portfolio_planner.set_execution_text(
            "План пересчитан. Можно сначала просмотреть изменения, а затем применить их в demo."
        )
        self.database.save_portfolio_plan(plan)
        self.workspace_tabs.setCurrentWidget(self.portfolio_planner)
        self.status_label.setText(
            f"Портфельный план готов. Источник идей: {category.label}. В резерве оставлено {format_money(plan.reserve_cash)}."
        )
        self._update_action_buttons()

    def apply_portfolio_plan_demo(self) -> None:
        if self.current_portfolio_plan is None:
            QMessageBox.information(self, "Нет плана", "Сначала рассчитайте или загрузите сохраненный портфельный план.")
            return

        for allocation in self.current_portfolio_plan.allocations:
            if allocation.ticker in self.latest_prices:
                continue
            try:
                quote = self.provider.get_quote(QuoteRequest(ticker=allocation.ticker))
                self.latest_prices[allocation.ticker] = quote.price
            except DataProviderError:
                pass

        snapshot = self.paper_broker.get_snapshot(self.latest_prices)
        report = self.portfolio_rebalancer.build_execution_report(
            plan=self.current_portfolio_plan if isinstance(self.current_portfolio_plan, PortfolioPlan) else PortfolioPlan(
                capital=self.current_portfolio_plan.capital,
                investable_capital=self.current_portfolio_plan.investable_capital,
                reserve_cash=self.current_portfolio_plan.reserve_cash,
                mode_label=self.current_portfolio_plan.mode_label,
                source_scope=self.current_portfolio_plan.source_scope,
                allocations=self.current_portfolio_plan.allocations,
                warnings=self.current_portfolio_plan.warnings,
                summary=self.current_portfolio_plan.summary,
            ),
            snapshot=snapshot,
            latest_prices=self.latest_prices,
        )

        if not report.actions:
            message = "План не потребовал сделок в demo." if not report.skipped else " | ".join(report.skipped[:3])
            self.portfolio_planner.set_execution_text(message)
            QMessageBox.information(self, "Действия не нужны", message)
            return

        executed_messages: list[str] = []
        for action in report.actions:
            price = self.latest_prices[action.ticker]
            if action.side == "SELL":
                self.paper_broker.sell(
                    ticker=action.ticker,
                    price=price,
                    quantity=action.units,
                    note=action.note,
                )
            else:
                self.paper_broker.buy_amount(
                    ticker=action.ticker,
                    price=price,
                    budget=action.amount,
                    note=action.note,
                )
            executed_messages.append(f"{action.side} {action.asset_name} на {format_money(action.amount)}")

        self.refresh_portfolio()
        self.workspace_tabs.setCurrentWidget(self.demo_tab)
        summary_text = (
            f"В demo выполнено {len(report.actions)} действий. "
            f"Покупки: {format_money(report.spent_amount)}. Продажи: {format_money(report.received_amount)}."
        )
        if report.skipped:
            summary_text = f"{summary_text} Пропущено: {' | '.join(report.skipped[:2])}"
        self.portfolio_planner.set_execution_text(summary_text)
        self.status_label.setText(summary_text)
        QMessageBox.information(
            self,
            "План применён в demo",
            "\n".join(executed_messages[:8]),
        )

    def buy_demo(self) -> None:
        if not self.latest_decision or not self.latest_evaluation or not self.latest_asset_ticker:
            QMessageBox.information(self, "Сначала анализ", "Сначала проверьте выбранный актив.")
            return

        if self.selected_asset and self.selected_asset.ticker != self.latest_asset_ticker:
            QMessageBox.information(
                self,
                "Нужно обновить решение",
                "Сейчас выбран другой актив. Сначала проверьте его, а потом выполняйте тестовую покупку.",
            )
            return

        ticker = self.latest_asset_ticker
        latest_price = float(self.latest_evaluation.notes["close"])
        if self.latest_decision.decision not in {"BUY", "HOLD"}:
            QMessageBox.information(
                self,
                "Сигнал пока слабый",
                "Сейчас приложение не видит уверенного повода для тестовой покупки. Лучше выбрать другой актив или дождаться более сильного сигнала.",
            )
            return

        try:
            quantity = self.paper_broker.buy(
                ticker=ticker,
                price=latest_price,
                cash_fraction=self.latest_decision.position_size_pct,
                note=self.latest_decision.decision_text,
            )
        except ValueError as error:
            QMessageBox.warning(self, "Покупка не выполнена", str(error))
            return

        self.latest_prices[ticker] = latest_price
        self.refresh_portfolio()
        self._update_action_buttons()
        self.workspace_tabs.setCurrentWidget(self.demo_tab)
        self.status_label.setText(
            f"В demo mode куплено {quantity:.4f} {self.latest_asset_name} ({ticker}). Реальная торговля не выполнялась."
        )
        QMessageBox.information(
            self,
            "Тестовая покупка выполнена",
            f"Куплено виртуально: {quantity:.4f} {self.latest_asset_name} ({ticker}) по {latest_price:.2f}.",
        )

    def sell_demo(self) -> None:
        asset = self.selected_asset or self.asset_browser.current_asset()
        if asset is None:
            QMessageBox.warning(self, "Нет актива", "Сначала выберите актив из списка.")
            return

        latest_price = self.latest_prices.get(asset.ticker)
        if latest_price is None:
            QMessageBox.information(
                self,
                "Нет цены",
                "Сначала проверьте этот актив, чтобы получить актуальную тестовую цену.",
            )
            return

        try:
            sold_quantity = self.paper_broker.sell(
                ticker=asset.ticker,
                price=latest_price,
                note="Ручная продажа в demo mode",
            )
        except ValueError as error:
            QMessageBox.warning(self, "Продажа не выполнена", str(error))
            return

        self.refresh_portfolio()
        self._update_action_buttons()
        self.workspace_tabs.setCurrentWidget(self.demo_tab)
        self.status_label.setText(
            f"В demo mode продано {sold_quantity:.4f} {asset.name} ({asset.ticker}). Реальная торговля не выполнялась."
        )
        QMessageBox.information(
            self,
            "Тестовая продажа выполнена",
            f"Продано виртуально: {sold_quantity:.4f} {asset.name} ({asset.ticker}) по {latest_price:.2f}.",
        )

    def refresh_portfolio(self) -> None:
        snapshot = self.paper_broker.get_snapshot(self.latest_prices)
        self.balance_label.setText(f"Свободные деньги: {format_money(snapshot.cash)}")
        self.invested_label.setText(f"В активах: {format_money(snapshot.invested)}")
        self.total_label.setText(f"Итого: {format_money(snapshot.total_value)}")
        self.pnl_label.setText(f"Результат: {format_money(snapshot.pnl)}")

        self.positions_table.setRowCount(len(snapshot.positions))
        for row, position in enumerate(snapshot.positions):
            values = [
                position.ticker,
                f"{position.quantity:.4f}",
                f"{position.average_price:.2f}",
                f"{position.market_price:.2f}",
                f"{position.market_value:.2f}",
                f"{position.pnl:.2f}",
            ]
            for column, value in enumerate(values):
                self.positions_table.setItem(row, column, QTableWidgetItem(value))

        trades = self.paper_broker.list_trades()
        self.trades_table.setRowCount(len(trades))
        for row, trade in enumerate(trades):
            values = [
                trade.created_at,
                trade.ticker,
                trade.side,
                f"{trade.quantity:.4f}",
                f"{trade.price:.2f}",
                f"{trade.total:.2f}",
                trade.note,
            ]
            for column, value in enumerate(values):
                self.trades_table.setItem(row, column, QTableWidgetItem(value))

        self._update_action_buttons()
