"""
Unit tests for the railway data models.
"""

import pytest
from datetime import datetime, timedelta
from src.models.railway_models import (
    Train, TrackSection, Station, Signal, Conflict, OptimizationResult,
    TrainType, TrainPriority, TrainStatus, TrackStatus, SignalAspect,
    PerformanceMetrics, SimulationScenario, Location
)


class TestTrain:
    """Test cases for the Train model."""
    
    def test_train_creation(self):
        """Test train creation with valid data."""
        train = Train(
            id="train_001",
            number="12345",
            name="Test Express",
            train_type=TrainType.EXPRESS,
            priority=TrainPriority.HIGH,
            origin="Delhi",
            destination="Mumbai",
            scheduled_departure=datetime.now(),
            scheduled_arrival=datetime.now() + timedelta(hours=8),
            max_speed_kmh=120,
            length_m=500
        )
        
        assert train.id == "train_001"
        assert train.number == "12345"
        assert train.name == "Test Express"
        assert train.train_type == TrainType.EXPRESS
        assert train.priority == TrainPriority.HIGH
        assert train.origin == "Delhi"
        assert train.destination == "Mumbai"
        assert train.max_speed_kmh == 120
        assert train.length_m == 500
        assert train.status == TrainStatus.SCHEDULED  # Default value
    
    def test_train_validation(self):
        """Test train data validation."""
        # Test positive speed validation
        with pytest.raises(ValueError):
            Train(
                id="train_001",
                number="12345",
                name="Test Train",
                train_type=TrainType.EXPRESS,
                priority=TrainPriority.HIGH,
                origin="Delhi",
                destination="Mumbai",
                scheduled_departure=datetime.now(),
                scheduled_arrival=datetime.now() + timedelta(hours=8),
                max_speed_kmh=-10,  # Invalid negative speed
                length_m=500
            )
        
        # Test positive length validation
        with pytest.raises(ValueError):
            Train(
                id="train_001",
                number="12345",
                name="Test Train",
                train_type=TrainType.EXPRESS,
                priority=TrainPriority.HIGH,
                origin="Delhi",
                destination="Mumbai",
                scheduled_departure=datetime.now(),
                scheduled_arrival=datetime.now() + timedelta(hours=8),
                max_speed_kmh=120,
                length_m=-100  # Invalid negative length
            )


class TestTrackSection:
    """Test cases for the TrackSection model."""
    
    def test_track_section_creation(self):
        """Test track section creation with valid data."""
        track = TrackSection(
            id="track_001",
            name="Main Line",
            start_station="Delhi",
            end_station="Mumbai",
            length_km=100.5,
            max_speed_kmh=120,
            capacity=2
        )
        
        assert track.id == "track_001"
        assert track.name == "Main Line"
        assert track.start_station == "Delhi"
        assert track.end_station == "Mumbai"
        assert track.length_km == 100.5
        assert track.max_speed_kmh == 120
        assert track.capacity == 2
        assert track.status == TrackStatus.AVAILABLE  # Default value
        assert track.current_occupancy == 0  # Default value
    
    def test_track_section_validation(self):
        """Test track section data validation."""
        # Test positive length validation
        with pytest.raises(ValueError):
            TrackSection(
                id="track_001",
                name="Main Line",
                start_station="Delhi",
                end_station="Mumbai",
                length_km=0,  # Invalid zero length
                max_speed_kmh=120,
                capacity=2
            )
        
        # Test positive speed validation
        with pytest.raises(ValueError):
            TrackSection(
                id="track_001",
                name="Main Line",
                start_station="Delhi",
                end_station="Mumbai",
                length_km=100.5,
                max_speed_kmh=0,  # Invalid zero speed
                capacity=2
            )
        
        # Test positive capacity validation
        with pytest.raises(ValueError):
            TrackSection(
                id="track_001",
                name="Main Line",
                start_station="Delhi",
                end_station="Mumbai",
                length_km=100.5,
                max_speed_kmh=120,
                capacity=0  # Invalid zero capacity
            )


class TestStation:
    """Test cases for the Station model."""
    
    def test_station_creation(self):
        """Test station creation with valid data."""
        station = Station(
            id="station_001",
            name="Delhi Central",
            code="DLC",
            location=Location(latitude=28.6448, longitude=77.2167),
            platforms=["1", "2", "3", "4"],
            capacity=8
        )
        
        assert station.id == "station_001"
        assert station.name == "Delhi Central"
        assert station.code == "DLC"
        assert station.location.latitude == 28.6448
        assert station.location.longitude == 77.2167
        assert station.platforms == ["1", "2", "3", "4"]
        assert station.capacity == 8
        assert station.is_junction == False  # Default value
        assert station.current_occupancy == 0  # Default value
    
    def test_station_validation(self):
        """Test station data validation."""
        # Test positive capacity validation
        with pytest.raises(ValueError):
            Station(
                id="station_001",
                name="Delhi Central",
                code="DLC",
                location={"latitude": 28.6448, "longitude": 77.2167},
                platforms=["1", "2"],
                capacity=0  # Invalid zero capacity
            )


class TestSignal:
    """Test cases for the Signal model."""
    
    def test_signal_creation(self):
        """Test signal creation with valid data."""
        signal = Signal(
            id="signal_001",
            name="Main Signal",
            location="Delhi Central",
            aspect=SignalAspect.GREEN,
            controlled_sections=["track_001", "track_002"]
        )
        
        assert signal.id == "signal_001"
        assert signal.name == "Main Signal"
        assert signal.location == "Delhi Central"
        assert signal.aspect == SignalAspect.GREEN
        assert signal.controlled_sections == ["track_001", "track_002"]
        assert signal.is_automatic == True  # Default value


