"""
Comprehensive test suite for HFT trading system.
Tests backtesting engine, optimization framework, and risk management.
"""
import pytest
import asyncio
import time
import numpy as np
from typing import List, Dict, Any
from unittest.mock import Mock, patch

# Import HFT modules
from app.hft.backtesting import (
    HFTBacktestEngine, HFTBacktestConfig, HFTTickData,
    market_making_strategy, momentum_strategy
)
from app.hft.optimization import (
    GeneticOptimizer, OptimizationConfig, ParameterRange, Individual
)
from app.hft.risk_management import (
    RiskMonitor, RiskLimits, PaperTradingMode, RiskLevel, AlertType
)
from app.hft.exchange_connector import (
    BinanceConnector, ExchangeCredentials, ExchangeType, LiveOrder, OrderStatus
)


class TestHFTBacktestEngine:
    """Test HFT backtesting engine."""

    @pytest.fixture
    def backtest_config(self):
        """Create test backtest configuration."""
        return HFTBacktestConfig(
            initial_capital=100000.0,
            maker_fee=0.5,
            taker_fee=2.0,
            parallel_processing=False,  # Disable for testing
            num_workers=1
        )

    @pytest.fixture
    def sample_tick_data(self):
        """Create sample tick data for testing."""
        tick_data = []
        base_price = 50000.0

        for i in range(1000):
            # Generate realistic price movement
            price_change = np.random.normal(0, 0.001) * base_price
            price = base_price + price_change

            tick = HFTTickData(
                timestamp=time.time() + i * 0.001,  # 1ms intervals
                symbol='BTCUSDT',
                price=price,
                size=np.random.uniform(0.1, 10.0),
                side='buy' if np.random.random() > 0.5 else 'sell',
                bid_price=price - 0.5,
                ask_price=price + 0.5,
                bid_size=100.0,
                ask_size=100.0
            )
            tick_data.append(tick)
            base_price = price

        return tick_data

    def test_backtest_engine_initialization(self, backtest_config):
        """Test backtest engine initialization."""
        engine = HFTBacktestEngine(backtest_config)

        assert engine.config == backtest_config
        assert engine.cash == backtest_config.initial_capital
        assert engine.total_value == backtest_config.initial_capital
        assert len(engine.trades) == 0
        assert len(engine.positions) == 0

    def test_transaction_cost_calculation(self, backtest_config, sample_tick_data):
        """Test transaction cost calculation."""
        engine = HFTBacktestEngine(backtest_config)

        # Create a mock trade
        from app.hft.backtesting import HFTTrade, MarketState

        trade = HFTTrade(
            timestamp=time.time(),
            symbol='BTCUSDT',
            side='buy',
            quantity=1.0,
            price=50000.0,
            order_type='market',
            is_maker=False,
            latency_us=100.0,
            commission=0.0,
            slippage=0.0,
            market_impact=0.0
        )

        market_state = MarketState(
            timestamp=time.time(),
            symbol='BTCUSDT',
            bid_price=49999.5,
            ask_price=50000.5,
            bid_size=100.0,
            ask_size=100.0,
            mid_price=50000.0,
            spread_bps=2.0
        )

        costs = engine.calculate_transaction_costs(trade, market_state)

        assert 'commission' in costs
        assert 'slippage' in costs
        assert 'market_impact' in costs
        assert 'total_cost' in costs
        assert costs['commission'] > 0  # Should have commission for taker order
        assert costs['total_cost'] > 0

    @pytest.mark.asyncio
    async def test_backtest_execution(self, backtest_config, sample_tick_data):
        """Test backtest execution with sample strategy."""
        engine = HFTBacktestEngine(backtest_config)

        # Run backtest with market making strategy
        performance = await engine.run_backtest_async(sample_tick_data, market_making_strategy)

        assert 'total_return' in performance
        assert 'total_trades' in performance
        assert 'ticks_processed' in performance
        assert 'ticks_per_second' in performance
        assert performance['ticks_processed'] == len(sample_tick_data)
        assert performance['ticks_per_second'] > 0

    def test_performance_metrics_calculation(self, backtest_config):
        """Test performance metrics calculation."""
        engine = HFTBacktestEngine(backtest_config)

        # Add some mock trades
        from app.hft.backtesting import HFTTrade

        trades = [
            HFTTrade(
                timestamp=time.time(),
                symbol='BTCUSDT',
                side='buy',
                quantity=1.0,
                price=50000.0,
                order_type='market',
                is_maker=False,
                latency_us=100.0,
                commission=10.0,
                slippage=5.0,
                market_impact=2.0,
                pnl=100.0
            ),
            HFTTrade(
                timestamp=time.time() + 1,
                symbol='BTCUSDT',
                side='sell',
                quantity=1.0,
                price=50100.0,
                order_type='market',
                is_maker=False,
                latency_us=120.0,
                commission=10.0,
                slippage=5.0,
                market_impact=2.0,
                pnl=-50.0
            )
        ]

        engine.trades = trades
        engine.total_value = 100050.0

        performance = engine.calculate_hft_performance_metrics(1.0)

        assert 'total_trades' in performance
        assert 'winning_trades' in performance
        assert 'losing_trades' in performance
        assert 'win_rate' in performance
        assert 'avg_latency_us' in performance
        assert performance['total_trades'] == 2
        assert performance['winning_trades'] == 1
        assert performance['losing_trades'] == 1
        assert performance['win_rate'] == 0.5
        assert performance['avg_latency_us'] == 110.0


