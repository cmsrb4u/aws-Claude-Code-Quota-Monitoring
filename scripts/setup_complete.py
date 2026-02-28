#!/usr/bin/env python3
"""
Complete CCWB Quota Monitoring Setup Script
Deploys all infrastructure and configures monitoring
"""

import boto3
import json
import zipfile
import io
import time
from datetime import datetime

REGION = "us-west-2"

def create_dynamodb_tables():
    """Create DynamoDB tables for quota management"""

    print("\n📦 Creating DynamoDB Tables...")

    dynamodb = boto3.client('dynamodb', region_name=REGION)

    tables = [
        {
            'TableName': 'QuotaPolicies',
            'KeySchema': [
                {'AttributeName': 'policy_type', 'KeyType': 'HASH'},
                {'AttributeName': 'identifier', 'KeyType': 'RANGE'}
            ],
            'AttributeDefinitions': [
                {'AttributeName': 'policy_type', 'AttributeType': 'S'},
                {'AttributeName': 'identifier', 'AttributeType': 'S'}
            ],
            'BillingMode': 'PAY_PER_REQUEST'
        },
        {
            'TableName': 'UserQuotaMetrics',
            'KeySchema': [
                {'AttributeName': 'user_email', 'KeyType': 'HASH'},
                {'AttributeName': 'metric_period', 'KeyType': 'RANGE'}
            ],
            'AttributeDefinitions': [
                {'AttributeName': 'user_email', 'AttributeType': 'S'},
                {'AttributeName': 'metric_period', 'AttributeType': 'S'}
            ],
            'BillingMode': 'PAY_PER_REQUEST'
        }
    ]

    for table_config in tables:
        try:
            dynamodb.create_table(**table_config)
            print(f"  ✅ Created table: {table_config['TableName']}")
        except dynamodb.exceptions.ResourceInUseException:
            print(f"  ⚠️ Table already exists: {table_config['TableName']}")

    # Wait for tables to be active
    waiter = dynamodb.get_waiter('table_exists')
    for table_config in tables:
        waiter.wait(TableName=table_config['TableName'])

    print("  ✅ All tables are active")

def seed_quota_policies():
    """Seed initial quota policies"""

    print("\n📝 Seeding Quota Policies...")

    dynamodb = boto3.resource('dynamodb', region_name=REGION)
    table = dynamodb.Table('QuotaPolicies')

    policies = [
        {
            'policy_type': 'default',
            'identifier': 'default',
            'monthly_token_limit': 225000000,  # 225M
            'daily_token_limit': 8000000,      # 8M
            'enforcement_mode': 'alert',
            'enabled': True,
            'created_at': datetime.now().isoformat()
        },
        {
            'policy_type': 'group',
            'identifier': 'engineering',
            'monthly_token_limit': 500000000,  # 500M
            'daily_token_limit': 20000000,     # 20M
            'enforcement_mode': 'alert',
            'enabled': True,
            'created_at': datetime.now().isoformat()
        },
        {
            'policy_type': 'group',
            'identifier': 'sales',
            'monthly_token_limit': 300000000,  # 300M
            'daily_token_limit': 10000000,     # 10M
            'enforcement_mode': 'alert',
            'enabled': True,
            'created_at': datetime.now().isoformat()
        },
        {
            'policy_type': 'user',
            'identifier': 'john.doe@company.com',
            'monthly_token_limit': 500000000,  # 500M
            'daily_token_limit': 20000000,     # 20M
            'enforcement_mode': 'alert',
            'enabled': True,
            'created_at': datetime.now().isoformat()
        },
        {
            'policy_type': 'user',
            'identifier': 'jane.smith@company.com',
            'monthly_token_limit': 300000000,  # 300M
            'daily_token_limit': 10000000,     # 10M
            'enforcement_mode': 'alert',
            'enabled': True,
            'created_at': datetime.now().isoformat()
        }
    ]

    for policy in policies:
        try:
            table.put_item(Item=policy)
            print(f"  ✅ {policy['policy_type']:8} | {policy['identifier']:20} | {policy['monthly_token_limit']/1000000:.0f}M monthly")
        except Exception as e:
            print(f"  ⚠️ Error with {policy['identifier']}: {str(e)[:50]}")

