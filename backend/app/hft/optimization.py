"""
HFT Strategy Optimization Framework.
Genetic algorithms and parameter optimization for HFT strategies.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Callable, Any, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import random
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import multiprocessing as mp
from scipy import optimize
from sklearn.model_selection import TimeSeriesSplit
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)

from .backtesting import HFTBacktestEngine, HFTBacktestConfig, HFTTickData


@dataclass
class ParameterRange:
    """Parameter range for optimization."""
    name: str
    min_value: float
    max_value: float
    step_size: Optional[float] = None
    is_integer: bool = False

    def random_value(self) -> Union[int, float]:
        """Generate random value within range."""
        if self.is_integer:
            return random.randint(int(self.min_value), int(self.max_value))
        else:
            return random.uniform(self.min_value, self.max_value)

    def clip_value(self, value: Union[int, float]) -> Union[int, float]:
        """Clip value to valid range."""
        clipped = max(self.min_value, min(self.max_value, value))
        if self.is_integer:
            return int(clipped)
        return clipped


@dataclass
class OptimizationConfig:
    """Configuration for strategy optimization."""
    # Genetic Algorithm parameters
    population_size: int = 50
    generations: int = 100
    mutation_rate: float = 0.1
    crossover_rate: float = 0.8
    elite_size: int = 5

    # Optimization objectives
    primary_objective: str = 'sharpe_ratio'  # 'total_return', 'profit_factor', etc.
    secondary_objective: Optional[str] = 'max_drawdown'
    objective_weights: Dict[str, float] = field(default_factory=lambda: {'sharpe_ratio': 0.7, 'max_drawdown': 0.3})

    # Validation
    train_ratio: float = 0.7
    validation_ratio: float = 0.15
    test_ratio: float = 0.15
    walk_forward_steps: int = 5

    # Performance
    parallel_processing: bool = True
    num_workers: int = mp.cpu_count()

    # Overfitting detection
    max_correlation_threshold: float = 0.95
    min_trades_threshold: int = 100
    stability_threshold: float = 0.8


@dataclass
class Individual:
    """Individual in genetic algorithm population."""
    parameters: Dict[str, Union[int, float]]
    fitness: float = 0.0
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    validation_performance: Dict[str, Any] = field(default_factory=dict)

    def mutate(self, parameter_ranges: Dict[str, ParameterRange], mutation_rate: float):
        """Mutate individual parameters."""
        for param_name, param_range in parameter_ranges.items():
            if random.random() < mutation_rate:
                # Add random noise
                if param_range.is_integer:
                    noise = random.randint(-2, 2)
                    self.parameters[param_name] = param_range.clip_value(
                        self.parameters[param_name] + noise
                    )
                else:
                    noise = random.uniform(-0.1, 0.1) * (param_range.max_value - param_range.min_value)
                    self.parameters[param_name] = param_range.clip_value(
                        self.parameters[param_name] + noise
                    )


class GeneticOptimizer:
    """Genetic algorithm optimizer for HFT strategies."""

    def __init__(self, config: OptimizationConfig = None):
        self.config = config or OptimizationConfig()
        self.population: List[Individual] = []
        self.best_individual: Optional[Individual] = None
        self.generation_history: List[Dict[str, Any]] = []

        # Performance tracking
        self.optimization_start_time = 0.0
        self.total_backtests = 0

    def create_initial_population(self, parameter_ranges: Dict[str, ParameterRange]) -> List[Individual]:
        """Create initial population with random parameters."""
        population = []

        for _ in range(self.config.population_size):
            parameters = {}
            for param_name, param_range in parameter_ranges.items():
                parameters[param_name] = param_range.random_value()

            individual = Individual(parameters=parameters)
            population.append(individual)

        logger.info(f"Created initial population of {len(population)} individuals")
        return population

    def evaluate_individual(self, individual: Individual, tick_data: List[HFTTickData],
                          strategy_func: Callable, backtest_config: HFTBacktestConfig) -> Individual:
        """Evaluate individual fitness using backtesting."""
        try:
            # Create strategy function with individual's parameters
            def parameterized_strategy(market_state, positions):
                return strategy_func(market_state, positions, individual.parameters)

            # Run backtest
            engine = HFTBacktestEngine(backtest_config)
            performance = asyncio.run(engine.run_backtest_async(tick_data, parameterized_strategy))

            if 'error' in performance:
                individual.fitness = -1000.0  # Penalty for failed backtests
                return individual

            # Calculate fitness based on objectives
            fitness = self.calculate_fitness(performance)
            individual.fitness = fitness
            individual.performance_metrics = performance

            self.total_backtests += 1

            return individual

        except Exception as e:
            logger.error(f"Error evaluating individual: {e}")
            individual.fitness = -1000.0
            return individual

    def calculate_fitness(self, performance: Dict[str, Any]) -> float:
        """Calculate fitness score from performance metrics."""
        fitness = 0.0

        for objective, weight in self.config.objective_weights.items():
            if objective in performance:
                value = performance[objective]

                # Normalize and weight the objective
                if objective == 'sharpe_ratio':
                    # Higher is better
                    normalized_value = min(value / 3.0, 1.0)  # Cap at 3.0 Sharpe
                elif objective == 'max_drawdown':
                    # Lower is better (negative weight)
                    normalized_value = max(1.0 - value, 0.0)
                elif objective == 'total_return':
                    # Higher is better
                    normalized_value = min(value, 1.0)  # Cap at 100% return
                elif objective == 'profit_factor':
                    # Higher is better
                    normalized_value = min(value / 5.0, 1.0)  # Cap at 5.0
                else:
                    normalized_value = value

                fitness += weight * normalized_value

        return fitness

    def selection(self, population: List[Individual]) -> List[Individual]:
        """Tournament selection for breeding."""
        selected = []
        tournament_size = 3

        for _ in range(len(population)):
            tournament = random.sample(population, tournament_size)
            winner = max(tournament, key=lambda x: x.fitness)
            selected.append(winner)

        return selected

    def crossover(self, parent1: Individual, parent2: Individual,
                 parameter_ranges: Dict[str, ParameterRange]) -> Tuple[Individual, Individual]:
        """Single-point crossover between two parents."""
        if random.random() > self.config.crossover_rate:
            return parent1, parent2

        # Create children
        child1_params = {}
        child2_params = {}

        param_names = list(parameter_ranges.keys())
        crossover_point = random.randint(1, len(param_names) - 1)

        for i, param_name in enumerate(param_names):
            if i < crossover_point:
                child1_params[param_name] = parent1.parameters[param_name]
                child2_params[param_name] = parent2.parameters[param_name]
            else:
                child1_params[param_name] = parent2.parameters[param_name]
                child2_params[param_name] = parent1.parameters[param_name]

        child1 = Individual(parameters=child1_params)
        child2 = Individual(parameters=child2_params)

        return child1, child2

    async def optimize_strategy(self, tick_data: List[HFTTickData], strategy_func: Callable,
                              parameter_ranges: Dict[str, ParameterRange],
                              backtest_config: HFTBacktestConfig = None) -> Dict[str, Any]:
        """Run genetic algorithm optimization."""
        self.optimization_start_time = time.time()
        self.total_backtests = 0

        if backtest_config is None:
            backtest_config = HFTBacktestConfig()

        logger.info(f"Starting genetic algorithm optimization with {self.config.generations} generations")

        # Split data for training and validation
        split_point = int(len(tick_data) * self.config.train_ratio)
        train_data = tick_data[:split_point]
        validation_data = tick_data[split_point:]

        # Create initial population
        self.population = self.create_initial_population(parameter_ranges)

        # Evolution loop
        for generation in range(self.config.generations):
            generation_start = time.time()

            # Evaluate population
            if self.config.parallel_processing:
                # Parallel evaluation
                with ThreadPoolExecutor(max_workers=self.config.num_workers) as executor:
                    futures = []
                    for individual in self.population:
                        future = executor.submit(
                            self.evaluate_individual, individual, train_data, strategy_func, backtest_config
                        )
                        futures.append(future)

                    # Collect results
                    evaluated_population = []
                    for future in futures:
                        evaluated_population.append(future.result())

                    self.population = evaluated_population
            else:
                # Sequential evaluation
                for i, individual in enumerate(self.population):
                    self.population[i] = self.evaluate_individual(
                        individual, train_data, strategy_func, backtest_config
                    )

            # Sort by fitness
            self.population.sort(key=lambda x: x.fitness, reverse=True)

            # Update best individual
            if self.best_individual is None or self.population[0].fitness > self.best_individual.fitness:
                self.best_individual = self.population[0]

            # Log generation statistics
            avg_fitness = np.mean([ind.fitness for ind in self.population])
            generation_time = time.time() - generation_start

            logger.info(f"Generation {generation + 1}/{self.config.generations}: "
                       f"Best fitness: {self.population[0].fitness:.4f}, "
                       f"Avg fitness: {avg_fitness:.4f}, "
                       f"Time: {generation_time:.2f}s")

            # Store generation history
            self.generation_history.append({
                'generation': generation + 1,
                'best_fitness': self.population[0].fitness,
                'avg_fitness': avg_fitness,
                'best_parameters': self.population[0].parameters.copy(),
                'time': generation_time
            })

            # Early stopping if no improvement
            if generation > 20 and len(self.generation_history) > 10:
                recent_best = [g['best_fitness'] for g in self.generation_history[-10:]]
                if max(recent_best) - min(recent_best) < 0.001:
                    logger.info(f"Early stopping at generation {generation + 1} due to convergence")
                    break

            # Create next generation
            if generation < self.config.generations - 1:
                self.population = self.create_next_generation(parameter_ranges)

        # Validate best individual on out-of-sample data
        if validation_data:
            logger.info("Validating best individual on out-of-sample data")
            self.best_individual = self.evaluate_individual(
                self.best_individual, validation_data, strategy_func, backtest_config
            )
            self.best_individual.validation_performance = self.best_individual.performance_metrics.copy()

        total_time = time.time() - self.optimization_start_time

        logger.info(f"Optimization completed in {total_time:.2f}s. "
                   f"Total backtests: {self.total_backtests}")

        return {
            'best_parameters': self.best_individual.parameters,
            'best_fitness': self.best_individual.fitness,
            'training_performance': self.best_individual.performance_metrics,
            'validation_performance': self.best_individual.validation_performance,
            'generation_history': self.generation_history,
            'total_time': total_time,
            'total_backtests': self.total_backtests
        }

    def create_next_generation(self, parameter_ranges: Dict[str, ParameterRange]) -> List[Individual]:
        """Create next generation using selection, crossover, and mutation."""
        next_generation = []

        # Elitism - keep best individuals
        elite_count = min(self.config.elite_size, len(self.population))
        next_generation.extend(self.population[:elite_count])

        # Generate rest of population
        while len(next_generation) < self.config.population_size:
            # Selection
            selected = self.selection(self.population)

            # Crossover
            for i in range(0, len(selected) - 1, 2):
                if len(next_generation) >= self.config.population_size:
                    break

                parent1 = selected[i]
                parent2 = selected[i + 1]

                child1, child2 = self.crossover(parent1, parent2, parameter_ranges)

                # Mutation
                child1.mutate(parameter_ranges, self.config.mutation_rate)
                child2.mutate(parameter_ranges, self.config.mutation_rate)

                next_generation.extend([child1, child2])

        # Trim to exact population size
        return next_generation[:self.config.population_size]


class WalkForwardOptimizer:
    """Walk-forward analysis for strategy validation."""

    def __init__(self, config: OptimizationConfig = None):
        self.config = config or OptimizationConfig()
        self.results: List[Dict[str, Any]] = []

    async def run_walk_forward_analysis(self, tick_data: List[HFTTickData],
                                      strategy_func: Callable,
                                      parameter_ranges: Dict[str, ParameterRange],
                                      backtest_config: HFTBacktestConfig = None) -> Dict[str, Any]:
        """Run walk-forward analysis."""
        logger.info(f"Starting walk-forward analysis with {self.config.walk_forward_steps} steps")

        if backtest_config is None:
            backtest_config = HFTBacktestConfig()

        # Calculate step size
        total_samples = len(tick_data)
        step_size = total_samples // self.config.walk_forward_steps

        results = []

        for step in range(self.config.walk_forward_steps):
            logger.info(f"Walk-forward step {step + 1}/{self.config.walk_forward_steps}")

            # Define training and testing windows
            train_start = step * step_size
            train_end = train_start + int(step_size * 0.8)  # 80% for training
            test_start = train_end
            test_end = min(test_start + int(step_size * 0.2), total_samples)  # 20% for testing

            if test_end <= test_start:
                break

            train_data = tick_data[train_start:train_end]
            test_data = tick_data[test_start:test_end]

            # Optimize on training data
            optimizer = GeneticOptimizer(self.config)
            optimization_result = await optimizer.optimize_strategy(
                train_data, strategy_func, parameter_ranges, backtest_config
            )

            # Test on out-of-sample data
            best_params = optimization_result['best_parameters']

            def parameterized_strategy(market_state, positions):
                return strategy_func(market_state, positions, best_params)

            test_engine = HFTBacktestEngine(backtest_config)
            test_performance = await test_engine.run_backtest_async(test_data, parameterized_strategy)

            step_result = {
                'step': step + 1,
                'train_period': (train_start, train_end),
                'test_period': (test_start, test_end),
                'best_parameters': best_params,
                'training_performance': optimization_result['training_performance'],
                'test_performance': test_performance,
                'optimization_time': optimization_result['total_time']
            }

            results.append(step_result)

            logger.info(f"Step {step + 1} completed. "
                       f"Test Sharpe: {test_performance.get('sharpe_ratio', 0):.3f}")

        # Aggregate results
        test_sharpes = [r['test_performance'].get('sharpe_ratio', 0) for r in results]
        test_returns = [r['test_performance'].get('total_return', 0) for r in results]

        aggregate_results = {
            'steps': results,
            'avg_test_sharpe': np.mean(test_sharpes),
            'std_test_sharpe': np.std(test_sharpes),
            'avg_test_return': np.mean(test_returns),
            'std_test_return': np.std(test_returns),
            'stability_score': 1.0 - (np.std(test_sharpes) / max(np.mean(test_sharpes), 0.1))
        }

        logger.info(f"Walk-forward analysis completed. "
                   f"Avg test Sharpe: {aggregate_results['avg_test_sharpe']:.3f} ± "
                   f"{aggregate_results['std_test_sharpe']:.3f}")

        return aggregate_results


# Global instances
genetic_optimizer = GeneticOptimizer()
walk_forward_optimizer = WalkForwardOptimizer()