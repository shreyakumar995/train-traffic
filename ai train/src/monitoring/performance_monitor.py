"""
Performance monitoring and KPI tracking system for railway traffic management.
Provides real-time metrics, trend analysis, and performance dashboards.
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import asyncio
import logging
import numpy as np
from collections import defaultdict, deque

from ..models.railway_models import (
    Train, TrackSection, Station, PerformanceMetrics, OptimizationResult
)
from .audit_system import audit_logger


@dataclass
class KPIMetric:
    """Key Performance Indicator metric."""
    name: str
    value: float
    unit: str
    target: Optional[float] = None
    threshold_warning: Optional[float] = None
    threshold_critical: Optional[float] = None
    trend: str = "stable"  # "improving", "stable", "declining"
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


@dataclass
class PerformanceAlert:
    """Performance alert."""
    id: str
    metric_name: str
    severity: str  # "warning", "critical"
    message: str
    current_value: float
    threshold_value: float
    timestamp: datetime
    acknowledged: bool = False


class PerformanceMonitor:
    """Main performance monitoring system."""
    
    def __init__(self, update_interval_seconds: int = 60):
        self.update_interval = update_interval_seconds
        self.logger = logging.getLogger(__name__)
        
        # Performance data storage
        self.metrics_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1440))  # 24 hours at 1-minute intervals
        self.current_metrics: Dict[str, KPIMetric] = {}
        self.alerts: List[PerformanceAlert] = []
        
        # Performance thresholds
        self.thresholds = {
            "on_time_percentage": {"warning": 85.0, "critical": 80.0, "target": 95.0},
            "average_delay_minutes": {"warning": 15.0, "critical": 25.0, "target": 5.0},
            "throughput_trains_per_hour": {"warning": 20.0, "critical": 15.0, "target": 30.0},
            "conflict_resolution_rate": {"warning": 80.0, "critical": 70.0, "target": 95.0},
            "track_utilization": {"warning": 90.0, "critical": 95.0, "target": 85.0},
            "station_utilization": {"warning": 85.0, "critical": 90.0, "target": 80.0}
        }
        
        # Monitoring tasks
        self.monitoring_tasks: List[asyncio.Task] = []
        self.is_running = False
    
    async def start_monitoring(self):
        """Start the performance monitoring system."""
        if self.is_running:
            return
        
        self.is_running = True
        self.logger.info("Starting performance monitoring system")
        
        # Start monitoring tasks
        self.monitoring_tasks = [
            asyncio.create_task(self._monitor_loop()),
            asyncio.create_task(self._alert_check_loop()),
            asyncio.create_task(self._metrics_cleanup_loop())
        ]
        
        await asyncio.gather(*self.monitoring_tasks, return_exceptions=True)
    
    async def stop_monitoring(self):
        """Stop the performance monitoring system."""
        self.is_running = False
        
        for task in self.monitoring_tasks:
            task.cancel()
        
        self.logger.info("Performance monitoring system stopped")
    
    async def _monitor_loop(self):
        """Main monitoring loop."""
        while self.is_running:
            try:
                await self._collect_metrics()
                await asyncio.sleep(self.update_interval)
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(5)
    
    async def _alert_check_loop(self):
        """Alert checking loop."""
        while self.is_running:
            try:
                await self._check_alerts()
                await asyncio.sleep(30)  # Check alerts every 30 seconds
            except Exception as e:
                self.logger.error(f"Error in alert check loop: {e}")
                await asyncio.sleep(5)
    
    async def _metrics_cleanup_loop(self):
        """Metrics cleanup loop."""
        while self.is_running:
            try:
                await self._cleanup_old_metrics()
                await asyncio.sleep(3600)  # Cleanup every hour
            except Exception as e:
                self.logger.error(f"Error in metrics cleanup loop: {e}")
                await asyncio.sleep(300)
    
    async def _collect_metrics(self):
        """Collect current performance metrics."""
        # In a real system, this would fetch from actual data sources
        # For now, we'll simulate metric collection
        
        current_time = datetime.now()
        
        # Simulate metric collection
        metrics_data = {
            "on_time_percentage": 87.5 + np.random.normal(0, 2),
            "average_delay_minutes": 12.3 + np.random.normal(0, 1),
            "throughput_trains_per_hour": 24.7 + np.random.normal(0, 1),
            "conflict_resolution_rate": 89.2 + np.random.normal(0, 2),
            "track_utilization": 78.5 + np.random.normal(0, 3),
            "station_utilization": 82.1 + np.random.normal(0, 2)
        }
        
        for metric_name, value in metrics_data.items():
            # Create KPI metric
            threshold_config = self.thresholds.get(metric_name, {})
            metric = KPIMetric(
                name=metric_name,
                value=round(value, 2),
                unit=self._get_metric_unit(metric_name),
                target=threshold_config.get("target"),
                threshold_warning=threshold_config.get("warning"),
                threshold_critical=threshold_config.get("critical"),
                trend=self._calculate_trend(metric_name, value),
                timestamp=current_time
            )
            
            # Store current metric
            self.current_metrics[metric_name] = metric
            
            # Add to history
            self.metrics_history[metric_name].append(metric)
    
    def _get_metric_unit(self, metric_name: str) -> str:
        """Get the unit for a metric."""
        units = {
            "on_time_percentage": "%",
            "average_delay_minutes": "min",
            "throughput_trains_per_hour": "trains/hr",
            "conflict_resolution_rate": "%",
            "track_utilization": "%",
            "station_utilization": "%"
        }
        return units.get(metric_name, "")
    
    def _calculate_trend(self, metric_name: str, current_value: float) -> str:
        """Calculate trend for a metric."""
        history = self.metrics_history[metric_name]
        
        if len(history) < 5:
            return "stable"
        
        # Get last 5 values
        recent_values = [m.value for m in list(history)[-5:]]
        
        # Calculate trend
        if len(recent_values) >= 2:
            trend_slope = np.polyfit(range(len(recent_values)), recent_values, 1)[0]
            
            if trend_slope > 0.1:
                return "improving"
            elif trend_slope < -0.1:
                return "declining"
            else:
                return "stable"
        
        return "stable"
    
    async def _check_alerts(self):
        """Check for performance alerts."""
        for metric_name, metric in self.current_metrics.items():
            threshold_config = self.thresholds.get(metric_name, {})
            
            # Check critical threshold
            critical_threshold = threshold_config.get("critical")
            if critical_threshold is not None:
                if self._should_alert(metric_name, metric.value, critical_threshold, "critical"):
                    await self._create_alert(metric_name, "critical", metric.value, critical_threshold)
            
            # Check warning threshold
            warning_threshold = threshold_config.get("warning")
            if warning_threshold is not None:
                if self._should_alert(metric_name, metric.value, warning_threshold, "warning"):
                    await self._create_alert(metric_name, "warning", metric.value, warning_threshold)
    
    def _should_alert(self, metric_name: str, current_value: float, 
                     threshold: float, severity: str) -> bool:
        """Check if an alert should be created."""
        # Check if alert already exists
        existing_alert = next(
            (a for a in self.alerts 
             if a.metric_name == metric_name and a.severity == severity and not a.acknowledged),
            None
        )
        
        if existing_alert:
            return False
        
        # Determine if threshold is exceeded
        # For some metrics, lower is better (delays), for others higher is better (on-time %)
        if metric_name in ["average_delay_minutes"]:
            return current_value > threshold
        else:
            return current_value < threshold
    
    async def _create_alert(self, metric_name: str, severity: str, 
                          current_value: float, threshold_value: float):
        """Create a performance alert."""
        alert_id = f"alert_{metric_name}_{int(datetime.now().timestamp())}"
        
        message = self._generate_alert_message(metric_name, severity, current_value, threshold_value)
        
        alert = PerformanceAlert(
            id=alert_id,
            metric_name=metric_name,
            severity=severity,
            message=message,
            current_value=current_value,
            threshold_value=threshold_value,
            timestamp=datetime.now()
        )
        
        self.alerts.append(alert)
        
        # Log alert
        from .audit_system import AuditSeverity
        audit_severity = AuditSeverity.HIGH if severity == "critical" else AuditSeverity.MEDIUM
        audit_logger.log_system_alert(
            alert_type=f"performance_{severity}",
            message=message,
            severity=audit_severity
        )
        
        self.logger.warning(f"Performance alert: {message}")
    
    def _generate_alert_message(self, metric_name: str, severity: str, 
                              current_value: float, threshold_value: float) -> str:
        """Generate alert message."""
        metric_display_name = metric_name.replace("_", " ").title()
        
        if metric_name in ["average_delay_minutes"]:
            return f"{metric_display_name} is {current_value:.1f} (threshold: {threshold_value:.1f}) - {severity.upper()} level exceeded"
        else:
            return f"{metric_display_name} is {current_value:.1f}% (threshold: {threshold_value:.1f}%) - {severity.upper()} level exceeded"
    
    async def _cleanup_old_metrics(self):
        """Cleanup old metrics and alerts."""
        # Remove old alerts (older than 24 hours)
        cutoff_time = datetime.now() - timedelta(hours=24)
        self.alerts = [a for a in self.alerts if a.timestamp > cutoff_time]
        
        # Metrics history is automatically limited by deque maxlen
        self.logger.info("Cleaned up old metrics and alerts")
    
    def get_current_metrics(self) -> Dict[str, KPIMetric]:
        """Get current performance metrics."""
        return self.current_metrics.copy()
    
    def get_metric_history(self, metric_name: str, hours: int = 24) -> List[KPIMetric]:
        """Get metric history for a specific metric."""
        history = self.metrics_history.get(metric_name, deque())
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [m for m in history if m.timestamp > cutoff_time]
    
    def get_performance_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get performance summary for the specified time period."""
        summary = {
            "time_range_hours": hours,
            "current_metrics": {},
            "trends": {},
            "alerts": {
                "active": len([a for a in self.alerts if not a.acknowledged]),
                "critical": len([a for a in self.alerts if a.severity == "critical" and not a.acknowledged]),
                "warning": len([a for a in self.alerts if a.severity == "warning" and not a.acknowledged])
            }
        }
        
        # Current metrics
        for metric_name, metric in self.current_metrics.items():
            summary["current_metrics"][metric_name] = {
                "value": metric.value,
                "unit": metric.unit,
                "target": metric.target,
                "trend": metric.trend,
                "status": self._get_metric_status(metric)
            }
        
        # Trends
        for metric_name in self.current_metrics.keys():
            history = self.get_metric_history(metric_name, hours)
            if len(history) >= 2:
                summary["trends"][metric_name] = {
                    "change_percent": ((history[-1].value - history[0].value) / history[0].value) * 100,
                    "volatility": self._calculate_volatility([m.value for m in history])
                }
        
        return summary
    
    def _get_metric_status(self, metric: KPIMetric) -> str:
        """Get status of a metric (good, warning, critical)."""
        if metric.threshold_critical is not None:
            if metric.name in ["average_delay_minutes"]:
                if metric.value > metric.threshold_critical:
                    return "critical"
            else:
                if metric.value < metric.threshold_critical:
                    return "critical"
        
        if metric.threshold_warning is not None:
            if metric.name in ["average_delay_minutes"]:
                if metric.value > metric.threshold_warning:
                    return "warning"
            else:
                if metric.value < metric.threshold_warning:
                    return "warning"
        
        return "good"
    
    def _calculate_volatility(self, values: List[float]) -> float:
        """Calculate volatility (standard deviation) of values."""
        if len(values) < 2:
            return 0.0
        return float(np.std(values))
    
    def get_active_alerts(self) -> List[PerformanceAlert]:
        """Get active (unacknowledged) alerts."""
        return [a for a in self.alerts if not a.acknowledged]
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        alert = next((a for a in self.alerts if a.id == alert_id), None)
        if alert:
            alert.acknowledged = True
            return True
        return False
    
    def get_performance_report(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Generate a comprehensive performance report."""
        report = {
            "report_period": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            },
            "executive_summary": {},
            "detailed_metrics": {},
            "trend_analysis": {},
            "recommendations": []
        }
        
        # Calculate summary statistics
        for metric_name in self.current_metrics.keys():
            history = [m for m in self.metrics_history[metric_name] 
                      if start_time <= m.timestamp <= end_time]
            
            if history:
                values = [m.value for m in history]
                report["detailed_metrics"][metric_name] = {
                    "average": float(np.mean(values)),
                    "minimum": float(np.min(values)),
                    "maximum": float(np.max(values)),
                    "standard_deviation": float(np.std(values)),
                    "data_points": len(values)
                }
        
        # Generate recommendations
        report["recommendations"] = self._generate_recommendations()
        
        return report
    
    def _generate_recommendations(self) -> List[str]:
        """Generate performance improvement recommendations."""
        recommendations = []
        
        for metric_name, metric in self.current_metrics.items():
            if metric.trend == "declining":
                if metric_name == "on_time_percentage":
                    recommendations.append("Consider increasing buffer times in schedules to improve punctuality")
                elif metric_name == "average_delay_minutes":
                    recommendations.append("Review and optimize train precedence rules to reduce delays")
                elif metric_name == "throughput_trains_per_hour":
                    recommendations.append("Analyze bottlenecks and consider infrastructure improvements")
                elif metric_name == "conflict_resolution_rate":
                    recommendations.append("Improve conflict detection algorithms and response times")
        
        # Check for high utilization
        track_util = self.current_metrics.get("track_utilization")
        if track_util and track_util.value > 90:
            recommendations.append("High track utilization detected - consider capacity expansion or better scheduling")
        
        station_util = self.current_metrics.get("station_utilization")
        if station_util and station_util.value > 85:
            recommendations.append("High station utilization detected - review platform allocation strategies")
        
        return recommendations


# Global performance monitor instance
performance_monitor = PerformanceMonitor()
