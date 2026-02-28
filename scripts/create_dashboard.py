#!/usr/bin/env python3
"""
Create CloudWatch Dashboard for CCWB Quota Monitoring
"""

import boto3
import json

REGION = "us-west-2"
DASHBOARD_NAME = "CCWB-UserLevel-QuotaMonitoring"

def create_dashboard_body():
    """Create dashboard JSON matching official CCWB layout"""

    return {
        "start": "-P2D",  # Last 2 days
        "periodOverride": "inherit",
        "widgets": [
            # Row 1: Current Usage Numbers
            {
                "type": "metric",
                "x": 0, "y": 0, "width": 6, "height": 4,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "UserMonthlyTokens", "UserEmail", "john.doe@company.com",
                         {"stat": "Maximum", "label": "John Doe"}]
                    ],
                    "view": "singleValue",
                    "region": REGION,
                    "title": "John Doe - Monthly Tokens",
                    "period": 300,
                    "sparkline": True,
                    "setPeriodToTimeRange": True
                }
            },
            {
                "type": "metric",
                "x": 6, "y": 0, "width": 6, "height": 4,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "UserMonthlyTokens", "UserEmail", "jane.smith@company.com",
                         {"stat": "Maximum", "label": "Jane Smith"}]
                    ],
                    "view": "singleValue",
                    "region": REGION,
                    "title": "Jane Smith - Monthly Tokens",
                    "period": 300,
                    "sparkline": True,
                    "setPeriodToTimeRange": True
                }
            },
            {
                "type": "metric",
                "x": 12, "y": 0, "width": 6, "height": 4,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "UserMonthlyTokens", "UserEmail", "unknown@company.com",
                         {"stat": "Maximum", "label": "Unknown User"}]
                    ],
                    "view": "singleValue",
                    "region": REGION,
                    "title": "Unknown User - Monthly Tokens",
                    "period": 300,
                    "sparkline": True,
                    "setPeriodToTimeRange": True
                }
            },
            {
                "type": "metric",
                "x": 18, "y": 0, "width": 6, "height": 4,
                "properties": {
                    "metrics": [
                        [{"expression": "SUM(METRICS())", "label": "Total Tokens", "id": "total"}],
                        ["CCWB/UserQuota", "UserMonthlyTokens", "UserEmail", "john.doe@company.com",
                         {"stat": "Maximum", "visible": False, "id": "m1"}],
                        ["...", "jane.smith@company.com", {"stat": "Maximum", "visible": False, "id": "m2"}],
                        ["...", "unknown@company.com", {"stat": "Maximum", "visible": False, "id": "m3"}]
                    ],
                    "view": "singleValue",
                    "region": REGION,
                    "title": "Total Monthly Tokens (All Users)",
                    "period": 300,
                    "sparkline": True,
                    "setPeriodToTimeRange": True
                }
            },

            # Row 2: Quota Percentage Gauges
            {
                "type": "metric",
                "x": 0, "y": 4, "width": 6, "height": 6,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "MonthlyUsagePercent", "UserEmail", "john.doe@company.com",
                         {"stat": "Maximum"}]
                    ],
                    "view": "gauge",
                    "region": REGION,
                    "title": "John Doe - Monthly Quota %",
                    "period": 300,
                    "yAxis": {"left": {"min": 0, "max": 100}},
                    "annotations": {
                        "horizontal": [
                            {"value": 80, "label": "Warning", "color": "#ff9900"},
                            {"value": 95, "label": "Critical", "color": "#d13212"}
                        ]
                    },
                    "setPeriodToTimeRange": True
                }
            },
            {
                "type": "metric",
                "x": 6, "y": 4, "width": 6, "height": 6,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "MonthlyUsagePercent", "UserEmail", "jane.smith@company.com",
                         {"stat": "Maximum"}]
                    ],
                    "view": "gauge",
                    "region": REGION,
                    "title": "Jane Smith - Monthly Quota %",
                    "period": 300,
                    "yAxis": {"left": {"min": 0, "max": 100}},
                    "annotations": {
                        "horizontal": [
                            {"value": 80, "label": "Warning", "color": "#ff9900"},
                            {"value": 95, "label": "Critical", "color": "#d13212"}
                        ]
                    },
                    "setPeriodToTimeRange": True
                }
            },
            {
                "type": "metric",
                "x": 12, "y": 4, "width": 6, "height": 6,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "MonthlyUsagePercent", "UserEmail", "unknown@company.com",
                         {"stat": "Maximum"}]
                    ],
                    "view": "gauge",
                    "region": REGION,
                    "title": "Unknown User - Monthly Quota %",
                    "period": 300,
                    "yAxis": {"left": {"min": 0, "max": 100}},
                    "annotations": {
                        "horizontal": [
                            {"value": 80, "label": "Warning", "color": "#ff9900"},
                            {"value": 95, "label": "Critical", "color": "#d13212"}
                        ]
                    },
                    "setPeriodToTimeRange": True
                }
            },

            # Row 3: Time Series - Monthly Usage
            {
                "type": "metric",
                "x": 0, "y": 10, "width": 12, "height": 6,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "UserMonthlyTokens", "UserEmail", "john.doe@company.com",
                         {"label": "John Doe"}],
                        ["...", "jane.smith@company.com", {"label": "Jane Smith"}],
                        ["...", "unknown@company.com", {"label": "Unknown User"}]
                    ],
                    "view": "timeSeries",
                    "stacked": False,
                    "region": REGION,
                    "title": "Monthly Token Usage Trend",
                    "period": 3600,
                    "yAxis": {"left": {"label": "Tokens", "showUnits": False}},
                    "stat": "Maximum",
                    "setPeriodToTimeRange": True,
                    "annotations": {
                        "horizontal": [
                            {"label": "John Doe Limit (500M)", "value": 500000000, "color": "#2ca02c"},
                            {"label": "Jane Smith Limit (300M)", "value": 300000000, "color": "#ff7f0e"},
                            {"label": "Unknown Limit (225M)", "value": 225000000, "color": "#d62728"}
                        ]
                    }
                }
            },
            {
                "type": "metric",
                "x": 12, "y": 10, "width": 12, "height": 6,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "MonthlyUsagePercent", "UserEmail", "john.doe@company.com",
                         {"label": "John Doe"}],
                        ["...", "jane.smith@company.com", {"label": "Jane Smith"}],
                        ["...", "unknown@company.com", {"label": "Unknown User"}]
                    ],
                    "view": "timeSeries",
                    "stacked": False,
                    "region": REGION,
                    "title": "Monthly Quota Usage % Trend",
                    "period": 3600,
                    "yAxis": {"left": {"label": "Percentage", "min": 0, "max": 100}},
                    "stat": "Maximum",
                    "setPeriodToTimeRange": True,
                    "annotations": {
                        "horizontal": [
                            {"label": "Warning Threshold", "value": 80, "color": "#ff9900"},
                            {"label": "Critical Threshold", "value": 95, "color": "#d13212"}
                        ]
                    }
                }
            },

            # Row 4: User Comparison
            {
                "type": "metric",
                "x": 0, "y": 16, "width": 12, "height": 6,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "UserMonthlyTokens", "UserEmail", "john.doe@company.com",
                         {"stat": "Maximum", "label": "John Doe (Limit: 500M)"}],
                        ["...", "jane.smith@company.com",
                         {"stat": "Maximum", "label": "Jane Smith (Limit: 300M)"}],
                        ["...", "unknown@company.com",
                         {"stat": "Maximum", "label": "Unknown (Limit: 225M)"}]
                    ],
                    "view": "bar",
                    "region": REGION,
                    "title": "Current Monthly Token Usage by User",
                    "period": 86400,
                    "yAxis": {"left": {"label": "Tokens", "showUnits": False}},
                    "setPeriodToTimeRange": True,
                    "stat": "Maximum"
                }
            },
            {
                "type": "metric",
                "x": 12, "y": 16, "width": 12, "height": 6,
                "properties": {
                    "metrics": [
                        ["CCWB/UserQuota", "MonthlyUsagePercent", "UserEmail", "john.doe@company.com",
                         {"stat": "Maximum", "label": "John Doe"}],
                        ["...", "jane.smith@company.com", {"stat": "Maximum", "label": "Jane Smith"}],
                        ["...", "unknown@company.com", {"stat": "Maximum", "label": "Unknown"}]
                    ],
                    "view": "bar",
                    "region": REGION,
                    "title": "Monthly Quota Usage % by User",
                    "period": 86400,
                    "yAxis": {"left": {"label": "Percentage", "min": 0, "max": 100}},
                    "setPeriodToTimeRange": True,
                    "annotations": {
                        "horizontal": [
                            {"label": "Warning", "value": 80, "color": "#ff9900", "fill": "above"}
                        ]
                    }
                }
            }
        ]
    }

