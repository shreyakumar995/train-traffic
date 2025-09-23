"""
Interactive dashboard for railway traffic controllers using Dash.
Provides real-time monitoring, decision support, and scenario analysis.
"""

import dash
from dash import dcc, html, Input, Output, State, callback_context, ALL
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import plotly.express as px
import pandas as pd
from datetime import datetime, timedelta
import json
import os
from typing import Dict, List, Any
from pathlib import Path

from ..models.railway_models import Train, TrackSection, Station, PerformanceMetrics
from ..decision_support.decision_engine import DecisionRecommendation, DecisionType, DecisionUrgency


class RailwayDashboard:
    """Main dashboard class for the railway traffic management system."""
    
    def __init__(self):
        self.app = dash.Dash(__name__, external_stylesheets=[
            dbc.themes.BOOTSTRAP,
            "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css"
        ])
        
        # Initialize scenario storage (use absolute path at project root for reliability)
        self.scenarios_file = str(Path(__file__).resolve().parents[2] / "saved_scenarios.json")
        self.saved_scenarios = self._load_saved_scenarios()
        
        self.setup_layout()
        self.setup_callbacks()
        
        # Sample data for demonstration
        self.sample_data = self._create_sample_data()
    
    def setup_layout(self):
        """Set up the dashboard layout."""
        self.app.layout = dbc.Container([
            # Top-level interval for periodic updates (slower for stability)
            dcc.Interval(id='interval-component', interval=60_000, n_intervals=0),

            # Header Section
            dbc.Row([
                dbc.Col([
                    html.H1([
                        html.I(className="fas fa-train me-3 text-primary"),
                        "Railway Traffic Management System"
                    ], className="text-center mb-4"),
                    html.Hr(className="mb-4")
                ])
            ]),

            # Controller Selection Section
            dbc.Card([
                dbc.CardHeader([
                    html.H4([
                        html.I(className="fas fa-map-marker-alt me-2"),
                        "Controller Selection"
                    ], className="mb-0")
                ]),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dcc.Dropdown(
                                id='controller-select',
                        options=[
                            {'label': 'Delhi', 'value': 'delhi'},
                            {'label': 'Mumbai', 'value': 'mumbai'},
                            {'label': 'Chennai', 'value': 'chennai'},
                            {'label': 'Kolkata', 'value': 'kolkata'},
                            {'label': 'Bengaluru', 'value': 'bengaluru'},
                            {'label': 'Hyderabad', 'value': 'hyderabad'},
                            {'label': 'Pune', 'value': 'pune'},
                            {'label': 'Ahmedabad', 'value': 'ahmedabad'},
                            {'label': 'Jaipur', 'value': 'jaipur'},
                            {'label': 'Lucknow', 'value': 'lucknow'},
                            {'label': 'Patna', 'value': 'patna'},
                            {'label': 'Bhubaneswar', 'value': 'bhubaneswar'},
                            {'label': 'Kochi', 'value': 'kochi'},
                            {'label': 'Surat', 'value': 'surat'},
                            {'label': 'Nagpur', 'value': 'nagpur'},
                            {'label': 'Indore', 'value': 'indore'},
                            {'label': 'Bhopal', 'value': 'bhopal'},
                            {'label': 'Kanpur', 'value': 'kanpur'},
                            {'label': 'Varanasi', 'value': 'varanasi'},
                            {'label': 'Visakhapatnam', 'value': 'visakhapatnam'},
                            {'label': 'Coimbatore', 'value': 'coimbatore'},
                            {'label': 'Vadodara', 'value': 'vadodara'},
                            {'label': 'Ludhiana', 'value': 'ludhiana'},
                            {'label': 'Ranchi', 'value': 'ranchi'},
                            {'label': 'Guwahati', 'value': 'guwahati'},
                            {'label': 'Thiruvananthapuram', 'value': 'thiruvananthapuram'},
                            {'label': 'Mysuru', 'value': 'mysuru'},
                            {'label': 'Chandigarh', 'value': 'chandigarh'},
                            {'label': 'Prayagraj', 'value': 'prayagraj'},
                            {'label': 'Vijayawada', 'value': 'vijayawada'},
                            {'label': 'Hubballi', 'value': 'hubballi'},
                            {'label': 'Madurai', 'value': 'madurai'},
                            {'label': 'Tiruchirappalli', 'value': 'tiruchirappalli'},
                            {'label': 'Gwalior', 'value': 'gwalior'},
                            {'label': 'Jabalpur', 'value': 'jabalpur'},
                            {'label': 'Raipur', 'value': 'raipur'},
                            {'label': 'Dehradun', 'value': 'dehradun'},
                            {'label': 'Jammu', 'value': 'jammu'},
                            {'label': 'Amritsar', 'value': 'amritsar'},
                            {'label': 'Udaipur', 'value': 'udaipur'},
                            {'label': 'Nashik', 'value': 'nashik'},
                            {'label': 'Aurangabad', 'value': 'aurangabad'},
                            {'label': 'Mangaluru', 'value': 'mangaluru'}
                        ],
                                value='delhi',
                                clearable=False,
                                placeholder='Select Section Controller',
                                className='dark-dropdown',
                                persistence=True,
                                persistence_type='session',
                                searchable=True,
                                style={'width': '100%'}
                            )
                        ], md=8),
                        dbc.Col([
                            dbc.Button([
                                html.I(className="fas fa-cogs me-2"),
                                "Run Optimization"
                            ], id='optimize-btn', color='primary', className='w-100', size='lg')
                        ], md=4)
                    ])
                ])
            ], className='mb-4'),

            # Main Content Tabs
            dbc.Tabs([
                # Real-time Monitoring Tab
                dbc.Tab([
                    # KPI Cards Section
                    dbc.Card([
                        dbc.CardHeader([
                            html.H4([
                                html.I(className="fas fa-chart-line me-2"),
                                "Key Performance Indicators"
                            ], className="mb-0")
                        ]),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col(dbc.Card([
                                    dbc.CardBody([
                                        html.H6("On-Time Performance", className="text-muted mb-2"),
                                        html.H4(id='on-time-metric', className='text-success mb-0')
                                    ])
                                ], className='text-center border-success'), md=3),
                                dbc.Col(dbc.Card([
                                    dbc.CardBody([
                                        html.H6("Average Delay", className="text-muted mb-2"),
                                        html.H4(id='delay-metric', className='text-warning mb-0')
                                    ])
                                ], className='text-center border-warning'), md=3),
                                dbc.Col(dbc.Card([
                                    dbc.CardBody([
                                        html.H6("Throughput", className="text-muted mb-2"),
                                        html.H4(id='throughput-metric', className='text-info mb-0')
                                    ])
                                ], className='text-center border-info'), md=3),
                                dbc.Col(dbc.Card([
                                    dbc.CardBody([
                                        html.H6("Active Conflicts", className="text-muted mb-2"),
                                        html.H4(id='conflicts-metric', className='text-danger mb-0')
                                    ])
                                ], className='text-center border-danger'), md=3)
                            ])
                        ])
                    ], className='mb-4'),

                    # Charts moved to Analytics tab
                ], label="Real-time Monitoring", tab_id="monitoring"),

                # Decision Support Tab
                dbc.Tab([
                    # Stores and status message box
                    dcc.Store(id='rec-rotate', data=0),
                    html.Div(id='rec-refresh', style={'display': 'none'}),
                    # Status Message Box
                    dbc.Alert(
                        id="decision-status-alert",
                        is_open=False,
                        dismissable=True,
                        duration=4000,
                        className="mb-3"
                    ),

                    # Train Positions and Recommendations Section
                    dbc.Card([
                        dbc.CardHeader([
                            html.H4([
                                html.I(className="fas fa-train me-2"),
                                "Train Positions & Decision Support"
                            ], className="mb-0")
                        ]),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.Div(id='train-positions-table')
                                ], md=7),
                                dbc.Col([
                                    html.Div(id='recommendations-list')
                                ], md=5)
                            ])
                        ])
                    ], className='mb-4'),

                    # Optimization Section
                    dbc.Card([
                        dbc.CardHeader([
                            html.H4([
                                html.I(className="fas fa-cogs me-2"),
                                "System Optimization"
                            ], className="mb-0")
                        ]),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col(html.Div(id='optimization-status'), md=8),
                                dbc.Col([
                                    dbc.Button([
                                        html.I(className="fas fa-file-alt me-2"),
                                        "Generate Report"
                                    ], id='report-btn', color='secondary', className='w-100', size='lg')
                                ], md=4)
                            ])
                        ])
                    ], className='mb-4')
                ], label="Decision Support", tab_id="decisions"),

                # Scenario Analysis Tab
                dbc.Tab([
                    # Scenario Controls Section
                    dbc.Card([
                        dbc.CardHeader([
                            html.H4([
                                html.I(className="fas fa-flask me-2"),
                                "Scenario Analysis"
                            ], className="mb-0")
                        ]),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Scenario Type", className="form-label"),
                                    dcc.Dropdown(
                                        id='scenario-type',
                                        options=[
                                            {'label': 'Delay Cascade', 'value': 'delay_cascade'},
                                            {'label': 'Track Closure', 'value': 'track_closure'},
                                            {'label': 'Weather Impact', 'value': 'weather_impact'},
                                            {'label': 'Maintenance Block', 'value': 'maintenance_block'},
                                            {'label': 'Signal Failure', 'value': 'signal_failure'},
                                            {'label': 'Power Outage', 'value': 'power_outage'},
                                            {'label': 'Bridge Inspection', 'value': 'bridge_inspection'},
                                            {'label': 'Crowd Management', 'value': 'crowd_management'},
                                            {'label': 'Medical Emergency', 'value': 'medical_emergency'},
                                            {'label': 'Security Alert', 'value': 'security_alert'},
                                            {'label': 'Equipment Failure', 'value': 'equipment_failure'},
                                            {'label': 'Staff Shortage', 'value': 'staff_shortage'},
                                            {'label': 'Freight Priority', 'value': 'freight_priority'},
                                            {'label': 'VIP Movement', 'value': 'vip_movement'},
                                            {'label': 'Festival Rush', 'value': 'festival_rush'},
                                            {'label': 'Monsoon Impact', 'value': 'monsoon_impact'},
                                            {'label': 'Fog Conditions', 'value': 'fog_conditions'},
                                            {'label': 'Heat Wave', 'value': 'heat_wave'},
                                            {'label': 'Cyclone Warning', 'value': 'cyclone_warning'},
                                            {'label': 'Flood Alert', 'value': 'flood_alert'},
                                            {'label': 'Earthquake Drill', 'value': 'earthquake_drill'},
                                            {'label': 'Fire Safety', 'value': 'fire_safety'},
                                            {'label': 'Sabotage Alert', 'value': 'sabotage_alert'},
                                            {'label': 'Terrorist Threat', 'value': 'terrorist_threat'},
                                            {'label': 'Strike Action', 'value': 'strike_action'},
                                            {'label': 'Political Rally', 'value': 'political_rally'},
                                            {'label': 'Sports Event', 'value': 'sports_event'},
                                            {'label': 'Religious Festival', 'value': 'religious_festival'},
                                            {'label': 'Economic Blockade', 'value': 'economic_blockade'},
                                            {'label': 'Technology Upgrade', 'value': 'technology_upgrade'}
                                        ],
                                        value='delay_cascade',
                                        clearable=False,
                                        className='dark-dropdown'
                                    )
                                ], md=4),
                                dbc.Col([
                                    html.Label("Duration (hours)", className="form-label"),
                                    dcc.Input(id='scenario-duration', type='number', value=6, min=1, className='form-control')
                                ], md=2),
                                dbc.Col([
                                    html.Label("Scenario Name", className="form-label"),
                                    dcc.Input(id='scenario-name', type='text', placeholder='Enter scenario name', className='form-control')
                                ], md=4),
                                dbc.Col([
                                    html.Label("Actions", className="form-label"),
                                    dbc.ButtonGroup([
                                        dbc.Button([
                                            html.I(className="fas fa-play me-2"),
                                            "Run Scenario"
                                        ], id='run-scenario-btn', color='success', className='mb-2'),
                                        dbc.Button([
                                            html.I(className="fas fa-save me-2"),
                                            "Save Scenario"
                                        ], id='save-scenario-btn', color='info')
                                    ], vertical=True, className='w-100')
                                ], md=2)
                            ])
                        ])
                    ], className='mb-4'),

                    # Scenario Results Section
                    dbc.Card([
                        dbc.CardHeader([
                            html.H4([
                                html.I(className="fas fa-chart-pie me-2"),
                                "Scenario Results & History"
                            ], className="mb-0")
                        ]),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col(html.Div(id='scenario-results'), md=8),
                                dbc.Col([
                                    html.Div(id='scenario-count'),
                                    html.Div(id='scenario-history-list')
                                ], md=4)
                            ])
                        ])
                    ], className='mb-4')
                ], label="Scenario Analysis", tab_id="scenarios"),

                # Analytics Tab (moved graphs here)
                dbc.Tab([
                    dbc.Card([
                        dbc.CardHeader([
                            html.H4([
                                html.I(className="fas fa-chart-bar me-2"),
                                "Analytics"
                            ], className="mb-0")
                        ]),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col(dcc.Graph(id='train-status-chart', config={'displayModeBar': True, 'responsive': True}, style={'height': '520px'}), width=12, className='mb-4')
                            ]),
                            dbc.Row([
                                dbc.Col(dcc.Graph(id='track-utilization-chart', config={'displayModeBar': True, 'responsive': True}, style={'height': '520px'}), width=12, className='mb-4')
                            ]),
                            dbc.Row([
                                dbc.Col(dcc.Graph(id='performance-trends-chart', config={'displayModeBar': True, 'responsive': True}, style={'height': '520px'}), width=12, className='mb-4')
                            ]),
                            dbc.Row([
                                dbc.Col(dcc.Graph(id='resource-utilization-chart', config={'displayModeBar': True, 'responsive': True}, style={'height': '520px'}), width=12, className='mb-4')
                            ]),
                            dbc.Row([
                                dbc.Col(dcc.Graph(id='conflict-analysis-chart', config={'displayModeBar': True, 'responsive': True}, style={'height': '540px'}), width=12)
                            ])
                        ])
                    ], className='mb-4')
                ], label="Analytics", tab_id="analytics"),

                # System Status Tab
                dbc.Tab([
                    dbc.Card([
                        dbc.CardHeader([
                            html.H4([
                                html.I(className="fas fa-server me-2"),
                                "System Status & Health"
                            ], className="mb-0")
                        ]),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.H6("API Health Status", className="text-muted mb-2"),
                                    dcc.Interval(id='status-interval', interval=10_000, n_intervals=0),
                                    dcc.Loading(
                                        id='health-loading', type='default',
                                        children=html.Div(id='health-logs')
                                    )
                                ], md=4),
                                dbc.Col([
                                    html.H6("Error Logs", className="text-muted mb-2"),
                                    dcc.Loading(
                                        id='errors-loading', type='default',
                                        children=html.Div(id='error-logs')
                                    )
                                ], md=4),
                                dbc.Col([
                                    html.H6("Resource Utilization", className="text-muted mb-2"),
                                    dcc.Loading(
                                        id='util-loading', type='default',
                                        children=html.Div(id='resource-utilization')
                                    )
                                ], md=4)
                            ])
                        ])
                    ], className='mb-4')
                ], label="System Status", tab_id="status")
            ], id="main-tabs", active_tab="analytics"),

            # Hidden Modal for train details
            dbc.Modal([
                dbc.ModalHeader([
                    html.I(className="fas fa-train me-2"),
                    "Train Details"
                ]),
                dbc.ModalBody(html.Div(id='train-details-content')),
                dbc.ModalFooter(
                    dbc.Button("Close", id='close-train-details', className='ms-auto', n_clicks=0)
                )
            ], id='train-details-modal', is_open=False),

            # Link to extra CSS (served from assets automatically, but safe to include)
            html.Link(rel='stylesheet', href='/assets/responsive.css')
        ], fluid=True)
    def setup_callbacks(self):
        """Set up dashboard callbacks."""
        
        @self.app.callback(
            [Output('health-logs', 'children'),
             Output('error-logs', 'children'),
             Output('resource-utilization', 'children')],
            [Input('status-interval', 'n_intervals')]
        )
        def refresh_status(n):
            import requests
            headers = {"Authorization": "Bearer demo_token"}
            def fmt_time(ts: str) -> str:
                return ts.replace('T', ' ').split('+')[0]

            # Fetch health logs
            try:
                h = requests.get("http://localhost:8000/api/v1/system/health-logs", headers=headers, timeout=3).json().get("items", [])
            except Exception:
                h = []
            status_to_color = {
                "healthy": "success",
                "operational": "info",
                "degraded": "warning",
                "down": "danger",
            }
            if h:
                health_rows = []
                # Table header
                health_rows.append(html.Thead(html.Tr([
                    html.Th("Time"), html.Th("Component"), html.Th("Status"), html.Th("Message")
                ])))
                # Table body
                body_trs = []
                for item in h:
                    color = status_to_color.get(item.get("status", "").lower(), "secondary")
                    body_trs.append(html.Tr([
                        html.Td(fmt_time(item['timestamp'])),
                        html.Td(item['component'].title()),
                        html.Td(dbc.Badge(item['status'].title(), color=color, className="text-uppercase")),
                        html.Td(item['message'])
                    ]))
                health_rows.append(html.Tbody(body_trs))
                health_list = dbc.Table(health_rows, bordered=False, striped=True, hover=True, size="sm", className="mb-0")
            else:
                health_list = html.Small("No health logs available")

            # Fetch error logs
            try:
                e = requests.get("http://localhost:8000/api/v1/system/error-logs", headers=headers, timeout=3).json().get("items", [])
            except Exception:
                e = []
            level_to_color = {
                "debug": "secondary",
                "info": "primary",
                "warning": "warning",
                "error": "danger",
                "critical": "danger",
            }
            if e:
                err_rows = []
                err_rows.append(html.Thead(html.Tr([
                    html.Th("Time"), html.Th("Level"), html.Th("Source"), html.Th("Message")
                ])))
                body_trs = []
                for item in e:
                    color = level_to_color.get(item.get("level", "").lower(), "secondary")
                    body_trs.append(html.Tr([
                        html.Td(fmt_time(item['timestamp'])),
                        html.Td(dbc.Badge(item['level'].upper(), color=color)),
                        html.Td(item['source'].title()),
                        html.Td(item['message'])
                    ]))
                err_rows.append(html.Tbody(body_trs))
                error_list = dbc.Table(err_rows, bordered=False, striped=True, hover=True, size="sm", className="mb-0")
            else:
                error_list = html.Small("No recent errors")

            # Fetch resource utilization
            try:
                u = requests.get("http://localhost:8000/api/v1/system/resource-utilization", headers=headers, timeout=3).json().get("items", [])
            except Exception:
                u = []
            if u:
                progress_items = []
                for item in u:
                    val = float(item.get("utilization_percent", 0))
                    color = "success" if val < 70 else ("warning" if val < 90 else "danger")
                    progress_items.append(html.Div([
                        html.Div([
                            html.Strong(item['resource'].title()),
                            html.Small(f"  {fmt_time(item['timestamp'])}", className="text-muted ms-2")
                        ], className="d-flex justify-content-between"),
                        dbc.Progress(value=val, color=color, striped=False, animated=False, className="mb-2",
                                     style={"height": "14px"},
                                     label=f"{val:.1f}%"),
                        html.Small(item.get('notes') or '', className="text-muted d-block mb-2")
                    ]))
                util_list = html.Div(progress_items)
            else:
                util_list = html.Small("No utilization data")

            return health_list, error_list, util_list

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
                "chennai": {"on_time": 91.2, "delay": 8.9, "throughput": 22.1, "conflicts": 1},
                "kolkata": {"on_time": 84.3, "delay": 15.8, "throughput": 26.2, "conflicts": 4},
                "bangalore": {"on_time": 89.7, "delay": 10.4, "throughput": 23.9, "conflicts": 2},
                "hyderabad": {"on_time": 86.1, "delay": 13.2, "throughput": 25.5, "conflicts": 3},
                "pune": {"on_time": 79.4, "delay": 16.9, "throughput": 21.8, "conflicts": 5},
                "ahmedabad": {"on_time": 83.6, "delay": 14.1, "throughput": 24.4, "conflicts": 3},
                "jaipur": {"on_time": 87.8, "delay": 11.3, "throughput": 22.2, "conflicts": 2},
                "lucknow": {"on_time": 84.5, "delay": 13.7, "throughput": 26.6, "conflicts": 4}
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
                "chennai": {"on_time": 52, "delayed": 4, "held": 1, "cancelled": 0},
                "kolkata": {"on_time": 42, "delayed": 9, "held": 4, "cancelled": 1},
                "bangalore": {"on_time": 48, "delayed": 6, "held": 2, "cancelled": 0},
                "hyderabad": {"on_time": 44, "delayed": 7, "held": 3, "cancelled": 1},
                "pune": {"on_time": 36, "delayed": 11, "held": 6, "cancelled": 2},
                "ahmedabad": {"on_time": 41, "delayed": 8, "held": 4, "cancelled": 1},
                "jaipur": {"on_time": 47, "delayed": 5, "held": 2, "cancelled": 0},
                "lucknow": {"on_time": 43, "delayed": 8, "held": 3, "cancelled": 1}
            }
            
            # Get base data for selected section
            data = section_data.get(controller, section_data["delhi"])
            
            # Apply optimization improvements if optimization was clicked
            if optimize_clicks and optimize_clicks > 0:
                data["on_time"] = min(60, data["on_time"] + 5)      # More trains on time
                data["delayed"] = max(0, data["delayed"] - 3)      # Fewer delays
                data["held"] = max(0, data["held"] - 1)            # Fewer holds
                data["cancelled"] = max(0, data["cancelled"] - 1)  # Fewer cancellations
            
            # Ensure all values are positive
            values = [max(0, data["on_time"]), max(0, data["delayed"]), 
                     max(0, data["held"]), max(0, data["cancelled"])]
            
            fig = go.Figure(data=[go.Pie(
                labels=['On Time', 'Delayed', 'Held', 'Cancelled'],
                values=values,
                hole=0.3,
                marker_colors=['#28a745', '#ffc107', '#dc3545', '#6c757d'],
                textinfo='percent',
                textposition='inside',
                insidetextorientation='auto'
            )])
            fig.update_layout(
                title=f"Train Status Distribution - {controller.title()} Section",
                showlegend=True,
                legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
                margin=dict(t=60, b=20, l=60, r=60),
                height=520,
                autosize=True,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                uniformtext_minsize=10,
                uniformtext_mode='hide'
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
                           "utilization": [72, 85, 79, 83, 89]},
                "kolkata": {"tracks": ['Track K1', 'Track K2', 'Track K3', 'Track K4', 'Track K5'], 
                           "utilization": [82, 89, 85, 91, 87]},
                "bangalore": {"tracks": ['Track B1', 'Track B2', 'Track B3', 'Track B4', 'Track B5'], 
                             "utilization": [88, 84, 92, 86, 90]},
                "hyderabad": {"tracks": ['Track H1', 'Track H2', 'Track H3', 'Track H4', 'Track H5'], 
                             "utilization": [86, 91, 83, 89, 85]},
                "pune": {"tracks": ['Track P1', 'Track P2', 'Track P3', 'Track P4', 'Track P5'], 
                        "utilization": [79, 87, 84, 92, 88]},
                "ahmedabad": {"tracks": ['Track A1', 'Track A2', 'Track A3', 'Track A4', 'Track A5'], 
                             "utilization": [83, 88, 86, 90, 84]},
                "jaipur": {"tracks": ['Track J1', 'Track J2', 'Track J3', 'Track J4', 'Track J5'], 
                          "utilization": [87, 85, 91, 88, 89]},
                "lucknow": {"tracks": ['Track L1', 'Track L2', 'Track L3', 'Track L4', 'Track L5'], 
                           "utilization": [84, 90, 87, 93, 86]}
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
            
            # Ensure utilization values are within valid range
            utilization = [max(0, min(100, u)) for u in utilization]
            
            fig = go.Figure(data=[go.Bar(
                x=tracks, 
                y=utilization,
                marker_color=['#dc3545' if u > 90 else '#ffc107' if u > 80 else '#28a745' for u in utilization],
                text=[f"{u}%" for u in utilization],
                textposition='outside',
                cliponaxis=False
            )])
            fig.update_layout(
                title=f"Track Utilization (%) - {controller.title()} Section",
                yaxis=dict(range=[0, 100]),
                xaxis_title="Track",
                yaxis_title="Utilization %",
                height=400,
                autosize=True,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                margin=dict(t=40, b=40, l=40, r=20),
                uniformtext_minsize=10,
                uniformtext_mode='hide'
            )
            fig.update_xaxes(tickangle=-20, automargin=True)
            fig.update_yaxes(automargin=True)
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
                    {"Train": "12001 Rajdhani", "Status": "Running", "Location": "New Delhi", "Delay": "0 min", 
                     "ExpectedArrival": "14:30", "ExpectedDeparture": "14:35", "Platform": "1", "Route": "Delhi-Mumbai"},
                    {"Train": "12002 Rajdhani", "Status": "Delayed", "Location": "Ghaziabad", "Delay": "15 min",
                     "ExpectedArrival": "15:45", "ExpectedDeparture": "15:50", "Platform": "2", "Route": "Mumbai-Delhi"},
                    {"Train": "12003 Shatabdi", "Status": "Running", "Location": "Hazrat Nizamuddin", "Delay": "0 min",
                     "ExpectedArrival": "16:20", "ExpectedDeparture": "16:25", "Platform": "3", "Route": "Delhi-Chandigarh"},
                    {"Train": "12004 Shatabdi", "Status": "Held", "Location": "Anand Vihar", "Delay": "25 min",
                     "ExpectedArrival": "17:10", "ExpectedDeparture": "17:15", "Platform": "4", "Route": "Chandigarh-Delhi"},
                    {"Train": "12005 Jan Shatabdi", "Status": "Running", "Location": "Delhi Cantt", "Delay": "0 min",
                     "ExpectedArrival": "18:00", "ExpectedDeparture": "18:05", "Platform": "5", "Route": "Delhi-Agra"},
                    {"Train": "12006 Duronto", "Status": "Running", "Location": "New Delhi", "Delay": "0 min",
                     "ExpectedArrival": "19:30", "ExpectedDeparture": "19:35", "Platform": "6", "Route": "Delhi-Bangalore"},
                    {"Train": "12007 Vande Bharat", "Status": "Delayed", "Location": "Ghaziabad", "Delay": "8 min",
                     "ExpectedArrival": "20:15", "ExpectedDeparture": "20:20", "Platform": "7", "Route": "Delhi-Varanasi"}
                ],
                "mumbai": [
                    {"Train": "12951 Rajdhani", "Status": "Delayed", "Location": "Mumbai Central", "Delay": "20 min",
                     "ExpectedArrival": "15:20", "ExpectedDeparture": "15:25", "Platform": "1", "Route": "Mumbai-Delhi"},
                    {"Train": "12952 Rajdhani", "Status": "Running", "Location": "Bandra Terminus", "Delay": "0 min",
                     "ExpectedArrival": "16:00", "ExpectedDeparture": "16:05", "Platform": "2", "Route": "Delhi-Mumbai"},
                    {"Train": "12953 Shatabdi", "Status": "Held", "Location": "Panvel", "Delay": "30 min",
                     "ExpectedArrival": "17:30", "ExpectedDeparture": "17:35", "Platform": "3", "Route": "Mumbai-Goa"},
                    {"Train": "12954 Shatabdi", "Status": "Running", "Location": "Lokmanya Tilak", "Delay": "0 min",
                     "ExpectedArrival": "18:15", "ExpectedDeparture": "18:20", "Platform": "4", "Route": "Goa-Mumbai"},
                    {"Train": "12955 Jan Shatabdi", "Status": "Delayed", "Location": "Dadar", "Delay": "12 min",
                     "ExpectedArrival": "19:00", "ExpectedDeparture": "19:05", "Platform": "5", "Route": "Mumbai-Pune"},
                    {"Train": "12956 Duronto", "Status": "Running", "Location": "Mumbai Central", "Delay": "0 min",
                     "ExpectedArrival": "20:30", "ExpectedDeparture": "20:35", "Platform": "6", "Route": "Mumbai-Bangalore"},
                    {"Train": "12957 Vande Bharat", "Status": "Running", "Location": "Bandra Terminus", "Delay": "0 min",
                     "ExpectedArrival": "21:45", "ExpectedDeparture": "21:50", "Platform": "7", "Route": "Mumbai-Ahmedabad"}
                ],
                "chennai": [
                    {"Train": "12621 Rajdhani", "Status": "Running", "Location": "Chennai Central", "Delay": "0 min",
                     "ExpectedArrival": "14:45", "ExpectedDeparture": "14:50", "Platform": "1", "Route": "Chennai-Delhi"},
                    {"Train": "12622 Rajdhani", "Status": "Running", "Location": "Tambaram", "Delay": "0 min",
                     "ExpectedArrival": "15:30", "ExpectedDeparture": "15:35", "Platform": "2", "Route": "Delhi-Chennai"},
                    {"Train": "12623 Shatabdi", "Status": "Running", "Location": "Bangalore City", "Delay": "0 min",
                     "ExpectedArrival": "16:15", "ExpectedDeparture": "16:20", "Platform": "3", "Route": "Chennai-Bangalore"},
                    {"Train": "12624 Shatabdi", "Status": "Running", "Location": "Chennai Central", "Delay": "0 min",
                     "ExpectedArrival": "17:00", "ExpectedDeparture": "17:05", "Platform": "4", "Route": "Bangalore-Chennai"},
                    {"Train": "12625 Jan Shatabdi", "Status": "Running", "Location": "Tirupati", "Delay": "0 min",
                     "ExpectedArrival": "18:30", "ExpectedDeparture": "18:35", "Platform": "5", "Route": "Chennai-Tirupati"},
                    {"Train": "12626 Duronto", "Status": "Running", "Location": "Chennai Central", "Delay": "0 min",
                     "ExpectedArrival": "19:45", "ExpectedDeparture": "19:50", "Platform": "6", "Route": "Chennai-Mumbai"},
                    {"Train": "12627 Vande Bharat", "Status": "Running", "Location": "Bangalore City", "Delay": "0 min",
                     "ExpectedArrival": "21:00", "ExpectedDeparture": "21:05", "Platform": "7", "Route": "Bangalore-Chennai"}
                ],
                "kolkata": [
                    {"Train": "12301 Rajdhani", "Status": "Delayed", "Location": "Howrah", "Delay": "18 min"},
                    {"Train": "12302 Rajdhani", "Status": "Running", "Location": "New Delhi", "Delay": "0 min"},
                    {"Train": "12303 Shatabdi", "Status": "Running", "Location": "Howrah", "Delay": "0 min"},
                    {"Train": "12304 Shatabdi", "Status": "Delayed", "Location": "Asansol", "Delay": "12 min"},
                    {"Train": "12305 Jan Shatabdi", "Status": "Running", "Location": "Howrah", "Delay": "0 min"},
                    {"Train": "12306 Duronto", "Status": "Held", "Location": "Howrah", "Delay": "22 min"},
                    {"Train": "12307 Vande Bharat", "Status": "Running", "Location": "Howrah", "Delay": "0 min"}
                ],
                "bangalore": [
                    {"Train": "12649 Rajdhani", "Status": "Running", "Location": "Bangalore City", "Delay": "0 min"},
                    {"Train": "12650 Rajdhani", "Status": "Running", "Location": "New Delhi", "Delay": "0 min"},
                    {"Train": "12651 Shatabdi", "Status": "Running", "Location": "Bangalore City", "Delay": "0 min"},
                    {"Train": "12652 Shatabdi", "Status": "Delayed", "Location": "Chennai Central", "Delay": "8 min"},
                    {"Train": "12653 Jan Shatabdi", "Status": "Running", "Location": "Bangalore City", "Delay": "0 min"},
                    {"Train": "12654 Duronto", "Status": "Running", "Location": "Bangalore City", "Delay": "0 min"},
                    {"Train": "12655 Vande Bharat", "Status": "Running", "Location": "Bangalore City", "Delay": "0 min"}
                ],
                "hyderabad": [
                    {"Train": "12701 Rajdhani", "Status": "Delayed", "Location": "Secunderabad", "Delay": "15 min"},
                    {"Train": "12702 Rajdhani", "Status": "Running", "Location": "New Delhi", "Delay": "0 min"},
                    {"Train": "12703 Shatabdi", "Status": "Running", "Location": "Secunderabad", "Delay": "0 min"},
                    {"Train": "12704 Shatabdi", "Status": "Held", "Location": "Kazipet", "Delay": "20 min"},
                    {"Train": "12705 Jan Shatabdi", "Status": "Running", "Location": "Secunderabad", "Delay": "0 min"},
                    {"Train": "12706 Duronto", "Status": "Delayed", "Location": "Secunderabad", "Delay": "10 min"},
                    {"Train": "12707 Vande Bharat", "Status": "Running", "Location": "Secunderabad", "Delay": "0 min"}
                ],
                "pune": [
                    {"Train": "12901 Rajdhani", "Status": "Held", "Location": "Pune", "Delay": "25 min"},
                    {"Train": "12902 Rajdhani", "Status": "Delayed", "Location": "New Delhi", "Delay": "12 min"},
                    {"Train": "12903 Shatabdi", "Status": "Running", "Location": "Pune", "Delay": "0 min"},
                    {"Train": "12904 Shatabdi", "Status": "Delayed", "Location": "Mumbai Central", "Delay": "18 min"},
                    {"Train": "12905 Jan Shatabdi", "Status": "Held", "Location": "Pune", "Delay": "30 min"},
                    {"Train": "12906 Duronto", "Status": "Running", "Location": "Pune", "Delay": "0 min"},
                    {"Train": "12907 Vande Bharat", "Status": "Delayed", "Location": "Pune", "Delay": "5 min"}
                ],
                "ahmedabad": [
                    {"Train": "12951 Rajdhani", "Status": "Running", "Location": "Ahmedabad", "Delay": "0 min"},
                    {"Train": "12952 Rajdhani", "Status": "Delayed", "Location": "New Delhi", "Delay": "14 min"},
                    {"Train": "12953 Shatabdi", "Status": "Running", "Location": "Ahmedabad", "Delay": "0 min"},
                    {"Train": "12954 Shatabdi", "Status": "Running", "Location": "Mumbai Central", "Delay": "0 min"},
                    {"Train": "12955 Jan Shatabdi", "Status": "Delayed", "Location": "Ahmedabad", "Delay": "8 min"},
                    {"Train": "12956 Duronto", "Status": "Running", "Location": "Ahmedabad", "Delay": "0 min"},
                    {"Train": "12957 Vande Bharat", "Status": "Running", "Location": "Ahmedabad", "Delay": "0 min"}
                ],
                "jaipur": [
                    {"Train": "12951 Rajdhani", "Status": "Running", "Location": "Jaipur", "Delay": "0 min"},
                    {"Train": "12952 Rajdhani", "Status": "Running", "Location": "New Delhi", "Delay": "0 min"},
                    {"Train": "12953 Shatabdi", "Status": "Running", "Location": "Jaipur", "Delay": "0 min"},
                    {"Train": "12954 Shatabdi", "Status": "Delayed", "Location": "Delhi", "Delay": "6 min"},
                    {"Train": "12955 Jan Shatabdi", "Status": "Running", "Location": "Jaipur", "Delay": "0 min"},
                    {"Train": "12956 Duronto", "Status": "Running", "Location": "Jaipur", "Delay": "0 min"},
                    {"Train": "12957 Vande Bharat", "Status": "Running", "Location": "Jaipur", "Delay": "0 min"}
                ],
                "lucknow": [
                    {"Train": "12301 Rajdhani", "Status": "Delayed", "Location": "Lucknow", "Delay": "16 min",
                     "ExpectedArrival": "15:16", "ExpectedDeparture": "15:21", "Platform": "1", "Route": "Lucknow-Delhi"},
                    {"Train": "12302 Rajdhani", "Status": "Running", "Location": "New Delhi", "Delay": "0 min",
                     "ExpectedArrival": "16:00", "ExpectedDeparture": "16:05", "Platform": "2", "Route": "Delhi-Lucknow"},
                    {"Train": "12303 Shatabdi", "Status": "Running", "Location": "Lucknow", "Delay": "0 min",
                     "ExpectedArrival": "17:30", "ExpectedDeparture": "17:35", "Platform": "3", "Route": "Lucknow-Varanasi"},
                    {"Train": "12304 Shatabdi", "Status": "Held", "Location": "Ghaziabad", "Delay": "28 min",
                     "ExpectedArrival": "18:15", "ExpectedDeparture": "18:20", "Platform": "4", "Route": "Varanasi-Lucknow"},
                    {"Train": "12305 Jan Shatabdi", "Status": "Delayed", "Location": "Lucknow", "Delay": "11 min",
                     "ExpectedArrival": "19:45", "ExpectedDeparture": "19:50", "Platform": "5", "Route": "Lucknow-Kanpur"},
                    {"Train": "12306 Duronto", "Status": "Running", "Location": "Lucknow", "Delay": "0 min",
                     "ExpectedArrival": "21:00", "ExpectedDeparture": "21:05", "Platform": "6", "Route": "Lucknow-Mumbai"},
                    {"Train": "12307 Vande Bharat", "Status": "Running", "Location": "Lucknow", "Delay": "0 min",
                     "ExpectedArrival": "22:30", "ExpectedDeparture": "22:35", "Platform": "7", "Route": "Lucknow-Delhi"}
                ],
                "patna": [
                    {"Train": "12301 Rajdhani", "Status": "Running", "Location": "Patna Junction", "Delay": "0 min",
                     "ExpectedArrival": "14:30", "ExpectedDeparture": "14:35", "Platform": "1", "Route": "Patna-Delhi"},
                    {"Train": "12302 Rajdhani", "Status": "Delayed", "Location": "New Delhi", "Delay": "12 min",
                     "ExpectedArrival": "15:45", "ExpectedDeparture": "15:50", "Platform": "2", "Route": "Delhi-Patna"},
                    {"Train": "12303 Shatabdi", "Status": "Running", "Location": "Patna Junction", "Delay": "0 min",
                     "ExpectedArrival": "16:20", "ExpectedDeparture": "16:25", "Platform": "3", "Route": "Patna-Ranchi"},
                    {"Train": "12304 Shatabdi", "Status": "Held", "Location": "Gaya", "Delay": "25 min",
                     "ExpectedArrival": "17:30", "ExpectedDeparture": "17:35", "Platform": "4", "Route": "Ranchi-Patna"},
                    {"Train": "12305 Jan Shatabdi", "Status": "Running", "Location": "Patna Junction", "Delay": "0 min",
                     "ExpectedArrival": "18:45", "ExpectedDeparture": "18:50", "Platform": "5", "Route": "Patna-Muzaffarpur"},
                    {"Train": "12306 Duronto", "Status": "Delayed", "Location": "Patna Junction", "Delay": "8 min",
                     "ExpectedArrival": "20:15", "ExpectedDeparture": "20:20", "Platform": "6", "Route": "Patna-Mumbai"},
                    {"Train": "12307 Vande Bharat", "Status": "Running", "Location": "Patna Junction", "Delay": "0 min",
                     "ExpectedArrival": "21:30", "ExpectedDeparture": "21:35", "Platform": "7", "Route": "Patna-Kolkata"}
                ],
                "bhubaneswar": [
                    {"Train": "12801 Rajdhani", "Status": "Running", "Location": "Bhubaneswar", "Delay": "0 min",
                     "ExpectedArrival": "15:00", "ExpectedDeparture": "15:05", "Platform": "1", "Route": "Bhubaneswar-Delhi"},
                    {"Train": "12802 Rajdhani", "Status": "Delayed", "Location": "New Delhi", "Delay": "15 min",
                     "ExpectedArrival": "16:20", "ExpectedDeparture": "16:25", "Platform": "2", "Route": "Delhi-Bhubaneswar"},
                    {"Train": "12803 Shatabdi", "Status": "Running", "Location": "Bhubaneswar", "Delay": "0 min",
                     "ExpectedArrival": "17:15", "ExpectedDeparture": "17:20", "Platform": "3", "Route": "Bhubaneswar-Chennai"},
                    {"Train": "12804 Shatabdi", "Status": "Held", "Location": "Cuttack", "Delay": "20 min",
                     "ExpectedArrival": "18:30", "ExpectedDeparture": "18:35", "Platform": "4", "Route": "Chennai-Bhubaneswar"},
                    {"Train": "12805 Jan Shatabdi", "Status": "Running", "Location": "Bhubaneswar", "Delay": "0 min",
                     "ExpectedArrival": "19:45", "ExpectedDeparture": "19:50", "Platform": "5", "Route": "Bhubaneswar-Puri"},
                    {"Train": "12806 Duronto", "Status": "Delayed", "Location": "Bhubaneswar", "Delay": "10 min",
                     "ExpectedArrival": "21:00", "ExpectedDeparture": "21:05", "Platform": "6", "Route": "Bhubaneswar-Mumbai"},
                    {"Train": "12807 Vande Bharat", "Status": "Running", "Location": "Bhubaneswar", "Delay": "0 min",
                     "ExpectedArrival": "22:15", "ExpectedDeparture": "22:20", "Platform": "7", "Route": "Bhubaneswar-Kolkata"}
                ],
                "kochi": [
                    {"Train": "12615 Rajdhani", "Status": "Running", "Location": "Kochi", "Delay": "0 min",
                     "ExpectedArrival": "16:30", "ExpectedDeparture": "16:35", "Platform": "1", "Route": "Kochi-Delhi"},
                    {"Train": "12616 Rajdhani", "Status": "Delayed", "Location": "New Delhi", "Delay": "18 min",
                     "ExpectedArrival": "17:45", "ExpectedDeparture": "17:50", "Platform": "2", "Route": "Delhi-Kochi"},
                    {"Train": "12617 Shatabdi", "Status": "Running", "Location": "Kochi", "Delay": "0 min",
                     "ExpectedArrival": "18:30", "ExpectedDeparture": "18:35", "Platform": "3", "Route": "Kochi-Bangalore"},
                    {"Train": "12618 Shatabdi", "Status": "Held", "Location": "Thrissur", "Delay": "22 min",
                     "ExpectedArrival": "19:45", "ExpectedDeparture": "19:50", "Platform": "4", "Route": "Bangalore-Kochi"},
                    {"Train": "12619 Jan Shatabdi", "Status": "Running", "Location": "Kochi", "Delay": "0 min",
                     "ExpectedArrival": "20:30", "ExpectedDeparture": "20:35", "Platform": "5", "Route": "Kochi-Thiruvananthapuram"},
                    {"Train": "12620 Duronto", "Status": "Delayed", "Location": "Kochi", "Delay": "12 min",
                     "ExpectedArrival": "21:45", "ExpectedDeparture": "21:50", "Platform": "6", "Route": "Kochi-Mumbai"},
                    {"Train": "12621 Vande Bharat", "Status": "Running", "Location": "Kochi", "Delay": "0 min",
                     "ExpectedArrival": "23:00", "ExpectedDeparture": "23:05", "Platform": "7", "Route": "Kochi-Chennai"}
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
            
            # Create table header
            table_header = dbc.Row([
                dbc.Col("Train", width=12, sm=1, className="fw-bold text-muted mb-2 mb-sm-0"),
                dbc.Col("Status", width=12, sm=1, className="fw-bold text-muted mb-2 mb-sm-0"),
                dbc.Col("Location", width=12, sm=2, className="fw-bold text-muted mb-2 mb-sm-0"),
                dbc.Col("Delay", width=12, sm=1, className="fw-bold text-muted mb-2 mb-sm-0"),
                dbc.Col("Arrival", width=12, sm=1, className="fw-bold text-muted mb-2 mb-sm-0"),
                dbc.Col("Departure", width=12, sm=1, className="fw-bold text-muted mb-2 mb-sm-0"),
                dbc.Col("Platform", width=12, sm=1, className="fw-bold text-muted mb-2 mb-sm-0"),
                dbc.Col("Actions", width=12, sm=2, className="fw-bold text-muted mb-2 mb-sm-0")
            ], className="mb-3 p-2 bg-light border-bottom")
            
            table_rows = [table_header]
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
                        ], width=12, sm=1, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            dbc.Badge(train["Status"], color=status_color, className="w-100")
                        ], width=12, sm=1, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            html.Span(train["Location"], className="text-truncate d-block")
                        ], width=12, sm=2, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            html.Span(train["Delay"], className="text-muted")
                        ], width=12, sm=1, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            html.Span(train.get("ExpectedArrival", "N/A"), className="text-info")
                        ], width=12, sm=1, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            html.Span(train.get("ExpectedDeparture", "N/A"), className="text-info")
                        ], width=12, sm=1, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            html.Span(f"P{train.get('Platform', 'N/A')}", className="text-warning")
                        ], width=12, sm=1, className="mb-2 mb-sm-0"),
                        dbc.Col([
                            dbc.Button("Details", size="sm", color="outline-primary", 
                                     className="w-100 w-sm-auto", id={"type": "train-details-btn", "index": len(table_rows)})
                        ], width=12, sm=2)
                    ], className="mb-2 p-2 border-bottom align-items-center")
                )
            
            return table_rows
        
        # Train Details Modal Callbacks
        @self.app.callback(
            [Output('train-details-modal', 'is_open'),
             Output('train-details-content', 'children')],
            [Input({'type': 'train-details-btn', 'index': dash.dependencies.ALL}, 'n_clicks'),
             Input('close-train-details', 'n_clicks')],
            [State('controller-select', 'value')],
            prevent_initial_call=True
        )
        def toggle_train_details(btn_clicks, close_clicks, controller):
            """Toggle train details modal and populate content."""
            ctx = callback_context
            if not ctx.triggered:
                return False, ""
            
            trigger_id = ctx.triggered[0]['prop_id']
            
            if 'close-train-details' in trigger_id:
                return False, ""
            
            if 'train-details-btn' in trigger_id:
                # Extract train index from button click
                btn_data = ctx.triggered[0]['value']
                if btn_data and btn_data > 0:
                    # Get train data for the selected section
                    section_data = {
                        "delhi": [
                            {"Train": "12001 Rajdhani", "Status": "Running", "Location": "New Delhi", "Delay": "0 min", 
                             "ExpectedArrival": "14:30", "ExpectedDeparture": "14:35", "Platform": "1", "Route": "Delhi-Mumbai",
                             "CoachCount": "18", "Speed": "130 km/h", "NextStation": "Ghaziabad", "ETA": "15:00"},
                            {"Train": "12002 Rajdhani", "Status": "Delayed", "Location": "Ghaziabad", "Delay": "15 min",
                             "ExpectedArrival": "15:45", "ExpectedDeparture": "15:50", "Platform": "2", "Route": "Mumbai-Delhi",
                             "CoachCount": "18", "Speed": "125 km/h", "NextStation": "New Delhi", "ETA": "15:45"},
                            {"Train": "12003 Shatabdi", "Status": "Running", "Location": "Hazrat Nizamuddin", "Delay": "0 min",
                             "ExpectedArrival": "16:20", "ExpectedDeparture": "16:25", "Platform": "3", "Route": "Delhi-Chandigarh",
                             "CoachCount": "8", "Speed": "140 km/h", "NextStation": "Panipat", "ETA": "17:00"},
                            {"Train": "12004 Shatabdi", "Status": "Held", "Location": "Anand Vihar", "Delay": "25 min",
                             "ExpectedArrival": "17:10", "ExpectedDeparture": "17:15", "Platform": "4", "Route": "Chandigarh-Delhi",
                             "CoachCount": "8", "Speed": "0 km/h", "NextStation": "New Delhi", "ETA": "17:35"},
                            {"Train": "12005 Jan Shatabdi", "Status": "Running", "Location": "Delhi Cantt", "Delay": "0 min",
                             "ExpectedArrival": "18:00", "ExpectedDeparture": "18:05", "Platform": "5", "Route": "Delhi-Agra",
                             "CoachCount": "12", "Speed": "110 km/h", "NextStation": "Mathura", "ETA": "19:30"},
                            {"Train": "12006 Duronto", "Status": "Running", "Location": "New Delhi", "Delay": "0 min",
                             "ExpectedArrival": "19:30", "ExpectedDeparture": "19:35", "Platform": "6", "Route": "Delhi-Bangalore",
                             "CoachCount": "22", "Speed": "120 km/h", "NextStation": "Agra", "ETA": "21:00"},
                            {"Train": "12007 Vande Bharat", "Status": "Delayed", "Location": "Ghaziabad", "Delay": "8 min",
                             "ExpectedArrival": "20:15", "ExpectedDeparture": "20:20", "Platform": "7", "Route": "Delhi-Varanasi",
                             "CoachCount": "16", "Speed": "135 km/h", "NextStation": "New Delhi", "ETA": "20:23"}
                        ]
                    }
                    
                    trains_data = section_data.get(controller, section_data["delhi"])
                    train_index = btn_data - 1
                    
                    if 0 <= train_index < len(trains_data):
                        train = trains_data[train_index]
                        
                        # Create detailed train information
                        content = dbc.Container([
                            dbc.Row([
                                dbc.Col([
                                    html.H4(f"{train['Train']}", className="text-primary mb-3"),
                                    dbc.Card([
                                        dbc.CardBody([
                                            dbc.Row([
                                                dbc.Col([
                                                    html.H6("Current Status", className="text-muted"),
                                                    dbc.Badge(train["Status"], color={
                                                        "Running": "success",
                                                        "Delayed": "warning", 
                                                        "Held": "danger",
                                                        "Cancelled": "secondary"
                                                    }.get(train["Status"], "info"))
                                                ], width=6),
                                                dbc.Col([
                                                    html.H6("Current Location", className="text-muted"),
                                                    html.P(train["Location"], className="mb-0 fw-bold")
                                                ], width=6)
                                            ], className="mb-3"),
                                            dbc.Row([
                                                dbc.Col([
                                                    html.H6("Delay", className="text-muted"),
                                                    html.P(train["Delay"], className="mb-0 fw-bold text-warning")
                                                ], width=4),
                                                dbc.Col([
                                                    html.H6("Platform", className="text-muted"),
                                                    html.P(f"Platform {train.get('Platform', 'N/A')}", className="mb-0 fw-bold text-info")
                                                ], width=4),
                                                dbc.Col([
                                                    html.H6("Route", className="text-muted"),
                                                    html.P(train.get("Route", "N/A"), className="mb-0 fw-bold")
                                                ], width=4)
                                            ], className="mb-3"),
                                            dbc.Row([
                                                dbc.Col([
                                                    html.H6("Expected Arrival", className="text-muted"),
                                                    html.P(train.get("ExpectedArrival", "N/A"), className="mb-0 fw-bold text-success")
                                                ], width=4),
                                                dbc.Col([
                                                    html.H6("Expected Departure", className="text-muted"),
                                                    html.P(train.get("ExpectedDeparture", "N/A"), className="mb-0 fw-bold text-success")
                                                ], width=4),
                                                dbc.Col([
                                                    html.H6("Next Station", className="text-muted"),
                                                    html.P(train.get("NextStation", "N/A"), className="mb-0 fw-bold")
                                                ], width=4)
                                            ], className="mb-3"),
                                            dbc.Row([
                                                dbc.Col([
                                                    html.H6("Coach Count", className="text-muted"),
                                                    html.P(train.get("CoachCount", "N/A"), className="mb-0 fw-bold")
                                                ], width=4),
                                                dbc.Col([
                                                    html.H6("Current Speed", className="text-muted"),
                                                    html.P(train.get("Speed", "N/A"), className="mb-0 fw-bold text-primary")
                                                ], width=4),
                                                dbc.Col([
                                                    html.H6("ETA to Next Station", className="text-muted"),
                                                    html.P(train.get("ETA", "N/A"), className="mb-0 fw-bold text-info")
                                                ], width=4)
                                            ])
                                        ])
                                    ])
                                ], width=12)
                            ])
                        ])
                        
                        return True, content
            
            return False, ""
        
        @self.app.callback(
            Output('recommendations-list', 'children'),
            [Input('interval-component', 'n_intervals'),
             Input('controller-select', 'value'),
             Input('optimize-btn', 'n_clicks'),
             Input('scenario-type', 'value'),
             Input('scenario-duration', 'value')]
        )
        def update_recommendations_list(n_intervals, controller, optimize_clicks, scenario_type, scenario_duration):
            """Update decision recommendations list based on section and optimization."""
            # Different recommendations for different sections
            section_recommendations = {
                "delhi": [
                    {
                        "id": "rec_1",
                        "type": "Delay",
                        "urgency": "High",
                        "description": "Delay Train 12002 by 10 minutes to resolve track conflict",
                        "confidence": 0.85,
                        "trains": ["12002"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Reroute",
                        "urgency": "Medium",
                        "description": "Reroute Train 12004 via alternative track due to maintenance",
                        "confidence": 0.72,
                        "trains": ["12004"]
                    },
                    {
                        "id": "rec_3",
                        "type": "Precedence",
                        "urgency": "Low", 
                        "description": "Allow Train 12001 to proceed ahead of Train 12003",
                        "confidence": 0.68,
                        "trains": ["12001", "12003"]
                    }
                ],
                "mumbai": [
                    {
                        "id": "rec_1",
                        "type": "Delay",
                        "urgency": "High",
                        "description": "Delay Train 12951 by 15 minutes due to signal failure",
                        "confidence": 0.90,
                        "trains": ["12951"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Reroute",
                        "urgency": "High",
                        "description": "Reroute Train 12953 via Western line due to track maintenance",
                        "confidence": 0.88,
                        "trains": ["12953"]
                    },
                    {
                        "id": "rec_3",
                        "type": "Speed",
                        "urgency": "Medium", 
                        "description": "Increase speed of Train 12952 to make up for delay",
                        "confidence": 0.75,
                        "trains": ["12952"]
                    }
                ],
                "chennai": [
                    {
                        "id": "rec_1",
                        "type": "Precedence",
                        "urgency": "Medium",
                        "description": "Allow Train 12621 to proceed ahead of Train 12622",
                        "confidence": 0.80,
                        "trains": ["12621", "12622"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Delay",
                        "urgency": "Low",
                        "description": "Delay Train 12625 by 5 minutes for platform clearance",
                        "confidence": 0.65,
                        "trains": ["12625"]
                    }
                ],
                "kolkata": [
                    {
                        "id": "rec_1",
                        "type": "Delay",
                        "urgency": "High",
                        "description": "Delay Train 12301 by 12 minutes to resolve track conflict",
                        "confidence": 0.88,
                        "trains": ["12301"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Reroute",
                        "urgency": "Medium",
                        "description": "Reroute Train 12304 via bypass line due to maintenance",
                        "confidence": 0.75,
                        "trains": ["12304"]
                    },
                    {
                        "id": "rec_3",
                        "type": "Speed",
                        "urgency": "Low", 
                        "description": "Increase speed of Train 12303 to make up for delay",
                        "confidence": 0.70,
                        "trains": ["12303"]
                    }
                ],
                "bangalore": [
                    {
                        "id": "rec_1",
                        "type": "Precedence",
                        "urgency": "Medium",
                        "description": "Allow Train 12649 to proceed ahead of Train 12650",
                        "confidence": 0.82,
                        "trains": ["12649", "12650"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Platform",
                        "urgency": "Low",
                        "description": "Move Train 12652 to Platform 3 for better efficiency",
                        "confidence": 0.68,
                        "trains": ["12652"]
                    }
                ],
                "hyderabad": [
                    {
                        "id": "rec_1",
                        "type": "Delay",
                        "urgency": "High",
                        "description": "Delay Train 12701 by 8 minutes to resolve track conflict",
                        "confidence": 0.87,
                        "trains": ["12701"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Reroute",
                        "urgency": "High",
                        "description": "Reroute Train 12704 via alternate line due to maintenance",
                        "confidence": 0.85,
                        "trains": ["12704"]
                    },
                    {
                        "id": "rec_3",
                        "type": "Speed",
                        "urgency": "Medium", 
                        "description": "Increase speed of Train 12703 to make up for delay",
                        "confidence": 0.73,
                        "trains": ["12703"]
                    }
                ],
                "pune": [
                    {
                        "id": "rec_1",
                        "type": "Delay",
                        "urgency": "High",
                        "description": "Delay Train 12901 by 20 minutes due to signal failure",
                        "confidence": 0.92,
                        "trains": ["12901"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Reroute",
                        "urgency": "Medium",
                        "description": "Reroute Train 12905 via alternate route due to congestion",
                        "confidence": 0.78,
                        "trains": ["12905"]
                    },
                    {
                        "id": "rec_3",
                        "type": "Speed",
                        "urgency": "Low", 
                        "description": "Increase speed of Train 12907 to make up for delay",
                        "confidence": 0.71,
                        "trains": ["12907"]
                    }
                ],
                "ahmedabad": [
                    {
                        "id": "rec_1",
                        "type": "Precedence",
                        "urgency": "Medium",
                        "description": "Allow Train 12951 to proceed ahead of Train 12952",
                        "confidence": 0.79,
                        "trains": ["12951", "12952"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Platform",
                        "urgency": "Low",
                        "description": "Move Train 12955 to Platform 2 for better efficiency",
                        "confidence": 0.66,
                        "trains": ["12955"]
                    }
                ],
                "jaipur": [
                    {
                        "id": "rec_1",
                        "type": "Speed",
                        "urgency": "Medium",
                        "description": "Increase speed of Train 12954 to make up for delay",
                        "confidence": 0.76,
                        "trains": ["12954"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Platform",
                        "urgency": "Low",
                        "description": "Move Train 12953 to Platform 1 for better efficiency",
                        "confidence": 0.69,
                        "trains": ["12953"]
                    }
                ],
                "lucknow": [
                    {
                        "id": "rec_1",
                        "type": "Delay",
                        "urgency": "High",
                        "description": "Delay Train 12301 by 14 minutes to resolve track conflict",
                        "confidence": 0.89,
                        "trains": ["12301"]
                    },
                    {
                        "id": "rec_2", 
                        "type": "Reroute",
                        "urgency": "High",
                        "description": "Reroute Train 12304 via bypass line due to maintenance",
                        "confidence": 0.86,
                        "trains": ["12304"]
                    },
                    {
                        "id": "rec_3",
                        "type": "Speed",
                        "urgency": "Medium", 
                        "description": "Increase speed of Train 12305 to make up for delay",
                        "confidence": 0.74,
                        "trains": ["12305"]
                    }
                ]
            }
            
            # Get recommendations for selected section
            recommendations = section_recommendations.get(controller, section_recommendations["delhi"]).copy()

            # Adjust recommendations based on scenario selection
            # Only lightweight heuristic adjustments to keep UI responsive
            scenario_type = (scenario_type or "").lower()
            try:
                duration = int(scenario_duration) if scenario_duration is not None else 0
            except Exception:
                duration = 0

            def create_scenario_recommendations(s_type: str, hours: int):
                base_conf = 0.78
                many = 4 if hours >= 6 else 3
                if s_type == "delay_cascade":
                    return [
                        {"id": f"sc_delay_{i}", "type": "Delay", "urgency": "High", "description": f"Stagger departures by {10+i*2} minutes on conflicted corridors (cascade mitigation)", "confidence": min(0.98, base_conf + 0.1)} for i in range(2)
                    ] + [
                        {"id": "sc_prec_1", "type": "Precedence", "urgency": "High", "description": "Grant precedence to time-critical services to break delay chain", "confidence": min(0.96, base_conf + 0.08)}
                    ]
                if s_type == "track_closure":
                    return [
                        {"id": f"sc_rr_{i}", "type": "Reroute", "urgency": "High", "description": "Divert via alternate line; enforce lower headway on open tracks (closure bypass)", "confidence": min(0.97, base_conf + 0.09)} for i in range(2)
                    ] + [
                        {"id": "sc_plat_1", "type": "Platform", "urgency": "Medium", "description": "Reassign platforms to minimize cross movements near closure", "confidence": min(0.93, base_conf + 0.05)}
                    ]
                if s_type == "weather_impact":
                    return [
                        {"id": "sc_speed_1", "type": "Speed", "urgency": "Medium", "description": "Apply speed restriction and extend dwell times (weather contingency)", "confidence": min(0.92, base_conf + 0.04)},
                        {"id": "sc_delay_1", "type": "Delay", "urgency": "Medium", "description": "Insert buffers on exposed sections to absorb variability", "confidence": min(0.9, base_conf + 0.03)},
                        {"id": "sc_prec_2", "type": "Precedence", "urgency": "Low", "description": "Prioritize EMUs over long-distance during heavy rain", "confidence": min(0.88, base_conf + 0.02)}
                    ]
                if s_type == "maintenance_block":
                    return [
                        {"id": "sc_rr_2", "type": "Reroute", "urgency": "High", "description": "Bypass block section; realign timetables around work window", "confidence": min(0.96, base_conf + 0.07)},
                        {"id": "sc_plat_2", "type": "Platform", "urgency": "High", "description": "Consolidate platforms to reduce crossover conflicts", "confidence": min(0.95, base_conf + 0.06)},
                        {"id": "sc_delay_2", "type": "Delay", "urgency": "Medium", "description": "Hold low-priority trains to protect throughput", "confidence": min(0.92, base_conf + 0.04)}
                    ]
                return []

            scenario_recs = create_scenario_recommendations(scenario_type, duration)
            if scenario_recs:
                # Replace baseline section recs with scenario-driven set so it clearly changes with situation
                recommendations = scenario_recs

            # Longer durations slightly increase urgency
            if duration >= 6:
                for rec in recommendations:
                    if rec["urgency"] == "Low":
                        rec["urgency"] = "Medium"
            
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
                                                 id={"type": "decision-action", "action": "accept", "id": rec['id']}, n_clicks=0),
                                        dbc.Button("Reject", size="sm", color="danger", 
                                                 className="me-1 mb-1 mb-md-0",
                                                 id={"type": "decision-action", "action": "reject", "id": rec['id']}, n_clicks=0),
                                        dbc.Button("Override", size="sm", color="warning", 
                                                 className="mb-1 mb-md-0",
                                                 id={"type": "decision-action", "action": "override", "id": rec['id']}, n_clicks=0)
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
                    html.I(className="fas fa-check-circle me-2 text-success"),
                    html.Span(
                        f"Optimization completed successfully! Run #{optimize_clicks} - All metrics updated.",
                        className="text-dark fw-bold fs-5"
                    )
                ], color="success", className="mb-0 border border-success border-2 shadow-sm",
                   style={"backgroundColor": "#d8f3dc"})
            return ""
        
        # Report Generation Callback
        @self.app.callback(
            Output('report-btn', 'children'),
            [Input('report-btn', 'n_clicks')],
            [State('controller-select', 'value')]
        )
        def generate_report(n_clicks, controller):
            """Generate and download railway traffic report."""
            if n_clicks is None or n_clicks == 0:
                return "Generate Report"
            
            # Create report data
            report_data = self._create_report_data(controller)
            
            # Generate CSV content
            csv_content = self._generate_csv_report(report_data)
            
            # Create download link
            import base64
            from io import StringIO
            
            csv_string = StringIO()
            csv_string.write(csv_content)
            csv_string.seek(0)
            
            # Encode CSV content for download
            csv_b64 = base64.b64encode(csv_string.getvalue().encode()).decode()
            
            # Return download link
            return html.A(
                "📊 Download Report",
                href=f"data:text/csv;base64,{csv_b64}",
                download=f"railway_traffic_report_{controller}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                className="btn btn-secondary",
                style={"text-decoration": "none", "color": "white"}
            )
        
        # Decision History Callback
        @self.app.callback(
            Output('decision-history', 'children'),
            Input({'type': 'decision-action', 'action': ALL, 'id': ALL}, 'n_clicks'),
            prevent_initial_call=True
        )
        def update_decision_history(_n_clicks):
            """Update decision history based on button clicks."""
            ctx = callback_context
            if not ctx.triggered:
                return dash.no_update
            import json
            btn = json.loads(ctx.triggered[0]['prop_id'].split('.')[0])
            action = btn.get('action', 'unknown')
            rec_id = btn.get('id', 'rec_1')
            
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
            [Output('scenario-results', 'children'),
             Output('scenario-count', 'children')],
            [Input('run-scenario-btn', 'n_clicks'),
             Input('save-scenario-btn', 'n_clicks')],
            [State('scenario-type', 'value'),
             State('scenario-duration', 'value'),
             State('scenario-name', 'value')],
            prevent_initial_call=True
        )
        def run_scenario_analysis(run_clicks, save_clicks, scenario_type, duration, scenario_name):
            """Run scenario analysis and display results."""
            ctx = callback_context
            
            if not ctx.triggered:
                return html.Div("Click 'Run Scenario' to start analysis"), str(len(self.saved_scenarios))
            
            trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if trigger_id == 'save-scenario-btn' and save_clicks:
                # Save scenario
                try:
                    self._save_scenario(scenario_type, int(duration) if duration is not None else 0, scenario_name)
                    return dbc.Alert([
                        html.I(className="fas fa-check-circle me-2"),
                        "Scenario saved successfully"
                    ], color="success", className="mb-3", dismissable=True), str(len(self.saved_scenarios))
                except Exception as e:
                    return dbc.Alert([
                        html.I(className="fas fa-exclamation-triangle me-2"),
                        f"Failed to save scenario: {e}"
                    ], color="danger", className="mb-3", dismissable=True), str(len(self.saved_scenarios))
            
            if trigger_id == 'run-scenario-btn' and run_clicks:
                # Run scenario analysis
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

                card = dbc.Card([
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

                return card, str(len(self.saved_scenarios))
            
            return html.Div("Click 'Run Scenario' to start analysis"), str(len(self.saved_scenarios))
        
        @self.app.callback(
            Output('scenario-history-list', 'children', allow_duplicate=True),
            [Input('save-scenario-btn', 'n_clicks'),
             Input('run-scenario-btn', 'n_clicks'),
             Input('delete-scenario-0', 'n_clicks'),
             Input('delete-scenario-1', 'n_clicks'),
             Input('delete-scenario-2', 'n_clicks'),
             Input('delete-scenario-3', 'n_clicks'),
             Input('delete-scenario-4', 'n_clicks'),
             Input('delete-scenario-5', 'n_clicks'),
             Input('delete-scenario-6', 'n_clicks'),
             Input('delete-scenario-7', 'n_clicks'),
             Input('delete-scenario-8', 'n_clicks'),
             Input('delete-scenario-9', 'n_clicks')],
            prevent_initial_call=True
        )
        def update_scenario_history(*args):
            """Update the scenario history list, including delete actions."""
            ctx = callback_context
            if not ctx.triggered:
                return dash.no_update
            
            # Handle delete actions
            if any('delete-scenario-' in trigger_id for trigger_id in ctx.triggered):
                for trigger in ctx.triggered:
                    if 'delete-scenario-' in trigger['prop_id']:
                        scenario_index = int(trigger['prop_id'].split('-')[-1])
                        self._delete_scenario(scenario_index)
                        break
            
            # Return the updated history cards
            return self._get_scenario_history_cards()
        
        # Dynamic callbacks for scenario history buttons
        def create_scenario_button_callbacks(self):
            """Create dynamic callbacks for scenario history buttons."""
            # This will be called to set up dynamic callbacks for load/delete buttons
            pass
        
        @self.app.callback(
            [Output('scenario-type', 'value'),
             Output('scenario-duration', 'value'),
             Output('scenario-name', 'value')],
            [Input('load-scenario-0', 'n_clicks'),
             Input('load-scenario-1', 'n_clicks'),
             Input('load-scenario-2', 'n_clicks'),
             Input('load-scenario-3', 'n_clicks'),
             Input('load-scenario-4', 'n_clicks'),
             Input('load-scenario-5', 'n_clicks'),
             Input('load-scenario-6', 'n_clicks'),
             Input('load-scenario-7', 'n_clicks'),
             Input('load-scenario-8', 'n_clicks'),
             Input('load-scenario-9', 'n_clicks')]
        )
        def load_scenario(*args):
            """Load a scenario configuration."""
            ctx = callback_context
            
            if not ctx.triggered or not any(args):
                return dash.no_update, dash.no_update, dash.no_update
            
            # Get the button that was clicked
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            if 'load-scenario-' in button_id:
                scenario_index = int(button_id.split('-')[-1])
                scenario = self._load_scenario(scenario_index)
                
                if scenario:
                    return scenario['type'], scenario['duration'], scenario['name']
            
            return dash.no_update, dash.no_update, dash.no_update
        
        @self.app.callback(
            Output('scenario-history-list', 'children', allow_duplicate=True),
            [Input('delete-scenario-0', 'n_clicks'),
             Input('delete-scenario-1', 'n_clicks'),
             Input('delete-scenario-2', 'n_clicks'),
             Input('delete-scenario-3', 'n_clicks'),
             Input('delete-scenario-4', 'n_clicks'),
             Input('delete-scenario-5', 'n_clicks'),
             Input('delete-scenario-6', 'n_clicks'),
             Input('delete-scenario-7', 'n_clicks'),
             Input('delete-scenario-8', 'n_clicks'),
             Input('delete-scenario-9', 'n_clicks')],
            prevent_initial_call=True
        )
        def delete_scenario(*args):
            """Delete a scenario."""
            ctx = callback_context
            
            if not ctx.triggered or not any(args):
                return dash.no_update
            
            # Get the button that was clicked
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            if 'delete-scenario-' in button_id:
                scenario_index = int(button_id.split('-')[-1])
                self._delete_scenario(scenario_index)
                
                # Refresh the history list
                return self._get_scenario_history_cards()
            
            return dash.no_update
        
        def _get_scenario_history_cards(self):
            """Get scenario history cards for display."""
            if not self.saved_scenarios:
                return html.Div([
                    html.Div([
                        html.I(className="fas fa-history fa-2x text-muted mb-3"),
                        html.P("No saved scenarios yet", className="text-muted text-center mb-2"),
                        html.Small("Save scenarios to see them here for future reference", 
                                 className="text-muted text-center d-block")
                    ], className="text-center py-4")
                ])
            
            history_cards = []
            for i, scenario in enumerate(self.saved_scenarios):
                # Create scenario card
                scenario_card = dbc.Card([
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.H6([
                                    html.I(className="fas fa-cog me-2"),
                                    scenario.get('name', f"Scenario {i+1}")
                                ], className="mb-2"),
                                html.P([
                                    html.Strong("Type: "), 
                                    scenario['type'].replace('_', ' ').title()
                                ], className="mb-1"),
                                html.P([
                                    html.Strong("Duration: "), 
                                    f"{scenario['duration']} hours"
                                ], className="mb-1"),
                                html.P([
                                    html.Strong("Created: "), 
                                    scenario['created_at']
                                ], className="mb-1 text-muted small")
                            ], width=12, lg=8, className="mb-3 mb-lg-0"),
                            dbc.Col([
                                dbc.ButtonGroup([
                                    dbc.Button("Load", size="sm", color="primary", 
                                             id=f"load-scenario-{i}", className="me-1 mb-1"),
                                    dbc.Button("Delete", size="sm", color="danger", 
                                             id=f"delete-scenario-{i}", className="mb-1")
                                ], vertical=True, className="w-100")
                            ], width=12, lg=4)
                        ])
                    ])
                ], className="mb-3")
                
                history_cards.append(scenario_card)
            
            return history_cards
        
        @self.app.callback(
            Output('performance-trends-chart', 'figure'),
            [Input('interval-component', 'n_intervals')]
        )
        def update_performance_trends_chart(n_intervals):
            """Update performance trends chart."""
            hours = list(range(24))
            on_time_performance = [85 + (i % 3) * 2 for i in hours]
            avg_delay = [15 - (i % 4) for i in hours]
            
            # Ensure values are within reasonable bounds
            on_time_performance = [max(0, min(100, val)) for val in on_time_performance]
            avg_delay = [max(0, val) for val in avg_delay]
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=hours, 
                y=on_time_performance, 
                mode='lines+markers', 
                name='On-Time %',
                line=dict(color='#28a745', width=3),
                marker=dict(size=6)
            ))
            fig.add_trace(go.Scatter(
                x=hours, 
                y=avg_delay, 
                mode='lines+markers', 
                name='Avg Delay (min)', 
                yaxis='y2',
                line=dict(color='#dc3545', width=3),
                marker=dict(size=6)
            ))
            
            fig.update_layout(
                title="24-Hour Performance Trends",
                xaxis_title="Hour of Day",
                yaxis=dict(title="On-Time Performance (%)", range=[0, 100]),
                yaxis2=dict(title="Average Delay (minutes)", overlaying='y', side='right'),
                height=520,
                autosize=True,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                margin=dict(t=60, b=60, l=60, r=60),
                legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='left', x=0),
                hovermode='x unified'
            )
            fig.update_xaxes(showgrid=True, gridcolor='rgba(255,255,255,0.1)')
            fig.update_yaxes(showgrid=True, gridcolor='rgba(255,255,255,0.1)')
            
            return fig
        
        @self.app.callback(
            Output('resource-utilization-chart', 'figure'),
            [Input('interval-component', 'n_intervals')]
        )
        def update_resource_utilization_chart(n_intervals):
            """Update resource utilization chart."""
            resources = ['Tracks', 'Platforms', 'Signals', 'Stations', 'Maintenance']
            utilization = [85, 72, 91, 68, 45]
            
            fig = go.Figure(data=[go.Bar(
                x=resources,
                y=utilization,
                marker_color=['#dc3545' if u > 90 else '#ffc107' if u > 70 else '#28a745' for u in utilization],
                text=[f"{u}%" for u in utilization],
                textposition='outside',
                cliponaxis=False
            )])
            
            fig.update_layout(
                title="Resource Utilization (%)",
                xaxis_title="Resource Type",
                yaxis_title="Utilization %",
                yaxis=dict(range=[0, 100]),
                height=520,
                autosize=True,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                margin=dict(t=60, b=60, l=60, r=40),
                uniformtext_minsize=10,
                uniformtext_mode='hide'
            )
            fig.update_xaxes(automargin=True)
            fig.update_yaxes(automargin=True)
            
            return fig
        
        @self.app.callback(
            Output('conflict-analysis-chart', 'figure'),
            [Input('interval-component', 'n_intervals')]
        )
        def update_conflict_analysis_chart(n_intervals):
            """Update conflict analysis chart."""
            conflict_types = ['Track Conflicts', 'Platform Conflicts', 'Signal Conflicts', 'Schedule Conflicts']
            conflicts = [3, 2, 1, 4]
            resolved = [2, 2, 1, 3]
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                name='Active',
                x=conflict_types,
                y=conflicts,
                marker_color='#dc3545',
                text=conflicts,
                textposition='outside',
                cliponaxis=False
            ))
            fig.add_trace(go.Bar(
                name='Resolved',
                x=conflict_types,
                y=resolved,
                marker_color='#28a745',
                text=resolved,
                textposition='outside',
                cliponaxis=False
            ))
            
            fig.update_layout(
                title="Conflict Analysis",
                xaxis_title="Conflict Type",
                yaxis_title="Number of Conflicts",
                barmode='group', bargap=0.25,
                height=540,
                autosize=True,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                margin=dict(t=60, b=80, l=60, r=40),
                uniformtext_minsize=10,
                uniformtext_mode='hide',
                legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
            )
            fig.update_xaxes(tickangle=-15, automargin=True)
            fig.update_yaxes(automargin=True, showgrid=True, gridcolor='rgba(255,255,255,0.1)')
            
            return fig
    
    def _create_sample_data(self) -> Dict[str, Any]:
        """Create sample data for demonstration."""
        return {
            'trains': [],
            'tracks': [],
            'stations': [],
            'performance_metrics': []
        }
    
    def _create_report_data(self, controller: str) -> Dict[str, Any]:
        """Create comprehensive report data for the selected controller section."""
        current_time = datetime.now()
        
        # Section-specific data
        section_data = {
            "delhi": {
                "section_name": "Delhi Section",
                "trains": [
                    {"train_id": "12345", "status": "Running", "location": "Delhi Central", "delay": 0, "priority": "High"},
                    {"train_id": "12346", "status": "Delayed", "location": "Ghaziabad", "delay": 15, "priority": "Medium"},
                    {"train_id": "12347", "status": "Running", "location": "New Delhi", "delay": 0, "priority": "High"},
                    {"train_id": "12348", "status": "Held", "location": "Anand Vihar", "delay": 25, "priority": "Low"},
                    {"train_id": "12349", "status": "Running", "location": "Delhi Cantt", "delay": 5, "priority": "Medium"}
                ],
                "tracks": [
                    {"track_id": "Track 1", "utilization": 85, "status": "Active"},
                    {"track_id": "Track 2", "utilization": 92, "status": "Active"},
                    {"track_id": "Track 3", "utilization": 78, "status": "Active"},
                    {"track_id": "Track 4", "utilization": 88, "status": "Maintenance"},
                    {"track_id": "Track 5", "utilization": 95, "status": "Active"}
                ],
                "metrics": {
                    "on_time_performance": 87.5,
                    "average_delay": 12.3,
                    "throughput": 24.7,
                    "active_conflicts": 3,
                    "total_trains": 57
                }
            },
            "mumbai": {
                "section_name": "Mumbai Section",
                "trains": [
                    {"train_id": "22345", "status": "Running", "location": "Mumbai Central", "delay": 0, "priority": "High"},
                    {"train_id": "22346", "status": "Delayed", "location": "Thane", "delay": 20, "priority": "High"},
                    {"train_id": "22347", "status": "Running", "location": "Bandra", "delay": 0, "priority": "Medium"},
                    {"train_id": "22348", "status": "Held", "location": "Kalyan", "delay": 30, "priority": "Low"},
                    {"train_id": "22349", "status": "Running", "location": "Dadar", "delay": 8, "priority": "Medium"}
                ],
                "tracks": [
                    {"track_id": "Track A", "utilization": 78, "status": "Active"},
                    {"track_id": "Track B", "utilization": 88, "status": "Active"},
                    {"track_id": "Track C", "utilization": 82, "status": "Active"},
                    {"track_id": "Track D", "utilization": 91, "status": "Active"},
                    {"track_id": "Track E", "utilization": 87, "status": "Maintenance"}
                ],
                "metrics": {
                    "on_time_performance": 82.1,
                    "average_delay": 18.7,
                    "throughput": 28.3,
                    "active_conflicts": 5,
                    "total_trains": 63
                }
            },
            "chennai": {
                "section_name": "Chennai Section",
                "trains": [
                    {"train_id": "32345", "status": "Running", "location": "Chennai Central", "delay": 0, "priority": "High"},
                    {"train_id": "32346", "status": "Delayed", "location": "Tambaram", "delay": 10, "priority": "Medium"},
                    {"train_id": "32347", "status": "Running", "location": "Egmore", "delay": 0, "priority": "High"},
                    {"train_id": "32348", "status": "Held", "location": "Chengalpattu", "delay": 15, "priority": "Low"},
                    {"train_id": "32349", "status": "Running", "location": "Tiruvallur", "delay": 3, "priority": "Medium"}
                ],
                "tracks": [
                    {"track_id": "Track X", "utilization": 72, "status": "Active"},
                    {"track_id": "Track Y", "utilization": 85, "status": "Active"},
                    {"track_id": "Track Z", "utilization": 79, "status": "Active"},
                    {"track_id": "Track W", "utilization": 83, "status": "Active"},
                    {"track_id": "Track V", "utilization": 89, "status": "Maintenance"}
                ],
                "metrics": {
                    "on_time_performance": 91.2,
                    "average_delay": 8.9,
                    "throughput": 22.1,
                    "active_conflicts": 1,
                    "total_trains": 48
                }
            }
        }
        
        return {
            "section_info": section_data.get(controller, section_data["delhi"]),
            "report_metadata": {
                "generated_at": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "report_id": f"RPT_{controller.upper()}_{current_time.strftime('%Y%m%d_%H%M%S')}",
                "controller": controller.title()
            }
        }
    
    def _generate_csv_report(self, report_data: Dict[str, Any]) -> str:
        """Generate CSV content for the railway traffic report."""
        section_info = report_data["section_info"]
        metadata = report_data["report_metadata"]
        
        csv_lines = []
        
        # Report Header
        csv_lines.append("INDIAN RAILWAYS TRAFFIC MANAGEMENT SYSTEM - TRAFFIC REPORT")
        csv_lines.append(f"Generated: {metadata['generated_at']}")
        csv_lines.append(f"Report ID: {metadata['report_id']}")
        csv_lines.append(f"Section: {section_info['section_name']}")
        csv_lines.append("")
        
        # Performance Metrics Section
        csv_lines.append("PERFORMANCE METRICS")
        csv_lines.append("Metric,Value,Unit")
        metrics = section_info["metrics"]
        csv_lines.append(f"On-Time Performance,{metrics['on_time_performance']:.1f},%")
        csv_lines.append(f"Average Delay,{metrics['average_delay']:.1f},minutes")
        csv_lines.append(f"Throughput,{metrics['throughput']:.1f},trains/hour")
        csv_lines.append(f"Active Conflicts,{metrics['active_conflicts']},count")
        csv_lines.append(f"Total Trains,{metrics['total_trains']},count")
        csv_lines.append("")
        
        # Train Status Section
        csv_lines.append("TRAIN STATUS")
        csv_lines.append("Train ID,Status,Location,Delay (min),Priority")
        for train in section_info["trains"]:
            csv_lines.append(f"{train['train_id']},{train['status']},{train['location']},{train['delay']},{train['priority']}")
        csv_lines.append("")
        
        # Track Utilization Section
        csv_lines.append("TRACK UTILIZATION")
        csv_lines.append("Track ID,Utilization (%),Status")
        for track in section_info["tracks"]:
            csv_lines.append(f"{track['track_id']},{track['utilization']},{track['status']}")
        csv_lines.append("")
        
        # Summary Section
        csv_lines.append("SUMMARY")
        csv_lines.append(f"Report generated for {section_info['section_name']}")
        csv_lines.append(f"Total trains monitored: {len(section_info['trains'])}")
        csv_lines.append(f"Active tracks: {len([t for t in section_info['tracks'] if t['status'] == 'Active'])}")
        csv_lines.append(f"Tracks under maintenance: {len([t for t in section_info['tracks'] if t['status'] == 'Maintenance'])}")
        csv_lines.append(f"Delayed trains: {len([t for t in section_info['trains'] if t['status'] == 'Delayed'])}")
        csv_lines.append(f"Held trains: {len([t for t in section_info['trains'] if t['status'] == 'Held'])}")
        
        return "\n".join(csv_lines)
    
    def _load_saved_scenarios(self) -> List[Dict[str, Any]]:
        """Load saved scenarios from JSON file."""
        if os.path.exists(self.scenarios_file):
            try:
                with open(self.scenarios_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                return []
        return []
    
    def _save_scenarios(self):
        """Save scenarios to JSON file."""
        try:
            with open(self.scenarios_file, 'w') as f:
                json.dump(self.saved_scenarios, f, indent=2)
        except Exception as e:
            print(f"Error saving scenarios: {e}")
    
    def _save_scenario(self, scenario_type: str, duration: int, scenario_name: str = None):
        """Save a new scenario configuration."""
        current_time = datetime.now()
        
        # Generate scenario name if not provided
        if not scenario_name or scenario_name.strip() == "":
            scenario_name = f"{scenario_type.replace('_', ' ').title()} - {current_time.strftime('%Y-%m-%d %H:%M')}"
        
        # Create scenario data
        scenario_data = {
            "id": f"scenario_{len(self.saved_scenarios) + 1}_{int(current_time.timestamp())}",
            "name": scenario_name.strip(),
            "type": scenario_type,
            "duration": duration,
            "created_at": current_time.strftime("%Y-%m-%d %H:%M:%S"),
            "created_timestamp": current_time.timestamp()
        }
        
        # Add to saved scenarios
        self.saved_scenarios.append(scenario_data)
        
        # Save to file
        self._save_scenarios()
        
        print(f"Scenario saved: {scenario_name}")
    
    def _delete_scenario(self, scenario_index: int):
        """Delete a scenario by index."""
        if 0 <= scenario_index < len(self.saved_scenarios):
            deleted_scenario = self.saved_scenarios.pop(scenario_index)
            self._save_scenarios()
            print(f"Scenario deleted: {deleted_scenario.get('name', 'Unknown')}")
    
    def _load_scenario(self, scenario_index: int) -> Dict[str, Any]:
        """Load a scenario by index."""
        if 0 <= scenario_index < len(self.saved_scenarios):
            return self.saved_scenarios[scenario_index]
        return None
    
    def run(self, debug=True, port=8050):
        """Run the dashboard."""
        self.app.run(debug=debug, port=port)


# Create and run the dashboard
if __name__ == "__main__":
    dashboard = RailwayDashboard()
    dashboard.run()
