"""
What-if simulation and scenario analysis engine for railway traffic management.
Allows controllers to evaluate alternative strategies and operational changes.
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import copy
import asyncio
import logging
from dataclasses import dataclass
import numpy as np

from ..models.railway_models import (
    Train, TrackSection, Station, Signal, SimulationScenario, OptimizationResult,
    TrainType, TrainPriority, TrainStatus
)
from ..optimization.optimizer import RailwayOptimizer
from ..optimization.constraints import ConstraintManager


@dataclass
class SimulationResult:
    """Result of a simulation scenario."""
    scenario_id: str
    execution_time: float
    total_trains: int
    on_time_trains: int
    delayed_trains: int
    cancelled_trains: int
    average_delay_minutes: float
    total_delay_minutes: float
    throughput_trains_per_hour: float
    conflicts_detected: int
    conflicts_resolved: int
    resource_utilization: Dict[str, float]
    performance_metrics: Dict[str, Any]
    recommendations: List[Dict[str, Any]]


class ScenarioEngine:
    """Engine for running what-if simulations and scenario analysis."""
    
    def __init__(self):
        self.optimizer = RailwayOptimizer()
        self.constraint_manager = ConstraintManager()
        self.logger = logging.getLogger(__name__)
        
        # Scenario templates for common situations
        self.scenario_templates = {
            'delay_cascade': self._create_delay_cascade_template,
            'track_closure': self._create_track_closure_template,
            'weather_impact': self._create_weather_impact_template,
            'maintenance_block': self._create_maintenance_block_template,
            'priority_override': self._create_priority_override_template
        }
    
    async def run_scenario(self, scenario: SimulationScenario, 
                          base_trains: List[Train], base_tracks: List[TrackSection],
                          base_stations: List[Station], base_signals: List[Signal]) -> SimulationResult:
        """Run a complete simulation scenario."""
        start_time = datetime.now()
        
        self.logger.info(f"Starting simulation for scenario: {scenario.name}")
        
        # Create modified copies of the base data
        modified_trains = self._apply_scenario_modifications(scenario, base_trains)
        modified_tracks = self._apply_track_modifications(scenario, base_tracks)
        modified_stations = copy.deepcopy(base_stations)
        modified_signals = copy.deepcopy(base_signals)
        
        # Run the simulation
        simulation_data = await self._run_simulation_timeline(
            scenario, modified_trains, modified_tracks, modified_stations, modified_signals
        )
        
        # Analyze results
        result = self._analyze_simulation_results(scenario, simulation_data, start_time)
        
        self.logger.info(f"Simulation completed in {result.execution_time:.2f} seconds")
        return result
    
    def _apply_scenario_modifications(self, scenario: SimulationScenario, 
                                    base_trains: List[Train]) -> List[Train]:
        """Apply scenario modifications to train data."""
        modified_trains = copy.deepcopy(base_trains)
        
        # Apply delays
        for train_id, delay_minutes in scenario.train_delays.items():
            train = next((t for t in modified_trains if t.id == train_id), None)
            if train:
                train.delay_minutes += delay_minutes
                train.delay_reason = f"Scenario delay: {delay_minutes} minutes"
        
        # Apply priority changes
        for train_id, new_priority in scenario.priority_changes.items():
            train = next((t for t in modified_trains if t.id == train_id), None)
            if train:
                train.priority = new_priority
        
        # Apply platform changes
        for train_id, new_platform in scenario.platform_changes.items():
            train = next((t for t in modified_trains if t.id == train_id), None)
            if train:
                # Update platform in stops
                for stop in train.stops:
                    if stop.get('station') == train.current_station:
                        stop['platform'] = new_platform
        
        return modified_trains
    
    def _apply_track_modifications(self, scenario: SimulationScenario, 
                                 base_tracks: List[TrackSection]) -> List[TrackSection]:
        """Apply track modifications for the scenario."""
        modified_tracks = copy.deepcopy(base_tracks)
        
        # Apply track closures
        for track_id in scenario.track_closures:
            track = next((t for t in modified_tracks if t.id == track_id), None)
            if track:
                track.status = "blocked"
                track.current_occupancy = 0  # Clear any trains
        
        return modified_tracks
    
    async def _run_simulation_timeline(self, scenario: SimulationScenario,
                                     trains: List[Train], tracks: List[TrackSection],
                                     stations: List[Station], signals: List[Signal]) -> Dict[str, Any]:
        """Run the simulation over the specified timeline."""
        simulation_data = {
            'timeline': [],
            'conflicts': [],
            'optimization_results': [],
            'resource_usage': []
        }
        
        time_step_minutes = scenario.time_step_minutes
        total_steps = int(scenario.simulation_duration_hours * 60 / time_step_minutes)
        
        current_time = datetime.now()
        
        for step in range(total_steps):
            step_time = current_time + timedelta(minutes=step * time_step_minutes)
            
            # Update train positions and status
            self._update_train_positions(trains, tracks, stations, step_time)
            
            # Check for conflicts
            violations = self.constraint_manager.check_all_constraints(trains, tracks, stations, signals)
            conflicts = self.constraint_manager.get_conflicts_from_violations(violations)
            
            # Run optimization if conflicts exist
            if conflicts:
                optimization_result = self.optimizer.optimize_train_movements(trains, tracks, stations, signals)
                simulation_data['optimization_results'].append({
                    'step': step,
                    'time': step_time,
                    'result': optimization_result
                })
                
                # Apply optimization recommendations
                self._apply_optimization_recommendations(trains, optimization_result)
            
            # Record step data
            step_data = {
                'step': step,
                'time': step_time,
                'trains': [self._serialize_train_state(train) for train in trains],
                'conflicts': [self._serialize_conflict(conflict) for conflict in conflicts],
                'resource_usage': self._calculate_resource_usage(trains, tracks, stations)
            }
            
            simulation_data['timeline'].append(step_data)
            simulation_data['conflicts'].extend(conflicts)
            simulation_data['resource_usage'].append(step_data['resource_usage'])
        
        return simulation_data
    
    def _update_train_positions(self, trains: List[Train], tracks: List[TrackSection],
                              stations: List[Station], current_time: datetime):
        """Update train positions based on their schedules and current status."""
        for train in trains:
            if train.status == TrainStatus.RUNNING:
                # Simple position update logic
                # In a real system, this would be more sophisticated
                
                # Check if train should arrive at next station
                if train.route and train.current_station:
                    try:
                        current_index = train.route.index(train.current_station)
                        if current_index < len(train.route) - 1:
                            next_station = train.route[current_index + 1]
                            
                            # Estimate arrival time (simplified)
                            estimated_arrival = train.actual_departure + timedelta(hours=1)
                            
                            if current_time >= estimated_arrival:
                                train.current_station = next_station
                                train.actual_arrival = current_time
                    except ValueError:
                        pass  # Station not in route
    
    def _apply_optimization_recommendations(self, trains: List[Train], 
                                          optimization_result: OptimizationResult):
        """Apply optimization recommendations to trains."""
        for recommendation in optimization_result.recommendations:
            if recommendation['type'] == 'delay':
                train_id = recommendation['train_id']
                delay_minutes = recommendation['delay_minutes']
                
                train = next((t for t in trains if t.id == train_id), None)
                if train:
                    train.delay_minutes += delay_minutes
                    train.delay_reason = recommendation.get('reason', 'Optimization delay')
    
    def _serialize_train_state(self, train: Train) -> Dict[str, Any]:
        """Serialize train state for simulation data."""
        return {
            'id': train.id,
            'number': train.number,
            'status': train.status.value,
            'current_station': train.current_station,
            'current_section': train.current_section,
            'delay_minutes': train.delay_minutes,
            'speed_kmh': train.speed_kmh
        }
    
    def _serialize_conflict(self, conflict) -> Dict[str, Any]:
        """Serialize conflict for simulation data."""
        return {
            'id': conflict.id,
            'type': conflict.conflict_type,
            'severity': conflict.severity,
            'trains_involved': conflict.trains_involved,
            'location': conflict.location,
            'description': conflict.description
        }
    
    def _calculate_resource_usage(self, trains: List[Train], tracks: List[TrackSection],
                                stations: List[Station]) -> Dict[str, float]:
        """Calculate resource utilization metrics."""
        # Track utilization
        total_track_capacity = sum(track.capacity for track in tracks)
        occupied_tracks = sum(1 for track in tracks if track.current_occupancy > 0)
        track_utilization = (occupied_tracks / len(tracks)) * 100 if tracks else 0
        
        # Station utilization
        total_station_capacity = sum(station.capacity for station in stations)
        occupied_stations = sum(1 for station in stations if station.current_occupancy > 0)
        station_utilization = (occupied_stations / len(stations)) * 100 if stations else 0
        
        # Train status distribution
        running_trains = sum(1 for train in trains if train.status == TrainStatus.RUNNING)
        delayed_trains = sum(1 for train in trains if train.delay_minutes > 0)
        
        return {
            'track_utilization': track_utilization,
            'station_utilization': station_utilization,
            'running_trains': running_trains,
            'delayed_trains': delayed_trains,
            'total_trains': len(trains)
        }
    
    def _analyze_simulation_results(self, scenario: SimulationScenario, 
                                  simulation_data: Dict[str, Any], 
                                  start_time: datetime) -> SimulationResult:
        """Analyze simulation results and generate performance metrics."""
        execution_time = (datetime.now() - start_time).total_seconds()
        
        # Calculate basic metrics
        total_trains = len(simulation_data['timeline'][0]['trains']) if simulation_data['timeline'] else 0
        delayed_trains = sum(1 for step in simulation_data['timeline'] 
                           for train in step['trains'] if train['delay_minutes'] > 0)
        on_time_trains = total_trains - delayed_trains
        
        # Calculate delay metrics
        total_delay = sum(train['delay_minutes'] for step in simulation_data['timeline'] 
                         for train in step['trains'])
        average_delay = total_delay / (total_trains * len(simulation_data['timeline'])) if total_trains > 0 else 0
        
        # Calculate throughput
        throughput = total_trains / scenario.simulation_duration_hours
        
        # Count conflicts
        conflicts_detected = len(simulation_data['conflicts'])
        conflicts_resolved = len(simulation_data['optimization_results'])
        
        # Calculate resource utilization averages
        resource_usage = simulation_data['resource_usage']
        avg_track_utilization = np.mean([r['track_utilization'] for r in resource_usage]) if resource_usage else 0
        avg_station_utilization = np.mean([r['station_utilization'] for r in resource_usage]) if resource_usage else 0
        
        # Generate recommendations
        recommendations = self._generate_scenario_recommendations(scenario, simulation_data)
        
        return SimulationResult(
            scenario_id=scenario.id,
            execution_time=execution_time,
            total_trains=total_trains,
            on_time_trains=on_time_trains,
            delayed_trains=delayed_trains,
            cancelled_trains=0,  # Not implemented in this version
            average_delay_minutes=average_delay,
            total_delay_minutes=total_delay,
            throughput_trains_per_hour=throughput,
            conflicts_detected=conflicts_detected,
            conflicts_resolved=conflicts_resolved,
            resource_utilization={
                'track_utilization': avg_track_utilization,
                'station_utilization': avg_station_utilization
            },
            performance_metrics={
                'punctuality_rate': (on_time_trains / total_trains) * 100 if total_trains > 0 else 0,
                'conflict_resolution_rate': (conflicts_resolved / conflicts_detected) * 100 if conflicts_detected > 0 else 100
            },
            recommendations=recommendations
        )
    
    def _generate_scenario_recommendations(self, scenario: SimulationScenario, 
                                         simulation_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate recommendations based on simulation results."""
        recommendations = []
        
        # Analyze delay patterns
        delay_analysis = self._analyze_delay_patterns(simulation_data)
        if delay_analysis['high_delay_trains']:
            recommendations.append({
                'type': 'delay_mitigation',
                'description': f"Consider priority adjustments for trains with high delays: {delay_analysis['high_delay_trains']}",
                'impact': 'medium',
                'implementation': 'Adjust train priorities or schedules'
            })
        
        # Analyze conflict patterns
        conflict_analysis = self._analyze_conflict_patterns(simulation_data)
        if conflict_analysis['frequent_conflict_locations']:
            recommendations.append({
                'type': 'infrastructure_improvement',
                'description': f"Consider infrastructure improvements at high-conflict locations: {conflict_analysis['frequent_conflict_locations']}",
                'impact': 'high',
                'implementation': 'Add passing loops or improve signaling'
            })
        
        # Analyze resource utilization
        resource_analysis = self._analyze_resource_utilization(simulation_data)
        if resource_analysis['underutilized_resources']:
            recommendations.append({
                'type': 'capacity_optimization',
                'description': f"Optimize capacity utilization for underutilized resources: {resource_analysis['underutilized_resources']}",
                'impact': 'low',
                'implementation': 'Adjust scheduling or increase traffic'
            })
        
        return recommendations
    
    def _analyze_delay_patterns(self, simulation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze delay patterns in the simulation."""
        train_delays = {}
        
        for step in simulation_data['timeline']:
            for train in step['trains']:
                train_id = train['id']
                if train_id not in train_delays:
                    train_delays[train_id] = []
                train_delays[train_id].append(train['delay_minutes'])
        
        # Find trains with consistently high delays
        high_delay_trains = []
        for train_id, delays in train_delays.items():
            avg_delay = np.mean(delays)
            if avg_delay > 15:  # More than 15 minutes average delay
                high_delay_trains.append(train_id)
        
        return {
            'high_delay_trains': high_delay_trains,
            'average_delays': {train_id: np.mean(delays) for train_id, delays in train_delays.items()}
        }
    
    def _analyze_conflict_patterns(self, simulation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze conflict patterns in the simulation."""
        location_conflicts = {}
        
        for conflict in simulation_data['conflicts']:
            location = conflict['location']
            if location not in location_conflicts:
                location_conflicts[location] = 0
            location_conflicts[location] += 1
        
        # Find locations with frequent conflicts
        frequent_conflict_locations = [loc for loc, count in location_conflicts.items() if count > 3]
        
        return {
            'frequent_conflict_locations': frequent_conflict_locations,
            'conflict_counts_by_location': location_conflicts
        }
    
    def _analyze_resource_utilization(self, simulation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze resource utilization patterns."""
        resource_usage = simulation_data['resource_usage']
        
        avg_track_util = np.mean([r['track_utilization'] for r in resource_usage])
        avg_station_util = np.mean([r['station_utilization'] for r in resource_usage])
        
        underutilized_resources = []
        if avg_track_util < 50:
            underutilized_resources.append('tracks')
        if avg_station_util < 50:
            underutilized_resources.append('stations')
        
        return {
            'underutilized_resources': underutilized_resources,
            'average_track_utilization': avg_track_util,
            'average_station_utilization': avg_station_util
        }
    
    def create_scenario_from_template(self, template_name: str, **kwargs) -> SimulationScenario:
        """Create a scenario from a predefined template."""
        if template_name not in self.scenario_templates:
            raise ValueError(f"Unknown scenario template: {template_name}")
        
        template_func = self.scenario_templates[template_name]
        return template_func(**kwargs)
    
    def _create_delay_cascade_template(self, **kwargs) -> SimulationScenario:
        """Create a delay cascade scenario template."""
        return SimulationScenario(
            id=f"delay_cascade_{int(datetime.now().timestamp())}",
            name="Delay Cascade Scenario",
            description="Simulate the impact of initial delays cascading through the network",
            train_delays=kwargs.get('initial_delays', {}),
            simulation_duration_hours=kwargs.get('duration_hours', 8)
        )
    
    def _create_track_closure_template(self, **kwargs) -> SimulationScenario:
        """Create a track closure scenario template."""
        return SimulationScenario(
            id=f"track_closure_{int(datetime.now().timestamp())}",
            name="Track Closure Scenario",
            description="Simulate the impact of closing specific track sections",
            track_closures=kwargs.get('closed_tracks', []),
            simulation_duration_hours=kwargs.get('duration_hours', 6)
        )
    
    def _create_weather_impact_template(self, **kwargs) -> SimulationScenario:
        """Create a weather impact scenario template."""
        return SimulationScenario(
            id=f"weather_impact_{int(datetime.now().timestamp())}",
            name="Weather Impact Scenario",
            description="Simulate the impact of adverse weather conditions",
            train_delays=kwargs.get('weather_delays', {}),
            simulation_duration_hours=kwargs.get('duration_hours', 12)
        )
    
    def _create_maintenance_block_template(self, **kwargs) -> SimulationScenario:
        """Create a maintenance block scenario template."""
        return SimulationScenario(
            id=f"maintenance_block_{int(datetime.now().timestamp())}",
            name="Maintenance Block Scenario",
            description="Simulate the impact of scheduled maintenance blocks",
            track_closures=kwargs.get('maintenance_tracks', []),
            simulation_duration_hours=kwargs.get('duration_hours', 4)
        )
    
    def _create_priority_override_template(self, **kwargs) -> SimulationScenario:
        """Create a priority override scenario template."""
        return SimulationScenario(
            id=f"priority_override_{int(datetime.now().timestamp())}",
            name="Priority Override Scenario",
            description="Simulate the impact of changing train priorities",
            priority_changes=kwargs.get('priority_changes', {}),
            simulation_duration_hours=kwargs.get('duration_hours', 6)
        )

