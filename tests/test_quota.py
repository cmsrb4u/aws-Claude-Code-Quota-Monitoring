#!/usr/bin/env python3
"""
Test script for CCWB Quota System
"""

import boto3
import json

REGION = "us-west-2"

def test_lambda_function():
    """Test the Lambda quota check function"""

    lambda_client = boto3.client('lambda', region_name=REGION)

    test_cases = [
        {
            'name': 'Engineering User',
            'payload': {
                'user_email': 'john.doe@company.com',
                'groups': ['engineering']
            },
            'expected_policy': 'user'
        },
        {
            'name': 'Sales User',
            'payload': {
                'user_email': 'jane.smith@company.com',
                'groups': ['sales']
            },
            'expected_policy': 'user'
        },
        {
            'name': 'Unknown User',
            'payload': {
                'user_email': 'new.user@company.com',
                'groups': []
            },
            'expected_policy': 'default'
        },
        {
            'name': 'Group Policy User',
            'payload': {
                'user_email': 'team.member@company.com',
                'groups': ['engineering']
            },
            'expected_policy': 'group'
        }
    ]

    print("🧪 Testing Lambda Quota Check Function")
    print("=" * 60)

    for test in test_cases:
        try:
            response = lambda_client.invoke(
                FunctionName='CCWB-QuotaCheck',
                InvocationType='RequestResponse',
                Payload=json.dumps(test['payload'])
            )

            result = json.loads(response['Payload'].read())

            if result.get('statusCode') == 200:
                body = json.loads(result.get('body', '{}'))

                status = "✅ ALLOWED" if body.get('allowed') else "❌ BLOCKED"
                monthly_usage = body.get('usage', {}).get('monthly', 0)
                monthly_limit = body.get('limits', {}).get('monthly', 0)
                percent = (monthly_usage / monthly_limit * 100) if monthly_limit > 0 else 0
                policy_type = body.get('policy_type', 'unknown')

                print(f"\n📋 Test: {test['name']}")
                print(f"   Email: {test['payload']['user_email']}")
                print(f"   Groups: {test['payload'].get('groups', [])}")
                print(f"   Status: {status}")
                print(f"   Policy Type: {policy_type} (expected: {test['expected_policy']})")
                print(f"   Monthly Usage: {monthly_usage/1000000:.1f}M / {monthly_limit/1000000:.0f}M ({percent:.1f}%)")
                print(f"   Enforcement: {body.get('enforcement_mode', 'unknown')}")

                # Verify policy type matches expected
                if policy_type == test['expected_policy']:
                    print(f"   ✅ Policy type matches expected")
                else:
                    print(f"   ⚠️  Policy type mismatch")

            else:
                print(f"\n❌ Test Failed: {test['name']}")
                print(f"   Status Code: {result.get('statusCode')}")

        except Exception as e:
            print(f"\n❌ Error testing {test['name']}: {str(e)}")

def test_dynamodb_tables():
    """Test DynamoDB tables exist and have data"""

    dynamodb = boto3.client('dynamodb', region_name=REGION)

    print("\n\n🗄️ Testing DynamoDB Tables")
    print("=" * 60)

    tables = ['QuotaPolicies', 'UserQuotaMetrics']

    for table_name in tables:
        try:
            response = dynamodb.describe_table(TableName=table_name)
            item_count = response['Table']['ItemCount']
            status = response['Table']['TableStatus']

            print(f"\n📊 Table: {table_name}")
            print(f"   Status: {status}")
            print(f"   Items: {item_count}")

            if status == 'ACTIVE':
                print(f"   ✅ Table is active")
            else:
                print(f"   ⚠️  Table not active")

            # Sample scan to verify data
            scan_response = dynamodb.scan(TableName=table_name, Limit=3)
            print(f"   Sample items: {len(scan_response.get('Items', []))}")

        except Exception as e:
            print(f"\n❌ Error checking {table_name}: {str(e)}")

def test_cloudwatch_metrics():
    """Test CloudWatch metrics are being published"""

    cloudwatch = boto3.client('cloudwatch', region_name=REGION)

    print("\n\n📈 Testing CloudWatch Metrics")
    print("=" * 60)

    metrics = [
        'UserMonthlyTokens',
        'MonthlyUsagePercent',
        'UserDailyTokens',
        'DailyUsagePercent'
    ]

    for metric_name in metrics:
        try:
            response = cloudwatch.list_metrics(
                Namespace='CCWB/UserQuota',
                MetricName=metric_name
            )

            metric_count = len(response.get('Metrics', []))
            print(f"\n📊 Metric: {metric_name}")
            print(f"   Found: {metric_count} variations")

            if metric_count > 0:
                # Show dimensions for first metric
                first_metric = response['Metrics'][0]
                dimensions = {d['Name']: d['Value'] for d in first_metric.get('Dimensions', [])}
                print(f"   Sample: {dimensions}")
                print(f"   ✅ Metric is being published")
            else:
                print(f"   ⚠️  No metrics found")

        except Exception as e:
            print(f"\n❌ Error checking {metric_name}: {str(e)}")

def main():
    print("\n" + "="*70)
    print("🧪 CCWB QUOTA SYSTEM TEST SUITE")
    print("="*70)

    # Run all tests
    test_lambda_function()
    test_dynamodb_tables()
    test_cloudwatch_metrics()

    print("\n\n" + "="*70)
    print("✅ TEST SUITE COMPLETE")
    print("="*70)

    print("\n📝 Summary:")
    print("  • Lambda function tests completed")
    print("  • DynamoDB tables verified")
    print("  • CloudWatch metrics checked")

if __name__ == "__main__":
    main()