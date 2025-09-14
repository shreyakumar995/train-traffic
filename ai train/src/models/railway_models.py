"""
Core data models for Indian Railways traffic management system.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from dataclasses import dataclass


class TrainType(str, Enum):
    """Types of trains in the railway network."""
    EXPRESS = "express"
    LOCAL = "local"
    FREIGHT = "freight"
    MAINTENANCE = "maintenance"
    SPECIAL = "special"


class TrainPriority(int, Enum):
    """Train priority levels (higher number = higher priority)."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    EMERGENCY = 4
    VIP = 5


class TrackStatus(str, Enum):
    """Track section status."""
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    BLOCKED = "blocked"
    MAINTENANCE = "maintenance"


class SignalAspect(str, Enum):
    """Signal aspects."""
    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"
    DOUBLE_YELLOW = "double_yellow"


class TrainStatus(str, Enum):
    """Train operational status."""
    SCHEDULED = "scheduled"
    RUNNING = "running"
    DELAYED = "delayed"
    HELD = "held"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


@dataclass
class Location:
    """Geographic location with coordinates."""
    latitude: float
    longitude: float
    elevation: Optional[float] = None


class Station(BaseModel):
    """Railway station model."""
    id: str
    name: str
    code: str
    location: Location
    platforms: List[str]
    is_junction: bool = False
    capacity: int = Field(ge=1)
    current_occupancy: int = Field(ge=0, default=0)


class TrackSection(BaseModel):
    """Track section between two points."""
    id: str
    name: str
    start_station: str
    end_station: str
    length_km: float = Field(gt=0)
    max_speed_kmh: float = Field(gt=0)
    status: TrackStatus = TrackStatus.AVAILABLE
    capacity: int = Field(ge=1)  # Number of trains that can be on this section
    current_occupancy: int = Field(ge=0, default=0)
    signals: List[str] = Field(default_factory=list)
    maintenance_blocks: List[Dict[str, Any]] = Field(default_factory=list)


class Train(BaseModel):
    """Train model with operational details."""
    id: str
    number: str
    name: str
    train_type: TrainType
    priority: TrainPriority
    status: TrainStatus = TrainStatus.SCHEDULED
    
    # Schedule information
    origin: str
    destination: str
    scheduled_departure: datetime
    scheduled_arrival: datetime
    actual_departure: Optional[datetime] = None
    actual_arrival: Optional[datetime] = None
    
    # Current position and movement
    current_section: Optional[str] = None
    current_station: Optional[str] = None
    speed_kmh: float = Field(ge=0, default=0)
    direction: str = "forward"  # forward, backward
    
    # Operational constraints
    max_speed_kmh: float = Field(gt=0)
    acceleration_kmh_s: float = Field(gt=0, default=0.5)
    deceleration_kmh_s: float = Field(gt=0, default=0.8)
    length_m: float = Field(gt=0)
    
    # Route and stops
    route: List[str] = Field(default_factory=list)
    stops: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Delays and disruptions
    delay_minutes: int = Field(ge=0, default=0)
    delay_reason: Optional[str] = None
    
    class Config:
        use_enum_values = True


class Signal(BaseModel):
    """Railway signal model."""
    id: str
    name: str
    location: str  # Station or track section
    aspect: SignalAspect = SignalAspect.RED
    controlled_sections: List[str] = Field(default_factory=list)
    is_automatic: bool = True
    last_updated: datetime = Field(default_factory=datetime.now)


class Conflict(BaseModel):
    """Train conflict or potential conflict."""
    id: str
    conflict_type: str  # "precedence", "platform", "track", "signal"
    trains_involved: List[str]
    location: str
    severity: str  # "low", "medium", "high", "critical"
    description: str
    detected_at: datetime = Field(default_factory=datetime.now)
    resolution: Optional[str] = None
    resolved_at: Optional[datetime] = None


class OptimizationResult(BaseModel):
    """Result of optimization algorithm."""
    solution_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    objective_value: float
    conflicts_resolved: int
    total_delay_minutes: float
    throughput_trains_per_hour: float
    recommendations: List[Dict[str, Any]] = Field(default_factory=list)
    execution_time_ms: float
    algorithm_used: str


class SectionController(BaseModel):
    """Section controller managing a specific railway section."""
    id: str
    name: str
    section_id: str
    managed_stations: List[str]
    managed_tracks: List[str]
    is_active: bool = True
    current_trains: List[str] = Field(default_factory=list)
    last_decision: Optional[datetime] = None


class PerformanceMetrics(BaseModel):
    """Performance metrics for monitoring."""
    timestamp: datetime = Field(default_factory=datetime.now)
    section_id: str
    
    # Punctuality metrics
    on_time_percentage: float = Field(ge=0, le=100)
    average_delay_minutes: float = Field(ge=0)
    delay_variance: float = Field(ge=0)
    
    # Throughput metrics
    trains_processed: int = Field(ge=0)
    trains_per_hour: float = Field(ge=0)
    capacity_utilization: float = Field(ge=0, le=100)
    
    # Efficiency metrics
    conflicts_detected: int = Field(ge=0)
    conflicts_resolved: int = Field(ge=0)
    resolution_time_avg_minutes: float = Field(ge=0)
    
    # Resource utilization
    track_utilization: float = Field(ge=0, le=100)
    platform_utilization: float = Field(ge=0, le=100)
    signal_efficiency: float = Field(ge=0, le=100)


class SimulationResult(BaseModel):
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


class SimulationScenario(BaseModel):
    """What-if simulation scenario."""
    id: str
    name: str
    description: str
    base_scenario_id: Optional[str] = None
    
    # Scenario modifications
    train_delays: Dict[str, int] = Field(default_factory=dict)  # train_id -> delay_minutes
    track_closures: List[str] = Field(default_factory=list)
    platform_changes: Dict[str, str] = Field(default_factory=dict)  # train_id -> new_platform
    priority_changes: Dict[str, TrainPriority] = Field(default_factory=dict)
    
    # Simulation parameters
    simulation_duration_hours: float = Field(gt=0, default=24)
    time_step_minutes: int = Field(gt=0, default=5)
    
    # Results
    results: Optional[OptimizationResult] = None
    created_at: datetime = Field(default_factory=datetime.now)
    executed_at: Optional[datetime] = None
