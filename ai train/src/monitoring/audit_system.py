"""
Audit trail system for railway traffic management operations.
Tracks all decisions, optimizations, and system activities for compliance and analysis.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import json
import logging
from abc import ABC, abstractmethod

from ..models.railway_models import Train, OptimizationResult, PerformanceMetrics


class AuditEventType(str, Enum):
    """Types of audit events."""
    TRAIN_UPDATE = "train_update"
    OPTIMIZATION_RUN = "optimization_run"
    DECISION_MADE = "decision_made"
    CONFLICT_DETECTED = "conflict_detected"
    CONFLICT_RESOLVED = "conflict_resolved"
    SCENARIO_EXECUTED = "scenario_executed"
    SYSTEM_ALERT = "system_alert"
    USER_ACTION = "user_action"
    API_CALL = "api_call"


class AuditSeverity(str, Enum):
    """Severity levels for audit events."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class AuditEvent:
    """Represents an audit event."""
    id: str
    event_type: AuditEventType
    severity: AuditSeverity
    timestamp: datetime
    user_id: Optional[str]
    session_id: Optional[str]
    controller_id: Optional[str]
    section_id: Optional[str]
    description: str
    details: Dict[str, Any]
    affected_entities: List[str]  # Train IDs, track IDs, etc.
    outcome: Optional[str] = None
    execution_time_ms: Optional[float] = None
    error_message: Optional[str] = None


class AuditStorage(ABC):
    """Abstract base class for audit storage backends."""
    
    @abstractmethod
    def store_event(self, event: AuditEvent) -> bool:
        """Store an audit event."""
        pass
    
    @abstractmethod
    def get_events(self, filters: Dict[str, Any], 
                  start_time: Optional[datetime] = None,
                  end_time: Optional[datetime] = None,
                  limit: int = 100) -> List[AuditEvent]:
        """Retrieve audit events with filters."""
        pass
    
    @abstractmethod
    def get_events_by_entity(self, entity_id: str, 
                           event_types: Optional[List[AuditEventType]] = None,
                           hours: int = 24) -> List[AuditEvent]:
        """Get events related to a specific entity."""
        pass


