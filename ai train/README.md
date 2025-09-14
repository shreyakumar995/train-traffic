# Indian Railways Intelligent Traffic Management System

An AI-powered decision support system for optimizing train movements, precedence decisions, and resource allocation in Indian Railways network.

## Features

- **Real-time Optimization**: Dynamic train precedence and crossing decisions
- **Constraint Modeling**: Safety, capacity, signaling, and operational rules
- **What-if Analysis**: Scenario simulation and alternative routing evaluation
- **Performance Monitoring**: KPIs, audit trails, and performance dashboards
- **Controller Interface**: User-friendly interface with recommendations and overrides
- **System Integration**: APIs for existing railway control systems

## Architecture

```
├── src/
│   ├── models/          # Data models and schemas
│   ├── optimization/    # Core optimization algorithms
│   ├── simulation/      # What-if analysis and scenarios
│   ├── api/            # REST API endpoints
│   ├── ui/             # Web interface for controllers
│   ├── integration/    # External system integrations
│   └── monitoring/     # Performance tracking and KPIs
├── tests/              # Unit and integration tests
├── data/               # Sample data and configurations
└── docs/               # Documentation
```

## Quick Start

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the system:
```bash
python -m src.main
```

3. Access the web interface at `http://localhost:8000`

## Key Components

- **Optimization Engine**: Uses OR-Tools for constraint programming and linear programming
- **Real-time Processing**: Celery for background task processing
- **Web Interface**: Dash for interactive dashboards
- **API Layer**: FastAPI for REST endpoints
- **Data Storage**: SQLAlchemy with PostgreSQL/Redis

## License

MIT License