def create_lambda_function():
    """Create Lambda function for quota checking"""

    print("\n🔧 Creating Lambda Function...")

    lambda_client = boto3.client('lambda', region_name=REGION)
    iam_client = boto3.client('iam')

    # Get AWS account ID
    sts = boto3.client('sts')
    account_id = sts.get_caller_identity()['Account']

    # Create IAM role
    role_name = "CCWB-QuotaLambdaRole"
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "lambda.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }

    try:
        iam_client.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description="Role for CCWB quota Lambda functions"
        )
        print(f"  ✅ Created IAM role: {role_name}")
    except iam_client.exceptions.EntityAlreadyExistsException:
        print(f"  ⚠️ IAM role already exists: {role_name}")

    # Attach policies
    iam_client.attach_role_policy(
        RoleName=role_name,
        PolicyArn='arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole'
    )

    # Create inline policy
    dynamodb_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "dynamodb:GetItem",
                    "dynamodb:PutItem",
                    "dynamodb:UpdateItem",
                    "dynamodb:Query"
                ],
                "Resource": [
                    f"arn:aws:dynamodb:{REGION}:{account_id}:table/QuotaPolicies",
                    f"arn:aws:dynamodb:{REGION}:{account_id}:table/UserQuotaMetrics"
                ]
            },
            {
                "Effect": "Allow",
                "Action": "cloudwatch:PutMetricData",
                "Resource": "*"
            }
        ]
    }

    iam_client.put_role_policy(
        RoleName=role_name,
        PolicyName='DynamoDBAndCloudWatchAccess',
        PolicyDocument=json.dumps(dynamodb_policy)
    )

    # Wait for role to be available
    time.sleep(10)

    # Lambda function code
    lambda_code = '''
import json
import boto3
import os
from datetime import datetime
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
cloudwatch = boto3.client('cloudwatch')

def decimal_default(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError

def lambda_handler(event, context):
    user_email = event.get('user_email', 'test@company.com')
    groups = event.get('groups', [])

    policy = get_effective_policy(user_email, groups)
    usage = get_current_usage(user_email)

    monthly_limit = float(policy.get('monthly_token_limit', 225000000))
    daily_limit = float(policy.get('daily_token_limit', 8000000))

    monthly_exceeded = usage['monthly'] > monthly_limit
    daily_exceeded = usage['daily'] > daily_limit

    publish_metrics(user_email, usage, policy)

    response = {
        'allowed': not ((monthly_exceeded or daily_exceeded) and policy.get('enforcement_mode') == 'block'),
        'usage': {'monthly': float(usage['monthly']), 'daily': float(usage['daily'])},
        'limits': {'monthly': monthly_limit, 'daily': daily_limit},
        'enforcement_mode': policy.get('enforcement_mode', 'alert'),
        'policy_type': policy.get('_policy_type', 'default')
    }

    return {
        'statusCode': 200 if response['allowed'] else 429,
        'body': json.dumps(response, default=decimal_default)
    }

def get_effective_policy(user_email, groups):
    policies_table = dynamodb.Table('QuotaPolicies')

    # Check user-specific policy
    try:
        response = policies_table.get_item(
            Key={'policy_type': 'user', 'identifier': user_email}
        )
        if 'Item' in response and response['Item'].get('enabled'):
            response['Item']['_policy_type'] = 'user'
            return response['Item']
    except:
        pass

    # Check group policies
    for group in groups:
        try:
            response = policies_table.get_item(
                Key={'policy_type': 'group', 'identifier': group}
            )
            if 'Item' in response and response['Item'].get('enabled'):
                response['Item']['_policy_type'] = 'group'
                return response['Item']
        except:
            pass

    # Return default policy
    try:
        response = policies_table.get_item(
            Key={'policy_type': 'default', 'identifier': 'default'}
        )
        if 'Item' in response:
            response['Item']['_policy_type'] = 'default'
            return response['Item']
    except:
        pass

    return {
        'monthly_token_limit': Decimal(225000000),
        'daily_token_limit': Decimal(8000000),
        'enforcement_mode': 'alert',
        '_policy_type': 'default'
    }

def get_current_usage(user_email):
    metrics_table = dynamodb.Table('UserQuotaMetrics')

    now = datetime.now()
    month_key = now.strftime('%Y-%m')
    day_key = now.strftime('%Y-%m-%d')

    try:
        monthly_response = metrics_table.get_item(
            Key={'user_email': user_email, 'metric_period': f'monthly_{month_key}'}
        )
        monthly_usage = int(monthly_response.get('Item', {}).get('tokens_used', 0))
    except:
        monthly_usage = 0

    try:
        daily_response = metrics_table.get_item(
            Key={'user_email': user_email, 'metric_period': f'daily_{day_key}'}
        )
        daily_usage = int(daily_response.get('Item', {}).get('tokens_used', 0))
    except:
        daily_usage = 0

    return {'monthly': monthly_usage, 'daily': daily_usage}

def publish_metrics(user_email, usage, policy):
    try:
        monthly_limit = float(policy.get('monthly_token_limit', 225000000))
        daily_limit = float(policy.get('daily_token_limit', 8000000))

        cloudwatch.put_metric_data(
            Namespace='CCWB/UserQuota',
            MetricData=[
                {
                    'MetricName': 'MonthlyUsagePercent',
                    'Value': (usage['monthly'] / monthly_limit) * 100 if monthly_limit > 0 else 0,
                    'Unit': 'Percent',
                    'Dimensions': [{'Name': 'UserEmail', 'Value': user_email}]
                },
                {
                    'MetricName': 'DailyUsagePercent',
                    'Value': (usage['daily'] / daily_limit) * 100 if daily_limit > 0 else 0,
                    'Unit': 'Percent',
                    'Dimensions': [{'Name': 'UserEmail', 'Value': user_email}]
                },
                {
                    'MetricName': 'UserMonthlyTokens',
                    'Value': float(usage['monthly']),
                    'Unit': 'Count',
                    'Dimensions': [{'Name': 'UserEmail', 'Value': user_email}]
                },
                {
                    'MetricName': 'UserDailyTokens',
                    'Value': float(usage['daily']),
                    'Unit': 'Count',
                    'Dimensions': [{'Name': 'UserEmail', 'Value': user_email}]
                }
            ]
        )
    except Exception as e:
        print(f"Error publishing metrics: {str(e)}")
'''

    # Create deployment package
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        zip_file.writestr('lambda_function.py', lambda_code)

    role_arn = f"arn:aws:iam::{account_id}:role/{role_name}"

    try:
        lambda_client.create_function(
            FunctionName='CCWB-QuotaCheck',
            Runtime='python3.12',
            Role=role_arn,
            Handler='lambda_function.lambda_handler',
            Code={'ZipFile': zip_buffer.getvalue()},
            Description='CCWB Quota Check Function',
            Timeout=30,
            MemorySize=256
        )
        print("  ✅ Created CCWB-QuotaCheck function")
    except lambda_client.exceptions.ResourceConflictException:
        lambda_client.update_function_code(
            FunctionName='CCWB-QuotaCheck',
            ZipFile=zip_buffer.getvalue()
        )
        print("  ✅ Updated CCWB-QuotaCheck function")

