#!/usr/bin/env python3
"""
Populate CloudWatch with sample metrics for dashboard visualization
"""

import boto3
import random
from datetime import datetime, timedelta

REGION = "us-west-2"

def publish_metrics():
    """Publish sample metrics to CloudWatch"""

    cloudwatch = boto3.client('cloudwatch', region_name=REGION)

    users_data = [
        {
            'email': 'john.doe@company.com',
            'monthly_limit': 500000000,
            'daily_limit': 20000000,
            'base_monthly': 150000000,  # 30% baseline
            'base_daily': 5000000
        },
        {
            'email': 'jane.smith@company.com',
            'monthly_limit': 300000000,
            'daily_limit': 10000000,
            'base_monthly': 80000000,   # 26.7% baseline
            'base_daily': 3000000
        },
        {
            'email': 'unknown@company.com',
            'monthly_limit': 225000000,
            'daily_limit': 8000000,
            'base_monthly': 45000000,   # 20% baseline
            'base_daily': 1500000
        }
    ]

    now = datetime.utcnow()
    print("📊 Publishing metrics to CloudWatch...")

    # Generate metrics for last 48 hours (every 2 hours)
    for hours_ago in range(48, -1, -2):
        timestamp = now - timedelta(hours=hours_ago)

        for user in users_data:
            # Add variation to make it realistic
            variation = 1 + (random.random() - 0.5) * 0.2  # +/- 10%

            monthly_usage = user['base_monthly'] * variation
            daily_usage = user['base_daily'] * variation

            # Calculate percentages
            monthly_pct = (monthly_usage / user['monthly_limit']) * 100
            daily_pct = (daily_usage / user['daily_limit']) * 100

            metric_data = [
                {
                    'MetricName': 'UserMonthlyTokens',
                    'Value': monthly_usage,
                    'Unit': 'Count',
                    'Timestamp': timestamp,
                    'Dimensions': [{'Name': 'UserEmail', 'Value': user['email']}]
                },
                {
                    'MetricName': 'UserDailyTokens',
                    'Value': daily_usage,
                    'Unit': 'Count',
                    'Timestamp': timestamp,
                    'Dimensions': [{'Name': 'UserEmail', 'Value': user['email']}]
                },
                {
                    'MetricName': 'MonthlyUsagePercent',
                    'Value': monthly_pct,
                    'Unit': 'Percent',
                    'Timestamp': timestamp,
                    'Dimensions': [{'Name': 'UserEmail', 'Value': user['email']}]
                },
                {
                    'MetricName': 'DailyUsagePercent',
                    'Value': daily_pct,
                    'Unit': 'Percent',
                    'Timestamp': timestamp,
                    'Dimensions': [{'Name': 'UserEmail', 'Value': user['email']}]
                }
            ]

            try:
                cloudwatch.put_metric_data(
                    Namespace='CCWB/UserQuota',
                    MetricData=metric_data
                )

                if hours_ago % 12 == 0:  # Print progress
                    print(f"  📈 {user['email']:30} | {48-hours_ago:2d}h ago: {monthly_pct:.1f}%")

            except Exception as e:
                print(f"  ❌ Error: {str(e)[:50]}")

    print("\n✅ Published metrics for last 48 hours!")

def verify_metrics():
    """Verify metrics are available"""

    cloudwatch = boto3.client('cloudwatch', region_name=REGION)

    print("\n🔍 Verifying metrics...")

    users = ['john.doe@company.com', 'jane.smith@company.com', 'unknown@company.com']

    for user in users:
        try:
            response = cloudwatch.get_metric_statistics(
                Namespace='CCWB/UserQuota',
                MetricName='UserMonthlyTokens',
                Dimensions=[{'Name': 'UserEmail', 'Value': user}],
                StartTime=datetime.utcnow() - timedelta(days=2),
                EndTime=datetime.utcnow(),
                Period=3600,
                Statistics=['Maximum']
            )

            data_points = len(response.get('Datapoints', []))
            if data_points > 0:
                latest = max(response['Datapoints'], key=lambda x: x['Timestamp'])
                print(f"  ✅ {user:30} - {data_points} data points")
            else:
                print(f"  ⚠️  {user:30} - No data points")

        except Exception as e:
            print(f"  ❌ {user:30} - Error: {str(e)[:50]}")

def main():
    print("\n" + "="*70)
    print("📊 POPULATING CLOUDWATCH METRICS")
    print("="*70)

    publish_metrics()
    verify_metrics()

    print("\n✅ Metrics population complete!")
    print("\n🔗 View your dashboard:")
    print(f"https://console.aws.amazon.com/cloudwatch/home?region={REGION}#dashboards:name=CCWB-UserLevel-QuotaMonitoring")

if __name__ == "__main__":
    main()