import json
import boto3
import os
from datetime import datetime
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
cloudwatch = boto3.client('cloudwatch')

def decimal_default(obj):
    """Helper to convert Decimal to float for JSON serialization"""
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError

def lambda_handler(event, context):
    """Main Lambda handler for quota checking"""

    # Extract user information from event
    user_email = event.get('user_email', 'test@company.com')
    groups = event.get('groups', [])

    # Get effective quota policy
    policy = get_effective_policy(user_email, groups)

    # Get current usage
    usage = get_current_usage(user_email)

    # Extract limits as floats
    monthly_limit = float(policy.get('monthly_token_limit', 225000000))
    daily_limit = float(policy.get('daily_token_limit', 8000000))

    # Check if quotas are exceeded
    monthly_exceeded = usage['monthly'] > monthly_limit
    daily_exceeded = usage['daily'] > daily_limit

    # Publish metrics to CloudWatch
    publish_metrics(user_email, usage, policy)

    # Prepare response
    response = {
        'allowed': not ((monthly_exceeded or daily_exceeded) and policy.get('enforcement_mode') == 'block'),
        'usage': {
            'monthly': float(usage['monthly']),
            'daily': float(usage['daily'])
        },
        'limits': {
            'monthly': monthly_limit,
            'daily': daily_limit
        },
        'enforcement_mode': policy.get('enforcement_mode', 'alert'),
        'policy_type': policy.get('_policy_type', 'default')
    }

    return {
        'statusCode': 200 if response['allowed'] else 429,
        'body': json.dumps(response, default=decimal_default)
    }

def get_effective_policy(user_email, groups):
    """Get the effective policy for a user based on hierarchy"""

    policies_table = dynamodb.Table('QuotaPolicies')

    # Check user-specific policy (highest priority)
    try:
        response = policies_table.get_item(
            Key={'policy_type': 'user', 'identifier': user_email}
        )
        if 'Item' in response and response['Item'].get('enabled'):
            response['Item']['_policy_type'] = 'user'
            return response['Item']
    except Exception as e:
        print(f"Error checking user policy: {str(e)}")

    # Check group policies (medium priority)
    for group in groups:
        try:
            response = policies_table.get_item(
                Key={'policy_type': 'group', 'identifier': group}
            )
            if 'Item' in response and response['Item'].get('enabled'):
                response['Item']['_policy_type'] = 'group'
                return response['Item']
        except Exception as e:
            print(f"Error checking group policy for {group}: {str(e)}")

    # Return default policy (lowest priority)
    try:
        response = policies_table.get_item(
            Key={'policy_type': 'default', 'identifier': 'default'}
        )
        if 'Item' in response:
            response['Item']['_policy_type'] = 'default'
            return response['Item']
    except Exception as e:
        print(f"Error checking default policy: {str(e)}")

    # Fallback if no policy found
    return {
        'monthly_token_limit': Decimal(225000000),
        'daily_token_limit': Decimal(8000000),
        'enforcement_mode': 'alert',
        '_policy_type': 'default'
    }

def get_current_usage(user_email):
    """Get current token usage for a user"""

    metrics_table = dynamodb.Table('UserQuotaMetrics')

    now = datetime.now()
    month_key = now.strftime('%Y-%m')
    day_key = now.strftime('%Y-%m-%d')

    # Get monthly usage
    try:
        monthly_response = metrics_table.get_item(
            Key={
                'user_email': user_email,
                'metric_period': f'monthly_{month_key}'
            }
        )
        monthly_usage = int(monthly_response.get('Item', {}).get('tokens_used', 0))
    except Exception as e:
        print(f"Error getting monthly usage: {str(e)}")
        monthly_usage = 0

    # Get daily usage
    try:
        daily_response = metrics_table.get_item(
            Key={
                'user_email': user_email,
                'metric_period': f'daily_{day_key}'
            }
        )
        daily_usage = int(daily_response.get('Item', {}).get('tokens_used', 0))
    except Exception as e:
        print(f"Error getting daily usage: {str(e)}")
        daily_usage = 0

    return {'monthly': monthly_usage, 'daily': daily_usage}

def publish_metrics(user_email, usage, policy):
    """Publish usage metrics to CloudWatch"""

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