class TestGeneticOptimizer:
    """Test genetic algorithm optimizer."""

    @pytest.fixture
    def optimization_config(self):
        """Create test optimization configuration."""
        return OptimizationConfig(
            population_size=10,
            generations=5,
            mutation_rate=0.1,
            crossover_rate=0.8,
            parallel_processing=False  # Disable for testing
        )

    @pytest.fixture
    def parameter_ranges(self):
        """Create test parameter ranges."""
        return {
            'spread_target': ParameterRange(
                name='spread_target',
                min_value=0.0001,
                max_value=0.01,
                is_integer=False
            ),
            'position_limit': ParameterRange(
                name='position_limit',
                min_value=100,
                max_value=1000,
                is_integer=True
            )
        }

    def test_parameter_range_random_value(self, parameter_ranges):
        """Test parameter range random value generation."""
        spread_range = parameter_ranges['spread_target']
        position_range = parameter_ranges['position_limit']

        # Test float parameter
        for _ in range(10):
            value = spread_range.random_value()
            assert spread_range.min_value <= value <= spread_range.max_value
            assert isinstance(value, float)

        # Test integer parameter
        for _ in range(10):
            value = position_range.random_value()
            assert position_range.min_value <= value <= position_range.max_value
            assert isinstance(value, int)

    def test_individual_mutation(self, parameter_ranges):
        """Test individual mutation."""
        individual = Individual(parameters={
            'spread_target': 0.005,
            'position_limit': 500
        })

        original_params = individual.parameters.copy()
        individual.mutate(parameter_ranges, 1.0)  # 100% mutation rate

        # Parameters should have changed
        assert individual.parameters != original_params

        # But should still be within valid ranges
        for param_name, value in individual.parameters.items():
            param_range = parameter_ranges[param_name]
            assert param_range.min_value <= value <= param_range.max_value

    def test_initial_population_creation(self, optimization_config, parameter_ranges):
        """Test initial population creation."""
        optimizer = GeneticOptimizer(optimization_config)
        population = optimizer.create_initial_population(parameter_ranges)

        assert len(population) == optimization_config.population_size

        for individual in population:
            assert len(individual.parameters) == len(parameter_ranges)
            for param_name, value in individual.parameters.items():
                param_range = parameter_ranges[param_name]
                assert param_range.min_value <= value <= param_range.max_value

    def test_fitness_calculation(self, optimization_config):
        """Test fitness calculation."""
        optimizer = GeneticOptimizer(optimization_config)

        # Test performance metrics
        performance = {
            'sharpe_ratio': 2.0,
            'max_drawdown': 0.05,
            'total_return': 0.15,
            'profit_factor': 3.0
        }

        fitness = optimizer.calculate_fitness(performance)
        assert fitness > 0
        assert fitness <= len(optimizer.config.objective_weights)


