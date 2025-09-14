"""
Real-time decision support engine for railway traffic controllers.
Provides intelligent recommendations for train precedence and conflict resolution.
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import asyncio
import logging
from dataclasses import dataclass
from enum import Enum

from ..models.railway_models import (
    Train, TrackSection, Station, Signal, Conflict, OptimizationResult,
    TrainType, TrainPriority, TrainStatus, SectionController
)
from ..optimization.constraints import ConstraintManager, ConstraintViolation
from ..optimization.optimizer import RailwayOptimizer


class DecisionType(str, Enum):
    """Types of decisions the system can make."""
    PRECEDENCE = "precedence"
    DELAY = "delay"
    REROUTE = "reroute"
    HOLD = "hold"
    PLATFORM_CHANGE = "platform_change"
    SIGNAL_CHANGE = "signal_change"


class DecisionUrgency(str, Enum):
    """Urgency levels for decisions."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class DecisionRecommendation:
    """A decision recommendation for the traffic controller."""
    id: str
    decision_type: DecisionType
    urgency: DecisionUrgency
    description: str
    trains_affected: List[str]
    location: str
    confidence_score: float  # 0.0 to 1.0
    expected_impact: Dict[str, Any]
    alternatives: List[Dict[str, Any]]
    reasoning: str
    timestamp: datetime
    expires_at: Optional[datetime] = None
    controller_override: bool = False


