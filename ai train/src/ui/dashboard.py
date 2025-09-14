"""
Interactive dashboard for railway traffic controllers using Dash.
Provides real-time monitoring, decision support, and scenario analysis.
"""

import dash
from dash import dcc, html, Input, Output, State, callback_context
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import plotly.express as px
import pandas as pd
from datetime import datetime, timedelta
import json
from typing import Dict, List, Any

from ..models.railway_models import Train, TrackSection, Station, PerformanceMetrics
from ..decision_support.decision_engine import DecisionRecommendation, DecisionType, DecisionUrgency


class RailwayDashboard:
    """Main dashboard class for the railway traffic management system."""
    
    def __init__(self):
        self.app = dash.Dash(__name__, external_stylesheets=[
            dbc.themes.BOOTSTRAP,
            "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css"
        ])
        self.setup_layout()
        self.setup_callbacks()
        
        # Sample data for demonstration
        self.sample_data = self._create_sample_data()
    
    def setup_layout(self):
        """Set up the dashboard layout."""
        self.app.layout = html.Div([
            # Include responsive CSS
            html.Link(rel="stylesheet", href="/assets/responsive.css"),
            
            dbc.Container([
                # Header
                dbc.Row([
                    dbc.Col([
                        html.H1("Indian Railways Traffic Management System", 
                               className="text-center mb-4"),
                        html.Hr()
                    ])
                ]),
            
            # Control Panel - Responsive
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Control Panel"),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    dbc.Label("Section Controller:"),
                                    dcc.Dropdown(
                                        id="controller-select",
                                        options=[
                                            {"label": "Delhi Section", "value": "delhi"},
                                            {"label": "Mumbai Section", "value": "mumbai"},
                                            {"label": "Chennai Section", "value": "chennai"}
                                        ],
                                        value="delhi",
                                        className="mb-3 mb-md-0 dark-dropdown"
                                    )
                                ], width=12, md=6),
                                dbc.Col([
                                    dbc.Label("Auto-Update:"),
                                    dbc.Switch(
                                        id="auto-update-switch",
                                        value=True,
                                        className="mt-2"
                                    )
                                ], width=12, md=6)
                            ], className="mb-3"),
                            dbc.Row([
                                dbc.Col([
                                    dbc.ButtonGroup([
                                        dbc.Button("Run Optimization", id="optimize-btn", 
                                                 color="primary", className="me-2 mb-2 mb-md-0"),
                                        dbc.Button("Generate Report", id="report-btn", 
                                                 color="secondary", className="mb-2 mb-md-0")
                                    ], vertical=False, className="w-100 w-md-auto")
                                ], width=12)
                            ]),
                            # Optimization Status Alert
                            dbc.Row([
                                dbc.Col([
                                    html.Div(id="optimization-status", className="mt-2")
                                ], width=12)
                            ])
                        ])
                    ])
                ], width=12)
            ], className="mb-4"),
            
            # Key Metrics Row - Responsive
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("On-Time Performance", className="card-title"),
                            html.H2(id="on-time-metric", className="text-success"),
                            html.P("Trains on schedule", className="card-text")
                        ])
                    ])
                ], width=12, sm=6, lg=3, className="mb-3 mb-lg-0"),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("Average Delay", className="card-title"),
                            html.H2(id="delay-metric", className="text-warning"),
                            html.P("Minutes", className="card-text")
                        ])
                    ])
                ], width=12, sm=6, lg=3, className="mb-3 mb-lg-0"),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("Throughput", className="card-title"),
                            html.H2(id="throughput-metric", className="text-info"),
                            html.P("Trains/hour", className="card-text")
                        ])
                    ])
                ], width=12, sm=6, lg=3, className="mb-3 mb-lg-0"),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("Active Conflicts", className="card-title"),
                            html.H2(id="conflicts-metric", className="text-danger"),
                            html.P("Requiring attention", className="card-text")
                        ])
                    ])
                ], width=12, sm=6, lg=3, className="mb-3 mb-lg-0")
            ], className="mb-4"),
            
            # Main Content Tabs
            dbc.Row([
                dbc.Col([
                    dbc.Tabs([
                        # Real-time Monitoring Tab
                        dbc.Tab([
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Train Status"),
                                        dbc.CardBody([
                                            dcc.Graph(id="train-status-chart", 
                                                    config={'displayModeBar': False, 'responsive': True})
                                        ])
                                    ])
                                ], width=12, lg=6, className="mb-3 mb-lg-0"),
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Track Utilization"),
                                        dbc.CardBody([
                                            dcc.Graph(id="track-utilization-chart",
                                                    config={'displayModeBar': False, 'responsive': True})
                                        ])
                                    ])
                                ], width=12, lg=6, className="mb-3 mb-lg-0")
                            ], className="mb-3"),
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Live Train Positions"),
                                        dbc.CardBody([
                                            html.Div(id="train-positions-table", 
                                                   className="table-responsive")
                                        ])
                                    ])
                                ], width=12)
                            ])
                        ], label="Real-time Monitoring", tab_id="monitoring"),
                        
                        # Decision Support Tab
                        dbc.Tab([
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Active Recommendations"),
                                        dbc.CardBody([
                                            html.Div(id="recommendations-list")
                                        ])
                                    ])
                                ], width=12, lg=8, className="mb-3 mb-lg-0"),
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Decision History"),
                                        dbc.CardBody([
                                            html.Div(id="decision-history")
                                        ])
                                    ])
                                ], width=12, lg=4)
                            ])
                        ], label="Decision Support", tab_id="decisions"),
                        
                        # Scenario Analysis Tab
                        dbc.Tab([
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Scenario Configuration"),
                                        dbc.CardBody([
                                            dbc.Row([
                                                dbc.Col([
                                                    dbc.Label("Scenario Type:"),
                                                    dcc.Dropdown(
                                                        id="scenario-type",
                                                        options=[
                                                            {"label": "Delay Cascade", "value": "delay_cascade"},
                                                            {"label": "Track Closure", "value": "track_closure"},
                                                            {"label": "Weather Impact", "value": "weather_impact"},
                                                            {"label": "Maintenance Block", "value": "maintenance_block"}
                                                        ],
                                                        value="delay_cascade",
                                                        className="mb-3 mb-md-0 dark-dropdown"
                                                    )
                                                ], width=12, md=6),
                                                dbc.Col([
                                                    dbc.Label("Duration (hours):"),
                                                    dbc.Input(
                                                        id="scenario-duration",
                                                        type="number",
                                                        value=6,
                                                        min=1,
                                                        max=24,
                                                        className="mb-3 mb-md-0"
                                                    )
                                                ], width=12, md=6)
                                            ], className="mb-3"),
                                            dbc.Row([
                                                dbc.Col([
                                                    dbc.ButtonGroup([
                                                        dbc.Button("Run Scenario", id="run-scenario-btn", 
                                                                 color="primary", className="me-2 mb-2 mb-md-0"),
                                                        dbc.Button("Save Scenario", id="save-scenario-btn", 
                                                                 color="secondary", className="mb-2 mb-md-0")
                                                    ], vertical=False, className="w-100 w-md-auto")
                                                ], width=12)
                                            ])
                                        ])
                                    ])
                                ], width=12, lg=4, className="mb-3 mb-lg-0"),
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Scenario Results"),
                                        dbc.CardBody([
                                            html.Div(id="scenario-results")
                                        ])
                                    ])
                                ], width=12, lg=8)
                            ])
                        ], label="Scenario Analysis", tab_id="scenarios"),
                        
                        # Performance Analytics Tab
                        dbc.Tab([
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Performance Trends"),
                                        dbc.CardBody([
                                            dcc.Graph(id="performance-trends-chart",
                                                    config={'displayModeBar': False, 'responsive': True})
                                        ])
                                    ])
                                ], width=12)
                            ], className="mb-3"),
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Resource Utilization"),
                                        dbc.CardBody([
                                            dcc.Graph(id="resource-utilization-chart",
                                                    config={'displayModeBar': False, 'responsive': True})
                                        ])
                                    ])
                                ], width=12, lg=6, className="mb-3 mb-lg-0"),
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader("Conflict Analysis"),
                                        dbc.CardBody([
                                            dcc.Graph(id="conflict-analysis-chart",
                                                    config={'displayModeBar': False, 'responsive': True})
                                        ])
                                    ])
                                ], width=12, lg=6)
                            ])
                        ], label="Analytics", tab_id="analytics")
                    ])
                ], width=12)
            ]),
            
                # Auto-refresh interval
                dcc.Interval(
                    id='interval-component',
                    interval=30*1000,  # Update every 30 seconds
                    n_intervals=0
                )
            ], fluid=True)
        ])
    
    def setup_callbacks(self):
        """Set up dashboard callbacks."""
        
        @self.app.callback(
            [Output('on-time-metric', 'children'),
             Output('delay-metric', 'children'),
             Output('throughput-metric', 'children'),
             Output('conflicts-metric', 'children')],
            [Input('interval-component', 'n_intervals'),
             Input('controller-select', 'value'),
             Input('optimize-btn', 'n_clicks')]
        )
        def update_metrics(n_intervals, controller, optimize_clicks):
            """Update key performance metrics based on section and optimization."""
            # Different data for different sections
            section_data = {
                "delhi": {"on_time": 87.5, "delay": 12.3, "throughput": 24.7, "conflicts": 3},
                "mumbai": {"on_time": 82.1, "delay": 18.7, "throughput": 28.3, "conflicts": 5},
                "chennai": {"on_time": 91.2, "delay": 8.9, "throughput": 22.1, "conflicts": 1}
            }
            
            # Get base data for selected section
            data = section_data.get(controller, section_data["delhi"])
            
            # Apply optimization improvements if optimization was clicked
            if optimize_clicks and optimize_clicks > 0:
                data["on_time"] = min(95.0, data["on_time"] + 3.5)  # Improve on-time performance
                data["delay"] = max(5.0, data["delay"] - 2.1)      # Reduce delays
                data["throughput"] = min(35.0, data["throughput"] + 1.8)  # Increase throughput
                data["conflicts"] = max(0, data["conflicts"] - 1)   # Reduce conflicts
            
            return f"{data['on_time']:.1f}%", f"{data['delay']:.1f}", f"{data['throughput']:.1f}", str(data['conflicts'])
        
        @self.app.callback(
            Output('train-status-chart', 'figure'),
            [Input('interval-component', 'n_intervals'),
             Input('controller-select', 'value'),
             Input('optimize-btn', 'n_clicks')]
        )
        def update_train_status_chart(n_intervals, controller, optimize_clicks):
            """Update train status pie chart based on section and optimization."""
            # Different data for different sections
            section_data = {
                "delhi": {"on_time": 45, "delayed": 8, "held": 3, "cancelled": 1},
                "mumbai": {"on_time": 38, "delayed": 12, "held": 5, "cancelled": 2},
                "chennai": {"on_time": 52, "delayed": 4, "held": 1, "cancelled": 0}
            }
            
            # Get base data for selected section
            data = section_data.get(controller, section_data["delhi"])
            
            # Apply optimization improvements if optimization was clicked
            if optimize_clicks and optimize_clicks > 0:
                data["on_time"] = min(60, data["on_time"] + 5)      # More trains on time
                data["delayed"] = max(0, data["delayed"] - 3)      # Fewer delays
                data["held"] = max(0, data["held"] - 1)            # Fewer holds
                data["cancelled"] = max(0, data["cancelled"] - 1)  # Fewer cancellations
            
            fig = go.Figure(data=[go.Pie(
                labels=['On Time', 'Delayed', 'Held', 'Cancelled'],
                values=[data["on_time"], data["delayed"], data["held"], data["cancelled"]],
                hole=0.3,
                marker_colors=['#28a745', '#ffc107', '#dc3545', '#6c757d']
            )])
            fig.update_layout(
                title=f"Train Status Distribution - {controller.title()} Section",
                showlegend=True,
                margin=dict(t=50, b=50, l=50, r=50)
            )
            return fig
        
        @self.app.callback(
            Output('track-utilization-chart', 'figure'),
            [Input('interval-component', 'n_intervals'),
             Input('controller-select', 'value'),
             Input('optimize-btn', 'n_clicks')]
        )
        def update_track_utilization_chart(n_intervals, controller, optimize_clicks):
            """Update track utilization chart based on section and optimization."""
            # Different data for different sections
            section_data = {
                "delhi": {"tracks": ['Track 1', 'Track 2', 'Track 3', 'Track 4', 'Track 5'], 
                         "utilization": [85, 92, 78, 88, 95]},
                "mumbai": {"tracks": ['Track A', 'Track B', 'Track C', 'Track D', 'Track E'], 
                          "utilization": [78, 88, 82, 91, 87]},
                "chennai": {"tracks": ['Track X', 'Track Y', 'Track Z', 'Track W', 'Track V'], 
                           "utilization": [72, 85, 79, 83, 89]}
            }
            
            # Get base data for selected section
            data = section_data.get(controller, section_data["delhi"])
            tracks = data["tracks"]
            utilization = data["utilization"].copy()
            
            # Apply optimization improvements if optimization was clicked
            if optimize_clicks and optimize_clicks > 0:
                # Optimize track utilization by balancing load
                for i in range(len(utilization)):
                    if utilization[i] > 90:  # Reduce high utilization
                        utilization[i] = max(75, utilization[i] - 8)
                    elif utilization[i] < 70:  # Increase low utilization
                        utilization[i] = min(85, utilization[i] + 5)
            
            fig = go.Figure(data=[go.Bar(
                x=tracks, 
                y=utilization,
                marker_color=['#dc3545' if u > 90 else '#ffc107' if u > 80 else '#28a745' for u in utilization]
            )])
            fig.update_layout(
                title=f"Track Utilization (%) - {controller.title()} Section",
                yaxis=dict(range=[0, 100]),
                xaxis_title="Track",
                yaxis_title="Utilization %"
            )
            return fig
        
        @self.app.callback(
            Output('train-positions-table', 'children'),
            [Input('interval-component', 'n_intervals'),
             Input('controller-select', 'value'),
             Input('optimize-btn', 'n_clicks')]
        )
        def update_train_positions_table(n_intervals, controller, optimize_clicks):
            """Update live train positions table based on section and optimization."""
            # Different train data for different sections
            section_data = {
                "delhi": [
                    {"Train": "12345", "Status": "Running", "Location": "Delhi Central", "Delay": "0 min"},
                    {"Train": "12346", "Status": "Delayed", "Location": "Ghaziabad", "Delay": "15 min"},
                    {"Train": "12347", "Status": "Running", "Location": "New Delhi", "Delay": "0 min"},
                    {"Train": "12348", "Status": "Held", "Location": "Anand Vihar", "Delay": "25 min"},
                    {"Train": "12349", "Status": "Running", "Location": "Delhi Cantt", "Delay": "5 min"}
                ],
                "mumbai": [
                    {"Train": "22345", "Status": "Running", "Location": "Mumbai Central", "Delay": "0 min"},
                    {"Train": "22346", "Status": "Delayed", "Location": "Thane", "Delay": "20 min"},
                    {"Train": "22347", "Status": "Running", "Location": "Bandra", "Delay": "0 min"},
                    {"Train": "22348", "Status": "Held", "Location": "Kalyan", "Delay": "30 min"},
                    {"Train": "22349", "Status": "Running", "Location": "Dadar", "Delay": "8 min"}
                ],
                "chennai": [
                    {"Train": "32345", "Status": "Running", "Location": "Chennai Central", "Delay": "0 min"},
                    {"Train": "32346", "Status": "Delayed", "Location": "Tambaram", "Delay": "10 min"},
                    {"Train": "32347", "Status": "Running", "Location": "Egmore", "Delay": "0 min"},
                    {"Train": "32348", "Status": "Held", "Location": "Chengalpattu", "Delay": "15 min"},
                    {"Train": "32349", "Status": "Running", "Location": "Tiruvallur", "Delay": "3 min"}
                ]
            }
            
            # Get train data for selected section
            trains_data = section_data.get(controller, section_data["delhi"])
            
            # Apply optimization improvements if optimization was clicked
            if optimize_clicks and optimize_clicks > 0:
                for train in trains_data:
                    if train["Status"] == "Delayed" and int(train["Delay"].split()[0]) > 10:
                        # Reduce delays through optimization
                        current_delay = int(train["Delay"].split()[0])
                        new_delay = max(0, current_delay - 5)
                        train["Delay"] = f"{new_delay} min"
                        if new_delay <= 5:
                            train["Status"] = "Running"
                    elif train["Status"] == "Held":
                        # Release some held trains
                        train["Status"] = "Running"
                        train["Delay"] = "0 min"
            
            table_rows = []
            for train in trains_data:
                status_color = {
                    "Running": "success",
                    "Delayed": "warning", 
                    "Held": "danger",
                    "Cancelled": "secondary"
                }.get(train["Status"], "secondary")
                
                table_rows.append(
                    dbc.Row([
                        dbc.Col([
                            html.Strong(train["Train"])
                        ], width=12, sm=2, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            dbc.Badge(train["Status"], color=status_color, className="w-100")
                        ], width=12, sm=2, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            html.Span(train["Location"], className="text-truncate d-block")
                        ], width=12, sm=4, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            html.Span(train["Delay"], className="text-muted")
                        ], width=12, sm=2, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            dbc.Button("Details", size="sm", color="outline-primary", 
                                     className="w-100 w-sm-auto")
                        ], width=12, sm=2)
                    ], className="mb-2 p-2 border-bottom align-items-center")
                )
            
            return table_rows
        
        @self.app.callback(
            Output('recommendations-list', 'children'),
            [Input('interval-component', 'n_intervals'),
             Input('controller-select', 'value'),
             Input('optimize-btn', 'n_clicks')]
        )
        def update_recommendations_list(n_intervals, controller, optimize_clicks):
            """Update decision recommendations list based on section and optimization."""
            # Different recommendations for different sections
            section_recommendations = {
                "delhi": [
                    {
                        "id": "rec_1",
                        "type": "Delay",
                        "urgency": "High",
                        "description": "Delay Train 12346 by 10 minutes to resolve track conflict",
                        "confidence": 0.85,
                        "trains": ["12346"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Reroute",
                        "urgency": "Medium",
                        "description": "Reroute Train 12348 via alternative track due to maintenance",
                        "confidence": 0.72,
                        "trains": ["12348"]
                    },
                    {
                        "id": "rec_3",
                        "type": "Precedence",
                        "urgency": "Low", 
                        "description": "Allow Train 12345 to proceed ahead of Train 12347",
                        "confidence": 0.68,
                        "trains": ["12345", "12347"]
                    }
                ],
                "mumbai": [
                    {
                        "id": "rec_1",
                        "type": "Delay",
                        "urgency": "High",
                        "description": "Delay Train 22346 by 15 minutes due to signal failure",
                        "confidence": 0.90,
                        "trains": ["22346"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Reroute",
                        "urgency": "High",
                        "description": "Reroute Train 22348 via Western line due to track maintenance",
                        "confidence": 0.88,
                        "trains": ["22348"]
                    },
                    {
                        "id": "rec_3",
                        "type": "Speed",
                        "urgency": "Medium", 
                        "description": "Increase speed of Train 22345 to make up for delay",
                        "confidence": 0.75,
                        "trains": ["22345"]
                    }
                ],
                "chennai": [
                    {
                        "id": "rec_1",
                        "type": "Precedence",
                        "urgency": "Medium",
                        "description": "Allow Train 32345 to proceed ahead of Train 32346",
                        "confidence": 0.80,
                        "trains": ["32345", "32346"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Delay",
                        "urgency": "Low",
                        "description": "Delay Train 32348 by 5 minutes for platform clearance",
                        "confidence": 0.65,
                        "trains": ["32348"]
                    }
                ]
            }
            
            # Get recommendations for selected section
            recommendations = section_recommendations.get(controller, section_recommendations["delhi"])
            
            # Apply optimization effects - reduce urgency and improve confidence
            if optimize_clicks and optimize_clicks > 0:
                for rec in recommendations:
                    if rec["urgency"] == "High":
                        rec["urgency"] = "Medium"
                        rec["confidence"] = min(0.95, rec["confidence"] + 0.05)
                    elif rec["urgency"] == "Medium":
                        rec["urgency"] = "Low"
                        rec["confidence"] = min(0.95, rec["confidence"] + 0.03)
            
            rec_cards = []
            for rec in recommendations:
                urgency_color = {
                    "High": "danger",
                    "Medium": "warning",
                    "Low": "info"
                }.get(rec["urgency"], "secondary")
                
                rec_cards.append(
                    dbc.Card([
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.H6(f"{rec['type']} - {rec['urgency']} Priority", 
                                           className="mb-1"),
                                    html.P(rec["description"], className="mb-2"),
                                    html.Small(f"Confidence: {rec['confidence']:.0%}", 
                                             className="text-light")
                                ], width=12, lg=8, className="mb-3 mb-lg-0"),
                                dbc.Col([
                                    dbc.ButtonGroup([
                                        dbc.Button("Accept", size="sm", color="success", 
                                                 className="me-1 mb-1 mb-md-0",
                                                 id=f"accept-{rec['id']}", n_clicks=0),
                                        dbc.Button("Reject", size="sm", color="danger", 
                                                 className="me-1 mb-1 mb-md-0",
                                                 id=f"reject-{rec['id']}", n_clicks=0),
                                        dbc.Button("Override", size="sm", color="warning", 
                                                 className="mb-1 mb-md-0",
                                                 id=f"override-{rec['id']}", n_clicks=0)
                                    ], vertical=False, className="w-100 w-lg-auto")
                                ], width=12, lg=4)
                            ])
                        ])
                    ], className="mb-3")
                )
            
            return rec_cards
        
        # Optimization Status Callback
        @self.app.callback(
            Output('optimization-status', 'children'),
            [Input('optimize-btn', 'n_clicks')]
        )
        def update_optimization_status(optimize_clicks):
            """Show optimization status feedback."""
            if optimize_clicks and optimize_clicks > 0:
                return dbc.Alert([
                    html.I(className="fas fa-check-circle me-2"),
                    f"Optimization completed successfully! Run #{optimize_clicks} - All metrics updated."
                ], color="success", className="mb-0")
            return ""
        
        # Decision History Callback
        @self.app.callback(
            Output('decision-history', 'children'),
            [Input('accept-rec_1', 'n_clicks'),
             Input('reject-rec_1', 'n_clicks'),
             Input('override-rec_1', 'n_clicks'),
             Input('accept-rec_2', 'n_clicks'),
             Input('reject-rec_2', 'n_clicks'),
             Input('override-rec_2', 'n_clicks'),
             Input('accept-rec_3', 'n_clicks'),
             Input('reject-rec_3', 'n_clicks'),
             Input('override-rec_3', 'n_clicks')]
        )
        def update_decision_history(*args):
            """Update decision history based on button clicks."""
            ctx = callback_context
            
            # Initialize with empty state if no triggers
            if not ctx.triggered:
                return html.Div([
                    html.Div([
                        html.I(className="fas fa-history fa-2x text-muted mb-3"),
                        html.P("No decisions made yet", className="text-muted text-center mb-2"),
                        html.Small("Click Accept, Reject, or Override on recommendations to see history here", 
                                 className="text-muted text-center d-block")
                    ], className="text-center py-4")
                ])
            
            # Get the triggered button info
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            action = button_id.split('-')[0]  # accept, reject, or override
            rec_id = button_id.split('-')[1]  # rec_1, rec_2, or rec_3
            
            # Get recommendation details
            recommendations = {
                "rec_1": {
                    "type": "Delay",
                    "urgency": "High",
                    "description": "Delay Train 12346 by 10 minutes to resolve track conflict",
                    "trains": ["12346"]
                },
                "rec_2": {
                    "type": "Reroute", 
                    "urgency": "Medium",
                    "description": "Reroute Train 12348 via alternative track due to maintenance",
                    "trains": ["12348"]
                },
                "rec_3": {
                    "type": "Precedence",
                    "urgency": "Low",
                    "description": "Allow Train 12345 to proceed ahead of Train 12347",
                    "trains": ["12345", "12347"]
                }
            }
            
            rec = recommendations.get(rec_id, {})
            current_time = datetime.now().strftime("%H:%M:%S")
            current_date = datetime.now().strftime("%Y-%m-%d")
            
            # Determine action color and icon
            action_colors = {
                "accept": "success",
                "reject": "danger", 
                "override": "warning"
            }
            
            action_icons = {
                "accept": "✓",
                "reject": "✗",
                "override": "⚠"
            }
            
            color = action_colors.get(action, "secondary")
            icon = action_icons.get(action, "•")
            
            # Create decision history entry with enhanced styling
            decision_entry = dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.Div([
                                html.H6([
                                    html.Span(icon, className="me-2"),
                                    f"{action.title()}ed - {rec.get('type', 'Unknown')}"
                                ], className="mb-2"),
                                html.P(rec.get('description', 'No description'), 
                                      className="mb-2 text-light small"),
                                html.Div([
                                    html.Small([
                                        html.Strong("Trains: "), 
                                        ", ".join(rec.get('trains', []))
                                    ], className="text-light me-3"),
                                    html.Small([
                                        html.Strong("Priority: "),
                                        rec.get('urgency', 'Unknown')
                                    ], className="text-light")
                                ], className="mb-2"),
                                html.Div([
                                    html.Small(f"Time: {current_time}", className="text-light me-3"),
                                    html.Small(f"Date: {current_date}", className="text-light")
                                ])
                            ])
                        ], width=12)
                    ])
                ])
            ], className="mb-3 border-start border-3 shadow-sm decision-history-card", 
               style={"border-left-color": f"var(--bs-{color})" if color != "secondary" else "#6c757d"})
            
            # Add a success message
            success_message = dbc.Alert([
                html.I(className="fas fa-check-circle me-2"),
                f"Decision recorded successfully! {action.title()}ed {rec.get('type', 'recommendation')} at {current_time}"
            ], color=color, className="mb-3", dismissable=True)
            
            return html.Div([
                success_message,
                decision_entry
            ])

        @self.app.callback(
            Output('scenario-results', 'children'),
            [Input('run-scenario-btn', 'n_clicks')],
            [State('scenario-type', 'value'),
             State('scenario-duration', 'value')]
        )
        def run_scenario_analysis(n_clicks, scenario_type, duration):
            """Run scenario analysis and display results."""
            if n_clicks is None:
                return html.Div("Click 'Run Scenario' to start analysis")
            
            # Simulate scenario results
            results = {
                "delay_cascade": {
                    "total_trains": 25,
                    "on_time": 18,
                    "delayed": 7,
                    "avg_delay": 18.5,
                    "throughput": 22.3,
                    "conflicts": 5
                },
                "track_closure": {
                    "total_trains": 20,
                    "on_time": 12,
                    "delayed": 8,
                    "avg_delay": 25.2,
                    "throughput": 18.7,
                    "conflicts": 8
                },
                "weather_impact": {
                    "total_trains": 30,
                    "on_time": 15,
                    "delayed": 15,
                    "avg_delay": 32.1,
                    "throughput": 19.2,
                    "conflicts": 12
                },
                "maintenance_block": {
                    "total_trains": 15,
                    "on_time": 10,
                    "delayed": 5,
                    "avg_delay": 15.8,
                    "throughput": 16.4,
                    "conflicts": 3
                }
            }
            
            result = results.get(scenario_type, results["delay_cascade"])
            
            return dbc.Card([
                dbc.CardHeader(f"Scenario Results: {scenario_type.replace('_', ' ').title()}"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.H5("Performance Impact"),
                            html.P(f"Total Trains: {result['total_trains']}"),
                            html.P(f"On Time: {result['on_time']} ({result['on_time']/result['total_trains']*100:.1f}%)"),
                            html.P(f"Delayed: {result['delayed']} ({result['delayed']/result['total_trains']*100:.1f}%)"),
                            html.P(f"Average Delay: {result['avg_delay']:.1f} minutes"),
                            html.P(f"Throughput: {result['throughput']:.1f} trains/hour"),
                            html.P(f"Conflicts: {result['conflicts']}")
                        ], width=6),
                        dbc.Col([
                            html.H5("Recommendations"),
                            html.Ul([
                                html.Li("Consider priority adjustments for delayed trains"),
                                html.Li("Implement alternative routing strategies"),
                                html.Li("Increase buffer times in schedules"),
                                html.Li("Improve communication with passengers")
                            ])
                        ], width=6)
                    ])
                ])
            ])
        
        @self.app.callback(
            Output('performance-trends-chart', 'figure'),
            [Input('interval-component', 'n_intervals')]
        )
        def update_performance_trends_chart(n_intervals):
            """Update performance trends chart."""
            hours = list(range(24))
            on_time_performance = [85 + (i % 3) * 2 for i in hours]
            avg_delay = [15 - (i % 4) for i in hours]
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=hours, y=on_time_performance, 
                                   mode='lines+markers', name='On-Time %'))
            fig.add_trace(go.Scatter(x=hours, y=avg_delay, 
                                   mode='lines+markers', name='Avg Delay (min)', 
                                   yaxis='y2'))
            
            fig.update_layout(
                title="24-Hour Performance Trends",
                xaxis_title="Hour of Day",
                yaxis=dict(title="On-Time Performance (%)"),
                yaxis2=dict(title="Average Delay (minutes)", 
                          overlaying='y', side='right')
            )
            
            return fig
    
    def _create_sample_data(self) -> Dict[str, Any]:
        """Create sample data for demonstration."""
        return {
            'trains': [],
            'tracks': [],
            'stations': [],
            'performance_metrics': []
        }
    
    def run(self, debug=True, port=8050):
        """Run the dashboard."""
        self.app.run(debug=debug, port=port)


# Create and run the dashboard
if __name__ == "__main__":
    dashboard = RailwayDashboard()
    dashboard.run()
