"""
Optimization engine for railway traffic management using OR-Tools.
Implements constraint programming and linear programming for train scheduling.
"""

from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timedelta
import time
from ortools.sat.python import cp_model
from ortools.linear_solver import pywraplp
import numpy as np

from ..models.railway_models import (
    Train, TrackSection, Station, Signal, OptimizationResult,
    TrainType, TrainPriority, TrainStatus
)
from .constraints import ConstraintManager, ConstraintViolation


class RailwayOptimizer:
    """Main optimization engine for railway traffic management."""
    
    def __init__(self, time_horizon_hours: float = 4.0, time_step_minutes: int = 5):
        self.time_horizon_hours = time_horizon_hours
        self.time_step_minutes = time_step_minutes
        self.time_steps = int(time_horizon_hours * 60 / time_step_minutes)
        self.constraint_manager = ConstraintManager()
        
    def optimize_train_movements(self, trains: List[Train], tracks: List[TrackSection], 
                               stations: List[Station], signals: List[Signal]) -> OptimizationResult:
        """
        Optimize train movements using constraint programming.
        
        Returns:
            OptimizationResult with recommendations and performance metrics
        """
        start_time = time.time()
        
        # Create CP model
        model = cp_model.CpModel()
        
        # Create variables
        variables = self._create_variables(model, trains, tracks, stations)
        
        # Add constraints
        self._add_constraints(model, variables, trains, tracks, stations, signals)
        
        # Set objective
        self._set_objective(model, variables, trains)
        
        # Solve
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 30.0  # 30 second timeout
        status = solver.Solve(model)
        
        execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        # Extract solution
        if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            return self._extract_solution(solver, variables, trains, tracks, 
                                        execution_time, "constraint_programming")
        else:
            # Fallback to heuristic approach
            return self._heuristic_optimization(trains, tracks, stations, signals, execution_time)
    
    def _create_variables(self, model: cp_model.CpModel, trains: List[Train], 
                         tracks: List[TrackSection], stations: List[Station]) -> Dict[str, Any]:
        """Create decision variables for the optimization model."""
        variables = {}
        
        # Train position variables: train_track_time[train_id][track_id][time_step] = 1 if train is on track at time
        variables['train_track_time'] = {}
        for train in trains:
            variables['train_track_time'][train.id] = {}
            for track in tracks:
                variables['train_track_time'][train.id][track.id] = {}
                for t in range(self.time_steps):
                    var_name = f"train_{train.id}_track_{track.id}_time_{t}"
                    variables['train_track_time'][train.id][track.id][t] = model.NewBoolVar(var_name)
        
        # Train station variables: train_station_time[train_id][station_id][time_step] = 1 if train is at station at time
        variables['train_station_time'] = {}
        for train in trains:
            variables['train_station_time'][train.id] = {}
            for station in stations:
                variables['train_station_time'][train.id][station.id] = {}
                for t in range(self.time_steps):
                    var_name = f"train_{train.id}_station_{station.id}_time_{t}"
                    variables['train_station_time'][train.id][station.id][t] = model.NewBoolVar(var_name)
        
        # Train departure time variables: departure_time[train_id] = time step when train departs
        variables['departure_time'] = {}
        for train in trains:
            variables['departure_time'][train.id] = model.NewIntVar(0, self.time_steps - 1, f"depart_{train.id}")
        
        # Train arrival time variables: arrival_time[train_id] = time step when train arrives
        variables['arrival_time'] = {}
        for train in trains:
            variables['arrival_time'][train.id] = model.NewIntVar(0, self.time_steps - 1, f"arrive_{train.id}")
        
        # Delay variables: delay[train_id] = delay in time steps
        variables['delay'] = {}
        for train in trains:
            max_delay = int(120 / self.time_step_minutes)  # Max 2 hours delay
            variables['delay'][train.id] = model.NewIntVar(0, max_delay, f"delay_{train.id}")
        
        return variables
    
    def _add_constraints(self, model: cp_model.CpModel, variables: Dict[str, Any], 
                        trains: List[Train], tracks: List[TrackSection], 
                        stations: List[Station], signals: List[Signal]):
        """Add constraints to the optimization model."""
        
        # Each train must be at exactly one location at each time step
        for train in trains:
            for t in range(self.time_steps):
                # Sum of all track and station variables must equal 1
                track_vars = [variables['train_track_time'][train.id][track.id][t] 
                            for track in tracks]
                station_vars = [variables['train_station_time'][train.id][station.id][t] 
                              for station in stations]
                model.Add(sum(track_vars + station_vars) == 1)
        
        # Track capacity constraints
        for track in tracks:
            for t in range(self.time_steps):
                # Sum of trains on this track at time t must not exceed capacity
                trains_on_track = [variables['train_track_time'][train.id][track.id][t] 
                                 for train in trains]
                model.Add(sum(trains_on_track) <= track.capacity)
        
        # Station capacity constraints
        for station in stations:
            for t in range(self.time_steps):
                # Sum of trains at this station at time t must not exceed capacity
                trains_at_station = [variables['train_station_time'][train.id][station.id][t] 
                                   for train in trains]
                model.Add(sum(trains_at_station) <= station.capacity)
        
        # Train precedence constraints (higher priority trains get preference)
        for i, train1 in enumerate(trains):
            for j, train2 in enumerate(trains):
                if i != j and train1.priority > train2.priority:
                    # If both trains are on the same track, train1 should be ahead
                    for track in tracks:
                        for t in range(self.time_steps - 1):
                            # If train2 is on track at time t, train1 should not be behind at t+1
                            model.Add(
                                variables['train_track_time'][train2.id][track.id][t] +
                                variables['train_track_time'][train1.id][track.id][t + 1] <= 1
                            )
        
        # Minimum headway constraints
        min_headway_steps = int(3 / self.time_step_minutes)  # 3 minutes minimum headway
        for track in tracks:
            for i, train1 in enumerate(trains):
                for j, train2 in enumerate(trains):
                    if i != j:
                        for t in range(self.time_steps - min_headway_steps):
                            # If train1 is on track at time t, train2 cannot be on same track until t + min_headway
                            for k in range(1, min_headway_steps + 1):
                                if t + k < self.time_steps:
                                    model.Add(
                                        variables['train_track_time'][train1.id][track.id][t] +
                                        variables['train_track_time'][train2.id][track.id][t + k] <= 1
                                    )
        
        # Train route constraints (trains must follow their designated routes)
        for train in trains:
            if train.route:
                # Ensure train follows the route sequence
                for i in range(len(train.route) - 1):
                    current_location = train.route[i]
                    next_location = train.route[i + 1]
                    
                    # Find corresponding track or station
                    current_track = next((t for t in tracks if t.id == current_location), None)
                    next_track = next((t for t in tracks if t.id == next_location), None)
                    
                    if current_track and next_track:
                        # Train must visit current location before next location
                        for t in range(self.time_steps - 1):
                            # If train is at current location at time t, it should be at next location at t+1 or later
                            current_var = variables['train_track_time'][train.id][current_track.id][t]
                            next_vars = [variables['train_track_time'][train.id][next_track.id][t + k] 
                                       for k in range(1, min(10, self.time_steps - t))]
                            
                            if next_vars:
                                model.Add(current_var <= sum(next_vars))
    
    def _set_objective(self, model: cp_model.CpModel, variables: Dict[str, Any], trains: List[Train]):
        """Set the optimization objective."""
        objective_terms = []
        
        # Minimize total delay
        for train in trains:
            objective_terms.append(variables['delay'][train.id] * train.priority)
        
        # Minimize conflicts (implicit through constraints)
        # Maximize throughput (implicit through minimizing delays)
        
        model.Minimize(sum(objective_terms))
    
    def _extract_solution(self, solver: cp_model.CpSolver, variables: Dict[str, Any], 
                         trains: List[Train], tracks: List[TrackSection], 
                         execution_time: float, algorithm: str) -> OptimizationResult:
        """Extract solution from the solver."""
        recommendations = []
        total_delay = 0
        conflicts_resolved = 0
        
        # Extract train schedules
        for train in trains:
            delay = solver.Value(variables['delay'][train.id])
            total_delay += delay * self.time_step_minutes
            
            if delay > 0:
                recommendations.append({
                    'type': 'delay',
                    'train_id': train.id,
                    'train_number': train.number,
                    'delay_minutes': delay * self.time_step_minutes,
                    'reason': 'Optimization required delay to resolve conflicts'
                })
        
        # Calculate throughput
        total_trains = len(trains)
        throughput = total_trains / self.time_horizon_hours
        
        return OptimizationResult(
            solution_id=f"opt_{int(time.time())}",
            objective_value=total_delay,
            conflicts_resolved=conflicts_resolved,
            total_delay_minutes=total_delay,
            throughput_trains_per_hour=throughput,
            recommendations=recommendations,
            execution_time_ms=execution_time,
            algorithm_used=algorithm
        )
    
    def _heuristic_optimization(self, trains: List[Train], tracks: List[TrackSection], 
                              stations: List[Station], signals: List[Signal], 
                              execution_time: float) -> OptimizationResult:
        """Fallback heuristic optimization when CP solver fails."""
        recommendations = []
        total_delay = 0
        
        # Simple heuristic: prioritize trains by priority and delay lower priority trains
        sorted_trains = sorted(trains, key=lambda t: (t.priority.value, t.scheduled_departure), reverse=True)
        
        for i, train in enumerate(sorted_trains):
            if i > 0:  # Not the highest priority train
                # Add some delay to lower priority trains
                delay = i * 5  # 5 minutes delay per priority level
                total_delay += delay
                
                recommendations.append({
                    'type': 'delay',
                    'train_id': train.id,
                    'train_number': train.number,
                    'delay_minutes': delay,
                    'reason': f'Lower priority train delayed to allow higher priority trains'
                })
        
        # Calculate throughput
        total_trains = len(trains)
        throughput = total_trains / self.time_horizon_hours
        
        return OptimizationResult(
            solution_id=f"heuristic_{int(time.time())}",
            objective_value=total_delay,
            conflicts_resolved=len(recommendations),
            total_delay_minutes=total_delay,
            throughput_trains_per_hour=throughput,
            recommendations=recommendations,
            execution_time_ms=execution_time,
            algorithm_used="heuristic"
        )
    
    def optimize_single_conflict(self, conflict_trains: List[Train], 
                               tracks: List[TrackSection], stations: List[Station]) -> Dict[str, Any]:
        """Optimize resolution for a specific conflict."""
        if len(conflict_trains) < 2:
            return {'resolution': 'no_conflict', 'recommendations': []}
        
        # Simple conflict resolution: delay lower priority train
        sorted_trains = sorted(conflict_trains, key=lambda t: t.priority, reverse=True)
        higher_priority = sorted_trains[0]
        lower_priority = sorted_trains[1]
        
        delay_minutes = 10  # Standard delay for conflict resolution
        
        return {
            'resolution': 'delay_lower_priority',
            'recommendations': [{
                'type': 'delay',
                'train_id': lower_priority.id,
                'train_number': lower_priority.number,
                'delay_minutes': delay_minutes,
                'reason': f'Delayed to resolve conflict with higher priority train {higher_priority.number}'
            }]
        }
