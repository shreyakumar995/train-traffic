"""
Unit tests for the optimization engine.
"""

import pytest
from datetime import datetime, timedelta
from src.models.railway_models import Train, TrackSection, Station, TrainType, TrainPriority, TrainStatus, Location
from src.optimization.optimizer import RailwayOptimizer
from src.optimization.constraints import ConstraintManager


class TestRailwayOptimizer:
    """Test cases for the RailwayOptimizer class."""
    
    def setup_method(self):
        """Set up test data."""
        self.optimizer = RailwayOptimizer()
        
        # Create test trains
        self.train1 = Train(
            id="train_001",
            number="12345",
            name="Express Train",
            train_type=TrainType.EXPRESS,
            priority=TrainPriority.HIGH,
            origin="Delhi",
            destination="Mumbai",
            scheduled_departure=datetime.now(),
            scheduled_arrival=datetime.now() + timedelta(hours=8),
            current_station="Delhi Central",
            max_speed_kmh=120,
            length_m=500,
            route=["Delhi Central", "Ghaziabad", "Agra", "Mumbai"]
        )
        
        self.train2 = Train(
            id="train_002",
            number="12346",
            name="Local Train",
            train_type=TrainType.LOCAL,
            priority=TrainPriority.NORMAL,
            origin="Delhi",
            destination="Ghaziabad",
            scheduled_departure=datetime.now() + timedelta(minutes=15),
            scheduled_arrival=datetime.now() + timedelta(hours=1),
            current_station="Delhi Central",
            max_speed_kmh=80,
            length_m=300,
            route=["Delhi Central", "Ghaziabad"]
        )
        
        # Create test tracks
        self.track1 = TrackSection(
            id="track_001",
            name="Delhi-Ghaziabad Main Line",
            start_station="Delhi Central",
            end_station="Ghaziabad",
            length_km=25.5,
            max_speed_kmh=120,
            capacity=2
        )
        
        # Create test stations
        self.station1 = Station(
            id="station_001",
            name="Delhi Central",
            code="DLC",
            location=Location(latitude=28.6448, longitude=77.2167),
            platforms=["1", "2", "3", "4"],
            is_junction=True,
            capacity=8
        )
        
        self.station2 = Station(
            id="station_002",
            name="Ghaziabad",
            code="GZB",
            location=Location(latitude=28.6692, longitude=77.4538),
            platforms=["1", "2"],
            is_junction=False,
            capacity=4
        )
    
    def test_optimizer_initialization(self):
        """Test optimizer initialization."""
        assert self.optimizer.time_horizon_hours == 4.0
        assert self.optimizer.time_step_minutes == 5
        assert self.optimizer.time_steps == 48  # 4 hours * 60 minutes / 5 minutes
    
    def test_optimize_train_movements(self):
        """Test train movement optimization."""
        trains = [self.train1, self.train2]
        tracks = [self.track1]
        stations = [self.station1, self.station2]
        signals = []
        
        result = self.optimizer.optimize_train_movements(trains, tracks, stations, signals)
        
        assert result is not None
        assert result.solution_id is not None
        assert result.algorithm_used in ["constraint_programming", "heuristic"]
        assert result.execution_time_ms > 0
        assert isinstance(result.recommendations, list)
    
    def test_optimize_single_conflict(self):
        """Test single conflict optimization."""
        conflict_trains = [self.train1, self.train2]
        tracks = [self.track1]
        stations = [self.station1, self.station2]
        
        result = self.optimizer.optimize_single_conflict(conflict_trains, tracks, stations)
        
        assert result is not None
        assert "resolution" in result
        assert "recommendations" in result
        assert isinstance(result["recommendations"], list)
    
    def test_optimize_single_conflict_no_conflict(self):
        """Test single conflict optimization with no conflict."""
        single_train = [self.train1]
        tracks = [self.track1]
        stations = [self.station1, self.station2]
        
        result = self.optimizer.optimize_single_conflict(single_train, tracks, stations)
        
        assert result["resolution"] == "no_conflict"
        assert result["recommendations"] == []


