# Indian Railways Traffic Management System - API Documentation

## Overview

The Indian Railways Traffic Management System provides a comprehensive REST API for managing railway traffic operations, optimization, and decision support. This API enables integration with existing railway control systems and provides real-time data access for traffic controllers.

## Base URL

```
http://localhost:8000
```

## Authentication

All API endpoints require authentication using Bearer token:

```bash
Authorization: Bearer demo_token
```

## Endpoints

### System Information

#### GET /

Get system information and available endpoints.

**Response:**
```json
{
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
```

### Train Management

#### GET /api/v1/trains

Get all trains in the system.

**Response:**
```json
[
  {
    "id": "train_001",
    "number": "12345",
    "name": "Delhi Express",
    "train_type": "express",
    "priority": 3,
    "status": "running",
    "origin": "Delhi",
    "destination": "Mumbai",
    "scheduled_departure": "2024-01-15T10:00:00",
    "scheduled_arrival": "2024-01-15T18:00:00",
    "current_station": "Delhi Central",
    "delay_minutes": 0,
    "max_speed_kmh": 120,
    "length_m": 500
  }
]
```

#### GET /api/v1/trains/{train_id}

Get specific train information.

**Parameters:**
- `train_id` (string): Unique train identifier

**Response:**
```json
{
  "id": "train_001",
  "number": "12345",
  "name": "Delhi Express",
  "train_type": "express",
  "priority": 3,
  "status": "running",
  "origin": "Delhi",
  "destination": "Mumbai",
  "scheduled_departure": "2024-01-15T10:00:00",
  "scheduled_arrival": "2024-01-15T18:00:00",
  "current_station": "Delhi Central",
  "delay_minutes": 0,
  "max_speed_kmh": 120,
  "length_m": 500
}
```

#### PUT /api/v1/trains/{train_id}

Update train status and position.

**Request Body:**
```json
{
  "train_id": "train_001",
  "status": "delayed",
  "current_location": "Ghaziabad",
  "delay_minutes": 15,
  "delay_reason": "Signal failure"
}
```

**Response:**
```json
{
  "message": "Train updated successfully",
  "train_id": "train_001"
}
```

#### GET /api/v1/trains/{train_id}/conflicts

Get conflicts involving a specific train.

**Response:**
```json
{
  "train_id": "train_001",
  "conflicts": [],
  "message": "No active conflicts found"
}
```

### Optimization

#### POST /api/v1/optimize

Run optimization for train movements.

**Request Body:**
```json
{
  "section_id": "delhi_section",
  "time_horizon_hours": 4.0,
  "include_recommendations": true
}
```

**Response:**
```json
{
  "solution_id": "opt_1705123456",
  "timestamp": "2024-01-15T10:30:00",
  "objective_value": 45.5,
  "conflicts_resolved": 3,
  "total_delay_minutes": 45.5,
  "throughput_trains_per_hour": 24.7,
  "recommendations": [
    {
      "type": "delay",
      "train_id": "train_002",
      "train_number": "12346",
      "delay_minutes": 10,
      "reason": "Optimization required delay to resolve conflicts"
    }
  ],
  "execution_time_ms": 2500.0,
  "algorithm_used": "constraint_programming"
}
```

#### GET /api/v1/optimize/history

Get optimization history.

**Parameters:**
- `limit` (integer, optional): Maximum number of results (default: 10)

**Response:**
```json
{
  "message": "Optimization history endpoint",
  "limit": 10,
  "results": []
}
```

### Decision Support

#### GET /api/v1/decisions/recommendations

Get decision recommendations for a controller.

**Parameters:**
- `controller_id` (string): Controller identifier
- `limit` (integer, optional): Maximum number of recommendations (default: 10)

**Response:**
```json
{
  "controller_id": "delhi_controller",
  "recommendations": [
    {
      "id": "rec_1",
      "type": "delay",
      "urgency": "high",
      "description": "Delay Train 12346 by 10 minutes to resolve track conflict",
      "trains_affected": ["train_002"],
      "location": "track_001",
      "confidence_score": 0.85,
      "expected_impact": {
        "delay_minutes": 10,
        "safety_improvement": "high",
        "throughput_impact": "low"
      },
      "alternatives": [
        {
          "type": "reroute",
          "description": "Reroute one of the trains"
        }
      ],
      "reasoning": "Maintain minimum safe headway",
      "timestamp": "2024-01-15T10:30:00",
      "expires_at": "2024-01-15T10:40:00"
    }
  ]
}
```

#### POST /api/v1/decisions/{recommendation_id}/respond

Record controller's response to a recommendation.

**Request Body:**
```json
{
  "recommendation_id": "rec_1",
  "decision": "accepted",
  "feedback": "Good recommendation, implemented successfully"
}
```

**Response:**
```json
{
  "message": "Response recorded successfully",
  "recommendation_id": "rec_1",
  "decision": "accepted"
}
```

#### GET /api/v1/decisions/performance

Get decision support system performance metrics.

**Response:**
```json
{
  "total_recommendations": 150,
  "accepted_recommendations": 120,
  "acceptance_rate": 80.0,
  "average_confidence": 0.78,
  "recommendations_by_type": {
    "delay": 45,
    "reroute": 30,
    "precedence": 25,
    "platform_change": 20
  },
  "recommendations_by_urgency": {
    "high": 20,
    "medium": 80,
    "low": 50
  }
}
```

### Scenario Analysis

#### POST /api/v1/scenarios/run

Run a what-if scenario analysis.

**Request Body:**
```json
{
  "scenario_type": "delay_cascade",
  "parameters": {
    "initial_delays": {
      "train_001": 30,
      "train_002": 15
    },
    "duration_hours": 6
  },
  "duration_hours": 6.0
}
```