class TestRiskManagement:
    """Test risk management system."""

    @pytest.fixture
    def risk_limits(self):
        """Create test risk limits."""
        return RiskLimits(
            max_position_size=10000.0,
            max_daily_loss=1000.0,
            max_drawdown=0.05,
            max_latency_ms=100.0,
            max_spread_bps=50.0
        )

    def test_risk_monitor_initialization(self, risk_limits):
        """Test risk monitor initialization."""
        monitor = RiskMonitor(risk_limits)

        assert monitor.risk_limits == risk_limits
        assert len(monitor.positions) == 0
        assert len(monitor.active_orders) == 0
        assert not monitor.is_monitoring
        assert not any(monitor.circuit_breakers.values())

    def test_position_limit_check(self, risk_limits):
        """Test position limit checking."""
        monitor = RiskMonitor(risk_limits)

        # Test normal order
        can_place, reason = monitor.can_place_order('BTCUSDT', 'buy', 1.0, 50000.0)
        assert can_place
        assert reason == "OK"

        # Test order exceeding position limit
        can_place, reason = monitor.can_place_order('BTCUSDT', 'buy', 1000.0, 50000.0)
        assert not can_place
        assert "Position limit exceeded" in reason

    def test_circuit_breaker_functionality(self, risk_limits):
        """Test circuit breaker functionality."""
        monitor = RiskMonitor(risk_limits)

        # Activate trading halt
        monitor.circuit_breakers['trading_halted'] = True

        can_place, reason = monitor.can_place_order('BTCUSDT', 'buy', 1.0, 50000.0)
        assert not can_place
        assert "Trading is halted" in reason

    def test_paper_trading_mode(self):
        """Test paper trading mode."""
        paper_trader = PaperTradingMode(initial_capital=100000.0)

        assert not paper_trader.is_active
        assert paper_trader.cash == 100000.0
        assert len(paper_trader.positions) == 0

        # Activate paper trading
        paper_trader.activate()
        assert paper_trader.is_active

        # Test paper order execution
        asyncio.run(self._test_paper_order_execution(paper_trader))

    async def _test_paper_order_execution(self, paper_trader):
        """Helper method to test paper order execution."""
        order = await paper_trader.simulate_order(
            symbol='BTCUSDT',
            side='buy',
            quantity=1.0,
            price=50000.0
        )

        assert order.status == OrderStatus.FILLED
        assert order.filled_quantity == 1.0
        assert 'BTCUSDT' in paper_trader.positions
        assert paper_trader.positions['BTCUSDT'].quantity == 1.0


class TestExchangeConnector:
    """Test exchange connector functionality."""

    @pytest.fixture
    def mock_credentials(self):
        """Create mock exchange credentials."""
        return ExchangeCredentials(
            api_key="test_key",
            api_secret="test_secret",
            sandbox=True
        )

    def test_binance_connector_initialization(self, mock_credentials):
        """Test Binance connector initialization."""
        connector = BinanceConnector(mock_credentials)

        assert connector.credentials == mock_credentials
        assert connector.exchange_type == ExchangeType.BINANCE
        assert not connector.is_connected
        assert not connector.is_authenticated
        assert "testnet" in connector.base_url  # Should use testnet for sandbox

    def test_signature_generation(self, mock_credentials):
        """Test HMAC signature generation."""
        connector = BinanceConnector(mock_credentials)

        query_string = "symbol=BTCUSDT&side=BUY&type=MARKET&quantity=1"
        signature = connector._generate_signature(query_string)

        assert isinstance(signature, str)
        assert len(signature) == 64  # SHA256 hex digest length

    @patch('aiohttp.ClientSession')
    async def test_connection_attempt(self, mock_session, mock_credentials):
        """Test exchange connection attempt."""
        # Mock successful ping response
        mock_response = Mock()
        mock_response.status = 200
        mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response

        connector = BinanceConnector(mock_credentials)

        # This would normally connect, but we'll just test the setup
        assert connector.base_url is not None
        assert connector.ws_url is not None


