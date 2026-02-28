# AWS Claude Code Quota Monitoring (CCWB)

A comprehensive quota monitoring and enforcement system for Claude Code with Amazon Bedrock (CCWB). This solution provides user-level and group-level token quota management with real-time monitoring through CloudWatch dashboards.

## 🎯 Features

- **User-Level Quota Tracking**: Monitor token usage per individual user
- **Group-Level Policies**: Apply quotas to groups of users (engineering, sales, etc.)
- **Real-Time Monitoring**: CloudWatch dashboards with gauges, trends, and alerts
- **Flexible Enforcement**: Alert-only or blocking modes
- **Hierarchical Policies**: User > Group > Default policy precedence
- **Historical Tracking**: 90-day retention for monthly metrics, 7-day for daily

## 📋 Prerequisites

- AWS Account with appropriate permissions
- AWS CLI configured (`aws configure`)
- Python 3.8+ installed
- boto3 library (`pip install boto3`)
- Access to Amazon Bedrock in us-west-2 region

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/cmsrb4u/aws-Claude-Code-Quota-Monitoring.git
cd aws-Claude-Code-Quota-Monitoring
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Deploy Infrastructure
```bash
# Run the complete setup script
python scripts/setup_complete.py
```

This will:
- Create DynamoDB tables (QuotaPolicies, UserQuotaMetrics)
- Deploy Lambda function for quota checking
- Seed initial quota policies
- Create CloudWatch dashboard
- Run initial tests

### 4. View Dashboard
After deployment, access your dashboard at:
```
https://console.aws.amazon.com/cloudwatch/home?region=us-west-2#dashboards:name=CCWB-UserLevel-QuotaMonitoring
```

## 📊 Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│   User      │────▶│    Lambda    │────▶│   DynamoDB   │
│   Request   │     │  QuotaCheck  │     │   Tables     │
└─────────────┘     └──────────────┘     └──────────────┘
                            │
                            ▼
                    ┌──────────────┐
                    │  CloudWatch  │
                    │   Metrics    │
                    └──────────────┘
                            │
                            ▼
                    ┌──────────────┐
                    │  Dashboard   │
                    └──────────────┘
```

## 📁 Repository Structure

```
├── scripts/              # Deployment and management scripts
│   ├── setup_complete.py    # Complete infrastructure setup
│   ├── create_dashboard.py  # Dashboard creation
│   └── populate_metrics.py  # Generate sample metrics
├── lambda/              # Lambda function code
│   └── quota_check.py      # Quota checking logic
├── config/              # Configuration files
│   ├── quota_policies.json # Default quota policies
│   └── user_profiles.json  # Example user profiles
├── tests/               # Test scripts
│   └── test_quota.py       # Quota system tests
└── docs/                # Documentation
    └── USAGE_GUIDE.md      # Detailed usage instructions
```

## 🔧 Configuration

### Quota Policies

Policies are stored in DynamoDB with three types:

1. **Default Policy**: Applied to all users without specific policies
```json
{
  "policy_type": "default",
  "identifier": "default",
  "monthly_token_limit": 225000000,
  "daily_token_limit": 8000000,
  "enforcement_mode": "alert"
}
```

2. **Group Policy**: Applied to users in specific groups
```json
{
  "policy_type": "group",
  "identifier": "engineering",
  "monthly_token_limit": 500000000,
  "daily_token_limit": 20000000,
  "enforcement_mode": "alert"
}
```

3. **User Policy**: Applied to specific users (highest priority)
```json
{
  "policy_type": "user",
  "identifier": "john.doe@company.com",
  "monthly_token_limit": 1000000000,
  "daily_token_limit": 50000000,
  "enforcement_mode": "block"
}
```

### Enforcement Modes

- **alert**: Log quota exceeded but allow request
- **block**: Deny request when quota exceeded

## 📈 Dashboard Widgets

The CloudWatch dashboard includes:

- **Single Value Widgets**: Current token usage with sparklines
- **Gauge Widgets**: Quota percentage visualization
- **Time Series**: Historical usage trends
- **Bar Charts**: User comparisons
- **Summary Table**: All metrics at a glance

## 🧪 Testing

### Test Lambda Function
```bash
python tests/test_quota.py
```

### Invoke Lambda Directly
```bash
aws lambda invoke \
  --function-name CCWB-QuotaCheck \
  --payload '{"user_email":"john.doe@company.com","groups":["engineering"]}' \
  response.json \
  --region us-west-2
```

### Generate Test Metrics
```bash
python scripts/populate_metrics.py
```

## 📝 Usage Examples

### Check User Quota
```python
import boto3
import json

lambda_client = boto3.client('lambda', region_name='us-west-2')

response = lambda_client.invoke(
    FunctionName='CCWB-QuotaCheck',
    Payload=json.dumps({
        'user_email': 'john.doe@company.com',
        'groups': ['engineering']
    })
)

result = json.loads(response['Payload'].read())
print(json.dumps(result, indent=2))
```

### Update Quota Policy
```python
import boto3

dynamodb = boto3.resource('dynamodb', region_name='us-west-2')
table = dynamodb.Table('QuotaPolicies')

table.put_item(Item={
    'policy_type': 'user',
    'identifier': 'new.user@company.com',
    'monthly_token_limit': 300000000,
    'daily_token_limit': 10000000,
    'enforcement_mode': 'block',
    'enabled': True
})
```

## 🔍 Monitoring

### CloudWatch Metrics

The following custom metrics are published:

- `CCWB/UserQuota/UserMonthlyTokens`: Monthly token usage
- `CCWB/UserQuota/UserDailyTokens`: Daily token usage
- `CCWB/UserQuota/MonthlyUsagePercent`: Percentage of monthly quota used
- `CCWB/UserQuota/DailyUsagePercent`: Percentage of daily quota used

### Alarms

Set up CloudWatch alarms for:
- User exceeding 80% of monthly quota
- User exceeding 90% of daily quota
- Total usage exceeding budget thresholds

## 🛠️ Maintenance

### View Policies
```bash
aws dynamodb scan --table-name QuotaPolicies --region us-west-2
```

### View User Metrics
```bash
aws dynamodb scan --table-name UserQuotaMetrics --region us-west-2
```

### Update Dashboard
```bash
python scripts/create_dashboard.py
```

## 📚 Documentation

- [Detailed Usage Guide](docs/USAGE_GUIDE.md)
- [API Reference](docs/API_REFERENCE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)

## 🤝 Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

Based on AWS Solutions Library guidance for Claude Code with Amazon Bedrock.

## 📞 Support

For issues or questions, please open a GitHub issue or contact your AWS support team.