class TestConflict:
    """Test cases for the Conflict model."""
    
    def test_conflict_creation(self):
        """Test conflict creation with valid data."""
        conflict = Conflict(
            id="conflict_001",
            conflict_type="precedence",
            trains_involved=["train_001", "train_002"],
            location="track_001",
            severity="high",
            description="Two trains competing for same track"
        )
        
        assert conflict.id == "conflict_001"
        assert conflict.conflict_type == "precedence"
        assert conflict.trains_involved == ["train_001", "train_002"]
        assert conflict.location == "track_001"
        assert conflict.severity == "high"
        assert conflict.description == "Two trains competing for same track"
        assert conflict.resolution is None  # Default value
        assert conflict.resolved_at is None  # Default value


class TestOptimizationResult:
    """Test cases for the OptimizationResult model."""
    
    def test_optimization_result_creation(self):
        """Test optimization result creation with valid data."""
        result = OptimizationResult(
            solution_id="opt_001",
            objective_value=150.5,
            conflicts_resolved=3,
            total_delay_minutes=45.0,
            throughput_trains_per_hour=25.5,
            execution_time_ms=2500.0,
            algorithm_used="constraint_programming"
        )
        
        assert result.solution_id == "opt_001"
        assert result.objective_value == 150.5
        assert result.conflicts_resolved == 3
        assert result.total_delay_minutes == 45.0
        assert result.throughput_trains_per_hour == 25.5
        assert result.execution_time_ms == 2500.0
        assert result.algorithm_used == "constraint_programming"
        assert isinstance(result.recommendations, list)  # Default empty list


class TestPerformanceMetrics:
    """Test cases for the PerformanceMetrics model."""
    
    def test_performance_metrics_creation(self):
        """Test performance metrics creation with valid data."""
        metrics = PerformanceMetrics(
            section_id="section_001",
            on_time_percentage=87.5,
            average_delay_minutes=12.3,
            delay_variance=25.6,
            trains_processed=150,
            trains_per_hour=24.7,
            capacity_utilization=78.5,
            conflicts_detected=8,
            conflicts_resolved=6,
            resolution_time_avg_minutes=5.2,
            track_utilization=82.1,
            platform_utilization=75.3,
            signal_efficiency=94.2
        )
        
        assert metrics.section_id == "section_001"
        assert metrics.on_time_percentage == 87.5
        assert metrics.average_delay_minutes == 12.3
        assert metrics.delay_variance == 25.6
        assert metrics.trains_processed == 150
        assert metrics.trains_per_hour == 24.7
        assert metrics.capacity_utilization == 78.5
        assert metrics.conflicts_detected == 8
        assert metrics.conflicts_resolved == 6
        assert metrics.resolution_time_avg_minutes == 5.2
        assert metrics.track_utilization == 82.1
        assert metrics.platform_utilization == 75.3
        assert metrics.signal_efficiency == 94.2
    
    def test_performance_metrics_validation(self):
        """Test performance metrics data validation."""
        # Test percentage range validation
        with pytest.raises(ValueError):
            PerformanceMetrics(
                section_id="section_001",
                on_time_percentage=150.0,  # Invalid > 100%
                average_delay_minutes=12.3,
                delay_variance=25.6,
                trains_processed=150,
                trains_per_hour=24.7,
                capacity_utilization=78.5,
                conflicts_detected=8,
                conflicts_resolved=6,
                resolution_time_avg_minutes=5.2,
                track_utilization=82.1,
                platform_utilization=75.3,
                signal_efficiency=94.2
            )


class TestSimulationScenario:
    """Test cases for the SimulationScenario model."""
    
    def test_simulation_scenario_creation(self):
        """Test simulation scenario creation with valid data."""
        scenario = SimulationScenario(
            id="scenario_001",
            name="Delay Cascade Test",
            description="Test scenario for delay cascading",
            train_delays={"train_001": 30, "train_002": 15},
            track_closures=["track_001"],
            simulation_duration_hours=6.0,
            time_step_minutes=5
        )
        
        assert scenario.id == "scenario_001"
        assert scenario.name == "Delay Cascade Test"
        assert scenario.description == "Test scenario for delay cascading"
        assert scenario.train_delays == {"train_001": 30, "train_002": 15}
        assert scenario.track_closures == ["track_001"]
        assert scenario.simulation_duration_hours == 6.0
        assert scenario.time_step_minutes == 5
        assert scenario.results is None  # Default value
        assert scenario.executed_at is None  # Default value
    
    def test_simulation_scenario_validation(self):
        """Test simulation scenario data validation."""
        # Test positive duration validation
        with pytest.raises(ValueError):
            SimulationScenario(
                id="scenario_001",
                name="Invalid Scenario",
                description="Test scenario with invalid duration",
                simulation_duration_hours=0,  # Invalid zero duration
                time_step_minutes=5
            )
        
        # Test positive time step validation
        with pytest.raises(ValueError):
            SimulationScenario(
                id="scenario_001",
                name="Invalid Scenario",
                description="Test scenario with invalid time step",
                simulation_duration_hours=6.0,
                time_step_minutes=0  # Invalid zero time step
            )


if __name__ == "__main__":
    pytest.main([__file__])