class InMemoryAuditStorage(AuditStorage):
    """In-memory audit storage for demonstration."""
    
    def __init__(self):
        self.events: List[AuditEvent] = []
        self.logger = logging.getLogger(__name__)
    
    def store_event(self, event: AuditEvent) -> bool:
        """Store an audit event in memory."""
        try:
            self.events.append(event)
            self.logger.info(f"Stored audit event: {event.id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to store audit event: {e}")
            return False
    
    def get_events(self, filters: Dict[str, Any], 
                  start_time: Optional[datetime] = None,
                  end_time: Optional[datetime] = None,
                  limit: int = 100) -> List[AuditEvent]:
        """Retrieve audit events with filters."""
        filtered_events = self.events.copy()
        
        # Apply time filters
        if start_time:
            filtered_events = [e for e in filtered_events if e.timestamp >= start_time]
        if end_time:
            filtered_events = [e for e in filtered_events if e.timestamp <= end_time]
        
        # Apply other filters
        if 'event_type' in filters:
            filtered_events = [e for e in filtered_events if e.event_type == filters['event_type']]
        if 'severity' in filters:
            filtered_events = [e for e in filtered_events if e.severity == filters['severity']]
        if 'controller_id' in filters:
            filtered_events = [e for e in filtered_events if e.controller_id == filters['controller_id']]
        if 'section_id' in filters:
            filtered_events = [e for e in filtered_events if e.section_id == filters['section_id']]
        
        # Sort by timestamp (newest first)
        filtered_events.sort(key=lambda e: e.timestamp, reverse=True)
        
        return filtered_events[:limit]
    
    def get_events_by_entity(self, entity_id: str, 
                           event_types: Optional[List[AuditEventType]] = None,
                           hours: int = 24) -> List[AuditEvent]:
        """Get events related to a specific entity."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        filtered_events = [
            e for e in self.events 
            if e.timestamp >= cutoff_time and entity_id in e.affected_entities
        ]
        
        if event_types:
            filtered_events = [e for e in filtered_events if e.event_type in event_types]
        
        filtered_events.sort(key=lambda e: e.timestamp, reverse=True)
        return filtered_events


class AuditLogger:
    """Main audit logging system."""
    
    def __init__(self, storage: AuditStorage):
        self.storage = storage
        self.logger = logging.getLogger(__name__)
    
    def log_train_update(self, train: Train, user_id: Optional[str] = None,
                        session_id: Optional[str] = None,
                        controller_id: Optional[str] = None) -> str:
        """Log a train status update."""
        event = AuditEvent(
            id=f"train_update_{int(datetime.now().timestamp())}",
            event_type=AuditEventType.TRAIN_UPDATE,
            severity=AuditSeverity.MEDIUM,
            timestamp=datetime.now(),
            user_id=user_id,
            session_id=session_id,
            controller_id=controller_id,
            section_id=train.current_section,
            description=f"Train {train.number} status updated to {train.status}",
            details={
                "train_id": train.id,
                "train_number": train.number,
                "status": train.status.value,
                "current_station": train.current_station,
                "current_section": train.current_section,
                "delay_minutes": train.delay_minutes,
                "delay_reason": train.delay_reason
            },
            affected_entities=[train.id]
        )
        
        self.storage.store_event(event)
        return event.id
    
    def log_optimization_run(self, result: OptimizationResult, 
                           controller_id: Optional[str] = None,
                           section_id: Optional[str] = None) -> str:
        """Log an optimization run."""
        event = AuditEvent(
            id=f"optimization_{int(datetime.now().timestamp())}",
            event_type=AuditEventType.OPTIMIZATION_RUN,
            severity=AuditSeverity.HIGH,
            timestamp=datetime.now(),
            user_id=None,
            session_id=None,
            controller_id=controller_id,
            section_id=section_id,
            description=f"Optimization run completed with {len(result.recommendations)} recommendations",
            details={
                "solution_id": result.solution_id,
                "algorithm_used": result.algorithm_used,
                "objective_value": result.objective_value,
                "conflicts_resolved": result.conflicts_resolved,
                "total_delay_minutes": result.total_delay_minutes,
                "throughput_trains_per_hour": result.throughput_trains_per_hour,
                "execution_time_ms": result.execution_time_ms,
                "recommendations_count": len(result.recommendations)
            },
            affected_entities=[rec.get('train_id') for rec in result.recommendations if 'train_id' in rec],
            outcome="success" if result.conflicts_resolved > 0 else "no_conflicts",
            execution_time_ms=result.execution_time_ms
        )
        
        self.storage.store_event(event)
        return event.id
    
    def log_decision_made(self, recommendation_id: str, decision: str,
                         user_id: Optional[str] = None,
                         controller_id: Optional[str] = None,
                         feedback: Optional[str] = None) -> str:
        """Log a controller decision."""
        event = AuditEvent(
            id=f"decision_{int(datetime.now().timestamp())}",
            event_type=AuditEventType.DECISION_MADE,
            severity=AuditSeverity.MEDIUM,
            timestamp=datetime.now(),
            user_id=user_id,
            session_id=None,
            controller_id=controller_id,
            section_id=None,
            description=f"Controller decision: {decision} for recommendation {recommendation_id}",
            details={
                "recommendation_id": recommendation_id,
                "decision": decision,
                "feedback": feedback
            },
            affected_entities=[recommendation_id],
            outcome=decision
        )
        
        self.storage.store_event(event)
        return event.id
    
    def log_conflict_detected(self, conflict_id: str, conflict_type: str,
                            trains_involved: List[str], location: str,
                            severity: str, description: str) -> str:
        """Log a detected conflict."""
        audit_severity = {
            "low": AuditSeverity.LOW,
            "medium": AuditSeverity.MEDIUM,
            "high": AuditSeverity.HIGH,
            "critical": AuditSeverity.CRITICAL
        }.get(severity, AuditSeverity.MEDIUM)
        
        event = AuditEvent(
            id=f"conflict_detected_{int(datetime.now().timestamp())}",
            event_type=AuditEventType.CONFLICT_DETECTED,
            severity=audit_severity,
            timestamp=datetime.now(),
            user_id=None,
            session_id=None,
            controller_id=None,
            section_id=None,
            description=f"Conflict detected: {description}",
            details={
                "conflict_id": conflict_id,
                "conflict_type": conflict_type,
                "trains_involved": trains_involved,
                "location": location,
                "severity": severity
            },
            affected_entities=trains_involved
        )
        
        self.storage.store_event(event)
        return event.id
    
    def log_conflict_resolved(self, conflict_id: str, resolution: str,
                            trains_involved: List[str], 
                            resolution_time_minutes: float) -> str:
        """Log a resolved conflict."""
        event = AuditEvent(
            id=f"conflict_resolved_{int(datetime.now().timestamp())}",
            event_type=AuditEventType.CONFLICT_RESOLVED,
            severity=AuditSeverity.MEDIUM,
            timestamp=datetime.now(),
            user_id=None,
            session_id=None,
            controller_id=None,
            section_id=None,
            description=f"Conflict {conflict_id} resolved: {resolution}",
            details={
                "conflict_id": conflict_id,
                "resolution": resolution,
                "trains_involved": trains_involved,
                "resolution_time_minutes": resolution_time_minutes
            },
            affected_entities=trains_involved,
            outcome="resolved"
        )
        
        self.storage.store_event(event)
        return event.id
    
    def log_scenario_execution(self, scenario_id: str, scenario_name: str,
                             duration_hours: float, result_summary: Dict[str, Any]) -> str:
        """Log a scenario execution."""
        event = AuditEvent(
            id=f"scenario_{int(datetime.now().timestamp())}",
            event_type=AuditEventType.SCENARIO_EXECUTED,
            severity=AuditSeverity.LOW,
            timestamp=datetime.now(),
            user_id=None,
            session_id=None,
            controller_id=None,
            section_id=None,
            description=f"Scenario '{scenario_name}' executed",
            details={
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "duration_hours": duration_hours,
                "result_summary": result_summary
            },
            affected_entities=[],
            outcome="completed"
        )
        
        self.storage.store_event(event)
        return event.id
    
    def log_system_alert(self, alert_type: str, message: str,
                        severity: AuditSeverity = AuditSeverity.MEDIUM,
                        affected_entities: Optional[List[str]] = None) -> str:
        """Log a system alert."""
        event = AuditEvent(
            id=f"alert_{int(datetime.now().timestamp())}",
            event_type=AuditEventType.SYSTEM_ALERT,
            severity=severity,
            timestamp=datetime.now(),
            user_id=None,
            session_id=None,
            controller_id=None,
            section_id=None,
            description=f"System alert: {message}",
            details={
                "alert_type": alert_type,
                "message": message
            },
            affected_entities=affected_entities or []
        )
        
        self.storage.store_event(event)
        return event.id
    
    def log_api_call(self, endpoint: str, method: str, user_id: Optional[str] = None,
                    response_code: int = 200, execution_time_ms: Optional[float] = None) -> str:
        """Log an API call."""
        severity = AuditSeverity.LOW if response_code < 400 else AuditSeverity.MEDIUM
        
        event = AuditEvent(
            id=f"api_call_{int(datetime.now().timestamp())}",
            event_type=AuditEventType.API_CALL,
            severity=severity,
            timestamp=datetime.now(),
            user_id=user_id,
            session_id=None,
            controller_id=None,
            section_id=None,
            description=f"API call: {method} {endpoint}",
            details={
                "endpoint": endpoint,
                "method": method,
                "response_code": response_code,
                "execution_time_ms": execution_time_ms
            },
            affected_entities=[],
            outcome="success" if response_code < 400 else "error",
            execution_time_ms=execution_time_ms
        )
        
        self.storage.store_event(event)
        return event.id
    
    def get_audit_trail(self, entity_id: str, hours: int = 24) -> List[AuditEvent]:
        """Get complete audit trail for an entity."""
        return self.storage.get_events_by_entity(entity_id, hours=hours)
    
    def get_performance_audit(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Get performance-related audit events for analysis."""
        events = self.storage.get_events(
            {'event_type': AuditEventType.OPTIMIZATION_RUN},
            start_time, end_time
        )
        
        if not events:
            return {"message": "No optimization events found in the specified time range"}
        
        # Calculate performance metrics
        total_optimizations = len(events)
        successful_optimizations = len([e for e in events if e.outcome == "success"])
        avg_execution_time = sum(e.execution_time_ms for e in events if e.execution_time_ms) / total_optimizations
        
        total_conflicts_resolved = sum(e.details.get('conflicts_resolved', 0) for e in events)
        total_delay_reduction = sum(e.details.get('total_delay_minutes', 0) for e in events)
        
        return {
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            },
            "optimization_metrics": {
                "total_optimizations": total_optimizations,
                "successful_optimizations": successful_optimizations,
                "success_rate": (successful_optimizations / total_optimizations) * 100,
                "average_execution_time_ms": avg_execution_time,
                "total_conflicts_resolved": total_conflicts_resolved,
                "total_delay_reduction_minutes": total_delay_reduction
            },
            "events": [
                {
                    "id": e.id,
                    "timestamp": e.timestamp.isoformat(),
                    "outcome": e.outcome,
                    "execution_time_ms": e.execution_time_ms,
                    "conflicts_resolved": e.details.get('conflicts_resolved', 0),
                    "delay_reduction": e.details.get('total_delay_minutes', 0)
                }
                for e in events
            ]
        }
    
    def export_audit_data(self, start_time: datetime, end_time: datetime, 
                         format: str = "json") -> str:
        """Export audit data in specified format."""
        events = self.storage.get_events({}, start_time, end_time, limit=10000)
        
        if format == "json":
            return json.dumps([
                {
                    "id": e.id,
                    "event_type": e.event_type.value,
                    "severity": e.severity.value,
                    "timestamp": e.timestamp.isoformat(),
                    "user_id": e.user_id,
                    "controller_id": e.controller_id,
                    "section_id": e.section_id,
                    "description": e.description,
                    "details": e.details,
                    "affected_entities": e.affected_entities,
                    "outcome": e.outcome,
                    "execution_time_ms": e.execution_time_ms,
                    "error_message": e.error_message
                }
                for e in events
            ], indent=2)
        else:
            raise ValueError(f"Unsupported export format: {format}")


# Global audit logger instance
audit_logger = AuditLogger(InMemoryAuditStorage())
