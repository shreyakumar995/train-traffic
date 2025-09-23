"""
REST API for railway traffic management system using FastAPI.
Provides endpoints for real-time data, optimization, and system integration.
"""

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import asyncio
import logging
from pydantic import BaseModel

from ..models.railway_models import (
    Train, TrackSection, Station, Signal, Conflict, OptimizationResult,
    PerformanceMetrics, SimulationScenario, SimulationResult
)
from ..optimization.optimizer import RailwayOptimizer
from ..decision_support.decision_engine import DecisionEngine, DecisionRecommendation
from ..simulation.scenario_engine import ScenarioEngine
from ..models.temp_db import (
    init_db,
    fetch_health_logs,
    fetch_error_logs,
    fetch_resource_utilization,
)


# Request/Response models
class TrainUpdateRequest(BaseModel):
    train_id: str
    status: str
    current_location: str
    delay_minutes: int = 0
    delay_reason: Optional[str] = None


class OptimizationRequest(BaseModel):
    section_id: str
    time_horizon_hours: float = 4.0
    include_recommendations: bool = True


class ScenarioRequest(BaseModel):
    scenario_type: str
    parameters: Dict[str, Any]
    duration_hours: float = 6.0


class DecisionResponse(BaseModel):
    recommendation_id: str
    decision: str  # "accepted", "rejected", "overridden"
    feedback: Optional[str] = None