**Response:**
```json
{
  "scenario_id": "scenario_1705123456",
  "execution_time": 45.2,
  "total_trains": 25,
  "on_time_trains": 18,
  "delayed_trains": 7,
  "cancelled_trains": 0,
  "average_delay_minutes": 18.5,
  "total_delay_minutes": 129.5,
  "throughput_trains_per_hour": 22.3,
  "conflicts_detected": 5,
  "conflicts_resolved": 4,
  "resource_utilization": {
    "track_utilization": 78.5,
    "station_utilization": 82.1
  },
  "performance_metrics": {
    "punctuality_rate": 72.0,
    "conflict_resolution_rate": 80.0
  },
  "recommendations": [
    {
      "type": "delay_mitigation",
      "description": "Consider priority adjustments for trains with high delays",
      "impact": "medium",
      "implementation": "Adjust train priorities or schedules"
    }
  ]
}
```

#### GET /api/v1/scenarios/templates

Get available scenario templates.

**Response:**
```json
{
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
    }
  ]
}
```

### Performance Monitoring

#### GET /api/v1/performance/metrics

Get performance metrics for monitoring.

**Parameters:**
- `section_id` (string, optional): Section identifier
- `hours` (integer, optional): Time range in hours (default: 24)

**Response:**
```json
{
  "section_id": "delhi_section",
  "time_range_hours": 24,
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
  "timestamp": "2024-01-15T10:30:00"
}
```

#### GET /api/v1/performance/trends

Get performance trends over time.

**Parameters:**
- `metric` (string, optional): Metric name (default: "on_time_percentage")
- `hours` (integer, optional): Time range in hours (default: 24)

**Response:**
```json
{
  "metric": "on_time_percentage",
  "time_range_hours": 24,
  "data": [
    {
      "timestamp": "2024-01-15T09:30:00",
      "value": 87.5
    },
    {
      "timestamp": "2024-01-15T10:30:00",
      "value": 89.2
    }
  ]
}
```

### Infrastructure

#### GET /api/v1/tracks

Get all track sections.

**Response:**
```json
[
  {
    "id": "track_001",
    "name": "Delhi-Ghaziabad Main Line",
    "start_station": "Delhi Central",
    "end_station": "Ghaziabad",
    "length_km": 25.5,
    "max_speed_kmh": 120,
    "status": "available",
    "capacity": 2,
    "current_occupancy": 1
  }
]
```

#### GET /api/v1/stations

Get all stations.

**Response:**
```json
[
  {
    "id": "station_001",
    "name": "Delhi Central",
    "code": "DLC",
    "location": {
      "latitude": 28.6448,
      "longitude": 77.2167
    },
    "platforms": ["1", "2", "3", "4"],
    "is_junction": true,
    "capacity": 8,
    "current_occupancy": 3
  }
]
```

#### GET /api/v1/signals

Get all signals.

**Response:**
```json
[
  {
    "id": "signal_001",
    "name": "Main Signal",
    "location": "Delhi Central",
    "aspect": "green",
    "controlled_sections": ["track_001", "track_002"],
    "is_automatic": true,
    "last_updated": "2024-01-15T10:30:00"
  }
]
```

### System Health

#### GET /api/v1/health

System health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00",
  "components": {
    "optimizer": "operational",
    "decision_engine": "operational",
    "scenario_engine": "operational",
    "database": "operational"
  }
}
```

## Error Responses

All endpoints may return the following error responses:

### 400 Bad Request
```json
{
  "detail": "Invalid request parameters"
}
```

### 401 Unauthorized
```json
{
  "detail": "Invalid token"
}
```

### 404 Not Found
```json
{
  "detail": "Resource not found"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

## Rate Limiting

The API implements rate limiting to ensure system stability:
- 100 requests per minute per IP address
- 1000 requests per hour per authenticated user

## WebSocket Support

Real-time updates are available via WebSocket connections:

```
ws://localhost:8000/ws/trains
ws://localhost:8000/ws/conflicts
ws://localhost:8000/ws/recommendations
```

## SDK and Examples

### Python Example

```python
import requests

# Set up authentication
headers = {
    'Authorization': 'Bearer demo_token',
    'Content-Type': 'application/json'
}

# Get all trains
response = requests.get('http://localhost:8000/api/v1/trains', headers=headers)
trains = response.json()

# Run optimization
optimization_request = {
    "section_id": "delhi_section",
    "time_horizon_hours": 4.0,
    "include_recommendations": True
}
response = requests.post('http://localhost:8000/api/v1/optimize', 
                        json=optimization_request, headers=headers)
result = response.json()
```

### JavaScript Example

```javascript
// Set up authentication
const headers = {
    'Authorization': 'Bearer demo_token',
    'Content-Type': 'application/json'
};

// Get performance metrics
fetch('http://localhost:8000/api/v1/performance/metrics', { headers })
    .then(response => response.json())
    .then(data => console.log(data));

// Run scenario analysis
const scenarioRequest = {
    scenario_type: 'delay_cascade',
    parameters: {
        initial_delays: { 'train_001': 30 },
        duration_hours: 6
    },
    duration_hours: 6.0
};

fetch('http://localhost:8000/api/v1/scenarios/run', {
    method: 'POST',
    headers,
    body: JSON.stringify(scenarioRequest)
})
.then(response => response.json())
.then(result => console.log(result));
```

## Support

For API support and questions:
- Email: support@railway-system.com
- Documentation: https://docs.railway-system.com
- Status Page: https://status.railway-system.com