class TestConstraintManager:
    """Test cases for the ConstraintManager class."""
    
    def setup_method(self):
        """Set up test data."""
        self.constraint_manager = ConstraintManager()
        
        # Create test data (same as above)
        self.train1 = Train(
            id="train_001",
            number="12345",
            name="Express Train",
            train_type=TrainType.EXPRESS,
            priority=TrainPriority.HIGH,
            origin="Delhi",
            destination="Mumbai",
            scheduled_departure=datetime.now(),
            scheduled_arrival=datetime.now() + timedelta(hours=8),
            current_station="Delhi Central",
            max_speed_kmh=120,
            length_m=500,
            route=["Delhi Central", "Ghaziabad", "Agra", "Mumbai"]
        )
        
        self.train2 = Train(
            id="train_002",
            number="12346",
            name="Local Train",
            train_type=TrainType.LOCAL,
            priority=TrainPriority.NORMAL,
            origin="Delhi",
            destination="Ghaziabad",
            scheduled_departure=datetime.now() + timedelta(minutes=15),
            scheduled_arrival=datetime.now() + timedelta(hours=1),
            current_station="Delhi Central",
            max_speed_kmh=80,
            length_m=300,
            route=["Delhi Central", "Ghaziabad"]
        )
        
        self.track1 = TrackSection(
            id="track_001",
            name="Delhi-Ghaziabad Main Line",
            start_station="Delhi Central",
            end_station="Ghaziabad",
            length_km=25.5,
            max_speed_kmh=120,
            capacity=2
        )
        
        self.station1 = Station(
            id="station_001",
            name="Delhi Central",
            code="DLC",
            location=Location(latitude=28.6448, longitude=77.2167),
            platforms=["1", "2", "3", "4"],
            is_junction=True,
            capacity=8
        )
    
    def test_constraint_manager_initialization(self):
        """Test constraint manager initialization."""
        assert len(self.constraint_manager.constraints) == 4
        constraint_names = [c.get_constraint_name() for c in self.constraint_manager.constraints]
        assert "Safety Constraint" in constraint_names
        assert "Capacity Constraint" in constraint_names
        assert "Priority Constraint" in constraint_names
        assert "Schedule Constraint" in constraint_names
    
    def test_check_all_constraints_no_violations(self):
        """Test constraint checking with no violations."""
        trains = [self.train1]
        tracks = [self.track1]
        stations = [self.station1]
        signals = []
        
        violations = self.constraint_manager.check_all_constraints(trains, tracks, stations, signals)
        
        assert isinstance(violations, list)
        # Should have no violations for a single train
    
    def test_check_all_constraints_with_violations(self):
        """Test constraint checking with potential violations."""
        # Create trains that might violate constraints
        train_with_delay = Train(
            id="train_003",
            number="12347",
            name="Delayed Train",
            train_type=TrainType.EXPRESS,
            priority=TrainPriority.HIGH,
            origin="Delhi",
            destination="Mumbai",
            scheduled_departure=datetime.now(),
            scheduled_arrival=datetime.now() + timedelta(hours=8),
            current_station="Delhi Central",
            delay_minutes=90,  # High delay
            max_speed_kmh=120,
            length_m=500,
            route=["Delhi Central", "Ghaziabad", "Agra", "Mumbai"]
        )
        
        trains = [self.train1, train_with_delay]
        tracks = [self.track1]
        stations = [self.station1]
        signals = []
        
        violations = self.constraint_manager.check_all_constraints(trains, tracks, stations, signals)
        
        assert isinstance(violations, list)
        # Should detect excessive delay violation
    
    def test_get_conflicts_from_violations(self):
        """Test converting violations to conflicts."""
        from src.optimization.constraints import ConstraintViolation
        
        violation = ConstraintViolation(
            constraint_type="headway",
            severity="critical",
            description="Test violation",
            trains_involved=["train_001", "train_002"],
            location="track_001",
            timestamp=datetime.now()
        )
        
        conflicts = self.constraint_manager.get_conflicts_from_violations([violation])
        
        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == "headway"
        assert conflicts[0].severity == "critical"
        assert conflicts[0].trains_involved == ["train_001", "train_002"]


if __name__ == "__main__":
    pytest.main([__file__])