def simulate_initial_metrics():
    """Create initial metrics for testing"""

    print("\n📊 Creating Initial Metrics...")

    dynamodb = boto3.resource('dynamodb', region_name=REGION)
    table = dynamodb.Table('UserQuotaMetrics')

    now = datetime.now()
    month_key = now.strftime('%Y-%m')
    day_key = now.strftime('%Y-%m-%d')

    test_users = [
        ('john.doe@company.com', 150000000, 5000000),
        ('jane.smith@company.com', 80000000, 3000000),
        ('unknown@company.com', 0, 0)
    ]

    for user_email, monthly_tokens, daily_tokens in test_users:
        table.put_item(Item={
            'user_email': user_email,
            'metric_period': f'monthly_{month_key}',
            'tokens_used': monthly_tokens,
            'last_updated': now.isoformat(),
            'ttl': int((now.timestamp() + 7776000))  # 90 days
        })

        table.put_item(Item={
            'user_email': user_email,
            'metric_period': f'daily_{day_key}',
            'tokens_used': daily_tokens,
            'last_updated': now.isoformat(),
            'ttl': int((now.timestamp() + 604800))  # 7 days
        })

        print(f"  ✅ {user_email:30} | Monthly: {monthly_tokens/1000000:.0f}M | Daily: {daily_tokens/1000000:.0f}M")

def test_lambda_function():
    """Test the Lambda function"""

    print("\n🧪 Testing Lambda Function...")

    lambda_client = boto3.client('lambda', region_name=REGION)

    test_cases = [
        {'user_email': 'john.doe@company.com', 'groups': ['engineering']},
        {'user_email': 'jane.smith@company.com', 'groups': ['sales']},
        {'user_email': 'unknown@company.com', 'groups': []}
    ]

    for test in test_cases:
        try:
            response = lambda_client.invoke(
                FunctionName='CCWB-QuotaCheck',
                InvocationType='RequestResponse',
                Payload=json.dumps(test)
            )

            result = json.loads(response['Payload'].read())
            body = json.loads(result.get('body', '{}'))

            status = "✅ ALLOWED" if body.get('allowed') else "❌ BLOCKED"
            monthly_usage = body.get('usage', {}).get('monthly', 0)
            monthly_limit = body.get('limits', {}).get('monthly', 0)
            percent = (monthly_usage / monthly_limit * 100) if monthly_limit > 0 else 0

            print(f"  {test['user_email']:30} | {status} | {percent:.1f}% of quota")

        except Exception as e:
            print(f"  ❌ Error testing {test['user_email']}: {str(e)[:50]}")

def main():
    print("\n" + "="*70)
    print("🚀 CCWB QUOTA MONITORING SETUP")
    print("="*70)

    # Create DynamoDB tables
    create_dynamodb_tables()

    # Seed quota policies
    seed_quota_policies()

    # Create Lambda function
    create_lambda_function()

    # Create initial metrics
    simulate_initial_metrics()

    # Test the system
    test_lambda_function()

    print("\n" + "="*70)
    print("✅ SETUP COMPLETE!")
    print("="*70)

    print("\n📋 What's Been Deployed:")
    print("  • QuotaPolicies DynamoDB table")
    print("  • UserQuotaMetrics DynamoDB table")
    print("  • CCWB-QuotaCheck Lambda function")
    print("  • IAM role with necessary permissions")
    print("  • Initial quota policies and test metrics")

    print("\n🔗 Next Steps:")
    print("  1. Run: python scripts/create_dashboard.py")
    print("  2. Run: python scripts/populate_metrics.py")
    print("  3. View dashboard in CloudWatch console")

    print("\n📝 Test Command:")
    print("aws lambda invoke --function-name CCWB-QuotaCheck \\")
    print("  --payload '{\"user_email\":\"john.doe@company.com\",\"groups\":[\"engineering\"]}' \\")
    print("  response.json --region us-west-2")

if __name__ == "__main__":
    main()