class DecisionEngine:
    """Main decision support engine for real-time traffic management."""
    
    def __init__(self, update_interval_seconds: int = 30):
        self.update_interval = update_interval_seconds
        self.constraint_manager = ConstraintManager()
        self.optimizer = RailwayOptimizer()
        self.logger = logging.getLogger(__name__)
        
        # Decision history for learning and improvement
        self.decision_history: List[DecisionRecommendation] = []
        self.controller_feedback: Dict[str, Any] = {}
        
    async def start_monitoring(self, controller: SectionController):
        """Start real-time monitoring for a section controller."""
        self.logger.info(f"Starting decision support for controller {controller.id}")
        
        while True:
            try:
                # Get current state
                current_state = await self._get_current_state(controller)
                
                # Analyze and generate recommendations
                recommendations = await self._analyze_and_recommend(current_state)
                
                # Update controller with recommendations
                await self._update_controller(controller, recommendations)
                
                # Wait for next update
                await asyncio.sleep(self.update_interval)
                
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(5)  # Short delay before retry
    
    async def _get_current_state(self, controller: SectionController) -> Dict[str, Any]:
        """Get current state of the railway section."""
        # This would typically fetch from real-time data sources
        # For now, we'll simulate the data structure
        return {
            'controller': controller,
            'trains': [],  # Would be populated from real data
            'tracks': [],  # Would be populated from real data
            'stations': [],  # Would be populated from real data
            'signals': [],  # Would be populated from real data
            'timestamp': datetime.now()
        }
    
    async def _analyze_and_recommend(self, state: Dict[str, Any]) -> List[DecisionRecommendation]:
        """Analyze current state and generate recommendations."""
        recommendations = []
        
        trains = state['trains']
        tracks = state['tracks']
        stations = state['stations']
        signals = state['signals']
        
        if not trains:
            return recommendations
        
        # Check for constraint violations
        violations = self.constraint_manager.check_all_constraints(trains, tracks, stations, signals)
        
        # Generate recommendations for each violation
        for violation in violations:
            recommendation = await self._generate_recommendation(violation, state)
            if recommendation:
                recommendations.append(recommendation)
        
        # Check for optimization opportunities
        optimization_recs = await self._check_optimization_opportunities(state)
        recommendations.extend(optimization_recs)
        
        # Sort by urgency and confidence
        recommendations.sort(key=lambda r: (r.urgency.value, -r.confidence_score), reverse=True)
        
        return recommendations
    
    async def _generate_recommendation(self, violation: ConstraintViolation, 
                                     state: Dict[str, Any]) -> Optional[DecisionRecommendation]:
        """Generate a specific recommendation for a constraint violation."""
        
        if violation.constraint_type == "headway":
            return DecisionRecommendation(
                id=f"rec_{len(self.decision_history) + 1}",
                decision_type=DecisionType.DELAY,
                urgency=DecisionUrgency.CRITICAL if violation.severity == "critical" else DecisionUrgency.HIGH,
                description=f"Delay train to maintain safe headway: {violation.description}",
                trains_affected=violation.trains_involved,
                location=violation.location,
                confidence_score=0.9,
                expected_impact={
                    'delay_minutes': 5,
                    'safety_improvement': 'high',
                    'throughput_impact': 'low'
                },
                alternatives=[
                    {'type': 'reroute', 'description': 'Reroute one of the trains'},
                    {'type': 'platform_change', 'description': 'Change platform assignment'}
                ],
                reasoning=violation.suggested_resolution or "Maintain minimum safe headway",
                timestamp=datetime.now(),
                expires_at=datetime.now() + timedelta(minutes=10)
            )
        
        elif violation.constraint_type == "precedence":
            return DecisionRecommendation(
                id=f"rec_{len(self.decision_history) + 1}",
                decision_type=DecisionType.PRECEDENCE,
                urgency=DecisionUrgency.MEDIUM,
                description=f"Adjust train precedence: {violation.description}",
                trains_affected=violation.trains_involved,
                location=violation.location,
                confidence_score=0.8,
                expected_impact={
                    'delay_minutes': 3,
                    'priority_compliance': 'high',
                    'throughput_impact': 'minimal'
                },
                alternatives=[
                    {'type': 'delay', 'description': 'Delay lower priority train'},
                    {'type': 'reroute', 'description': 'Reroute lower priority train'}
                ],
                reasoning="Higher priority trains should have precedence",
                timestamp=datetime.now(),
                expires_at=datetime.now() + timedelta(minutes=15)
            )
        
        elif violation.constraint_type == "track_capacity":
            return DecisionRecommendation(
                id=f"rec_{len(self.decision_history) + 1}",
                decision_type=DecisionType.REROUTE,
                urgency=DecisionUrgency.HIGH,
                description=f"Track capacity exceeded: {violation.description}",
                trains_affected=violation.trains_involved,
                location=violation.location,
                confidence_score=0.85,
                expected_impact={
                    'delay_minutes': 8,
                    'capacity_utilization': 'improved',
                    'throughput_impact': 'medium'
                },
                alternatives=[
                    {'type': 'delay', 'description': 'Delay some trains'},
                    {'type': 'hold', 'description': 'Hold trains at previous station'}
                ],
                reasoning="Track capacity must not be exceeded for safety",
                timestamp=datetime.now(),
                expires_at=datetime.now() + timedelta(minutes=5)
            )
        
        return None
    
    async def _check_optimization_opportunities(self, state: Dict[str, Any]) -> List[DecisionRecommendation]:
        """Check for optimization opportunities beyond constraint violations."""
        recommendations = []
        
        trains = state['trains']
        tracks = state['tracks']
        stations = state['stations']
        signals = state['signals']
        
        if len(trains) < 2:
            return recommendations
        
        # Check for potential conflicts that haven't occurred yet
        potential_conflicts = await self._identify_potential_conflicts(trains, tracks)
        
        for conflict in potential_conflicts:
            recommendation = DecisionRecommendation(
                id=f"rec_{len(self.decision_history) + 1}",
                decision_type=DecisionType.PRECEDENCE,
                urgency=DecisionUrgency.LOW,
                description=f"Preventive action: {conflict['description']}",
                trains_affected=conflict['trains'],
                location=conflict['location'],
                confidence_score=0.7,
                expected_impact={
                    'delay_minutes': 2,
                    'conflict_prevention': 'high',
                    'throughput_impact': 'minimal'
                },
                alternatives=[
                    {'type': 'monitor', 'description': 'Continue monitoring'},
                    {'type': 'delay', 'description': 'Minor delay to prevent conflict'}
                ],
                reasoning="Preventive action to avoid future conflicts",
                timestamp=datetime.now(),
                expires_at=datetime.now() + timedelta(minutes=20)
            )
            recommendations.append(recommendation)
        
        return recommendations
    
    async def _identify_potential_conflicts(self, trains: List[Train], 
                                          tracks: List[TrackSection]) -> List[Dict[str, Any]]:
        """Identify potential conflicts before they occur."""
        potential_conflicts = []
        
        # Check for trains that will meet at the same location
        for i, train1 in enumerate(trains):
            for j, train2 in enumerate(trains[i+1:], i+1):
                if train1.route and train2.route:
                    # Find common locations in their routes
                    common_locations = set(train1.route) & set(train2.route)
                    
                    for location in common_locations:
                        # Estimate arrival times
                        time1 = self._estimate_arrival_time(train1, location)
                        time2 = self._estimate_arrival_time(train2, location)
                        
                        # If arrival times are close (within 10 minutes), potential conflict
                        if abs((time1 - time2).total_seconds()) < 600:  # 10 minutes
                            potential_conflicts.append({
                                'trains': [train1.id, train2.id],
                                'location': location,
                                'description': f"Trains {train1.number} and {train2.number} may conflict at {location}",
                                'estimated_time': min(time1, time2)
                            })
        
        return potential_conflicts
    
    def _estimate_arrival_time(self, train: Train, location: str) -> datetime:
        """Estimate when a train will arrive at a given location."""
        # Simple estimation based on current position and speed
        # In a real system, this would use more sophisticated algorithms
        
        if train.current_station == location:
            return datetime.now()
        
        # Find location in route
        if location in train.route:
            current_index = train.route.index(train.current_station) if train.current_station in train.route else 0
            target_index = train.route.index(location)
            
            if target_index > current_index:
                # Estimate travel time (simplified)
                distance = abs(target_index - current_index) * 50  # Assume 50km between stations
                travel_time = distance / max(train.speed_kmh, 30)  # hours
                return datetime.now() + timedelta(hours=travel_time)
        
        return datetime.now() + timedelta(hours=1)  # Default fallback
    
    async def _update_controller(self, controller: SectionController, 
                               recommendations: List[DecisionRecommendation]):
        """Update the controller with new recommendations."""
        # Store recommendations in history
        self.decision_history.extend(recommendations)
        
        # In a real system, this would send recommendations to the controller interface
        self.logger.info(f"Generated {len(recommendations)} recommendations for controller {controller.id}")
        
        for rec in recommendations:
            self.logger.info(f"Recommendation: {rec.description} (Urgency: {rec.urgency}, Confidence: {rec.confidence_score})")
    
    def get_recommendations_for_controller(self, controller_id: str, 
                                         limit: int = 10) -> List[DecisionRecommendation]:
        """Get recent recommendations for a specific controller."""
        recent_recs = [rec for rec in self.decision_history 
                      if rec.expires_at is None or rec.expires_at > datetime.now()]
        
        # Filter by controller's section (simplified)
        return recent_recs[-limit:]
    
    def record_controller_decision(self, recommendation_id: str, 
                                 decision: str, feedback: Optional[str] = None):
        """Record a controller's decision on a recommendation."""
        self.controller_feedback[recommendation_id] = {
            'decision': decision,
            'feedback': feedback,
            'timestamp': datetime.now()
        }
        
        # Update recommendation with controller override
        for rec in self.decision_history:
            if rec.id == recommendation_id:
                rec.controller_override = True
                break
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the decision support system."""
        total_recommendations = len(self.decision_history)
        accepted_recommendations = len([rec for rec in self.decision_history 
                                      if rec.id in self.controller_feedback 
                                      and self.controller_feedback[rec.id]['decision'] == 'accepted'])
        
        acceptance_rate = accepted_recommendations / total_recommendations if total_recommendations > 0 else 0
        
        return {
            'total_recommendations': total_recommendations,
            'accepted_recommendations': accepted_recommendations,
            'acceptance_rate': acceptance_rate,
            'average_confidence': sum(rec.confidence_score for rec in self.decision_history) / total_recommendations if total_recommendations > 0 else 0,
            'recommendations_by_type': self._count_recommendations_by_type(),
            'recommendations_by_urgency': self._count_recommendations_by_urgency()
        }
    
    def _count_recommendations_by_type(self) -> Dict[str, int]:
        """Count recommendations by type."""
        counts = {}
        for rec in self.decision_history:
            counts[rec.decision_type.value] = counts.get(rec.decision_type.value, 0) + 1
        return counts
    
    def _count_recommendations_by_urgency(self) -> Dict[str, int]:
        """Count recommendations by urgency."""
        counts = {}
        for rec in self.decision_history:
            counts[rec.urgency.value] = counts.get(rec.urgency.value, 0) + 1
        return counts

