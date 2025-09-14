"""
Constraint modeling system for railway traffic management.
Implements safety, capacity, signaling, and operational constraints.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timedelta
import numpy as np
from dataclasses import dataclass

from ..models.railway_models import (
    Train, TrackSection, Station, Signal, Conflict,
    TrainType, TrainPriority, TrackStatus, SignalAspect
)


@dataclass
class ConstraintViolation:
    """Represents a constraint violation."""
    constraint_type: str
    severity: str  # "low", "medium", "high", "critical"
    description: str
    trains_involved: List[str]
    location: str
    timestamp: datetime
    suggested_resolution: Optional[str] = None


class Constraint(ABC):
    """Abstract base class for railway constraints."""
    
    @abstractmethod
    def check(self, trains: List[Train], tracks: List[TrackSection], 
              stations: List[Station], signals: List[Signal]) -> List[ConstraintViolation]:
        """Check for constraint violations."""
        pass
    
    @abstractmethod
    def get_constraint_name(self) -> str:
        """Get the name of this constraint."""
        pass


class SafetyConstraint(Constraint):
    """Safety constraints for train operations."""
    
    def __init__(self, min_headway_minutes: float = 3.0, 
                 min_platform_clearance_minutes: float = 2.0):
        self.min_headway_minutes = min_headway_minutes
        self.min_platform_clearance_minutes = min_platform_clearance_minutes
    
    def check(self, trains: List[Train], tracks: List[TrackSection], 
              stations: List[Station], signals: List[Signal]) -> List[ConstraintViolation]:
        violations = []
        
        # Check headway constraints
        violations.extend(self._check_headway_constraints(trains, tracks))
        
        # Check platform clearance
        violations.extend(self._check_platform_clearance(trains, stations))
        
        # Check signal aspects
        violations.extend(self._check_signal_constraints(trains, signals))
        
        return violations
    
    def _check_headway_constraints(self, trains: List[Train], 
                                 tracks: List[TrackSection]) -> List[ConstraintViolation]:
        violations = []
        
        # Group trains by track section
        trains_by_section = {}
        for train in trains:
            if train.current_section:
                if train.current_section not in trains_by_section:
                    trains_by_section[train.current_section] = []
                trains_by_section[train.current_section].append(train)
        
        # Check headway for each section
        for section_id, section_trains in trains_by_section.items():
            if len(section_trains) < 2:
                continue
                
            # Sort trains by arrival time
            section_trains.sort(key=lambda t: t.actual_departure or t.scheduled_departure)
            
            for i in range(len(section_trains) - 1):
                current_train = section_trains[i]
                next_train = section_trains[i + 1]
                
                # Calculate time difference
                current_time = current_train.actual_departure or current_train.scheduled_departure
                next_time = next_train.actual_departure or next_train.scheduled_departure
                
                time_diff = (next_time - current_time).total_seconds() / 60.0
                
                if time_diff < self.min_headway_minutes:
                    violations.append(ConstraintViolation(
                        constraint_type="headway",
                        severity="critical",
                        description=f"Insufficient headway between {current_train.number} and {next_train.number}",
                        trains_involved=[current_train.id, next_train.id],
                        location=section_id,
                        timestamp=datetime.now(),
                        suggested_resolution=f"Delay {next_train.number} by {self.min_headway_minutes - time_diff:.1f} minutes"
                    ))
        
        return violations
    
    def _check_platform_clearance(self, trains: List[Train], 
                                stations: List[Station]) -> List[ConstraintViolation]:
        violations = []
        
        # Group trains by station
        trains_by_station = {}
        for train in trains:
            if train.current_station:
                if train.current_station not in trains_by_station:
                    trains_by_station[train.current_station] = []
                trains_by_station[train.current_station].append(train)
        
        # Check platform clearance for each station
        for station_id, station_trains in trains_by_station.items():
            if len(station_trains) < 2:
                continue
            
            # Sort by departure time
            station_trains.sort(key=lambda t: t.actual_departure or t.scheduled_departure)
            
            for i in range(len(station_trains) - 1):
                current_train = station_trains[i]
                next_train = station_trains[i + 1]
                
                # Check if trains are on same platform
                current_platform = self._get_train_platform(current_train)
                next_platform = self._get_train_platform(next_train)
                
                if current_platform == next_platform and current_platform:
                    current_time = current_train.actual_departure or current_train.scheduled_departure
                    next_time = next_train.actual_departure or next_train.scheduled_departure
                    
                    time_diff = (next_time - current_time).total_seconds() / 60.0
                    
                    if time_diff < self.min_platform_clearance_minutes:
                        violations.append(ConstraintViolation(
                            constraint_type="platform_clearance",
                            severity="high",
                            description=f"Insufficient platform clearance between {current_train.number} and {next_train.number}",
                            trains_involved=[current_train.id, next_train.id],
                            location=station_id,
                            timestamp=datetime.now(),
                            suggested_resolution=f"Reschedule {next_train.number} or change platform"
                        ))
        
        return violations
    
    def _check_signal_constraints(self, trains: List[Train], 
                                signals: List[Signal]) -> List[ConstraintViolation]:
        violations = []
        
        for train in trains:
            if not train.current_section:
                continue
                
            # Find signals controlling the train's current section
            controlling_signals = [s for s in signals 
                                 if train.current_section in s.controlled_sections]
            
            for signal in controlling_signals:
                if signal.aspect == SignalAspect.RED and train.speed_kmh > 0:
                    violations.append(ConstraintViolation(
                        constraint_type="signal_violation",
                        severity="critical",
                        description=f"Train {train.number} approaching red signal at {signal.location}",
                        trains_involved=[train.id],
                        location=signal.location,
                        timestamp=datetime.now(),
                        suggested_resolution="Stop train or change signal aspect"
                    ))
        
        return violations
    
    def _get_train_platform(self, train: Train) -> Optional[str]:
        """Get the platform assigned to a train."""
        for stop in train.stops:
            if stop.get('station') == train.current_station:
                return stop.get('platform')
        return None
    
    def get_constraint_name(self) -> str:
        return "Safety Constraint"


class CapacityConstraint(Constraint):
    """Capacity constraints for tracks and stations."""
    
    def check(self, trains: List[Train], tracks: List[TrackSection], 
              stations: List[Station], signals: List[Signal]) -> List[ConstraintViolation]:
        violations = []
        
        # Check track capacity
        violations.extend(self._check_track_capacity(trains, tracks))
        
        # Check station capacity
        violations.extend(self._check_station_capacity(trains, stations))
        
        return violations
    
    def _check_track_capacity(self, trains: List[Train], 
                            tracks: List[TrackSection]) -> List[ConstraintViolation]:
        violations = []
        
        # Count trains on each track section
        trains_by_section = {}
        for train in trains:
            if train.current_section:
                if train.current_section not in trains_by_section:
                    trains_by_section[train.current_section] = 0
                trains_by_section[train.current_section] += 1
        
        # Check capacity violations
        for track in tracks:
            current_occupancy = trains_by_section.get(track.id, 0)
            if current_occupancy > track.capacity:
                violations.append(ConstraintViolation(
                    constraint_type="track_capacity",
                    severity="high",
                    description=f"Track {track.name} exceeds capacity ({current_occupancy}/{track.capacity})",
                    trains_involved=[],  # Would need to identify specific trains
                    location=track.id,
                    timestamp=datetime.now(),
                    suggested_resolution="Reroute or delay some trains"
                ))
        
        return violations
    
    def _check_station_capacity(self, trains: List[Train], 
                              stations: List[Station]) -> List[ConstraintViolation]:
        violations = []
        
        # Count trains at each station
        trains_by_station = {}
        for train in trains:
            if train.current_station:
                if train.current_station not in trains_by_station:
                    trains_by_station[train.current_station] = 0
                trains_by_station[train.current_station] += 1
        
        # Check capacity violations
        for station in stations:
            current_occupancy = trains_by_station.get(station.id, 0)
            if current_occupancy > station.capacity:
                violations.append(ConstraintViolation(
                    constraint_type="station_capacity",
                    severity="medium",
                    description=f"Station {station.name} exceeds capacity ({current_occupancy}/{station.capacity})",
                    trains_involved=[],
                    location=station.id,
                    timestamp=datetime.now(),
                    suggested_resolution="Limit train arrivals or increase platform capacity"
                ))
        
        return violations
    
    def get_constraint_name(self) -> str:
        return "Capacity Constraint"


class PriorityConstraint(Constraint):
    """Priority-based constraints for train precedence."""
    
    def check(self, trains: List[Train], tracks: List[TrackSection], 
              stations: List[Station], signals: List[Signal]) -> List[ConstraintViolation]:
        violations = []
        
        # Check precedence violations
        violations.extend(self._check_precedence_violations(trains, tracks))
        
        return violations
    
    def _check_precedence_violations(self, trains: List[Train], 
                                   tracks: List[TrackSection]) -> List[ConstraintViolation]:
        violations = []
        
        # Group trains by track section
        trains_by_section = {}
        for train in trains:
            if train.current_section:
                if train.current_section not in trains_by_section:
                    trains_by_section[train.current_section] = []
                trains_by_section[train.current_section].append(train)
        
        # Check precedence for each section
        for section_id, section_trains in trains_by_section.items():
            if len(section_trains) < 2:
                continue
            
            # Sort by arrival time
            section_trains.sort(key=lambda t: t.actual_departure or t.scheduled_departure)
            
            for i in range(len(section_trains) - 1):
                current_train = section_trains[i]
                next_train = section_trains[i + 1]
                
                # Check if lower priority train is ahead of higher priority train
                if current_train.priority < next_train.priority:
                    violations.append(ConstraintViolation(
                        constraint_type="precedence",
                        severity="medium",
                        description=f"Lower priority train {current_train.number} ahead of higher priority {next_train.number}",
                        trains_involved=[current_train.id, next_train.id],
                        location=section_id,
                        timestamp=datetime.now(),
                        suggested_resolution=f"Allow {next_train.number} to overtake {current_train.number}"
                    ))
        
        return violations
    
    def get_constraint_name(self) -> str:
        return "Priority Constraint"


class ScheduleConstraint(Constraint):
    """Schedule and timing constraints."""
    
    def __init__(self, max_delay_minutes: float = 60.0):
        self.max_delay_minutes = max_delay_minutes
    
    def check(self, trains: List[Train], tracks: List[TrackSection], 
              stations: List[Station], signals: List[Signal]) -> List[ConstraintViolation]:
        violations = []
        
        # Check excessive delays
        violations.extend(self._check_excessive_delays(trains))
        
        # Check connection constraints
        violations.extend(self._check_connection_constraints(trains))
        
        return violations
    
    def _check_excessive_delays(self, trains: List[Train]) -> List[ConstraintViolation]:
        violations = []
        
        for train in trains:
            if train.delay_minutes > self.max_delay_minutes:
                violations.append(ConstraintViolation(
                    constraint_type="excessive_delay",
                    severity="high",
                    description=f"Train {train.number} has excessive delay of {train.delay_minutes} minutes",
                    trains_involved=[train.id],
                    location=train.current_station or train.current_section or "unknown",
                    timestamp=datetime.now(),
                    suggested_resolution="Consider cancellation or priority handling"
                ))
        
        return violations
    
    def _check_connection_constraints(self, trains: List[Train]) -> List[ConstraintViolation]:
        violations = []
        
        # This would check for connecting trains and minimum connection times
        # Implementation depends on specific railway rules
        return violations
    
    def get_constraint_name(self) -> str:
        return "Schedule Constraint"


class ConstraintManager:
    """Manages all constraints and violation detection."""
    
    def __init__(self):
        self.constraints = [
            SafetyConstraint(),
            CapacityConstraint(),
            PriorityConstraint(),
            ScheduleConstraint()
        ]
    
    def check_all_constraints(self, trains: List[Train], tracks: List[TrackSection], 
                            stations: List[Station], signals: List[Signal]) -> List[ConstraintViolation]:
        """Check all constraints and return violations."""
        all_violations = []
        
        for constraint in self.constraints:
            violations = constraint.check(trains, tracks, stations, signals)
            all_violations.extend(violations)
        
        # Sort by severity
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_violations.sort(key=lambda v: severity_order.get(v.severity, 4))
        
        return all_violations
    
    def get_conflicts_from_violations(self, violations: List[ConstraintViolation]) -> List[Conflict]:
        """Convert constraint violations to conflicts."""
        conflicts = []
        
        for violation in violations:
            conflict = Conflict(
                id=f"conflict_{len(conflicts) + 1}",
                conflict_type=violation.constraint_type,
                trains_involved=violation.trains_involved,
                location=violation.location,
                severity=violation.severity,
                description=violation.description,
                detected_at=violation.timestamp,
                resolution=violation.suggested_resolution
            )
            conflicts.append(conflict)
        
        return conflicts

