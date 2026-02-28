# CCWB Quota Monitoring - Usage Guide

## Table of Contents
1. [Overview](#overview)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Operations](#operations)
5. [Monitoring](#monitoring)
6. [Troubleshooting](#troubleshooting)

## Overview

The CCWB Quota Monitoring system provides comprehensive token usage tracking and enforcement for Claude Code with Amazon Bedrock. It implements a hierarchical policy system with user, group, and default levels.

## Installation

### Prerequisites
- AWS Account with administrative access
- AWS CLI configured with credentials
- Python 3.8 or higher
- boto3 library installed

### Step-by-Step Installation

1. **Clone the repository:**
```bash
git clone https://github.com/cmsrb4u/aws-Claude-Code-Quota-Monitoring.git
cd aws-Claude-Code-Quota-Monitoring
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Run the setup script:**
```bash
python scripts/setup_complete.py
```

4. **Create the dashboard:**
```bash
python scripts/create_dashboard.py
```

5. **Populate sample metrics (optional):**
```bash
python scripts/populate_metrics.py
```

## Configuration

### Policy Hierarchy

The system uses a three-tier policy hierarchy:

1. **User Policy** (Highest Priority)
   - Applied to specific users
   - Overrides group and default policies

2. **Group Policy** (Medium Priority)
   - Applied to users in specific groups
   - Overrides default policy

3. **Default Policy** (Lowest Priority)
   - Applied when no user or group policy matches
   - Always available as fallback

### Adding a New User Policy

```python
import boto3

dynamodb = boto3.resource('dynamodb', region_name='us-west-2')
table = dynamodb.Table('QuotaPolicies')

table.put_item(Item={
    'policy_type': 'user',
    'identifier': 'new.user@company.com',
    'monthly_token_limit': 400000000,  # 400M tokens
    'daily_token_limit': 15000000,     # 15M tokens
    'enforcement_mode': 'block',       # or 'alert'
    'enabled': True,
    'created_at': '2024-01-01T00:00:00Z'
})
```

### Adding a New Group Policy

```python
table.put_item(Item={
    'policy_type': 'group',
    'identifier': 'data-science',
    'monthly_token_limit': 600000000,  # 600M tokens
    'daily_token_limit': 25000000,     # 25M tokens
    'enforcement_mode': 'alert',
    'enabled': True,
    'created_at': '2024-01-01T00:00:00Z'
})
```

### Modifying the Default Policy

```python
table.update_item(
    Key={
        'policy_type': 'default',
        'identifier': 'default'
    },
    UpdateExpression='SET monthly_token_limit = :monthly, daily_token_limit = :daily',
    ExpressionAttributeValues={
        ':monthly': 250000000,  # 250M tokens
        ':daily': 10000000      # 10M tokens
    }
)
```

## Operations

### Checking User Quota

```python
import boto3
import json

lambda_client = boto3.client('lambda', region_name='us-west-2')

# Check quota for a user
response = lambda_client.invoke(
    FunctionName='CCWB-QuotaCheck',
    Payload=json.dumps({
        'user_email': 'john.doe@company.com',
        'groups': ['engineering']
    })
)

result = json.loads(response['Payload'].read())
body = json.loads(result['body'])

print(f"Allowed: {body['allowed']}")
print(f"Monthly Usage: {body['usage']['monthly']/1000000:.1f}M tokens")
print(f"Monthly Limit: {body['limits']['monthly']/1000000:.0f}M tokens")
print(f"Policy Type: {body['policy_type']}")
```

### Recording Token Usage

```python
dynamodb = boto3.resource('dynamodb', region_name='us-west-2')
table = dynamodb.Table('UserQuotaMetrics')

from datetime import datetime

# Update monthly usage
table.update_item(
    Key={
        'user_email': 'john.doe@company.com',
        'metric_period': f'monthly_{datetime.now().strftime("%Y-%m")}'
    },
    UpdateExpression='ADD tokens_used :tokens SET last_updated = :now',
    ExpressionAttributeValues={
        ':tokens': 1000000,  # Add 1M tokens
        ':now': datetime.now().isoformat()
    }
)

# Update daily usage
table.update_item(
    Key={
        'user_email': 'john.doe@company.com',
        'metric_period': f'daily_{datetime.now().strftime("%Y-%m-%d")}'
    },
    UpdateExpression='ADD tokens_used :tokens SET last_updated = :now',
    ExpressionAttributeValues={
        ':tokens': 1000000,  # Add 1M tokens
        ':now': datetime.now().isoformat()
    }
)
```

### Disabling a Policy

```python
table = dynamodb.Table('QuotaPolicies')

table.update_item(
    Key={
        'policy_type': 'user',
        'identifier': 'john.doe@company.com'
    },
    UpdateExpression='SET enabled = :false',
    ExpressionAttributeValues={':false': False}
)
```

## Monitoring

### Dashboard Access

Access the CloudWatch dashboard at:
```
https://console.aws.amazon.com/cloudwatch/home?region=us-west-2#dashboards:name=CCWB-UserLevel-QuotaMonitoring
```

### Key Metrics

1. **UserMonthlyTokens**
   - Current monthly token usage per user
   - Unit: Count

2. **MonthlyUsagePercent**
   - Percentage of monthly quota consumed
   - Unit: Percent

3. **UserDailyTokens**
   - Current daily token usage per user
   - Unit: Count

4. **DailyUsagePercent**
   - Percentage of daily quota consumed
   - Unit: Percent

### Setting Up Alarms

```python
cloudwatch = boto3.client('cloudwatch', region_name='us-west-2')

# Create alarm for high monthly usage
cloudwatch.put_metric_alarm(
    AlarmName='HighMonthlyUsage-JohnDoe',
    ComparisonOperator='GreaterThanThreshold',
    EvaluationPeriods=1,
    MetricName='MonthlyUsagePercent',
    Namespace='CCWB/UserQuota',
    Period=300,
    Statistic='Maximum',
    Threshold=80.0,
    ActionsEnabled=True,
    AlarmActions=['arn:aws:sns:us-west-2:123456789012:quota-alerts'],
    AlarmDescription='Alert when John Doe exceeds 80% of monthly quota',
    Dimensions=[
        {'Name': 'UserEmail', 'Value': 'john.doe@company.com'}
    ]
)
```

### Querying Metrics

```python
# Get user's usage for the last 24 hours
response = cloudwatch.get_metric_statistics(
    Namespace='CCWB/UserQuota',
    MetricName='UserMonthlyTokens',
    Dimensions=[
        {'Name': 'UserEmail', 'Value': 'john.doe@company.com'}
    ],
    StartTime=datetime.utcnow() - timedelta(days=1),
    EndTime=datetime.utcnow(),
    Period=3600,
    Statistics=['Maximum', 'Average']
)

for datapoint in response['Datapoints']:
    print(f"Time: {datapoint['Timestamp']}")
    print(f"Max: {datapoint['Maximum']/1000000:.1f}M tokens")
    print(f"Avg: {datapoint['Average']/1000000:.1f}M tokens")
```

## Troubleshooting

### Common Issues

1. **Lambda Function Not Finding Policies**
   - Verify DynamoDB tables exist and have correct names
   - Check IAM role has proper permissions
   - Ensure policies are enabled

2. **Metrics Not Appearing in Dashboard**
   - Wait 2-3 minutes for CloudWatch to index new metrics
   - Run `populate_metrics.py` to generate sample data
   - Verify Lambda function is publishing metrics

3. **Quota Not Being Enforced**
   - Check enforcement_mode is set to 'block' (not 'alert')
   - Verify user email matches exactly
   - Ensure groups array is properly passed

### Debug Commands

```bash
# Check Lambda logs
aws logs tail /aws/lambda/CCWB-QuotaCheck --follow

# Scan policies table
aws dynamodb scan --table-name QuotaPolicies --region us-west-2

# Scan metrics table
aws dynamodb scan --table-name UserQuotaMetrics --region us-west-2

# List CloudWatch metrics
aws cloudwatch list-metrics --namespace CCWB/UserQuota --region us-west-2
```

### Testing Individual Components

```bash
# Test Lambda function
python tests/test_quota.py

# Test specific user
aws lambda invoke \
  --function-name CCWB-QuotaCheck \
  --payload '{"user_email":"test@company.com","groups":["engineering"]}' \
  response.json \
  --region us-west-2

# Check response
cat response.json | jq .
```

## Best Practices

1. **Regular Monitoring**
   - Review dashboard daily
   - Set up alarms for critical thresholds
   - Monitor trends to predict capacity needs

2. **Policy Management**
   - Start with conservative limits
   - Adjust based on actual usage patterns
   - Document policy changes

3. **User Communication**
   - Notify users when approaching limits
   - Provide usage reports monthly
   - Train users on efficient token usage

4. **Maintenance**
   - Clean up old metrics (>90 days)
   - Review and update policies quarterly
   - Test enforcement regularly

## Support

For issues or questions:
- Open a GitHub issue
- Check CloudWatch Logs for errors
- Review this documentation

## Additional Resources

- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [CloudWatch Metrics Guide](https://docs.aws.amazon.com/cloudwatch/)
- [DynamoDB Best Practices](https://docs.aws.amazon.com/amazondynamodb/)