def create_dashboard():
    """Deploy the CloudWatch dashboard"""

    client = boto3.client('cloudwatch', region_name=REGION)

    dashboard_body = json.dumps(create_dashboard_body())

    try:
        response = client.put_dashboard(
            DashboardName=DASHBOARD_NAME,
            DashboardBody=dashboard_body
        )

        if response['ResponseMetadata']['HTTPStatusCode'] == 200:
            print("✅ Dashboard created successfully!")
            return True
    except Exception as e:
        print(f"❌ Error creating dashboard: {str(e)}")
        return False

def main():
    print("\n" + "="*70)
    print("📊 CREATING CLOUDWATCH DASHBOARD")
    print("="*70)

    if create_dashboard():
        print(f"\n🔗 View your dashboard:")
        print(f"https://console.aws.amazon.com/cloudwatch/home?region={REGION}#dashboards:name={DASHBOARD_NAME}")

        print("\n📋 Dashboard includes:")
        print("  • Single value widgets with sparklines")
        print("  • Gauge widgets for quota percentages")
        print("  • Time series graphs for usage trends")
        print("  • Bar charts for user comparisons")
        print("  • Warning and critical thresholds")

        print("\n💡 Tips:")
        print("  • Dashboard shows last 2 days by default")
        print("  • Auto-refreshes every 5 minutes")
        print("  • Click widgets to drill down into details")

if __name__ == "__main__":
    main()