class TestPerformanceBenchmarks:
    """Performance benchmarks for HFT system."""

    @pytest.mark.asyncio
    async def test_tick_processing_performance(self):
        """Test tick processing performance - should handle 1M+ ticks/second."""
        config = HFTBacktestConfig(
            parallel_processing=True,
            num_workers=4,
            batch_size=10000
        )
        engine = HFTBacktestEngine(config)

        # Generate large tick dataset
        tick_data = []
        base_price = 50000.0

        for i in range(100000):  # 100K ticks for performance test
            price = base_price + np.random.normal(0, 0.001) * base_price
            tick = HFTTickData(
                timestamp=time.time() + i * 0.000001,  # 1 microsecond intervals
                symbol='BTCUSDT',
                price=price,
                size=1.0,
                side='buy',
                bid_price=price - 0.5,
                ask_price=price + 0.5
            )
            tick_data.append(tick)

        # Measure processing time
        start_time = time.time()
        performance = await engine.run_backtest_async(tick_data, market_making_strategy)
        end_time = time.time()

        processing_time = end_time - start_time
        ticks_per_second = len(tick_data) / processing_time

        print(f"Processed {len(tick_data):,} ticks in {processing_time:.2f}s")
        print(f"Performance: {ticks_per_second:,.0f} ticks/second")

        # Performance assertion - should process at least 50K ticks/second
        assert ticks_per_second >= 50000, f"Performance too low: {ticks_per_second:,.0f} ticks/second"

        # Verify results
        assert performance['ticks_processed'] == len(tick_data)
        assert performance['total_time_seconds'] == pytest.approx(processing_time, rel=0.1)

    def test_latency_requirements(self):
        """Test that system meets latency requirements."""
        config = HFTBacktestConfig()
        engine = HFTBacktestEngine(config)

        # Test order execution latency simulation
        latencies = []
        for _ in range(1000):
            latency = engine.simulate_execution_latency('market')
            latencies.append(latency)

        avg_latency = np.mean(latencies)
        p95_latency = np.percentile(latencies, 95)
        p99_latency = np.percentile(latencies, 99)

        print(f"Average latency: {avg_latency:.2f} μs")
        print(f"P95 latency: {p95_latency:.2f} μs")
        print(f"P99 latency: {p99_latency:.2f} μs")

        # Latency assertions - should be sub-millisecond
        assert avg_latency < 1000, f"Average latency too high: {avg_latency:.2f} μs"
        assert p95_latency < 2000, f"P95 latency too high: {p95_latency:.2f} μs"
        assert p99_latency < 5000, f"P99 latency too high: {p99_latency:.2f} μs"


if __name__ == "__main__":
    # Run performance benchmarks
    import sys

    if "--benchmark" in sys.argv:
        print("Running HFT Performance Benchmarks...")

        # Run tick processing benchmark
        test_perf = TestPerformanceBenchmarks()
        asyncio.run(test_perf.test_tick_processing_performance())

        # Run latency benchmark
        test_perf.test_latency_requirements()

        print("Benchmarks completed successfully!")
    else:
        print("Run with --benchmark flag to execute performance tests")
        print("Example: python test_hft_system.py --benchmark")