# Initialize FastAPI app
app = FastAPI(
    title="Indian Railways Traffic Management API",
    description="Intelligent decision support system for railway traffic management",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Initialize components
optimizer = RailwayOptimizer()
decision_engine = DecisionEngine()
scenario_engine = ScenarioEngine()

# Initialize temporary SQLite database (creates file and seeds demo data)
init_db(seed=True)

# In-memory storage for demo (use proper database in production)
trains_db: Dict[str, Train] = {}
tracks_db: Dict[str, TrackSection] = {}
stations_db: Dict[str, Station] = {}
signals_db: Dict[str, Signal] = {}
performance_db: List[PerformanceMetrics] = []


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify API token (implement proper authentication in production)."""
    # Simple token verification for demo
    if credentials.credentials != "demo_token":
        raise HTTPException(status_code=401, detail="Invalid token")
    return credentials.credentials


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Indian Railways Traffic Management API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "trains": "/api/v1/trains",
            "optimization": "/api/v1/optimize",
            "decisions": "/api/v1/decisions",
            "scenarios": "/api/v1/scenarios",
            "performance": "/api/v1/performance"
        }
    }


# Train Management Endpoints
@app.get("/api/v1/trains", response_model=List[Train])
async def get_trains(token: str = Depends(verify_token)):
    """Get all trains in the system."""
    return list(trains_db.values())


@app.get("/api/v1/trains/{train_id}", response_model=Train)
async def get_train(train_id: str, token: str = Depends(verify_token)):
    """Get specific train information."""
    if train_id not in trains_db:
        raise HTTPException(status_code=404, detail="Train not found")
    return trains_db[train_id]


@app.put("/api/v1/trains/{train_id}")
async def update_train(train_id: str, update: TrainUpdateRequest, 
                      token: str = Depends(verify_token)):
    """Update train status and position."""
    if train_id not in trains_db:
        raise HTTPException(status_code=404, detail="Train not found")
    
    train = trains_db[train_id]
    train.status = update.status
    train.current_station = update.current_location
    train.delay_minutes = update.delay_minutes
    train.delay_reason = update.delay_reason
    
    return {"message": "Train updated successfully", "train_id": train_id}


@app.get("/api/v1/trains/{train_id}/conflicts")
async def get_train_conflicts(train_id: str, token: str = Depends(verify_token)):
    """Get conflicts involving a specific train."""
    if train_id not in trains_db:
        raise HTTPException(status_code=404, detail="Train not found")
    
    # This would check for actual conflicts in a real system
    return {
        "train_id": train_id,
        "conflicts": [],
        "message": "No active conflicts found"
    }


# Optimization Endpoints
@app.post("/api/v1/optimize", response_model=OptimizationResult)
async def optimize_traffic(request: OptimizationRequest, 
                          background_tasks: BackgroundTasks,
                          token: str = Depends(verify_token)):
    """Run optimization for train movements."""
    try:
        # Get current state
        trains = list(trains_db.values())
        tracks = list(tracks_db.values())
        stations = list(stations_db.values())
        signals = list(signals_db.values())
        
        if not trains:
            raise HTTPException(status_code=400, detail="No trains available for optimization")
        
        # Run optimization
        result = optimizer.optimize_train_movements(trains, tracks, stations, signals)
        
        # Store result for audit trail
        background_tasks.add_task(store_optimization_result, result)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@app.get("/api/v1/optimize/history")
async def get_optimization_history(limit: int = 10, token: str = Depends(verify_token)):
    """Get optimization history."""
    # This would fetch from a proper database in production
    return {
        "message": "Optimization history endpoint",
        "limit": limit,
        "results": []
    }


# Decision Support Endpoints
@app.get("/api/v1/decisions/recommendations")
async def get_recommendations(controller_id: str, 
                            limit: int = 10,
                            token: str = Depends(verify_token)):
    """Get decision recommendations for a controller."""
    recommendations = decision_engine.get_recommendations_for_controller(controller_id, limit)
    
    return {
        "controller_id": controller_id,
        "recommendations": [
            {
                "id": rec.id,
                "type": rec.decision_type.value,
                "urgency": rec.urgency.value,
                "description": rec.description,
                "trains_affected": rec.trains_affected,
                "location": rec.location,
                "confidence_score": rec.confidence_score,
                "expected_impact": rec.expected_impact,
                "alternatives": rec.alternatives,
                "reasoning": rec.reasoning,
                "timestamp": rec.timestamp.isoformat(),
                "expires_at": rec.expires_at.isoformat() if rec.expires_at else None
            }
            for rec in recommendations
        ]
    }


@app.post("/api/v1/decisions/{recommendation_id}/respond")
async def respond_to_recommendation(recommendation_id: str, 
                                  response: DecisionResponse,
                                  token: str = Depends(verify_token)):
    """Record controller's response to a recommendation."""
    try:
        decision_engine.record_controller_decision(
            recommendation_id, 
            response.decision, 
            response.feedback
        )
        
        return {
            "message": "Response recorded successfully",
            "recommendation_id": recommendation_id,
            "decision": response.decision
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record response: {str(e)}")


@app.get("/api/v1/decisions/performance")
async def get_decision_performance(token: str = Depends(verify_token)):
    """Get decision support system performance metrics."""
    metrics = decision_engine.get_performance_metrics()
    return metrics


# Scenario Analysis Endpoints
@app.post("/api/v1/scenarios/run", response_model=SimulationResult)
async def run_scenario(request: ScenarioRequest, 
                      background_tasks: BackgroundTasks,
                      token: str = Depends(verify_token)):
    """Run a what-if scenario analysis."""
    try:
        # Create scenario from template
        scenario = scenario_engine.create_scenario_from_template(
            request.scenario_type,
            **request.parameters,
            duration_hours=request.duration_hours
        )
        
        # Get current state
        trains = list(trains_db.values())
        tracks = list(tracks_db.values())
        stations = list(stations_db.values())
        signals = list(signals_db.values())
        
        if not trains:
            raise HTTPException(status_code=400, detail="No trains available for scenario")
        
        # Run scenario
        result = await scenario_engine.run_scenario(scenario, trains, tracks, stations, signals)
        
        # Store result for audit trail
        background_tasks.add_task(store_scenario_result, result)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scenario execution failed: {str(e)}")


@app.get("/api/v1/scenarios/templates")
async def get_scenario_templates(token: str = Depends(verify_token)):
    """Get available scenario templates."""
    return {
        "templates": [
            {
                "name": "delay_cascade",
                "description": "Simulate the impact of initial delays cascading through the network",
                "parameters": {
                    "initial_delays": "Dict of train_id -> delay_minutes",
                    "duration_hours": "Simulation duration in hours"
                }
            },
            {
                "name": "track_closure",
                "description": "Simulate the impact of closing specific track sections",
                "parameters": {
                    "closed_tracks": "List of track IDs to close",
                    "duration_hours": "Simulation duration in hours"
                }
            },
            {
                "name": "weather_impact",
                "description": "Simulate the impact of adverse weather conditions",
                "parameters": {
                    "weather_delays": "Dict of train_id -> delay_minutes",
                    "duration_hours": "Simulation duration in hours"
                }
            },
            {
                "name": "maintenance_block",
                "description": "Simulate the impact of scheduled maintenance blocks",
                "parameters": {
                    "maintenance_tracks": "List of track IDs under maintenance",
                    "duration_hours": "Simulation duration in hours"
                }
            }
        ]
    }


# Performance Monitoring Endpoints
@app.get("/api/v1/performance/metrics")
async def get_performance_metrics(section_id: Optional[str] = None,
                                hours: int = 24,
                                token: str = Depends(verify_token)):
    """Get performance metrics for monitoring."""
    # This would fetch from a proper database in production
    return {
        "section_id": section_id,
        "time_range_hours": hours,
        "metrics": {
            "on_time_percentage": 87.5,
            "average_delay_minutes": 12.3,
            "throughput_trains_per_hour": 24.7,
            "conflicts_detected": 15,
            "conflicts_resolved": 12,
            "resource_utilization": {
                "track_utilization": 78.5,
                "station_utilization": 82.1,
                "signal_efficiency": 94.2
            }
        },
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/v1/performance/trends")
async def get_performance_trends(metric: str = "on_time_percentage",
                               hours: int = 24,
                               token: str = Depends(verify_token)):
    """Get performance trends over time."""
    # Generate sample trend data
    import numpy as np
    
    timestamps = [datetime.now() - timedelta(hours=i) for i in range(hours, 0, -1)]
    
    if metric == "on_time_percentage":
        values = [85 + np.random.normal(0, 5) for _ in range(hours)]
    elif metric == "average_delay_minutes":
        values = [15 + np.random.normal(0, 3) for _ in range(hours)]
    elif metric == "throughput_trains_per_hour":
        values = [25 + np.random.normal(0, 2) for _ in range(hours)]
    else:
        values = [0 for _ in range(hours)]
    
    return {
        "metric": metric,
        "time_range_hours": hours,
        "data": [
            {
                "timestamp": ts.isoformat(),
                "value": round(val, 2)
            }
            for ts, val in zip(timestamps, values)
        ]
    }


# Infrastructure Endpoints
@app.get("/api/v1/tracks", response_model=List[TrackSection])
async def get_tracks(token: str = Depends(verify_token)):
    """Get all track sections."""
    return list(tracks_db.values())


@app.get("/api/v1/stations", response_model=List[Station])
async def get_stations(token: str = Depends(verify_token)):
    """Get all stations."""
    return list(stations_db.values())


@app.get("/api/v1/signals", response_model=List[Signal])
async def get_signals(token: str = Depends(verify_token)):
    """Get all signals."""
    return list(signals_db.values())


# System Health Endpoints
@app.get("/api/v1/health")
async def health_check():
    """System health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "optimizer": "operational",
            "decision_engine": "operational",
            "scenario_engine": "operational",
            "database": "operational"
        }
    }


@app.get("/api/v1/system/health-logs")
async def api_health_logs(limit: int = 20, token: str = Depends(verify_token)):
    """Return recent system health logs from the temporary database."""
    return {"items": fetch_health_logs(limit)}


@app.get("/api/v1/system/error-logs")
async def api_error_logs(limit: int = 50, token: str = Depends(verify_token)):
    """Return recent error logs from the temporary database."""
    return {"items": fetch_error_logs(limit)}


@app.get("/api/v1/system/resource-utilization")
async def api_resource_utilization(limit: int = 50, token: str = Depends(verify_token)):
    """Return recent resource utilization entries from the temporary database."""
    return {"items": fetch_resource_utilization(limit)}


# Background Tasks
async def store_optimization_result(result: OptimizationResult):
    """Store optimization result for audit trail."""
    # In production, this would store in a proper database
    logging.info(f"Stored optimization result: {result.solution_id}")


async def store_scenario_result(result: SimulationResult):
    """Store scenario result for audit trail."""
    # In production, this would store in a proper database
    logging.info(f"Stored scenario result: {result.scenario_id}")


# Initialize sample data
def initialize_sample_data():
    """Initialize sample data for demonstration."""
    # Sample trains
    trains_db["train_001"] = Train(
        id="train_001",
        number="12345",
        name="Delhi Express",
        train_type="express",
        priority=3,
        origin="Delhi",
        destination="Mumbai",
        scheduled_departure=datetime.now(),
        scheduled_arrival=datetime.now() + timedelta(hours=8),
        current_station="Delhi Central",
        max_speed_kmh=120,
        length_m=500,
        route=["Delhi Central", "Ghaziabad", "Agra", "Mumbai"]
    )
    
    trains_db["train_002"] = Train(
        id="train_002",
        number="12346",
        name="Local Passenger",
        train_type="local",
        priority=2,
        origin="Delhi",
        destination="Ghaziabad",
        scheduled_departure=datetime.now() + timedelta(minutes=15),
        scheduled_arrival=datetime.now() + timedelta(hours=1),
        current_station="Delhi Central",
        max_speed_kmh=80,
        length_m=300,
        route=["Delhi Central", "Ghaziabad"]
    )
    
    # Sample tracks
    tracks_db["track_001"] = TrackSection(
        id="track_001",
        name="Delhi-Ghaziabad Main Line",
        start_station="Delhi Central",
        end_station="Ghaziabad",
        length_km=25.5,
        max_speed_kmh=120,
        capacity=2
    )
    
    # Sample stations
    stations_db["station_001"] = Station(
        id="station_001",
        name="Delhi Central",
        code="DLC",
        location={"latitude": 28.6448, "longitude": 77.2167},
        platforms=["1", "2", "3", "4"],
        is_junction=True,
        capacity=8
    )


# Initialize sample data on startup
initialize_sample_data()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

